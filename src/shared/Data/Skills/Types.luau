--!strict
-- Skill definition shape (DESIGN §14). Values that grow with the rank are { rank 1, max rank } pairs,
-- interpolated linearly by Logic/Skills.valueAt (DESIGN: "mnożnik = baza + przyrost·(poziom−1)").

-- { valueAtLevel1, valueAtMaxLevel } or a constant.
export type Scaled = { number } | number

-- A number, or the name of a `values` field read at the skill's rank (like SkillEffect.value). Path nodes reach a
-- behaviour's number through it: the node adds to `values.<field>` and the behaviour names the field (S71, S73).
export type ValueRef = number | string

export type SkillType =
	"target" -- single enemy hit
	| "projectile" -- single enemy hit after travel time
	| "cone" -- enemies in a cone in front
	| "circleSelf" -- enemies around the caster
	| "circleTarget" -- enemies around a point / the target
	| "line" -- enemies in a line in front
	| "chain" -- jumps between enemies
	| "charge" -- dash to the target, then hit
	| "blink" -- teleport
	| "buff" -- effect on the caster
	| "debuff" -- effect on an enemy
	| "heal" -- heal an ally / self
	| "hot" -- heal over time
	| "shield" -- absorb shield on an ally / self
	| "channel" -- stand still for a while, then restore
	| "trap" -- object on the ground that triggers
	| "resurrect" -- revive a dead ally
	| "groupBuff" -- effect on allies around
	| "groupHeal" -- heal allies around
	| "healZone" -- S70 (ROZWOJ 9.3): a healing field at a point (Sanctuary), on the S69 ctx.healZone loop
	| "guard" -- leap to an ally and intercept the monster blows aimed at them; no ally: a self variant (ROZWOJ 10.3)
	| "shout" -- around the caster: effects on allies within `radius`, on enemies within `hitRadius`, optional damage
	| "banner" -- an object planted on the ground; every second its circle gives the skill's effects (ROZWOJ 10.5)
	-- S77: a companion (the Falcon): a damage loop every `interval` for `duration` on the server, drawn by clients;
	-- not a character
	| "companion"
	-- S80 (ROZWOJ 12.5, 14.4): a channelled ray on one enemy: damage ticks every `interval` for `duration`, each tick
	-- growing by values.growth % and draining values.drain % of max mana (Logic/Channel kind "beam")
	| "beam"
	-- drzewka 2.0 Mag (Runist): a rune on the ground at a point (RuneService); `cage` = Seal Cage (enemies stay inside)
	| "rune"
	| "passive" -- permanent stat bonus / proc

export type TargetMode = "enemy" | "ally" | "self" | "point" | "deadAlly" | "none"

