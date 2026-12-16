--!strict
-- Death and respawn (DESIGN §3.4). Nothing is lost. Respawn delay = RespawnBase + RespawnPerLevel x level
-- (halved by the "Fast Return" gamepass). "Respawn now" (Dragon Shards or Robux) skips the countdown.
-- S22: after the countdown the player chooses (RespawnChoice): "city" (the capital's spawn) or "here" (where
-- they fell; Logic/Respawn handles dungeons, falls under the map and blocked spots). No choice within
-- Config.DeathChoiceTimeout seconds = the city. The character comes back with 1 HP, full mana and energy and
-- the respawn protection (StatusEffectService "respawnShield"). Death clears harmful effects.
-- S129: a death on a Blood Moon map during the event (Logic/BloodMoon.paidRespawnBlocked) has no paid (shards) or free
-- VIP skip and no "Fast Return" shortcut; a Robux respawn bought anyway is still honoured (the receipt never hangs).
-- BloodMoonService is taken lazily from the registry (S60 pattern; it does not depend on this service).
-- HUD R02 (hud.smierc, owner 2026-12-15: the choice at once): RespawnChoice during the countdown only PICKS the place
-- (`death.pick`, `death.picked`; the city until a pick); when the countdown ends (or a paid / VIP skip) the character
-- rises at the pick (Logic/Respawn.atCountdownEnd), unless a cleric of the group can resurrect it and nothing was picked:
-- then the choice stays open until `deadline` (the city) or until the cleric can no longer help. After the countdown
-- RespawnChoice respawns at once as before. The state also says who killed the character (`killer` = a monster's
-- Locale key, a player's display name or a "death.cause.*" key, `killerKind`, `killerLv`), where (`mapId`) and which
-- cleric of the group can help (`reviver` = { name, dist } in studs, refreshed every second). PartyService is taken
-- lazily from the registry like BloodMoonService.
-- Audit lochy-R01 P1 (owner 2026-12-15): a death in a running boss fight offers "Back to the fight" in place of the
-- dungeon entrance while the party has comebacks left (DungeonService.ReturnsLeft / TakeReturn, taken lazily): the
-- character stands up at the arena's entry with Config.Boss.returnHp of its health.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local BloodMoon = require(ReplicatedStorage.Shared.Logic.BloodMoon)

local Config = require(Shared.Config)
local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Respawn = require(Shared.Logic.Respawn)
local Skills = require(Shared.Data.Skills)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)
local Signal = require(ReplicatedStorage.Packages.Signal)
local Types = require(Shared.Types)

local log = Log.new("DeathService")

local DeathService = {
	Name = "DeathService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"ResourceService",
		"ZoneService",
		"WorldService",
		"MonetizationService",
		"StatusEffectService",
	},
	-- (player) after the character respawned.
	Respawned = Signal.new(),
}

local SPAWN_TAG = "SpawnPoint"

local PlayerStateService: any
local CharacterService: any
local ResourceService: any
local ZoneService: any
local WorldService: any
local MonetizationService: any
local StatusEffectService: any
local Registry: any
local BloodMoonService: any
local PartyService: any
local DungeonService: any

type Pending = {
	token: number,
	mapId: string,
	position: Vector3?,
	respawnAt: number, -- server time the choice opens
	deadline: number, -- server time the choice defaults to the city
	busy: boolean, -- a respawn is running
	bloodMoon: boolean, -- S129: died on a Blood Moon map during the event
	pick: Respawn.Choice, -- R02: where the character rises when the countdown ends (the city until a pick)
	picked: boolean, -- R02: the player picked (or paid to rise now): no waiting for a cleric
}

-- R02: the last attacker of each player (ResourceService.Damaged), named as the killer within KILLER_MEMORY s.
local KILLER_MEMORY = 15
local lastHit: { [Player]: { attacker: any, at: number } } = {}

local pending: { [Player]: Pending } = {}
local tokenCounter = 0

-- S129: lazily (never in Init).
local function bloodMoonService(): any
	if BloodMoonService == nil and Registry then
		local ok, service = pcall(Registry.Get, "BloodMoonService")
		BloodMoonService = if ok and service then service else false
	end
	return BloodMoonService or nil
end

-- R02: lazily (never in Init), like the Blood Moon.
local function partyService(): any
	if PartyService == nil and Registry then
		local ok, service = pcall(Registry.Get, "PartyService")
		PartyService = if ok and service then service else false
	end
	return PartyService or nil
