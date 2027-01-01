--!strict
-- A dungeon boss (DESIGN §16) on top of a Monster (model, threat, chase and basic attacks come from
-- Entities/Monster). This module adds:
--   * phases by HP thresholds (Data/Bosses), with a per-boss script hook (Entities/BossScripts/<id>),
--   * the attack schedule: telegraphed areas on chosen targets, resolved after the windup,
--   * summons when a phase starts (optionally repeated, optionally shielding the boss while alive); helpers attack
--     the fighters at once and drop nothing; a shielded boss holds still at the arena centre without attacking,
--   * phase haste and the enrage after `enrageAfter` seconds,
--   * the Phase attribute (clients tint the look per Data/MonsterLooks phases, S24),
--   * FIX 2026-10-15 (owner): BossTuning.extra: a shielded boss keeps casting at the fighters from the centre (it
--     cannot be hurt, but it does not stand idle), and a boss nobody stands next to (kiting) throws a ranged attack.
--   * S134 (bosses 2.0, Logic/BossMechanics): no scaling with the party (HP and helpers fixed); big blows to dodge
--     (`avoid`: a thicker rim, the same telegraph and hit) and three party mechanics: `split` (the golden circle,
--     2026-12-15 Data/Bosses.SPLIT: everyone inside at the hit takes ~40 % of its max HP, nobody inside ~120 % on
--     all), `mark` (a random fighter is branded, the circle follows them and blasts at their position after `seconds`) and `channel` (the boss
--     stands; `breakPct` of its max HP dealt in time staggers it, otherwise the spell hits every fighter). The server
--     counts every hit at the blow; the clients only draw.
--   * S159 (owner 2026-10-21): dodgeable hazards (Data/BossTuning.patterns, HazardService): an attack may deliver its
--     damage by a pattern of projectiles / waves instead of its area (`replace`), be followed by one (`add`), and the
--     later phases add patterns on their own timers (`ambient`); the shield and kiting casts may be patterns too.
--   * owner 2026-12-09 (a boss must be hard solo; dungeon bosses only, Data/Bosses FEW / FURY / STILL): a party of 1-2
--     meets more HP and harder blows, the enrage comes at 8 min and a minute later the fury pulses take a growing
--     share of every fighter's max HP, and a fighter who stands in one spot gets a circle under its feet.
--   * lochy-R01 (Grimrok / Morvane audit): the school of bosses (Data/Bosses `school`: the first use of each threat sends
--     its hint to the fighters who never beat the boss, `farFrom` holds the kiting throw back), helpers by the party
--     (Summon.byParty), bigger named helpers at anchors (Summon.variant / nameKey / anchors), lingering ground after a
--     blow (Attack.linger) and the finale of a channel (ChannelSpec.finale: a longer stagger with more damage taken).
-- Services are injected (DungeonService), so the module never requires them.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArenaSign = require(script.Parent.ArenaSign)
local BossCasts = require(ReplicatedStorage.Shared.Logic.BossCasts)
local BossFeats = require(ReplicatedStorage.Shared.Logic.BossFeats)
local BossMechanics = require(ReplicatedStorage.Shared.Logic.BossMechanics)
local BossScaling = require(ReplicatedStorage.Shared.Logic.BossScaling)
local BossSchedule = require(ReplicatedStorage.Shared.Logic.BossSchedule)
local BossTuning = require(ReplicatedStorage.Shared.Data.BossTuning)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local HazardPatterns = require(ReplicatedStorage.Shared.Data.HazardPatterns)
local Hazards = require(ReplicatedStorage.Shared.Logic.Hazards)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)

local Boss = {}
Boss.__index = Boss

export type Services = {
	spawnCustom: (def: Monsters.MonsterDef, variant: any, level: number, at: CFrame) -> any,
	-- lochy-R01: `variant` of a bigger helper (default "normal")
	spawnMonster: (
		monsterId: string,
		level: number,
		at: CFrame,
		attributes: { [string]: any }?,
		variant: string?
	) -> any,
	despawn: (monster: any) -> (),
	-- S134: opts = CombatService.TelegraphOpts / ResolveOpts (mechanics)
	telegraph: (monster: any, ability: any, area: CFrame, opts: any?) -> (),
	resolve: (monster: any, ability: any, area: CFrame, opts: any?) -> (),
	-- S134: an unbroken channel's blast on the clients (CombatService.MonsterBlow)
	blow: (monster: any, ability: any, area: CFrame) -> (),
	-- S134: a mark gone before its blast: its circle and glow stop on the clients (CombatService.MonsterTelegraphCancel);
	-- without a player: a channel that ended early (broken, faded), its cast bar breaks
	cancelMark: (monster: any, ability: any, player: Player?) -> (),
	-- S159: a dodgeable hazard pattern (CombatService.MonsterHazard -> HazardService.Cast); nil = no hazards (the
	-- attack falls back to its area)
	hazard: ((monster: any, patternId: string, opts: any) -> number?)?,
	-- Players currently fighting (alive, inside the arena).
	fighters: () -> { Player },
	position: (player: Player) -> Vector3?,
	announce: (key: string, args: { [string]: any }?) -> (),
	-- S134: a big message to some players only (the marked one and the rest)
	announceTo: (players: { Player }, key: string, args: { [string]: any }?) -> (),
	nameOf: (player: Player) -> string,
	-- Owner 2026-12-09: party members on the arena map (alive or not); nil = no small-party rules (the world boss)
	partySize: (() -> number)?,
	-- audit lochy 2026-12-15: every fighter has won this boss before (nil: false); the story beats play short
	veterans: (() -> boolean)?,
	-- audit 2026-12-11: the party that entered the fight (HP of Data/Bosses.FEW): a member still behind the loading
	-- screen when the boss spawns is not "on the arena map" yet, but the party is not smaller for it (nil: partySize)
	startSize: (() -> number)?,
	-- lochy-R01 (Data/Bosses.school): a threat's hint under the boss bar for the fighters who never beat this boss
	hint: ((key: string) -> ())?,
}

-- S134: a mark in flight (the blast comes at `at`).
type Mark = { player: Player, attack: Bosses.Attack, ability: any, at: number }
-- S134: the channel the boss is casting.
type Channel = { attack: Bosses.Attack, ability: any, startHp: number, endsAt: number }
-- lochy-R01: ground that stays after a blow (Attack.linger): its area, the hazard it ticks, its parts, the next tick.
type Linger = { area: CFrame, ability: any, endsAt: number, nextTick: number, parts: { Instance } }

