--!strict
-- Q-typy-zadan (2026-12-15, docs/zespol/questy/R01/zabij.md): quest monsters by rule (Data/QuestSpawnRules,
-- Logic/QuestSpawns), not by hand per quest.
--   * the quest population: every QuestSpawnRules.live.refill seconds, for each "kill / collect N in an area" objective
--     (story and side quests) of the players standing in that area, the area should hold QuestSpawns.desiredLive living
--     targets of at least the quest's level (more with more players there); the missing ones spawn near those players
--     at quest level +1..+3 (Elite objectives: Elites, +2..+3) and leave once nobody wanted them for live.idle seconds
--   * the tracker's "· in the area N": runtime state questLive = { [QuestSpawns.liveKey] = living targets } of the
--     areas the player stands in (UI/QuestText reads it)
--   * Spawn / Release for QuestEncounterService (one budget for both: QuestSpawnRules.budget)
-- Quest monsters are ordinary monsters without a spawner (shared by everyone, EXP and loot as usual; the kill credit of
-- quests by share of the damage, CombatService.ResolveQuestCredit).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Areas = require(Shared.Data.Areas)
local Log = require(Shared.Util.Log)
local MapTerrain = require(Shared.Logic.MapTerrain)
local Maps = require(Shared.Data.Maps)
local QuestSpawns = require(Shared.Logic.QuestSpawns)
local Rng = require(Shared.Logic.Rng)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)

local log = Log.new("QuestSpawnService")

local QuestSpawnService = {
	Name = "QuestSpawnService",
	Deps = { "PlayerStateService", "MonsterService", "SideQuestService" },
}

local PlayerStateService: any
local MonsterService: any
local SideQuestService: any

local rules = QuestSpawns.Rules
local rng = Rng.new()

-- Every quest monster of this server (population and encounters): monster -> its population key (nil = encounter) and
-- the last time a player wanted it.
type Tracked = { key: string?, wanted: number }
local tracked: { [any]: Tracked } = {}
-- The last questLive table sent to each player (as a string, to skip equal writes).
local lastLive: { [Player]: string } = {}

local function count(): number
	local n = 0
	for monster in tracked do
		if monster:IsAlive() then
			n += 1
		else
			tracked[monster] = nil
		end
	end
	return n
end

-- A world position for a map-relative point: on the map's terrain height when it has one, else at `y` (a player's
-- height); MonsterService.SpawnAt puts the monster on the ground below it.
function QuestSpawnService.WorldPoint(mapId: string, x: number, z: number, y: number?): Vector3?
	local map = Maps.get(mapId)
	if not map then
		return nil
	end
	local height = MapTerrain.height(mapId, x, z)
	local wy = if height then map.offset.y + height + 2 else (y or map.offset.y) + 6
	return Vector3.new(map.offset.x + x, wy, map.offset.z + z)
end

export type SpawnOpts = {
	kind: string,
	variant: "normal" | "elite",
	level: number,
	at: Vector3,
	attributes: { [string]: any }?,
	mods: { hpMul: number?, atkMul: number? }?,
	key: string?, -- a population key (nil = an encounter's monster)
}

-- Spawns one quest monster (within the budget); nil when the budget or the server's monster cap is full.
function QuestSpawnService.Spawn(opts: SpawnOpts): any?
	if count() >= rules.budget then
		return nil
	end
	local facing = CFrame.Angles(0, rng:float(0, math.pi * 2), 0)
	local attributes: { [string]: any } = table.clone(opts.attributes or {})
	attributes.QuestSpawn = true
	local monster = MonsterService.SpawnAt(
		opts.kind,
		opts.variant,
		opts.level,
		CFrame.new(opts.at) * facing,
		nil,
		attributes,
		opts.mods
	)
	if not monster then
		return nil
	end
	monster.home = monster:Position()
	monster.levelCap = opts.level
	tracked[monster] = { key = opts.key, wanted = os.clock() }
	return monster
end

-- Removes a quest monster without rewards (an encounter that ended, a guard that fled).
function QuestSpawnService.Release(monster: any)
	tracked[monster] = nil
	if monster:IsAlive() then
		MonsterService.Despawn(monster)
	end
end

-- Population ---------------------------------------------------------------------------------------------------------

type Want = {
	key: string,
	objective: any,
	area: any,
	map: string,
	level: number,
	left: number,
	players: { Player },
	where: { [Player]: Vector3 },
}

local function inside(area: any, x: number, z: number): boolean
	local r = area.rect
	return x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4]
end

local function rootOf(player: Player): BasePart?
	local model = player.Character
	return model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

-- The population objectives of the players standing in their areas, by live key; and each player's keys there.
local function gatherWants(): ({ [string]: Want }, { [Player]: { string } })
	local wants: { [string]: Want } = {}
	local keysOf: { [Player]: { string } } = {}
	for _, player in Players:GetPlayers() do
		local char = PlayerStateService.HasState(player) and PlayerStateService.GetCharacter(player)
		local root = rootOf(player)
		if not char or not root then
			continue
		end
		local map, x, z = SideQuestService.WhereIs(player)
		if not map then
			continue
		end
		local mine: { string } = {}
		for _, open in QuestSpawns.openObjectives(char.quests) do
			local key = QuestSpawns.liveKey(open.objective)
			local area, mapId = Areas.areaById(open.objective.area or "")
			if key and area and mapId == map and inside(area, x, z) then
				local want = wants[key]
				if not want then
					want = {
						key = key,
						objective = open.objective,
						area = area,
						map = map,
						level = open.level,
						left = 0,
						players = {},
						where = {},
					}
					wants[key] = want
				end
				want.level = math.max(want.level, open.level)
				want.left = math.max(want.left, open.objective.n - open.have)
				if not want.where[player] then
					want.where[player] = root.Position
					table.insert(want.players, player)
				end
				if not table.find(mine, key) then
					table.insert(mine, key)
				end
			end
		end
		keysOf[player] = mine
	end
	return wants, keysOf