end

-- Audit lochy-R01 P1: lazily (DungeonService never depends on this service).
local function dungeonService(): any
	if DungeonService == nil and Registry then
		local ok, service = pcall(Registry.Get, "DungeonService")
		DungeonService = if ok and service then service else false
	end
	return DungeonService or nil
end

-- P1: the party's comebacks left when `player` fell in a running boss fight on `mapId` (nil: none such fight).
local function returnsLeft(player: Player, mapId: string): number?
	local map = Maps.get(mapId)
	local service = if map and map.biome == "dungeon" then dungeonService() else nil
	return if service then service.ReturnsLeft(player) else nil
end

-- S129: whether a death on `mapId` now falls under the Blood Moon blocks.
local function bloodMoonDeath(mapId: string): boolean
	local service = bloodMoonService()
	return service ~= nil and BloodMoon.paidRespawnBlocked(service.IsActive(), mapId)
end

-- S129: `ignorePass` = the Blood Moon (the pass does not shorten the countdown).
function DeathService.RespawnDelay(player: Player, level: number, ignorePass: boolean?): number
	local delay = Config.RespawnBase + Config.RespawnPerLevel * level
	if not ignorePass and MonetizationService.HasPass(player, "fastRespawn") then
		delay *= Config.FastRespawnMultiplier
	end
	return delay
end

function DeathService.IsDead(player: Player): boolean
	return pending[player] ~= nil
end

