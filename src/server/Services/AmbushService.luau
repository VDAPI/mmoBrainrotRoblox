--!strict
-- Q-zasadzki (2026-12-16, docs/zespol/questy/R01/zabij.md "Zasadzka"; rules Logic/Ambush, numbers Data/AmbushRules): the
-- fights of the ambushes on escorts. CompanionService stops the escorted body (a wagon or the companion itself) at an
-- ambush point and joins its player to the fight of that point (one per quest ambush and server: two players escorting
-- together share it, its waves sized by every player near). Each wave jumps out of cover on both sides of the road
-- (cover pieces shown while a player's escort has the point ahead: ShowCovers), the first foe of each side shouting
-- (AmbushCry, said in a bubble by CompanionController in the player's language). Raiders (Logic/Ambush.raiders) go
-- for the nearest escorted body (Monster.Decoy: they walk to it and strike it, never the players) until a player hits
-- them; the others attack the players. CompanionService polls its player's fight (Poll: the fight and the raider blows
-- on its body since the last poll) and leaves it when its body falls or its player is away too long (Leave); once
-- nobody is left the foes leave. A won fight with `scout` sends one more foe running towards its camp.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Ambush = require(Shared.Logic.Ambush)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local QuestWagon = require(script.Parent.Parent.World.QuestWagon)
local Rng = require(Shared.Logic.Rng)

local log = Log.new("AmbushService")

local AmbushService = {
	Name = "AmbushService",
	Deps = { "PlayerStateService", "QuestSpawnService", "CombatService", "ResourceService" },
}

local PlayerStateService: any
local QuestSpawnService: any
local CombatService: any
local ResourceService: any

local R = Ambush.Rules
local TICK = 0.25
local LEASH = 90
local CRY_RANGE = 110
local STAGGER = 0.18 -- seconds between two foes of a wave jumping out
local DECOY_HOLD = 1 -- seconds a raider's decoy lasts (refreshed every tick)
local SHOT_LANDS = 0.6 -- seconds from an ally's shot (the draw and the flight on the clients) to its damage
local LINGER = 10 -- seconds a won fight waits for its players to poll it

-- The escorted body of a player in a fight.
export type Body = {
	position: () -> Vector3?, -- nil = gone for now
	radius: number, -- raiders stand this far from its centre
	ally: (() -> Model?)?, -- 2026-12-31: the companion that fights beside it (R.ally)
}

export type Spec = {
	quest: string,
	level: number,
	map: string,
	def: Ambush.Def,
	centre: Vector3, -- world, on the ground at the ambush point
	dir: Vector3, -- the road's flat direction there
	covers: { Vector3 }, -- world ground points of its cover pieces
}

-- `left` = foes of the wave still up, `aim` = where the player's ally shot last
export type Status = { fight: Ambush.Fight, blows: number, left: number, aim: Vector3? }

type Foe = { monster: any, raider: boolean, nextBlow: number, slot: number, byAlly: number }

type Member = { body: Body, blows: number, nextShot: number, aim: Vector3? }

type Fight = {
	key: string,
	spec: Spec,
	state: Ambush.Fight,
	members: { [Player]: Member },
	foes: { Foe },
	pending: number, -- foes of the wave still to jump out (staggered)
	wonAt: number?,
}

local fights: { [string]: Fight } = {}
local rng = Rng.new()
local coverFolder: Folder? = nil
-- cover pieces by ambush key: the models and the players whose escort shows them
local covers: { [string]: { models: { Model }, players: { [Player]: boolean } } } = {}

local function rootOf(player: Player): BasePart?
	local model = player.Character
	return model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function flat(a: Vector3, b: Vector3): number
	return Vector3.new(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

-- The living players within `radius` of `centre` (helpers without the quest count too).
local function playersNear(centre: Vector3, radius: number): { Player }
	local out = {}
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if root and not ResourceService.IsDead(player) and flat(root.Position, centre) <= radius then
			table.insert(out, player)
		end
	end
	return out
end

local function cry(f: Fight, monster: any, key: string)
	if not monster.model then
		return
	end
	for _, player in playersNear(f.spec.centre, CRY_RANGE) do
		Net.Fire(player, "AmbushCry", monster.model, key)
	end
end

local function cryKey(def: Ambush.Def): string?
	local count = def.cry and (Ambush.CRIES :: any)[def.cry]
	if not count then
		return nil
	end
	return `ambush.cry.{def.cry}{rng:int(1, count)}`
end

local function coverModel(f: Fight, i: number): Model?
	local entry = covers[f.key]
	if not entry or #entry.models == 0 then
		return nil
	end
	return entry.models[((i - 1) % #entry.models) + 1]
end

local function targetsOf(f: Fight): { Player }
	local out = {}
	for player in f.members do
		if player.Parent ~= nil and not ResourceService.IsDead(player) then
			table.insert(out, player)
		end
	end
	return out
end

-- The lowest level among the fight's players (nil = none known): the foes are theirs to beat.
local function levelOf(f: Fight): number?
	local low: number? = nil
	for player in f.members do
		local char = PlayerStateService.HasState(player) and PlayerStateService.GetCharacter(player)
		if char then
			low = math.min(low or char.level, char.level)
		end
	end
	return low
end

-- One foe jumps out from behind cover piece `i`.
local function spawnFoe(f: Fight, i: number, raider: boolean, size: number, shout: boolean)
	local spec = f.spec
	local flatCentre = { x = spec.centre.X, z = spec.centre.Z }
	local flatCovers = {}
	for _, c in spec.covers do
		table.insert(flatCovers, { x = c.X, z = c.Z })
	end
	local at = Ambush.spawnAt(flatCovers, flatCentre, i)
	local y = spec.covers[((i - 1) % #spec.covers) + 1].Y
	local monster = QuestSpawnService.Spawn({
		kind = spec.def.monster,
		variant = "normal",
		level = Ambush.levelFor(spec.level, rng:next(), levelOf(f)),
		at = Vector3.new(at.x, y + 3, at.z),
		attributes = { GroupSize = math.min(4, size), AmbushFoe = true },
	})
	if not monster then
		return
	end
	monster.home = spec.centre
	monster.leashRange = LEASH
	table.insert(f.foes, { monster = monster, raider = raider, nextBlow = 0, slot = i, byAlly = 0 })
	local cover = coverModel(f, i)
	if cover then
		QuestWagon.burst(cover)
	end
	-- the leap out of cover, towards the road
	if monster.root then
		monster.root.CFrame =
			CFrame.lookAt(monster.root.Position, Vector3.new(spec.centre.X, monster.root.Position.Y, spec.centre.Z))
	end
	if monster.humanoid then
		monster.humanoid.Jump = true
	end
	local targets = targetsOf(f)
	if #targets > 0 then
		-- raiders chase too (a decoy only steers a chasing monster), but walk to the body instead
		monster:AddThreat(targets[rng:int(1, #targets)], 0)
	end
	if shout then
		local key = cryKey(spec.def)
		if key then
			cry(f, monster, key)
		end
	end
end

local function spawnWave(f: Fight)
	local helpers = #playersNear(f.spec.centre, R.wave.near)
	local size = Ambush.waveSize(math.max(1, helpers))
	local raiders = Ambush.raiders(size)
	-- start on another cover each wave so the sides take turns
	local offset = (f.state.wave - 1) * 3
	f.pending += size
	for i = 1, size do
		task.delay((i - 1) * STAGGER, function()
			f.pending = math.max(0, f.pending - 1)
			if fights[f.key] ~= f or f.wonAt then
				return
			end
			-- the first foe of each side shouts
			spawnFoe(f, i + offset, i <= raiders, size, i <= 2)
		end)
	end
end

local function release(f: Fight)
	for _, foe in f.foes do
		QuestSpawnService.Release(foe.monster)
	end
	table.clear(f.foes)
end

local function finish(f: Fight)
	release(f)
	if fights[f.key] == f then
		fights[f.key] = nil
	end
end

local function living(f: Fight): number
	local n = 0
	for i = #f.foes, 1, -1 do
		if f.foes[i].monster:IsAlive() then
			n += 1
		else
			table.remove(f.foes, i)
		end
	end
	return n
end

-- The scout of a won ambush runs off towards its camp and leaves.
local function sendScout(f: Fight)
	local spec = f.spec
	local point = spec.def.scout
	if not point then
		return
	end
	local camp = QuestSpawnService.WorldPoint(spec.map, point.x, point.z, spec.centre.Y)
	if not camp then
		return
	end
	-- out of the cover piece nearest the camp
	local best, bestDist = spec.covers[1], math.huge
	for _, c in spec.covers do
		local d = flat(c, camp)
		if d < bestDist then
			best, bestDist = c, d
		end
	end
	local monster = QuestSpawnService.Spawn({
		kind = spec.def.monster,
		variant = "normal",
		level = spec.level,
		at = best + Vector3.new(0, 3, 0),
		attributes = { AmbushScout = true },
	})
	if not monster then
		return
	end
	local away = Vector3.new(camp.X - best.X, 0, camp.Z - best.Z)
	local dir = if away.Magnitude > 1 then away.Unit else Vector3.new(1, 0, 0)
	monster.home = best + dir * math.min(R.flee.studs, away.Magnitude)
	monster:StartReturn()
	if monster.humanoid then
		monster.humanoid.WalkSpeed = math.max(monster.humanoid.WalkSpeed, 20)
	end
	cry(f, monster, `ambush.scout.{spec.def.cry or "bandit"}`)
	task.delay(R.flee.seconds, function()
		QuestSpawnService.Release(monster)
	end)
end

-- The nearest escorted body of the fight to `position` (its member's player and where it stands).
local function nearestBody(f: Fight, position: Vector3): (Player?, Vector3?, number)
	local best: Player?, at: Vector3?, radius = nil, nil, 0
	local bestDist = math.huge
	for player, member in f.members do
		local p = member.body.position()
		if p then
			local d = flat(p, position)
			if d < bestDist then
				best, at, radius, bestDist = player, p, member.body.radius, d
			end
		end
	end
	return best, at, radius
end

-- Raiders: to their body and strike it; a raider a player hit fights the players from then on.
local function stepRaiders(f: Fight, now: number)
	for _, foe in f.foes do
		local monster = foe.monster
		if not foe.raider or not monster:IsAlive() then
			continue
		end
		local hurt = 0
		for _, dealt in monster.damageBy do
			hurt += dealt
		end
		if hurt > foe.byAlly + 0.5 then -- (an ally's arrows do not pull it off the body)
			foe.raider = false
			monster.decoyAt, monster.decoyUntil = nil, nil
			continue
		end
		local owner, body, radius = nearestBody(f, monster:Position())
		if not owner or not body then
			continue
		end
		if monster.state ~= "chase" then
			monster:AddThreat(owner, 0)
		end
		-- each raider its own spot around the body
		local angle = foe.slot * 2.39996
		local spot = body + Vector3.new(math.cos(angle) * (radius + 1.5), 0, math.sin(angle) * (radius + 1.5))
		monster:Decoy(spot, DECOY_HOLD)
		if flat(monster:Position(), body) <= radius + R.body.reach and now >= foe.nextBlow then
			foe.nextBlow = now + R.body.hitEvery
			local member = f.members[owner]
			if member then
				member.blows += 1
			end
			local root = monster.root
			if root then
				root.CFrame = CFrame.lookAt(root.Position, Vector3.new(body.X, root.Position.Y, body.Z))
			end
			-- the regular blow's draw (the clients pose it: CombatFxController "aw")
			pcall(CombatService.MonsterWindup, monster, owner, 0.35)
		end
	end
end

-- 2026-12-31 (owner: "maybe Mira could help me beat them"): the companion beside the body shoots at the foes, the
-- raiders first, then the nearest. The damage is its player's (credit, EXP and loot, like a pet's).
local function stepAllies(f: Fight, now: number)
	for player, member in f.members do
		local figure = if member.body.ally then member.body.ally() else nil
		local root = figure and figure:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not figure or not root or now < member.nextShot then
			continue
		end
		local best: Foe?, bestRank = nil, math.huge
		for _, foe in f.foes do
			if foe.monster:IsAlive() then
				local d = flat(foe.monster:Position(), root.Position)
				local rank = if foe.raider then d - R.ally.range else d
				if d <= R.ally.range and rank < bestRank then
					best, bestRank = foe, rank
				end
			end
		end
		if not best then
			continue
		end
		local foe = best :: Foe
		local monster = foe.monster
		member.nextShot = now + R.ally.every
		member.aim = monster:Position()
		for _, near in playersNear(root.Position, CRY_RANGE) do
			Net.Fire(near, "CompanionShot", figure, monster.model)
		end
		task.delay(SHOT_LANDS, function()
			if not monster:IsAlive() or player.Parent == nil then
				return
			end
			-- booked first: the blow may kill it and end the wave
			local amount = math.max(1, math.floor(monster.stats.maxHp * R.ally.share + 0.5))
			foe.byAlly += amount
			local at = monster:Position()
			local entity = monster.entity
			local dealt = monster:TakeDamage(amount, player)
			if dealt > 0 and entity then
				CombatService.QueueFx(at, { k = "dmg", e = entity.id, a = dealt, dot = true })
			end
		end)
	end
end

local function step()
	local now = os.clock()
	for key, f in table.clone(fights) do
		for player in table.clone(f.members) do
			if player.Parent == nil then
				f.members[player] = nil
			end
		end
		if f.wonAt then
			if now - f.wonAt > LINGER or next(f.members) == nil then
				fights[key] = nil
			end
			continue
		end
		if next(f.members) == nil then
			finish(f)
			continue
		end
		local state, event, stale = Ambush.stepFight(f.state, now, living(f) + f.pending)
		f.state = state
		if stale then
			release(f)
		end
		if event == "wave" then
			spawnWave(f)
		elseif event == "won" then
			f.wonAt = now
			release(f)
			sendScout(f)
		end
		stepRaiders(f, now)
		stepAllies(f, now)
	end
end

-- Joins `player` (its escorted body `body`) to the fight of ambush `key`, starting it. False when it cannot run.
function AmbushService.Join(key: string, player: Player, spec: Spec, body: Body): boolean
	local f: Fight? = fights[key]
	if f and f.wonAt then
		-- the last one was just won: a player arriving late starts a fresh one
		fights[key] = nil
		f = nil
	end
	if not f then
		if #spec.covers == 0 then
			return false
		end
		f = {
			key = key,
			spec = spec,
			state = Ambush.newFight(spec.def.waves),
			members = {},
			foes = {},
			pending = 0,
			wonAt = nil,
		}
		fights[key] = f
	end
	(f :: Fight).members[player] = { body = body, blows = 0, nextShot = os.clock() + R.ally.every }
	return true
end

-- The player's fight of `key` (nil = none or not in it) and the raider blows on its body since the last poll. A won
-- fight is reported once, then the player is out of it.
function AmbushService.Poll(key: string, player: Player): Status?
	local f = fights[key]
	local member = f and f.members[player]
	if not f or not member then
		return nil
	end
	local blows = member.blows
	member.blows = 0
	if f.wonAt then
		f.members[player] = nil
	end
	return {
		fight = f.state,
		blows = blows,
		left = if f.wonAt then 0 else living(f) + f.pending,
		aim = member.aim,
	}
end

-- The state of the fight of `key` (nil = none running).
function AmbushService.State(key: string): Ambush.Fight?
	local f = fights[key]
	return if f then f.state else nil
end

-- The player leaves the fight of `key` (its body fell, it went away, the escort ended); the last one out ends it.
function AmbushService.Leave(key: string, player: Player)
	local f = fights[key]
	if not f then
		return
	end
	f.members[player] = nil
	if next(f.members) == nil and not f.wonAt then
		finish(f)
	end
end

-- Cover --------------------------------------------------------------------------------------------------------------

-- Shows the cover pieces of ambush `key` (world ground points) while `player`'s escort has it ahead.
function AmbushService.ShowCovers(key: string, player: Player, points: { Vector3 }, kind: string)
	local entry = covers[key]
	if not entry then
		local models = {}
		if coverFolder then
			for i, point in points do
				table.insert(models, QuestWagon.cover(coverFolder, point, kind, i))
			end
		end
		entry = { models = models, players = {} }
		covers[key] = entry
	end
	(entry :: any).players[player] = true
end

-- `player`'s escort no longer needs the cover of `key`; the last one gone removes it.
function AmbushService.HideCovers(key: string, player: Player)
	local entry = covers[key]
	if not entry then
		return
	end
	entry.players[player] = nil
	if next(entry.players) == nil then
		for _, model in entry.models do
			model:Destroy()
		end
		covers[key] = nil
	end
end

-- Admin / tests: the fights running now.
function AmbushService.List(): { { key: string, wave: number, waves: number, foes: number, players: number } }
	local out = {}
	for key, f in fights do
		local n = 0
		for _ in f.members do
			n += 1
		end
		table.insert(out, { key = key, wave = f.state.wave, waves = f.state.waves, foes = #f.foes, players = n })
	end
	return out
end

function AmbushService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	QuestSpawnService = registry.Get("QuestSpawnService")
	CombatService = registry.Get("CombatService")
	ResourceService = registry.Get("ResourceService")
end

function AmbushService.Start()
	local world = Workspace:WaitForChild("World")
	local folder = Instance.new("Folder")
	folder.Name = "AmbushCover"
	folder.Parent = world
	coverFolder = folder
	Players.PlayerRemoving:Connect(function(player: Player)
		for key, f in fights do
			if f.members[player] then
				AmbushService.Leave(key, player)
			end
		end
		for key, entry in table.clone(covers) do
			if entry.players[player] then
				AmbushService.HideCovers(key, player)
			end
		end
	end)
	task.spawn(function()
		while true do
			task.wait(TICK)
			local ok, err = pcall(function()
				step()
			end)
			if not ok then
				log:error("ambush fights failed: %s", tostring(err))
			end
		end
	end)
end

return AmbushService