export type EffectKind =
	"stun"
	| "root"
	| "slow"
	| "freeze"
	| "bleed"
	| "poison"
	| "armorBreak"
	| "taunt"
	| "invuln"
	| "damageReduction"
	| "shield"
	| "statBuff"
	| "vulnerability"
	| "hot"
	| "camouflage"
	| "nextShot"
	| "guaranteedCrit"
	| "manaShield"
	| "respawnShield" -- S22: after a respawn; no damage, ignored by monsters, no PvP; ends on any attack
	| "burn"
	| "intercept" -- S61: value = share % of monster blows the source (guard) takes; no category
	| "misfortune" -- S61: value = % the bearer misses regular attacks; category enemyMiss
	| "attackSlow" -- S63: value = % slower attacks (slow stays movement); category enemyAttackSlow
	| "weaken" -- S63: value = % less damage the bearer deals; category enemyDamageDown
	| "guardianAngel" -- S70: a lethal hit from a monster leaves 1 HP and heals value % max HP, once
	-- S72 (ROZWOJ 10.4): own; Fury does not decay and grows by HOOK_RULES.carnage.furyGain, killing blows reset
	-- HOOK_RULES.carnage.resets (Data/Paths)
	| "carnage"
	-- S77 (ROZWOJ 11.3): Draw a Bead; stats { critChance, critDmg } add to the crit of the source's hits on the bearer
	-- only (CombatService.DealDamage, Logic/Damage.critChance); no category
	| "sighted"
	| "arcaneCharge" -- S80: Arcane Charges of the arcanist, stacks 0..4 (Data/Skills ARCANE_CHARGES)
	| "empowered" -- S80: Empowering Invocation, value = damage %, stacks = uses left
	-- S140 (Ember Shield): own; while it lasts a melee blow on the bearer burns the attacker (value = % of the bearer's
	-- magic attack over Data/Skills.BURN.duration, at most once per EMBER.gap s per attacker; CombatService)
	| "emberShield"
	-- S141 (Logic/Chill): the caster's chill counter on an enemy (stacks; Winter's Grip freezes at CHILL.threshold)
	| "chill"
	-- Warrior tree A (Duel, WarriorService): the source's challenged enemy; value = % more damage both ways between them
	| "challenged"
	-- S141: Deep Chill, the freeze of bosses and Elite II: value = % more damage from the source only (CombatService)
	| "deepChill"
	-- S141 (Ice Barrier): own; while it lasts a monster's melee blow on the bearer slows it by value % (CombatService)
	| "iceBarrier"
	-- S142 (Storm Armor, Logic/Shock): own; while it lasts a monster's melee blow on the bearer is struck back for
	-- value % of the bearer's magic attack in lightning (at most once per Data/Skills.SHOCK.armorGap s per attacker)
	| "stormArmor"
	-- Hunter A (Data/HunterRules): own counters with stacks, drawn by Hud/HunterMeter. Focus: charges of the Marksman's
	-- standing shot (HunterRules.Focus); Momentum: stacks of the Skirmisher's moving shot (HunterRules.Momentum)
	| "focus"
	| "momentum"
	-- Hunter A: Trophy Seal, an Elite kill's seal (works by itself, spends nothing): value = % damage on monsters
	-- (HunterRules.Trophies.seal*); Headhunter: value = % damage on monsters, stacks (headhunter*). TrophyService
	| "trophySeal"
	| "headhunter"
	-- Kapłan A (pakiet C, Logic/Hammer): own; the Slayer's Embers, stacks up to the emberStacks hook (Data/Skills.HAMMER)
	| "embers"
	-- Kapłan A (pakiet J, Logic/Hex): Doom on an enemy with full Misfortune stacks; value = % crit chance for every
	-- attacker's hits on the bearer (x Combat.pvp.misfortune on a player)
	| "exposedCrit"

export type SkillEffect = {
	kind: EffectKind,
	duration: Scaled,
	-- Value field name in `values` (or a constant): slow %, DoT % of attack, armor break %, ...
	value: (string | number)?,
	-- Stat modifiers for "statBuff": stat id -> value field name; `pct` = % multiplier instead of flat.
	stats: { [string]: string }?,
	pct: boolean?,
	target: ("enemy" | "self" | "allies")?, -- default: enemy for damage skills, self for buffs
	-- S53: Data/BuffCategories id (Logic/EffectStack: strongest per category, own entries add up); "own" for every
	-- effect on the caster. No category: crowd control, taunt, invulnerability, shields, heal and damage over time.
	category: string?,
	-- S70: a die face of a roll skill ("blade" | "wind" | "spring"); applied only by the roll (ctx.rollDice)
	face: string?,
	-- S70: bosses and Elite II ignore it (StatusEffectService ApplyOptions.notBoss, S63)
	notBoss: boolean?,
	-- "hot": heals hpPct % of the target's max HP per second (ROZWOJ 7.5, 14.2)
	hpPct: ValueRef?,
	-- S141: every new application on a running entry adds a stack up to this many (value x stacks; a growing slow)
	maxStacks: number?,
	-- S144 (Logic/Snare): a root on a boss or an Elite II (StatusEffectService.IsBossLike) is a slow of this value %
	-- (category enemySlow) for the same time instead (Pinning Shot, Net Shot)
	bossSlow: ValueRef?,
}

