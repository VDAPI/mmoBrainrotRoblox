--!strict
-- Combat constants (DESIGN §4.5, §15.1, §24). Data only; formulas in Logic/Damage and Logic/MonsterStats.

return table.freeze({
	-- Damage formula: reduction = def / (def + reductionPerLevel x attackerLevel + reductionBase)
	reductionPerLevel = 40,
	reductionBase = 200,
	-- owner 2026-12-11 ("Wzmocnij pancerz"): a player's armour counts x this against hits (Damage.playerArmor); the shown
	-- stat stays, monsters' armour is unchanged. 2.2 gives the owner's target (L100 Warrior ~37 %, Hunter ~22 %) but
	-- breaks 128 asserted survival rows of tests/balance (S32 group HP, Elite II trio, pace): a balance session sets it.
	playerArmorMul = 2.2,
	randomMin = 0.92,
	randomMax = 1.08,
	pvpModifier = 0.6,
	dodgeCap = 30, -- % after subtracting accuracy
	avoidBonus = 10, -- S61: dodge + miss + block <= dodgeCap + avoidBonus (%), Logic/Damage.avoidance
	minDamage = 1,
	-- "Below 30 % HP" threshold of the executioner and last-stand effects (Data/Bonuses hooks).
	lowHpFraction = 0.3,
	-- S54 (ROZWOJ 8): skill damage x base weapon speed / skillSpeedRef (two-handed axe = x1); basic attacks unchanged.
	-- The balance sessions own the value.
	skillSpeedRef = 0.8,

	-- S61 (ROZWOJ 7.6): PvP rules. Control keeps Config.PvpCcMultiplier.
	pvp = table.freeze({
		combatWindow = 10, -- s after the last player hit (dealt or taken) that count as PvP combat
		heal = 0.7, -- heals and heal-over-time ticks on a player in PvP combat
		shield = 0.7, -- absorb shields applied to a player in PvP combat
		misfortune = 0.5, -- the attacker's misfortune in the PvP branch of DealDamage
		missCap = 25, -- Kapłan A (pakiet J): the most % an attacking player misses a player through misfortune
		fortuneBuff = 0.5, -- Fortune's random party buffs (dice and wheel, read from S70)
		-- luck: none in PvP, enforced by Logic/Luck options.pvp (S60); no loot comes from players
		-- S63 (STATY 8):
		dot = 0.6, -- every damage-over-time tick of a player on a player (items and skills), applied once
		armorBreakStacks = 3, -- most armour break stacks from items on a player
		lifesteal = 0.5, -- the attacker's lifesteal stat against players (not a skill's behaviour.lifesteal)
		-- S64 (STATY 8):
		block = 0.5, -- block chance after blockCap: 2.5 % from the shield, at most 12.5 %
		counter = 0.5, -- counter chance after riposteCap: 5 % from the sword, at most 15 %
		frostbite = 0.5, -- S65 (STATY 8): Frostbite bonus vs players: +3 % (6 %), +5 % with the staff (10 %)
		finisher = 1.5, -- S76 (ROZWOJ 11.3): a skill's finisher multiplier on players, at most this
		-- S140: Phoenix Heart saves from a player's lethal blow too; its invulnerability lasts x this then
		phoenix = 0.5,
		-- owner 2026-12-11: a player's armour against players counts x this instead of playerArmorMul (PvP keeps the
		-- old armour weight; Damage.computeDamage)
		armor = 1,
		-- 2026-12-15 pvp_balans (audit pvp_strefy P5): time to kill of a same-level pair 5-18 s at every level (mostly
		-- 6-15; docs/BALANS.md PvP; was 1.3-7.5 s at 100). Hits and ticks of a player on a player x levelMul on top of
		-- pvpModifier / pvp.dot, by the attacker's level: levelMulFrom up to levelFrom, linearly to levelMulTo at
		-- levelTo (a hit x0.75 at 20 -> x0.35 at 100; Damage.pvpModifier).
		levelFrom = 20,
		levelTo = 100,
		levelMulFrom = 1.25,
		levelMulTo = 7 / 12,
		-- the part of one player hit above hitKnee x the target's max HP counts x hitOver (Damage.pvpKnee): the big
		-- hits of the high levels (crits, skills) shrink most, small hits stay; ticks carry the hit's share
		hitKnee = 0.05,
		hitOver = 0.2,
	}),
	-- S64 (STATY 3, 5, 6, 8): defensive and conditional item traits.
	blockCap = 25, -- % block chance from every source (Parry trait, blockChance lines, Block / Shield Master nodes)
	riposteCap = 34, -- % counter chance (Swordplay trait, riposte passive, Retaliation and Requital nodes); unlimited before S64
	executionerCap = 60, -- % bonus below lowHpFraction (Beheading, Executioner node, leg_/myth_executioner); unlimited before S64
	cdrCap = 20, -- % skill cooldown reduction from items (leg_cooldown, myth_cooldown)
	-- S67 (STATY 4, 8): lines with a parameter.
	familyResCap = 30, -- % sum of res_<family> lines from items against one monster family
	classLineCap = 20, -- % each side in PvP: the attacker's vs_<target class> sum, the target's res_<attacker class> sum
	-- S63 (STATY 4, 5): on-hit effects of items.
	onHitChanceCap = 40, -- % total chance of one on-hit effect (trait + line)
	areaProcShare = 1 / 3, -- share of the chance per target of an area skill
	resourceOnHitCap = 1, -- % of max mana / energy per hit from the resourceOnHit line
	resourceOnHitGap = 0.5, -- s between two resourceOnHit refunds
	-- S61: the Guardian's intercept (Logic/Intercept; share caps in Data/BuffCategories).
	interceptRadius = 20, -- studs: default radius of an intercept effect (the guard must stand this close)
	interceptWindow = 1, -- s: window of BuffCategories.caps.interceptPerSecond
	-- S61: red zone registry (CombatService.RedZones).
	redZoneGrace = 0.5, -- s a red zone stays registered after its windup when the cast never resolves
	-- audit lochy R01 (P3, ping): a telegraphed area spares a fighter whose position this many s ahead at its current
	-- pace lies outside it (the step out the server has not seen yet); never for the shared circle (standing in it counts)
	areaGrace = 0.12,

	-- Basic attack ranges in studs (DESIGN §24) and the lag tolerance the server allows on top.
	meleeRange = 7,
	rangedRange = 35,
	rangeTolerance = 4,

	-- Who sees damage numbers / hit effects.
	fxRadius = 80,
	-- bossy.pomysly A6: a boss's telegraphs and great blows reach everybody in its hall (the widest is 118 studs in radius)
	-- kurhan R07: 240 -> 340: the world boss's circle is 330 studs across (Data/WorldBoss r 135 + fighterReach 30) and an
	-- empty golden circle at one edge kills at the other one too
	bossFxRadius = 340,
	-- S159 (owner 2026-10-21, "a blow you can see coming"): a monster's regular blow winds up this long before it lands
	-- (the clients pose the draw, "aw"); the interval between blows stays. A target farther than reach x windReach +
	-- windSlack (flat studs) by then is missed: a lag and teleport guard, NOT a dodge rule. walka-ai P4 (2026-12-15, owner):
	-- a regular blow is avoided by the dodge STAT (as in Margonem); moving avoids only red circles and projectiles.
	-- Ranged blows fly as projectiles after the draw.
	-- S159a: an Elite II's throw at a fleeing target is drawn back too (a throw / a spell the target can see coming).
	-- Studio review 2026-10-21 (owner: monsters strike without a wind-up): 0.45 / 0.35 / 0.5 -> 0.55 / 0.5 / 0.6, so the
	-- draw (windup - Logic/Gait.STRIKE_SECONDS) lasts 0.41 s of a melee blow, 0.36 s of a shot; an Elite, an Elite II
	-- and a boss draw longer (x basicWindVariant). The interval between blows stays (Logic/BasicBlow).
	basicWind = table.freeze({ melee = 0.55, ranged = 0.5, throw = 0.6 }),
	basicWindVariant = table.freeze({ normal = 1, elite = 1.2, elite2 = 1.35, boss = 1.35 }),
	windReach = 1.5,
	windSlack = 3,

	-- Gold from a monster (DESIGN §5.5): round(L x goldPerLevel x random(goldRandomMin..Max) x variant multiplier)
	goldPerLevel = 3,
	goldRandomMin = 0.7,
	goldRandomMax = 1.3,
	-- walka-E (owner 2026-12-15): ordinary monsters fall ~3.4x more often per hour (4-6 s fights, a 30 s rest), so
	-- each pays x0.3 gold, items (Data/Rarities itemDrops.normal) and materials (normalMaterialMul): the hour of
	-- hunting keeps its gold and loot (was normal = 1)
	goldVariantMultiplier = table.freeze({ normal = 0.3, elite = 4, elite2 = 12, boss = 40 }),
	normalMaterialMul = 0.3,
	-- S32: gold from monsters far below the player drops by this share of the EXP penalty (Logic/Exp).
	goldPenaltyShare = 0.5,
	-- S32: EXP and gold of a kind x hpMul ^ kindRewardHpExponent x (atkMul x speed) ^ kindRewardAtkExponent: tougher
	-- kinds pay more, and EXP per second of fighting stays within ~±15 % between kinds (was 0.7-1.7).
	kindRewardHpExponent = 0.75,
	kindRewardAtkExponent = 0.25,

	-- Monster base stats (DESIGN §15.1, lowered after the S17 tests): HP = 55 + monsterHpComp x 15 L^1.55,
	-- attack = 4 + 2.5 L^0.88, armour = 10 L x defMul, magic resistance = 8 L x mresMul (S66, STATY 7).
	-- tests/balance.spec checks fight length and HP lost against the design target.
	monsterHpBase = 55,
	monsterHpFactor = 15,
	-- S66: monster HP compensation for the higher armour (10 L) and magic resistance (8 L), on the level part only
	-- (STATY 7 start 0.85, measured 0.9: tests/balance.spec 1-20 keeps its fight times); tuned in S84 / S88
	monsterHpComp = 0.9,
	monsterHpExponent = 1.55,
	monsterAtkBase = 4,
	monsterAtkFactor = 2.5,
	monsterAtkExponent = 0.88,
	-- owner 2026-12-11 (armour x playerArmorMul): every monster hits x this, so the Hunter / Mage / Cleric mix loses
	-- about the HP it lost before while the heavily armoured (Warrior) loses clearly less
	monsterAtkArmourComp = 1.15,
	monsterArmorPerLevel = 10,
	monsterMresPerLevel = 8,
	monsterAttackInterval = 2.0, -- seconds between attacks before the kind's speed multiplier
	monsterCritChance = 5,
	monsterCritDmg = 150,
	-- S32: damage of each member by the size of its group (1-4). The whole group attacks at once, so without this
	-- a group of 4 dealt ~10x the damage of one monster; tests/balance.spec checks the group targets.
	groupDamageMul = table.freeze({ 1, 0.85, 0.72, 0.62 }),
	-- walka-E (owner 2026-12-15, walka-tempo P3): each Elite of a pair (an Elite group of 2+) has x this HP and damage
	-- (instead of groupDamageMul): a pair costs ~110-130 % of the player's HP, not 150-227 %.
	elitePairMul = 0.6,
	-- Level advantage (FIX 2026-10-09, Logic/Damage.levelGap): an attacker levelGapFrom+ levels above the defender
	-- gets +levelGapDmg damage and +levelGapCrit % crit chance per level from levelGapFrom on (6 levels = +10 %,
	-- 7 = +20 %...), counted up to levelGapMaxSteps steps. Works both ways (player, monster); not player on player
	-- (2026-12-15 pvp_ochrona, Damage.computeDamage with params.pvp).
	-- walka-E (owner 2026-12-15, walka-tempo P5): from 3 levels, +6 % and +3 % crit a level (5 above ~ +18 %, 12 above
	-- the cap +60 %): the player feels the growth when going back to lower grounds; was from 6, +10 % and +5 %.
	levelGapFrom = 3,
	levelGapDmg = 0.06,
	levelGapCrit = 3,
	levelGapMaxSteps = 10,
	-- Owner 2026-12-23: an ordinary group comes back a minute after its last member fell, an Elite after two, on every
	-- hunting ground, way and cave (was 11-38 s and 90-300 s); the Elite II keeps its own times below.
	respawn = table.freeze({ min = 60, max = 60 }),
	eliteRespawn = table.freeze({ min = 120, max = 120 }),
	-- Elite II respawn (FIX 2026-10-09, Logic/AreaSpawns.elite2Respawn): base + perLevel x cave level seconds,
	-- +-spread around it. S134e (owner 2026-10-15: "too long a wait for the Elite II"): level 20 ~6 min, 66 ~8 min,
	-- 100 ~10 min (was 480 + 12 x level: ~12 / ~21 / ~28 min).
	elite2RespawnBase = 300,
	elite2RespawnPerLevel = 3,
	elite2RespawnSpread = 0.15,
	-- S134i: the Elite II of a hideout on the open map (Logic/AreaSpawns.lair) respawns this many times slower than a cave's
	-- of its top level (Balance.targetsS134i: the hour of a band at most 1.35 of the caves alone)
	lairElite2RespawnMul = 1.5,
	-- Elites audit 2026-12-15 (P4, owner accepted 14:03): a pack leader in every hunting ground of a region map whose
	-- levels start at `fromLevel` or later (Services/MonsterService): one group of the area comes with one Elite of its
	-- main kind leading at least `followers` ordinary members; the leader comes back `eliteRespawn` s after its death
	-- (its followers keep the area's respawn). Solo content without PvP (the caves' Elites stay as they are).
	packLeader = table.freeze({ fromLevel = 3, followers = 2 }),

	-- Variants (DESIGN §15.1).
	variants = table.freeze({
		-- walka-E (owner 2026-12-15, walka-tempo P4): ordinary monsters fall in 4-6 s (was 6-8 s): HP x0.7
		normal = table.freeze({ levelAdd = 0, hpMul = 0.7, dmgMul = 1, scale = 1, aggroRange = 12 }),
		-- S32 (tests/balance.spec): an Elite solo takes 20-35 s and 60-90 % HP (was ~35 s and 110-145 %), an Elite II
		-- needs 2-3 players of its level (was ~150 % HP of the tank for three).
		elite = table.freeze({ levelAdd = 2, hpMul = 3.0, dmgMul = 1.25, scale = 1.25, aggroRange = 20 }),
		elite2 = table.freeze({ levelAdd = 4, hpMul = 10, dmgMul = 1.35, scale = 1.5, aggroRange = 20 }),
		-- Dungeon bosses (DESIGN §16): HP is 30 x normal x players (Logic/BossScaling via the kind's hpMul).
		-- dmgMul 6 (was 2.2 before S18) keeps boss hits close to the old values after the flatter attack curve.
		boss = table.freeze({ levelAdd = 0, hpMul = 1, dmgMul = 6, scale = 1, aggroRange = 70 }),
	}),

	-- AI (DESIGN §15.1).
	wanderRadius = 8, -- around the group centre (S19)
	-- 2026-12-24: a member of a group strolls this far round its own place (Logic/GroupSpots), so no two bodies meet
	placeWander = 2.5,
	-- 2026-12-24 (owner: a camp of six wolves fell on one player): the most monsters of an ordinary group on a hunting
	-- ground whose levels end at `lowTo` or lower, and above it (the pack leader's Elite is one of them). The crowds of a
	-- ground (Data/MeadowsGrounds, HuntPacks, Areas packs) stand divided into such packs (Logic/SpawnerPlan)
	pullLimit = table.freeze({ lowTo = 20, low = 3, high = 4 }),
	-- S162m (owner 2026-10-25, docs/ANIM-WZORCE §9 R1 and R2; Logic/MonsterMove): the pace of a monster by what it does,
	-- so a walk, a trot and a run read apart: wandering and patrolling walk at wanderSpeedMul x moveSpeed, going home
	-- trots at returnSpeedMultiplier x, a fight runs at x1. A melee monster walks on to meleeApproach x its reach
	-- before it stops (its blows meet the target instead of the air); the reach, the blow's start and its hit stay.
	wanderSpeedMul = 0.4,
	meleeApproach = 0.6,
	passiveLevelGap = 15, -- monsters this many levels below the player do not attack first
	aiTickRate = 5, -- per second
	-- S6: sleepRadius (250) became Config.MonsterBudget.wakeRadius / keepRadius (Logic/MonsterBudget)
	-- Leash (S22, Logic/Leash): past leashRange from the group centre a monster goes home once no player has hit
	-- its group for leashGrace seconds; past leashMax it always goes home. Going home: no healing, no invulnerability
	-- (2026-12-29: from past leashMax it is immune until home, still without healing),
	-- returnSpeedMultiplier x speed, teleported home after returnTimeout seconds. Back home (idle), it regains
	-- idleRegenPct % of its max HP per second once idleRegenDelay seconds have passed since the last hit.
	-- S162m: home at a trot (x1.25 -> x0.7: a calm trot instead of a sprint) and 12 -> 20 s before the teleport, so the
	-- walk from the hard leash (150 studs, ~16.5 s at 13 x 0.7) still ends on foot.
	-- S162e: the S22 stuck rule (stuckTime 5 s without moving or attacking = home, still hittable) became the evade below.
	leashRange = 70,
	leashMax = 150,
	leashGrace = 5,
	-- S162e (owner's tester 2026-10-31: monsters stuck on obstacles were cheesed from behind rocks and ledges; Logic/Pursuit,
	-- Entities/Monster): a chasing monster that gained less than pursuitProgress studs towards where it walks (its target,
	-- or the next point of its path) for pursuitRepath seconds asks for a new path; with no path, or still stalled after
	-- pursuitEvade seconds, it evades (WoW style): immune to damage and debuffs, full HP, its damage record and aggro reset,
	-- back home at a trot (teleported once it stalls on the way for pursuitEvade seconds) and no aggro by sight for
	-- evadeCalm seconds once home (a hit still starts a fight). Standing where its blow, shot (a clear line) or Elite II
	-- throw reaches the target is never stalling. Bosses and their helpers never evade (their arenas, their own leash).
	-- Paths: PathfindingService only while the straight way is blocked, at most pathPerSecond on a server (pathBurst saved),
	-- one per monster every pathGap seconds, and a new one once the target has moved pathMove studs from its end.
	pursuitProgress = 1.5,
	pursuitRepath = 1.75,
	pursuitEvade = 4.5,
	evadeCalm = 6,
	pathPerSecond = 8,
	pathBurst = 4,
	pathGap = 1.5,
	pathMove = 8,
	-- S162e (Studio test 2026-10-31: a wolf under a target on a roof counted as "in reach" by the flat distance, never
	-- gave up and its blows landed through 34 studs of air; Logic/Pursuit.meleeReaches): a melee blow reaches a target
	-- whose feet stand at most meleeUp studs over the monster's feet (a tall body: half its height) and at most meleeDown
	-- below them, so a player on a roof, a rock or a ledge 3+ studs up is out of a wolf's reach and it evades. Ranged
	-- shots and throws measure their reach in 3D. pathFailEvade path answers in a row with no way = evade as well.
	-- pathPerFrame: path computations started per server frame at most (Entities/PathWorker; the AI tick only queues).
	meleeUp = 2.5,
	meleeDown = 4,
	pathFailEvade = 3,
	pathPerFrame = 1,
	-- Obstacle steering (FIX 2026-10-09, Logic/Steer + Entities/Monster): probes this far ahead (plus the
	-- monster's half size), tries these angles to both sides, keeps a detour side this long (seconds).
	steerLookAhead = 6,
	steerAngles = table.freeze({ 35, 70, 105, 140 }),
	steerHold = 0.8,
	returnSpeedMultiplier = 0.7,
	returnTimeout = 20,
	idleRegenDelay = 4,
	idleRegenPct = 8,
})
