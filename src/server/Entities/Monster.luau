--!strict
-- One monster: model, stats, threat table and AI (DESIGN §15.1).
--   idle   : wander within Combat.wanderRadius of the group centre (a member of a group: round its own place in it), look for players in aggro range; out of
--            combat it slowly regains HP (S22, Logic/Leash.regen)
--   chase  : follow the highest-threat valid target; goes home by Logic/Leash.shouldReturn (S22: soft leash
--            while nobody hits the group, hard leash, lost target); S162e: evades when it cannot reach its target
--   cast   : Elite II special: telegraph for `windup` seconds, then resolve. S134c: a world event commander also has
--            extra abilities (SetExtraAbilities: big blows to dodge and a shared blow, the bosses 2.0 telegraph and
--            resolve options of Logic/BossMechanics). S134e: an Elite / Elite II has a kit (Data/MonsterAbilities.KITS:
--            Crushing Blow, Pounce, the throw at a fleeing target; Heavy Blow), picked by Logic/MonsterCast
--            together with its own ability; a target-centred area is frozen on the ground under the target
--   return : walk back to its place in the group, else the group centre (S22: no healing, no invulnerability; a hit within the hard leash
--            turns it back into the fight), then to its own spot and idle. Bosses keep the old return: their
--            arena centre, full HP and invulnerable on the way. S162e evade (`evading`): the same walk home, but
--            immune, at full HP, with its damage record cleared, and no aggro by sight for a while once home.
--            2026-12-29: past the hard leash it goes home immune too (`evading`), but keeps its wounds and its damage record.
--   dead   : waiting for MonsterService to remove the model
-- Chasing and going home steer around obstacles (FIX 2026-10-09, Logic/Steer): two short rays (step and hip
-- height) probe the way ahead; a blocked way takes the first clear angle to one side and keeps that side a while.
-- S162e (owner's tester 2026-10-31: monsters stuck on rocks, trees, houses and ledges were cheesed with ranged
-- attacks; Logic/Pursuit): while two long rays say the straight way to the goal is blocked, the monster asks
-- PathfindingService for a path (its agent size from its body, within the server's budget, at most every
-- Combat.pathGap seconds) and walks its points; no progress towards where it walks for Combat.pursuitRepath s = a new
-- path; no path, or still no progress after Combat.pursuitEvade s, while its blow, shot or throw cannot reach the
-- target = it evades (bosses and their helpers never do). The low probe ray sits at Pursuit.stepHeight: what lies
-- lower is walked over (only the root collides), so a monster no longer turns at small ledges.
-- S162m (owner 2026-10-25, docs/ANIM-WZORCE §9; Logic/MonsterMove): a walk while idle, a trot home, a run in the fight
-- (the "Gait" attribute); a melee monster walks on to meleeApproach x its reach; an ability with `dash` really travels
-- (Dash* attributes); "SpawnedAt" = server time of the spawn (the clients' appear animation).
-- Damage resolution, telegraphs and rewards are delegated to the Context given by MonsterService, so this
-- module never talks to other services directly.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local AreaProfiles = require(Shared.Data.AreaProfiles)
local BasicBlow = require(Shared.Logic.BasicBlow)
local BossMechanics = require(Shared.Logic.BossMechanics)
local Bosses = require(Shared.Data.Bosses)
local ChaseTest = require(Shared.Logic.ChaseTest)
local Combat = require(Shared.Data.Combat)
local Leash = require(Shared.Logic.Leash)
local LevelLock = require(Shared.Logic.LevelLock)
local MonsterAbilities = require(Shared.Data.MonsterAbilities)
local MonsterCast = require(Shared.Logic.MonsterCast)
local MonsterMind = require(Shared.Logic.MonsterMind)
local MonsterMove = require(Shared.Logic.MonsterMove)
local MonsterStats = require(Shared.Logic.MonsterStats)
local PathWorker = require(script.Parent.PathWorker)
local Monsters = require(Shared.Data.Monsters)
local Pursuit = require(Shared.Logic.Pursuit)
local RigBuilder = require(script.Parent.RigBuilder)
local Steer = require(Shared.Logic.Steer)
local Temperaments = require(Shared.Data.Temperaments)
local Traits = require(Shared.Logic.Traits)

export type State = "idle" | "chase" | "cast" | "return" | "dead"

export type Context = {
	findPlayers: (position: Vector3, radius: number) -> { Player },
	playerPosition: (player: Player) -> Vector3?,
	playerLevel: (player: Player) -> number,
	-- Alive, in the world and not standing in a safe (green) zone.
	canTarget: (monster: any, player: Player) -> boolean,
	isSafePosition: (position: Vector3) -> boolean,
	basicAttack: (monster: any, player: Player) -> (),
	-- S134c: `opts` = CombatService.TelegraphOpts / ResolveOpts (the bosses 2.0 mechanics of extra abilities)
	telegraph: (monster: any, ability: MonsterAbilities.Ability, area: CFrame, opts: any?) -> (),
	resolveAbility: (monster: any, ability: MonsterAbilities.Ability, area: CFrame, opts: any?) -> (),
	died: (monster: any) -> (),
	moved: (monster: any) -> (),
	-- Status effects (StatusEffectService): stunned/frozen monsters do nothing, rooted ones cannot move,
	-- a taunting player overrides the threat table.
	isDisabled: (monster: any) -> boolean,
	isRooted: (monster: any) -> boolean,
	isSilenced: ((monster: any) -> boolean)?, -- drzewka 2.0 Mag: no ability casts (Runist's Silence)
	taunter: (monster: any) -> Player?,
	-- A player newly joined the monster's threat list (S19: the rest of the group joins the fight).
	engaged: ((monster: any, player: Player) -> ())?,
	-- Most recent time (os.clock) a player hit any monster of this one's group (S22: the group shares the leash
	-- and the regeneration delay); nil = only the monster's own hits count.
	groupLastHit: ((monster: any) -> number)?,
	attackSlow: ((monster: any) -> number)?, -- % attack slow from status effects (enemyAttackSlow, S63)
	-- S72 (ROZWOJ 10.3, Menace): threat multiplier of a player's damage (the threat hook); nil = 1. Kill credit
	-- (damageBy) never uses it.
	threatMultiplier: ((monster: any, player: Player) -> number)?,
	-- S134c: ground below a point (a "random" ability lands on the chosen fighter's ground, not the caster's).
	-- S134e: also a "target" one (the target's ground: on a slope the caster's height missed it).
	groundAt: ((position: Vector3) -> Vector3)?,
	-- S134e: the kit's throw at a fleeing target (a regular ranged blow, CombatService.monsterHitsPlayer)
	rangedThrow: ((monster: any, player: Player, params: any) -> ())?,
	-- S134f: a player's damage was booked in damageBy (CombatService.MonsterDamaged, the fight meter).
	damaged: ((monster: any, player: Player, dealt: number) -> ())?,
	-- S159: a regular blow winds up (the clients pose the draw; CombatService.MonsterWindup); S159a `shot` says what
	-- (melee / arrow / bolt / throw) for the draw's pose
	attackWind: ((monster: any, player: Player, seconds: number, shot: string?) -> ())?,
	-- S162e: the monster evades (its target cannot be reached): debuffs off, the clients show "Evade" over it to
	-- `player` (the target it gave up on)
	evaded: ((monster: any, player: Player?) -> ())?,
	-- walka-ai P5 (2026-12-15): the monster noticed `player` by sight (the clients show "!" over it)
	alerted: ((monster: any, player: Player) -> ())?,
	-- 2026-12-25 (party grounds, ability.heal): the ally of the monster's group to heal (nil: none needs it), and an
	-- ally that got `amount` HP back
	woundedAlly: ((monster: any, heal: any) -> any?)?,
	healed: ((monster: any, ally: any, amount: number) -> ())?,
	-- walka-telegrafy P1: a stun broke the cast of `ability` (the clients shatter its circle, "Interrupted!")
	interrupted: ((monster: any, ability: MonsterAbilities.Ability, area: CFrame?) -> ())?,
}

local Monster = {}
Monster.__index = Monster

local windUp: (self: any, target: Player) -> ()

export type Monster = typeof(setmetatable(
	{} :: {
		def: Monsters.MonsterDef,
		variant: MonsterStats.Variant,
		stats: MonsterStats.MonsterStats,
		hp: number,
		model: Model,
		root: BasePart,
		humanoid: Humanoid,
		spawnCFrame: CFrame,
		ctx: Context,
		state: State,
		target: Player?,
		threat: { [Player]: number },
		damageBy: { [Player]: number },
		invulnerable: boolean,
		-- audit lochy 2026-12-15: the hits of players are multiplied by this (nil = 1; a boss script sets it)
		damageTakenMul: number?,
		-- bossy.walka: a dungeon boss's living fighters in the arena; while there are any it never walks home healed
		-- (Entities/Boss sets it)
		arenaFighters: (() -> { Player })?,
		nextAttack: number,
		nextAbility: number,
		nextWander: number,
		castEnd: number,
		castArea: CFrame?,
		ability: MonsterAbilities.Ability?,
		-- S134c: the ability being cast (own or extra) and the extra abilities of a world event commander: list order
		-- = priority (its own ability last), each with its own ready time, a gap after every cast (`extraGap`), the
		-- fighters the random ones aim at and the shared blow hits when nobody stands in it, and a hook on each cast
		castAbility: MonsterAbilities.Ability?,
		healing: any?, -- 2026-12-25: the ally the heal being cast is for
		extra: { MonsterAbilities.Ability }?,
		extraNext: { [string]: number },
		extraGap: number,
		nextGlobal: number,
		fighters: (() -> { Player })?,
		onCast: ((ability: MonsterAbilities.Ability, area: CFrame) -> ())?,
		-- S134e: the kit (nil = none), its abilities' ready times, when the last ability landed, since when the target
		-- is out of reach (0 = in reach) and the next throw
		kit: MonsterAbilities.Kit?,
		kitNext: { [string]: number },
		lastCast: number,
		outOfReachSince: number,
		nextThrow: number,
		-- S159: the regular blow being wound up: a token that a stun or a cast cancels
		windToken: number,
		returnStarted: number,
		random: Random,
		entity: any, -- EntityService entity (set by MonsterService)
		spawnerId: string?,
		damageOverride: number?,
		speedFactor: number,
		haste: number, -- bossy.walka: a boss phase's haste; apart from speedFactor, which every status change rewrites
		-- Bosses: own leash range (arena) and no rewards through CombatService.
		leashRange: number?,
		-- S134d: an Invasion zone monster's hard leash from its home (keeps it inside the zone; nil = Combat.leashMax)
		leashHard: number?,
		-- S160: an Invasion zone monster's own target pick (any player inside the zone, shared out among the zone's
		-- monsters; WorldEventService); nil = the usual aggro by range and level
		aggroPicker: ((any) -> Player?)?,
		-- S134d: EXP of its kill x this (CombatService; the Invasion zone's monsters), nil = 1
		expMul: number?,
		-- Centre of the monster's group (S19): wander and leash around it instead of the own spawn point.
		home: Vector3?,
		isBoss: boolean?,
		-- S149: a world boss walks home at its current HP and stays hittable (the party may regroup in the open)
		keepHp: boolean?,
		-- kurhan R07: a boss going home takes up the fight again when hit within this many studs of home (nil: never)
		reengage: number?,
		-- Boss helpers (2026-10-10): no items and no gold when they die.
		summoned: boolean?,
		-- S149: the world boss's helpers: no EXP either (CombatService gives nothing)
		noReward: boolean?,
		-- S32: highest level of the monster's spawner (drops never get a higher item level).
		levelCap: number?,
		-- S157 (Logic/LevelLock): the highest player level that may fight this monster (nil = everyone).
		capLevel: number?,
		-- S22 leash: last hit by a player.
		lastHit: number,
		-- S72: the player whose damage brought HP to 0; nil for the environment.
		killedBy: Player?,
		lastStep: number,
		-- S162e (Logic/Pursuit): the last progress towards where it walks (os.clock), the studs gained since, the root's
		-- position at the last tick and the point it walked to (the goal or the path's next point)
		progressAt: number,
		progressAcc: number,
		lastPos: Vector3,
		walkGoal: Vector3?,
		-- S162e: the path (PathfindingService points, the next one, the goal it leads to), whether one is being computed,
		-- when the last one was asked, when an answer last found no way (0 = never) and a token that drops late answers
		path: { Vector3 }?,
		pathIndex: number,
		pathGoal: Vector3?,
		pathPending: boolean,
		pathAskedAt: number,
		pathFailedAt: number,
		pathToken: number,
		pathSticky: boolean, -- keep to the path even where the way looks clear (a stalled monster's new path)
		-- path answers in a row with no way (Combat.pathFailEvade of them = evade), since a path found or a blow in reach
		pathFailStreak: number,
		-- S162e: evading (immune, going home) and until when it ignores players by sight after an evade (os.clock)
		evading: boolean,
		calmUntil: number,
		-- S162e: the admin chase test's record (Logic/ChaseTest; /chasetest), nil on every other monster
		probe: ChaseTest.Probe?,
		-- Obstacle steering: the side of the current detour (-1, 0, 1) and until when it is kept.
		detourSide: number,
		detourUntil: number,
		-- S101: patrol route (world event champion): waypoints, the current one, rest until (0 = walking), the rest
		-- on each waypoint and the next MoveTo while walking. `home` = the champion's own position while walking (the
		-- leash and the return point at the spot where a fight starts), the waypoint while resting.
		patrol: { Vector3 }?,
		patrolIndex: number,
		patrolWaitUntil: number,
		patrolPause: number,
		-- 2026-12-17 (Logic/AshenPatrol): a patrol's own rest per waypoint (0 = walk on, no stop); nil = patrolPause
		patrolPauses: { number }?,
		nextPatrolMove: number,
		-- open world (MonsterService, Logic/GroundSpawns): a pack member's place in the walking pack (nil = resting:
		-- it wanders round `home`), whether it belongs to a pack, its next steer; `hold`: it waits on its post (a camp,
		-- an ambush) and never wanders. `packed` is also set by Follow (Frostpeak herds, Logic/FrostPacks): after a
		-- fight the member walks back to its pack's moving centre (`home`), not to its spawn point
		packGoal: Vector3?,
		packed: boolean,
		-- 2026-12-24 (Logic/GroupSpots, MonsterService): its own place in its group and the studs it strolls round it: it
		-- idles and comes home there, never where another member stands. nil = round `home` (a lone or event monster)
		place: Vector3?,
		placeRoom: number,
		nextPackMove: number,
		hold: boolean,
		-- S162m: the pace mirrored as "Gait"; a cast's token (a stun or a new cast drops its dash); the running dash's
		-- speed and until when it runs (os.clock, 0 = none); whether Dash* attributes announce a flight now
		gait: MonsterMove.Gait,
		castToken: number,
		dashSpeed: number,
		dashUntil: number,
		dashOn: boolean,
		-- walka-ai (2026-12-15, Data/Temperaments, Logic/MonsterMind): its temperament, whether it never attacks first,
		-- until when it stands after noticing a player ("!"), whether it fled this fight and until when it runs (and
		-- where), its catch-up run (until, last start), its place around the target (radians, nil = none) and its
		-- last back step (ranged)
		temper: Temperaments.Temperament,
		calm: boolean,
		alertUntil: number,
		fled: boolean,
		fleeUntil: number,
		fleePoint: Vector3?,
		burstUntil: number,
		lastBurst: number,
		bearing: number?,
		lastBack: number,
		-- Hunter A P6d (Decoy): the point it goes for instead of its target and until when (os.clock); nil = none
		decoyAt: Vector3?,
		decoyUntil: number?,
	},
	Monster
))

-- walka-ai P2: the places melee monsters took around each player (radians), so a group spreads around its target.
local places: { [Player]: { [any]: number } } = setmetatable({}, { __mode = "k" }) :: any

function Monster.new(
	def: Monsters.MonsterDef,
	variant: MonsterStats.Variant,
	level: number,
	spawnCFrame: CFrame,
	ctx: Context,
	parent: Instance,
	attributes: { [string]: any }?,
	extraMods: MonsterStats.Mods?
): Monster
	-- S32: members of bigger groups hit softer (Combat.groupDamageMul). S33: the area profile's HP and attack.
	-- S101: `extraMods` (world event commander / champion) multiply the profile's.
	local groupSize = attributes and (attributes :: any).GroupSize
	local areaId = attributes and (attributes :: any).AreaId
	local profile = AreaProfiles.ofArea(if type(areaId) == "string" then areaId else nil)
	local mods: MonsterStats.Mods? = profile
	if extraMods then
		mods = {
			hpMul = (if profile then profile.hpMul else 1) * (extraMods.hpMul or 1),
			atkMul = (if profile then profile.atkMul else 1) * (extraMods.atkMul or 1),
		}
	end
	local stats =
		MonsterStats.compute(def, level, variant, if type(groupSize) == "number" then groupSize else nil, mods)
	local model = RigBuilder.build(def, variant, stats.scale)
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart
	local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid

	model:SetAttribute("MonsterId", def.id)
	model:SetAttribute("Variant", variant)
	model:SetAttribute("NameKey", (def.nameKeys :: any)[variant] or def.nameKeys.normal)
	model:SetAttribute("Level", stats.level)
	if profile then
		model:SetAttribute("AreaProfile", profile.id) -- S33: the target plate shows the profile's icon
	end
	model:SetAttribute("MaxHp", stats.maxHp)
	model:SetAttribute("Hp", stats.maxHp)
	-- S162m: the spawn's server time (Workspace:GetServerTimeNow, the clients' clock too) for the appear animation, and
	-- the idle pace (Logic/MonsterMove)
	model:SetAttribute("SpawnedAt", Workspace:GetServerTimeNow())
	model:SetAttribute("Gait", MonsterMove.gaitOf("idle"))
	humanoid.WalkSpeed = def.moveSpeed * MonsterMove.speedMul(MonsterMove.gaitOf("idle"), Combat :: any)
	model:PivotTo(spawnCFrame + Vector3.new(0, humanoid.HipHeight + root.Size.Y / 2, 0))
	-- Group attributes (GroupId, GroupSize) must be there before the model replicates.
	for name, value in (attributes or {}) :: { [string]: any } do
		model:SetAttribute(name, value)
	end
	model.Parent = parent
	root:SetNetworkOwner(nil)

	-- elites audit 2026-12-15 (P3): an Elite II casts its kind's ability as written, an Elite the weaker copy
	-- (MonsterAbilities.own, ELITE_OWN); walka-ai P3: a normal monster casts the light version of it
	-- (Logic/MonsterMind.light)
	local ability = MonsterAbilities.own(def.ability, variant)
	if not ability and variant == "normal" and def.ability then
		local own = MonsterAbilities.get(def.ability)
		ability = if own then MonsterMind.light(own :: any) :: any else nil
	end
	-- walka-ai P1: the temperament's aggro range (family, level) and the gentle first meadows
	stats.aggroRange =
		MonsterMind.aggroRange(def.id, def.family, stats.level, variant, Combat.variants[variant].aggroRange)

	local self = setmetatable({
		def = def,
		variant = variant,
		stats = stats,
		hp = stats.maxHp,
		model = model,
		root = root,
		humanoid = humanoid,
		spawnCFrame = spawnCFrame,
		ctx = ctx,
		state = "idle" :: State,
		target = nil,
		threat = {},
		damageBy = {},
		invulnerable = false,
		nextAttack = 0,
		nextAbility = 0,
		nextWander = os.clock() + math.random() * 4,
		castEnd = 0,
		castArea = nil,
		ability = ability,
		castAbility = nil,
		extra = nil,
		extraNext = {},
		extraGap = 0,
		nextGlobal = 0,
		fighters = nil,
		onCast = nil,
		kit = MonsterAbilities.kit(variant),
		kitNext = {},
		lastCast = -math.huge,
		outOfReachSince = 0,
		nextThrow = 0,
		windToken = 0,
		returnStarted = 0,
		random = Random.new(),
		entity = nil,
		spawnerId = nil,
		damageOverride = nil,
		speedFactor = 1,
		haste = 1,
		leashRange = nil,
		leashHard = nil,
		aggroPicker = nil,
		expMul = nil,
		home = nil,
		isBoss = nil,
		keepHp = nil,
		reengage = nil,
		summoned = nil,
		noReward = nil,
		levelCap = nil,
		capLevel = nil,
		lastHit = 0,
		lastStep = os.clock(),
		progressAt = 0,
		progressAcc = 0,
		lastPos = spawnCFrame.Position,
		walkGoal = nil,
		path = nil,
		pathIndex = 1,
		pathGoal = nil,
		pathPending = false,
		pathAskedAt = -math.huge,
		pathFailedAt = 0,
		pathToken = 0,
		pathSticky = false,
		pathFailStreak = 0,
		evading = false,
		calmUntil = 0,
		probe = nil,
		detourSide = 0,
		detourUntil = 0,
		patrol = nil,
		patrolIndex = 1,
		patrolWaitUntil = 0,
		patrolPause = 0,
		patrolPauses = nil,
		nextPatrolMove = 0,
		packGoal = nil,
		packed = false,
		place = nil,
		placeRoom = 0,
		nextPackMove = 0,
		hold = false,
		gait = MonsterMove.gaitOf("idle"),
		castToken = 0,
		dashSpeed = 0,
		dashUntil = 0,
		dashOn = false,
		temper = Temperaments.of(def.id, def.family),
		calm = MonsterMind.calm(def.id, def.family, stats.level, variant, def.passive),
		alertUntil = 0,
		fled = false,
		fleeUntil = 0,
		fleePoint = nil,
		burstUntil = 0,
		lastBurst = -math.huge,
		bearing = nil,
		lastBack = -math.huge,
	}, Monster)
	return self