export type Script = {
	onPhase: ((boss: any, phase: number) -> ())?,
	onEnrage: ((boss: any) -> ())?,
	-- Every boss tick (arena hazards); `now` is os.clock(). Audit lochy 2026-12-15: true = the script drives the boss
	-- this tick (Vaelgrath's flight and fall): no shield cast, no schedule, no ambient pattern (marks still resolve).
	onTick: ((boss: any, now: number) -> boolean?)?,
	-- Cleanup of script-made objects when the boss is removed.
	onDestroy: ((boss: any) -> ())?,
	-- Audit lochy 2026-12-15: a fighter asked for the boss's finisher (Net BossFinisher; Vaelgrath's Thorn).
	onFinisher: ((boss: any, player: Player) -> ())?,
	-- Audit lochy 2026-12-15: the script's counts for the mastery feats (Logic/BossFeats.Stats: frozen, burns).
	stats: ((boss: any) -> { [string]: number })?,
	-- lochy-R01: a summon wave rose (`helpers` = its monsters, `summon` = its Data/Bosses entry)
	onSummon: ((boss: any, summon: Bosses.Summon, helpers: { any }) -> ())?,
	-- bossy.pomysly B5: the script delivers this attack itself (true = done; the boss stands for its windup)
	onCast: ((boss: any, attack: Bosses.Attack, ability: any) -> boolean)?,
	-- bossy.pomysly B4: whether a helper may rise at `anchor` now (Grimrok's drums); nil = always
	calls: ((boss: any, anchor: { number }) -> boolean)?,
	-- Admin (/boss cast): the script's own events by id, outside their phase and timer; false = it can't start now
	events: { [string]: (boss: any, now: number) -> boolean }?,
}

export type Boss = typeof(setmetatable(
	{} :: {
		def: Bosses.BossDef,
		monster: any,
		services: Services,
		script: Script,
		centre: CFrame,
		phase: number,
		startedAt: number,
		enraged: boolean,
		nextAttack: { [string]: number },
		nextGlobal: number,
		summons: { any },
		shielded: { any },
		nextSummon: { [number]: number },
		baseAttack: number,
		baseInterval: number,
		random: Random,
		nextShieldCast: number,
		nextFar: number,
		farSince: number?,
		marks: { Mark },
		channel: Channel?,
		staggerUntil: number,
		-- S159: the next cast of each ambient pattern (index of BossTuning.patterns[id].ambient)
		nextAmbient: { [number]: number },
		-- owner 2026-12-09: the small-party damage multiplier now (Data/Bosses.FEW), the fury pulses so far and the
		-- next one, and where each fighter has stood since when (Data/Bosses.STILL)
		fewDamage: number,
		channelHp: number, -- 2026-12-15: the HP a channel's breakPct counts from (BossScaling.channelShare)
		furyPulses: number,
		nextFury: number,
		still: { [Player]: { at: Vector3, since: number } },
		phaseHeldUntil: number, -- bossy.pomysly A9: the next phase (and its shield) waits for it (Azgor's Chains)
		stillStep: number, -- the last tick of the standing clocks
		splitUntil: number, -- the golden circle on the ground lands then (os.clock)
		-- audit lochy 2026-12-15: channels cast and broken (Logic/BossFeats)
		channels: number,
		broken: number,
		-- lochy-R01: hints already sent this fight (Data/Bosses.school), lingering ground, the finale's falter end
		-- (os.clock, 0 = none) and whether a fighter spoke the name in it
		taught: { [string]: boolean },
		lingers: { Linger },
		falterUntil: number,
		spoke: boolean,
		hushUntil: number, -- /film: nothing of the fight happens until then (Hush)
	},
	Boss
))

-- S87: the gap between two attacks of any kind lives in Data/BossTuning.globalGap (balance plan D3).

-- S159: helpers defined further down (ambient patterns, the kiting punisher's target, the pattern pose).
local hold: (self: any, seconds: number) -> ()
local farthest: (self: any) -> { Player }
local stepAmbient: (self: any, now: number) -> boolean
-- owner 2026-12-09: small party, fury, standing still (defined above Step)
local stepSmallParty: (self: any) -> ()
local stepFury: (self: any, now: number) -> ()
local stepStill: (self: any, now: number) -> ()
-- lochy-R01: lingering ground (defined under stepMechanics)
local dropLinger: (linger: any) -> ()

-- S134: the same kind for every party (BossScaling.hpMultiplier() = Bosses.HP_BASE).
local function kindFor(def: Bosses.BossDef, partyHp: number): Monsters.MonsterDef
	return {
		id = def.id,
		region = 0,
		cave = true,
		levels = { min = def.level, max = def.level },
		hpMul = BossScaling.hpMultiplier() * (def.hpMul or 1) * partyHp, -- owner 2026-12-09: Data/Bosses.FEW
		atkMul = def.atkMul,
		defMul = def.defMul,
		mresMul = def.mresMul or 1, -- S66
		dodge = 0, -- S66: bosses never dodge
		family = def.family, -- S66 (S67 reads monster.def.family)
		defence = nil,
		speed = def.speed,
		moveSpeed = def.moveSpeed,
		attack = def.attack,
		damageKind = def.damageKind,
		range = def.range,
		element = nil,
		passive = false,
		elites = false,
		ability = nil,
		lootTable = def.id,
		size = def.look.size,
		aura = def.look.aura,
		nameKeys = { normal = def.nameKey, elite = def.nameKey, elite2 = def.nameKey, boss = def.nameKey } :: any,
	}
end

-- The boss's script (BossScripts/<id>); an empty one without it.
local function scriptOf(def: Bosses.BossDef): Script
	local scriptModule = script.Parent:FindFirstChild("BossScripts")
		and (script.Parent :: any).BossScripts:FindFirstChild(def.id)
	return if scriptModule then (require :: any)(scriptModule) else {}
end

-- S134: the boss does not know the party size (DungeonService logs it).
function Boss.new(def: Bosses.BossDef, centre: CFrame, services: Services): Boss
	local bossScript = scriptOf(def)
	-- owner 2026-12-09: a party of 1-2 meets a sturdier boss (Data/Bosses.FEW; never the world boss)
	local party = if services.partySize then services.partySize() else 3
	local startSize = if services.startSize then services.startSize() else party
	local partyHp = BossScaling.fewMul(def, startSize)
	local _, partyDamage = BossScaling.fewMul(def, party)
	local monster = services.spawnCustom(kindFor(def, partyHp), "boss", def.level, centre)
	monster.isBoss = true
	monster.leashRange = 400
	if not def.world then
		monster.arenaFighters = services.fighters -- bossy.walka: no walk home at full HP while somebody still fights
	end
	local self = setmetatable({
		def = def,
		monster = monster,
		services = services,
		script = bossScript,
		centre = centre,
		phase = 1,
		startedAt = os.clock(),
		enraged = false,
		nextAttack = {},
		nextGlobal = os.clock() + 4,
		summons = {},
		shielded = {},
		nextSummon = {},
		baseAttack = monster.stats.attack,
		baseInterval = monster.stats.attackInterval,
		random = Random.new(),
		nextShieldCast = 0,
		nextFar = 0,
		farSince = nil,
		marks = {},
		channel = nil,
		staggerUntil = 0,
		nextAmbient = {},
		fewDamage = partyDamage,
		-- 2026-12-15: the HP a channel's breakPct counts from (BossScaling.channelShare)
		channelHp = monster.stats.maxHp * BossScaling.channelShare(def, startSize),
		furyPulses = 0,
		nextFury = 0,
		still = {},
		phaseHeldUntil = 0,
		stillStep = os.clock(),
		splitUntil = 0,
		channels = 0,
		broken = 0,
		taught = {},
		lingers = {},
		falterUntil = 0,
		spoke = false,
		hushUntil = 0,
	}, Boss)
	if partyDamage ~= 1 then
		monster.stats.attack = self.baseAttack * partyDamage
	end
	for _, attack in def.attacks do
		self.nextAttack[attack.id] = os.clock() + 3 + self.random:NextNumber() * 4
	end
	return self
end

function Boss.IsAlive(self: Boss): boolean
	return self.monster:IsAlive()
end

function Boss.HpFraction(self: Boss): number
	return math.max(0, self.monster.hp) / math.max(1, self.monster.stats.maxHp)
end

-- lochy-R01 (Data/Bosses.school): the first use of a threat in this fight sends its hint (once per key).
local function teach(self: Boss, key: string)
	local school = self.def.school
	if not school or self.taught[key] or not table.find(school, key) or not self.services.hint then
		return
	end
	self.taught[key] = true
	self.services.hint(`boss.{self.def.id}.hint.{key}`)
end

-- lochy-R01: the party the helpers are counted for (Summon.byParty): the party that entered the fight.
local function partyOf(self: Boss): number
	local services = self.services
	return if services.startSize then services.startSize() elseif services.partySize then services.partySize() else 3
end

local function applySpeed(self: Boss)
	local haste = (self.def.haste or {})[self.phase] or 1
	self.monster.stats.attackInterval = self.baseInterval / haste
	self.monster.haste = haste
	self.monster:RefreshSpeed(self.monster.speedFactor) -- a slow on it stays
	self.monster.stats.attack = self.baseAttack
		* (if self.enraged then self.def.enrageDamage else 1)
		* (self.fewDamage or 1)
end

-- Helpers go straight for the fighters (spread over them) instead of waiting to be hit.
local function engageFighters(self: Boss, monster: any)
	for _, player in self.services.fighters() do
		monster:AddThreat(player, 1 + self.random:NextNumber())
	end
end

-- While shielded the boss stands at the arena centre and neither moves nor attacks (a Monster "cast" state that
-- never ends); `hold = false` gives it back to the chase.
local function holdStill(self: Boss, hold: boolean)
	local monster = self.monster
	local root = monster.root :: BasePart
	local humanoid = monster.humanoid :: Humanoid
	if hold then
		if monster.state ~= "cast" or monster.castEnd ~= math.huge then
			monster.state = "cast"
			monster.castArea = nil
			monster.castEnd = math.huge
			monster.model:PivotTo(
				CFrame.new(self.centre.Position + Vector3.new(0, humanoid.HipHeight + root.Size.Y / 2, 0))
					* root.CFrame.Rotation
			)
		end
		humanoid:MoveTo(root.Position)
	elseif monster.state == "cast" and monster.castEnd == math.huge then
		monster.castEnd = 0
		monster.state = "chase"
	end
end

local function spawnSummons(self: Boss, summon: Bosses.Summon)
	local count = BossScaling.summonCount(summon, partyOf(self)) -- S134: no scaling; lochy-R01: Summon.byParty
	local anchors = summon.anchors
	local attributes: { [string]: any } = { Summoned = true }
	if summon.nameKey then
		attributes.NameKey = summon.nameKey -- lochy-R01: its own name over the kind's
	end
	local helpers = {}
	for i = 1, count do
		local at: CFrame
		local anchor = anchors and anchors[(i - 1) % #anchors + 1]
		if anchor and summon.drums and self.script.calls and not self.script.calls(self, anchor) then
			continue
		end
		if anchor then
			-- lochy-R01: in front of its anchor (16 studs towards the centre), facing the arena
			local offset = Vector3.new(anchor[1], 0, anchor[2])
			local point = self.centre.Position + offset * math.max(0, 1 - 16 / math.max(1, offset.Magnitude))
			at = CFrame.lookAt(point, Vector3.new(self.centre.Position.X, point.Y, self.centre.Position.Z))
		else
			local angle = (i / count) * math.pi * 2 + self.random:NextNumber()
			local radius = 14 + self.random:NextNumber() * 6
			at = self.centre * CFrame.new(math.cos(angle) * radius, 0, math.sin(angle) * radius)
		end
		-- S117: the attribute Summoned lets the clients raise it out of the ground (looks only; set before it replicates)
		local monster = self.services.spawnMonster(summon.monster, summon.level, at, attributes, summon.variant)
		if monster then
			monster.summoned = true
			monster.leashRange = self.monster.leashRange
			table.insert(self.summons, monster)
			table.insert(helpers, monster)
			if summon.shield then
				table.insert(self.shielded, monster)
			end
			engageFighters(self, monster)
		end
	end
	if summon.shield and #self.shielded > 0 then
		self.monster.invulnerable = true
		self.monster.model:SetAttribute("Shielded", true)
		holdStill(self, true)
		teach(self, "shield")
	end
	if summon.drums then
		teach(self, "drums")
	end
	if self.script.onSummon and #helpers > 0 then
		self.script.onSummon(self, summon, helpers)
	end
end

-- Forces a phase (admin /phase); also used internally when HP crosses a threshold.
function Boss.SetPhase(self: Boss, phase: number)
	if phase == self.phase or phase < 1 or phase > #self.def.phases + 1 then
		return
	end
	self.phase = phase
	self.monster.model:SetAttribute("Phase", phase)
	for _, summon in self.def.summons do
		if summon.phase == phase then
			spawnSummons(self, summon)
			if summon.every then
				self.nextSummon[phase] = os.clock() + summon.every
			end
		end
	end
	applySpeed(self)
	self.services.announce(`boss.{self.def.id}.phase{phase}`, nil)
	if self.script.onPhase then
		self.script.onPhase(self, phase)
	end
end

-- Admin (/phase, /worldboss phase, /boss cast phase<n>): the phase with the HP that belongs to it (just under its
-- threshold).
function Boss.ForcePhase(self: Boss, phase: number)
	local thresholds = self.def.phases
	local fraction = if phase <= 1 then 1 elseif thresholds[phase - 1] then thresholds[phase - 1] - 0.01 else 0.3
	local monster = self.monster
	monster.hp = math.max(1, math.floor(monster.stats.maxHp * fraction))
	monster.model:SetAttribute("Hp", monster.hp)
	self:SetPhase(phase)
end

-- Area of an attack aimed at `targetPosition` (ground level).
local function areaFor(self: Boss, attack: Bosses.Attack, targetPosition: Vector3?): CFrame
	local root = self.monster.root :: BasePart
	local humanoid = self.monster.humanoid :: Humanoid
	local groundY = root.Position.Y - humanoid.HipHeight - root.Size.Y / 2
	local from = Vector3.new(root.Position.X, groundY, root.Position.Z)
	if attack.target == "self" or not targetPosition then
		return CFrame.new(from)
	end
	local to = Vector3.new(targetPosition.X, groundY, targetPosition.Z)
	if attack.shape == "cone" or attack.shape == "line" then
		if (to - from).Magnitude < 0.1 then
			return CFrame.new(from)
		end
		return CFrame.lookAt(from, to)
	end
	return CFrame.new(to)
end

-- S159: the players an attack aims at (the same choice as targetsFor; `self` attacks aim at nobody).
local function targetPlayersFor(self: Boss, target: string, count: number?): { Player }
	local fighters = self.services.fighters()
	if #fighters == 0 or target == "self" then
		return {}
	elseif target == "threat" then
		local t = self.monster.target
		return if t and table.find(fighters, t) then { t } else { fighters[1] }
	elseif target == "all" then
		return table.clone(fighters)
	elseif target == "nearest" then
		local root = self.monster.root :: BasePart
		local best, bestDistance = nil, math.huge
		for _, player in fighters do
			local p = self.services.position(player)
			if p and (p - root.Position).Magnitude < bestDistance then
				best, bestDistance = player, (p - root.Position).Magnitude
			end
		end
		return if best then { best } else {}
	end
	local pool = table.clone(fighters)
	local list = {}
	for _ = 1, math.min(count or 1, #pool) do
		table.insert(list, table.remove(pool, self.random:NextInteger(1, #pool)) :: Player)
	end
	return list
end

-- S159: the boss's ground point (the origin of its patterns).
local function groundOf(self: Boss): Vector3
	local root = self.monster.root :: BasePart
	local humanoid = self.monster.humanoid :: Humanoid
	return Vector3.new(root.Position.X, root.Position.Y - humanoid.HipHeight - root.Size.Y / 2, root.Position.Z)
end

-- S159: the bounce circle of the boss's arena.
local function arenaOf(self: Boss): { x: number, z: number, r: number }
	local r = if self.def.world then BossTuning.arenaRadius.world else BossTuning.arenaRadius.dungeon
	return { x = self.centre.Position.X, z = self.centre.Position.Z, r = r }
end

-- S159: casts a hazard pattern of the boss (HazardService). `targets` aim it, `origin` defaults to the boss's ground,
-- `delay` = the least warning (the boss's pose lasts as long), `attackId` = the client's pose and sound. True when it
-- went out.
local function castPattern(
	self: Boss,
	patternId: string,
	damage: number,
	targets: { Player },
	delay: number?,
	attackId: string,
	element: string?,
	damageKind: string?,
	origin: Vector3?
): boolean
	local hazard = self.services.hazard
	if not hazard or not HazardPatterns.get(patternId) then
		return false
	end
	local id = hazard(self.monster, patternId, {
		origin = origin or groundOf(self),
		targets = targets,
		damage = damage,
		element = element,
		damageKind = damageKind,
		delay = delay,
		arena = arenaOf(self),
		attackId = attackId,
		windup = delay,
	})
	return id ~= nil
end

-- S159: the warning of a pattern's first emitter (an ambient cast's pose).
local function patternWarn(patternId: string): number
	local pattern = HazardPatterns.get(patternId)
	local first = pattern and pattern.emitters[1]
	return math.max(Hazards.MIN_WARN, if first and first.delay then first.delay else Hazards.MIN_WARN)
end

-- S159: this boss's BossTuning.patterns entry (nil = none).
local function tuningOf(self: Boss): any
	return (BossTuning.patterns :: any)[self.def.id]
end

-- The ground points of an attack's areas (Logic/BossMechanics.aimPoints): a `self` attack always has one, the boss's
-- own spot (bossy.walka: it returned { nil }, which a loop skips, so no ring, whirlwind or stomp ever landed).
local function targetsFor(self: Boss, attack: Bosses.Attack): { Vector3 }
	local positions: { Vector3 } = {}
	if attack.target ~= "self" then
		for _, player in targetPlayersFor(self, attack.target, attack.count) do
			local p = self.services.position(player)
			if p then
				table.insert(positions, p)
			end
		end
	elseif #self.services.fighters() == 0 then
		return {}
	end
	return BossMechanics.aimPoints(attack.target, groundOf(self), positions)
end

-- S134 mark: a random fighter carries a circle for `mark.seconds` (the telegraph follows the character, `f` in the
-- "tele" event; no red zone); Step blasts it at the marked one's position then. A big message to the marked one and
-- to the rest; the attribute BossMark marks the character for the clients. S149: `mark.count` fighters at once
-- (Logic/BossMechanics.pickMarked, without repeats), each with its own circle and blast.
local function startMark(self: Boss, attack: Bosses.Attack, ability: any)
	local fighters = self.services.fighters()
	if #fighters == 0 or not attack.mark then
		return
	end
	local markAbility = table.clone(ability)
	markAbility.windup = attack.mark.seconds
	local marked: { Player } = {}
	local names: { string } = {}
	local picks = BossMechanics.pickMarked(
		#fighters,
		BossMechanics.markCount(attack.mark),
		function(lo: number, hi: number): number
			return self.random:NextInteger(lo, hi)
		end
	)
	for _, index in picks do
		local player = fighters[index]
		local position = self.services.position(player)
		if position then
			local character = player.Character
			if character then
				character:SetAttribute("BossMark", attack.id)
			end
			table.insert(
				self.marks,
				{ player = player, attack = attack, ability = markAbility, at = os.clock() + attack.mark.seconds }
			)
			self.services.telegraph(
				self.monster,
				markAbility,
				areaFor(self, attack, position),
				{ mechanic = "mark", follow = player, castWindup = attack.windup }
			)
			table.insert(marked, player)
			table.insert(names, self.services.nameOf(player))
		end
	end
	if #marked == 0 then
		return
	end
	self.services.announceTo(marked, "boss.mechanic.mark.you", nil)
	local others = {}
	for _, other in fighters do
		if not table.find(marked, other) then
			table.insert(others, other)
		end
	end
	if #others > 0 then
		if #names == 1 then
			self.services.announceTo(others, "boss.mechanic.mark.other", { name = names[1] })
		else
			self.services.announceTo(others, "boss.mechanic.mark.others", { names = table.concat(names, ", ") })
		end
	end
end

local function clearMark(mark: Mark)
	local character = mark.player.Character
	if character and character:GetAttribute("BossMark") == mark.attack.id then
		character:SetAttribute("BossMark", nil)
	end
end

-- S134: a mark that will not blast (the marked one is gone, the boss died or is removed): the attribute goes and the
-- clients drop its circle.
local function cancelMark(self: Boss, mark: Mark)
	clearMark(mark)
	self.services.cancelMark(self.monster, mark.ability, mark.player)
end

-- bossy.walka: the channel ends before its time (broken, faded): the clients' cast bar over the boss breaks with it.
local function endChannel(self: Boss)
	local channel = self.channel
	if channel then
		self.channel = nil
		self.services.cancelMark(self.monster, channel.ability, nil)
	end
end

-- S134: drops every mark in flight and the channel (the boss died, won or removed: no blast, no spell).
function Boss.ClearMechanics(self: Boss)
	for _, mark in self.marks do
		cancelMark(self, mark)
	end
	self.marks = {}
	endChannel(self)
	-- lochy-R01: the lingering ground and the falter go with them
	for _, linger in self.lingers do
		dropLinger(linger)
	end
	self.lingers = {}
	self.falterUntil = 0
	self.monster.damageTakenMul = nil
end

-- /film (Admin/FilmStage), the last picture of a boss scene: what is on the ground goes and nothing new comes for
-- `seconds` (0: the fight goes on).
function Boss.Hush(self: Boss, seconds: number)
	self.hushUntil = if seconds > 0 then os.clock() + seconds else 0
	if seconds > 0 then
		self:ClearMechanics()
	end
end

-- S134 channel: the boss stands for `channel.seconds` (no telegraph to dodge; the "tele" event with m = "channel"
-- only poses it on the clients) and remembers its HP; Step checks the break every tick. Never behind the shield.
local function startChannel(self: Boss, attack: Bosses.Attack, ability: any)
	local spec = attack.channel
	if not spec or #self.shielded > 0 then
		return
	end
	local monster = self.monster
	local now = os.clock()
	monster.state = "cast"
	monster.castEnd = now + spec.seconds
	monster.castArea = nil
	self.channel = { attack = attack, ability = ability, startHp = monster.hp, endsAt = now + spec.seconds }
	self.channels += 1
	self.services.telegraph(monster, ability, areaFor(self, attack, nil), { mechanic = "channel" })
	self.services.announce("boss.mechanic.channel.start", { boss = `@{self.def.nameKey}` })
end

-- S134: the marks and the channel, once per tick.
local function stepMechanics(self: Boss, now: number)
	local monster = self.monster
	if #self.marks > 0 then
		local fighters = self.services.fighters()
		for i = #self.marks, 1, -1 do
			local mark = self.marks[i]
			-- death or leaving the arena before the blast: the mark is gone
			if not table.find(fighters, mark.player) then
				cancelMark(self, mark)
				table.remove(self.marks, i)
			elseif now >= mark.at then
				table.remove(self.marks, i)
				clearMark(mark)
				local position = self.services.position(mark.player)
				if position and mark.attack.mark then
					self.services.resolve(
						monster,
						mark.ability,
						areaFor(self, mark.attack, position),
						{ marked = mark.player, markSelf = mark.attack.mark.self }
					)
				end
			end
		end
	end
	local channel = self.channel
	if channel then
		local spec = channel.attack.channel :: Bosses.ChannelSpec
		if #self.shielded > 0 then
			-- a shield wave began in the spell: it fizzles
			endChannel(self)
		elseif BossMechanics.channelBroken(channel.startHp, monster.hp, self.channelHp, spec.breakPct) then
			endChannel(self)
			self.broken += 1
			-- lochy-R01 (ChannelSpec.finale): broken in the finale's phase = a longer stagger with more damage taken
			local finale = spec.finale
			local falter = finale ~= nil and self.phase >= finale.phase
			local stagger = if finale and falter then finale.stagger else spec.stagger
			self.staggerUntil = now + stagger
			monster.state = "cast"
			monster.castEnd = now + stagger
			monster.castArea = nil
			monster.model:SetAttribute("Staggered", true)
			self.nextGlobal = math.max(self.nextGlobal, now + stagger)
			if finale and falter then
				self.falterUntil = now + stagger
				self.spoke = false
				monster.damageTakenMul = finale.taken
				monster.model:SetAttribute("Faltering", true)
				self.services.announce(`boss.{self.def.id}.falter`, nil)
			else
				self.services.announce("boss.mechanic.channel.broken", { boss = `@{self.def.nameKey}` })
			end
		elseif now >= channel.endsAt then
			self.channel = nil
			local area = CFrame.new(monster.root.Position)
			self.services.resolve(monster, channel.ability, area, { all = true, fighters = self.services.fighters() })
			self.services.blow(monster, channel.ability, area)
			self.services.announce("boss.mechanic.channel.failed", { boss = `@{self.def.nameKey}` })
		end
	end
	if self.staggerUntil > 0 and now >= self.staggerUntil then
		self.staggerUntil = 0
		monster.model:SetAttribute("Staggered", nil)
	end
	-- bossy.walka: a player's stun ends in a chase (Entities/Monster): a boss that channels, staggers or stands in the
	-- Chains goes on standing until its own time is up
	local standsUntil = if self.channel then self.channel.endsAt else self.staggerUntil
	if monster.state == "chase" and now < standsUntil then
		monster.state = "cast"
		monster.castArea = nil
		monster.castEnd = standsUntil
		monster.humanoid:MoveTo(monster.root.Position)
	end
	if self.falterUntil > 0 and now >= self.falterUntil then
		self.falterUntil = 0
		monster.damageTakenMul = nil
		monster.model:SetAttribute("Faltering", nil)
	end
end

-- lochy-R01 (ChannelSpec.finale): the end of the finale's falter in os.clock seconds while it lasts (nil = none).
function Boss.FalterEnds(self: Boss): number?
	return if self.falterUntil > os.clock() then self.falterUntil else nil
end

-- lochy-R01 (Attack.linger): the ground a blow leaves for `linger` s (a ring of the "run" colour round the element's
-- inside, WSPOLNE 4); every second it hits whoever stands in it with BossTuning.hazards[boss][attack id].
local LINGER_TICK = 1
local LINGER_INSIDE = { poison = "#6FAE4E", fire = "#E8862A", ice = "#9FD4F0", lightning = "#C9B8FF" }
local LINGER_RIM = "#F08A24"

local function startLinger(self: Boss, attack: Bosses.Attack, area: CFrame)
	local seconds = attack.linger
	local damage = ((BossTuning.hazards :: any)[self.def.id] or {})[attack.id]
	if not seconds or not damage or not attack.radius then
		return
	end
	local radius = attack.radius
	-- bossy.walka: tops at 0.13 / 0.17: over a hall's floor pattern (0.1), under the filled telegraphs (0.26 and up)
	local at = area.Position + Vector3.new(0, 0.03, 0)
	local parts: { Instance } = {
		ArenaSign.disc("BossLinger", radius, at, LINGER_RIM, 0.35),
		ArenaSign.disc(
			"BossLinger",
			radius - 0.8,
			at + Vector3.new(0, 0.04, 0),
			LINGER_INSIDE[attack.element or ""] or LINGER_INSIDE.poison,
			0.45
		),
	}
	local now = os.clock()
	table.insert(self.lingers, {
		area = CFrame.new(area.Position),
		ability = {
			id = attack.id,
			shape = "circle",
			origin = "self",
			radius = radius,
			windup = 0,
			damage = damage,
			cooldown = LINGER_TICK,
			element = attack.element,
			damageKind = attack.damageKind,
		},
		endsAt = now + seconds,
		nextTick = now + LINGER_TICK,
		parts = parts,
	})
end

dropLinger = function(linger: Linger)
	for _, part in linger.parts do
		part:Destroy()
	end
end

local function stepLingers(self: Boss, now: number)
	for i = #self.lingers, 1, -1 do
		local linger = self.lingers[i]
		if now >= linger.endsAt then
			dropLinger(linger)
			table.remove(self.lingers, i)
		elseif now >= linger.nextTick then
			linger.nextTick = now + LINGER_TICK
			self.services.resolve(self.monster, linger.ability, linger.area, nil)
		end
	end
end

-- S134: the channel the boss is casting for the fight state (`{"boss"}.channel`): need and done as shares of the
-- max HP, the end in seconds of os.clock (DungeonService turns it into server time). nil without one.
function Boss.ChannelState(self: Boss): { id: string, endsAt: number, need: number, done: number }?
	local channel = self.channel
	local spec = channel and channel.attack.channel
	if not channel or not spec then
		return nil
	end
	local monster = self.monster
	return {
		id = channel.attack.id,
		endsAt = channel.endsAt,
		need = spec.breakPct,
		done = BossMechanics.channelDone(channel.startHp, monster.hp, self.channelHp),
	}
end

-- S134: the boss is staggered after a broken channel.
function Boss.IsStaggered(self: Boss): boolean
	return self.staggerUntil > 0
end

-- S134: the telegraph options of an attack (the client's colour, rim and follow; mechanics never enter redZones but
-- the split, which is an area to stand in).
local function teleOpts(attack: Bosses.Attack): any?
	if attack.mechanic == "split" then
		return { mechanic = "split" }
	elseif BossMechanics.isAvoidable(attack) then
		return { mechanic = "avoid" }
	end
	return nil
end

local function cast(self: Boss, attack: Bosses.Attack, keepState: boolean?)
	local monster = self.monster
	local ability = {
		id = attack.id,
		shape = attack.shape,
		origin = "self",
		radius = attack.radius,
		inner = attack.inner,
		angle = attack.angle,
		length = attack.length,
		width = attack.width,
		windup = attack.windup,
		damage = attack.damage,
		cooldown = attack.cooldown,
		element = attack.element,
		damageKind = attack.damageKind,
		delivery = attack.delivery,
	}
	-- The boss stands still while it winds up (Monster "cast" state without its own ability); a held (shielded) boss
	-- keeps its endless hold.
	if not keepState then
		monster.state = "cast"
		monster.castEnd = os.clock() + attack.windup
		monster.castArea = nil
		monster.humanoid:MoveTo(monster.root.Position)
	end
	if self.script.onCast and self.script.onCast(self, attack, ability) then
		return
	end
	-- S134: the mark and the channel have their own flow (Step resolves them)
	if attack.mechanic == "mark" and attack.mark then
		startMark(self, attack, ability)
		return
	elseif attack.mechanic == "channel" and attack.channel then
		startChannel(self, attack, ability)
		return
	end
	-- S159: an attack delivered by a dodgeable pattern instead of its area (same numbers, one hit per player)
	local tuning = tuningOf(self)
	local replaced = tuning and tuning.replace and tuning.replace[attack.id]
	if replaced and attack.mechanic == nil then
		local targets = targetPlayersFor(self, attack.target, attack.count)
		if
			castPattern(
				self,
				replaced,
				attack.damage,
				targets,
				attack.windup,
				attack.id,
				attack.element,
				attack.damageKind
			)
		then
			return
		end
	end
	local opts = teleOpts(attack)
	if attack.mechanic == "split" then
		self.splitUntil = os.clock() + attack.windup
		self.services.announce("boss.mechanic.split.hint", nil)
	end
	local areas = {}
	for _, position in targetsFor(self, attack) do
		local area = areaFor(self, attack, position)
		table.insert(areas, area)
		self.services.telegraph(monster, ability, area, opts)
	end
	-- S159: a pattern that follows the blow (the leap's shock ring, the whirlwind's axes), live from the blow
	local follow = tuning and tuning.add and tuning.add[attack.id]
	if follow and areas[1] then
		local origin = if follow.at == "area" then areas[1].Position else groundOf(self)
		castPattern(
			self,
			follow.pattern,
			follow.damage,
			targetPlayersFor(self, "random", 1),
			attack.windup,
			follow.pattern,
			attack.element,
			attack.damageKind,
			origin
		)
	end
	task.delay(attack.windup, function()
		if not monster:IsAlive() then
			return
		end
		-- 2026-12-15: the golden circle rule (Data/Bosses.SPLIT): a share of each fighter's own max HP (CombatService)
		local resolveOpts = if attack.mechanic == "split"
			then { split = true, splitRule = Bosses.SPLIT, fighters = self.services.fighters() }
			else nil
		for _, area in areas do
			self.services.resolve(monster, ability, area, resolveOpts)
			if attack.linger then
				startLinger(self, attack, area) -- lochy-R01
			end
		end
		-- bossy.walka: a shield raised in the leap keeps him at the centre (holdStill puts him there only once)
		if attack.leap and areas[1] and #self.shielded == 0 then
			local root = monster.root :: BasePart
			local humanoid = monster.humanoid :: Humanoid
			monster.model:PivotTo(
				CFrame.new(areas[1].Position + Vector3.new(0, humanoid.HipHeight + root.Size.Y / 2, 0))
					* root.CFrame.Rotation
			)
		end
	end)
end

-- bossy.pomysly B3: casts one of the boss's own attacks now, outside the schedule (a script that holds the boss keeps
-- holding it).
function Boss.CastNow(self: Boss, attackId: string)
	for _, attack in self.def.attacks do
		if attack.id == attackId then
			cast(self, attack, true)
		end
	end
end

-- A BossTuning.extra entry as a Data/Bosses attack aimed at a random fighter (the id is the look's attack id).
local function extraAttack(spec: any): Bosses.Attack
	return {
		id = spec.look,
		shape = spec.shape,
		target = "random",
		radius = spec.radius,
		length = spec.length,
		width = spec.width,
		windup = spec.windup,
		damage = spec.damage,
		cooldown = spec.cooldown or spec.every or 5,
		phases = { 1, 2, 3 },
	} :: any
end

-- S159: the boss stands for `seconds` (a pattern's warning: the clients pose its cast).
hold = function(self: Boss, seconds: number)
	local monster = self.monster
	monster.state = "cast"
	monster.castEnd = os.clock() + seconds
	monster.castArea = nil
	monster.humanoid:MoveTo(monster.root.Position)
end

-- S159: the farthest fighter (the kiting punisher's target), as a list.
farthest = function(self: Boss): { Player }
	local root = self.monster.root :: BasePart
	local best, bestDistance = nil, -1
	for _, player in self.services.fighters() do
		local p = self.services.position(player)
		if p and (p - root.Position).Magnitude > bestDistance then
			best, bestDistance = player, (p - root.Position).Magnitude
		end
	end
	return if best then { best } else {}
end

-- S159: casts one ambient pattern (an entry of BossTuning.patterns[id].ambient) now; true when it went out.
local function castAmbient(self: Boss, entry: any, now: number): boolean
	local warn = patternWarn(entry.pattern)
	local targets = if entry.centre
		then targetPlayersFor(self, "random", 1)
		else targetPlayersFor(self, "random", entry.count or 1)
	local origin = if entry.centre
		then Vector3.new(self.centre.Position.X, groundOf(self).Y, self.centre.Position.Z)
		else nil
	local element = nil
	for _, attack in self.def.attacks do
		element = element or attack.element
	end
	hold(self, warn)
	teach(self, entry.pattern) -- lochy-R01
	if
		castPattern(
			self,
			entry.pattern,
			entry.damage,
			targets,
			warn,
			entry.pattern,
			element,
			self.def.damageKind,
			origin
		)
	then
		self.nextGlobal = now + warn + BossTuning.globalGap
		return true
	end
	return false
end

-- S159: casts the first due ambient pattern of the phase (BossTuning.patterns[id].ambient); true when one went out.
-- The first one of a phase waits half its timer after the phase starts.
stepAmbient = function(self: Boss, now: number): boolean
	local tuning = tuningOf(self)
	local list = tuning and tuning.ambient
	if not list then
		return false
	end
	for i, entry in list do
		if not table.find(entry.phases, self.phase) then
			continue
		end
		local due = self.nextAmbient[i]
		if not due then
			self.nextAmbient[i] = now + entry.every * 0.5
			continue
		end
		if now < due then
			continue
		end
		self.nextAmbient[i] = now + entry.every
		if castAmbient(self, entry, now) then
			return true
		end
	end
	return false
end

-- Whether no fighter stands within BossTuning.farRange of the boss (kiting).
local function nobodyNear(self: Boss): boolean
	local root = self.monster.root :: BasePart
	local any = false
	for _, player in self.services.fighters() do
		local p = self.services.position(player)
		if p then
			any = true
			if (p - root.Position).Magnitude <= BossTuning.farRange then
				return false
			end
		end
	end
	return any
end

-- Owner 2026-12-09 (Data/Bosses.FEW): the damage multiplier follows the party members on the arena map (1-2 = harder
-- blows); the world boss has no partySize and stays at 1.
stepSmallParty = function(self: Boss)
	if not self.services.partySize then
		return
	end
	local _, damage = BossScaling.fewMul(self.def, self.services.partySize())
	if damage ~= self.fewDamage then
		self.fewDamage = damage
		applySpeed(self)
	end
end

-- One pulse of the fury (stepFury).
local function furyPulse(self: Boss, now: number)
	self.furyPulses += 1
	self.nextFury = now + Bosses.FURY.every
	if self.furyPulses == 1 then
		self.services.announce("boss.fury", nil)
	end
	local pct = BossScaling.furyPct(self.furyPulses)
	local ability = {
		id = "fury",
		shape = "circle",
		origin = "self",
		radius = BossTuning.arenaRadius.dungeon,
		windup = 0,
		damage = 0,
		cooldown = Bosses.FURY.every,
	}
	local area = CFrame.new(groundOf(self))
	self.services.blow(self.monster, ability, area)
	self.services.resolve(
		self.monster,
		ability,
		area,
		{ all = true, fighters = self.services.fighters(), maxHpPct = pct }
	)
end

-- Owner 2026-12-09 (Data/Bosses.FURY): from enrageAfter + after, every `every` s every fighter loses a growing share of
-- its max HP (no defence, no dodge: CombatService ResolveOpts.maxHpPct). Not the world boss.
stepFury = function(self: Boss, now: number)
	local start = BossScaling.furyStart(self.def)
	if not start or now - self.startedAt < start or now < self.nextFury then
		return
	end
	furyPulse(self, now)
end

-- The quake under a fighter at `p` who stood too long (stepStill).
local function stillQuake(self: Boss, p: Vector3)
	local spec = Bosses.STILL
	local attack = {
		id = "stillQuake",
		shape = "circle",
		target = "random",
		radius = spec.size,
		windup = spec.windup,
		damage = spec.damage,
		cooldown = spec.seconds,
		phases = { 1, 2, 3 },
		avoid = true,
		damageKind = self.def.damageKind,
	} :: any
	local ability = {
		id = attack.id,
		shape = "circle",
		origin = "self",
		radius = spec.size,
		windup = spec.windup,
		damage = spec.damage,
		cooldown = spec.seconds,
		damageKind = self.def.damageKind,
		avoid = true,
	}
	local area = areaFor(self, attack, p)
	local monster = self.monster
	teach(self, "stillQuake") -- lochy-R01
	self.services.telegraph(monster, ability, area, teleOpts(attack))
	task.delay(spec.windup, function()
		if monster:IsAlive() then
			self.services.resolve(monster, ability, area, nil)
		end
	end)
end

-- Owner 2026-12-09 (Data/Bosses.STILL): a fighter who has stood within `radius` of one spot for `seconds` gets a
-- circle under its feet (a big blow to dodge); then its clock starts again after the windup. Not the world boss.
-- The clocks stop while the game itself asks to stand: a golden circle on the ground, a staggered, chained or fallen
-- boss to beat (bossy.pomysly A3).
stepStill = function(self: Boss, now: number)
	if self.def.world then
		return
	end
	local spec = Bosses.STILL
	local dt = now - self.stillStep
	self.stillStep = now
	local paused = now < self.splitUntil or self.monster.model:GetAttribute("Staggered") == true
	local fighters = self.services.fighters()
	for player in self.still do
		if not table.find(fighters, player) then
			self.still[player] = nil
		end
	end
	for _, player in fighters do
		local p = self.services.position(player)
		if not p then
			continue
		end
		local entry = self.still[player]
		local flat = if entry then Vector3.new(p.X - entry.at.X, 0, p.Z - entry.at.Z).Magnitude else math.huge
		if not entry or flat > spec.radius then
			self.still[player] = { at = p, since = now }
		elseif paused then
			entry.since += dt
		elseif now - entry.since >= spec.seconds then
			self.still[player] = { at = p, since = now + spec.windup }
			stillQuake(self, p)
		end
	end
end

-- The enrage (Step after enrageAfter).
local function enrage(self: Boss)
	self.enraged = true
	self.monster.model:SetAttribute("Enraged", true)
	applySpeed(self)
	self.services.announce(`boss.{self.def.id}.enrage`, nil)
	if self.script.onEnrage then
		self.script.onEnrage(self)
	end
end

-- The attack a shielded boss keeps casting (BossTuning.extra shield).
local function castShield(self: Boss, spec: any)
	-- S159: the shield cast as a dodgeable pattern when it has one
	if
		not spec.pattern
		or not castPattern(
			self,
			spec.pattern,
			spec.damage,
			targetPlayersFor(self, "random", 1),
			spec.windup,
			spec.pattern,
			nil,
			nil
		)
	then
		cast(self, extraAttack(spec), true)
	end
end

-- The kiting punisher (BossTuning.extra far).
local function castFar(self: Boss, spec: any, now: number)
	local attack = extraAttack(spec)
	self.nextFar = now + attack.cooldown
	self.nextGlobal = now + attack.windup + BossTuning.globalGap
	-- S159: the kiting punisher as a dodgeable pattern at the farthest fighter
	if spec.pattern then
		hold(self, attack.windup)
		if castPattern(self, spec.pattern, spec.damage, farthest(self), attack.windup, spec.pattern, nil, nil) then
			return
		end
	end
	cast(self, attack)
end

-- One tick (DungeonService calls it ~10x per second).
function Boss.Step(self: Boss, now: number)
	local monster = self.monster
	if not monster:IsAlive() then
		-- S134: a dead boss blasts no mark and finishes no spell
		self:ClearMechanics()
		return
	end
	if now < self.hushUntil then
		return
	end
	-- Phase by HP
	local phase = BossScaling.phaseFor(self:HpFraction(), self.def.phases)
	if phase > self.phase and now >= self.phaseHeldUntil then
		for p = self.phase + 1, phase do
			self:SetPhase(p)
		end
	end
	-- Shield summons
	if #self.shielded > 0 then
		local alive = {}
		for _, summon in self.shielded do
			if summon:IsAlive() then
				table.insert(alive, summon)
			end
		end
		self.shielded = alive
		if #alive == 0 then
			monster.invulnerable = false
			monster.model:SetAttribute("Shielded", nil)
			holdStill(self, false)
			self.services.announce(`boss.{self.def.id}.shieldDown`, nil)
		else
			-- A stun could have released it; keep it in place.
			holdStill(self, true)
		end
	end
	-- Repeating summons
	for _, summon in self.def.summons do
		local due = self.nextSummon[summon.phase]
		if summon.every and self.phase == summon.phase and due and now >= due then
			self.nextSummon[summon.phase] = now + summon.every
			spawnSummons(self, summon)
		end
	end
	-- Enrage
	if not self.enraged and now - self.startedAt >= self.def.enrageAfter then
		enrage(self)
	end
	-- owner 2026-12-09: small party, fury, standing still (dungeon bosses only)
	stepSmallParty(self)
	stepFury(self, now)
	stepStill(self, now)
	local busy = self.script.onTick ~= nil and self.script.onTick(self, now) == true
	stepMechanics(self, now)
	stepLingers(self, now) -- lochy-R01
	if busy then
		return
	end
	local extra = (BossTuning.extra :: any)[self.def.id]
	-- Behind the helpers' shield: no schedule, but the shield attack keeps coming (FIX 2026-10-15).
	if #self.shielded > 0 then
		if extra and extra.shield and now >= self.nextShieldCast then
			if self.nextShieldCast == 0 then
				self.nextShieldCast = now + 2 -- a breath after the shield goes up
			else
				self.nextShieldCast = now + extra.shield.every
				castShield(self, extra.shield)
			end
		end
		return
	end
	self.nextShieldCast = 0
	-- Kiting: nobody next to the boss for a while = the ranged attack first (FIX 2026-10-15).
	if extra and extra.far then
		if nobodyNear(self) then
			self.farSince = self.farSince or now
		else
			self.farSince = nil
		end
	end
	-- Attacks (only while chasing and not already casting)
	if monster.state ~= "chase" or now < self.nextGlobal then
		return
	end
	local since = self.farSince
	if
		extra
		and extra.far
		and since
		and now - since >= BossTuning.farAfter
		and now >= self.nextFar
		and self.phase >= (self.def.farFrom or 1) -- lochy-R01: the school holds it back
	then
		teach(self, "far")
		castFar(self, extra.far, now)
		return
	end
	-- S159: an ambient pattern of the phase that is due goes first (it shares the global gap)
	if stepAmbient(self, now) then
		return
	end
	-- S87 (balance plan D3, G11): the most overdue attack relative to its cooldown (Logic/BossSchedule, also the model).
	local attack =
		BossSchedule.pick(BossSchedule.ready(self.def.attacks, self.phase, now, self.nextAttack), now, self.nextAttack)
	if attack then
		self.nextAttack[attack.id] = now + attack.cooldown -- same effective cooldown as BossSchedule
		self.nextGlobal = now + attack.windup + BossTuning.globalGap
		teach(self, attack.id) -- lochy-R01
		cast(self, attack)
	end
end

-- Admin (/boss cast) ---------------------------------------------------------------------------------------------------

local ADMIN_WAIT = 8 -- seconds a forced cast waits for the running one
local ADMIN_QUIET = 3 -- seconds the schedule stays quiet after it (over the usual gap)

-- What AdminCast takes for this boss (Logic/BossCasts), living or not.
function Boss.CastList(def: Bosses.BossDef): { BossCasts.Entry }
	local events = {}
	for id in (scriptOf(def).events or {}) :: { [string]: any } do
		table.insert(events, id)
	end
	table.sort(events)
	return BossCasts.list(def, events)
end

-- Makes the living boss do one entry of CastList now, in any phase, through the fight's own path; the schedule then
-- waits for it. Yields (at most ADMIN_WAIT) while another cast runs. Returns ok or the reply's text key.
function Boss.AdminCast(self: Boss, entry: BossCasts.Entry): (boolean, string?)
	local monster = self.monster
	local kind = entry.kind
	if kind == "phase" then
		if entry.n == self.phase then
			return false, "admin.boss.notNow"
		end
		self:ForcePhase(entry.n :: number)
		return true, nil
	elseif kind == "enrage" then
		if self.enraged then
			return false, "admin.boss.notNow"
		end
		enrage(self)
		return true, nil
	elseif kind == "unshield" then
		-- the helpers are taken away, Step drops the shield
		if #self.shielded == 0 then
			return false, "admin.boss.notNow"
		end
		for _, helper in self.shielded do
			self.services.despawn(helper)
		end
		return true, nil
	end
	local giveUp = os.clock() + ADMIN_WAIT
	while
		monster:IsAlive()
		and (
			self.channel ~= nil
			or monster.model:GetAttribute("Staggered") == true
			or (monster.state == "cast" and monster.castEnd ~= math.huge and os.clock() < monster.castEnd)
		)
	do
		if os.clock() >= giveUp then
			return false, "admin.boss.busy"
		end
		self.nextGlobal = math.max(self.nextGlobal, os.clock() + 0.5)
		task.wait(0.1)
	end
	if not monster:IsAlive() then
		return false, "admin.boss.notAlive"
	end
	local fighters = self.services.fighters()
	if #fighters == 0 then
		return false, "admin.boss.nobody"
	end
	local now = os.clock()
	-- behind the shield or in flight the boss is held for good: it casts without letting go
	local held = monster.state == "cast" and monster.castEnd == math.huge
	local busyFor = 0
	if kind == "event" then
		local event = (scriptOf(self.def).events or {})[entry.id]
		if not event or not event(self, now) then
			return false, "admin.boss.notNow"
		end
		return true, nil
	elseif kind == "attack" then
		for _, attack in self.def.attacks do
			if attack.id == entry.id then
				if held and attack.channel then
					return false, "admin.boss.notNow"
				end
				busyFor = if attack.channel then attack.channel.seconds else attack.windup
				self.nextAttack[attack.id] = now + attack.cooldown
				cast(self, attack, held)
			end
		end
	elseif kind == "ambient" then
		castAmbient(self, tuningOf(self).ambient[entry.n], now)
	elseif kind == "fury" then
		furyPulse(self, now)
	elseif kind == "stillQuake" then
		local p = self.services.position(fighters[1])
		if p then
			stillQuake(self, p)
			busyFor = Bosses.STILL.windup
		end
	else
		local extra = (BossTuning.extra :: any)[self.def.id]
		if kind == "far" then
			castFar(self, extra.far, now)
		else
			castShield(self, extra.shield)
			busyFor = extra.shield.windup
		end
	end
	if held then
		monster.state = "cast"
		monster.castEnd = math.huge
	end
	self.nextGlobal = math.max(self.nextGlobal, now + busyFor + BossTuning.globalGap) + ADMIN_QUIET
	if #self.shielded > 0 then
		self.nextShieldCast = math.max(self.nextShieldCast, self.nextGlobal)
	end
	return true, nil
end

-- Audit lochy 2026-12-15: a fighter asks for the finisher (the script checks that one is up).
function Boss.Finisher(self: Boss, player: Player)
	if self.script.onFinisher and self.monster:IsAlive() then
		self.script.onFinisher(self, player)
	end
end

-- Audit lochy 2026-12-15: the counts of the fight for the mastery feats (Logic/BossFeats.Stats).
function Boss.FeatStats(self: Boss): BossFeats.Stats
	local extra: { [string]: number } = if self.script.stats then self.script.stats(self) else {}
	return {
		seconds = os.clock() - self.startedAt,
		phase = self.phase,
		channels = self.channels,
		broken = self.broken,
		frozen = extra.frozen,
		burns = extra.burns,
	}
end

-- A scripted hazard (the lava, the storm) hits exactly `player`: the script has already decided who stands in it. It is no
-- area (bossy.walka): two fighters side by side took each other's blow too, and a runner over 16.7 studs/s was spared by
-- the ping grace of the telegraphs (Combat.areaGrace).
function Boss.Hazard(self: Boss, ability: any, player: Player, area: CFrame)
	self.services.resolve(self.monster, ability, area, { all = true, fighters = { player } })
end

-- Removes the boss and every summon (reset or cleanup after the kill).
-- Audit lochy 2026-12-15: removes the script's arena objects once (the lava, the runes; also after a win, when the
-- boss itself stays for its death).
function Boss.EndScript(self: Boss)
	if self.script.onDestroy and not (self :: any).scriptEnded then
		(self :: any).scriptEnded = true
		self.script.onDestroy(self)
	end
end

function Boss.Destroy(self: Boss)
	self:EndScript()
	self:ClearMechanics()
	for _, summon in self.summons do
		if summon:IsAlive() then
			self.services.despawn(summon)
		end
	end
	self.summons = {}
	if self.monster:IsAlive() then
		self.services.despawn(self.monster)
	end
end

-- Living summons (cleared after a win).
function Boss.Summons(self: Boss): { any }
	return self.summons
end

return Boss