-- Nearest spawn point of the map to `position` (falls back to the map's default spawn).
function DeathService.SpawnCFrame(mapId: string, position: Vector3?): CFrame
	-- Death in a boss dungeon: back in front of the dungeon entrance (DESIGN §3.4, §16).
	local map = Maps.get(mapId)
	if map and map.biome == "dungeon" then
		return WorldService.ResolveLocation(mapId, 0, 0, 0)
	end
	local best: BasePart? = nil
	local bestDistance = math.huge
	for _, instance in CollectionService:GetTagged(SPAWN_TAG) do
		if instance:IsA("BasePart") and instance:GetAttribute("MapId") == mapId then
			local distance = if position then (instance.Position - position).Magnitude else 0
			if distance < bestDistance then
				best = instance
				bestDistance = distance
			end
		end
	end
	if best then
		local spot = best.Position + Vector3.new(0, 3, 0)
		return CFrame.new(spot) * best.CFrame.Rotation
	end
	return WorldService.GetSpawnCFrame(mapId)
end

-- "Here" -------------------------------------------------------------------------------------------------

local function overlapParams(): OverlapParams
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	local world = Workspace:FindFirstChild("World")
	params.FilterDescendantsInstances = if world then { world } else {}
	params.RespectCanCollide = true
	return params
end

-- Whether a character can stand at this ground CFrame (from WorldService.GroundCFrame, 4 studs over the
-- ground): no water under the feet, no colliding map geometry in the body.
local function standable(at: CFrame): boolean
	local feet = at.Position - Vector3.new(0, 4, 0)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { Workspace.Terrain }
	params.IgnoreWater = false
	local hit = Workspace:Raycast(feet + Vector3.new(0, 6, 0), Vector3.new(0, -12, 0), params)
	if hit and hit.Material == Enum.Material.Water then
		return false
	end
	local body = CFrame.new(feet + Vector3.new(0, 3, 0))
	return #Workspace:GetPartBoundsInBox(body, Vector3.new(2, 4.5, 2), overlapParams()) == 0
end

-- Ground CFrame where the character fell, or a free spot within Config.RespawnSearchRadius, or nil when the
-- death spot is unusable (Logic/Respawn decides what that means).
local function placeHere(state: Pending): (Respawn.Place, CFrame?)
	local map = Maps.get(state.mapId)
	local position = state.position
	if not map or not position then
		return "spawnPoint", nil
	end
	local lx, lz = position.X - map.offset.x, position.Z - map.offset.z
	local inside = WorldService.IsInsideMap(state.mapId, position)
	local ground = WorldService.GroundCFrame(state.mapId, lx, lz)
	local belowFloor = position.Y < ground.Position.Y - 4 - 12
	local blocked = not standable(ground)
	local free: CFrame? = nil
	if inside and not belowFloor and blocked then
		for _, offset in Respawn.searchOffsets(Config.RespawnSearchRadius) do
			local candidate = WorldService.GroundCFrame(state.mapId, lx + offset[1], lz + offset[2])
			if
				WorldService.IsInsideMap(state.mapId, candidate.Position)
				and math.abs(candidate.Position.Y - ground.Position.Y) < 12
				and standable(candidate)
			then
				free = candidate
				break
			end
		end
	end
	local place: Respawn.Place = Respawn.place(map.biome, "here", {
		inside = inside,
		belowFloor = belowFloor,
		blocked = blocked,
		freeNearby = free ~= nil,
	})
	if place == "here" then
		return "here", free or ground
	end
	return place, nil
end

-- (map, CFrame, true when it is the death spot itself: the only paid place)
local function respawnCFrame(player: Player, state: Pending, choice: Respawn.Choice): (string, CFrame, boolean)
	if choice == "city" and not ServerMode.isWorld() then
		-- S127: no capital on an arena server: the own start point (ArenaHost through CharacterService)
		local at, map = CharacterService.SpawnOverride(player)
		if at then
			return map or ServerMode.homeMap(), at, false
		end
		return ServerMode.homeMap(), WorldService.GetSpawnCFrame(ServerMode.homeMap()), false
	end
	if choice == "city" then
		return Config.StartingMap, WorldService.GetSpawnCFrame(Config.StartingMap), false
	end
	local place, at = placeHere(state)
	if place == "here" and at then
		return state.mapId, at, true
	end
	-- Dungeons (entrance) and unusable spots (nearest spawn point) both come from SpawnCFrame.
	return state.mapId, DeathService.SpawnCFrame(state.mapId, state.position), false
end

-- Killer and cleric (HUD R02) ---------------------------------------------------------------------------------

export type Killer = { killer: string, killerKind: string, killerLv: number? }

-- Who killed the player: the last attacker (a monster: its Locale name key and level; a player: the display name and
-- level) when it hit within KILLER_MEMORY s, else the cause of `source` (Logic/Respawn.causeKey: fall, poison, ...).
local function killerOf(player: Player, source: string): Killer
	local hit = lastHit[player]
	lastHit[player] = nil
	if hit and not Respawn.causeOnly(source) and os.clock() - hit.at <= KILLER_MEMORY then
		local attacker = hit.attacker
		if typeof(attacker) == "Instance" and attacker:IsA("Player") and attacker ~= player then
			local character: Types.CharacterData? = PlayerStateService.GetCharacter(attacker)
			return {
				killer = attacker.DisplayName,
				killerKind = "player",
				killerLv = if character then character.level else nil,
			}
		end
		local model = if type(attacker) == "table" then (attacker :: any).model else nil
		if typeof(model) == "Instance" then
			local key = model:GetAttribute("NameKey")
			local level = model:GetAttribute("Level")
			if type(key) == "string" then
				return {
					killer = key,
					killerKind = "monster",
					killerLv = if type(level) == "number" then level else nil,
				}
			end
		end
	end
	return { killer = Respawn.causeKey(source), killerKind = "cause" }
end

-- The resurrection skill on a hotbar (nil without one).
local function resurrectOn(hotbar: { [string]: string }?): Skills.SkillDef?
	if not hotbar then
		return nil
	end
	for _, skillId in hotbar do
		local def = Skills.get(skillId)
		if def and def.type == "resurrect" then
			return def
		end
	end
	return nil
end

-- R02 (hud.smierc P3): the nearest living ally (party / help group) with a ready resurrection on the bar within twice
-- its range of the death spot (it can still walk up): its display name and distance in studs, nil without one.
local function reviverOf(player: Player, state: Pending): (string?, number?)
	local party = partyService()
	local position = state.position
	if not party or not position then
		return nil, nil
	end
	local now = Workspace:GetServerTimeNow()
	local bestName: string?, bestDistance: number? = nil, nil
	for _, ally in party.Allies(player) do
		if
			ally ~= player
			and party.AreAllies(player, ally)
			and not pending[ally]
			and not ResourceService.IsDead(ally)
		then
			local character: Types.CharacterData? = PlayerStateService.GetCharacter(ally)
			local skill = character and resurrectOn(character.hotbar)
			local readyAt = skill and PlayerStateService.Get(ally, { "skills", "cd", skill.id })
			local model = ally.Character
			local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
			if skill and root and (type(readyAt) ~= "number" or readyAt <= now) then
				local distance = (root.Position - position).Magnitude
				if distance <= (skill.range or 30) * 2 and (bestDistance == nil or distance < bestDistance) then
					bestName, bestDistance = ally.DisplayName, distance
				end
			end
		end
	end
	return bestName, bestDistance
end

-- Respawn ------------------------------------------------------------------------------------------------

local function respawn(player: Player, token: number, choice: Respawn.Choice, price: number?)
	local state = pending[player]
	if not state or state.token ~= token or state.busy then
		return
	end
	state.busy = true
	-- P1: "Back to the fight" in a running boss fight (one of the party's comebacks), else as before
	local comeback: CFrame? = nil
	if choice == "here" and returnsLeft(player, state.mapId) then
		comeback = dungeonService().TakeReturn(player)
	end
	local mapId, at, deathSpot = respawnCFrame(player, state, choice)
	if comeback then
		mapId, at, deathSpot = state.mapId, comeback, false
	end
	-- "Here" is paid only when it really is the death spot (respawnCFrame falls back to free places).
	if deathSpot and price and price > 0 then
		local paid = false
		local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
			if gold >= price then
				paid = true
				return gold - price
			end
			return gold
		end)
		if paid then
			Analytics.gold(player, -price, balance, "respawnHere")
		else
			-- Spent meanwhile (trade, auction): the free city instead.
			mapId, at = Config.StartingMap, WorldService.GetSpawnCFrame(Config.StartingMap)
		end
	end
	pending[player] = nil
	if PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "death" }, nil)
	end
	if PlayerStateService.GetPhase(player) ~= "playing" then
		return
	end
	-- 1 HP, full mana and energy; the protection comes once the new model stands in the world.
	ResourceService.Revive(player)
	if comeback then
		local full = ResourceService.Get(player) -- Revive restored it
		ResourceService.SetHp(player, math.max(1, math.floor(full * Config.Boss.returnHp)))
	else
		ResourceService.SetHp(player, 1)
	end
	CharacterService.Respawn(player, at, mapId)
	StatusEffectService.ApplyRespawnShield(player)
	log:info("%s respawned (%s) on %s", player.Name, choice, mapId)
	DeathService.Respawned:Fire(player)