end

function Monster.IsAlive(self: Monster): boolean
	return self.state ~= "dead"
end

function Monster.Position(self: Monster): Vector3
	return self.root.Position
end

function Monster.Name(self: Monster): string
	return (self.def.nameKeys :: any)[self.variant] or self.def.nameKeys.normal
end

local function flat(v: Vector3): Vector3
	return Vector3.new(v.X, 0, v.Z)
end

local function distanceFlat(a: Vector3, b: Vector3): number
	return (flat(a) - flat(b)).Magnitude
end

-- Wander / leash centre: the group centre, or the own spawn point.
local function homeOf(self: Monster): Vector3
	return self.home or self.spawnCFrame.Position
end

local function setHp(self: Monster, hp: number)
	self.hp = math.clamp(hp, 0, self.stats.maxHp)
	self.model:SetAttribute("Hp", math.ceil(self.hp))
end

local function face(self: Monster, position: Vector3)
	local from = self.root.Position
	local look = Vector3.new(position.X, from.Y, position.Z)
	if (look - from).Magnitude > 0.1 then
		self.root.CFrame = CFrame.lookAt(from, look)
	end
end

-- Who the monster is fighting, mirrored as "AggroUserId" so clients can pick their next target (S16).
local function setTarget(self: Monster, player: Player?)
	if self.target ~= player then
		local old = self.target
		local taken = old and places[old]
		if taken then
			taken[self] = nil
		end
		self.bearing = nil
		self.target = player
		self.outOfReachSince = 0 -- S134e: a new target is not fleeing yet
		self.model:SetAttribute("AggroUserId", if player then player.UserId else nil)
	end
