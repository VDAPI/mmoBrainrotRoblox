--!strict
-- Monster spawners and the AI loop (DESIGN §15.1, ARCHITECTURE §7).
--   * spawners come from Data/Spawns (per map), positions relative to the map offset; since S19 every
--     spawner is a group of 1–4 (Logic/AreaSpawns) that spawns, fights and respawns together: hitting or
--     aggroing one member pulls the whole group, the group comes back its respawn window (AreaSpawns.RESPAWN /
--     the area profile) after its last death: whole when none lives, else the missing members join the living ones
--     once they are out of the fight (2026-12-09); a group of an area rolls a fresh place in its area, size and
--     members every spawn (2026-12-09, owner); members that can no longer be fought (fallen under the world, idle far
--     from the group, model gone) are removed; models carry GroupId / GroupSize (living members) for the client's
--     group rings
--   * S6 budget (Logic/MonsterBudget, Config.MonsterBudget): a spawner wakes (spawns, thinks) near a player, the
--     nearest groups first while the budget lasts, and sleeps when every player is far or nearer ones need the room;
--     an idle sleeping group is removed after sleepDespawn s (at once when the awake ones need room) and spawns fresh on
--     the next wake; a fresh group appears out of the players' view when it can (a roaming one picks a hidden spot, a
--     fixed one waits up to hideWait s); at most spawnsPerTick monsters per pass; the cap follows the AI pass's time
--   * AI ticks at Combat.aiTickRate per monster, staggered across frames
--   * Config.MaxActiveMonsters caps the number of live monsters on the server (SpawnAt refuses past it)
--   * open world (Data/WorldLayout, Logic/GroundSpawns; the spawners carry `role` only then): a hunting ground's
--     packs walk their loop together (the first member in front), camps and ambushes wait at their posts, a fight with
--     one side of an ambush pulls the other, and the ground's groups roll their sizes from its own weights
-- Combat resolution (attacks, abilities, rewards) is plugged in by CombatService via SetCombatHandlers.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local AreaSpawns = require(Shared.Logic.AreaSpawns)
local AshenPatrol = require(Shared.Logic.AshenPatrol)
local GroundSpawns = require(Shared.Logic.GroundSpawns)
local Combat = require(Shared.Data.Combat)
local Config = require(Shared.Config)
local FrostPacks = require(Shared.Logic.FrostPacks)
local GroupSpots = require(Shared.Logic.GroupSpots)
local HuntPacks = require(Shared.Data.HuntPacks)
local LevelLock = require(Shared.Logic.LevelLock)
local MapTerrain = require(Shared.Logic.MapTerrain)
local Log = require(Shared.Util.Log)
local Monster = require(script.Parent.Parent.Entities.Monster)
local MonsterAbilities = require(Shared.Data.MonsterAbilities)
local MonsterBudget = require(Shared.Logic.MonsterBudget)
local Monsters = require(Shared.Data.Monsters)
local MonsterStats = require(Shared.Logic.MonsterStats)
local Net = require(Shared.Net)
local PackMove = require(Shared.Logic.PackMove)
local PartyGround = require(Shared.Logic.PartyGround)
local PartyGrounds = require(Shared.Data.PartyGrounds)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)
local Rng = require(Shared.Logic.Rng)
local Signal = require(ReplicatedStorage.Packages.Signal)
local SpawnerPlan = require(Shared.Logic.SpawnerPlan)
local SpawnPlaces = require(Shared.Logic.SpawnPlaces)
local Spawns = require(Shared.Data.Spawns)
local TutorialRaid = require(script.Parent.Parent.TutorialRaid)
local Temperaments = require(Shared.Data.Temperaments)
local Types = require(Shared.Types)

local log = Log.new("MonsterService")

local MonsterService = {
	Name = "MonsterService",
	Deps = {
		"EntityService",
		"ZoneService",
		"ResourceService",
		"PlayerStateService",
		"StatusEffectService",
		"WorldService",
	},
	-- (monster) after a monster appeared in the world.
	Spawned = Signal.new(),
}

