--!strict
-- Every skill (Data/Skills/<Class>), by id and by class.

local Cleric = require("@self/Cleric")
local Hunter = require("@self/Hunter")
local Mage = require("@self/Mage")
local Types = require("@self/Types")
local Warrior = require("@self/Warrior")

export type SkillDef = Types.SkillDef
export type Scaled = Types.Scaled
export type ValueRef = Types.ValueRef
export type SkillEffect = Types.SkillEffect
export type Breakpoint = Types.Breakpoint
export type Breakpoints = Types.Breakpoints
export type BreakpointPair = Types.BreakpointPair
export type BreakpointOption = Types.BreakpointOption

local byClass: { [string]: { SkillDef } } = {
	Warrior = Warrior,
	Hunter = Hunter,
	Mage = Mage,
	Cleric = Cleric,
}

local byId: { [string]: SkillDef } = {}
for _, list in byClass do
	for _, def in list do
		assert(byId[def.id] == nil, `Skills: duplicate id {def.id}`)
		byId[def.id] = def
	end
end

return table.freeze({
	byId = byId,
	byClass = byClass,
	get = function(id: string): SkillDef?
		return byId[id]
	end,
	HOTBAR_SLOTS = 10, -- S137: 8 slots per weapon pool (was 10); S156 (owner 2026-10-20): 10 again, keys 1-9 and 0
	-- S156: the balance model (tests/SkillModel) still casts the first 8 actives of a build's bar priority, as tuned in
	-- S146-S147; the two extra slots are room for situational skills, not a longer rotation
	MODEL_BAR = 8,
	-- S55 (ROZWOJ 2.5): the rank curve. S137 (DESIGN-18 §3.1): it is the LIMIT of a bought rank, no longer the rank:
	-- rank r of a skill unlocked at U may be bought from U + round((r - 1) * span / (maxLevel - 1)),
	-- span = min(9 * step, capLevel - U): every skill may be maxed by capLevel.
	RANKS = table.freeze({ step = 4, capLevel = 95 }),
	GCD = 0.5, -- global cooldown (DESIGN §14.1)
	-- S80 (ROZWOJ 12.5): Arcane Charges. Every damaging spell but the consumer adds one (up to `max`, for `duration`
	-- seconds, lost out of combat and on death); each charge gives +`damage` % to spells other than the consumer and
	-- +`cost` % to the cost of every damaging spell. Charges exist only for a caster who may use `consumer`
	-- (Logic/Paths.skillUsable: the node bought and the arcanist's weapon). Not exported to the wiki.
	ARCANE_CHARGES = table.freeze({ max = 4, duration = 15, damage = 1, cost = 8, consumer = "arcaneDischarge" }), -- S90: damage 2 -> 1, cost 15 -> 4.3; drzewka 2.0: 4.3 -> 8
	-- S80: Empowering Invocation lasts this long; its value and uses come from the channel's `empower`.
	EMPOWERED = table.freeze({ duration = 15 }),
	AREA_MIN_HITS = 2, -- S79 (ROZWOJ 12.3): area bonuses need this many enemies hit; secondary hits always count
	AREA_LINGER_SECONDS = 3, -- S79: the areaLingering zone (Elemental Trail) lasts this long
	RESONANCE_MANA = 75, -- S79: resonance works while mana before the cast is at least this % of the pool
	VORTEX_SKILL = "elementalVortex", -- S79: casts of this skill apply vortexGuard (the skill comes in S80)
	WOUNDED_RADIUS = 30, -- S69: healWounded looks for the most wounded ally within this radius of the caster
	GUARD_SECOND_RADIUS = 15, -- S74 (ROZWOJ 10.3): guard 10A covers the second most wounded ally this near the landing
	-- S71 (ROZWOJ 9.3, 9.4): lowHpHealBonus works on a target below LOW_HP_HEAL % health; a critical heal or shield
	-- (healCrit) is x HEAL_CRIT_MUL.
	LOW_HP_HEAL = 35,
	HEAL_CRIT_MUL = 1.5,
	-- Cleric A, the Healer's trunk (package G1, Logic/HealerTrunk; the hooks come from the nodes): Soothing Hand
	-- (reliefHeal = reduction %) gives a target healed below reliefBelow % of max HP a damage reduction for
	-- reliefDuration s (skillId reliefKey; the party frames of its bearer pulse below reliefBelow %); Calm Breath
	-- (idleRegen = extra mana regeneration %) works after idleSeconds s without a cast or a channel.
	HEALER = table.freeze({ reliefBelow = 35, reliefDuration = 3, reliefKey = "healerRelief", idleSeconds = 3 }),
	-- Cleric A, the Healer's and Fortune's crown (package G2, Logic/HealerCrown; the hooks come from the nodes):
	-- resetOnce (= chance %, Second Breath 100, Second Chance 33) skips the cooldown of resetSkill once per fight;
	-- nextHealBoost (= extra heal %) makes the next boostSkill every boostEvery s ignore its cooldown and cast time;
	-- freeOpen (= seconds) makes the skills of freeTypes cost no mana in the first seconds of a fight; selfShare
	-- (= %) returns that share of a heal on another player to the healer.
	HEALER_CROWN = table.freeze({
		resetSkill = "resurrection",
		boostSkill = "heal",
		boostEvery = 60,
		freeTypes = table.freeze({ heal = true, hot = true, groupHeal = true, healZone = true }),
	}),
	-- S65 (DESIGN §14.4): weapon-element effect of adaptive skills (server/Skills/Elements): fire burns burnPct % of
	-- the hit over burnDuration s, ice slows slowPct % for slowDuration s, lightning arcs within arcRadius for arcPct %.
	ADAPTIVE = table.freeze({
		burnPct = 15,
		burnDuration = 4,
		slowPct = 25,
		slowDuration = 2,
		arcPct = 40,
		arcRadius = 10,
		-- S79: skill burns pay the full burnPct over the real ticks (Traits.dotTick), like the Mage model
		exactTicks = true,
	}),
	-- S140 (DESIGN-18 §6.1): the fire school's burn (Logic/Burn). Every fire burn of a player on a target is ONE entry
	-- (StatusEffectService key skillId KEY): a fire skill's hit adds `burnStacks` stacks worth pct % of the hit over
	-- duration s each (Traits.dotTick, accumulate: every hit is paid in full), the adaptive weapon burn adds one with
	-- ADAPTIVE's numbers; at most maxStacks stacks (+ the burnStacks hook of Kindling). Stacks feed Kindling's
	-- burnBonus, Combustion (detonate) and Immolate (vsBurning); stunAt stacks make Combustion stun (no bosses).
	BURN = table.freeze({ key = "burn", pct = 30, duration = 4, maxStacks = 1, stunAt = 3 }),
	-- S140: Ember Shield's retaliation: a melee blow on the bearer burns the attacker at most once per `gap` s.
	EMBER = table.freeze({ gap = 1 }),
	-- S140: Phoenix Heart's fire blast reaches this far (its rest, invulnerability and blast are the passive's values).
	PHOENIX = table.freeze({ radius = 8 }),
	-- Cleric A (Slayer, pakiet M, Logic/Mark): the Slayer's mark. A skill hit with the `mark` hook (vulnerability %, only
	-- for its owner) on an enemy without a mark marks it for `duration` s (one mark per enemy, effect skillId `key`).
	-- The bearer's death pays the owner (markMana, lastMark, markTorch hooks); lastMark's blast reaches `blastRadius`,
	-- markTorch heals party members within `torchRadius`; Execution (markExecute) moves the mark on death to the nearest
	-- unmarked enemy within `jumpRadius` studs.
	MARK = table.freeze({ key = "slayerMark", duration = 8, blastRadius = 6, torchRadius = 10, jumpRadius = 12 }),
	-- Cleric A (Slayer, Hammer road, pakiet C, Logic/Hammer). stunSpread hook (% of the duration): a player's stun on an
	-- enemy also stuns the other enemies within `spreadRadius` (never bosses, the copies never spread again; effect
	-- skillId `spreadKey`). emberStacks hook (the most stacks): every enemy an area skill of the player hits (once per
	-- cast) adds a stack of Embers (own effect skillId `emberKey`, `emberDuration` s); at the most stacks the cast of
	-- `emberSkill` spends them: no cost and its radius x `emberRadiusMul`. cdrEveryN hook (N): every N-th enemy an area
	-- skill hits in one cast takes `cdrSec` s off every running cooldown, at most `cdrMax` times per cast.
	HAMMER = table.freeze({
		spreadRadius = 6,
		spreadKey = "stunSpread",
		emberKey = "slayerEmbers",
		emberDuration = 10,
		emberSkill = "holyNova",
		emberRadiusMul = 2,
		cdrSec = 0.5,
		cdrMax = 3,
	}),
	-- Cleric A (Slayer, Sun road, pakiet B, Logic/Sun). The node numbers are breakpoint fields of modify nodes
	-- (pierceMarked, centerOnTarget, selfRing, rampSameTarget, beam); these are the shared rules around them:
	-- pierceWidth = the half width (studs) of the line behind a pierced marked target; rampWindow = seconds without a hit
	-- on the same target before Scorch's ramp starts over; a Zenith beam (lightRay held as a beam) ticks every
	-- beamInterval s for at most beamDuration s, each tick dealing beamTick x the skill's dmg (x the growth), draining
	-- beamDrain % of max mana (Logic/Skills.drain), each jump beamJumpPct % of the tick; a beam let go before its first
	-- tick still lands it (beamMinHold = one tick).
	SUN = table.freeze({
		pierceWidth = 3,
		rampWindow = 8,
		beamInterval = 0.5,
		beamDuration = 6,
		beamTick = 0.25,
		beamDrain = 0.6,
		beamJumpPct = 50,
	}),
	-- Cleric A (Fortune, Enemy's Misfortune road, pakiet J, Logic/Hex). misfortuneOnSkill hook (% per stack): the first
	-- hit of each skill cast on an enemy adds a stack of Misfortune (misfortune, skillId `key`, `duration` s, at most
	-- `maxStacks`; on bosses and Elite II x `bossMul` unless cursedChance). blackCat: an enemy with the player's stacks
	-- misses -> one stack jumps to the nearest other enemy within `catRadius` studs. illOmen: a stack that fills the
	-- stacks trips the enemy (stun `omenStun` s, a player's channel broken; bosses: their wound-up blow broken only)
	-- and takes the player's stacks, at most once per `omenGap` s per enemy. exposedCrit hook (% crit): full stacks put
	-- Doom (skillId `doomKey`, `duration` s) on the enemy: +% crit chance for every attacker. cursedChance: every
	-- `cursedTick` s enemies in combat within `cursedRadius` studs hold full stacks for `cursedHold` s.
	HEX = table.freeze({
		key = "hexMisfortune",
		doomKey = "hexDoom",
		duration = 6,
		maxStacks = 3,
		bossMul = 0.5,
		catRadius = 8,
		omenStun = 0.5,
		omenGap = 6,
		cursedRadius = 30,
		cursedTick = 1,
		cursedHold = 2,
	}),
	-- Cleric A (Healer, Frontline road, pakiet H, Logic/Frontline). hpCost hook (HP per mana point, Sacrifice): a cast
	-- the caster's mana cannot pay costs cost x hook HP instead, never taking HP below `hpFloor` % of max HP. The
	-- allyLeap breakpoint ({ range, pct }) lands `leapGap` studs before the ally. damageHealsParty hook (%, Poured
	-- Light): that share of every hit the player deals heals the wounded allies within `partyRadius` (the caster never),
	-- split evenly between them.
	FRONTLINE = table.freeze({ hpFloor = 10, leapGap = 2, partyRadius = 15 }),
	-- S141 (DESIGN-18 §6.1): the ice school's chill (Logic/Chill). With Winter's Grip (hook chillFreeze = the freeze's
	-- seconds) every main ice hit of the player on a slowed, not frozen enemy adds a stack to the player's chill counter
	-- on it (one entry per target, StatusEffectService skillId `key`, refreshed for `counter` s); at `threshold` stacks
	-- the counter is spent on a freeze. Bosses and Elite II (StatusEffectService.IsBossLike) never freeze: every freeze
	-- of a player's ice gives them Deep Chill instead (skillId `deepKey`): +deepPct % damage from that player (the
	-- deepChill hook of Winter's Grip when higher) for deepDuration s. Ice Barrier: a melee blow of a monster on the
	-- bearer slows it by the effect's value % for barrierSlow s, at most once per barrierGap s per attacker.
	CHILL = table.freeze({
		key = "chill",
		deepKey = "deepChill",
		threshold = 4,
		counter = 5,
		deepPct = 10,
		deepDuration = 6,
		barrierSlow = 2,
		barrierGap = 1,
	}),
	-- S142 (DESIGN-18 §6.1): the lightning school (Logic/Shock). Conductor's jump looks for the nearest other enemy within
	-- conductRadius studs of the struck target; Storm Armor strikes a melee attacker back at most once per armorGap s.
	SHOCK = table.freeze({ conductRadius = 10, armorGap = 1 }),
	-- S143 (DESIGN-18 §6.2): the shield school (Logic/Block). Vindicate counts the Warrior's blocks of the last `window`
	-- seconds, at most `max` of them (values.perBlock % each).
	BLOCK = table.freeze({ window = 6, max = 3 }),
	-- S144 (DESIGN-18 §6.3): the crossbow school (Logic/Crossbow). With Toxic Tips every main hit of a skill of the
	-- `pool` pool adds one stack of the caster's tip poison (one entry per target, skillId tipKey) worth the toxicTips
	-- hook % of the attack over tipDuration s, at most tipStacks stacks, at most once per tipGap s per target.
	CROSSBOW = table.freeze({ pool = "crossbow", tipKey = "toxicTips", tipGap = 1, tipDuration = 6, tipStacks = 5 }),
	-- S145 (DESIGN-18 §6.4): the Cleric's schools (Logic/Faith). Zeal (hook `zeal`, s) shortens the running cooldowns of
	-- the `hammer` pool's skills after an offensive cast of one of them; Guiding Light (hook `guidingLight`, %) leaves a
	-- ward (shield, skillId wardKey) of that share of the HP a heal skill restored, for wardDuration s, at most wardCap
	-- % of the target's max HP; the Inquisitor's wandering brand (hook `brandJump`, %) lands that share of a brand
	-- skill's burn on the nearest other enemy within brandRadius studs.
	FAITH = table.freeze({
		hammer = "hammer",
		light = "light",
		wardKey = "guidingLight",
		wardDuration = 6,
		wardCap = 20,
		brandRadius = 8,
		brandSkills = table.freeze({ brandOfLight = true } :: { [string]: boolean }),
	}),
	-- drzewka 2.0 Mag, Runist (Logic/Runes, RuneService): runes on the ground. `max` per Mage (Field Lord: its hook),
	-- the service passes every `tick` s, a rune pulses every `pulse` s. Small runes (Spill Rune, Focus Rune) have
	-- `smallRadius`; a Focus Rune gives `focusMana` % max mana a second, a Spill Rune slows `spillSlow` %. Rune Burst
	-- (the fading rune) reaches its radius x the Wybuchowe Runy hook, slows `burstSlowFor` s. The lightning Rune
	-- Circle stuns `circleStun` s; Ward Field shields `wardPct` % max HP for `wardFor` s; Last Breath `breathPct` % for
	-- `breathFor` s; Unbroken Circle's angel lasts `angelFor` s (renewed) and heals `angelHeal` %. Rune Web lines are
	-- `webWidth` studs wide and slow `webSlow` %. Bond Chain jumps within `chainRadius`; Woven Shields alone x `aloneMul`;
	-- Great Shield = `greatPct` % max HP; Shield Retort hits `retortPct` % within `retortRadius`; the transferred Mana
	-- Shield turns `transferPct` % of the Mage's mana into the ally's shield. Cage: bosses slowed `cageBossSlow` %.
	RUNE = table.freeze({
		max = 3,
		tick = 0.25,
		pulse = 1,
		smallRadius = 4,
		focusMana = 2,
		spillSlow = 30,
		burstSlowFor = 3,
		circleStun = 1,
		wardPct = 4,
		wardFor = 4,
		breathPct = 15,
		breathFor = 5,
		angelFor = 2,
		angelHeal = 20,
		webWidth = 1.5,
		webSlow = 30,
		chainRadius = 8,
		aloneMul = 2,
		greatPct = 100,
		retortPct = 40,
		retortRadius = 8,
		transferPct = 30,
		cageBossSlow = 50,
	}),
	-- Cleric A, the Bastion road (package E, Logic/Bastion): the rules around the node values (the hooks wardenSave %,
	-- autoShield % and fortressShield % and the Shield of Faith breakpoint fields extraTargets / shieldPass come from the
	-- nodes). `shields` are the skills whose shields the rules follow; shieldPass gives the unspent rest of an expiring
	-- shield to the most wounded ally within passRadius studs of its bearer (once per cast); Warden's shield lasts
	-- wardenDuration s (skillId wardenKey); Last Ward casts autoSkill on an ally within autoRadius studs below the hook %
	-- of max HP, at most once per autoCooldown s per Cleric; Living Fortress shields last fortressFuse s.
	BASTION = table.freeze({
		shields = table.freeze({ shieldOfFaith = true } :: { [string]: boolean }),
		passRadius = 30,
		wardenKey = "bastionWarden",
		wardenDuration = 6,
		autoSkill = "shieldOfFaith",
		autoRadius = 30,
		autoCooldown = 60,
		fortressFuse = 60,
	}),
	-- Cleric A, the Spring road (package F, Logic/Spring): the rules around the node fields (Heal's renewRefresh, Renew's
	-- dormantHot and renewHop, a field skill's zoneLimit, zoneCap and uncappedZone, the hook hotManaBack % per tick).
	-- `hots` are the heals over time the rules follow (Renew); Stream refreshes the healed ally's one and copies it to
	-- the nearest wounded ally within copyRadius studs; Dormant Renew on a full-HP ally waits up to dormantMax s for the
	-- first blow; Eternal Spring's Renew hops at its end to a new ally below hopBelow % HP within hopRadius studs, at
	-- most hopMax times per cast; Dew gives the hook % of max mana per tick of a `manaSkills` heal, at most manaCap %
	-- per second.
	SPRING = table.freeze({
		hots = table.freeze({ renew = true } :: { [string]: boolean }),
		copyRadius = 20,
		dormantMax = 20,
		hopRadius = 30,
		hopBelow = 90,
		hopMax = 4,
		manaSkills = table.freeze({ renew = true, sanctuary = true } :: { [string]: boolean }),
		manaCap = 2,
	}),
	-- S65 (STATY 3): Frostbite, +% damage from you on targets your ice slowed or froze, with any ice weapon;
	-- the fixed hook "frostbite" of a wand (6) or staff (10) replaces it when higher.
	FROSTBITE = 6,
	-- S76 (ROZWOJ 11.4, Trapper): a second trap without ringRadius stands TRAP_SIDE_OFFSET studs to the side (Frost
	-- Trap 10B), trapEnergy pays for at most TRAP_ENERGY_MAX enemies per trap, poisonSpread (Contagion) reaches the
	-- nearest within POISON_SPREAD_RADIUS studs.
	TRAP_SIDE_OFFSET = 4,
	TRAP_ENERGY_MAX = 3,
	POISON_SPREAD_RADIUS = 8,
})