end

local function stop(self: Monster)
	self.humanoid:MoveTo(self.root.Position)
end

-- S162m: WalkSpeed = moveSpeed x the pace of the state (Logic/MonsterMove: walk, trot, run) x the status factor, or a
-- running dash's own speed; the pace is mirrored as the attribute "Gait" (the clients' walk / trot / run).
local function applyPace(self: Monster)
	local gait: MonsterMove.Gait = MonsterMove.gaitOf(self.state)
	if gait ~= self.gait then
		self.gait = gait
		self.model:SetAttribute("Gait", gait)
	end
	local speed = if self.dashUntil > os.clock()
		then self.dashSpeed
		else self.def.moveSpeed * MonsterMove.speedMul(gait, Combat :: any)
	-- walka-ai P6: the catch-up run after a fleeing target
	if self.burstUntil > os.clock() and gait == "run" then
		speed *= Temperaments.RULES.burstMul
	end
	self.humanoid.WalkSpeed = speed * self.speedFactor * self.haste
end

-- Rays of the steering probe ignore monsters and characters: only the world blocks the way.
local probeParams = RaycastParams.new()
probeParams.FilterType = Enum.RaycastFilterType.Exclude
probeParams.RespectCanCollide = true
probeParams.IgnoreWater = true
local probeRefresh = 0

local function refreshProbeFilter()
	local now = os.clock()
	if now - probeRefresh < 2 then
		return
	end
	probeRefresh = now
	local ignore: { Instance } = {}
	local monsters = Workspace:FindFirstChild("Monsters")
	if monsters then
		table.insert(ignore, monsters)
	end
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(ignore, player.Character)
		end
	end
	probeParams.FilterDescendantsInstances = ignore
end

-- The ground under the root (the feet), from the hip height.
local function feetY(self: Monster): number
	return self.root.Position.Y - self.root.Size.Y / 2 - self.humanoid.HipHeight
end

-- Whether something solid (not a walkable slope) is within `reach` studs of `self` in the flat direction. S162e: the low
-- ray at Pursuit.stepHeight (was 1.5 studs for every body): a lower obstacle passes under the root.
local function probeBlocked(self: Monster, dx: number, dz: number, reach: number): boolean
	local root = self.root
	local direction = Vector3.new(dx, 0, dz) * reach
	local feet = feetY(self)
	for _, y in { feet + Pursuit.stepHeight(self.humanoid.HipHeight), root.Position.Y } do
		local hit = Workspace:Raycast(Vector3.new(root.Position.X, y, root.Position.Z), direction, probeParams)
		if hit and hit.Normal.Y < 0.6 then
			return true
		end
	end
	return false
end

-- Walks towards `goal`, around obstacles (FIX 2026-10-09: straight MoveTo got monsters stuck on rocks and trees).
local function steerTo(self: Monster, goal: Vector3)
	local from = self.root.Position
	local offset = Vector3.new(goal.X - from.X, 0, goal.Z - from.Z)
	local distance = offset.Magnitude
	local reach = math.min(distance, Combat.steerLookAhead + self.root.Size.Z / 2)
	if distance < 2 or reach < 1 then
		self.humanoid:MoveTo(goal)
		return
	end
	refreshProbeFilter()
	local now = os.clock()
	local prefer = if now < self.detourUntil then self.detourSide else nil
	local dx, dz, side = Steer.choose(offset.X, offset.Z, function(x, z)
		return probeBlocked(self, x, z, reach)
	end, prefer)
	if side == 0 then
		self.humanoid:MoveTo(goal)
		return
	end
	self.detourSide = side
	self.detourUntil = now + Combat.steerHold
	self.humanoid:MoveTo(from + Vector3.new(dx, 0, dz) * (reach + 2))
end

-- S162e: a player's root stands this high over the ground (R15: hip height 2 + half the root); chase goals are ground
-- points under the target.
local PLAYER_ROOT_UP = 3

-- S162e: whether the straight way to the ground point `goal` is blocked: a ray at step height and one at the root's
-- height, both rising or falling with the ground between the two ends; a hit on a walkable slope (a hill) is no block.
local function wayBlocked(self: Monster, goal: Vector3): boolean
	local from = self.root.Position
	local offset = Vector3.new(goal.X - from.X, 0, goal.Z - from.Z)
	if offset.Magnitude < 1 then
		return false
	end
	refreshProbeFilter()
	local feet = feetY(self)
	for _, up in { Pursuit.stepHeight(self.humanoid.HipHeight), from.Y - feet } do
		local start = Vector3.new(from.X, feet + up, from.Z)
		local hit = Workspace:Raycast(start, Vector3.new(goal.X, goal.Y + up, goal.Z) - start, probeParams)
		if hit and hit.Normal.Y < 0.6 then
			return true
		end
	end
	return false
end

-- S162e: whether a shot or a throw from the monster's mouth height meets nothing solid on its way to the target's root
-- (a ranged monster no longer shoots through walls and rocks).
local function sightTo(self: Monster, targetPosition: Vector3): boolean
	refreshProbeFilter()
	local root = self.root
	local muzzle = root:FindFirstChild("Muzzle")
	local y = if muzzle and muzzle:IsA("Attachment") then muzzle.WorldPosition.Y else root.Position.Y
	local from = Vector3.new(root.Position.X, y, root.Position.Z)
	return Workspace:Raycast(from, targetPosition - from, probeParams) == nil
end

-- S162e (Studio test 2026-10-31: a wolf under a target on a roof counted as in reach by the flat distance, never gave
-- up and its blows landed through 34 studs of air): whether a melee blow reaches up (or down) to a target standing on
-- the ground height `groundY` (Logic/Pursuit.meleeReaches: Combat.meleeUp, a tall body half its height; meleeDown).
local function meleeHeightOk(self: Monster, groundY: number): boolean
	local hip = self.humanoid.HipHeight
	return Pursuit.meleeReaches(groundY - feetY(self), hip + self.root.Size.Y, Combat :: any)
end

-- S162e: the ground a player stands on: the surface under the root (a jumping player still stands on the ground it left,
-- so a hop does not dodge a blow), or the root's height less PLAYER_ROOT_UP with nothing within TARGET_GROUND_PROBE.
local TARGET_GROUND_PROBE = 12
local function targetGround(targetPosition: Vector3): number
	refreshProbeFilter()
	local standing = targetPosition.Y - PLAYER_ROOT_UP
	local hit = Workspace:Raycast(targetPosition, Vector3.new(0, -TARGET_GROUND_PROBE, 0), probeParams)
	return if hit then math.min(standing, hit.Position.Y) else standing
end

-- S162e: whether the monster's blow or shot reaches a target whose root is at `targetPosition`, `flat` studs away on
-- the flat: a blow by the flat reach and the height, a shot by the reach in 3D and a clear line (`seen`, asked last).
local function reaches(self: Monster, targetPosition: Vector3, flat: number, seen: () -> boolean): boolean
	local reach = self.stats.range + self.root.Size.Z / 2
	if self.def.attack == "melee" then
		return flat <= reach and meleeHeightOk(self, targetGround(targetPosition))
	end
	return (targetPosition - self.root.Position).Magnitude <= reach and seen()
end

-- S162e: PathfindingService agents by size (Logic/Pursuit.agent rounds a body up to a few, one navmesh per size).
-- Monsters cannot jump, climb or swim (RigBuilder), so their paths neither: water costs extra and is walked only when
-- there is no other way.
local agents: { [string]: { [string]: any } } = {}
local pathBucket = Pursuit.newBucket(Combat :: any, os.clock())
local WATER_COST = 10
local WAYPOINT_SPACING = 6
-- Hunter A P6d (Decoy): studs from the decoy where a monster stops and waits
local DECOY_REACH = 3

local function agentOf(self: Monster): { [string]: any }
	local size = self.root.Size
	local radius, height = Pursuit.agent(size.X, size.Y, size.Z, self.humanoid.HipHeight)
	local key = `{radius}|{height}`
	local agent = agents[key]
	if not agent then
		agent = {
			AgentRadius = radius,
			AgentHeight = height,
			AgentCanJump = false,
			AgentCanClimb = false,
			WaypointSpacing = WAYPOINT_SPACING,
			Costs = { Water = WATER_COST },
		}
		agents[key] = agent
	end
	return agent
end

-- S162e: drops the path and any answer still on its way.
local function dropPath(self: Monster)
	self.path = nil
	self.pathGoal = nil
	self.pathPending = false
	self.pathSticky = false
	self.pathToken += 1
	self.pathFailStreak = 0
	PathWorker.cancel(self)
end

-- S162e: asks for a path to the ground point `goal` (queued: Entities/PathWorker calls PathfindingService outside the AI
-- tick), at most every Combat.pathGap seconds per monster and within the server's budget (Logic/Pursuit.take); a refused
-- ask is simply tried again on a later tick. A success replaces the path, "no way" is remembered as pathFailedAt and
-- counted in pathFailStreak, unless an end of the path lay within the agent's radius of a part (PathWorker.tight,
-- Studio 2026-11-01: a target with its back to a wall or a monster pressed into a fence is off the navmesh; that "no
-- way" says nothing about the way, so it does not count towards the evade, only the stall rules do).
local function requestPath(self: Monster, goal: Vector3, now: number)
	if self.pathPending or now - self.pathAskedAt < Combat.pathGap then
		return
	end
	local probe = self.probe
	if not Pursuit.take(pathBucket, now, Combat :: any) then
		if probe then
			probe.pathDenied += 1
		end
		return
	end
	if probe then
		probe.pathAsks += 1
		probe.firstAskAt = probe.firstAskAt or os.clock()
	end
	self.pathPending = true
	self.pathAskedAt = now
	self.pathToken += 1
	local token = self.pathToken
	local askedAt = os.clock()
	local agent = agentOf(self)
	local from = self.root.Position
	local feet = Vector3.new(from.X, feetY(self), from.Z)
	-- S162e (Studio 2026-10-31: a 1.7 s frame at a first path): the AI tick only queues; Entities/PathWorker calls the
	-- engine in a thread of its own, at most Combat.pathPerFrame calls per server frame
	PathWorker.request(self, {
		agent = agent,
		from = from,
		goal = goal,
		done = function(answer: PathWorker.Answer)
			local points = answer.points
			-- (in the worker's thread, not the AI tick) a "no way" with an end against a part counts for nothing
			local tight = false
			if not points then
				refreshProbeFilter()
				local ignore = probeParams.FilterDescendantsInstances
				tight = PathWorker.tight(feet, agent.AgentRadius, ignore)
					or PathWorker.tight(goal, agent.AgentRadius, ignore)
			end
			if probe then
				ChaseTest.noteAnswer(probe, askedAt, answer.waited, answer.seconds, points ~= nil, tight)
			end
			if self.pathToken ~= token or self.state == "dead" then
				return
			end
			self.pathPending = false
			if points then
				self.path = points
				self.pathIndex = 2 -- the first point is where it stood
				self.pathGoal = goal
				self.pathFailedAt = 0
				self.pathFailStreak = 0
			else
				self.path = nil
				self.pathGoal = nil
				self.pathFailedAt = os.clock()
				if not tight then
					self.pathFailStreak += 1
				end
			end
		end,
	})
end

-- S162e: walks to the path's next point: points it stands at (within a tick's walk) or has passed (the one after is
-- nearer) are skipped. Returns the point, or nil when the path is used up.
local function followPath(self: Monster): Vector3?
	local points = self.path
	if not points then
		return nil
	end
	local position = self.root.Position
	local near = math.max(2.5, self.humanoid.WalkSpeed / Combat.aiTickRate * 1.2)
	local i = self.pathIndex
	while i <= #points do
		local here = distanceFlat(position, points[i])
		local nextPoint = points[i + 1]
		if here <= near or (nextPoint and distanceFlat(position, nextPoint) <= here) then
			i += 1
		else
			break
		end
	end
	self.pathIndex = i
	local point = points[i]
	if not point then
		self.path = nil
		return nil
	end
	self.humanoid:MoveTo(point)
	return point
