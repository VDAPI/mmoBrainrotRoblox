--!strict
-- The world boss (S149, DESIGN §15.6): at fixed times of the day (audit R01 P7: 18:00 and 22:00 Polish time, 10:00 at
-- the weekend too) each world server (Arena/ServerMode.isWorld) wakes the same boss on the same spot of a late map (the
-- times from the clock; audit R01 P1: the servers only tell each other how many may come, `gather`); 10-20 players fight it in the open,
-- everyone with enough contribution (Logic/Contribution, the S101 rule) and level gets one reward per account and
-- occurrence. Logic/WorldBoss reads it, WorldBossService runs it; the boss itself (attacks, HP, `minLevel`, the time
-- limit after which it leaves) is Data/Bosses[boss] (`world = true`).
-- Balance numbers: tools/balance_reasons.luau (BALANCE_MODULES), the targets in tests/balance.spec.luau ("Balance: world
-- boss (S149)", tests/Balance.targetsS149). Rarity keys are numbers (Rarities.HEROIC / LEGENDARY / MYTHIC).

-- map-relative centre, r = arena and leash radius; S149b: nameKey = the place on the maps and the cards, free = the
-- middle (r - free studs) without any prop (the blows and the brands need room, Logic/WorldGen/WorldBossArena)
export type Spot = { id: string, nameKey: string, x: number, z: number, r: number, free: number }
export type Share = {
	min: number, -- share of all points (audit lochy R01 P4: the only threshold; S149 had an HP equivalent too)
	healMul: number,
	shieldMul: number,
	interceptMul: number,
	takenMul: number, -- audit lochy R01 P2: the boss's blows taken by the one he hits (the tank)
}
-- audit lochy R01 P7: a threat of the fight that is no blow of Data/Bosses (Data/BossTuning hazards): the card's icon
-- and its three-word line (worldboss.threat.<id>.short, the details under the card's (i): .info)
-- `icon`: the plain sign for a picture (`art`, Logic/UiArt key) that did not load
export type Threat = { id: string, icon: string, art: string, pattern: string }
export type MaterialDrop = { id: string, chance: number, min: number, max: number }
-- a start in local time; `weekend` = on Saturday and Sunday only (audit lochy R01 P7)
export type Start = { h: number, m: number, weekend: boolean? }

return table.freeze({
	boss = "hrimvald", -- Data/Bosses id (world = true)
	map = "frostpeak", -- the Frost Peaks (70-100)
	schedule = table.freeze({
		-- S149c (owner 2026-10-20) was 10:00 and 22:00 every day; audit lochy R01 P7 (owner 2026-12-15, changes the
		-- decision of 2026-10-20): 18:00 and 22:00 every day, 10:00 on Saturday and Sunday only (`weekend`), Polish time
		-- (Europe/Warsaw: CET = UTC+1, CEST = UTC+2 from the last Sunday of March 01:00 UTC to the last Sunday of October
		-- 01:00 UTC, Logic/WorldBoss.utcOffset). With the 90 min window never over the Blood Moon (Tue / Thu 19:00-19:30
		-- UTC with its quiet 10 min) nor the tournament start (Sat 19:00 UTC), tests/worldboss.spec
		times = table.freeze({
			table.freeze({ h = 10, m = 0, weekend = true } :: Start),
			table.freeze({ h = 18, m = 0 } :: Start),
			table.freeze({ h = 22, m = 0 } :: Start),
		}), -- local time, ascending; `weekend` = Saturday and Sunday (the zone's calendar day) only
		tz = table.freeze({ std = 1, dst = 2 }), -- hours ahead of UTC in winter and in summer (EU rule)
		-- announcements, seconds before the start (descending); audit R01 P3: 30 min first (the occurrence, its HUD line
		-- and the map's "wakes in" start there)
		warn = table.freeze({ 1800, 600, 120 }),
		linger = 60, -- seconds the marker stays after the kill or the leave
	}),
	-- S149: the arena: dry, level ground in the whole circle, >= 120 studs from portals, cave mouths and hideouts
	-- (tests/worldboss.spec); 2026-12-23: Hrimvald's barrow at the foot of the eastern mountains between the temple and the
	-- Ice Watch (Data/WorldModels hrimvald_barrow; Logic/WorldGen/WorldBossArena its stand-in and its footprint). The
	-- area groups, arrivals, events and Auto Hunt keep out of r + AreaSpawns.LAIR_CLEARANCE (AreaSpawns.reservedCircles,
	-- like a hideout)
	spots = table.freeze({
		table.freeze({
			id = "icewatchPlateau",
			nameKey = "worldboss.spot.icewatchPlateau",
			x = 680,
			z = 304,
			r = 135,
			free = 0,
		}),
	}),
	-- S149b: the party size the fight is made for (the map card, the HUD, the wiki; the S149 model's 10-20 players)
	players = table.freeze({ 10, 20 }),
	-- audit R01 P2: the HUD's "In the circle: 8 / ~10": orange up to `low`, yellow under players[1], green from it
	crowdLow = 7,
	-- audit R01 P1: the gathering across world servers (WorldBossService, Logic/WorldBossGather). From `before` s ahead
	-- of the start to the boss's leave every public world server sends every `every` s on `topic` (MessagingService) how
	-- many characters of the reward's level it holds and how many free places it has; "Join the fight" moves a player
	-- of that level to the server with the most of them while it has fewer than `cap` (then the next one). A message
	-- older than `stale` s is forgotten. A server sends nothing in Studio or on a private server.
	gather = table.freeze({
		topic = "vs_worldboss_gather",
		before = 900,
		every = 20,
		stale = 60,
		cap = 25,
		cooldown = 30, -- seconds between two "Join the fight" of one player
	}),
	-- audit R01 problem 9 ("five never win"): a boss alone in his circle for `after` s heals `rate` of his HP a second,
	-- so a small party cannot wear him down in turns between deaths
	emptyHeal = table.freeze({ after = 60, rate = 0.01 }),
	-- audit lochy R01 P3 (owner 2026-12-15): the boss's HP follows the crowd (Logic/WorldBoss.hpScale): `mul` of it
	-- with `at` fighters, all of it from `full`, a straight line between (5 = 45 %, 10 = 63 %, 15 = 82 %, 20 = 100 %),
	-- never under `floor`. Counted at the spawn, while he is untouched and at every phase, from the most fighters
	-- seen in the last `window` s (a crowd stepping out at a threshold does not shrink him).
	crowdHp = table.freeze({ at = 5, mul = 0.45, full = 20, floor = 0.3, window = 60 }),
	fighterReach = 30, -- fighters: alive players within r + this of the centre (also the PvP-free circle)
	-- audit lochy R01 P1: the top boss bar shows within r + fighterReach + this of the centre (kurhan R07: from the
	-- start of the barrow's alley)
	barReach = 80,
	-- kurhan R07: the boss going home from a runaway (past r) takes up the fight again with whoever hits him once he is
	-- within this share of r of the middle (else he walked 12 s across the plaza without a blow)
	reengage = 0.6,
	-- audit lochy R01 P4: 1 % of all points (was 2 % or 3 normal monsters' HP, whichever was lower: ~0.5 % of his
	-- HP, one blow); P2: the blows the boss lands on the player he fights (his target) count at takenMul
	share = table.freeze({
		min = 0.01,
		healMul = 1,
		shieldMul = 1,
		interceptMul = 1,
		takenMul = 0.5,
	}),
	reward = table.freeze({
		-- EXP = expKills x Exp.monsterExp(character level, "normal"), gold = goldKills x MonsterStats.gold(character
		-- level, "normal", 0.5) (like S101, from the character's level); S149c (owner 2026-10-20): x2 now that he comes
		-- twice a day (one fight ~25 % of a level at 80-99, tests/Balance S149.exp.*)
		-- walka-E (2026-12-15): 32 -> 157 (expToNext x4.9: one fight stays ~25 % of a level at 80-99) and 48 -> 160 (the
		-- same gold after Combat.goldVariantMultiplier.normal 1 -> 0.3)
		expKills = 157,
		goldKills = 160,
		materials = table.freeze({
			table.freeze({ id = "essence_crystal", chance = 1, min = 2, max = 4 }),
			table.freeze({ id = "legend_core", chance = 0.25, min = 1, max = 1 }),
			-- owner 2026-12-11: the rare materials of the Legendary / Mythic smith recipes (Data/Crafting)
			table.freeze({ id = "rare_frostcore", chance = 1, min = 2, max = 4 }),
			table.freeze({ id = "rare_starmetal", chance = 0.5, min = 1, max = 2 }),
		}),
		-- the one item: Heroic / Legendary / Mythic (never Unique or Common); S149c: 60 / 34 / 6, the Legendary and
		-- Mythic weights times the contribution factor (Logic/WorldBoss.rarityWeights)
		rarity = table.freeze({ [3] = 60, [4] = 34, [5] = 6 }),
		classBias = 0.8, -- share of items picked among the ones the character's class can use (a Mythic always fits)
		-- binding (owner 2026-10-31): the "boss" source of Data/Binding (Heroic and Legendary on equip, Mythic and the
		-- named items on pickup)
		-- audit lochy R01 P3 (owner 2026-12-15): the boss left after the fighters broke his phase thresholds: this
		-- share of the EXP and gold by the phase reached (1: nothing, 2: 25 %, 3: 50 %), no item, no materials
		failByPhase = table.freeze({ 0, 0.25, 0.5 }),
		-- audit lochy R01 P4: EXP and gold times the contribution factor f clamped to [lo, hi] (x0.5 for being there
		-- with 1 % of the points, x1 from an even share)
		expFactor = table.freeze({ lo = 0.5, hi = 1 }),
		-- S149c: the contribution factor f = clamp(lo + slope x s, lo, hi), s = own points / (all points / fighters
		-- with points): x0.5 for a token share, x1 for an even one, x2 at most (Logic/WorldBoss.factor)
		factor = table.freeze({ lo = 0.5, slope = 0.5, hi = 2.0 }),
		-- S149c: a named item of his own (Data/Items/Uniques; the Hunter's mantle and the Mage's robe are smith-only
		-- since 2026-12-11, Logic/WorldBoss.namedOf; audit lochy R01 P5: so those classes got a ring / an amulet as their
		-- second one) on top of the item: chance x f, +step for each rewarded fight without one (character.worldBossPity),
		-- certain after `pityAt` such fights; audit R01: one the character got already (character.worldBossGot) only
		-- once it has every one of its class. Audit lochy R01 P5 (owner 2026-12-15): a character under the items' level
		-- (100) gets `seal` instead (Pieczęć Hrimvalda), turned into one of its class's items from that level
		named = table.freeze({
			chance = 0.04,
			step = 0.01,
			pityAt = 30,
			byClass = table.freeze({
				Warrior = table.freeze({ "unique_hrimvald_axe", "unique_hrimvald_helm" }),
				Hunter = table.freeze({ "unique_hrimvald_bow", "unique_hrimvald_mantle", "unique_hrimvald_ring" }),
				Mage = table.freeze({ "unique_hrimvald_staff", "unique_hrimvald_robe", "unique_hrimvald_amulet" }),
				Cleric = table.freeze({ "unique_hrimvald_crozier", "unique_hrimvald_shield" }),
			}),
			element = "ice", -- the element of the named Mage staff (an elemental weapon)
			seal = "hrimvald_seal", -- Data/Items/Consumables (use.kind "seal", WorldBossService)
			level = 100, -- the named items' required level (their definitions; under it the seal comes)
		}),
	}),
	pvpSafe = true, -- no PvP in the fighters' circle while the boss lives (audit lochy R01 P8: and the linger after the kill)
	-- audit lochy R01 P7: the threats of the fight besides his blows (Data/BossTuning.hrimvald hazards), on the card
	threats = table.freeze({
		table.freeze(
			{ id = "glacierWalls", icon = "✽", art = "hudicons/freeze", pattern = "hv_glacierWalls" } :: Threat
		),
		table.freeze(
			{ id = "frostBreath", icon = "≈", art = "efekty/effect_chill", pattern = "hv_frostBreath" } :: Threat
		),
		table.freeze({ id = "iceVolley", icon = "✽", art = "hudicons/sk_ice", pattern = "hv_iceVolley" } :: Threat),
		table.freeze(
			{ id = "shardRain", icon = "✽", art = "efekty/effect_frostbite", pattern = "hv_shardRain" } :: Threat
		),
		table.freeze({ id = "stompRing", icon = "※", art = "hudicons/st_warn", pattern = "hv_stompRing" } :: Threat),
	}),
	-- S156 (owner 2026-10-20): the vestibule in front of the barrow's main entrance: its circle (centre r + d from the
	-- spot's centre along (dirX, dirZ), radius r) is always free of PvP, boss or no boss. kurhan R07: the direction is
	-- data (a unit vector towards the main entrance: its middle is (532, 364) on the map), it was always -Z
	antechamber = table.freeze({ d = 25, r = 26, dirX = -0.927, dirZ = 0.375 }),
	publishEvery = 0.5, -- seconds between two state sends at most (only on a change)
})