end

-- Gold for rising at `choice` (only "here" costs, Logic/Respawn.hereCost).
local function priceOf(player: Player, state: Pending, choice: Respawn.Choice): number
	if choice ~= "here" then
		return 0
	end
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	return Respawn.hereCost(if character then character.level else 1, (Maps.get(state.mapId) or {} :: any).biome)
end

-- R02: the countdown is over (or skipped): rise at the pick, or keep waiting for a cleric (Logic/Respawn).
local function onCountdownEnd(player: Player, token: number)
	local state = pending[player]
	if not state or state.token ~= token or state.busy then
		return
	end
	local left = state.respawnAt - Workspace:GetServerTimeNow()
	if left > 0.05 then
		task.delay(left, onCountdownEnd, player, token)
		return
	end
	local reviver = reviverOf(player, state)
	if Respawn.atCountdownEnd(state.picked, reviver ~= nil) == "rise" then
		respawn(player, token, state.pick, priceOf(player, state, state.pick))
	end
end

-- R02: while dead, every second: the cleric line (`death.reviver`), and once the countdown is over a rise when the
-- cleric the player waited for can no longer help.
local function watchDead(player: Player, token: number)
	local shown = ""
	while true do
		local state = pending[player]
		if not state or state.token ~= token or state.busy then
			return
		end
		local name, distance = reviverOf(player, state)
		local key = if name and distance then `{name}|{math.floor(distance + 0.5)}` else ""
		if key ~= shown and PlayerStateService.HasState(player) and PlayerStateService.Get(player, { "death" }) then
			shown = key
			PlayerStateService.Set(
				player,
				{ "death", "reviver" },
				if name and distance then { name = name, dist = math.floor(distance + 0.5) } else nil
			)
		end
		if name == nil and Workspace:GetServerTimeNow() >= state.respawnAt then
			onCountdownEnd(player, token)
		end
		task.wait(1)
	end
end

-- No choice in time: the city.
local function onDeadline(player: Player, token: number)
	local state = pending[player]
	if not state or state.token ~= token then
		return
	end
	local left = state.deadline - Workspace:GetServerTimeNow()
	if left > 0.05 then
		task.delay(left, onDeadline, player, token)
		return
	end
	respawn(player, token, "city")