export type Handlers = {
	basicAttack: (monster: Monster.Monster, player: Player) -> (),
	-- S134c: `opts` = CombatService.TelegraphOpts / ResolveOpts (a world event commander's extra abilities)
	telegraph: (monster: Monster.Monster, ability: MonsterAbilities.Ability, area: CFrame, opts: any?) -> (),
	resolveAbility: (monster: Monster.Monster, ability: MonsterAbilities.Ability, area: CFrame, opts: any?) -> (),
	died: (monster: Monster.Monster) -> (),
	-- S72 (ROZWOJ 10.3): threat multiplier of a player's damage (the threat hook); nil = 1.
	threatMultiplier: ((monster: Monster.Monster, player: Player) -> number)?,
	-- S134e: the kit's throw at a fleeing target (a regular ranged blow)
	rangedThrow: ((monster: Monster.Monster, player: Player, params: any) -> ())?,
	-- S159; S159a `shot`: "melee" / "arrow" / "bolt" / "throw" (the clients' draw)
	attackWind: ((monster: Monster.Monster, player: Player, seconds: number, shot: string?) -> ())?,
	-- S134f: a player's damage booked on the monster (CombatService.MonsterDamaged)
	damaged: ((monster: Monster.Monster, player: Player, dealt: number) -> ())?,
	-- S162e: the monster evades (Logic/Pursuit: it cannot reach `player`): the "Evade" text over it
	evaded: ((monster: Monster.Monster, player: Player?) -> ())?,
	-- walka-ai P5: "!" over a monster that noticed `player`; walka-telegrafy P1: a stun broke a cast
	alerted: ((monster: Monster.Monster, player: Player) -> ())?,
	interrupted: ((monster: Monster.Monster, ability: MonsterAbilities.Ability, area: CFrame?) -> ())?,
	-- 2026-12-25 (party grounds): `monster` healed `ally`
	healed: ((monster: Monster.Monster, ally: Monster.Monster, amount: number) -> ())?,
}

type SpawnerRuntime = {
	data: Spawns.Spawner,
	mapId: string,
	origin: Vector3,
	home: Vector3, -- its generated place: an empty sleeping group waits for players here (goHome)
	alive: { Monster.Monster },
	respawnAt: number?, -- the whole group comes back at this time
	spawned: boolean, -- the group has been populated since the last despawn
	awake: boolean,
	asleepSince: number,
	grounded: boolean?, -- 2026-12-25: its ground is built (`grounded`)
	-- 2026-12-09: the map offset (origin = offset + the generated point; a group of an area moves `origin` each spawn)
	offset: Vector3,
	-- 2026-12-09: the members and variant of the group as it last spawned (a refill brings back the missing ones)
	kinds: { string },
	variant: "normal" | "elite" | "elite2",
	-- 2026-12-09: the named area of a region map whose groups roll a fresh place, size and members each spawn
	area: any?,
	areas: any?, -- the map's Data/Areas entry
	cave: any?, -- 2026-12-09: a cave's normal group rolls a fresh room and place, size and members each spawn
	size: { x: number, z: number }?,
	-- the level range of the members it rolled (AreaSpawns.levelRange); nil = the generated data.level
	level: { min: number, max: number }?,
	-- elites audit 2026-12-15 (P4, Combat.packLeader): this group of its area comes with an Elite leading it; the
	-- leader's kind while it lives, and the clock time before which a fallen leader does not come back
	leader: boolean?,
	leaderKind: string?,
	leaderAt: number?,
	helpAt: number?, -- walka-ai P1: os.clock of its last shout for help (or of being called), Temperaments.RULES.helpGap
	-- open world: a pack's walk along its loop (data.route) and when it was last moved (os.clock)
	walk: GroundSpawns.Walk?,
	walkAt: number?,
	-- exp-bor (2026-12-17, open world only): a moving pack of its area (Data/HuntPacks): its size, and the loop its
	-- members walk together (Logic/PackMove) from every spawn
	pack: HuntPacks.Pack?,
	-- 2026-12-17 (open world layout, Logic/AshenPatrol): a pack of its area (at a home or on a patrol loop) and the rest
	-- its patrol rolled for this spawn at every home it passes
	patrol: AshenPatrol.Spec?,
	pause: number?,
	homes: { AshenPatrol.Home }?, -- the homes of its ground (Logic/SpawnerPlan)
	-- open world prototype (Logic/FrostPacks): a pack's loop, where it walks on it and when it last stepped (os.clock)
	herdRoute: FrostPacks.Route?,
	herdWalk: FrostPacks.State?,
	herdAt: number?,
	-- S6 (Logic/MonsterBudget): the most members one spawn brings (Logic/SpawnerPlan), and since when a fresh spawn in
	-- a player's view waits for a hidden moment (os.clock)
	maxSize: number,
	hideSince: number?,
	-- 2026-12-23 (Logic/SpawnPlaces): where the group stood last (map-relative), whether a camp's group is out of its seat
	-- this time (it wanders like a roaming one), and the place along its road an ambush waits at
	last: { number }?,
	out: boolean?,
	ambushAt: GroundSpawns.AmbushSpot?,
	-- 2026-12-24 (Logic/SpawnPlaces, Logic/GroupSpots): what the group is to its neighbours, and how its ring of places
	-- is turned this time
	shape: SpawnPlaces.Shape?,
	turn: number,
}

local BUDGET = Config.MonsterBudget
-- Open world prototype: a walking pack sends its members to their new places once its centre moved this far.
local PACK_NUDGE = 3

-- S129: asked before a normal group spawns; "elite" turns this spawn into one Elite (Blood Moon). nil = as before.
export type GroupHook = (mapId: string, data: Spawns.Spawner) -> string?
local groupHook: GroupHook? = nil

local EntityService: any
local ZoneService: any
local ResourceService: any
local PlayerStateService: any
local StatusEffectService: any
local WorldService: any

local handlers: Handlers? = nil
local folder: Folder
local spawners: { SpawnerRuntime } = {}
local monsters: { Monster.Monster } = {}
local nextTick: { [Monster.Monster]: number } = {}
local spawnerOf: { [Monster.Monster]: SpawnerRuntime } = {}
local spawnerById: { [string]: SpawnerRuntime } = {} -- open world: an ambush finds its partner across the road
-- 2026-12-25: the party hunting grounds by area id: their courtyard groups' ids, their Elite and what is cleared
type PartyRuntime = { ids: { string }, elite: SpawnerRuntime?, state: PartyGround.State }
local partyGrounds: { [string]: PartyRuntime } = {}
local random = Random.new()
local rng = Rng.new(math.floor(os.clock() * 1000) % 2147483647 + 1)

local TICK = 1 / Combat.aiTickRate
local CORPSE_SECONDS = Config.CorpseSeconds

function MonsterService.SetCombatHandlers(h: Handlers)
	handlers = h
end

function MonsterService.All(): { Monster.Monster }
	return monsters
end

-- S122 (LureService): living monsters within `radius` studs of `position` (3D, unsorted).
function MonsterService.Near(position: Vector3, radius: number): { Monster.Monster }
	local out: { Monster.Monster } = {}
	for _, monster in monsters do
		if monster:IsAlive() and (monster:Position() - position).Magnitude <= radius then
			table.insert(out, monster)
		end
	end
	return out
end

-- S157: the level caps (capLevel) of the living monsters fighting `player` (the player on their threat list).
function MonsterService.FightCaps(player: Player): { number }
	local caps: { number } = {}
	for _, monster in monsters do
		local cap = monster.capLevel
		if cap ~= nil and monster.threat[player] ~= nil and monster:IsAlive() then
			table.insert(caps, cap)
		end
	end
	return caps
end

-- S122: the living members of the monster's spawner group (S19: they fight together), or the monster alone.
function MonsterService.GroupOf(monster: Monster.Monster): { Monster.Monster }
	local spawner = spawnerOf[monster]
	if not spawner then
		return { monster }
	end
	local out: { Monster.Monster } = {}
	for _, member in spawner.alive do
		if member:IsAlive() then
			table.insert(out, member)
		end
	end
	return out
end

-- S134d (Auto Hunt): the named area (or cave) of the monster's spawner; nil without a spawner (world events, admin).
function MonsterService.AreaOf(monster: Monster.Monster): string?
	local spawner = spawnerOf[monster]
	return if spawner then spawner.data.areaId else nil
end

-- S134i: the Elite II hideout (Data/Areas lairs) of the monster's spawner, or nil (the Cloak of Luring leaves it alone).
function MonsterService.LairOf(monster: Monster.Monster): string?
	local spawner = spawnerOf[monster]
	return if spawner then spawner.data.lair else nil
end

-- S134d (Auto Hunt): every ordinary spawner group (no Elites) of the named area (or cave) `areaId`: its centre (world
-- x / z) and whether it has living members or spawns when a player comes (ready; waiting for its respawn = not ready).
function MonsterService.GroupsIn(areaId: string): {
	{
		id: string,
		area: string?,
		x: number,
		y: number,
		z: number,
		ready: boolean,
		minLevel: number,
		maxLevel: number,
	}
}
	local out = {}
	for _, spawner in spawners do
		if spawner.data.areaId == areaId and spawner.data.variant == "normal" then
			local alive = 0
			for _, member in spawner.alive do
				if member:IsAlive() then
					alive += 1
				end
			end
			local range = spawner.level or spawner.data.level
			table.insert(out, {
				id = spawner.data.id,
				minLevel = range.min,
				maxLevel = range.max,
				area = spawner.data.areaId,
				x = spawner.origin.X,
				y = spawner.origin.Y,
				z = spawner.origin.Z,
				ready = alive > 0 or spawner.respawnAt == nil,
			})
		end
	end
	return out
end

-- Ground position below `position` (ignores monsters and characters). The ray starts only a little above
-- the point so spawners inside caves (terrain roof overhead) land on the cave floor.
local function groundAt(position: Vector3): Vector3
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local exclude: { Instance } = { folder }
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(exclude, player.Character)
		end
	end
	params.FilterDescendantsInstances = exclude
	local hit = Workspace:Raycast(position + Vector3.new(0, 14, 0), Vector3.new(0, -200, 0), params)
	return if hit then hit.Position else position
end

-- walka-ai P1: the nearest other group with a living member not fighting yet whose centre lies within `radius` studs of
-- `position` and that has not shouted or been called within Temperaments.RULES.helpGap; nil = none.
local function nearestGroup(own: SpawnerRuntime, position: Vector3, radius: number, now: number): SpawnerRuntime?
	local best: SpawnerRuntime? = nil
	local bestDistance = radius
	for _, spawner in spawners do
		if spawner == own or not spawner.awake or now - (spawner.helpAt or -math.huge) < Temperaments.RULES.helpGap then
			continue
		end
		local d = (spawner.origin - position).Magnitude
		if d > bestDistance then
			continue
		end
		for _, member in spawner.alive do
			if member:IsAlive() and member.state == "idle" then
				best = spawner
				bestDistance = d
				break
			end
		end
	end
	return best
end

local context: Monster.Context = {
	findPlayers = function(position: Vector3, radius: number): { Player }
		return EntityService.PlayersNear(position, radius)
	end,
	playerPosition = function(player: Player): Vector3?
		local model = player.Character
		local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		return if root then root.Position else nil
	end,
	playerLevel = function(player: Player): number
		local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
		return if character then character.level else 1
	end,
	canTarget = function(_monster, player: Player): boolean
		if PlayerStateService.GetPhase(player) ~= "playing" or ResourceService.IsDead(player) then
			return false
		end
		if not player.Character then
			return false
		end
		-- Camouflaged players are invisible to monsters (Hunter skill); freshly respawned ones are left alone
		-- (S22 respawn protection).
		if
			StatusEffectService.PlayerHas(player, "camouflage")
			or StatusEffectService.PlayerHas(player, "respawnShield")
		then
			return false
		end
		-- start-R02: a raid goblin goes only for its owner, in the city too (server/TutorialRaid)
		if _monster.model:GetAttribute(TutorialRaid.ATTRIBUTE) ~= nil then
			return TutorialRaid.owns(player, _monster)
		end
		return ZoneService.GetPvpZone(player) ~= "green"
	end,
	isDisabled = function(monster): boolean
		return monster.entity ~= nil and StatusEffectService.IsDisabled(monster.entity)
	end,
	engaged = function(monster, player: Player)
		-- The group fights together: everyone alive in the group joins the fight against the same player.
		local spawner = spawnerOf[monster]
		if not spawner then
			return
		end
		-- walka-ai P1: a temperament that shouts (humanoids) calls the nearest other group once per helpGap; the called
		-- group is marked first, so its own members' engage calls nobody further (no chains)
		local now = os.clock()
		local help = monster.temper.help
		local called: SpawnerRuntime? = nil
		if help and now - (spawner.helpAt or -math.huge) >= Temperaments.RULES.helpGap then
			spawner.helpAt = now
			called = nearestGroup(spawner, monster:Position(), help, now)
			if called then
				called.helpAt = now
			end
		end
		for _, member in spawner.alive do
			if member ~= monster and member:IsAlive() and member.threat[player] == nil then
				member:AddThreat(player, 0)
			end
		end
		if called then
			for _, member in called.alive do
				if member:IsAlive() and member.threat[player] == nil then
					member:AddThreat(player, 0)
				end
			end
		end
		-- open world: the ambush across the road runs out too (its own members' engage pulls this side back: no-op,
		-- they already have the player)
		local partner = spawner.data.partner and spawnerById[spawner.data.partner]
		if partner then
			for _, member in partner.alive do
				if member:IsAlive() and member.threat[player] == nil then
					member:AddThreat(player, 0)
				end
			end
		end
	end,
	groupLastHit = function(monster): number
		-- S22: the group shares the leash grace and the regeneration delay.
		local spawner = spawnerOf[monster]
		local last = monster.lastHit
		if spawner then
			for _, member in spawner.alive do
				if member.lastHit > last then
					last = member.lastHit
				end
			end
		end
		return last
	end,
	isRooted = function(monster): boolean
		return monster.entity ~= nil and StatusEffectService.IsRooted(monster.entity)
	end,
	isSilenced = function(monster): boolean -- drzewka 2.0 Mag (Runist)
		return monster.entity ~= nil and StatusEffectService.Has(monster.entity, "silence")
	end,
	taunter = function(monster): Player?
		return if monster.entity then StatusEffectService.Taunter(monster.entity) else nil
	end,
	attackSlow = function(monster): number
		return if monster.entity then StatusEffectService.CategoryValue(monster.entity, "enemyAttackSlow") else 0
	end,
	isSafePosition = function(position: Vector3): boolean
		return ZoneService.ZoneAt(position, Config.StartingMap).pvp == "green"
	end,
	basicAttack = function(monster, player)
		if handlers then
			handlers.basicAttack(monster, player)
		end
	end,
	attackWind = function(monster, player, seconds, shot)
		local wind = handlers and handlers.attackWind
		if wind then
			wind(monster, player, seconds, shot)
		end
	end,
	telegraph = function(monster, ability, area, opts)
		if handlers then
			handlers.telegraph(monster, ability, area, opts)
		end
	end,
	resolveAbility = function(monster, ability, area, opts)
		if handlers then
			handlers.resolveAbility(monster, ability, area, opts)
		end
	end,
	rangedThrow = function(monster, player, params)
		local throw = handlers and handlers.rangedThrow
		if throw then
			throw(monster, player, params)
		end
	end,
	died = function(monster)
		MonsterService.OnDied(monster)
	end,
	damaged = function(monster, player, dealt)
		local damaged = handlers and handlers.damaged
		if damaged then
			damaged(monster, player, dealt)
		end
	end,
	threatMultiplier = function(monster, player): number
		local multiplier = handlers and handlers.threatMultiplier
		return if multiplier then multiplier(monster, player) else 1
	end,
	moved = function(monster)
		if monster.entity then
			EntityService.UpdatePosition(monster.entity)
		end
	end,
	groundAt = groundAt,
	-- S162e: an evading monster sheds its debuffs (and takes no new ones, StatusEffectService.Apply); the clients show
	-- "Evade" over it
	alerted = function(monster, player)
		local alerted = handlers and handlers.alerted
		if alerted then
			alerted(monster, player)
		end
	end,
	woundedAlly = function(monster, heal)
		local spawner = spawnerOf[monster]
		return if spawner then PartyGround.wounded(spawner.alive :: any, monster, heal) :: any else nil
	end,
	healed = function(monster, ally, amount)
		local healed = handlers and handlers.healed
		if healed then
			healed(monster, ally, amount)
		end
	end,
	interrupted = function(monster, ability, area)
		local interrupted = handlers and handlers.interrupted
		if interrupted then
			interrupted(monster, ability, area)
		end
	end,
	evaded = function(monster, player)
		if monster.entity then
			StatusEffectService.Cleanse(monster.entity)
		end
		local evaded = handlers and handlers.evaded
		if evaded then
			evaded(monster, player)
		end
	end,
}

-- S122 (LureService): whether the monster may go after the player (the rule the AI uses: alive and playing, no
-- camouflage or respawn protection, not in a green zone).
function MonsterService.CanTarget(monster: Monster.Monster, player: Player): boolean
	return context.canTarget(monster, player)
end

-- Spawns one monster. Returns nil when the server budget is full or the id is unknown. S101: `mods` multiply the
-- HP and attack on top of the hunting ground profile (world event commander / champion). Without a spawner (world
-- events, admin) the monster has no group, no Elite II timers and no Elite II announcement. S134e: an Elite / Elite II
-- gets its kit (Data/MonsterAbilities.KITS); `opts.noKit` spawns it without (the world event commander and champion).
function MonsterService.SpawnAt(
	monsterId: string,
	variant: "normal" | "elite" | "elite2",
	level: number,
	at: CFrame,
	spawner: SpawnerRuntime?,
	attributes: { [string]: any }?,
	mods: MonsterStats.Mods?,
	opts: { noKit: boolean?, grounded: boolean? }?
): Monster.Monster?
	local def = Monsters.get(monsterId)
	if not def then
		return nil
	end
	if #monsters >= Config.MaxActiveMonsters then
		log:warn("monster budget reached (%d)", Config.MaxActiveMonsters)
		return nil
	end
	local actualVariant: "normal" | "elite" | "elite2" = if def.elites then variant else "normal"
	-- 2026-12-09: `grounded` = the caller already stood the point on the ground (a spawner's checked spot)
	local ground = if opts and opts.grounded then at.Position else groundAt(at.Position)
	local monster =
		Monster.new(def, actualVariant, level, CFrame.new(ground) * at.Rotation, context, folder, attributes, mods)
	if opts and opts.noKit then
		monster:ClearKit()
	end
	monster.entity = EntityService.RegisterMonster(monster, monster.model)
	monster.spawnerId = if spawner then spawner.data.id else nil
	if spawner then
		monster.home = spawner.origin
		monster.levelCap = (spawner.level or spawner.data.level).max
	end
	-- S157 (Logic/LevelLock): Elites and Elites II are capped, a world event's are not (dungeon bosses: DungeonService)
	monster:SetCap(LevelLock.capOf({
		variant = actualVariant,
		worldEvent = attributes ~= nil and (attributes :: any).WorldEvent ~= nil,
	}, monster.stats.level))
	table.insert(monsters, monster)
	nextTick[monster] = os.clock() + random:NextNumber() * TICK
	if spawner then
		spawnerOf[monster] = spawner
		table.insert(spawner.alive, monster)
	end
	MonsterService.Spawned:Fire(monster)
	return monster
end

-- Spawns a monster from a custom kind definition (dungeon bosses). Not tied to a spawner; ignores the budget.
function MonsterService.SpawnCustom(def: Monsters.MonsterDef, variant: any, level: number, at: CFrame): Monster.Monster
	local ground = groundAt(at.Position)
	local monster = Monster.new(def, variant, level, CFrame.new(ground) * at.Rotation, context, folder)
	monster.entity = EntityService.RegisterMonster(monster, monster.model)
	table.insert(monsters, monster)
	nextTick[monster] = os.clock()
	MonsterService.Spawned:Fire(monster)
	return monster
end

local function removeFrom(list: { any }, value: any)
	local index = table.find(list, value)
	if index then
		table.remove(list, index)
	end
end

-- Elite II timers (S20, DESIGN §15.3) ------------------------------------------------------------------------

local function setTimers(player: Player, edit: (list: { Types.Elite2Timer }) -> { Types.Elite2Timer })
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return
	end
	local list = edit(table.clone(character.e2timers or {}))
	PlayerStateService.Set(player, { "character", "e2timers" }, list)
end

-- Everyone who hurt the Elite II (and only they) gets its respawn countdown: `delay` seconds from now, the same
-- roll as the spawner's (FIX 2026-10-09: was the whole min-max window).
local function startTimers(monster: Monster.Monster, spawner: SpawnerRuntime, delay: number)
	local now = Workspace:GetServerTimeNow()
	for player in monster.damageBy do
		if player.Parent ~= nil then
			setTimers(player, function(list)
				local kept = {}
				for _, timer in list do
					if timer.spawner ~= spawner.data.id then
						table.insert(kept, timer)
					end
				end
				table.insert(kept, {
					spawner = spawner.data.id,
					kind = monster.def.id,
					map = spawner.mapId,
					from = now + delay,
					to = now + delay,
					job = game.JobId,
				})
				return kept
			end)
		end
	end
end

-- The Elite II is back: drop its timers (this server only).
local function clearTimers(spawnerId: string)
	for _, player in Players:GetPlayers() do
		local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
		local timers = character and character.e2timers
		if timers then
			for _, timer in timers do
				if timer.spawner == spawnerId and timer.job == game.JobId then
					setTimers(player, function(list)
						local kept = {}
						for _, t in list do
							if not (t.spawner == spawnerId and t.job == game.JobId) then
								table.insert(kept, t)
							end
						end
						return kept
					end)
					break
				end
			end
		end
	end
end

-- Living members of a group, mirrored on every member (client group rings, "xN" plate).
local function refreshGroupSize(spawner: SpawnerRuntime)
	local n = #spawner.alive
	for _, member in spawner.alive do
		member.model:SetAttribute("GroupSize", n)
	end
end

-- The look lives on clients (S24, MonsterViewController fades it); the server only stops the aura and waits.
local function fadeAndDestroy(monster: Monster.Monster)
	for _, item in monster.model:GetDescendants() do
		if item:IsA("ParticleEmitter") or item:IsA("Light") then
			(item :: any).Enabled = false
		end
	end
	task.delay(CORPSE_SECONDS + 0.1, function()
		monster:Destroy()
	end)
end

-- Called by the monster when its HP reaches 0.
function MonsterService.OnDied(monster: Monster.Monster)
	if handlers then
		local died = handlers.died
		local ok, err = pcall(function()
			died(monster)
		end)
		if not ok then
			log:error("death handler failed: %s", tostring(err))
		end
	end
	removeFrom(monsters, monster)
	nextTick[monster] = nil
	if monster.entity then
		EntityService.Unregister(monster.entity)
	end
	local spawner = spawnerOf[monster]
	spawnerOf[monster] = nil
	if spawner then
		removeFrom(spawner.alive, monster)
		refreshGroupSize(spawner)
		-- 2026-12-09 (owner: monsters barely come back): every death (re)starts the group's timer; when it runs out the
		-- whole group comes back if none lives, else the missing members join the living ones once they are out of the
		-- fight (a member left alive, stuck or out of reach, no longer holds the group back forever)
		local respawn = spawner.data.respawn
		local delay = respawn.min + random:NextNumber() * (respawn.max - respawn.min)
		spawner.respawnAt = os.clock() + delay
		-- 2026-12-25: a courtyard's group counts as cleared only here, by a player's kill of its last member (a group put
		-- to sleep or a lost member goes through Despawn)
		local ground = if spawner.data.court then partyGrounds[spawner.data.areaId :: string] else nil
		if ground and spawner == ground.elite then
			PartyGround.reset(ground.state)
		elseif ground and #spawner.alive == 0 and next(monster.damageBy) ~= nil then
			PartyGround.killed(ground.state, spawner.data.id, os.clock())
		end
		if #spawner.alive == 0 and monster.variant == "elite2" then
			startTimers(monster, spawner, delay)
		end
		-- P4: the pack leader keeps the Elites' own respawn (Combat.eliteRespawn)
		if spawner.leaderKind and monster.variant == "elite" and spawner.variant == "normal" then
			local window = Combat.eliteRespawn
			spawner.leaderAt = os.clock() + window.min + random:NextNumber() * (window.max - window.min)
		end
	end
	fadeAndDestroy(monster)
end

-- Removes a monster without rewards (admin, map unload).
function MonsterService.Despawn(monster: Monster.Monster)
	removeFrom(monsters, monster)
	nextTick[monster] = nil
	if monster.entity then
		EntityService.Unregister(monster.entity)
	end
	local spawner = spawnerOf[monster]
	spawnerOf[monster] = nil
	if spawner then
		removeFrom(spawner.alive, monster)
		refreshGroupSize(spawner)
	end
	monster:Destroy()
end

-- 2026-12-09: the ground a member may stand on at `position`, or nil. With a height function the ray ignores parts
-- that do not collide (leaves, invisible markers) and the hit must lie near the terrain's height there: a group never
-- spawns on a roof, a rock or a tree, inside a cliff or under the ground (out of reach, it held its group's respawn
-- back for good). `clear` also asks for no colliding part (a trunk, a wall) where the body stands.
local overlap = OverlapParams.new()
overlap.FilterType = Enum.RaycastFilterType.Exclude
overlap.RespectCanCollide = true
local function standAt(spawner: SpawnerRuntime, position: Vector3, clear: boolean): Vector3?
	if spawner.data.under then
		-- S5 tunnel ways (Logic/TunnelWay): the map's height function is the mountain over the tunnel; the short ray
		-- from just over the group's floor finds the floor under the roof
		return groundAt(position)
	end
	local expected = MapTerrain.height(spawner.mapId, position.X - spawner.offset.X, position.Z - spawner.offset.Z)
	if expected == nil then
		return groundAt(position)
	end
	local y = spawner.offset.Y + expected
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { folder }
	params.RespectCanCollide = true
	local hit = Workspace:Raycast(Vector3.new(position.X, y + 14, position.Z), Vector3.new(0, -40, 0), params)
	if hit == nil then
		return Vector3.new(position.X, y, position.Z) -- terrain not streamed / written yet: trust the height function
	end
	if math.abs(hit.Position.Y - y) > 4 then
		return nil
	end
	if clear then
		local exclude: { Instance } = { folder, Workspace.Terrain }
		for _, player in Players:GetPlayers() do
			if player.Character then
				table.insert(exclude, player.Character)
			end
		end
		overlap.FilterDescendantsInstances = exclude
		local box =
			Workspace:GetPartBoundsInBox(CFrame.new(hit.Position + Vector3.new(0, 4, 0)), Vector3.new(6, 6, 6), overlap)
		if #box > 0 then
			return nil
		end
	end
	return hit.Position
end

-- Bug 219: the same check for a monster without a spawner (a quest encounter's helper) at `position` (world) on the map
-- `mapId`: the ground there, or nil where a rock, a wall or a cliff is in the way.
function MonsterService.ClearSpot(mapId: string, offset: Vector3, position: Vector3): Vector3?
	return standAt({ data = {}, mapId = mapId, offset = offset } :: any, position, true)
end

-- S6 (Logic/MonsterBudget.seen): the players as viewers, gathered once per spawner pass.
local viewers: { MonsterBudget.Viewer } = {}
local sight = RaycastParams.new()
sight.FilterType = Enum.RaycastFilterType.Exclude
sight.IgnoreWater = true

-- S6: whether a fresh group at `position` appears out of every player's view: far, behind them, just after they
-- appeared, or behind cover (terrain, a wall, a tree: one ray from the player's eyes to the group's middle).
local function hiddenAt(position: Vector3): boolean
	local watching = MonsterBudget.seen(position.X, position.Y, position.Z, viewers, BUDGET)
	if #watching == 0 then
		return true
	end
	local exclude: { Instance } = { folder }
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(exclude, player.Character)
		end
	end
	sight.FilterDescendantsInstances = exclude
	local target = position + Vector3.new(0, 3, 0)
	for _, v in watching do
		local eye = Vector3.new(v.x, v.y + 2.5, v.z)
		if Workspace:Raycast(eye, target - eye, sight) == nil then
			return false
		end
	end
	return true
end

-- 2026-12-24: the studs two groups keep so that a fight with one leaves the other alone (Logic/SpawnPlaces.apart).
local function apartOf(a: SpawnerRuntime, b: SpawnerRuntime): number
	return if a.shape and b.shape then SpawnPlaces.apart(a.shape, b.shape) else SpawnPlaces.CROWD.gap
end

-- The places of the map the group `spawner` keeps off, each with its distance: the other living groups, and the seats
-- of the camps' groups and the Elites that are not out (they come back to them whoever stands there).
local function takenFor(spawner: SpawnerRuntime): { { number } }
	local taken: { { number } } = {}
	for _, other in spawners do
		if other == spawner or other.mapId ~= spawner.mapId then
			continue
		end
		local gap = if spawner.cave then nil else apartOf(spawner, other)
		if #other.alive > 0 then
			table.insert(taken, { other.origin.X - spawner.offset.X, other.origin.Z - spawner.offset.Z, gap :: any })
		end
		if other.data.post and not other.data.partner and (#other.alive == 0 or other.out) then
			table.insert(taken, { other.data.position.x, other.data.position.z, gap :: any })
		end
	end
	return taken
end

-- 2026-12-23: the crowd of the group's hunting ground now (Logic/SpawnPlaces.crowd).
local crowds: { [string]: SpawnPlaces.Crowd } = {}
local function crowdOf(spawner: SpawnerRuntime): SpawnPlaces.Crowd?
	local area = spawner.area :: any
	local gap = apartOf(spawner, spawner)
	local near = spawner.data.near
	if near then
		-- 2026-12-24: a camp's own packs always gather at it, side by side with the one in its seat
		return {
			x = near[1],
			z = near[2],
			untilAt = math.huge,
			camp = true,
			r = math.max(SpawnPlaces.CROWD.radius, gap * SpawnPlaces.CROWD.spread),
			always = true,
		}
	end
	local crowd =
		SpawnPlaces.crowd(spawner.areas :: any, area, spawner.size :: any, rng, os.clock(), crowds[area.id], gap)
	crowds[area.id] = crowd :: any
	return crowd
end

-- 2026-12-09: a fresh place for a group of an area (SpawnPlaces.spot: anywhere in the area, or in its crowd) or of a cave
-- (AreaSpawns.randomCaveSpot: anywhere in a fighting room), off the places of the other living groups of the map,
-- checked on the ground (standAt); the generated point when none fits. S6: a place out of the players' view
-- (hiddenAt) first; the first good one in view when every try is seen.
-- 2027-01-02: a group a player woke comes back within his reach (`NEAR_REACH`, inside wakeRadius), else the field round
-- him empties (SpawnPlaces.nearby); farther off only when nothing near him is free and hidden.
local NEAR_REACH = BUDGET.wakeRadius - 40
local function wakerOf(spawner: SpawnerRuntime): MonsterBudget.Viewer?
	local best: MonsterBudget.Viewer?, bestD = nil, BUDGET.keepRadius
	for _, v in viewers do
		local d = Vector3.new(v.x - spawner.home.X, 0, v.z - spawner.home.Z).Magnitude
		if d < bestD and math.abs(v.y - spawner.home.Y) < BUDGET.maxRise then
			best, bestD = v, d
		end
	end
	return best
end

local function pickSpot(spawner: SpawnerRuntime): Vector3
	local fallback = spawner.offset
		+ Vector3.new(spawner.data.position.x, spawner.data.position.y, spawner.data.position.z)
	local taken = takenFor(spawner)
	local seenSpot: Vector3? = nil
	local farSpot: Vector3? = nil
	local waker = if spawner.cave then nil else wakerOf(spawner)
	for try = 1, if waker then 12 else 6 do
		local x, z
		if waker and try > 6 then
			x, z = SpawnPlaces.nearby(
				spawner.areas :: any,
				spawner.area :: any,
				spawner.size :: any,
				rng,
				taken,
				spawner.last,
				waker.x - spawner.offset.X,
				waker.z - spawner.offset.Z,
				NEAR_REACH
			)
		elseif spawner.cave then
			x, z = AreaSpawns.randomCaveSpot(spawner.cave, rng, taken, AreaSpawns.MIN_CAVE_GROUP_DISTANCE)
		else
			x, z = SpawnPlaces.spot(
				spawner.areas :: any,
				spawner.area :: any,
				spawner.size :: any,
				rng,
				taken,
				crowdOf(spawner),
				spawner.last
			)
		end
		if not x or not z then
			if waker and try <= 6 then
				continue
			end
			break
		end
		local ground = standAt(spawner, spawner.offset + Vector3.new(x, 0, z), true)
		if ground then
			if not hiddenAt(ground) then
				seenSpot = seenSpot or ground
			elseif waker and Vector3.new(ground.X - waker.x, 0, ground.Z - waker.z).Magnitude > NEAR_REACH then
				farSpot = farSpot or ground
			else
				return ground
			end
		end
	end
	return farSpot or seenSpot or fallback
end

-- 2026-12-17: the map-relative point a pack belongs to: its home, or the waypoint its patrol starts at.
local function packPoint(mapId: string, spec: AshenPatrol.Spec, fallbackY: number): Vector3
	local x, z
	if spec.route then
		local p = spec.route.points[spec.start] or spec.route.points[1]
		x, z = p[1], p[2]
	else
		local home = spec.home :: AshenPatrol.Home
		x, z = home.x, home.z
	end
	return Vector3.new(x, MapTerrain.height(mapId, x, z) or fallbackY, z)
end

-- The first of a few rolled places out of the players' view, else the first rolled one (nil: `roll` found none).
local function hiddenPick<T>(roll: () -> (Vector3?, T?)): (Vector3?, T?)
	local first: Vector3?, what: T? = nil, nil
	for _ = 1, 5 do
		local at, item = roll()
		if at and hiddenAt(at) then
			return at, item
		end
		if at and not first then
			first, what = at, item
		end
	end
	return first, what
end

-- 2026-12-17: where a pack spawns (stood on the ground). 2026-12-23: a patrol starts at any waypoint of its loop; a
-- home pack takes any home of its ground no other pack rests at, or now and then a roaming group's place
-- (SpawnPlaces.seat). Returns the home it took.
local function packOrigin(spawner: SpawnerRuntime): (Vector3, AshenPatrol.Home?)
	local spec = spawner.patrol :: AshenPatrol.Spec
	local route = spec.route
	if not route and not SpawnPlaces.seat(rng) then
		return pickSpot(spawner), nil
	end
	local free: { AshenPatrol.Home } = {}
	if not route then
		for _, home in (spawner.homes or {}) :: { AshenPatrol.Home } do
			local x, z = home.x + spawner.offset.X, home.z + spawner.offset.Z
			local empty = true
			for _, other in spawners do
				if other ~= spawner and other.mapId == spawner.mapId and #other.alive > 0 then
					local dx, dz = other.origin.X - x, other.origin.Z - z
					if dx * dx + dz * dz < apartOf(spawner, other) ^ 2 then
						empty = false
						break
					end
				end
			end
			if empty then
				table.insert(free, home)
			end
		end
		if #free == 0 then
			return pickSpot(spawner), nil
		end
	end
	local at, home = hiddenPick(function(): (Vector3?, AshenPatrol.Home?)
		local x, z, taken
		if route then
			local p = route.points[rng:int(1, #route.points)]
			x, z = p[1], p[2]
		else
			taken = free[rng:int(1, #free)]
			x, z = taken.x, taken.z
		end
		local y = MapTerrain.height(spawner.mapId, x, z) or spawner.data.position.y
		return standAt(spawner, spawner.offset + Vector3.new(x, y, z), true), taken
	end)
	if at then
		return at, home
	end
	local point = spawner.offset + packPoint(spawner.mapId, spec, spawner.data.position.y)
	return standAt(spawner, point, true) or point, spec.home
end

-- 2026-12-23: the place along the road an ambush's partner waits at now, when it lives: the pair stays together.
local function partnerSpot(spawner: SpawnerRuntime): GroundSpawns.AmbushSpot?
	local partner = if spawner.data.partner then spawnerById[spawner.data.partner] else nil
	return if partner and #partner.alive > 0 then partner.ambushAt else nil
end

local function ambushPoint(spawner: SpawnerRuntime, spot: GroundSpawns.AmbushSpot): Vector3
	local x, z = spot.x1, spot.z1
	if spawner.data.side == -1 then
		x, z = spot.x2, spot.z2
	end
	local y = MapTerrain.height(spawner.mapId, x, z) or spawner.data.position.y
	return spawner.offset + Vector3.new(x, y, z)
end

-- 2026-12-23: where a waiting group comes back. An ambush: with its living partner, else anywhere along its road off
-- the other pairs. A camp's group: its seat, or now and then a roaming group's place (never off an upper floor).
local function postOrigin(spawner: SpawnerRuntime): Vector3
	local data = spawner.data
	local seat = spawner.offset + Vector3.new(data.position.x, data.position.y, data.position.z)
	spawner.out = nil
	if data.partner then
		local spot = partnerSpot(spawner)
		if spot then
			spawner.ambushAt = spot
			return ambushPoint(spawner, spot)
		end
		local gap = (GroundSpawns.rules(spawner.mapId) :: any).AMBUSH.gap
		local free: { GroundSpawns.AmbushSpot } = {}
		for _, s in GroundSpawns.ambushSpots(spawner.areas :: any, spawner.area.id) do
			local empty = true
			for _, other in spawners do
				local at = other.ambushAt
				if other ~= spawner and at and #other.alive > 0 and other.area == spawner.area then
					empty = empty and math.abs(at.along - s.along) >= gap
				end
			end
			if empty then
				table.insert(free, s)
			end
		end
		if #free == 0 then
			return seat
		end
		local at, found = hiddenPick(function(): (Vector3?, GroundSpawns.AmbushSpot?)
			local s = free[rng:int(1, #free)]
			return ambushPoint(spawner, s), s
		end)
		spawner.ambushAt = found
		return at or seat
	end
	if not data.under and not SpawnPlaces.seat(rng) then
		spawner.out = true
		return pickSpot(spawner)
	end
	return seat
end

-- 2026-12-24: the least studs between two members of the group as it is now (Logic/GroupSpots.spacing).
local function bodySpacing(spawner: SpawnerRuntime): number
	return GroupSpots.spacing(GroupSpots.largest(spawner.kinds, spawner.variant, spawner.leaderKind))
end

-- 2026-12-17: a member of a patrolling pack walks its loop in its own slot of the column (Logic/AshenPatrol.slot), from
-- the waypoint nearest to it, resting with the pack at every home.
local function joinPatrol(spawner: SpawnerRuntime, monster: Monster.Monster?, slot: number)
	local spec = spawner.patrol
	local route = spec and spec.route
	if not monster or not route then
		return
	end
	local here = monster.root.Position - spawner.offset
	local dx, dz = AshenPatrol.slot(slot, bodySpacing(spawner))
	local points, stops = AshenPatrol.path(route, AshenPatrol.nearest(route.points, here.X, here.Z), dx, dz)
	local world: { Vector3 } = {}
	local pauses: { number } = {}
	for i, p in points do
		local y = MapTerrain.height(spawner.mapId, p[1], p[2]) or here.Y
		table.insert(world, spawner.offset + Vector3.new(p[1], y, p[2]))
		table.insert(pauses, if stops[i] then spawner.pause or 0 else 0)
	end
	monster:SetPatrol(world, spawner.pause or 0, pauses)
end

-- 2026-12-24: whether nothing solid stands between a group's middle and a member's place (a wall of a cave or a camp).
local open = RaycastParams.new()
open.FilterType = Enum.RaycastFilterType.Exclude
open.RespectCanCollide = true
open.IgnoreWater = true
local function openWay(from: Vector3, to: Vector3): boolean
	local exclude: { Instance } = { folder }
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(exclude, player.Character)
		end
	end
	open.FilterDescendantsInstances = exclude
	local up = Vector3.new(0, 3, 0)
	local hit = Workspace:Raycast(from + up, to - from, open)
	return hit == nil or hit.Normal.Y >= 0.6
end

-- The places other monsters stand at near `origin` (their own place in their group, or where they are now).
local NEAR_PLACES = 70
local function placesNear(origin: Vector3): { GroupSpots.Taken }
	local taken: { GroupSpots.Taken } = {}
	for _, monster in monsters do
		local at = monster.place or monster.root.Position
		local d = at - origin
		if d.X * d.X + d.Z * d.Z < NEAR_PLACES * NEAR_PLACES and math.abs(d.Y) < 12 then
			table.insert(taken, { x = at.X, z = at.Z, body = GroupSpots.body(monster.def.id, monster.variant) })
		end
	end
	return taken
end

-- 2026-12-09: one member of a group round its middle (standAt). 2026-12-24 (owner: the wolves stood inside one another):
-- on its own place of the group's ring, a body's length and a stroll from the others' (Logic/GroupSpots.pick); it
-- idles there and comes home there. The group's middle when nothing round it fits, nil when that is taken too.
local cramped: { [string]: boolean } = {} -- the groups that ran out of room (logged once)
local function spawnMember(
	spawner: SpawnerRuntime,
	kind: string,
	variant: "normal" | "elite" | "elite2",
	attributes: { [string]: any }
): Monster.Monster?
	local data = spawner.data
	local def = Monsters.get(kind)
	local drawn: "normal" | "elite" | "elite2" = if def and def.elites then variant else "normal"
	local size = #spawner.kinds + (if spawner.leaderKind then 1 else 0)
	local taken = placesNear(spawner.origin)
	local middle = standAt(spawner, spawner.origin, false) or spawner.origin
	local position: Vector3?, stroll = nil, 0
	for _, clear in { true, false } do
		position, stroll = GroupSpots.pick(
			spawner.origin.X,
			spawner.origin.Z,
			size,
			GroupSpots.largest(spawner.kinds, spawner.variant, spawner.leaderKind),
			GroupSpots.body(kind, drawn),
			spawner.turn,
			taken,
			function(x: number, z: number): Vector3?
				local at = standAt(spawner, Vector3.new(x, spawner.origin.Y, z), clear)
				return if at and math.abs(at.Y - middle.Y) < 8 and openWay(middle, at) then at else nil
			end
		)
		if position then
			break
		end
	end
	local grounded = position ~= nil or MapTerrain.has(spawner.mapId)
	local at = position or middle
	if not position and not GroupSpots.free(middle.X, middle.Z, GroupSpots.body(kind, drawn), 0, taken) then
		-- no room at all: the group stays a member short instead of standing inside one another
		if not cramped[data.id] then
			cramped[data.id] = true
			log:warn("no room for a member of %s at %s", data.id, tostring(middle))
		end
		return nil
	end
	local range = spawner.level or data.level
	local level = random:NextInteger(range.min, range.max)
	local facing = CFrame.Angles(0, random:NextNumber() * math.pi * 2, 0)
	local post = data.post == true and not spawner.out
	local monster = MonsterService.SpawnAt(kind, variant, level, CFrame.new(at) * facing, spawner, attributes, nil, {
		grounded = grounded,
	})
	-- open world: a camp's or an ambush's members wait where they stand (no wandering); an ambush watches the whole
	-- road from its cover (MeadowsGrounds AMBUSH.aggro)
	if monster then
		monster.place = at
		monster.placeRoom = stroll
	end
	if monster and kind == data.healer then
		monster:SetExtraAbilities({ PartyGrounds.MEND }, 0, function(): { Player }
			return {}
		end)
	end
	if monster and post then
		monster.hold = true
		local cfg = GroundSpawns.rules(spawner.mapId)
		if cfg and data.partner then
			monster.stats.aggroRange = math.max(monster.stats.aggroRange, cfg.AMBUSH.aggro)
		end
	end
	return monster
end

-- exp-bor (2026-12-17, Logic/PackMove): a pack's living members walk one loop round its place together: the loop's
-- waypoints on walkable ground the pack may cross (AreaSpawns.patrolOk), every member on its formation slot, all of
-- them starting at the same waypoint with the same pause, so they leave each one together. A pack whose loop finds no
-- ground stays home and wanders like any group.
local function startPatrol(spawner: SpawnerRuntime)
	local pack, areas = spawner.pack, spawner.areas
	if not pack or not areas or #spawner.alive == 0 then
		return
	end
	local off = spawner.offset
	local function ok(x: number, z: number): boolean
		return AreaSpawns.patrolOk(areas, x, z)
	end
	local cx, cz = spawner.origin.X - off.X, spawner.origin.Z - off.Z
	local n = #spawner.alive
	local spacing = math.max(PackMove.SPACING, bodySpacing(spawner))
	-- 2026-12-24: a waypoint has room for the whole formation, else its members would rest on one point
	local route = PackMove.route(cx, cz, { radius = pack.radius, points = pack.points }, rng, function(x, z)
		return PackMove.roomy(x, z, n, spacing, ok)
	end)
	if #route < 2 then
		return
	end
	local first = PackMove.nearest(route, cx, cz)
	for i, member in spawner.alive do
		local dx, dz = PackMove.formation(i, n, spacing)
		local own = PackMove.offsetRoute(route, dx, dz, ok)
		local points: { Vector3 } = {}
		for k = 0, #own - 1 do
			local p = own[(first + k - 1) % #own + 1]
			local y = MapTerrain.height(spawner.mapId, p.x, p.z) or (spawner.origin.Y - off.Y)
			table.insert(points, off + Vector3.new(p.x, y, p.z))
		end
		member:SetPatrol(points, pack.pause)
	end
end

-- 2026-12-09: brings back the members of a group that died while others of it live (spawner.kinds minus the living).
local function refillGroup(spawner: SpawnerRuntime)
	spawner.respawnAt = nil
	local missing = table.clone(spawner.kinds)
	local leaderAlive = false
	for _, member in spawner.alive do
		if spawner.leaderKind and member.variant == "elite" and spawner.variant == "normal" then
			leaderAlive = true -- the pack leader is not one of spawner.kinds
			continue
		end
		local index = table.find(missing, member.def.id)
		if index then
			table.remove(missing, index)
		end
	end
	local attributes = { GroupId = spawner.data.id, GroupSize = #spawner.kinds, AreaId = spawner.data.areaId }
	-- P4: a fallen pack leader rejoins its living pack once its own respawn ran out
	local leaderKind = spawner.leaderKind
	if leaderKind and not leaderAlive and os.clock() >= (spawner.leaderAt or 0) then
		spawner.leaderAt = nil
		joinPatrol(spawner, spawnMember(spawner, leaderKind, "elite", attributes), 1)
	end
	for i, kind in missing do
		joinPatrol(spawner, spawnMember(spawner, kind, spawner.variant, attributes), #spawner.alive + i)
	end
	refreshGroupSize(spawner)
	if spawner.pack and spawner.variant == "normal" then
		startPatrol(spawner) -- exp-bor: the newcomers walk with the pack (a fresh loop for all of them)
	end
end

-- 2026-12-09: a member that can no longer be fought (its model gone, fallen under the world, or at rest far from its
-- group or far above / below it) leaves without rewards, so its group respawns.
local function lostMember(spawner: SpawnerRuntime, member: Monster.Monster): boolean
	if member.model.Parent == nil or member.root.Parent == nil then
		return true
	end
	local position = member.root.Position
	if position.Y < spawner.origin.Y - 60 then
		return true
	end
	if member.state == "idle" then
		local d = position - spawner.origin
		if math.abs(d.Y) > 30 then
			return true -- in the rock or under the ground at rest
		end
		local limit = Combat.leashMax + 60
		return d.X * d.X + d.Z * d.Z > limit * limit
	end
	return false
end

-- Spawns the whole group (all members at once). A spawner with `choices` picks its kind from them (S134h: the cave
-- Elite IIs have fixed kinds and none).
-- 2026-12-11: the live member weights of an area / cave (AreaSpawns.liveWeights over the generated mix), per map and
-- area id; false = even picks.
local liveWeightsCache: { [string]: { [string]: number } | false } = {}
local function liveWeightsOf(mapId: string, areaId: string, kinds: { string }): { [string]: number }?
	local key = `{mapId}/{areaId}`
	local cached = liveWeightsCache[key]
	if cached == nil then
		local shares = AreaSpawns.kindShares(Spawns.byMap[mapId] or {}, areaId)
		local weights = AreaSpawns.liveWeights(kinds, shares)
		liveWeightsCache[key] = weights or false
		return weights
	end
	return if cached then cached :: { [string]: number } else nil
end

-- Open world prototype (Logic/FrostPacks): the world point of a pack's centre where it walks on its route now, on the
-- ground (Logic/MapTerrain, the map's height function).
local function herdCentre(spawner: SpawnerRuntime): Vector3
	local route = spawner.herdRoute :: FrostPacks.Route
	local walk = spawner.herdWalk :: FrostPacks.State
	local x, z = FrostPacks.at(route, walk.s)
	local y = MapTerrain.height(spawner.mapId, x, z) or spawner.data.position.y
	return spawner.offset + Vector3.new(x, y, z)
end

-- One step of a walking pack whose members are all idle: its centre walks on along the route (FrostPacks.advance), and
-- once it moved PACK_NUDGE studs every member gets the new centre and walks to its own place round it.
local function moveHerd(spawner: SpawnerRuntime, now: number)
	local route, walk, pack = spawner.herdRoute, spawner.herdWalk, spawner.data.herd
	if not route or not walk or not pack then
		return
	end
	local dt = math.min(now - (spawner.herdAt or now), 2)
	spawner.herdAt = now
	local pause = pack.pause[1] + random:NextNumber() * (pack.pause[2] - pack.pause[1])
	FrostPacks.advance(route, walk, now, dt, pack.speed, pause)
	local centre = herdCentre(spawner)
	local d = centre - spawner.origin
	local movedSq = d.X * d.X + d.Z * d.Z
	-- a short way on is sent once it adds up, or at once when the pack just stopped at a rest point
	if movedSq < 0.25 or (movedSq < PACK_NUDGE * PACK_NUDGE and now >= walk.wait) then
		return
	end
	spawner.origin = centre
	local spacing = math.max(pack.spacing, bodySpacing(spawner))
	-- the first places of the grid round the centre that lie on walkable ground
	local k = 0
	for i, member in spawner.alive do
		local lx, lz
		repeat
			k += 1
			lx, lz = GroupSpots.gridAt(k, spacing)
			local x, z = centre.X - spawner.offset.X + lx, centre.Z - spawner.offset.Z + lz
			local fits = MapTerrain.walkable(spawner.mapId, x, z, 3)
		until fits or k > GroupSpots.GRID + i
		member:Follow(centre, centre + Vector3.new(lx, 0, lz))
	end
end

local function spawnGroup(spawner: SpawnerRuntime, announce: boolean)
	local data = spawner.data
	spawner.spawned = true
	spawner.respawnAt = nil
	spawner.turn = random:NextNumber() * math.pi * 2
	local kinds = data.members or table.create(data.count, data.monster)
	if data.choices and #data.choices > 0 then
		kinds = { data.choices[random:NextInteger(1, #data.choices)] }
	end
	local variant: "normal" | "elite" | "elite2" = data.variant :: any
	-- 2026-12-09 (owner: groups always on the same spots, always the same size): a group of an area rolls a fresh
	-- place in its area, size and members; a cave's normal group a fresh room, place, size and members
	if variant == "normal" and data.lair == nil then
		local herd = data.herd
		local packs = spawner.area and spawner.area.packs
		if herd and spawner.herdRoute then
			-- open world prototype (Frostpeak herds): a herd rolls its size and members, and (2026-12-23) comes back
			-- anywhere on its loop
			kinds = FrostPacks.members(herd.kinds, herd.size, rng)
			local route, walk = spawner.herdRoute, spawner.herdWalk :: FrostPacks.State
			local _, s = hiddenPick(function(): (Vector3?, number?)
				walk.s = rng:float(0, route.length)
				return herdCentre(spawner), walk.s
			end)
			walk.s = s or walk.s
			spawner.origin = herdCentre(spawner)
		elseif spawner.patrol and packs then
			-- 2026-12-17: a pack of the open world layout: its own size range, its home's kind in the lead, at its home
			-- or the start of its patrol (Logic/AshenPatrol)
			local origin, home = packOrigin(spawner)
			spawner.origin = origin
			local size = if data.sizes then rng:weighted(data.sizes) :: number else nil
			kinds = AshenPatrol.roll(
				if size then { size, size } else packs.size,
				spawner.area.kinds,
				if home then home.kind else nil,
				rng,
				liveWeightsOf(spawner.mapId, spawner.area.id, spawner.area.kinds)
			)
			spawner.level = AreaSpawns.levelRange(spawner.area.lv, kinds)
			spawner.pause = rng:float(packs.pause[1], packs.pause[2])
		elseif spawner.area then
			local weights = liveWeightsOf(spawner.mapId, spawner.area.id, spawner.area.kinds)
			local pack = spawner.pack
			kinds = if pack
				then PackMove.members(
					spawner.area.kinds,
					if data.sizes then rng:weighted(data.sizes) else rng:int(pack.size.min, pack.size.max),
					rng,
					weights
				)
				else AreaSpawns.rollGroup(spawner.area, rng, weights, data.sizes, data.kind)
			-- open world: a post's own place (postOrigin), a pack somewhere on its loop
			local walk = spawner.walk
			if data.post then
				spawner.origin = postOrigin(spawner)
			elseif data.route and walk then
				-- 2026-12-23: anywhere on its loop, not where it fell
				local at, k = hiddenPick(function(): (Vector3?, number?)
					local i = rng:int(1, #data.route)
					local p = data.route[i]
					local y = MapTerrain.height(spawner.mapId, p[1], p[2]) or data.position.y
					return spawner.offset + Vector3.new(p[1], y, p[2]), i
				end)
				if at and k then
					walk.x, walk.z = data.route[k][1], data.route[k][2]
					walk.index, walk.wait = k % #data.route + 1, 0
				end
				local y = MapTerrain.height(spawner.mapId, walk.x, walk.z) or data.position.y
				spawner.origin = spawner.offset + Vector3.new(walk.x, y, walk.z)
			else
				spawner.origin = pickSpot(spawner)
			end
			-- 2026-12-25: by the place too, on a ground whose levels rise inwards
			local at = spawner.origin - spawner.offset
			spawner.level = AreaSpawns.levelAt(spawner.areas :: any, spawner.area, kinds, at.X, at.Z)
		elseif spawner.cave then
			kinds = AreaSpawns.rollCaveGroup(
				spawner.cave.normal,
				rng,
				liveWeightsOf(spawner.mapId, spawner.data.areaId or spawner.mapId, spawner.cave.normal)
			)
			spawner.origin = pickSpot(spawner)
			spawner.level = AreaSpawns.levelRange(spawner.cave.levels, kinds)
		end
	end
	spawner.last = { spawner.origin.X - spawner.offset.X, spawner.origin.Z - spawner.offset.Z }
	-- S129: the Blood Moon may bring the group back as one Elite of its first kind that has Elites (the same spawner:
	-- level cap, home and loot of the hunting ground; after its death the group respawns and rolls again)
	-- S134i: never in an Elite II hideout (its guards stay what the map's card says)
	local hook = groupHook
	if hook and variant == "normal" and data.lair == nil and hook(spawner.mapId, data) == "elite" then
		for _, kind in kinds do
			local def = Monsters.get(kind)
			if def and def.elites and not def.king then
				kinds = { kind }
				variant = "elite"
				break
			end
		end
	end
	-- Elites audit 2026-12-15 (P4): the pack leader's group brings its leader (one Elite of its first kind with Elites,
	-- once its own respawn ran out) and at least Combat.packLeader.followers members after it
	spawner.leaderKind = nil
	if spawner.leader and variant == "normal" then
		for _, kind in kinds do
			local def = Monsters.get(kind)
			if def and def.elites and not def.king then
				spawner.leaderKind = kind
				break
			end
		end
		if spawner.leaderKind then
			while #kinds < Combat.packLeader.followers do
				table.insert(kinds, kinds[1])
			end
		end
	end
	-- S27: AreaId = the named area (or cave) of the group, for "kill / collect in an area" side quests.
	spawner.kinds = kinds
	spawner.variant = variant
	local attributes = { GroupId = data.id, GroupSize = #kinds, AreaId = data.areaId }
	if data.variant == "elite2" then
		clearTimers(data.id)
	end
	local leaderKind = spawner.leaderKind
	if leaderKind and os.clock() >= (spawner.leaderAt or 0) then
		spawner.leaderAt = nil
		joinPatrol(spawner, spawnMember(spawner, leaderKind, "elite", attributes), 1)
	end
	for slot, kind in kinds do
		local monster = spawnMember(spawner, kind, variant, attributes)
		joinPatrol(spawner, monster, slot + 1)
		-- S134i: a hideout's Elite II comes back quietly (the map never tells whether it lives)
		if monster and announce and monster.variant == "elite2" and data.lair == nil then
			for _, player in Players:GetPlayers() do
				local zone = ZoneService.GetZone(player)
				if zone and zone.map == spawner.mapId then
					Net.Fire(player, "SystemMessage", "combat.elite2Spawned", { name = "@" .. monster:Name() })
				end
			end
		end
	end
	if data.court == 0 and spawner.alive[1] then
		for _, player in EntityService.PlayersNear(spawner.origin, PartyGrounds.ANNOUNCE) do
			Net.Fire(player, "SystemMessage", "combat.elite2Spawned", { name = "@" .. spawner.alive[1]:Name() })
		end
	end
	refreshGroupSize(spawner)
	if spawner.pack and variant == "normal" then
		startPatrol(spawner)
	end
end

-- S129: sets (or with nil removes) the group hook of spawnGroup (BloodMoonService at the start and the end).
function MonsterService.SetGroupHook(hook: GroupHook?)
	groupHook = hook
end

-- 2027-01-02: an empty sleeping group waits at its own generated place again. Kept where it last stood (out of the
-- players' view, often past wakeRadius), a ground's groups gathered on its far side and the rest of it stayed empty
-- until somebody walked there.
local function goHome(spawner: SpawnerRuntime)
	if #spawner.alive == 0 and spawner.data.variant == "normal" then
		spawner.origin = spawner.home
	end
end

-- Removes a sleeping group without rewards; it spawns fresh when a player comes back.
local function despawnGroup(spawner: SpawnerRuntime)
	for _, member in table.clone(spawner.alive) do
		MonsterService.Despawn(member)
	end
	spawner.spawned = false
	goHome(spawner)
end

local function groupIdle(spawner: SpawnerRuntime): boolean
	for _, member in spawner.alive do
		if member.state ~= "idle" then
			return false
		end
	end
	return true
end

-- Open world (Logic/GroundSpawns): moves an idle pack's centre along its loop at PACK_WALK.speedShare of its slowest
-- member's walk and its members after it in formation (the pack leader Elite in front, else the first member); on a
-- waypoint they rest and wander round their places. A pack in a fight (or going home) waits where it is.
local function walkPack(spawner: SpawnerRuntime, now: number)
	local route, walk = spawner.data.route, spawner.walk
	local cfg = GroundSpawns.rules(spawner.mapId)
	if not route or not walk or not cfg then
		return
	end
	local last = spawner.walkAt or now
	spawner.walkAt = now
	if #spawner.alive == 0 or not groupIdle(spawner) then
		return
	end
	local slowest = math.huge
	for _, member in spawner.alive do
		slowest = math.min(slowest, member.def.moveSpeed * member.speedFactor)
	end
	local rules = cfg.PACK_WALK
	local speed = slowest * Combat.wanderSpeedMul * rules.speedShare
	GroundSpawns.step(route, walk, math.min(now - last, 3), speed, function(): number
		return rules.pause.min + random:NextNumber() * (rules.pause.max - rules.pause.min)
	end)
	local base = spawner.origin.Y - spawner.offset.Y
	spawner.origin = spawner.offset
		+ Vector3.new(walk.x, MapTerrain.height(spawner.mapId, walk.x, walk.z) or base, walk.z)
	local hx, hz = GroundSpawns.heading(route, walk)
	local order: { [Monster.Monster]: number } = {}
	for i, member in spawner.alive do
		order[member] = if member.variant == "elite" then 0 else i
	end
	local members = table.clone(spawner.alive)
	table.sort(members, function(a, b)
		return order[a] < order[b]
	end)
	-- the closest two of the column stand GroundSpawns.SLOT_NEAR of its spacing apart
	local spacing = math.max(rules.spacing, bodySpacing(spawner) / GroundSpawns.SLOT_NEAR)
	for i, member in members do
		local ox, oz = GroundSpawns.slot(i, hx, hz, spacing)
		local x, z = walk.x + ox, walk.z + oz
		local y = MapTerrain.height(spawner.mapId, x, z) or base
		member:SetPackGoal(spawner.offset + Vector3.new(x, y, z), walk.wait == 0)
	end
end

-- S6 (Logic/MonsterBudget): the players' last positions and when each appeared, the cap the AI pass's time allows
-- now (MonsterBudget.adapt every ADAPT_EVERY s) and the last pass's numbers for /monsters.
local lastSeen: { [Player]: MonsterBudget.Player } = {}
local arrivedAt: { [Player]: number } = {}
local capNow = Config.MaxActiveMonsters
local aiTime, aiFrames = 0, 0
local adaptAt = 0
local ADAPT_EVERY = 60
local SLOW_PASS_MS = 50 -- a spawner pass longer than this is logged (a hitch: spawns, groups removed)
local lastPass = { budget = 0, used = 0, awake = 0, evicted = 0, waiting = 0, aiMs = 0, passMs = 0, spawned = 0 }

-- The players' positions (and `viewers` for hiddenAt), gathered once per spawner pass.
local function gatherPlayers(now: number): { MonsterBudget.Player }
	local list: { MonsterBudget.Player } = {}
	local present: { [Player]: boolean } = {}
	table.clear(viewers)
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root then
			local p = root.Position
			local at = { x = p.X, y = p.Y, z = p.Z }
			if MonsterBudget.jumped(lastSeen[player], at, BUDGET) then
				arrivedAt[player] = now -- joined, teleported, rode a wagon or came back to life
			end
			lastSeen[player] = at
			present[player] = true
			table.insert(list, at)
			local look = root.CFrame.LookVector
			local flat = math.sqrt(look.X * look.X + look.Z * look.Z)
			local fx = if flat > 1e-3 then look.X / flat else 0
			local fz = if flat > 1e-3 then look.Z / flat else 1
			table.insert(viewers, {
				x = p.X,
				y = p.Y,
				z = p.Z,
				fx = fx,
				fz = fz,
				arrived = now - (arrivedAt[player] or -math.huge) < BUDGET.arriveGrace,
			})
		end
	end
	for player in lastSeen do
		if not present[player] then
			lastSeen[player] = nil
			arrivedAt[player] = nil
		end
	end
	return list
end

-- What a group costs the budget: the size it rolled (its leader included) while it lives, else the most one spawn
-- can bring (it rolls afresh).
local function costOf(spawner: SpawnerRuntime): number
	local alive = #spawner.alive
	local rolled = if spawner.spawned and alive > 0 then #spawner.kinds + (if spawner.leaderKind then 1 else 0) else nil
	return MonsterBudget.cost(alive, rolled, spawner.maxSize)
end

-- A group that rolls a fresh place on every spawn and finds a hidden one itself (a camp's seat waits to be unseen).
local function roams(spawner: SpawnerRuntime): boolean
	local data = spawner.data
	return data.variant == "normal"
		and data.lair == nil
		and (data.post == nil or data.partner ~= nil)
		and (spawner.area ~= nil or spawner.cave ~= nil or spawner.herdRoute ~= nil)
end

-- S6: may the group's members appear now? A fixed place (a post, a loop, a patrol, a herd, an Elite, a hideout, the
-- members joining a living group) waits while a player would see it, at most hideWait s.
local function mayAppear(spawner: SpawnerRuntime, now: number, fresh: boolean): boolean
	-- 2026-12-23: an ambush joining its living partner has one place, across the road from it
	local joining = if fresh then partnerSpot(spawner) else nil
	local at = if joining then ambushPoint(spawner, joining) else spawner.origin
	if (fresh and not joining and roams(spawner)) or hiddenAt(at) then
		spawner.hideSince = nil
		return true
	end
	local since = spawner.hideSince
	if since == nil then
		spawner.hideSince = now
		return false
	end
	if now - since >= BUDGET.hideWait then
		spawner.hideSince = nil
		return true
	end
	return false
end

local function adaptCap(now: number)
	if now < adaptAt then
		return
	end
	adaptAt = now + ADAPT_EVERY
	if aiFrames == 0 then
		return
	end
	local aiMs = aiTime / aiFrames * 1000
	aiTime, aiFrames = 0, 0
	lastPass.aiMs = aiMs
	local cap = MonsterBudget.adapt(capNow, Config.MaxActiveMonsters, aiMs, Workspace:GetRealPhysicsFPS(), BUDGET)
	if cap ~= capNow then
		log:info("monster cap %d -> %d (AI pass %.2f ms per frame)", capNow, cap, aiMs)
		capNow = cap
	end
end

-- 2026-12-25: whether the ground of the group stands: a land's (and a late map's) terrain is written in the background
-- after the start (World/LandWriter), and nothing wakes on ground that is not there yet. Once true it stays.
local function grounded(spawner: SpawnerRuntime): boolean
	if not spawner.grounded then
		local at = spawner.data.position
		spawner.grounded = not WorldService.IsBuildingAt(spawner.mapId, at.x, at.z)
	end
	return spawner.grounded == true
end

local function updateSpawners()
	local now = os.clock()
	adaptCap(now)
	local positions = gatherPlayers(now)
	local groups: { MonsterBudget.Group } = table.create(#spawners)
	local inGroups = 0
	for i, spawner in spawners do
		local alive = #spawner.alive
		inGroups += alive
		groups[i] = {
			x = if grounded(spawner) then spawner.origin.X else math.huge, -- (far from everybody until it stands)
			y = spawner.origin.Y,
			z = spawner.origin.Z,
			cost = costOf(spawner),
			alive = alive,
			busy = alive > 0 and not groupIdle(spawner),
			awake = spawner.awake,
			asleep = if spawner.awake then 0 else now - spawner.asleepSince,
		}
	end
	local plan = MonsterBudget.plan(groups, positions, BUDGET, capNow, math.max(0, #monsters - inGroups))
	-- far idle sleepers go (spawn fresh on the next wake), the farthest first when the near ones need the room
	for _, i in plan.evict do
		despawnGroup(spawners[i])
	end
	for i, spawner in spawners do
		local awake = plan.awake[i]
		if awake ~= spawner.awake then
			spawner.awake = awake
			spawner.asleepSince = now
			if not awake then
				goHome(spawner)
			end
		end
		if not awake then
			spawner.walkAt = nil -- open world: a pack does not jump ahead when it wakes
			spawner.hideSince = nil
			continue
		end
		-- 2026-12-17: a patrolling pack's centre walks with it (waking, help calls and the lost-member check follow)
		if spawner.patrol and spawner.patrol.route and #spawner.alive > 0 and groupIdle(spawner) then
			local lead = spawner.alive[1]
			if lead.root.Parent ~= nil then
				spawner.origin = lead.root.Position
			end
		end
		for _, member in table.clone(spawner.alive) do
			if lostMember(spawner, member) then
				MonsterService.Despawn(member)
				spawner.respawnAt = spawner.respawnAt or now + spawner.data.respawn.min
			end
		end
		walkPack(spawner, now)
		-- open world prototype: a pack walks its route while all its members are idle (a fight stops it where it is)
		if spawner.herdRoute then
			if #spawner.alive > 0 and groupIdle(spawner) then
				moveHerd(spawner, now)
			else
				spawner.herdAt = now
			end
		end
	end
	-- 2026-12-25: a party ground's Elite leaves when its call ran out with nobody fighting it
	for _, ground in partyGrounds do
		local elite = ground.elite
		if elite and not PartyGround.step(ground.state, ground.ids, now, PartyGrounds.WINDOW, not groupIdle(elite)) then
			despawnGroup(elite)
		end
	end
	-- spawns: the most wanted groups first, while the cap (less the reserve) and this pass's share last
	local live = #monsters
	local left = BUDGET.spawnsPerTick
	local waiting = 0
	for _, i in plan.order do
		if left <= 0 then
			break
		end
		local spawner = spawners[i]
		if spawner.data.court == 0 and not PartyGround.called(partyGrounds[spawner.data.areaId :: string].state) then
			continue
		end
		local alive = #spawner.alive
		local action: string? = nil
		if spawner.respawnAt and spawner.respawnAt <= now then
			if alive == 0 then
				action = "respawn"
			elseif groupIdle(spawner) then
				action = "refill"
			end
		elseif not spawner.spawned or (alive == 0 and spawner.respawnAt == nil) then
			action = "fresh"
		elseif spawner.leaderAt and spawner.leaderAt <= now and alive > 0 and groupIdle(spawner) then
			action = "refill" -- P4: the pack leader's own respawn ran out while its pack lives
		end
		if action == nil then
			continue
		end
		local need = math.max(1, costOf(spawner) - alive)
		if live + need > capNow - BUDGET.reserve then
			continue
		end
		if not mayAppear(spawner, now, action ~= "refill") then
			waiting += 1
			continue
		end
		local before = #monsters
		if action == "refill" then
			refillGroup(spawner)
		else
			spawnGroup(spawner, action == "respawn")
		end
		local made = #monsters - before
		live += made
		left -= made
	end
	lastPass.budget = plan.budget
	lastPass.used = plan.used
	lastPass.awake = #plan.order
	lastPass.evicted = #plan.evict
	lastPass.waiting = waiting
	lastPass.spawned = BUDGET.spawnsPerTick - left
	lastPass.passMs = (os.clock() - now) * 1000
	if lastPass.passMs > SLOW_PASS_MS then
		log:warn(
			"spawner pass of %d ms (%d groups awake, %d monsters spawned, %d removed)",
			math.floor(lastPass.passMs),
			lastPass.awake,
			lastPass.spawned,
			lastPass.evicted
		)
	end
end

-- S6: the budget's numbers for /monsters: the cap now and its ceiling, the monsters the groups may hold and the awake
-- ones hold or bring, awake groups, groups removed, spawns waiting out of view and monsters spawned in the last pass,
-- its time (ms) and the AI pass's ms per frame (the last minute's average).
function MonsterService.BudgetStats(): { [string]: number }
	return {
		cap = capNow,
		max = Config.MaxActiveMonsters,
		budget = lastPass.budget,
		used = lastPass.used,
		awake = lastPass.awake,
		evicted = lastPass.evicted,
		waiting = lastPass.waiting,
		aiMs = math.floor(lastPass.aiMs * 100 + 0.5) / 100,
		passMs = math.floor(lastPass.passMs * 10 + 0.5) / 10,
		spawned = lastPass.spawned,
	}
end

-- Group statistics for /groups: groups, size distribution, active (awake) groups.
function MonsterService.GroupStats(mapId: string?): (number, { number }, number)
	local total, active = 0, 0
	local sizes = { 0, 0, 0, 0 }
	for _, spawner in spawners do
		if mapId == nil or spawner.mapId == mapId then
			total += 1
			local n = math.clamp(spawner.data.count, 1, 4)
			sizes[n] += 1
			if spawner.awake then
				active += 1
			end
		end
	end
	return total, sizes, active
end

-- Respawns the Elite IIs of a map right away (admin /e2 spawn [kind]; S134h: a cave has two, each on its own spawner):
-- every one, or only the one of `kind`. Returns false when the map has none (of that kind).
function MonsterService.RespawnElite2(mapId: string, kind: string?): boolean
	local any = false
	for _, spawner in spawners do
		if
			spawner.mapId == mapId
			and spawner.data.variant == "elite2"
			and (kind == nil or spawner.data.monster == kind)
		then
			despawnGroup(spawner)
			spawnGroup(spawner, true)
			any = true
		end
	end
	return any
end

function MonsterService.Stats(): (number, number, number, number)
	local active, sleeping, awake = 0, 0, 0
	for _, spawner in spawners do
		if spawner.awake then
			awake += 1
		end
	end
	for _, monster in monsters do
		local spawner = spawnerOf[monster]
		if spawner and not spawner.awake then
			sleeping += 1
		else
			active += 1
		end
	end
	return active, sleeping, #spawners, awake
end

-- S162e (Studio 2026-10-31, a 1.7 s server frame): an AI pass longer than SLOW_TICK seconds is logged (at most every
-- SLOW_LOG_GAP s) with the slowest monster, so a slow frame shows whether the AI loop itself took the time. The path
-- calls are not in it: Entities/PathWorker runs them outside the AI tick.
local SLOW_TICK = 0.05
local SLOW_LOG_GAP = 10
local slowLoggedAt = -math.huge

local function tick()
	local now = os.clock()
	local slowest, slowestTime, stepped = nil, 0, 0
	for _, monster in table.clone(monsters) do
		local due = nextTick[monster]
		if due and now >= due then
			nextTick[monster] = due + TICK
			if now - due > TICK * 4 then
				nextTick[monster] = now + TICK -- fell behind (sleep or hitch): do not burst
			end
			local spawner = spawnerOf[monster]
			-- S28 training dummies (admin /dummy) have no AI: they stand, take hits and never fight back.
			if (monster :: any).dummy then
				continue
			end
			if spawner == nil or spawner.awake or monster.state ~= "idle" then
				local began = os.clock()
				local ok, err = pcall(function()
					monster:Step(now)
				end)
				if not ok then
					log:error("%s AI error: %s", monster.def.id, tostring(err))
				end
				local took = os.clock() - began
				stepped += 1
				if took > slowestTime then
					slowest, slowestTime = monster, took
				end
			end
		end
	end
	local total = os.clock() - now
	aiTime += total
	aiFrames += 1
	if total > SLOW_TICK and now - slowLoggedAt > SLOW_LOG_GAP then
		slowLoggedAt = now
		log:warn(
			"AI pass of %d ms (%d monsters, slowest %s %d ms)",
			math.floor(total * 1000),
			stepped,
			if slowest then slowest.def.id else "-",
			math.floor(slowestTime * 1000)
		)
	end
end

function MonsterService.Init(registry)
	EntityService = registry.Get("EntityService")
	ZoneService = registry.Get("ZoneService")
	ResourceService = registry.Get("ResourceService")
	PlayerStateService = registry.Get("PlayerStateService")
	StatusEffectService = registry.Get("StatusEffectService")
	WorldService = registry.Get("WorldService")

	folder = Instance.new("Folder")
	folder.Name = "Monsters"
	folder.Parent = Workspace

	if not ServerMode.isWorld() then
		return -- S127: no monsters on arena/tournament servers (the empty folder stays)
	end
	-- S6: the groups the server runs (Logic/SpawnerPlan: Data/Spawns with the area copies, packs and patrols)
	local function vec(p: SpawnerPlan.Point): Vector3
		return Vector3.new(p.x, p.y, p.z)
	end
	for _, e in
		SpawnerPlan.all(Spawns.byMap, function(message: string)
			log:warn("%s", message)
		end)
	do
		local spawner: SpawnerRuntime = {
			data = e.data,
			mapId = e.mapId,
			offset = vec(e.offset),
			origin = vec(e.origin),
			home = vec(e.origin),
			alive = {},
			respawnAt = nil,
			spawned = false,
			awake = false,
			asleepSince = 0,
			kinds = e.kinds,
			variant = e.variant,
			area = e.area,
			areas = e.areas,
			cave = e.cave,
			size = e.size,
			leader = e.leader,
			pack = e.pack,
			patrol = e.patrol,
			homes = e.homes,
			walk = e.walk,
			herdRoute = e.herdRoute,
			herdWalk = e.herdWalk,
			maxSize = e.maxSize,
			shape = e.shape,
			turn = 0,
		}
		table.insert(spawners, spawner)
		if e.indexed then
			spawnerById[e.data.id] = spawner
		end
		local court = e.data.court
		if court then
			local areaId = e.data.areaId :: string
			local ground: PartyRuntime = partyGrounds[areaId] or { ids = {}, elite = nil, state = PartyGround.new() }
			partyGrounds[areaId] = ground
			if court == 0 then
				ground.elite = spawner
			else
				table.insert(ground.ids, e.data.id)
			end
		end
	end
end

-- Spawners within `radius` of a position, nearest first (admin /nearby).
function MonsterService.SpawnersNear(
	position: Vector3,
	radius: number
): {
	{
		id: string,
		monster: string,
		variant: string,
		alive: number,
		count: number,
		distance: number,
	}
}
	local result = {}
	for _, spawner in spawners do
		local distance = (spawner.origin - position).Magnitude
		if distance <= radius then
			table.insert(result, {
				id = spawner.data.id,
				monster = spawner.data.monster,
				variant = spawner.data.variant,
				alive = #spawner.alive,
				count = spawner.data.count,
				distance = math.floor(distance),
			})
		end
	end
	table.sort(result, function(a, b)
		return a.distance < b.distance
	end)
	return result :: any
end

function MonsterService.Start()
	if not ServerMode.isWorld() then
		return -- S127: no spawner loop on arena/tournament servers
	end
	task.spawn(function()
		while true do
			local ok, err = pcall(function()
				updateSpawners()
			end)
			if not ok then
				log:error("spawner update failed: %s", tostring(err))
			end
			task.wait(1)
		end
	end)
	RunService.Heartbeat:Connect(tick)
	-- walka-ai P7: healing a player draws the attention of the monsters fighting that player (Temperaments.RULES
	-- healThreat per HP healed; per heal only the monsters near the healed player (EntityService grid, within
	-- Config.EffectRadius) with that player on their threat list, no new loop per frame)
	ResourceService.Healed:Connect(function(target: Player, amount: number, source: Player?, kind: string?)
		if kind ~= "heal" or not source or source == target or amount <= 0 then
			return
		end
		local targetEntity = EntityService.GetPlayerEntity(target)
		local at = if targetEntity then EntityService.Position(targetEntity) else nil
		if not at then
			return
		end
		local threat = amount * Temperaments.RULES.healThreat
		for _, entity in EntityService.QueryMonsters(at, Config.EffectRadius) do
			local monster = entity.monster
			if monster and monster.threat[target] ~= nil and monster:IsAlive() and monster.state ~= "return" then
				monster:AddThreat(source, threat)
			end
		end
	end)
	log:info("%d spawners loaded", #spawners)
end

return MonsterService