end

-- Living targets of each want: all of them (the tracker) and those of at least the quest's level (the rule).
local function countLive(
	wants: { [string]: Want }
): ({ [string]: number }, { [string]: number }, { [string]: { Vector3 } })
	local all: { [string]: number } = {}
	local good: { [string]: number } = {}
	local spots: { [string]: { Vector3 } } = {}
	local byArea: { [string]: { Want } } = {}
	for key, want in wants do
		all[key], good[key], spots[key] = 0, 0, {}
		local list = byArea[want.area.id]
		if not list then
			list = {}
			byArea[want.area.id] = list
		end
		table.insert(list, want)
	end
	for _, monster in MonsterService.All() do
		if not monster:IsAlive() then
			continue
		end
		local areaId = monster.model:GetAttribute("AreaId")
		local list = if type(areaId) == "string" then byArea[areaId] else nil
		if not list then
			continue
		end
		for _, want in list do
			if QuestSpawns.liveMatches(want.objective, monster.def.id, monster.variant, areaId) then
				all[want.key] += 1
				if monster.stats.level >= want.level then
					good[want.key] += 1
				end
				table.insert(spots[want.key], monster:Position())
			end
		end
	end
	return all, good, spots
end

-- A free spot inside the area near one of the players: live.spread studs from the player and from every target there, on
-- ground a player can walk (bug 214: targets stood on top of the cliffs, counted as living and never reached).
local SPOT_TRIES = 24
local function spotFor(want: Want, taken: { Vector3 }): Vector3?
	local map = Maps.get(want.map)
	if not map then
		return nil
	end
	local spread = rules.live.spread
	for _ = 1, SPOT_TRIES do
		local player = want.players[rng:int(1, #want.players)]
		local from = want.where[player]
		local angle = rng:float(0, math.pi * 2)
		local distance = rng:float(spread, spread * 2)
		local wx, wz = from.X + math.cos(angle) * distance, from.Z + math.sin(angle) * distance
		local x, z = wx - map.offset.x, wz - map.offset.z
		if inside(want.area, x, z) and MapTerrain.walkable(want.map, x, z) then
			local free = true
			for _, at in taken do
				local dx, dz = at.X - wx, at.Z - wz
				if dx * dx + dz * dz < spread * spread * 0.5 then
					free = false
					break
				end
			end
			if free then
				return QuestSpawnService.WorldPoint(want.map, x, z, from.Y)
			end
		end
	end
	return nil
end

local function kindOf(want: Want): string?
	local kind = want.objective.monster
	if kind then
		return kind
	end
	local kinds: { string } = want.area.kinds or {}
	return if #kinds > 0 then kinds[rng:int(1, #kinds)] else nil
end

local function refill(wants: { [string]: Want }, good: { [string]: number }, spots: { [string]: { Vector3 } })
	for key, want in wants do
		local missing = QuestSpawns.desiredLive(want.left, #want.players) - good[key]
		local role: QuestSpawns.Role = if want.objective.variant == "elite"
				or want.objective.variant == "elite2"
			then "elite"
			else "normal"
		for _ = 1, math.min(missing, rules.live.perRefill) do
			local kind = kindOf(want)
			local at = kind and spotFor(want, spots[key])
			if not kind or not at then
				break
			end
			local level, variant = QuestSpawns.levelFor(want.level, role, rng:next())
			local monster = QuestSpawnService.Spawn({
				kind = kind,
				variant = variant :: any,
				level = level,
				at = at,
				attributes = { AreaId = want.area.id },
				key = key,
			})
			if not monster then
				return -- the budget is full
			end
			table.insert(spots[key], at)
		end
	end
end

-- Quest monsters nobody wanted for live.idle seconds go once they are out of the fight.
local function sweep(wants: { [string]: Want })
	local now = os.clock()
	for monster, entry in tracked do
		if not monster:IsAlive() then
			tracked[monster] = nil
		elseif entry.key then
			if wants[entry.key] then
				entry.wanted = now
			elseif now - entry.wanted > rules.live.idle and monster.state == "idle" then
				QuestSpawnService.Release(monster)
			end
		end
	end
end

local function publish(keysOf: { [Player]: { string } }, all: { [string]: number })
	for _, player in Players:GetPlayers() do
		if not PlayerStateService.HasState(player) then
			continue
		end
		local keys: { string } = keysOf[player] or {}
		table.sort(keys)
		local value: { [string]: number }? = nil
		local parts: { string } = {}
		for _, key in keys do
			value = value or {}
			local n = all[key] or 0
			(value :: { [string]: number })[key] = n
			table.insert(parts, `{key}={n}`)
		end
		local text = table.concat(parts, ",")
		if lastLive[player] ~= text then
			lastLive[player] = text
			PlayerStateService.Set(player, { "questLive" }, value)
		end
	end
end

local function step()
	local wants, keysOf = gatherWants()
	local all, good, spots = countLive(wants)
	refill(wants, good, spots)
	sweep(wants)
	publish(keysOf, all)
end

function QuestSpawnService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	MonsterService = registry.Get("MonsterService")
	SideQuestService = registry.Get("SideQuestService")
end

function QuestSpawnService.Start()
	if not ServerMode.isWorld() then
		return
	end
	Players.PlayerRemoving:Connect(function(player)
		lastLive[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(rules.live.refill)
			local ok, err = pcall(function()
				step()
			end)
			if not ok then
				log:error("quest population failed: %s", tostring(err))
			end
		end
	end)
end

return QuestSpawnService