end

-- Opens the choice now (paid respawn) and moves the deadline.
local function openChoice(player: Player, state: Pending)
	local now = Workspace:GetServerTimeNow()
	state.respawnAt = math.min(state.respawnAt, now)
	state.deadline = now + Config.DeathChoiceTimeout
	state.picked = true -- R02: paid to rise now: no waiting for a cleric
	PlayerStateService.Set(player, { "death", "respawnAt" }, state.respawnAt)
	PlayerStateService.Set(player, { "death", "deadline" }, state.deadline)
	PlayerStateService.Set(player, { "death", "picked" }, true)
	task.spawn(onCountdownEnd, player, state.token)
end

local function onDied(player: Player, source: string)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character or pending[player] then
		return
	end
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	if humanoid and humanoid.Health > 0 then
		humanoid.Health = 0
	end
	StatusEffectService.CleanseOnDeath(player)

	tokenCounter += 1
	local token = tokenCounter
	local zone = ZoneService.GetZone(player)
	local mapId = if zone then zone.map else character.location.map
	local blocked = bloodMoonDeath(mapId)
	local delay = DeathService.RespawnDelay(player, character.level, blocked)
	local now = Workspace:GetServerTimeNow()
	local state: Pending = {
		token = token,
		mapId = mapId,
		position = if root then root.Position else nil,
		respawnAt = now + delay,
		deadline = now + delay + Config.DeathChoiceTimeout,
		busy = false,
		bloodMoon = blocked,
		pick = "city",
		picked = false,
	}
	pending[player] = state
	local killer = killerOf(player, source)
	PlayerStateService.Set(player, { "death" }, {
		diedAt = now,
		respawnAt = state.respawnAt,
		deadline = state.deadline,
		cost = Config.RespawnNowCost,
		dungeon = (Maps.get(state.mapId) or {} :: any).biome == "dungeon",
		hereCost = Respawn.hereCost(character.level, (Maps.get(state.mapId) or {} :: any).biome),
		bloodMoon = if blocked then true else nil,
		-- R02 (hud.smierc): the pick, who killed and where
		pick = state.pick,
		picked = false,
		killer = killer.killer,
		killerKind = killer.killerKind,
		killerLv = killer.killerLv,
		mapId = mapId,
	})
	log:info("%s died (%s), rises in %.1f s", player.Name, source, delay)
	QuestEvents.fire(player, "death", { source = source }) -- owner 2026-12-09: the statistics book counts deaths
	task.delay(delay, onCountdownEnd, player, token)
	task.delay(delay + Config.DeathChoiceTimeout, onDeadline, player, token)
	task.spawn(watchDead, player, token)
end

-- RespawnChoice(choice): "city" or "here". R02: during the countdown it picks the place to rise at when it ends;
-- afterwards (waiting for a cleric, or past a refused pick) it respawns there at once.
local function onChoice(player: Player, choice: string): (boolean, string?)
	local state = pending[player]
	if not state then
		return false, "death.error.notDead"
	end
	if choice ~= "city" and choice ~= "here" then
		return false, "error.badRequest"
	end
	if state.busy then
		return false, "error.wrongPhase"
	end
	local price = priceOf(player, state, choice :: Respawn.Choice)
	if price > 0 then
		local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
		if not character or (character.gold or 0) < price then
			return false, "death.error.gold"
		end
	end
	if Workspace:GetServerTimeNow() < state.respawnAt - 0.25 then
		-- R02: picked ahead; the countdown's end rises here (onCountdownEnd)
		state.pick = choice :: Respawn.Choice
		state.picked = true
		PlayerStateService.Set(player, { "death", "pick" }, state.pick)
		PlayerStateService.Set(player, { "death", "picked" }, true)
		return true, nil
	end
	task.spawn(respawn, player, state.token, choice :: Respawn.Choice, price)
	return true, nil
end