end

-- S162e: walks towards the ground point `goal`: straight on (steering around what the short probes find) while the
-- straight way is clear, along a path while it is blocked (asked for when there is none or its end lies
-- Combat.pathMove studs from `pathTo`; the old path leads on meanwhile). `pathTo` = where a path should end (a melee
-- chase: the target's feet, which move less than its approach point; nil = `goal`). `walkGoal` = where it walks
-- (progress counts towards it): the path's next point or the goal, never a steering detour.
local function travel(self: Monster, goal: Vector3, now: number, pathTo: Vector3?)
	if not self.pathSticky and not wayBlocked(self, goal) then
		self.walkGoal = goal
		steerTo(self, goal)
		return
	end
	local pathGoal = self.pathGoal
	local destination = pathTo or goal
	if not self.path or not pathGoal or distanceFlat(pathGoal, destination) > Combat.pathMove then
		requestPath(self, destination, now)
	end
	local point = followPath(self)
	self.walkGoal = point or goal
	if not point then
		if not self.pathPending then
			self.pathSticky = false -- no path to keep to (none found, or walked to its end)
		end
		steerTo(self, goal)
	end
end

-- S162e: a stalled monster's new path (Pursuit.decide "repath"): it keeps to that path even where the long rays see the
-- way clear (whatever stopped it, a post, a fence gap or a water edge, they missed).
local function repath(self: Monster, goal: Vector3, now: number)
	self.pathSticky = true
	local asked = self.pathAskedAt
	requestPath(self, goal, now)
	local probe = self.probe
	if probe and self.pathAskedAt ~= asked then
		probe.repaths += 1
	end
end

-- S162e: starts a fresh progress record (a new chase, the way home, after a stun or a cast).
local function resetProgress(self: Monster, now: number)
	self.progressAt = now
	self.progressAcc = 0
	self.lastPos = self.root.Position
end

-- S162e (Logic/Pursuit): books the last tick's walk towards `walkGoal` and decides: chase on, a new path, or give up.
-- Standing where it can hit (or held by a root) is progress.
local function notePursuit(self: Monster, now: number, canHit: boolean, mayEvade: boolean): Pursuit.Action
	local position = self.root.Position
	local last = self.lastPos
	local goal = self.walkGoal
	self.lastPos = position
	if canHit or goal == nil or self.ctx.isRooted(self) then
		self.progressAt = now
		self.progressAcc = 0
		if canHit then
			self.pathFailStreak = 0
		end
		return "chase"
	end
	local advance = Pursuit.advance(last.X, last.Z, position.X, position.Z, goal.X, goal.Z)
	local acc, progressed = Pursuit.track(self.progressAcc, advance, Combat :: any)
	self.progressAcc = acc
	if progressed then
		self.progressAt = now
	end
	return Pursuit.decide({
		stalled = now - self.progressAt,
		canHit = false,
		asked = self.pathAskedAt > self.progressAt,
		pending = self.pathPending,
		noPath = self.pathFailedAt > self.progressAt,
		failStreak = self.pathFailStreak,
		mayEvade = mayEvade,
	}, Combat :: any)
end

-- Applies the slow/root factor from status effects (1 = normal speed).
function Monster.RefreshSpeed(self: Monster, factor: number)
	self.speedFactor = factor
	applyPace(self)
	if factor <= 0 then
		stop(self)
	end
end

-- Where a returning monster walks to: its own place in its group (2026-12-24: the members no longer meet in its middle),
-- else the group centre (S22), or the own spawn point (bosses, lone monsters).
local function returnPoint(self: Monster): Vector3
	return if self.isBoss then self.spawnCFrame.Position else self.place or homeOf(self)
end

local function sinceHit(self: Monster, now: number): number
	local last = self.lastHit
	local group = self.ctx.groupLastHit
	if group then
		last = math.max(last, group(self))
	end
	return now - last
end

function Monster.StartReturn(self: Monster)
	self.state = "return"
	setTarget(self, nil)
	table.clear(self.threat)
	if self.isBoss and not self.keepHp then
		-- Bosses (arena leash 400) keep the old return: full HP and invulnerable on the way (S149: not a world boss).
		self.invulnerable = true
		table.clear(self.damageBy)
		setHp(self, self.stats.maxHp)
	end
	self.model:SetAttribute("Returning", true)
	applyPace(self)
	self.returnStarted = os.clock()
	-- S162e: a fresh way home (the chase's path led to its target)
	dropPath(self)
	resetProgress(self, self.returnStarted)
	travel(self, returnPoint(self), self.returnStarted)
end

-- S162e (Logic/Pursuit): gives up on a target it can neither reach nor hit (WoW's evade): immune to damage and debuffs,
-- full HP with a clean damage record (the cheese earns no kill), aggro reset, home at a trot; the clients show "Evade"
-- over it to the target (Context.evaded). Never bosses or their helpers (Pursuit.decide gets mayEvade = false).
local function evade(self: Monster)
	local target = self.target
	local probe = self.probe
	if probe then
		probe.evadeAt = os.clock()
		probe.hpAtEvade = self.hp
	end
	self.evading = true
	self.invulnerable = true
	table.clear(self.damageBy)
	setHp(self, self.stats.maxHp)
	if probe then
		probe.hpAfterEvade = self.hp
	end
	self:StartReturn()
	if self.ctx.evaded then
		self.ctx.evaded(self, target)
	end
end

-- 2026-12-29 (owner: the Wandering Champion stood at the end of its zone and was shot from beyond it): a target past the
-- hard leash was out of its reach, yet every hit turned the monster back to the edge, so it neither fought nor left. It
-- now goes all the way home immune, like an evade, but with the HP and the damage record it has: nobody's share of the
-- fight is lost, and pulling a monster to its edge does not heal it.
local function breakOff(self: Monster)
	local target = self.target
	self.evading = true
	self.invulnerable = true
	self:StartReturn()
	if self.ctx.evaded then
		self.ctx.evaded(self, target)
	end
end

local function finishReturn(self: Monster)
	self.state = "idle"
	if self.isBoss then
		self.invulnerable = false
	end
	-- S162e: the evade ends at home: hittable again and blind to players by sight for Combat.evadeCalm seconds (a hit
	-- still starts a fight), so a player on an unreachable spot next to its home does not pull it again at once
	if self.evading then
		self.evading = false
		self.invulnerable = false
		self.calmUntil = os.clock() + Combat.evadeCalm
		if self.probe then
			self.probe.homeAt = os.clock()
		end
	end
	dropPath(self)
	self.model:SetAttribute("Returning", nil)
	applyPace(self)
	self.nextWander = os.clock() + 2 + self.random:NextNumber() * 4
	-- Spread back to the own spot of the group. S101: a patrolling champion walks back to where the fight started,
	-- then goes on to its next waypoint instead of the start of its route.
	if not self.isBoss and not self.ctx.isRooted(self) then
		local rest = if self.patrol or self.packed then homeOf(self) else self.spawnCFrame.Position
		self.humanoid:MoveTo(self.place or rest)
	end
end

-- Open world (MonsterService): the member's place in its walking pack. `walking`: it walks there now (no wandering);
-- else the pack rests and `point` is only the centre it wanders round. Either way `point` is its leash centre.
function Monster.SetPackGoal(self: Monster, point: Vector3, walking: boolean)
	self.home = point
	self.place = point
	self.packed = true
	self.packGoal = if walking then point else nil
end

-- Open world prototype (Logic/FrostPacks): the pack's centre moved to `home`; an idle member walks to its own place in
-- the formation (`at`) and wanders there a while before its next idle step. Members in a fight or going home only
-- take the new centre (the leash and the return point follow the pack).
function Monster.Follow(self: Monster, home: Vector3, at: Vector3)
	self.packed = true
	self.home = home
	self.place = at
	if self.state ~= "idle" or self.isBoss or self.ctx.isRooted(self) or self.patrol then
		return
	end
	steerTo(self, at)
	self.nextWander = os.clock() + 3 + self.random:NextNumber() * 3
end

-- S101: walks `points` in a loop (world event champion), resting `pause` seconds on each. The leash centre (`home`)
-- moves with the champion while it walks: route legs run up to ~1 500 studs, far past the 150 stud leash.
-- 2026-12-17: `pauses` (a pack's patrol, Logic/AshenPatrol) gives every waypoint its own rest (0 = no stop there).
function Monster.SetPatrol(self: Monster, points: { Vector3 }, pause: number, pauses: { number }?)
	if #points == 0 then
		self.patrol = nil
		return
	end
	self.place = nil -- it comes back to where the fight started
	self.patrol = points
	self.patrolIndex = 1
	self.patrolWaitUntil = 0
	self.patrolPause = pause
	self.patrolPauses = pauses
	self.nextPatrolMove = 0
	self.home = points[1]
end

-- One idle step along the patrol route.
local function stepPatrol(self: Monster, now: number)
	local route = self.patrol :: { Vector3 }
	local point = route[self.patrolIndex] or route[1]
	if distanceFlat(self.root.Position, point) <= 6 then
		local pauses = self.patrolPauses
		if pauses and (pauses[self.patrolIndex] or 0) <= 0 then
			-- 2026-12-17: a pass-through waypoint of a pack's patrol: straight on to the next one
			self.patrolIndex = self.patrolIndex % #route + 1
			self.patrolWaitUntil = 0
			self.nextPatrolMove = 0
			return
		end
		if self.patrolWaitUntil == 0 then
			self.patrolWaitUntil = now + (if pauses then pauses[self.patrolIndex] else self.patrolPause)
			self.home = point
			stop(self)
		elseif now >= self.patrolWaitUntil then
			self.patrolIndex = self.patrolIndex % #route + 1
			self.patrolWaitUntil = 0
			self.nextPatrolMove = 0
		end
		return
	end
	if now >= self.nextPatrolMove then
		self.nextPatrolMove = now + 1
		self.home = self.root.Position
		steerTo(self, point)
	end
end

-- Highest-threat valid target, or nil. A taunting player always wins.
local function pickTarget(self: Monster): Player?
	local taunter = self.ctx.taunter(self)
	if taunter and taunter.Parent ~= nil and self.ctx.canTarget(self, taunter) then
		if self.threat[taunter] == nil then
			self.threat[taunter] = 0
		end
		return taunter
	end
	local best: Player? = nil
	local bestThreat = -1
	for player, value in self.threat do
		if player.Parent == nil or not self.ctx.canTarget(self, player) then
			self.threat[player] = nil
		elseif value > bestThreat then
			best = player
			bestThreat = value
		end
	end
	-- walka-ai P7: the current target keeps the monster until another player's threat passes 110 % of its own (130 %
	-- for a ranged monster), so a party's target does not jump at every point of threat
	local current = self.target
	if best and current and best ~= current and self.threat[current] ~= nil then
		if not MonsterMind.switchTarget(self.threat[current], bestThreat, self.def.attack ~= "melee") then
			return current
		end
	end
	return best
end

-- S157: whether `player` is over the monster's level cap (Logic/LevelLock; no cap = never).
local function lockedFor(self: Monster, player: Player?): boolean
	-- start-R02: a raid goblin of a new character's first minutes (server/TutorialRaid) is its owner's only
	local owner = self.model:GetAttribute("RaidOwner")
	if owner ~= nil and player ~= nil and player.UserId ~= owner then
		return true
	end
	local cap = self.capLevel
	if cap == nil or player == nil then
		return false
	end
	return LevelLock.over(self.ctx.playerLevel(player), cap)
end

local function lookForAggro(self: Monster): Player?
	-- S162e: just back from an evade it ignores players by sight a while
	if os.clock() < self.calmUntil then
		return nil
	end
	-- S160: an Invasion zone monster attacks every player inside the zone (its own pick, no level rule)
	local picker = self.aggroPicker
	if picker then
		local picked = picker(self)
		if picked and self.ctx.canTarget(self, picked) then
			return picked
		end
	end
	-- walka-ai P1: passive kinds and the gentle young animals of the first meadows never attack first
	if self.calm then
		return nil
	end
	local position = self.root.Position
	local closest: Player? = nil
	local closestDistance = math.huge
	local closestAt: Vector3? = nil
	for _, player in self.ctx.findPlayers(position, self.stats.aggroRange) do
		if
			self.ctx.canTarget(self, player)
			and MonsterStats.isAggressiveTowards(self.stats.level, self.ctx.playerLevel(player))
			and not lockedFor(self, player) -- S157: no pulling a capped monster away from its band
		then
			local p = self.ctx.playerPosition(player)
			local d = if p then (p - position).Magnitude else math.huge
			if d < closestDistance then
				closest = player
				closestDistance = d
				closestAt = p
			end
		end
	end
	-- walka-ai P5: it rushes only at a player it sees (one ray, to the nearest; no aggro through walls and rocks)
	if closest and closestAt and not self.isBoss and not sightTo(self, closestAt) then
		return nil
	end
	return closest
end

local function engage(self: Monster, player: Player)
	if self.threat[player] == nil then
		self.threat[player] = 0
		if self.ctx.engaged then
			self.ctx.engaged(self, player)
		end
	end
	-- S22: a monster going home turns back when hit within the hard leash.
	-- kurhan R07: a boss only within its own `reengage` (the world boss on his wide plaza)
	local distHome = distanceFlat(self.root.Position, homeOf(self))
	if
		self.state == "return"
		and not self.evading -- S162e: an evading monster goes home whatever happens
		and (
			if self.isBoss
				then self.reengage ~= nil and distHome <= self.reengage
				else Leash.canReengage(distHome, Combat :: any)
		)
	then
		self.state = "idle"
		self.model:SetAttribute("Returning", nil)
		applyPace(self)
	end
	if self.state == "idle" then
		self.state = "chase"
		applyPace(self)
		setTarget(self, player)
		local now = os.clock()
		if self.probe then
			self.probe.engagedAt = now
		end
		resetProgress(self, now) -- S162e
		self.walkGoal = nil
		dropPath(self)
		self.nextAttack = math.max(self.nextAttack, now + 0.4)
		-- walka-ai: a new fight (may flee again, no catch-up run yet, no "!" pause unless stepIdle sets one)
		self.fled = false
		self.fleeUntil = 0
		self.alertUntil = 0
		self.lastBurst = now
		if self.ability then
			self.nextAbility = now
				+ (
					if self.ability.light
						then MonsterMind.lightCooldown(self.random:NextNumber(), true)
						else 3 + self.random:NextNumber() * 3
				)
		end
		local extras: { MonsterAbilities.Ability } = self.extra or {}
		for _, extra in extras do
			self.extraNext[extra.id] = now + 3 + self.random:NextNumber() * 3
		end
		-- S134e: the kit's abilities (Crushing Blow first after 6-9 s)
		local kit = self.kit
		if kit then
			for _, id in kit.abilities do
				local ability = MonsterAbilities.get(id)
				if ability then
					self.kitNext[id] = now + MonsterCast.firstReady(ability, self.random:NextNumber())
				end
			end
			self.nextThrow = now
		end
	end
end

-- S134e: removes the kit (the world event commander and champion: MonsterService.SpawnAt `noKit`).
function Monster.ClearKit(self: Monster)
	self.kit = nil
	table.clear(self.kitNext)
end

local function abilityArea(self: Monster, ability: MonsterAbilities.Ability, targetPosition: Vector3): CFrame
	local from = self.root.Position
	local ground = from.Y - self.humanoid.HipHeight - self.root.Size.Y / 2
	if (ability.origin == "random" or ability.origin == "target") and self.ctx.groundAt then
		-- S134c: the chosen fighter may stand far away on higher or lower ground (insideArea checks height). S134e: so
		-- may the target (a slope 12+ studs above or below the caster left it untouchable); frozen when announced.
		return CFrame.new(self.ctx.groundAt(targetPosition))
	end
	if ability.origin == "target" or ability.origin == "random" then
		return CFrame.new(Vector3.new(targetPosition.X, ground, targetPosition.Z))
	end
	local look = Vector3.new(targetPosition.X, ground, targetPosition.Z)
	local origin = Vector3.new(from.X, ground, from.Z)
	if (look - origin).Magnitude < 0.1 then
		return CFrame.new(origin)
	end
	return CFrame.lookAt(origin, look)
end

-- Hard leash distance from home (S22; bosses keep their single arena leash).
local function leashMax(self: Monster): number
	if self.isBoss then
		return self.leashRange or Combat.leashRange
	end
	if self.leashHard then
		return self.leashHard
	end
	return math.max(self.leashRange or Combat.leashRange, Combat.leashMax)
end

-- S134c: a random living fighter's position for a "random" ability (the spawning service lists the fighters); only
-- fighters within the hard leash, so a leap never carries the caster past it.
local function randomFighterPosition(self: Monster): Vector3?
	local list: { Player } = if self.fighters then self.fighters() else {}
	local options: { Vector3 } = {}
	local limit = leashMax(self)
	for _, player in list do
		if self.ctx.canTarget(self, player) then
			local position = self.ctx.playerPosition(player)
			if position and distanceFlat(position, homeOf(self)) <= limit then
				table.insert(options, position)
			end
		end
	end
	if #options == 0 then
		return nil
	end
	return options[self.random:NextInteger(1, #options)]
end

-- The ability to cast now and its area, or nil: S134c the first ready extra ability (its HP gate met; a "random" one
-- needs a fighter, the others the target in reach), then the own ability; with extra abilities the gap after the
-- last cast holds them all.
local function pickAbility(
	self: Monster,
	now: number,
	distance: number,
	reach: number,
	targetPosition: Vector3
): (MonsterAbilities.Ability?, CFrame?)
	if self.extra and now < self.nextGlobal then
		return nil, nil
	end
	local silenced = self.ctx.isSilenced -- drzewka 2.0 Mag: Runist's Silence keeps abilities back
	if silenced and silenced(self) then
		return nil, nil
	end
	local hpShare = self.hp / math.max(1, self.stats.maxHp)
	local extras: { MonsterAbilities.Ability } = self.extra or {}
	for _, extra in extras do
		if now >= (self.extraNext[extra.id] or math.huge) and (extra.fromHp == nil or hpShare <= extra.fromHp) then
			if extra.heal then
				local ally = self.ctx.woundedAlly and self.ctx.woundedAlly(self, extra.heal)
				if ally then
					self.healing = ally
					return extra, abilityArea(self, extra, ally.root.Position)
				end
			elseif extra.origin == "random" then
				local at = randomFighterPosition(self)
				if at then
					return extra, abilityArea(self, extra, at)
				end
			elseif distance <= math.max(reach, (extra.radius or extra.length or 10)) then
				return extra, abilityArea(self, extra, targetPosition)
			end
		end
	end
	local ability = self.ability
	if
		ability
		and now >= self.nextAbility
		and distance <= math.max(reach, (ability.radius or ability.length or 10))
	then
		return ability, abilityArea(self, ability, targetPosition)
	end
	return nil, nil
end

-- S134e: the kit's choice (Logic/MonsterCast.pick): an ability id, "throw" or nil.
local function kitPick(self: Monster, now: number, distance: number, reach: number): string?
	local kit = self.kit :: MonsterAbilities.Kit
	local ready: { [string]: boolean } = {}
	for _, id in kit.abilities do
		ready[id] = now >= (self.kitNext[id] or math.huge)
	end
	local own = self.ability
	if own then
		ready[own.id] = now >= self.nextAbility
	end
	return MonsterCast.pick({
		now = now,
		distance = distance,
		reach = reach,
		outOfReachFor = if self.outOfReachSince > 0 then now - self.outOfReachSince else 0,
		ready = ready,
		lastCast = self.lastCast,
		kit = kit,
		own = own,
		throwReady = now >= self.nextThrow,
	})
end

-- S63: interval between regular attacks under attack slow (bosses' special abilities keep their own cooldowns).
local function attackInterval(self: Monster): number
	local slow = if self.ctx.attackSlow then self.ctx.attackSlow(self) else 0
	return Traits.slowedInterval(self.stats.attackInterval, slow)
end

-- S162e: tells the chase test (Logic/ChaseTest) that a blow or a throw leaves now.
local function probeAttack(self: Monster, target: Player, kind: string)
	local probe = self.probe
	local attack = probe and probe.attack
	if attack then
		attack(self, target, kind)
	end
end

-- S134e: the kit's throw at a fleeing target: a regular ranged blow (dodge, block and ranged protection count), every
-- attack interval x intervalMul, harder the farther below the monster the target is (MonsterCast.throwMul). Returns
-- whether it threw. S159a: the throw is drawn back first (Data/Combat.basicWind.throw, the clients pose the throw or
-- the spell): it flies after the draw if the monster is still chasing, not stunned and may still target the player.
local function throwAt(self: Monster, now: number, target: Player, targetPosition: Vector3): boolean
	local kit = self.kit
	local throw = kit and kit.throw
	local send = self.ctx.rangedThrow
	if not throw or not send then
		return false
	end
	self.nextThrow = now + attackInterval(self) * throw.intervalMul
	face(self, targetPosition)
	local multiplier = MonsterCast.throwMul(throw, self.stats.level, self.ctx.playerLevel(target))
	local params = { kind = self.stats.damageKind, multiplier = multiplier, element = self.def.element }
	local wind = self.ctx.attackWind
	local seconds = BasicBlow.throwWind(self.variant)
	if not wind or seconds <= 0 then
		probeAttack(self, target, "throw")
		send(self, target, params)
		return true
	end
	self.windToken += 1
	local token = self.windToken
	wind(self, target, seconds, if self.stats.damageKind == "magic" then "bolt" else "throw")
	task.delay(seconds, function()
		if self.windToken ~= token or self.state ~= "chase" or self.ctx.isDisabled(self) then
			return
		end
		self.windToken += 1
		if self.ctx.canTarget(self, target) then
			probeAttack(self, target, "throw")
			send(self, target, params)
		end
	end)
	return true
end

-- S134c: the bosses 2.0 telegraph options of an ability (the golden shared circle, the thicker rim of a big blow).
-- S134e: a lethal blow is marked (`lethal`: its own colour and pulse) and warns its target (`warn`).
-- walka-telegrafy P2: `interruptible` = a stun breaks it (every cast of a monster that is no boss; the clients mark
-- its cast bar with the lightning sign).
local function teleOpts(ability: MonsterAbilities.Ability, target: Player?, interruptible: boolean): any?
	local ip = if interruptible then true else nil
	if ability.mechanic == "split" then
		return { mechanic = "split", interruptible = ip }
	elseif BossMechanics.isAvoidable(ability :: any) then
		if ability.lethal then
			return { mechanic = "avoid", lethal = true, warn = target, interruptible = ip }
		end
		return { mechanic = "avoid", interruptible = ip }
	end
	return if ip then { interruptible = true } else nil
end

local function stepIdle(self: Monster, now: number)
	local found = lookForAggro(self)
	if found then
		engage(self, found)
		-- walka-ai P5: it noticed the player: "!" over it, it turns (and growls, the clients' aggro sound) and runs only
		-- after a short pause; a monster pulled by a hit or by its group runs at once
		if self.state == "chase" and not self.isBoss then
			self.alertUntil = now + MonsterMind.alertDelay(self.random:NextNumber())
			stop(self)
			local at = self.ctx.playerPosition(found)
			if at then
				face(self, at)
			end
			if self.ctx.alerted then
				self.ctx.alerted(self, found)
			end
		end
		return
	end
	if self.patrol then
		if not self.ctx.isRooted(self) then
			stepPatrol(self, now)
		end
		return
	end
	-- open world: a walking pack's member keeps its place (steered once a second, MonsterService moves the place)
	local goal = self.packGoal
	if goal then
		if now >= self.nextPackMove and not self.ctx.isRooted(self) then
			self.nextPackMove = now + 0.9
			if distanceFlat(self.root.Position, goal) > 2.5 then
				steerTo(self, goal)
			end
		end
		return
	end
	if self.hold then
		return -- open world: a camp's or an ambush's member waits on its post
	end
	if now >= self.nextWander and not self.ctx.isRooted(self) then
		self.nextWander = now + 4 + self.random:NextNumber() * 5
		local angle = self.random:NextNumber() * math.pi * 2
		local own = self.place
		local radius = self.random:NextNumber() * (if own then self.placeRoom else Combat.wanderRadius)
		local point = (own or homeOf(self)) + Vector3.new(math.cos(angle) * radius, 0, math.sin(angle) * radius)
		if not self.ctx.isSafePosition(point) then
			self.humanoid:MoveTo(point)
		end
	end
end

-- Leash check (S22): whether it goes home, and whether for good (past the hard leash, `breakOff`). Bosses keep their single
-- arena leash.
local function leashed(self: Monster, now: number, hasTarget: boolean): (boolean, boolean)
	local distHome = distanceFlat(self.root.Position, homeOf(self))
	if self.isBoss then
		return not hasTarget or distHome > (self.leashRange or Combat.leashRange), false
	end
	local cfg = Combat :: any
	if self.leashRange or self.leashHard then
		cfg = table.clone(Combat) :: any
		cfg.leashRange = self.leashRange or Combat.leashRange
		cfg.leashMax = leashMax(self)
	end
	local back = Leash.shouldReturn({
		distHome = distHome,
		sinceHit = sinceHit(self, now),
		hasTarget = hasTarget,
	}, cfg)
	return back, back and Leash.breaksOff(distHome, cfg)
end

-- S134c: extra abilities of a world event commander (Data/MonsterAbilities with the bosses 2.0 fields): tried in list
-- order before its own ability, `gap` seconds after every cast, `fighters` = the players a "random" ability aims at
-- and a shared blow hits when nobody stands in it (from the spawning service), `onCast` = a hook on each cast (the
-- service's announcement of a shared blow). Ready 3 s after it is set while fighting, else 3-6 s after it engages.
function Monster.SetExtraAbilities(
	self: Monster,
	abilities: { MonsterAbilities.Ability },
	gap: number,
	fighters: () -> { Player },
	onCast: ((ability: MonsterAbilities.Ability, area: CFrame) -> ())?
)
	self.extra = abilities
	self.extraGap = gap
	self.fighters = fighters
	self.onCast = onCast
	local now = os.clock()
	for _, ability in abilities do
		self.extraNext[ability.id] = if self.state == "idle" then math.huge else now + 3
	end
end

-- S63: after a Concussion stun the monster strikes at the earliest `share` of its interval later (like stepCast);
-- a stun alone never moves nextAttack (Step returns early), so it would strike right after the stun.
-- Kapłan A (pakiet J, Ill Omen on a boss or Elite II): breaks the regular blow being wound up; no stun, a cast or a
-- boss mechanic goes on.
function Monster.BreakBlow(self: Monster)
	self.windToken += 1
end

function Monster.DelayAttack(self: Monster, stunSeconds: number, share: number)
	self.nextAttack = math.max(self.nextAttack, os.clock() + stunSeconds + attackInterval(self) * share)
end

-- S159: a regular blow: the draw (Data/Combat.basicWind) on the clients, then the blow lands if the target is still
-- near (reach x windReach + windSlack: a lag guard; walka-ai P4: a regular blow is avoided by the dodge stat, not by a
-- step back), the monster still chasing and not stunned. A monster
-- without the hook strikes at once. Studio review 2026-10-21: the draw of Logic/BasicBlow (longer, an Elite's longer
-- still); the clients pose the same seconds, so the blow lands where the swing does.
windUp = function(self: Monster, target: Player)
	local wind = self.ctx.attackWind
	local seconds = BasicBlow.wind(self.def.attack, self.variant)
	if not wind or seconds <= 0 then
		probeAttack(self, target, "blow")
		self.ctx.basicAttack(self, target)
		return
	end
	self.windToken += 1
	local token = self.windToken
	wind(self, target, seconds, BasicBlow.shot(self.def.attack, self.stats.damageKind))
	task.delay(seconds, function()
		if self.windToken ~= token or self.state ~= "chase" or self.ctx.isDisabled(self) then
			return
		end
		self.windToken += 1
		local at = self.ctx.playerPosition(target)
		if not at or not self.ctx.canTarget(self, target) then
			return
		end
		local reach = self.stats.range + self.root.Size.Z / 2
		-- S162e: a blow lands only within the height a melee blow reaches (no hits through the air to a roof)
		local high = self.def.attack == "melee" and not meleeHeightOk(self, targetGround(at))
		if distanceFlat(self.root.Position, at) <= reach * Combat.windReach + Combat.windSlack and not high then
			probeAttack(self, target, "blow")
			self.ctx.basicAttack(self, target)
		end
	end)
end

-- S162m: the root's place over a ground point, and the ground point under the root.
local function rootOver(self: Monster, ground: Vector3): Vector3
	return ground + Vector3.new(0, self.humanoid.HipHeight + self.root.Size.Y / 2, 0)
end

local function groundUnder(self: Monster): Vector3
	return self.root.Position - Vector3.new(0, self.humanoid.HipHeight + self.root.Size.Y / 2, 0)
end

-- S162m: drops the flight of the cast being wound up (a stun or a new cast): the run stops at the next pace and the
-- clients see DashAt cleared.
local function cancelDash(self: Monster)
	self.castToken += 1
	if self.dashUntil > 0 then
		self.dashUntil = 0
		applyPace(self)
	end
	if self.dashOn then
		self.dashOn = false
		self.model:SetAttribute("DashAt", nil)
	end
end

-- S162m (docs/ANIM-WZORCE §9 Q6): the flight of an ability with `dash` (Data/MonsterAbilities), announced with its
-- telegraph. A running dash (no `leap`: the wolf's leap, the boar's charge) runs `seconds` before the blow lands to
-- MonsterMove.stopDistance in front of where the target stood (a line: no farther than its length); skipped when the
-- landing is a ledge or a drop, in a safe zone or past the hard leash. A `leap` one (Pounce, the commander's leap) is
-- still moved at the blow (stepCast); its flight is announced only when it may land. The clients draw both from the
-- model attributes DashId, DashMode ("move" | "jump"), DashFrom, DashTo (root positions), DashAt (server time the
-- flight starts), DashTime (its seconds) and DashArc (studs of the apex over the straight line), DashAt set last.
local function planDash(self: Monster, ability: MonsterAbilities.Ability, area: CFrame, targetPosition: Vector3)
	local dash = ability.dash
	if not dash then
		return
	end
	local startsIn, seconds = MonsterMove.dashStart(dash, ability.windup)
	local from = self.root.Position
	local landing: Vector3
	local travel: number
	if ability.leap then
		landing = area.Position
		travel = distanceFlat(from, landing)
	else
		local halfDepth = self.root.Size.Z / 2
		local stopAt = MonsterMove.stopDistance("melee", self.stats.range + halfDepth, halfDepth, Combat :: any)
		local aim = if ability.origin == "self" then targetPosition else area.Position
		local maxTravel = if ability.shape == "line" then ability.length or 0 else math.huge
		local x, z, run = MonsterMove.dashLanding(from.X, from.Z, aim.X, aim.Z, stopAt, maxTravel)
		if run <= 0 then
			return
		end
		local ground = groundUnder(self)
		landing = Vector3.new(x, ground.Y, z)
		if self.ctx.groundAt then
			local found = self.ctx.groundAt(landing)
			if math.abs(found.Y - ground.Y) > MonsterMove.DASH_CLIMB then
				return
			end
			landing = found
		end
		travel = run
	end
	if
		not MonsterCast.canLand(self.ctx.isSafePosition(landing), distanceFlat(landing, homeOf(self)), leashMax(self))
	then
		return
	end
	local to = rootOver(self, landing)
	if not ability.leap then
		local token = self.castToken
		task.delay(startsIn, function()
			if self.castToken ~= token or self.state ~= "cast" then
				return
			end
			if self.ctx.isDisabled(self) or self.ctx.isRooted(self) then
				cancelDash(self) -- held in place: the clients do not draw a flight it never makes
				return
			end
			self.dashSpeed = travel / math.max(0.05, seconds)
			self.dashUntil = os.clock() + seconds + 0.25
			applyPace(self)
			self.humanoid:MoveTo(landing)
		end)
	end
	local model = self.model
	model:SetAttribute("DashId", ability.id)
	model:SetAttribute("DashMode", if ability.leap then "jump" else "move")
	model:SetAttribute("DashFrom", from)
	model:SetAttribute("DashTo", to)
	model:SetAttribute("DashTime", seconds)
	local bodyScale = Monsters.sizeOf(self.def, self.variant) * self.stats.scale
	model:SetAttribute("DashArc", MonsterMove.arcHeight(dash, travel, bodyScale))
	model:SetAttribute("DashAt", Workspace:GetServerTimeNow() + startsIn)
	self.dashOn = true
end

-- walka-ai P1: where a fleeing monster runs: straight away from its target for RULES.fleeSeconds at its speed, or home
-- when that point lies in a safe zone or past its soft leash. A ground point.
local function fleeGoal(self: Monster, targetPosition: Vector3): Vector3
	local position = self.root.Position
	local away = flat(position - targetPosition)
	local ground = groundUnder(self)
	if away.Magnitude < 0.1 then
		return homeOf(self)
	end
	local point = ground + away.Unit * self.def.moveSpeed * Temperaments.RULES.fleeSeconds
	if self.ctx.isSafePosition(point) or distanceFlat(point, homeOf(self)) > Combat.leashRange then
		return homeOf(self)
	end
	return point
end

-- walka-ai P2: the ground point a melee monster of a "surround" temperament walks to: `stop` studs from its target on
-- a bearing at least Temperaments.RULES.slotStep from the other melee monsters on that target (Logic/MonsterMind.slot;
-- it keeps its place while the place is free). nil = straight at the target (the other temperaments, ranged).
local function meleePlace(
	self: Monster,
	target: Player,
	targetPosition: Vector3,
	stop: number,
	groundY: number
): Vector3?
	if self.def.attack ~= "melee" or self.temper.approach ~= "surround" then
		return nil
	end
	local taken = places[target]
	if not taken then
		taken = {}
		places[target] = taken
	end
	local others: { number } = {}
	for other, bearing in taken do
		if other ~= self then
			if other.state == "dead" or other.target ~= target then
				taken[other] = nil
			else
				table.insert(others, bearing)
			end
		end
	end
	local position = self.root.Position
	-- alone on the target it simply comes from where it stands (a kept place would walk it round a moving target)
	local kept = if #others > 0 then self.bearing else nil
	local side = math.atan2(position.Z - targetPosition.Z, position.X - targetPosition.X)
	local step = math.rad(Temperaments.RULES.slotStep)
	local bearing = MonsterMind.slot(MonsterMind.bearing(kept, side, step), others, step)
	self.bearing = bearing
	taken[self] = bearing
	return Vector3.new(
		targetPosition.X + math.cos(bearing) * stop,
		groundY,
		targetPosition.Z + math.sin(bearing) * stop
	)
end

-- walka-ai P2: a ranged monster's step back from a target that came close (away from it, not into a safe zone, past
-- its soft leash or into a wall). Whether it stepped.
local function stepBack(self: Monster, targetPosition: Vector3, now: number): boolean
	local position = self.root.Position
	local away = flat(position - targetPosition)
	if away.Magnitude < 0.1 or self.ctx.isRooted(self) then
		return false
	end
	local point = groundUnder(self) + away.Unit * Temperaments.RULES.stepBack
	if
		self.ctx.isSafePosition(point)
		or distanceFlat(point, homeOf(self)) > Combat.leashRange
		or wayBlocked(self, point)
	then
		return false
	end
	self.lastBack = now
	self.humanoid:MoveTo(point)
	return true
end

-- The nearest of `players` it may fight now, or nil.
local function nearestOf(self: Monster, players: { Player }): Player?
	local best: Player? = nil
	local bestDistance = math.huge
	for _, player in players do
		local at = self.ctx.playerPosition(player)
		if at and self.ctx.canTarget(self, player) and not lockedFor(self, player) then
			local d = distanceFlat(self.root.Position, at)
			if d < bestDistance then
				best, bestDistance = player, d
			end
		end
	end
	return best
end

local function stepChase(self: Monster, now: number)
	local position = self.root.Position
	local target = pickTarget(self)
	-- bossy.walka: a dungeon boss whose target fell or hid turns on the nearest fighter still in the arena (one who came
	-- back has no threat yet), and waits while none can be aimed at (camouflage, the shield after a return). It used to
	-- walk home at full HP in the middle of the fight.
	local arena = if not target and self.arenaFighters then self.arenaFighters() else nil
	if arena and #arena > 0 then
		target = nearestOf(self, arena)
		if not target then
			setTarget(self, nil)
			stop(self)
			resetProgress(self, now)
			return
		end
		engage(self, target)
	end
	local back, forGood = leashed(self, now, target ~= nil)
	if forGood then
		breakOff(self)
		return
	elseif back or not target then
		self:StartReturn()
		return
	end
	setTarget(self, target)
	local targetPosition = self.ctx.playerPosition(target)
	if not targetPosition then
		self.threat[target] = nil
		return
	end
	local distance = distanceFlat(position, targetPosition)
	local reach = self.stats.range + self.root.Size.Z / 2
	local melee = self.def.attack == "melee"
	-- walka-ai P5: the "!" pause after it noticed the player: it only turns towards it
	if now < self.alertUntil then
		face(self, targetPosition)
		resetProgress(self, now)
		return
	end
	-- walka-ai P1: a fleeing monster runs (no blows, no casts) until its flight ends, then fights on
	if now < self.fleeUntil then
		local point = self.fleePoint
		if point and not self.ctx.isRooted(self) then
			travel(self, point, now)
		end
		resetProgress(self, now)
		return
	elseif self.fleeUntil > 0 then
		self.fleeUntil = 0
		self.fleePoint = nil
		dropPath(self)
	end
	if
		not self.fled
		and not self.isBoss
		and not self.summoned
		and MonsterMind.shouldFlee(
			self.def.id,
			self.def.family,
			self.variant,
			self.hp / math.max(1, self.stats.maxHp),
			self.fled
		)
	then
		self.fled = true
		local point = fleeGoal(self, targetPosition)
		self.fleeUntil = now + Temperaments.RULES.fleeSeconds
		self.fleePoint = point
		self.windToken += 1 -- the blow being drawn is dropped
		dropPath(self)
		resetProgress(self, now)
		travel(self, point, now)
		return
	end
	-- S162e: a shot or a throw needs a clear line to the target (no arrows through rocks and walls); one sight ray per
	-- tick at most. Studio 2026-10-31: a blow needs the height too (a target on a roof is out of a wolf's reach), a shot
	-- or a throw measures its reach in 3D.
	local sight: boolean? = nil
	local aim: Vector3 = targetPosition
	local function seen(): boolean
		if sight == nil then
			sight = sightTo(self, aim)
		end
		return sight == true
	end
	local ground = targetPosition.Y - PLAYER_ROOT_UP
	local inReach = reaches(self, targetPosition, distance, seen)
	-- a melee monster within its flat reach of a target it cannot reach up to (a roof, a rock, a ledge)
	local below = melee and distance <= reach and not inReach
	-- S134e: since when the target keeps out of reach (the kit's fleeing rule)
	if inReach then
		self.outOfReachSince = 0
	elseif self.outOfReachSince == 0 then
		self.outOfReachSince = now
	end
	-- walka-ai P6: a melee monster runs faster a moment after a target that keeps out of its reach (an Elite II has its
	-- throw and Pounce instead)
	if
		melee
		and not inReach
		and self.outOfReachSince > 0
		and not (self.kit and self.kit.throw)
		and not self.isBoss
		and MonsterMind.burst(now - self.outOfReachSince, now - self.lastBurst)
	then
		self.lastBurst = now
		self.burstUntil = now + Temperaments.RULES.burstSeconds
		applyPace(self)
	elseif self.burstUntil > 0 and now >= self.burstUntil then
		self.burstUntil = 0
		applyPace(self)
	end

	-- Elite II special ability (telegraphed); S134c: a commander's extra abilities first. S134e: a monster with a
	-- kit picks through Logic/MonsterCast (the kit, its own ability, the throw at a fleeing target).
	local ability: MonsterAbilities.Ability?, area: CFrame? = nil, nil
	local threw = false
	if self.kit then
		local choice = kitPick(self, now, distance, reach)
		if choice == "throw" then
			threw = seen() and throwAt(self, now, target, targetPosition) -- S162e: along a clear line only
		elseif choice then
			local own = self.ability
			ability = if own and own.id == choice then own else MonsterAbilities.get(choice)
			if ability then
				area = abilityArea(self, ability, targetPosition)
			end
		end
	else
		ability, area = pickAbility(self, now, distance, reach, targetPosition)
	end
	if ability and area then
		stop(self)
		face(self, if ability.origin == "random" then area.Position else targetPosition)
		self.state = "cast"
		self.windToken += 1 -- S159: a cast cancels a blow being wound up
		cancelDash(self) -- S162m: a new cast drops the flight of the last one
		self.castArea = area
		self.castAbility = ability
		self.castEnd = now + ability.windup
		if self.extra then
			self.nextGlobal = now + ability.windup + self.extraGap
		end
		self.ctx.telegraph(self, ability, area, teleOpts(ability, target, not self.isBoss))
		planDash(self, ability, area, targetPosition)
		if self.onCast then
			self.onCast(ability, area)
		end
		return
	end

	-- S162e (Logic/Pursuit): progress towards where it walked since the last tick; standing where its blow, its shot or
	-- its Elite II throw reaches the target is never stalling. It evades when it can neither reach nor hit the target
	-- (bosses and their helpers never: their arenas have walls by design and the bosses their own answer to kiting).
	local throw = self.kit and self.kit.throw
	local canHit = inReach
		or threw
		or (
			throw ~= nil
			and self.ctx.rangedThrow ~= nil
			and (targetPosition - position).Magnitude <= throw.range
			and seen()
		)
	local action = notePursuit(self, now, canHit, not self.isBoss and not self.summoned)
	if action == "evade" then
		evade(self)
		return
	end

	-- S162m (docs/ANIM-WZORCE §9 R2): a melee monster walks on to MonsterMove.stopDistance (meleeApproach x its reach)
	-- before it stands, so its blow meets the target; it starts a blow anywhere within its reach as before (the hit
	-- rule at the blow stays). A ranged one stands at its reach. S162e: the goals are ground points (the paths' ends).
	local halfDepth = self.root.Size.Z / 2
	local stopAt = MonsterMove.stopDistance(self.def.attack, reach, halfDepth, Combat :: any)
	-- walka-ai P2: melee members spread around the target; a ranged one stands at standShare x its reach
	local place = if self.isBoss then nil else meleePlace(self, target, targetPosition, stopAt, ground)
	local backReady = now - self.lastBack >= Temperaments.RULES.backGap
	local stand, tooClose = MonsterMind.rangedStand(reach, distance, backReady)
	if not melee and not self.isBoss then
		stopAt = stand
	end
	if inReach then
		local rooted = self.ctx.isRooted(self)
		local closing = if place
			then distanceFlat(position, place) > 2.5 and not rooted
			else distance > stopAt and not rooted and (melee or backReady) -- a ranged one holds after a back step
		local backing = not melee and tooClose and not self.isBoss and stepBack(self, targetPosition, now)
		if not closing and not backing then
			stop(self)
			face(self, targetPosition)
		end
		if now >= self.nextAttack then
			self.nextAttack = now + attackInterval(self)
			windUp(self, target)
		end
		if closing and not backing then
			local goal = place
			if not goal then
				local x, z = MonsterMove.approach(position.X, position.Z, targetPosition.X, targetPosition.Z, stopAt)
				goal = Vector3.new(x, ground, z)
			end
			travel(self, goal :: Vector3, now, Vector3.new(targetPosition.X, ground, targetPosition.Z))
		end
		return
	end

	-- Do not follow players into safe zones (start-R02: a raid goblin of a new character's first minutes fights in the
	-- city, server/TutorialRaid; it only ever targets its owner).
	if self.ctx.isSafePosition(targetPosition) and self.model:GetAttribute("RaidOwner") == nil then
		self.threat[target] = nil
		return
	end
	if not self.ctx.isRooted(self) then
		-- S162m: a melee monster to the point stopAt short of the target (MoveTo ends there instead of in the target's
		-- body); a ranged one to the target until it is within its reach with a clear line. S162e: a path to the
		-- target's feet.
		local feet = Vector3.new(targetPosition.X, ground, targetPosition.Z)
		local goal = feet
		-- S162e: under a target it cannot reach up to, it walks to the target's spot itself (up a slope it gets there;
		-- under a roof or a rock it stalls and gives up)
		if melee and not below then
			local x, z = MonsterMove.approach(position.X, position.Z, targetPosition.X, targetPosition.Z, stopAt)
			goal = place or Vector3.new(x, ground, z)
		end
		if action == "repath" then
			repath(self, feet, now)
		end
		travel(self, goal, now, feet)
	end
end

-- drzewka 2.0 (Arcanist's Counterspell): breaks the ability being cast (state "cast" of its own ability; a boss's
-- attacks run on the Boss script's timers and never come here) like a stun does, and keeps that ability off for
-- `lock` s. True when a cast was broken; `ability` = the broken one (the clients drop its telegraph).
function Monster.InterruptCast(self: Monster, lock: number): (boolean, MonsterAbilities.Ability?)
	local ability = self.castAbility
	if self.state ~= "cast" or not ability or self.isBoss then
		return false, nil
	end
	local now = os.clock()
	self.state = "chase"
	self.castArea = nil
	self.castAbility = nil
	self.windToken += 1
	cancelDash(self)
	resetProgress(self, now)
	if lock > 0 then
		if ability == self.ability then
			self.nextAbility = math.max(self.nextAbility, now + lock)
		elseif self.kit and table.find(self.kit.abilities, ability.id) then
			self.kitNext[ability.id] = math.max(self.kitNext[ability.id] or 0, now + lock)
		else
			self.extraNext[ability.id] = math.max(self.extraNext[ability.id] or 0, now + lock)
		end
	end
	return true, ability
end

-- 2026-12-25: the heal lands on the ally it was cast for, if that one still lives.
local function mend(self: Monster, pct: number)
	local ally: Monster? = self.healing
	self.healing = nil
	if not ally or ally.state == "dead" or ally.hp <= 0 then
		return
	end
	local before = ally.hp
	setHp(ally, before + ally.stats.maxHp * pct)
	if self.ctx.healed then
		self.ctx.healed(self, ally, ally.hp - before)
	end
end

local function stepCast(self: Monster, now: number)
	if now < self.castEnd then
		return
	end
	local ability = self.castAbility
	local area = self.castArea
	self.state = "chase"
	self.castArea = nil
	self.castAbility = nil
	resetProgress(self, now) -- S162e: the windup was no stalling
	-- S162m: the dash is over (its run ends at the landing; the pace is the fight's again)
	self.dashOn = false
	if self.dashUntil > 0 then
		self.dashUntil = 0
		applyPace(self)
	end
	if ability and area then
		local kit = self.kit
		if ability == self.ability then
			self.nextAbility = now
				+ (
					if ability.light
						then MonsterMind.lightCooldown(self.random:NextNumber(), false)
						else ability.cooldown
				)
		elseif kit and table.find(kit.abilities, ability.id) then
			self.kitNext[ability.id] = now + ability.cooldown
		else
			self.extraNext[ability.id] = now + ability.cooldown
		end
		self.lastCast = now -- S134e: the kit's globalGap counts from here
		self.nextAttack = now + attackInterval(self) * 0.5
		-- S134c: a shared blow; 2026-12-15 the golden circle rule of every boss (Data/Bosses.SPLIT, CombatService)
		local opts = if ability.mechanic == "split"
			then {
				split = true,
				splitRule = Bosses.SPLIT,
				fighters = if self.fighters then self.fighters() else {},
			}
			else nil
		if ability.heal then
			mend(self, ability.heal.pct)
		else
			self.ctx.resolveAbility(self, ability, area, opts)
		end
		-- S134e: a leap lands only outside safe zones and within the hard leash (Logic/MonsterCast.canLand)
		local point = area.Position
		if
			ability.leap
			and self.state ~= "dead"
			and MonsterCast.canLand(self.ctx.isSafePosition(point), distanceFlat(point, homeOf(self)), leashMax(self))
		then
			self.model:PivotTo(
				CFrame.new(point + Vector3.new(0, self.humanoid.HipHeight + self.root.Size.Y / 2, 0))
					* self.root.CFrame.Rotation
			)
			resetProgress(self, now)
			dropPath(self) -- S162e: it landed elsewhere
			self.outOfReachSince = 0
		end
	end
end

local function stepReturn(self: Monster, now: number)
	local position = self.root.Position
	local point = returnPoint(self)
	if distanceFlat(position, point) <= 4 then
		finishReturn(self)
		return
	end
	-- S162e (Logic/Pursuit): stalled on the way home, with no path or for pursuitEvade seconds = the timeout's teleport
	local action = notePursuit(self, now, false, true)
	if now - self.returnStarted > Combat.returnTimeout or action == "evade" then
		-- Teleport home (no healing, S22).
		if self.probe and self.evading then
			self.probe.homeTeleport = true
		end
		self.model:PivotTo(CFrame.new(point) + Vector3.new(0, self.humanoid.HipHeight + self.root.Size.Y / 2, 0))
		finishReturn(self)
		return
	end
	if action == "repath" then
		repath(self, point, now)
	end
	travel(self, point, now)
end

-- Out-of-combat regeneration at home (S22). Back at full HP the damage record is cleared, so a later kill
-- credits only the new fight.
local function regenerate(self: Monster, now: number, dt: number)
	if self.isBoss or self.hp >= self.stats.maxHp then
		return
	end
	local hp = Leash.regen(self.hp, self.stats.maxHp, sinceHit(self, now), dt, Combat :: any)
	if hp ~= self.hp then
		setHp(self, hp)
		if self.hp >= self.stats.maxHp then
			table.clear(self.damageBy)
		end
	end
end

-- walka-telegrafy P1 (2026-12-15, owner): a stun or a freeze during a cast breaks it for real: the clients shatter its
-- circle and show "Interrupted!" (Context.interrupted), the monster staggers (its next blow waits
-- Temperaments.RULES.interruptStagger s) and the ability goes on its full cooldown from now. Bosses keep their own
-- rules (Entities/Boss, DungeonService).
local function interrupt(self: Monster, now: number)
	local ability = self.castAbility
	local area = self.castArea
	self.state = "chase"
	self.castArea = nil
	self.castAbility = nil
	if not ability or self.isBoss then
		return
	end
	local kit = self.kit
	if ability == self.ability then
		self.nextAbility = now
			+ (if ability.light then MonsterMind.lightCooldown(self.random:NextNumber(), false) else ability.cooldown)
	elseif kit and table.find(kit.abilities, ability.id) then
		self.kitNext[ability.id] = now + ability.cooldown
	else
		self.extraNext[ability.id] = now + ability.cooldown
	end
	self.lastCast = now
	self.nextAttack = math.max(self.nextAttack, now + Temperaments.RULES.interruptStagger)
	if self.ctx.interrupted then
		self.ctx.interrupted(self, ability, area)
	end
end

-- Warrior tree A (Interrupt, Data/WarriorRules.interrupt): breaks a cast or a blow being wound up the way a stun does,
-- without holding the monster. True when a cast was broken (a blow's draw is broken silently).
function Monster.Interrupt(self: Monster, now: number): boolean
	if self.state == "dead" or self.state == "return" then
		return false
	end
	self.windToken += 1
	if self.state ~= "cast" then
		return false
	end
	interrupt(self, now)
	cancelDash(self)
	resetProgress(self, now)
	return true
end

-- One AI tick (MonsterService calls this at Combat.aiTickRate).
function Monster.Step(self: Monster, now: number)
	local state = self.state
	if state == "dead" then
		return
	end
	-- Stunned or frozen: no movement, no attacks, casts are interrupted.
	if state ~= "return" and self.ctx.isDisabled(self) then
		if state == "cast" then
			interrupt(self, now)
		end
		self.windToken += 1 -- S159: a stun breaks the draw
		cancelDash(self) -- S162m: and the flight of a cast
		resetProgress(self, now) -- S162e: held in place is no stalling
		stop(self)
		return
	end
	local dt = math.min(now - self.lastStep, 1)
	self.lastStep = now
	-- Hunter A P6d (Decoy): a chasing monster walks to the decoy and waits there (no blows) until it runs out
	local decoy = self.decoyAt
	if decoy and state == "chase" then
		if now < (self.decoyUntil or 0) then
			if distanceFlat(self.root.Position, decoy) > DECOY_REACH then
				steerTo(self, decoy)
			else
				stop(self)
			end
			resetProgress(self, now) -- walking to the decoy is no stalling
			self.ctx.moved(self)
			return
		end
		self.decoyAt = nil
		self.decoyUntil = nil
	end
	if state == "idle" then
		regenerate(self, now, dt)
		stepIdle(self, now)
	elseif state == "chase" then
		stepChase(self, now)
	elseif state == "cast" then
		stepCast(self, now)
	elseif state == "return" then
		stepReturn(self, now)
	end
	self.ctx.moved(self)
end

-- Hunter A P6d (Decoy, HunterRules.Scout): for `seconds` the monster, while it chases, goes for the ground point `at`
-- instead of its target (no blows; casts already started finish). Bosses never take the bait. False when refused.
function Monster.Decoy(self: Monster, at: Vector3, seconds: number): boolean
	if self.isBoss or self.state == "dead" or seconds <= 0 then
		return false
	end
	self.decoyAt = at
	self.decoyUntil = os.clock() + seconds
	return true
end

-- S162e: whether its blow or shot reaches a target whose root is at `targetPosition` now (the chase test's "caught").
function Monster.CanReach(self: Monster, targetPosition: Vector3): boolean
	return reaches(self, targetPosition, distanceFlat(self.root.Position, targetPosition), function()
		return sightTo(self, targetPosition)
	end)
end

-- S157: sets the over-level cap (Logic/LevelLock; nil = none), also as the model attribute CapLevel for the clients.
function Monster.SetCap(self: Monster, cap: number?)
	self.capLevel = cap
	self.model:SetAttribute("CapLevel", cap)
end

-- S157: whether `player` is too high to fight this monster (Logic/LevelLock).
function Monster.LockedFor(self: Monster, player: Player?): boolean
	return lockedFor(self, player)
end

-- Applies damage from a player (or nil for environment). Returns the HP removed. S157: a player over the level cap
-- removes nothing (damage over time, reflections and every other source end here).
function Monster.TakeDamage(self: Monster, amount: number, source: Player?): number
	if self.state == "dead" or self.invulnerable or amount <= 0 then
		return 0
	end
	-- S162e: a chase test's monster cannot be hurt (nor pulled by hits): the test drives the fight
	if self.probe and self.probe.immortal then
		return 0
	end
	if source and lockedFor(self, source) then
		return 0
	end
	local dealt = math.min(self.hp, amount)
	setHp(self, self.hp - dealt)
	if source then
		self.lastHit = os.clock()
		self.damageBy[source] = (self.damageBy[source] or 0) + dealt
		local threatMul = if self.ctx.threatMultiplier then self.ctx.threatMultiplier(self, source) else 1
		-- Engage first: it pulls the group only while this player has no threat entry yet.
		engage(self, source)
		self.threat[source] = (self.threat[source] or 0) + dealt * threatMul
		if self.ctx.damaged and dealt > 0 then
			self.ctx.damaged(self, source, dealt)
		end
	end
	if self.hp <= 0 then
		self.killedBy = source
		self.state = "dead"
		setTarget(self, nil)
		self.model:SetAttribute("Dead", true)
		RigBuilder.dropBlocker(self.model) -- owner 2026-11-10: the body no longer blocks the way
		stop(self)
		self.ctx.died(self)
	end
	return dealt
end

-- 2026-12-24 (/killall, /kill): dies now, whatever protects it: an evade, a boss phase, or the level lock, which let every
-- hit of a developer over the monster's level cap pass as 0. A locked killer gets no credit (no source), as in a fight.
-- Returns whether it died.
function Monster.Slay(self: Monster, killer: Player?): boolean
	self.invulnerable = false
	if self.probe then
		self.probe.immortal = false
	end
	self:TakeDamage(self.hp + 1, if killer and lockedFor(self, killer) then nil else killer)
	return self.state == "dead"
end

-- Adds threat without damage (taunts, heals on allies in later sessions).
function Monster.AddThreat(self: Monster, player: Player, amount: number)
	if self.state == "dead" or self.state == "return" or lockedFor(self, player) then
		return
	end
	-- Engage first: it pulls the group only while this player has no threat entry yet.
	engage(self, player)
	self.threat[player] = (self.threat[player] or 0) + amount
end

-- Player who dealt the most damage (DESIGN §15.1); parties extend this in S09.
function Monster.TopDamager(self: Monster): Player?
	local best: Player? = nil
	local bestDamage = 0
	for player, damage in self.damageBy do
		if damage > bestDamage and player.Parent ~= nil then
			best = player
			bestDamage = damage
		end
	end
	return best
end

function Monster.Destroy(self: Monster)
	self.state = "dead"
	setTarget(self, nil) -- walka-ai P2: frees its place around the target
	PathWorker.cancel(self) -- S162e: a path still waiting is not computed for nobody
	self.model:Destroy()
end

return Monster