-- Breakpoint (S28, ROZWOJ 2.7): what changes when the skill reaches rank 5 / 10 — numbers (`add` to radius, angle,
-- range, length, width, hits, jumps, duration, effectDuration (every effect list), <kind>Duration (only `effects` of
-- that kind, S75); `mul` cooldown, cost, delay; `values` added to the
-- skill's values) and behaviours the server applies (Skills/Context, Types/*):
--   pull = radius | true     enemies within the radius are pulled at the start: circleSelf / shout to the caster,
--                            circleTarget and trap to the point (S76); true = the skill's radius; overrides skill.pull
--   knockback = studs        hit enemies are pushed away (bosses immune, players half)
--   castMove = %             the caster may move at this % speed while the motion plays (client)
--   stunNear = { radius, duration }  enemies near the target are stunned too
--   bleedStacks = n          the skill's bleed stacks up to n times
--   lingering = { pct, duration, radius?, kind, slow? }  the area keeps hurting (pct of the hit per second); kind
--                            "element": the weapon element's ground (burn / frost / spark), stronger with the
--                            elementRider hook (Elemental Might and Elements in the Veins) (S79)
--   echo = { delay, pct }    the area hits again after `delay` seconds for pct (S134g: cone too, Volley's item effect)
--   pierce = pct             a projectile also hits the next enemy behind the target
--   execute = hp%            guaranteed crit on a target below hp%
--   trap = { radius, duration, slow }  leaves a slowing trap where the caster stood
--   split = { count, pct, radius }     the impact splits into small blasts around
--   stunLast = seconds       the last wave / jump stuns
--   splash = { radius, pct } a single-target hit also hurts enemies around the target
--   secondTarget = pct       heal / shield / heal-over-time also on the second most wounded ally
--   overhealShield = true    healing above full HP becomes an absorb shield (heal; S134g: groupHeal too)
--   cleanse = true           also removes harmful effects (heal, hot, groupHeal, shield, groupBuff (S69))
--   cleanse = n              Cleric A G1 (Clean Touch): at most n of them, the most time left first; sources add up
--                            and true wins (Logic/HealerTrunk)
--   lifesteal = pct          the caster heals for pct of the damage dealt
--   selfHeal = pct           the caster heals pct of max HP on cast
--   healWounded = pct        S69: the most wounded ally within SkillData.WOUNDED_RADIUS heals pct of the main hit
--   chainHeal = { jumps, pct }  S69: the heal jumps to `jumps` more wounded allies in range, (pct/100)^k of their heal
--   healZone = { duration, pct }  S69: a field at the cast point heals allies inside pct of their heal every second
--   roll = { half = true }       S70: at the end of the channel the caster rolls Roll of the Dice for the party
--                                (one face, half its duration)
--   rollDouble = pct              S70: pct % chance that a die roll gives two different faces
--   steadfast = true              S70: damage does not interrupt the channel
--   rollStreak = { after, mul }   Kaplan A I1 (Streak): `after` equal faces in a row on one ally make the next one
--                                 certain at x mul (server/Skills/Dice keeps the memory per caster and ally)
--   rollPreroll = true            I1 (Coin): the caster's own next face is drawn ahead and shown (skills.dice.next)
--   rollFavorite = weight         I1 (Loaded Dice): the face the caster chose (character.diceFace, remote
--                                 SetDiceFace) has this weight, the others 1
--   rollSureFate = true           I1 (Sure Fate): the skill's roll.worst face is drawn once more (the 2nd draw stands)
--   rollReroll = true             I1 (Die in Hand): each ally may once reroll the face of this roll (remote
--                                 RerollDice) into a different face for the time left
--   cdCharges = n                 I1 (Roll after Roll): the skill has n charges, each back after its cooldown
--                                 (Logic/Roll charges; SkillService; state skills.charges[skillId] = { n, max, at })
--   healDie = { sides, on }       Kaplan A I2 (Lucky Heal, Heal): a die of `sides` faces at each Heal; `on` or more gives
--                                 the healed ally one face of Roll of the Dice for half its time (Logic/PartyLuck)
--   rollExtend = { seconds, max } I2 (Long Streak): each roll while the caster fights lengthens the faces an ally
--                                 already has by `seconds`, at most `max` s per face (StatusEffectService.Extend cap)
--   rollSharedCrit = { pct, every }  I2 (Shared Chance): a crit of an ally (not the caster) holding the caster's face
--                                 gives the caster `pct` % of max mana, at most once per `every` s (Skills/Dice)
--   rollBold = { hp, mul }        I2 (Fortune Favours the Bold): below `hp` % of the caster's max HP the roll's faces
--                                 are `mul` times as strong
--   burst = { radius, pct }       S70: enemies within radius of the healed target take pct % magic attack as light
--   stunSplash = { radius }       S71: a hit on a stunned target (also by the same cast) bursts: enemies within radius
--                                take values.stunSplash % of the skill's damage (Final Verdict)
--   shieldBurst = { radius }      S71: when the shield breaks or expires, allies within radius of its bearer heal
--                                values.shieldBurst % of its starting value, once per shield (Shattering Shield)
--   extraTargets = n              Cleric A Bastion (Twin Shield): a shield also lands on n more allies in range without a
--                                shield, the most wounded first, at full strength (Logic/Bastion.extraTargets)
--   shieldPass = true             Cleric A Bastion (Passing Shield): the unspent rest of an expiring shield moves once to
--                                the most wounded ally without a shield within BASTION.passRadius of its bearer
--   tauntNear = { radius, duration }       guard (S74): enemies near the protected ally are taunted onto the caster
--   shieldPerHit = { hpPct, max, duration } circleSelf: an absorb shield on the caster, hpPct % of its max HP per taunted
--                                           monster (at most `max` monsters), through ctx.shield
--   extendOnKill = { seconds, max }        buff: every kill while it lasts lengthens the skill's effects by `seconds`,
--                                           at most `max` seconds in total (SkillService, StatusEffectService.Extend)
--   behindEffect = SkillEffect             buff: the effect on allies behind the caster at the cast (Paths.inAura "behind")
--   allyHeal = { hpPct }                   buff: allies within allyRadius (caster included) heal hpPct % of their max HP
--   allyShield = { hpPct, duration }       buff: the same allies get a shield of hpPct % of their max HP (guard, S74: the
--                                           protected ally)
--   poisonStacks = n          S76: the skill's poison stacks up to n times (like bleedStacks)
--   critCdr = pct             S76: the first crit of a cast shortens the skill's cooldown by pct % of the full one
--   finisher = { hp?, mul? }  S76: overrides the given fields of the skill's finisher (merged into def.finisher)
--   poisonSpread = n          S76: the death of a monster poisoned by this skill moves the rest of the poison to the n
--                             nearest (adds to the poisonSpread hook, SkillData.POISON_SPREAD_RADIUS)
--   markJump = studs          S76: the death of a monster with this skill's vulnerability moves it, with the time left,
--                             to the nearest enemy within the studs
--   firstWave = pct           S76: the first wave of circleTarget deals pct % more
--   cdrPerTarget = { sec, max }  S79: after the cast each distinct enemy hit takes sec seconds off this skill's
--                             cooldown, at most max enemies (SkillService.ReduceCooldown; Storm's Wrath in S81)
--   channelMove = %           S79: a channel goes on while the caster moves at this % speed (Logic/Channel)
--   grantCharges = n          S80: Arcane Charges granted when the channel completes (Evocation 10B)
--   empower = { pct, uses }   S80: the effect "empowered" (pct % for the next `uses` damaging spells) when the channel
--                             completes (Empowering Invocation, S81)
-- S76 `add` fields: castTime (aim seconds, at least 0), interval, ringRadius; `add.radius` on a debuff: its enemy
-- effects also land on enemies within that radius of the target.
-- Skill fields: furyConsume (target, buff), hitRadius (shout, S74), allyRadius (buff); `add.hitRadius` works like
-- `add.radius`, `add.allyRadius` adds to the default reach (30). Numbers typed ValueRef may name a `values` field.
-- S74 types: guard reads stunNear and tauntNear (around the protected ally), secondTarget (a second wounded ally within
-- 15 studs of the landing point), allyShield and allyEffect (on the protected allies); shout reads cleanse (allies),
-- pull (enemies, before the strike), allyEffect and selfHeal; banner reads allyEffect and effect (enemies in the
-- circle). Effects of a banner's circle last one pulse (Data/Paths AURA.duration) whatever their data says; the
-- banner refreshes them every AURA.tick while it stands.
--   effect / selfEffect / allyEffect = SkillEffect   an extra effect on hit enemies / the caster / allies; these
--                            carry their own category (S53) like the skill's effects. Logic/Skills.effective
--                            collects them from every source into def.effects / def.selfEffects / def.allyEffects
export type Breakpoint = {
	add: { [string]: number }?,
	mul: { [string]: number }?,
	values: { [string]: number }?,
	pull: (number | boolean)?,
	knockback: number?,
	castMove: number?,
	stunNear: { radius: number, duration: number }?,
	bleedStacks: number?,
	lingering: { pct: number, duration: number, radius: number?, kind: string, slow: number? }?,
	echo: { delay: number, pct: number }?,
	pierce: number?,
	execute: number?,
	trap: { radius: number, duration: number, slow: number }?,
	split: { count: number, pct: number, radius: number }?,
	stunLast: number?,
	splash: { radius: number, pct: number }?,
	secondTarget: number?,
	overhealShield: boolean?,
	cleanse: (boolean | number)?,
	lifesteal: number?,
	selfHeal: number?,
	healWounded: number?,
	chainHeal: { jumps: number, pct: number }?,
	healZone: { duration: number, pct: number }?,
	roll: { half: boolean? }?,
	rollDouble: number?,
	steadfast: boolean?,
	rollStreak: { after: number, mul: number }?,
	rollPreroll: boolean?,
	rollFavorite: number?,
	rollSureFate: boolean?,
	rollReroll: boolean?,
	cdCharges: number?,
	healDie: { sides: number, on: number }?, -- Kaplan A I2 (Lucky Heal)
	rollExtend: { seconds: number, max: number }?, -- I2 (Long Streak)
	rollSharedCrit: { pct: number, every: number }?, -- I2 (Shared Chance)
	rollBold: { hp: number, mul: number }?, -- I2 (Fortune Favours the Bold)
	burst: { radius: number, pct: number }?,
	stunSplash: { radius: number }?,
	shieldBurst: { radius: number }?,
	extraTargets: number?, -- Cleric A Bastion (Twin Shield)
	shieldPass: boolean?, -- Cleric A Bastion (Passing Shield)
	tauntNear: { radius: number, duration: number }?,
	shieldPerHit: { hpPct: ValueRef, max: number, duration: number }?,
	extendOnKill: { seconds: number, max: ValueRef }?,
	behindEffect: SkillEffect?,
	allyHeal: { hpPct: ValueRef }?,
	allyShield: { hpPct: ValueRef, duration: number }?,
	poisonStacks: number?,
	critCdr: number?,
	finisher: { hp: number?, mul: number? }?,
	poisonSpread: number?,
	markJump: number?,
	firstWave: number?,
	-- S79: after the cast each distinct enemy hit takes sec seconds off this skill's cooldown, at most max enemies
	-- (SkillService.ReduceCooldown; Storm's Wrath in S81)
	cdrPerTarget: { sec: number, max: number }?,
	-- S79: a channel goes on while the caster moves at this % speed (Logic/Channel)
	channelMove: number?,
	-- S80: Arcane Charges granted when the channel completes (Evocation 10B)
	grantCharges: number?,
	-- S80: the effect "empowered" (pct % for the next `uses` damaging spells) when the channel completes (Empowering
	-- Invocation, S81)
	empower: { pct: number, uses: number }?,
	-- Kapłan A (Z, Logic/Skills.effective): values field -> factor, applied after every addition (a drawback's heal
	-- x0.6 is { healHp = 0.6, healMag = 0.6 }); factors of several sources multiply
	scale: { [string]: number }?,
	-- Kapłan A (Z, Logic/Drawbacks.areaCap): at most this many enemies per area query of the cast (the nearest);
	-- uncappedArea lifts it (also the hook of the same name for every skill)
	maxTargets: number?,
	uncappedArea: boolean?,
	-- Cleric A, the Spring road (package F, Logic/Spring, Data/Skills.SPRING): Heal refreshes the healer's Renew on its
	-- target and copies it to the nearest wounded ally (renewRefresh); Renew on a full-HP ally waits for the first blow
	-- (dormantHot) and hops at its end to a new wounded ally (renewHop); a healing field skill keeps at most zoneLimit
	-- fields of the caster alive and gets that many charges; zoneCap = allies per field tick (the most wounded), lifted
	-- by uncappedZone (also the hook of the same name)
	renewRefresh: boolean?,
	dormantHot: boolean?,
	renewHop: boolean?,
	zoneLimit: number?,
	zoneCap: number?,
	uncappedZone: boolean?,
	-- Kapłan A (pakiet C, Logic/Hammer): the cast first pulls the enemies within its radius + pullReach studs
	-- (Logic/Skills.pullRadius; circleSelf hits after Push.DURATION); followZone = the cast's healing field and lingering
	-- zones move with the caster (Skills/Context.healZone, lingering)
	pullReach: number?,
	followZone: boolean?,
	-- Kapłan A (pakiet B, Logic/Sun, Data/Skills.SUN): pierceMarked = a projectile on an enemy the caster marked
	-- (Logic/Mark) goes on to the next enemy within `reach` studs behind it for `pct` % (Pierce); centerOnTarget = the
	-- reach (studs) of a circle around the caster turned into a circle on the aimed point / target (Flare, Halo); selfRing
	-- = a cone turned into a ring of `radius` around the caster, its enemy effects lasting x `duration` (Blinding Ring);
	-- rampSameTarget = each hit on the same target adds `step` % to the next, at most `max` %, another target starts over
	-- (Scorch); beam = the projectile becomes a held beam growing `growth` % a second up to `max` %, jumping to `jumps`
	-- enemies within `radius` of the target; broken by a stun, push or interrupt it silences the caster `silence` s
	-- (Zenith; Logic/Skills.effective turns the definition into a beam)
	pierceMarked: { pct: number, reach: number }?,
	centerOnTarget: number?,
	selfRing: { radius: number, duration: number }?,
	rampSameTarget: { step: number, max: number }?,
	beam: { growth: number, max: number, jumps: number, radius: number, silence: number }?,
	-- Cleric A (pakiet H, Logic/Frontline): allyLeap = a `target` skill cast on an allied player within `range` leaps
	-- to them and heals pct % of its hit instead of striking; strikeCount = every `every`-th landed cast heals the party
	-- within `radius` hpPct % of max HP. healZone on circleSelf (Consecrate) heals % of max HP without a heal value.
	allyLeap: { range: number, pct: number }?,
	strikeCount: { every: number, hpPct: number, radius: number }?,
	effect: SkillEffect?,
	selfEffect: SkillEffect?,
	allyEffect: SkillEffect?,
}

export type BreakpointOption = "a" | "b"
-- S55 (ROZWOJ 2.7): a breakpoint rank offers option A (today's breakpoint, texts skill.<id>.bp5 / .bp10) and
-- optionally B (class sessions, texts .bp5b / .bp10b). No choice = A.
export type BreakpointPair = { a: Breakpoint, b: Breakpoint? }
export type Breakpoints = { [number]: BreakpointPair } -- ranks 5 and 10

export type SkillDef = {
	id: string,
	class: string,
	order: number, -- position in the class list
	path: string?, -- S57 (ROZWOJ 2.2): the path that gives the skill (a node of kind "skill"); nil = class base
	-- S137 (DESIGN-18 §4, §5): the weapon pool of a base skill ("common" = every pool of the class, else a pool id of
	-- Data/SkillPools/<Class>); path skills have none (they work in every pool). role = the ladder code ("S1".."U",
	-- "C1".."C4"), filled by the class sessions S140-S145.
	pool: string?,
	role: string?,
	unlock: number, -- character level for rank 1
	maxLevel: number, -- explicit in the data: 10 active, 5 passive (ROZWOJ 2.5; 2026-12-07: common C5-C8 passives 10)
	-- 2026-12-07: levels between two ranks (Logic/Skills.rankLevel); nil = the shared RANKS curve
	rankStep: number?,
	type: SkillType,
	target: TargetMode,
	-- S64 (STATY 6): kind of blow for melee / ranged protection; required on every non-passive skill (data.spec)
	delivery: ("melee" | "ranged")?,
	resource: ("mana" | "energy")?,
	cost: Scaled,
	cooldown: Scaled,
	range: number?,
	radius: number?,
	hitRadius: number?, -- enemies' radius of a shout (S74); `radius` is the allies' one (ROZWOJ 14.2)
	-- reach of a buff's party copies (allyEffect, allyHeal, allyShield); default BuffCategories.rules.allyRadius
	allyRadius: number?,
	angle: number?,
	length: number?,
	width: number?,
	delay: number?, -- seconds before the hit lands (meteor)
	hits: number?, -- waves / strikes / projectiles
	interval: number?, -- seconds between hits
	duration: Scaled?, -- buff / channel / area length
	element: ("fire" | "ice" | "lightning" | "poison")?,
	-- Takes the element of the caster's weapon (Mage, S18): fire burns, ice slows, lightning arcs.
	adaptive: boolean?,
	-- Each wave strikes one random enemy in the area instead of all of them (Thunderstorm, S18).
	randomTarget: boolean?,
	damageKind: ("phys" | "magic")?,
	holy: boolean?, -- light damage (Cleric, Divine Wrath)
	-- Kapłan A (Z): at most this many enemies per area query of the cast, the nearest (Logic/Drawbacks.areaCap); nil =
	-- no cap. The breakpoint field of the same name overrides it, uncappedArea (field or hook) lifts it.
	maxTargets: number?,
	-- Cleric A (F, Logic/Spring.zoneCap): at most this many allies per tick of the skill's healing field, the most
	-- wounded; nil = no cap. The breakpoint field of the same name overrides it, uncappedZone (field or hook) lifts it.
	zoneCap: number?,
	furyConsume: string?, -- values field: bonus % per Fury stack; the cast consumes every stack (ROZWOJ 10.4)
	values: { [string]: Scaled },
	effects: { SkillEffect }?,
	-- S70 (ROZWOJ 9.4): effects with face are dice faces; all = every face with one pointed face stronger, and
	-- enemies within enemyRadius get the enemy effects
	-- I1: worst = the face Sure Fate draws once more (rollSureFate)
	roll: { all: boolean?, enemyRadius: number?, worst: string? }?,
	-- S70: damage does not end this channel (Logic/Channel); set by the steadfast breakpoint
	steadfast: boolean?,
	-- S79: the channel goes on while the caster moves (Logic/Channel); set from the channelMove breakpoint
	channelMove: number?,
	-- Kapłan A (pakiet B): a beam that lasts while its key is held (Zenith; Logic/Sun.asBeam); the client sends EndBeam on
	-- the release
	hold: boolean?,
	-- S76 (ROZWOJ 11.3, 14.3): seconds of aiming before the shot (SkillService.startChannel kind "castTime"); nil / 0 =
	-- an ordinary cast
	castTime: number?,
	-- S76 (ROZWOJ 11.4): a trap with `hits` lays its snares in a ring of this radius around the point
	ringRadius: number?,
	-- S76 (ROZWOJ 16.5): circleTarget and trap pull enemies to the point first; a number = pull radius, true = radius
	pull: (number | boolean)?,
	-- S76 (ROZWOJ 11.3): hits on a target below hp % of its life deal x mul (players: Combat.pvp.finisher at most)
	finisher: { hp: number, mul: number }?,
	-- S140 (DESIGN-18 §6.1, Logic/Burn): every main hit adds this many stacks of the caster's burn (fire school);
	-- `add.burnStacks` of a breakpoint raises it
	burnStacks: number?,
	-- S140: hit enemies are pushed this many studs away (Push.knockback; bosses immune, players half), like the
	-- knockback breakpoint (which wins when both are set)
	knockback: number?,
	-- S141 (DESIGN-18 §6.1, Types/Offense.circleTarget): the circle flies this many studs from the caster toward the
	-- aim, wave n centred at travel x n / hits (Frozen Orb)
	travel: number?,
	-- S141: circleTarget applies its enemy effects on every wave, not only the first (growing slows)
	waveEffects: boolean?,
	-- S141: from this wave of circleTarget on, every enemy in the circle freezes once per cast for values.freeze s
	-- (bosses: Deep Chill, Logic/Chill)
	freezeWave: number?,
	-- S142 (Logic/Shock, Lightning Lance): the main hit always crits (forceCrit), without spending a guaranteedCrit
	sureCrit: boolean?,
	-- drzewka 2.0 Mag (Runist, RuneService): a rune skill that is the Seal Cage (enemies cannot leave its circle)
	cage: boolean?,
	-- S142 (Ball Lightning): the last wave of circleTarget knocks the enemies it hits back `knockback` studs (bosses
	-- immune, players half) and stuns them for `stun` s (notBoss)
	finale: { knockback: number, stun: number }?,
	-- S143 (DESIGN-18 §4.2, §6.2): the weapons the skill needs besides its pool (Shield Bash: { offhand = { "shield" } });
	-- the rule of node.weapon (Logic/Paths.skillUsable, "cast.error.needShield" / "cast.error.pathWeapon"); a passive
	-- with one works only while it fits
	weapon: { main: { string }?, offhand: { string }? }?,
	-- S143 (Logic/Fury): Fury stacks each damaging hit of this skill gives (default 1; Brutal Strike 2), with Rage
	furyGain: number?,
	-- S145 (Logic/Faith, Rebuke): a hit of the skill breaks an enemy player's channel, aim or beam (Logic/Channel event
	-- "interrupt"); monsters' casts and a boss's channel (BossMechanics: only damage breaks it) never
	interrupt: boolean?,
	-- Hunter A (HunterRules.Snare): "cluster" = the skill picks its own point under the nearest group of enemies
	-- (Logic/HunterSnare.clusterPoint, Logic/SkillAim auto mode); nil = aimed as its target mode says
	autoAim: "cluster"?,
	-- Hunter A (HunterRules.Falcon): the cast needs the caster's falcon (the permanent one or the Bow's Falcon); without
	-- one "cast.error.noFalcon"
	needsFalcon: boolean?,
	-- filled only by Logic/Skills.effective from breakpoints and node mods (ROZWOJ 2.7)
	selfEffects: { SkillEffect }?,
	allyEffects: { SkillEffect }?,
	-- Passive stat modifiers: stat id -> value field; `pct` stats multiply.
	passive: { flat: { [string]: string }?, pct: { [string]: string }?, hooks: { [string]: string }? }?,
	breakpoints: Breakpoints?, -- S55: { [5] = { a, b? }, [10] = { a, b? } }
	glyph: string,
	vfx: string,
	nameKey: string,
	descKey: string,
}

return nil