-- Revives a dead player where they fell with `hpPct` % health (Cleric Resurrection). Skips the timer and the
-- choice; the resurrected player gets the same respawn protection.
function DeathService.Revive(player: Player, hpPct: number): boolean
	local state = pending[player]
	if not state or state.busy then
		return false
	end
	state.busy = true
	pending[player] = nil
	if PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "death" }, nil)
	end
	ResourceService.Revive(player)
	local at = if state.position then CFrame.new(state.position + Vector3.new(0, 3, 0)) else nil
	task.spawn(function()
		local maxHp = ResourceService.Get(player)
		ResourceService.SetHp(player, maxHp * math.clamp(hpPct, 1, 100) / 100)
		CharacterService.Respawn(player, at or DeathService.SpawnCFrame(state.mapId, nil), state.mapId)
		StatusEffectService.ApplyRespawnShield(player)
		DeathService.Respawned:Fire(player)
	end)
	return true
end

-- S126: brings a dead player back at once at `at` on `mapId` with full health (a ranked arena fighter who died past
-- the 1 HP filter: a reset, a fall into the void). No timer, no choice and no respawn protection (the match decides).
function DeathService.Recall(player: Player, mapId: string, at: CFrame): boolean
	local state = pending[player]
	if not state or state.busy then
		return false
	end
	state.busy = true
	pending[player] = nil
	if PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "death" }, nil)
	end
	ResourceService.Revive(player)
	task.spawn(function()
		CharacterService.Respawn(player, at, mapId)
		DeathService.Respawned:Fire(player)
	end)
	return true
end

-- Kills the active character through the normal death flow (/kill me, /die). Removes the respawn protection
-- first, otherwise the damage filter would stop it. S61: math.huge, so reductions and shields cannot leave HP (they
-- subtract or multiply by at most 0.25..1, never 0 x inf); a duel still leaves its duelist 1 HP.
function DeathService.Kill(player: Player)
	StatusEffectService.BreakRespawnShield(player)
	local wasGod = ResourceService.IsGod(player)
	ResourceService.SetGod(player, false)
	ResourceService.Damage(player, math.huge, "admin")
	ResourceService.SetGod(player, wasGod)
end

local function respawnNow(player: Player): (boolean, string?)
	local state = pending[player]
	if not state then
		return false, "death.error.notDead"
	end
	if Workspace:GetServerTimeNow() >= state.respawnAt then
		return false, "death.error.alreadyOpen"
	end
	if state.bloodMoon then
		return false, "death.error.bloodMoon"
	end
	local account: Types.AccountData? = PlayerStateService.Get(player, { "account" })
	if not account or account.dragonShards < Config.RespawnNowCost then
		return false, "death.error.noShards" -- W28: the death screen offers "Top up" next to it
	end
	-- W28: checked and paid in one step (no yield between), the only respawn skip for a price
	local total = PlayerStateService.Update(player, { "account", "dragonShards" }, function(shards: number)
		return shards - Config.RespawnNowCost
	end)
	Analytics.shards(player, -Config.RespawnNowCost, total, "respawn")
	openChoice(player, state)
	return true, nil
end

-- S121: the VIP free instant respawn (VipService): opens the choice like RespawnNow, refusing like
-- RespawnNow (not dead, countdown already over). S129: refused for a Blood Moon death before VipService spends the day's
-- respawn.
function DeathService.SkipCountdown(player: Player): (boolean, string?)
	local state = pending[player]
	if not state then
		return false, "death.error.notDead"
	end
	if Workspace:GetServerTimeNow() >= state.respawnAt then
		return false, "death.error.alreadyOpen"
	end
	if state.bloodMoon then
		return false, "death.error.bloodMoon"
	end
	openChoice(player, state)
	return true, nil
end

function DeathService.Init(registry)
	Registry = registry
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	ResourceService = registry.Get("ResourceService")
	ZoneService = registry.Get("ZoneService")
	WorldService = registry.Get("WorldService")
	MonetizationService = registry.Get("MonetizationService")
	StatusEffectService = registry.Get("StatusEffectService")
end

function DeathService.Start()
	ResourceService.Died:Connect(onDied)
	Net.Handle("RespawnNow", respawnNow)
	Net.Handle("RespawnChoice", onChoice)
	-- R02: the last attacker, named on the death screen (killerOf)
	ResourceService.Damaged:Connect(function(player: Player, dealt: number, _source: string, attacker: any)
		if attacker ~= nil and dealt > 0 then
			lastHit[player] = { attacker = attacker, at = os.clock() }
		end
	end)

	CharacterService.CharacterLeaving:Connect(function(player: Player)
		pending[player] = nil
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "death" }, nil)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		pending[player] = nil
		lastHit[player] = nil
	end)
end

return DeathService
