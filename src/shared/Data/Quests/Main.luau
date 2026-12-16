--!strict
-- Main story (DESIGN §20): from the arrival in Vaelthorn to the Frost Dragon Vaelgrath and the first spring (S105). The first
-- ten are the tutorial (talking, potions, the healer, the blacksmith and +1, the portal, fighting, loot,
-- gear, stat points, skills). Texts: quest.<id>.title / .text / .done (Localization).
-- S101b (DESIGN-15 §3.5): comments during the quests 1-20 (`barks`, quest.<id>.bark.<event><n>; Logic/Barks).
-- S102 (docs/FABULA.md §2): chapters by region (CHAPTERS, chapterOf), offer pages (`pages`: quest.<id>.p1..pN), the
-- four new quests of chapter I "The Frost Sign" (frostRuins, frostSign, warrenCharms, warCouncil; on the wiki since
-- S109) and one EXP rule for the story quests (`weight`, settleStory). New story quests are inserted anywhere in the
-- list: the save keeps the last quest handed in (quests.mainLast, Logic/StoryProgress), never a position.
-- S103 (docs/FABULA.md §2.3): chapter II "The Forgotten House" in Duskwood: nine new quests (moonstone, lostHunters,
-- houseOfVael, elderHeart, turncoat, barrow, witchCounsel, cryptGate, queensLegacy; on the wiki since S109) between
-- the eight old ones, and the whole band 20-44 on the story rule (STORY_BANDS 20: the chapter shares TARGET.main of
-- the band by weight; a fixed reward only on the boss quest morvane, S109 put toDuskwood on the rule too).
-- S104 (docs/FABULA.md §2.4): chapter III "Cold Fire" on the Ashen Wastes: ten new quests (deadOasis, warcampCages,
-- mineDepths, emberCores, burntTemple, wyvernLair, ashRoad, runesOfBinding, forgeChains, coldFire; on the wiki since
-- S109) between the five old ones, and the band 45-69 on the story rule (STORY_BANDS 45; azgor keeps its reward).
-- S105 (docs/FABULA.md §2.5): chapter IV "The Long Winter" and the finale "The First Spring" on the Frost Peaks: fifteen
-- new quests between the four old ones (70 quests in all, firstSpring last: reach level 100), the band 70-99 on the
-- story rule (STORY_BANDS 70; vaelgrath keeps its reward, firstSpring gives no EXP).
-- S109 (the audit of quests 1-100): weights reshaped per band (monsterExpMul without clamping, steps <= 0.10), the
-- quests of S102-S105 on the wiki (quests.json `chapters` from CHAPTERS, `main[].chapter`).

local Exp = require("../../Logic/Exp")
local QuestBudget = require("../../Logic/QuestBudget")
local QuestBudgetData = require("../QuestBudget")
local QuestPlace = require("../../Logic/QuestPlace")
local Side = require("./Side")
local Talk = require("./Talk")
local Types = require("./Types")

type MainQuest = Types.MainQuest
type Objective = Types.Objective

-- EXP reward: a fraction of what the recommended level needs to level up.
local function exp(level: number, fraction: number): number
	return math.floor(Exp.expToNext(level) * fraction)
end

local function gold(level: number): number
	return 60 + level * 45
end

-- Q-fabula: the short quests of Mira's arc and the bridges of 45-99 pay a quarter of the gold of a story quest (more story
-- quest per level, the gold per level about as before: tests/Balance G9, T-EC5)
local function bridgeGold(level: number): number
	return math.floor(gold(level) / 4)
end

-- A story quest definition: a MainQuest whose reward EXP may come from `weight` (settleStory, B2a) instead of a number.
type MainDef = {
	id: string,
	level: number,
	giver: string,
	turnIn: string,
	objectives: { Objective },
	reward: {
		exp: number?, -- nil with `weight`
		gold: number,
		items: { { id: string, n: number } }?,
		cosmetic: string?,
	},
	-- S102: share of the story EXP rule (planned 1 a plain quest, 1.2 a discovery, 1.5 a chapter's end); S109: the
	-- weights shape monsterExpMul inside the band (the audit), a chapter's end still weighs more than 1
	weight: number?,
	pages: number?,
	wiki: boolean?,
	choices: Types.ChoicePage?,
	recall: { [string]: string }?,
	barks: Types.BarkSet?,
	companion: Types.CompanionDef?,
	start: { { id: string, n: number } }?,
}

local list: { MainQuest } = {}
local STORY_WEIGHT: { [string]: number } = {}

local function q(def: MainDef)
	assert(def.weight == nil or def.reward.exp == nil, `Main: {def.id} has both a weight and a fixed EXP reward`)
	assert(def.weight ~= nil or def.reward.exp ~= nil, `Main: {def.id} has neither a weight nor an EXP reward`)
	if def.weight then
		STORY_WEIGHT[def.id] = def.weight
	end
	table.insert(list, {
		id = def.id,
		level = def.level,
		giver = def.giver,
		turnIn = def.turnIn,
		objectives = def.objectives,
		reward = {
			exp = def.reward.exp or 0, -- weighted quests: settleStory below
			gold = def.reward.gold,
			items = def.reward.items,
			cosmetic = def.reward.cosmetic,
		},
		category = "main", -- S98 (Data/Quests.CATEGORIES)
		pages = def.pages,
		wiki = def.wiki,
		choices = def.choices,
		recall = def.recall,
		barks = def.barks,
		companion = def.companion,
		start = def.start,
	})
end

-- S102: objective helpers (the same shapes as Side.luau).
local function talk(npc: string, line: string?): Objective
	return { type = "talk", n = 1, npc = npc, line = line }
end

local function use(anchor: string, action: string, hold: number, fx: string): Objective
	assert(Side.FX[fx], `unknown anchor fx {fx}`)
	return { type = "use", n = 1, anchor = anchor, action = action, hold = hold, fx = fx }
end

-- S104: one `use` objective over several anchors (progress = distinct anchors done, S27).
local function useAll(anchors: { string }, action: string, hold: number, fx: string): Objective
	assert(Side.FX[fx], `unknown anchor fx {fx}`)
	return { type = "use", n = #anchors, anchors = anchors, action = action, hold = hold, fx = fx }
end

local function deliver(item: string, npc: string?, line: string?): Objective
	return { type = "deliver", n = 1, item = item, npc = npc, line = line }
end

local function kill(n: number, monster: string, area: string?, variant: string?): Objective
	return { type = "kill", n = n, monster = monster, area = area, variant = variant }
end

local function collect(
	n: number,
	item: string,
	monster: string,
	chance: number,
	area: string?,
	variant: string? -- S103: "elite" = drops only from Elites (QuestLogic.amount)
): Objective
	return { type = "collect", n = n, item = item, monster = monster, chance = chance, area = area, variant = variant }
end

local function reach(map: string, x: number?, z: number?, radius: number?, place: string?): Objective
	return { type = "reach", n = 1, map = map, x = x, z = z, radius = radius, place = place }
end

-- Q-otwarty-swiat: an objective written as a table with `at`: its map / x / z from the named place (at load).
local function placed(o: Objective): Objective
	local p = QuestPlace.must(o.at :: string)
	o.map, o.x, o.z = p.map, p.x, p.z
	return o
end

-- Q-otwarty-swiat: reach the named place `at` (Data/QuestPlaces; map / x / z resolved at load).
local function reachAt(at: string, radius: number?, place: string?): Objective
	local p = QuestPlace.must(at)
	local o = reach(p.map, p.x, p.z, radius or p.radius, place)
	o.at = at
	return o
end

-- Q-fabula (2026-12-15, docs/zespol/questy/R01/fabula.md, zabij.md): the encounter objectives of Data/Quests/Types in
-- the story. `at` = where it happens: { area = id } (a pack comes out as the player walks in, a mini-boss stands at the
-- area's landmark), { anchor = id } or { map = id, x = .., z = .. }; `name` = the foe's locale key (quest.foe.<id>).
-- Q-otwarty-swiat: { at = placeId } = a named place of Data/QuestPlaces (map / x / z resolved at load).
type At = { area: string?, anchor: string?, map: string?, x: number?, z: number?, at: string? }

local function encounter(kind: string, n: number, monster: string, name: string?, at: At): Objective
	if at.at then
		local p = QuestPlace.must(at.at)
		local o = encounter(kind, n, monster, name, { map = p.map, x = p.x, z = p.z })
		o.at = at.at
		return o
	end
	return {
		type = kind,
		n = n,
		monster = monster,
		name = name,
		area = at.area,
		anchor = at.anchor,
		map = at.map,
		x = at.x,
		z = at.z,
	}
end

-- A named Elite leader with its guards (QuestSpawnRules.pack).
local function pack(monster: string, name: string, at: At): Objective
	return encounter("packLeader", 1, monster, name, at)
end

-- A named, stronger Elite of this quest only; `phases` = a fight in phases (Types.QuestPhase).
local function miniboss(monster: string, name: string, at: At, phases: { Types.QuestPhase }?): Objective
	local o = encounter("miniboss", 1, monster, name, at)
	o.phases = phases
	return o
end

-- Hold a circle for `waves` waves of `monster` (`name`: a named Elite in the last one).
local function defend(waves: number, monster: string, at: At, radius: number, place: string, name: string?): Objective
	local o = encounter("defend", waves, monster, name, at)
	o.radius = radius
	o.place = place
	return o
end

-- A trail of traces (`anchors` in their order), then the quarry (an Elite) at the last one.
local function track(anchors: { string }, action: string, monster: string, name: string): Objective
	local o = encounter("track", #anchors + 1, monster, name, {})
	o.anchors = anchors
	o.action = action
	o.hold = 2
	return o
end

-- Objects that each wake their guardian (an Elite); a point when the guardian falls.
local function mechanic(anchors: { string }, action: string, monster: string, name: string): Objective
	local o = encounter("mechanic", #anchors, monster, name, {})
	o.anchors = anchors
	o.action = action
	o.hold = 2
	return o
end

-- An anchor objective that opens only once objective `index` of its quest is complete (Logic/SideQuests.waiting).
local function after(index: number, o: Objective): Objective
	o.after = index
	return o
end

-- Q-fabula: Mira (the Meadows scout, the last of House Vael, docs/zespol/questy/R01/fabula.md §1) walks with the player
-- in the chapters II-IV: a clone of her figure joins by the scout of that land (quest.<id>.comp.join1 / back1).
local function mira(map: string, during: { number }): Types.CompanionDef
	return Talk.joinAt(Talk.follow("scout_meadows", map, during, { join = 1, back = 1 }), `{map}.scoutPost`)
end

-- Tutorial (city and the meadows) ----------------------------------------------------------------------
q({
	id = "arrival",
	level = 1,
	giver = "captain",
	turnIn = "captain",
	pages = 2,
	-- start-R02 (audit "pierwsza godzina" P1/P2, owner 2026-12-15: the first fight before the city's errands): the goblin
	-- thieves raiding the market, spawned for this character only (Data/Tutorial.RAID, Logic/TutorialRaid)
	objectives = { kill(3, "goblinScout", "cityRaid") },
	reward = { exp = exp(1, 0.3), gold = 100, items = { { id = "potion_hp_1", n = 5 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
q({
	id = "portal",
	level = 1,
	giver = "captain", -- start-R02: straight after the raid (the healer and the smith follow the first hunt)
	turnIn = "scout_meadows",
	pages = 2,
	objectives = { { type = "reach", n = 1, map = "meadows" } },
	reward = { exp = exp(1, 0.4), gold = 100 },
	barks = { accept = 1, done = 1 },
	-- Q-pierwsza-godzina (SPOJNE §9 "Mira from the 2nd minute"): Mira comes down to the plaza after the raid and walks
	-- the player to the gate (a clone of her figure in the city; the real Mira waits on the Meadows' side)
	companion = Talk.joinAt(Talk.follow("scout_meadows", "city", { 1 }, { join = 1 }), "city.miraPlaza"),
})
q({
	id = "firstHunt",
	level = 1,
	giver = "scout_meadows",
	turnIn = "scout_meadows",
	pages = 2,
	-- Q-pierwsza-godzina (audit P5, hook in the 4th-5th minute): a frosted wolf carcass in the middle of summer by the
	-- rabbit fields (Data/Areas/meadows anchor frost_carcass; the same frost sign as the tower crest of frostRuins)
	objectives = {
		{ type = "kill", n = 5, monster = "rabbit" },
		{ type = "loot", n = 1 },
		use("frost_carcass", "quest.use.frostCarcass", 2, "frost"),
	},
	reward = { exp = exp(2, 0.65), gold = gold(2) }, -- walka-E: 0.6 -> 0.65 (level 3 by its end), gearUp 0.4 -> 0.35
	barks = { accept = 1, half = 1, done = 1 },
})
q({
	id = "healer",
	level = 1,
	giver = "scout_meadows", -- start-R02: after the first hunt, back to the city
	turnIn = "healer",
	pages = 2,
	-- Q-pierwsza-godzina (audit P3): no full-HP drink in the city any more; Hedwiga explains the potion and the
	-- first drink is taught when it is needed (the tutorial's hint under Data/Tutorial.POTION_HP, the wolves quest)
	objectives = { { type = "talk", n = 1, npc = "healer" } },
	reward = { exp = exp(1, 0.4), gold = 300, items = { { id = "essence_dust", n = 6 } } },
	barks = { accept = 1, done = 1 },
})
q({
	id = "smith",
	level = 1,
	giver = "healer",
	turnIn = "blacksmith",
	pages = 2,
	objectives = { { type = "upgrade", n = 1, up = 1 }, { type = "talk", n = 1, npc = "blacksmith" } },
	reward = { exp = exp(1, 0.5), gold = 150, items = { { id = "potion_mana_1", n = 5 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
q({
	id = "gearUp",
	level = 2,
	giver = "blacksmith", -- start-R02: after the +1, back to Mira
	turnIn = "scout_meadows",
	pages = 2,
	objectives = { { type = "equip", n = 1 }, { type = "stats", n = 1 } },
	-- owner 2026-10-23: the bigger backpack comes with the quest (it was the reward of "equip an item", read as
	-- "equip the new backpack"); equipping it counts for the objective (EquipmentService)
	start = { { id = "backpack_30", n = 1 } },
	reward = { exp = exp(2, 0.35), gold = gold(2) }, -- walka-E: 0.4 -> 0.35 (moved to firstHunt, same total)
	barks = { accept = 1, half = 1, done = 1 },
})
q({
	id = "wolves",
	level = 3,
	giver = "scout_meadows",
	turnIn = "scout_meadows",
	pages = 2,
	-- S56: "learn" = a skill put on the bar. Q-pierwsza-godzina: 8 -> 6 wolves (audit P9, -30% kill counts), and the
	-- first potion is drunk here, where wolves really bite (the healer quest lost its full-HP drink)
	objectives = {
		{ type = "kill", n = 6, monster = "wolf" },
		{ type = "learn", n = 1 },
		{ type = "potion", n = 1 },
	},
	reward = { exp = exp(3, 0.2), gold = gold(3) },
	barks = { accept = 1, half = 1, done = 1 },
})
q({
	id = "wolfFangs",
	level = 4,
	giver = "scout_meadows",
	turnIn = "scout_meadows",
	pages = 2,
	objectives = { { type = "collect", n = 6, monster = "wolf", item = "wolfFang", chance = 0.5 } },
	reward = { exp = exp(4, 1), gold = gold(4) * 2, items = { { id = "blessing_hunter_1", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
q({
	id = "boars",
	level = 6,
	giver = "scout_meadows",
	turnIn = "scout_meadows",
	pages = 2,
	objectives = { { type = "kill", n = 7, monster = "boar" } }, -- Q-pierwsza-godzina: 10 -> 7 (audit P9)
	reward = { exp = exp(6, 0.4), gold = gold(6) * 2 },
	barks = { accept = 1, half = 1, done = 1 },
})
-- Q-pierwsza-godzina (SPOJNE §9, audit P6): the first mini-boss, the Basior of the Wolf Hills pack, rime in its fur (the
-- frost sign again before the ruins). A named Elite leader with its guards (QuestSpawnRules.pack).
q({
	id = "wolfAlpha",
	level = 7,
	giver = "scout_meadows",
	turnIn = "scout_meadows",
	pages = 2,
	objectives = { pack("wolf", "quest.foe.basior", { area = "meadows_wolfhills" }) },
	weight = 1.5,
	reward = { gold = gold(7), items = { { id = "potion_hp_1", n = 5 } } }, -- walka-E: Medium from 10
	barks = { accept = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("where", Talk.hintAt("meadows.stonecircle", "area.meadows_wolfhills")),
		Talk.answer("frost"),
		Talk.answer("ready"),
	}),
})
q({
	id = "herbs",
	level = 7,
	giver = "scout_meadows",
	turnIn = "healer",
	pages = 2,
	objectives = { { type = "gather", n = 5, node = "bush_meadowsweet" } },
	reward = { exp = exp(7, 1.55), gold = gold(7) * 2, items = { { id = "potion_hp_1", n = 10 } } }, -- walka-E: Medium from 10
	barks = { accept = 1, half = 1, done = 1 },
})
-- S102 chapter I: the frost on the tower ruins in the Old Forest (Mira leads the player from the gate to the ruins
-- and stays with them at the crest)
q({
	id = "frostRuins",
	level = 7,
	giver = "healer",
	turnIn = "scout_meadows",
	pages = 3,
	objectives = {
		-- from Mira's place by the gate past the wayside shrine and across the Wolf Hills' south slope (gentle ground,
		-- no water; every leg under Config.Companion.legMax)
		Talk.escortAt("scout_meadows", "meadows.towerRuins", 25, "place.towerRuins", "meadows.route.shrineToRuins"),
		use("tower_crest", "quest.use.crest", 2, "frost"),
		kill(6, "carrionCrow", "meadows_oldforest"),
	},
	weight = 1,
	reward = { gold = gold(7) },
	barks = { accept = 1, half = 1, near = 1, done = 1, death = 1 },
	choices = Talk.onPage(3, {
		Talk.answer("go"),
		Talk.answer("exaggerate"),
		Talk.answer("supplies", Talk.gift("potion_hp_1", 2)),
	}),
	companion = Talk.lead("scout_meadows", "meadows", { 1, 2 }, { join = 1, wait = 1, arrive = 1, back = 1 }),
})

-- Whispering Meadows and Mosshollow Cave ----------------------------------------------------------------
-- Q-zasadzki (2026-12-16, audit questy/zabij: was "kill 12 bandits"): Mira walks the merchants' wagon from the map
-- stone of the Merchant Road east along the road; at the bandit crossroads it is overturned and two waves of bandits
-- jump out of the bushes on both sides; a scout runs off to the bandit camp (the next quest, banditOrders)
q({
	id = "banditRoad",
	level = 10,
	giver = "scout_meadows",
	turnIn = "scout_meadows",
	pages = 2,
	objectives = {
		Talk.ambushed(
			Talk.escortAt(
				"scout_meadows",
				"meadows.ravineRoad",
				20,
				"place.ravineRoad",
				"meadows.route.mapStoneToRavine"
			),
			{ Talk.ambush(6, 2, "bandit", "bush", "bandit", { x = 350, z = 470 }) },
			true
		),
	},
	reward = { exp = exp(10, 0.88), gold = gold(10) * 2, items = { { id = "backpack_45", n = 1 } } },
	barks = { accept = 1, done = 1 },
	companion = Talk.joinAt(
		Talk.lead(
			"scout_meadows",
			"meadows",
			{ 1 },
			{ join = 1, wait = 2, arrive = 1, back = 1, ambush = 1, cleared = 1, retreat = 1 }
		),
		"meadows.mapStoneRoad"
	),
})
q({
	id = "banditOrders",
	level = 12,
	giver = "scout_meadows",
	turnIn = "captain",
	pages = 3,
	-- Q-pierwsza-godzina (SPOJNE §9): the orders are on the bandits' chief (a mini-boss at the camp), not a 25% drop
	objectives = { miniboss("bandit", "quest.foe.banditChief", { area = "meadows_banditroad" }) },
	reward = { exp = exp(12, 0.87), gold = gold(12) * 2, items = { { id = "stone_map", n = 2 } } },
	barks = { accept = 1, done = 1 },
})
-- S102 chapter I: who paid the bandits; Sergeant Dobiesław leads the player to the temple
q({
	id = "frostSign",
	level = 12,
	giver = "captain",
	turnIn = "captain",
	pages = 3,
	objectives = {
		talk("sergeant", "quest.frostSign.sergeant"),
		-- the guardhouse by the east gate -> the market street -> past the fountain -> up the Great Stairs -> the
		-- temple (every point TownPlaces.isFree). Studio Play 2026-12-08: the old legs (-62,-78) -> (-90,-80) ->
		-- (-110,-100) ran into the retaining wall of the upper terrace and the sergeant stood stuck under it; the only
		-- ways up nearby are the stairs (Data/Town/city ramps "schody", x = -50, z -79..-102; 2026-12-16 miasto-R04: the
		-- stairs of the Square of the Four Paths, x = -66, Data/QuestPlaces).
		Talk.escortAt("sergeant", "city.temple", 10, "place.temple", "city.route.guardhouseToTemple"),
		talk("brother_anzelm", "quest.frostSign.anzelm"),
	},
	weight = 1,
	reward = { gold = gold(12) },
	barks = { accept = 1, half = 1, done = 1, stuck = 1 },
	choices = Talk.onPage(2, { Talk.answer("chance"), Talk.answer("same"), Talk.answer("who") }),
	recall = { done = "frostSign" },
	companion = Talk.lead("sergeant", "city", { 2 }, { join = 1, wait = 1, arrive = 1, back = 1 }),
})
q({
	id = "goblinCamp",
	level = 14,
	giver = "captain",
	turnIn = "scout_meadows",
	pages = 2,
	objectives = { { type = "kill", n = 10, monster = "goblinScout" } }, -- Q-pierwsza-godzina: 15 -> 10 (audit P9)
	reward = { exp = exp(14, 0.86), gold = gold(14) * 2 },
	barks = { accept = 1, half = 1, done = 1 },
})
-- S102 chapter I: the frost charms of the goblin warriors in the Goblin Warren
q({
	id = "warrenCharms",
	level = 14,
	giver = "scout_meadows",
	turnIn = "scout_meadows",
	pages = 3,
	objectives = {
		reach("meadows_burrow"),
		kill(4, "goblinScout", "meadows_burrow", "elite"),
		collect(3, "frostCharm", "goblinScout", 0.3, "meadows_burrow"),
	},
	weight = 1,
	reward = { gold = gold(14) },
	barks = { accept = 1, half = 1, done = 1, death = 1, stuck = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("count", Talk.hintAt("meadows.burrowMouth", "map.meadows_burrow.name")),
		Talk.answer("jewelry"),
		Talk.answer("ready"),
	}),
})
q({
	id = "mosshollow",
	level = 16,
	giver = "scout_meadows",
	turnIn = "scout_meadows",
	pages = 2,
	objectives = {
		{ type = "reach", n = 1, map = "meadows_cave" },
		{ type = "kill", n = 3, monster = "goblinScout", variant = "elite" },
	},
	reward = { exp = exp(16, 1.9), gold = gold(16) * 2, items = { { id = "blessing_warrior_2", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
q({
	id = "grimrok",
	level = 18,
	giver = "scout_meadows",
	turnIn = "captain",
	pages = 3,
	objectives = { { type = "boss", n = 1, boss = "grimrok" } },
	reward = { exp = exp(20, 0.8), gold = gold(20) * 3, items = { { id = "stone_map", n = 1 } } },
	barks = { accept = 1, done = 1 },
})
-- S102 chapter I end: the war council in Vaelthorn (the smith and the alchemist read Grimrok's axe and the charm)
q({
	id = "warCouncil",
	level = 16,
	giver = "captain",
	turnIn = "captain",
	pages = 4,
	objectives = {
		talk("blacksmith", "quest.warCouncil.blacksmith"),
		deliver("frostCharm", "alchemist", "quest.warCouncil.alchemist"),
	},
	weight = 1.5,
	reward = { gold = gold(16), items = { { id = "blessing_hunter_2", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(3, {
		Talk.answer("smithFirst", Talk.focus(1)),
		Talk.answer("alchemistFirst", Talk.focus(2)),
		Talk.answer("burn"),
	}),
	recall = { p1 = "warrenCharms" },
})

-- Chapter II: The Forgotten House (Duskwood, 20–45), docs/FABULA.md §2.3 ----------------------------------------
-- S92 (F2) raised werewolves .. crypt to 1.1-1.7 of their level's EXP; S103 puts the whole chapter on the story rule
-- (`weight`, settleStory: TARGET.main of the band 20-44), only morvane (the boss quest, outside the pace model) keeps
-- a fixed reward (S109: toDuskwood, the bridge over level 20, joined the rule). Nine new quests (on the wiki since
-- S109) between the eight old ones; the story NPCs of Duskwood stand on Areas/duskwood npcSpots, the anchors and props
-- are S103's.
-- S109 weights (the audit, docs/DESIGN-15.md §3.2): the weights only move the band's story EXP between its windows,
-- so they shape monsterExpMul. In 20-44 the S94 story paid 60% of level 20 and 52% of 21-23 and little on 37-44, so the
-- weights follow the S94 kill shares (unit: 0.05 of a level), with 20-23 kept below the S94 story (audit T-QB3:
-- moving mean of the quest share <= 0.50); monsterExpMul 1.23 / 1.15 / 1.06 / 1.04 / 0.97-0.98 / 0.90 over the band.
-- Chapters III and IV: flat 0.844 (unit 0.125) and 0.803 (unit 0.12).
q({
	id = "toDuskwood",
	level = 20,
	giver = "captain",
	turnIn = "scout_duskwood",
	pages = 3,
	objectives = { { type = "reach", n = 1, map = "duskwood" } },
	weight = 4.83,
	reward = { gold = gold(20), items = { { id = "backpack_60", n = 1 } } },
	barks = { accept = 1, done = 1 },
})
q({
	id = "werewolves",
	level = 21,
	giver = "scout_duskwood",
	turnIn = "scout_duskwood",
	pages = 2,
	objectives = { { type = "kill", n = 15, monster = "werewolf" } },
	weight = 3.85,
	reward = { gold = gold(21) },
	barks = { accept = 1, half = 1, done = 1 },
})
-- S103 chapter II: the frost rune on the Moon Glade's menhir; Radomir survived the attack on the hunters' camp
q({
	id = "moonstone",
	level = 22,
	giver = "scout_duskwood",
	turnIn = "forester_radomir",
	pages = 3,
	objectives = {
		talk("forester_radomir", "quest.moonstone.radomir"),
		use("moonstone_rune", "quest.use.moonRune", 3, "frostbreak"),
		kill(8, "werewolf", "duskwood_werethicket"),
	},
	weight = 3.94,
	reward = { gold = gold(22), items = { { id = "potion_hp_2", n = 5 } } }, -- walka-E: Large from 25
	barks = { accept = 1, half = 1, near = 1, done = 1 },
	choices = Talk.onPage(3, {
		-- the Moon Glade = the site `moonstone` of Areas/duskwood
		Talk.answer("believe", Talk.hintAt("duskwood.moonGlade", "place.moonGlade")),
		Talk.answer("doubt"),
		Talk.answer("wolves", Talk.gift("potion_hp_2", 2)),
	}),
})
-- S103 chapter II: Radomir leads the player down Bear Hollow to the lost hunters' camp
q({
	id = "lostHunters",
	level = 23,
	giver = "forester_radomir",
	turnIn = "scout_duskwood",
	pages = 3,
	objectives = {
		-- the ravaged camp -> the main road by the dusk gate -> the road into Bear Hollow -> down the ramp by the
		-- fallen giant -> along the gorge floor to the lost camp (S103 build/s103_route.luau: every point
		-- MapTerrain.walkable(4) and dry; the ramp's middle point is too narrow for walkable(4), so the leg from its
		-- top to its foot is one leg of 84 studs, PathfindingService follows the ramp)
		Talk.escortAt("forester_radomir", "duskwood.lostCamp", 12, "place.lostCamp", "duskwood.route.gateToLostCamp"),
		use("lost_camp", "quest.use.searchCamp", 3, "tracks"),
		kill(8, "blackBear", "duskwood_bearhollow"),
	},
	weight = 4.34,
	reward = { gold = gold(23), items = { { id = "blessing_hunter_2", n = 1 } } },
	barks = { accept = 1, half = 1, near = 1, done = 1, death = 1 },
	choices = Talk.onPage(3, {
		Talk.answer("together"),
		Talk.answer("son"),
		Talk.answer("bears", Talk.gift("potion_hp_2", 2)),
	}),
	recall = { p1 = "moonstone", done = "lostHunters" },
	companion = Talk.lead("forester_radomir", "duskwood", { 1 }, { join = 2, wait = 2, arrive = 2, back = 1 }),
})
q({
	id = "ruins",
	level = 24,
	giver = "scout_duskwood",
	turnIn = "scout_duskwood",
	pages = 2,
	objectives = {
		-- Q-fabula: one kill step (zabij.md); the wraith that holds the others is a pack leader
		collect(5, "wraithEssence", "forestWraith", 0.6, "duskwood_ruins"),
		pack("forestWraith", "quest.foe.boundWraith", { area = "duskwood_ruins" }),
	},
	weight = 3.59,
	reward = { gold = gold(24) },
	barks = { accept = 1, half = 1, done = 1 },
})
-- S103 chapter II: the manor of House Vael, the stained glass with the queen and the ghost of the steward
q({
	id = "houseOfVael",
	level = 25,
	giver = "scout_duskwood",
	turnIn = "scout_duskwood",
	pages = 3,
	objectives = {
		reachAt("duskwood.manor", 30, "place.manor"),
		use("chapel_window", "quest.use.stainedGlass", 2, "candles"),
		use("family_crypt", "quest.use.examineCrypt", 2, "search"),
		talk("ghost_oswin", "quest.houseOfVael.oswin"),
	},
	weight = 4,
	reward = { gold = gold(25), items = { { id = "stone_map", n = 2 } } },
	barks = { accept = 1, half = 1, near = 1, done = 1, stuck = 1 },
	choices = Talk.onPage(3, {
		Talk.answer("ghosts"),
		Talk.answer("whose"),
		-- the chapel = the site `chapel` of Areas/duskwood
		Talk.answer("way", Talk.hintAt("duskwood.chapel", "place.chapel")),
	}),
})
-- Q-fabula chapter II: Mira comes to Duskwood with Aldric's letters; her mother's pendant bears the thorn rose of the
-- stained glass, and the cult has been watching the manor (scene miraSign)
q({
	id = "miraSign",
	level = 26,
	giver = "scout_duskwood",
	turnIn = "scout_duskwood",
	pages = 3,
	objectives = {
		reachAt("duskwood.chapel", 22, "place.chapel"),
		use("chapel_window", "quest.use.pendant", 2, "candles"),
		pack("darkCultist", "quest.foe.greyHunter", { at = "duskwood.manor" }),
	},
	weight = 4.55,
	reward = { gold = gold(26), items = { { id = "potion_hp_3", n = 3 } } },
	barks = { accept = 1, half = 1, done = 1, by = "scout_meadows" },
	choices = Talk.onPage(2, {
		Talk.answer("pendant"),
		Talk.answer("watchers"),
	}),
	companion = mira("duskwood", { 1, 2, 3 }),
})
q({
	id = "ents",
	level = 27,
	giver = "scout_duskwood",
	turnIn = "scout_duskwood",
	pages = 2,
	objectives = { { type = "kill", n = 10, monster = "rotEnt" }, { type = "gather", n = 4, node = "bush_nightshade" } },
	weight = 3.04,
	reward = { gold = gold(27), items = { { id = "blessing_guardian_2", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
-- S103 chapter II: the shard of ice in the Elder Tree's crack; the tree gives a branch from its heart
q({
	id = "elderHeart",
	level = 28,
	giver = "scout_duskwood",
	turnIn = "scout_duskwood",
	pages = 2,
	objectives = {
		use("elder_tree", "quest.use.iceShard", 3, "heartglow"),
		kill(8, "ghoul", "duskwood_heart"),
	},
	weight = 5.31,
	reward = { gold = gold(28), items = { { id = "essence_shard", n = 2 } } },
	barks = { accept = 1, half = 1, near = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("cold"),
		Talk.answer("ghouls", Talk.focus(2)),
		-- before the crack: the anchor elder_tree of Areas/duskwood
		Talk.answer("path", Talk.hintAt("duskwood.elderTree", "place.elderTree")),
	}),
	recall = { p1 = "houseOfVael" },
})
q({
	id = "cult",
	level = 30,
	giver = "scout_duskwood",
	turnIn = "captain",
	pages = 2,
	objectives = {
		-- Q-fabula: the chapter's mini-boss, Brother Wendel the Apostate, carries Ilvar's order to find Mira
		kill(8, "darkCultist", "duskwood_cultvillage"),
		miniboss("darkCultist", "quest.foe.apostate", { area = "duskwood_cultvillage" }),
	},
	weight = 3.66,
	reward = { gold = gold(30), items = { { id = "backpack_80", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
-- S103 chapter II: a runaway cultist at the wayside shrine names the three seals
q({
	id = "turncoat",
	level = 31,
	giver = "captain",
	turnIn = "captain",
	pages = 3,
	objectives = {
		reachAt("duskwood.wayShrine", 18, "place.wayShrine"),
		talk("defector_jorund", "quest.turncoat.jorund"),
		kill(10, "darkCultist", "duskwood_crossroads"),
	},
	weight = 7.38,
	reward = { gold = gold(31), items = { { id = "potion_mana_3", n = 5 } } },
	barks = { accept = 1, half = 1, near = 1, done = 1 },
	choices = Talk.onPage(3, { Talk.answer("trust"), Talk.answer("bring"), Talk.answer("hunters", Talk.focus(3)) }),
	recall = { done = "turncoat" },
})
q({
	id = "swamp",
	level = 33,
	giver = "captain",
	turnIn = "scout_duskwood",
	pages = 2,
	objectives = { { type = "kill", n = 12, monster = "swampTroll" }, { type = "fish", n = 3 } },
	weight = 6.33,
	reward = { gold = gold(33) },
	barks = { accept = 1, half = 1, done = 1 },
})
-- S103 chapter II: the rite in the Heart of the Barrow is over; the Book of Rites
q({
	id = "barrow",
	level = 35,
	giver = "scout_duskwood",
	turnIn = "scout_duskwood",
	pages = 2,
	objectives = {
		reach("duskwood_barrow"),
		kill(4, "darkCultist", "duskwood_barrow", "elite"),
		collect(1, "riteBook", "darkCultist", 0.2, "duskwood_barrow", "elite"),
	},
	weight = 5.05,
	reward = { gold = gold(35), items = { { id = "blessing_warrior_3", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1, death = 1, stuck = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("late"),
		Talk.answer("book", Talk.focus(3)),
		Talk.answer("supplies", Talk.gift("potion_mana_3", 2)),
	}),
})
q({
	id = "crypt",
	level = 37,
	giver = "scout_duskwood",
	turnIn = "scout_duskwood",
	pages = 2,
	objectives = {
		{ type = "reach", n = 1, map = "duskwood_cave" },
		{ type = "kill", n = 5, monster = "skeletonGuard", variant = "elite" },
	},
	weight = 0.38,
	reward = { gold = gold(37), items = { { id = "blessing_sage_3", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
-- S103 chapter II: Ragna of the Stilts and the bone chimes of the witches' coven; she walks to the Witch Marsh
q({
	id = "witchCounsel",
	level = 39,
	giver = "scout_duskwood",
	turnIn = "scout_duskwood",
	pages = 3,
	objectives = {
		talk("witch_ragna", "quest.witchCounsel.ragna"),
		collect(3, "boneChime", "marshWitch", 0.5, "duskwood_witchmarsh"), -- Q-fabula: one kill step
	},
	weight = 1.83,
	-- the Large potion: the Great one needs level 45 (Logic/Potions.requiredLevel)
	reward = { gold = gold(39), items = { { id = "potion_hp_3", n = 5 } } },
	barks = { accept = 1, half = 1, near = 1, done = 1, death = 1 },
	choices = Talk.onPage(3, {
		Talk.answer("witch"),
		Talk.answer("trust"),
		-- Ragna's place by the stilt village (Areas/duskwood npcSpots.ragna)
		Talk.answer("way", Talk.hintAt("duskwood.stiltVillage", "place.stiltVillage")),
	}),
	companion = Talk.follow("witch_ragna", "duskwood", { 2 }, { join = 1, back = 1 }),
})
-- S103 chapter II: the cult's seal on the Crypt Gate and the first sight of Ilvar (a projection in the frost)
q({
	id = "cryptGate",
	level = 41,
	giver = "scout_duskwood",
	turnIn = "scout_duskwood",
	pages = 2,
	objectives = {
		reachAt("duskwood.cryptGate", 22, "place.cryptGate"), -- the courtyard before the gate (Data/Terrain/duskwood flat)
		use("crypt_seal", "quest.use.breakSeal", 3, "sealbreak"),
		kill(4, "specter", "duskwood_cave", "elite"),
	},
	weight = 1.78,
	reward = { gold = gold(41), items = { { id = "stone_return", n = 2 } } },
	barks = { accept = 1, half = 1, near = 1, done = 1, death = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("ready"),
		Talk.answer("seal"),
		Talk.answer("supplies", Talk.gift("potion_hp_3", 2)), -- drinkable before Morvane (Great: level 45)
	}),
})
q({
	id = "morvane",
	level = 43,
	giver = "scout_duskwood",
	turnIn = "captain",
	pages = 3,
	objectives = { { type = "boss", n = 1, boss = "morvane" } },
	reward = { exp = exp(45, 1.2), gold = gold(45) * 3, items = { { id = "stone_map", n = 1 } } },
	barks = { accept = 1, done = 1 },
})
-- S103 chapter II end: the queen's ring and the branch of the Elder Tree before Brother Anzelm, then Ysolde (the branch
-- is the Thorn's shaft; both items come with the quest as deliveries, FABULA §2.3)
q({
	id = "queensLegacy",
	level = 44,
	giver = "captain",
	turnIn = "captain",
	pages = 3,
	objectives = {
		deliver("queenRing", "brother_anzelm", "quest.queensLegacy.anzelm"),
		deliver("heartBranch", "brother_anzelm"),
		talk("alchemist", "quest.queensLegacy.alchemist"),
	},
	weight = 1.28,
	reward = {
		gold = gold(44) * 2,
		items = { { id = "blessing_fortune_3", n = 1 }, { id = "essence_crystal", n = 2 } },
		cosmetic = "weapon_thorn_shaft", -- Q-fabula: the Thorn of Vael, stage 1 (the shaft)
	},
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(3, { Talk.answer("rest"), Talk.answer("anzelm"), Talk.answer("east", Talk.focus(3)) }),
})

-- Chapter III: Cold Fire (Ashen Wastes and Deepforge, 45–70; docs/FABULA.md §2.4, S104). Brokk, Ghasha and Kaspar stand
-- on Areas/ashen npcSpots; anchors in Areas/ashen and in the ashen_cave cave. The whole band 45-69 is on the story rule
-- (STORY_BANDS 45: the chapter shares TARGET.main of the band by weight); only azgor (the boss quest, outside the pace
-- model) keeps its fixed reward. Ten new quests (on the wiki since S109) between the five old ones.
q({
	id = "ashen",
	level = 45,
	giver = "captain",
	turnIn = "scout_ashen",
	pages = 3,
	objectives = { { type = "reach", n = 1, map = "ashen" }, kill(10, "salamander", "ashen_flats") },
	weight = 2.06,
	reward = { gold = gold(45), items = { { id = "backpack_100", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
-- Q-fabula chapter III: Mira brings Aldric's letters to Kesra's camp; Anzelm's own warns that the cult asks about her
q({
	id = "miraLetters",
	level = 46,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 2,
	objectives = { pack("ashVulture", "quest.foe.carrionKing", { area = "ashen_flats" }) },
	weight = 1.88,
	reward = { gold = bridgeGold(46) },
	barks = { accept = 1, done = 1, by = "scout_meadows" },
	choices = Talk.onPage(2, {
		Talk.answer("anzelm"),
		Talk.answer("king"),
	}),
	companion = mira("ashen", { 1 }),
})
-- S104 chapter III: Brokk leads the player down to his caravan on the dry bed of the Dead Oasis
q({
	id = "deadOasis",
	level = 47,
	giver = "scout_ashen",
	turnIn = "runesmith_brokk",
	pages = 3,
	objectives = {
		-- Brokk's camp by the Ribcage Gate -> the main road -> the caravan trail south (Areas/ashen roads) -> down the
		-- oasis rim -> the caravan graveyard (inside its avoid circle: no monster group there), ~55 studs from the chest
		Talk.escortAt(
			"runesmith_brokk",
			"ashen.caravanRemains",
			12,
			"place.caravanRemains",
			"ashen.route.ribcageToOasis"
		),
		use("caravan_chest", "quest.use.chest", 3, "search"),
		kill(10, "wasteHyena", "ashen_oasis"),
	},
	weight = 1.65,
	reward = { gold = gold(47) },
	barks = { by = "runesmith_brokk", accept = 1, half = 1, done = 1, death = 1 },
	choices = Talk.onPage(2, { Talk.answer("notes"), Talk.answer("hands"), Talk.answer("count") }),
	companion = Talk.lead("runesmith_brokk", "ashen", { 1 }, { join = 1, wait = 3, arrive = 2, back = 1 }),
})
-- Q-fabula chapter III: someone follows Mira's tracks around the camp; Mira reads them, the trail ends at the hyenas'
-- skull with a cult spy
q({
	id = "ribcageSpy",
	level = 48,
	giver = "runesmith_brokk",
	turnIn = "runesmith_brokk",
	pages = 2,
	objectives = {
		track(
			{ "ash_cairn_1", "ash_cairn_2", "ash_hyena_skull" },
			"quest.use.readTracks",
			"darkCultist",
			"quest.foe.ashSpy"
		),
	},
	weight = 1.56,
	reward = { gold = bridgeGold(48) },
	barks = { accept = 1, half = 1, done = 1, by = "scout_meadows" },
	choices = Talk.onPage(2, {
		Talk.answer("tracks"),
		Talk.answer("brokk"),
	}),
	companion = mira("ashen", { 1 }),
})
-- S104 chapter III: the captives of the caravan and Ghasha in the cages of the ash orcs' warcamp
q({
	id = "warcampCages",
	level = 49,
	giver = "runesmith_brokk",
	turnIn = "scout_ashen",
	pages = 3,
	objectives = {
		use("orc_cage", "quest.use.cage", 3, "cageOpen"),
		kill(8, "ashOrc", "ashen_warcamp"),
		talk("shaman_ghasha", "quest.warcampCages.ghasha"),
	},
	weight = 1.26,
	reward = { gold = gold(49) },
	barks = { by = "runesmith_brokk", accept = 1, half = 1, near = 1, done = 1, stuck = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("gate", Talk.focus(2)),
		-- the cages of Areas/ashen SITES.orcCages, at the anchor orc_cage
		Talk.answer("cages", Talk.hintAt("ashen.orcCages", "place.orcCages")),
		Talk.answer("why"),
	}),
	recall = { p1 = "deadOasis" },
})
q({
	id = "orcs",
	level = 50,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 2,
	objectives = { kill(12, "ashOrc", "ashen_warcamp"), { type = "gather", n = 5, node = "vein_silver" } },
	weight = 1.86,
	reward = { gold = gold(50) },
	barks = { accept = 1, half = 1, done = 1 },
})
-- Q-fabula chapter III: the warchief's son comes for the shaman who freed the captives; hold the Hot Spring
q({
	id = "springDefence",
	level = 51,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 2,
	objectives = {
		defend(2, "ashOrc", { anchor = "ash_spring_stones" }, 22, "place.hotSpring", "quest.foe.warchiefSon"),
		talk("shaman_ghasha", "quest.springDefence.ghasha"),
	},
	weight = 1.25,
	reward = { gold = bridgeGold(51), items = { { id = "elixir_resFire", n = 2 } } },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("son"),
		Talk.answer("ghasha"),
	}),
})
-- S104 chapter III: the cold iron in the Abandoned Mine (the supply ledger of the orc overseers, Elites only)
q({
	id = "mineDepths",
	level = 52,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 3,
	objectives = {
		reach("ashen_mine"),
		kill(4, "ashOrc", "ashen_mine", "elite"),
		collect(1, "supplyLedger", "ashOrc", 0.25, "ashen_mine", "elite"),
	},
	weight = 1.42,
	reward = { gold = gold(52), items = { { id = "stone_map", n = 2 } } },
	barks = { accept = 1, half = 1, done = 1, death = 1 },
	choices = Talk.onPage(2, { Talk.answer("frost"), Talk.answer("dark"), Talk.answer("quick") }),
})
-- S104 chapter III: the ember cores of the fire golems and the eyes of the Sleeping Colossus
q({
	id = "emberCores",
	level = 53,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 3,
	objectives = {
		collect(4, "emberCore", "fireGolem", 0.4, "ashen_golemfields"),
		use("colossus_eyes", "quest.use.eyes", 3, "rune"),
		talk("runesmith_brokk", "quest.emberCores.brokk"),
	},
	weight = 1.49,
	reward = { gold = gold(53) },
	barks = { by = "runesmith_brokk", accept = 1, half = 1, near = 1, done = 1 },
	choices = Talk.onPage(1, { Talk.answer("how"), Talk.answer("colossus", Talk.focus(2)), Talk.answer("why") }),
	recall = { p3 = "deadOasis" },
})
-- Q-fabula chapter III: the imps come for the heat the ember cores left at the Sleeping Colossus
q({
	id = "emberWatch",
	level = 54,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 2,
	objectives = { defend(2, "fireImp", { anchor = "colossus_eyes" }, 22, "place.colossus") },
	weight = 1.12,
	reward = { gold = bridgeGold(54) },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("colossus"),
		Talk.answer("imps"),
	}),
})
q({
	id = "golems",
	level = 55,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 2,
	objectives = {
		kill(10, "fireGolem", "ashen_golemfields"),
		pack("desertScorpion", "quest.foe.scorpionMatron", { area = "ashen_golemfields" }), -- Q-fabula: one kill step
	},
	weight = 1.24,
	reward = { gold = gold(55), items = { { id = "elixir_resFire", n = 3 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
-- Q-fabula chapter III: Mira reads the names on the dry fountain of the burnt town and tells the player of her mother
-- (scene miraFountain)
q({
	id = "miraFountain",
	level = 56,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 2,
	objectives = { use("ash_dry_fountain", "quest.use.fountainNames", 2, "candles") },
	weight = 1.5,
	reward = { gold = bridgeGold(56) },
	barks = { accept = 1, done = 1, by = "scout_meadows" },
	choices = Talk.onPage(2, {
		Talk.answer("names"),
		Talk.answer("mother"),
	}),
	companion = mira("ashen", { 1 }),
})
-- S104 chapter III: Brother Kaspar and the cracked bell of the burnt town (a witness of Ilvar)
q({
	id = "burntTemple",
	level = 57,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 3,
	objectives = {
		talk("hermit_kaspar", "quest.burntTemple.kaspar"),
		kill(8, "fireImp", "ashen_burntruins"),
		use("temple_bell", "quest.use.bell", 3, "candles"),
	},
	weight = 1.94,
	reward = { gold = gold(57), items = { { id = "blessing_sage_3", n = 1 } } },
	barks = { accept = 1, half = 1, near = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("empty"),
		-- Kaspar's threshold before the burnt temple (Areas/ashen npcSpots.hermit)
		Talk.answer("way", Talk.hintAt("ashen.kasparThreshold", "place.kasparThreshold")),
		Talk.answer("candles"),
	}),
})
-- Q-fabula chapter III mini-boss: the Wyvern Mother on the Great Nest, the cult's harness on her neck
q({
	id = "wyvernMother",
	level = 58,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 2,
	objectives = {
		use("ash_wyvern_lookout", "quest.use.watchSky", 2, "tracks"),
		miniboss("wyvern", "quest.foe.wyvernMother", { anchor = "ash_great_nest" }),
	},
	weight = 1.75,
	reward = { gold = bridgeGold(58), items = { { id = "blessing_warrior_3", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("nest"),
		Talk.answer("why"),
	}),
})
-- S104 chapter III: the cult's harnesses on the wyverns of the Wyvern Lair (the sky road north)
q({
	id = "wyvernLair",
	level = 59,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 3,
	objectives = {
		reach("ashen_lair"),
		kill(4, "wyvern", "ashen_lair", "elite"),
		collect(2, "cultHarness", "wyvern", 0.35, "ashen_lair", "elite"),
	},
	weight = 1.94,
	reward = { gold = gold(59), items = { { id = "blessing_hunter_3", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("dead"),
		Talk.answer("heat", Talk.gift("elixir_resFire", 1)),
		Talk.answer("north"),
	}),
})
-- Q-fabula chapter III: the Grey Hand raids Kesra's camp; while the player holds the gate, the cult takes Mira north
-- (scene miraTaken, Ilvar's projection)
q({
	id = "miraTaken",
	level = 60,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 2,
	objectives = {
		defend(3, "darkCultist", { at = "ashen.kesraCamp" }, 26, "place.kesraCamp", "quest.foe.greyHand"),
	},
	weight = 1.28,
	reward = { gold = bridgeGold(60) },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("greyHand"),
		Talk.answer("mira"),
	}),
	companion = mira("ashen", { 1 }),
})
-- S104 chapter III: Ilvar's letter in the stone caravan on the Ash Road
q({
	id = "ashRoad",
	level = 61,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 3,
	objectives = {
		use("stone_caravan", "quest.use.stoneWagon", 3, "search"),
		kill(8, "basilisk", "ashen_ashroad"),
	},
	weight = 0.95,
	reward = { gold = gold(61) },
	barks = { accept = 1, half = 1, done = 1, stuck = 1 },
	choices = Talk.onPage(3, { Talk.answer("what"), Talk.answer("stone"), Talk.answer("hunt", Talk.focus(2)) }),
})
q({
	id = "deepforge",
	level = 62,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 3,
	objectives = {
		{ type = "reach", n = 1, map = "ashen_cave" },
		-- Q-fabula (zabij.md, "cave + Elites"): the renegades' thane in the Smelter instead of six Elites
		pack("renegadeDwarf", "quest.foe.anvilThane", { anchor = "forge_chain_1" }),
	},
	weight = 1.23,
	reward = { gold = gold(62), items = { { id = "backpack_130", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
-- Q-fabula chapter III: the robbed wagons on the Ash Road lead to the courier who saw Mira carried north
q({
	id = "miraTrail",
	level = 63,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 2,
	objectives = {
		track(
			{ "ash_wagon_1", "ash_wagon_2", "ash_wagon_3" },
			"quest.use.readTracks",
			"darkCultist",
			"quest.foe.frostCourier"
		),
	},
	weight = 1.5,
	reward = { gold = bridgeGold(63) },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("wagons"),
		Talk.answer("courier"),
	}),
})
-- S104 chapter III: the Thorn's spearhead by the half-molten Chains of Winter; Brokk forges a setting of mithril
q({
	id = "runesOfBinding",
	level = 64,
	giver = "scout_ashen",
	turnIn = "runesmith_brokk",
	pages = 3,
	objectives = {
		{ type = "gather", n = 5, node = "vein_mithril" },
		kill(4, "magmaGolem", "ashen_cave", "elite"),
		talk("runesmith_brokk", "quest.runesOfBinding.brokk"),
	},
	weight = 1.23,
	reward = { gold = gold(64) },
	barks = { by = "runesmith_brokk", accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		-- the vein_mithril node nearest to the Ribcage Gate (AshenGen.nodes())
		Talk.answer("where", Talk.hintAt("ashen.mithrilVein", "place.mithrilVein")),
		Talk.answer("spear"),
		Talk.answer("who"),
	}),
	recall = { done = "emberCores" },
})
-- Q-fabula chapter III: Ghasha's vision in the steam of the Hot Spring: Mira alive in the ice, a banner over her
q({
	id = "ghashaVision",
	level = 65,
	giver = "runesmith_brokk",
	turnIn = "runesmith_brokk",
	pages = 2,
	objectives = {
		talk("shaman_ghasha", "quest.ghashaVision.ghasha"),
		use("ash_spring_stones", "quest.use.steam", 3, "incense"),
	},
	weight = 1.25,
	reward = { gold = bridgeGold(65) },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("steam"),
		Talk.answer("trust"),
	}),
})
-- S104 chapter III: Brokk walks through Deepforge with the player and unlocks the chained captives (a red zone)
q({
	id = "forgeChains",
	level = 66,
	giver = "runesmith_brokk",
	turnIn = "scout_ashen",
	pages = 3,
	objectives = {
		-- the Smelter, the Renegades' Armoury and the Heart of the Forge (Areas/Caves ashen_cave questAnchors)
		useAll({ "forge_chain_1", "forge_chain_2", "forge_chain_3" }, "quest.use.shackles", 3, "chains"),
		kill(10, "flameSmith", "ashen_cave"),
	},
	weight = 1.18,
	reward = { gold = gold(66), items = { { id = "elixir_resFire", n = 3 } } },
	barks = { by = "runesmith_brokk", accept = 1, half = 1, near = 3, death = 1, done = 1 },
	choices = Talk.onPage(2, { Talk.answer("alone"), Talk.answer("smiths", Talk.focus(2)), Talk.answer("keys") }),
	recall = { p1 = "warcampCages" },
	-- by the cave's respawn point (-240 / 0): Brokk does not stand on the cave map (plan units; S134h: drawn scaled, so
	-- 6 studs closer to the respawn to stay within Config.Companion.rejoin of the map's spawn)
	companion = Talk.joinAt(
		Talk.follow("runesmith_brokk", "ashen_cave", { 1 }, { join = 1, wait = 1, back = 1 }),
		"ashen_cave.forge"
	),
})
-- Q-fabula chapter III: Brokk opens the way to Azgor's hall; hold the Heart of the Forge against the flame smiths
q({
	id = "azgorGate",
	level = 67,
	giver = "scout_ashen",
	turnIn = "scout_ashen",
	pages = 2,
	objectives = { defend(2, "flameSmith", { anchor = "forge_chain_3" }, 22, "place.forgeHeart") },
	weight = 1.25,
	reward = { gold = bridgeGold(67), items = { { id = "elixir_resFire", n = 2 } } },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("seal"),
		Talk.answer("smiths"),
	}),
})
q({
	id = "azgor",
	level = 68,
	giver = "scout_ashen",
	turnIn = "captain",
	pages = 3,
	objectives = { { type = "boss", n = 1, boss = "azgor" } },
	reward = { exp = exp(70, 1.2), gold = gold(70) * 3, items = { { id = "stone_map", n = 1 } } },
	barks = { accept = 1, done = 1 },
})
-- S104 chapter III end: the Thorn's spearhead to Dorgan (the shaft from the Elder Tree waits in his forge), then Anzelm
q({
	id = "coldFire",
	level = 69,
	giver = "captain",
	turnIn = "captain",
	pages = 4,
	objectives = {
		deliver("spearhead", "blacksmith", "quest.coldFire.blacksmith"),
		talk("brother_anzelm", "quest.coldFire.anzelm"),
	},
	weight = 1.18,
	-- Q-fabula: the Thorn of Vael, stage 2 (the spearhead set on the shaft)
	reward = { gold = gold(69), items = { { id = "blessing_guardian_4", n = 1 } }, cosmetic = "weapon_thorn_head" },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("dorgan", Talk.focus(1)),
		Talk.answer("anzelm", Talk.focus(2)),
		Talk.answer("tired"),
	}),
	recall = { p3 = "burntTemple" },
})

-- Chapter IV: The Long Winter (the Frost Peaks, 70–97) and the finale "The First Spring" (97–100); docs/FABULA.md
-- §2.5, S105. Sigrun and the ghost of Halgrim stand on Areas/frostpeak npcSpots; the anchors are in Areas/frostpeak and
-- in the frostpeak_hold cave. The band 70-99 is on the story rule (STORY_BANDS 70: the chapter shares TARGET.main of
-- the band by weight, the old frostpeak, giants and glacier too); vaelgrath (the boss quest) keeps the reward S97
-- pinned, firstSpring (Q-fabula: level 99 and on the rule, endAndBeginning at 100 gives no EXP). Fifteen new quests (on the wiki since S109)
-- between the four old ones; their ids are a contract with S108 (trappersCamp, iceGrotto, iceWatch, dragonTemple).
q({
	id = "frostpeak",
	level = 70, -- Q-fabula: from 72, so the Peaks start where chapter III ends
	giver = "captain",
	turnIn = "scout_frostpeak",
	pages = 3,
	objectives = {
		{ type = "reach", n = 1, map = "frostpeak" },
		kill(10, "iceWolf", "frostpeak_valley"), -- Q-fabula: one kill step; the yeti went to miraNorth
	},
	weight = 1.6,
	reward = { gold = gold(72), items = { { id = "backpack_160", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
-- Q-fabula chapter IV: an empty cult cage in the Yeti Elder's den; the wyverns rested here with Mira
q({
	id = "miraNorth",
	level = 71,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = { pack("yeti", "quest.foe.yetiElder", { area = "frostpeak_slopes" }) },
	weight = 1.5,
	reward = { gold = bridgeGold(71) },
	barks = { accept = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("cage"),
		Talk.answer("yeti"),
	}),
})
-- Q-fabula chapter IV: the thorn roses Mira scratched on her way, then the courier who knows where she is held
q({
	id = "ribbonCairn",
	level = 73,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = {
		track(
			{ "fp_cairn_ribbons", "fp_howl_offering" },
			"quest.use.thornSign",
			"darkCultist",
			"quest.foe.snowCourier"
		),
	},
	weight = 1.5,
	reward = { gold = bridgeGold(73) },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("roses"),
		Talk.answer("courier"),
	}),
})
-- S105 chapter IV: Sigrun, the trappers' guide, came back alone to the abandoned camp in the valley
q({
	id = "trappersCamp",
	level = 74,
	giver = "scout_frostpeak",
	turnIn = "trapper_sigrun",
	pages = 3,
	objectives = {
		reachAt("frostpeak.trapperCamp", 24, "place.trapperCamp"),
		kill(10, "snowLeopard", "frostpeak_valley"),
		talk("trapper_sigrun", "quest.trappersCamp.sigrun"),
	},
	weight = 1.6,
	reward = { gold = gold(74), items = { { id = "elixir_resIce", n = 2 } } },
	barks = { accept = 1, half = 1, near = 1, done = 1, death = 1 },
	choices = Talk.onPage(3, {
		Talk.answer("where", Talk.hintAt("frostpeak.trapperCamp", "place.trapperCamp")),
		Talk.answer("sigrun"),
		Talk.answer("alone"),
	}),
})
-- Q-fabula chapter IV: the leopards come to the trappers' camp at night; hold it with Sigrun
q({
	id = "sigrunSnares",
	level = 75,
	giver = "trapper_sigrun",
	turnIn = "trapper_sigrun",
	pages = 2,
	objectives = {
		defend(2, "snowLeopard", { at = "frostpeak.trapperCamp" }, 24, "place.trapperCamp"),
	},
	weight = 1.25,
	reward = { gold = bridgeGold(75), items = { { id = "potion_hp_5", n = 3 } } },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("night"),
		Talk.answer("snares"),
	}),
})
-- S105 chapter IV: Sigrun walks the player to the Ice Grotto; the trappers froze inside, Arne's journal
q({
	id = "iceGrotto",
	level = 76,
	giver = "trapper_sigrun",
	turnIn = "scout_frostpeak",
	pages = 3,
	objectives = {
		reach("frostpeak_grotto"),
		kill(4, "yeti", "frostpeak_grotto", "elite"),
		collect(1, "trapperJournal", "yeti", 0.3, "frostpeak_grotto", "elite"),
	},
	weight = 1.6,
	reward = { gold = gold(76), items = { { id = "stone_return", n = 3 } } },
	barks = { accept = 1, half = 1, near = 1, done = 1 },
	choices = Talk.onPage(3, {
		Talk.answer("promise"),
		Talk.answer("wind"),
		Talk.answer("supplies", Talk.gift("potion_hp_5", 2)),
	}),
	recall = { p1 = "trappersCamp", done = "iceGrotto" },
	-- from her place in the camp up the Yeti Slopes to the Grotto's mouth; she stays outside (another map)
	companion = Talk.follow("trapper_sigrun", "frostpeak", { 1 }, { join = 1, wait = 1, back = 1 }),
})
-- Q-fabula chapter IV: the yeti throw boulders on the trail to the Hold; scatter their heaps
q({
	id = "avalancheWatch",
	level = 77,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = {
		mechanic({ "fp_boulders_1", "fp_boulders_2" }, "quest.use.scatterBoulders", "yeti", "quest.foe.boulderThrower"),
	},
	weight = 1.25,
	reward = { gold = bridgeGold(77) },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("stones"),
		Talk.answer("why"),
	}),
})
-- S105 chapter IV: the climbers' camp under the Queen's Spire and the seal of the Ice Guard in a harpy nest
q({
	id = "harpyRocks",
	level = 78,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = {
		use("climbers_camp", "quest.use.burial", 3, "shroud"),
		pack("peakHarpy", "quest.foe.harpyNestMother", { area = "frostpeak_harpyrocks" }),
		collect(1, "orderSeal", "peakHarpy", 0.3, "frostpeak_harpyrocks"),
	},
	weight = 1.6,
	reward = { gold = gold(78), items = { { id = "stone_map", n = 2 }, { id = "stone_map_perm", n = 1 } } }, -- owner 2026-11-01
	barks = { accept = 1, half = 1, near = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("shiny"),
		Talk.answer("climbers"),
		-- the anchor climbers_camp of Areas/frostpeak
		Talk.answer("where", Talk.hintAt("frostpeak.harpyRocks", "area.frostpeak_harpyrocks")),
	}),
})
-- Q-fabula chapter IV: the runes of the Guard on the colossi of the old road; the giants camped below wake
q({
	id = "colossusRoad",
	level = 79,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = {
		mechanic(
			{ "fp_colossus_north", "fp_colossus_south" },
			"quest.use.colossusRunes",
			"frostGiant",
			"quest.foe.stoneWarden"
		),
	},
	weight = 1.25,
	reward = { gold = bridgeGold(79) },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("runes"),
		Talk.answer("giants"),
	}),
})
q({
	id = "giants",
	level = 80,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = { kill(10, "frostGiant", "frostpeak_pass"), { type = "upgrade", n = 1, up = 5 } },
	weight = 1.44,
	reward = { gold = gold(80), items = { { id = "elixir_resIce", n = 3 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
-- Q-fabula chapter IV: the tusk hunters by the tundra's map stone, where Halvar will wait for the march on the Hold
q({
	id = "tundraStone",
	level = 81,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = {
		reachAt("frostpeak.tundraStone", 20, "place.tundraStone"), -- the tundra's map stone (frozenHold's companion start)
		pack("frostGiant", "quest.foe.tuskHunter", { area = "frostpeak_tundra" }),
	},
	weight = 1.25,
	reward = { gold = bridgeGold(81) },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("stone"),
		Talk.answer("hunters"),
	}),
})
-- S105 chapter IV: the order's armour in the giants' hunting camp on the Mammoth Tundra
q({
	id = "mammothTundra",
	level = 82,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = {
		use("hunting_camp", "quest.use.gatherArmor", 3, "armor"),
		kill(10, "iceMammoth", "frostpeak_tundra"),
	},
	weight = 1.8,
	reward = { gold = gold(82) },
	barks = { accept = 1, half = 1, done = 1, stuck = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("knights"),
		Talk.answer("herd", Talk.focus(2)),
		Talk.answer("mammoths"),
	}),
})
-- Q-fabula chapter IV: a giant scout watches the road to the Breach from under the tusk arch
q({
	id = "breachWatch",
	level = 83,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = { track({ "fp_tusk_arch" }, "quest.use.thornSign", "frostGiant", "quest.foe.breachWatcher") },
	weight = 1.25,
	reward = { gold = bridgeGold(83) },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("sign"),
		Talk.answer("watcher"),
	}),
})
-- S105 chapter IV: Halvar leads the player across the tundra to the Giants' Breach of the Frozen Hold
q({
	id = "frozenHold",
	level = 84,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 3,
	objectives = {
		-- the tundra's map stone -> the road across the tundra (Areas/frostpeak roads, past the Mammoth Graveyard's
		-- tusks) -> 55 studs before the Hold's gate (build/s105_scan.luau: every point MapTerrain.walkable(4), dry)
		Talk.escortAt(
			"scout_frostpeak",
			"frostpeak.giantsBreach",
			14,
			"place.giantsBreach",
			"frostpeak.route.tundraToBreach"
		),
		reach("frostpeak_hold"),
		kill(4, "frostGiant", "frostpeak_hold", "elite"),
	},
	weight = 1.8,
	reward = { gold = gold(84), items = { { id = "elixir_resIce", n = 2 } } },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(3, { Talk.answer("order"), Talk.answer("breach") }),
	-- Halvar does not stand on the tundra: he joins by its map stone (Areas/frostpeak tundra `arrive`)
	companion = Talk.joinAt(
		Talk.lead("scout_frostpeak", "frostpeak", { 1 }, { join = 1, wait = 1, arrive = 1, back = 1 }),
		"frostpeak.tundraStone"
	),
})
-- Q-fabula chapter IV mini-boss: Mira in the ice of the Hold's chapel and the Ice Jailer by her (scene miraFreed)
q({
	id = "miraRescue",
	level = 85,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 3,
	objectives = {
		reach("frostpeak_hold"),
		miniboss("frozenKnight", "quest.foe.iceJailer", { anchor = "hold_chapel" }),
	},
	weight = 2.25,
	reward = { gold = bridgeGold(85), items = { { id = "blessing_hunter_4", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("jailer"),
		Talk.answer("alive"),
	}),
})
-- S105 chapter IV: the crystals of the Frozen Lake beat with the heart under the glacier
q({
	id = "frozenLake",
	level = 86,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = {
		kill(10, "iceElemental", "frostpeak_lake"),
		use("crystal_garden", "quest.use.shatter", 3, "shatter"),
	},
	weight = 1.8,
	reward = { gold = gold(86) },
	barks = { accept = 1, half = 1, near = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("listen"),
		-- the anchor crystal_garden of Areas/frostpeak
		Talk.answer("where", Talk.hintAt("frostpeak.lakeGarden", "area.frostpeak_lake")),
	}),
})
-- Q-fabula chapter IV: Halgrim knows the queen's blood in Mira; what Ilvar took from her
q({
	id = "miraBlood",
	level = 87,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = { talk("ghost_halgrim", "quest.miraBlood.halgrim") },
	weight = 1.5,
	reward = { gold = bridgeGold(87) },
	barks = { accept = 1, done = 1, by = "scout_meadows" },
	choices = Talk.onPage(2, {
		Talk.answer("halgrim"),
		Talk.answer("ready"),
	}),
	companion = mira("frostpeak", { 1 }),
})
-- S105 chapter IV: the seal of the Ice Guard to the last brother in the Ice Watch (the delivery moved here from
-- oathWords: the giver of oathWords is Halgrim himself, DECYZJE S105)
q({
	id = "iceWatch",
	level = 88,
	giver = "scout_frostpeak",
	turnIn = "ghost_halgrim",
	pages = 3,
	objectives = {
		reachAt("frostpeak.keep", 30, "place.keep"), -- before the keep
		-- Q-typy-zadan (zabij.md: "iceWatch -> the defence of the Watch with its Commander"): 3 waves of frozen knights
		-- at the keep's gate, the Frost Commander in the last one (was kill 12 frozenKnight in frostpeak_icewatch)
		placed({
			type = "defend",
			n = 3,
			monster = "frozenKnight",
			at = "frostpeak.keep",
			radius = 30,
			place = "place.keep",
			name = "quest.foe.frostCommander",
			area = "frostpeak_icewatch",
		}),
		deliver("orderSeal", nil, "quest.iceWatch.halgrim"),
	},
	weight = 1.8,
	reward = { gold = gold(88) },
	barks = { accept = 1, half = 1, near = 1, done = 1 },
	choices = Talk.onPage(3, { Talk.answer("light"), Talk.answer("seal") }),
	recall = { p1 = "iceGrotto" },
})
-- Q-fabula chapter IV: the banner of House Vael behind the brothers' shields on the Watch's wall (scene vaelBanner)
q({
	id = "vaelBanner",
	level = 89,
	giver = "ghost_halgrim",
	turnIn = "ghost_halgrim",
	pages = 2,
	objectives = {
		mechanic(
			{ "fp_watch_shield_1", "fp_watch_shield_2", "fp_watch_shield_3" },
			"quest.use.takeShield",
			"frozenKnight",
			"quest.foe.oathbreaker"
		),
	},
	weight = 1.75,
	reward = { gold = bridgeGold(89) },
	barks = { accept = 1, half = 1, done = 1, by = "scout_meadows" },
	choices = Talk.onPage(2, {
		Talk.answer("shields"),
		Talk.answer("worthy"),
	}),
	companion = mira("frostpeak", { 1 }),
})
-- S105 chapter IV: the Frost Flower broken and the oath of the Guard sworn by the sword in the ice (the Thorn whole)
q({
	id = "oathWords",
	level = 90,
	giver = "ghost_halgrim",
	turnIn = "scout_frostpeak",
	pages = 4,
	objectives = {
		use("frost_bloom", "quest.use.shatter", 3, "shatter"),
		use("hold_chapel", "quest.use.oath", 5, "oath"),
		kill(4, "frozenKnight", "frostpeak_hold", "elite"),
	},
	weight = 1.8,
	-- Q-fabula: the Thorn of Vael, stage 3 (whole, sworn by the Guard)
	reward = { gold = gold(90) * 2, items = { { id = "blessing_guardian_4", n = 1 } }, cosmetic = "weapon_thorn_whole" },
	barks = { accept = 1, half = 1, done = 1, death = 1 },
	choices = Talk.onPage(4, { Talk.answer("brothers"), Talk.answer("you"), Talk.answer("words") }),
	recall = { done = "oathWords" },
})
-- Q-fabula chapter IV: the brood priest holds the buried pilgrims' camp below the temple terraces
q({
	id = "pilgrimCamp",
	level = 91,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	-- the buried camp (the Elite II lair frostpeak_buriedcamp of Areas/frostpeak)
	objectives = { pack("dragonspawn", "quest.foe.broodPriest", { at = "frostpeak.pilgrimCamp" }) },
	weight = 1.25,
	reward = { gold = bridgeGold(91) },
	barks = { accept = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("pilgrims"),
		Talk.answer("priest"),
	}),
})
q({
	id = "glacier",
	level = 92,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = {
		{ type = "reach", n = 1, map = "frostpeak_cave" },
		{ type = "kill", n = 8, monster = "crystalGuardian", variant = "elite" },
	},
	weight = 2.02,
	reward = { gold = gold(92), items = { { id = "backpack_200", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
})
-- Q-fabula chapter IV: Mira plants the banner of Vael on the Dragon Stairs; hold the camp of the scouts
q({
	id = "stairsCamp",
	level = 93,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = { defend(2, "dragonspawn", { at = "frostpeak.dragonStairs" }, 24, "place.dragonStairs") },
	weight = 1.5,
	reward = { gold = bridgeGold(93) },
	barks = { accept = 1, half = 1, done = 1, by = "scout_meadows" },
	choices = Talk.onPage(2, {
		Talk.answer("banner"),
		Talk.answer("scouts"),
	}),
	companion = mira("frostpeak", { 1 }),
})
-- S105 chapter IV: the cult's waking song in the Dragon Temple; Ilvar on the sanctuary's steps
q({
	id = "dragonTemple",
	level = 94,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 3,
	objectives = {
		kill(10, "dragonspawn", "frostpeak_temple"),
		use("temple_altars", "quest.use.snuff", 3, "snuff"),
		use("temple_colossus", "quest.use.snuff", 3, "snuff"),
	},
	weight = 1,
	reward = { gold = gold(94), items = { { id = "stone_map", n = 1 } } },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(3, { Talk.answer("song"), Talk.answer("cult"), Talk.answer("fires", Talk.focus(2)) }),
})
-- S105 chapter IV: the dragonspawn's obelisk calling the wyrms to the lair
q({
	id = "wyrmSpire",
	level = 95,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = {
		kill(10, "frostWyrm", "frostpeak_wyrmspire"),
		use("wyrm_obelisk", "quest.use.shatter", 3, "shatter"),
	},
	weight = 1,
	reward = { gold = gold(95) },
	barks = { accept = 1, half = 1, done = 1, stuck = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("wyrms"),
		-- the anchor wyrm_obelisk of Areas/frostpeak
		Talk.answer("obelisk", Talk.hintAt("frostpeak.wyrmspire", "area.frostpeak_wyrmspire")),
	}),
})
-- S105 chapter IV: before the dragon, Aldric and Anzelm in the city, then the scouts of the four lands at dawn
q({
	id = "eveOfBattle",
	level = 96,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 3,
	objectives = {
		talk("captain", "quest.eveOfBattle.captain"),
		talk("brother_anzelm", "quest.eveOfBattle.anzelm"),
		reachAt("frostpeak.dragonStairs", 24, "place.dragonStairs"),
	},
	weight = 2.52,
	reward = { gold = gold(96), items = { { id = "stone_return", n = 5 } } },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(3, {
		Talk.answer("captain", Talk.focus(1)),
		Talk.answer("anzelm", Talk.focus(2)),
		Talk.answer("afraid"),
	}),
})
q({
	id = "vaelgrath",
	level = 97,
	giver = "scout_frostpeak",
	turnIn = "captain",
	pages = 3,
	objectives = { { type = "boss", n = 1, boss = "vaelgrath" } },
	reward = {
		exp = exp(99, 1.5),
		gold = gold(100) * 5,
		-- The one Scroll of Unbinding of the story.
		items = { { id = "scroll_unbind", n = 1 }, { id = "blessing_fortune_4", n = 1 } },
		cosmetic = "mountskin_dragonslayer", -- S97: the Dragonslayer's mount colours
	},
	barks = { accept = 1, done = 1 },
})
-- S105 finale: snow on the feast; the dragon had no heart (the finale's chapter card plays first)
q({
	id = "snowInSummer",
	level = 98,
	giver = "captain",
	turnIn = "scout_frostpeak",
	pages = 3,
	objectives = {
		talk("brother_anzelm", "quest.snowInSummer.anzelm"),
		reach("frostpeak_cave"),
	},
	weight = 1.25,
	reward = { gold = gold(98) },
	barks = { accept = 1, half = 1, done = 1 },
	choices = Talk.onPage(3, {
		Talk.answer("feast"),
		-- before the Glacier Heart's mouth (Areas/frostpeak caves: 745 / 0, rot 90; 22 studs out like the cave arrivals)
		Talk.answer("where", Talk.hintAt("frostpeak.glacierCave", "map.frostpeak_cave.name")),
		Talk.answer("anzelm"),
	}),
})
-- S105 finale: the young dragons carried the Heart of Winter away; Sigrun leads the player up the Bone Trail
q({
	id = "dragonsBrood",
	level = 99,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 2,
	objectives = {
		kill(6, "youngFrostDragon", "frostpeak_cave", "elite"),
		-- the fork of the tundra road and the Bone Trail -> along the trail (Areas/frostpeak roads) -> before the ribs of
		-- the wyrm's skeleton (they arch over the trail; Sigrun stops short of them, and voiceOfWinter starts there)
		Talk.escortAt(
			"trapper_sigrun",
			"frostpeak.wyrmBonesEdge",
			30,
			"place.wyrmBones",
			"frostpeak.route.trailToBones"
		),
	},
	weight = 0.4,
	reward = { gold = gold(99) },
	barks = { accept = 1, half = 1, near = 1, done = 1, death = 1 },
	choices = Talk.onPage(2, {
		-- Sigrun waits at the fork (the companion's start)
		Talk.answer("trail", Talk.hintAt("frostpeak.sigrunTrail", "npc.trapper_sigrun.name")),
		Talk.answer("brood"),
	}),
	recall = { p1 = "iceGrotto" },
	companion = Talk.joinAt(
		Talk.lead("trapper_sigrun", "frostpeak", { 2 }, { join = 2, wait = 2, arrive = 1, back = 1 }),
		"frostpeak.sigrunTrail"
	),
})
-- S105 finale: Ilvar's rite in the Rite Circle under the Spire's summit (Sigrun walks the player up to it)
q({
	id = "voiceOfWinter",
	level = 99,
	giver = "scout_frostpeak",
	turnIn = "scout_frostpeak",
	pages = 4,
	objectives = {
		reachAt("frostpeak.summit", 24, "place.summit"),
		-- Q-fabula (fabula.md §2): Brother Ilvar fights in three phases instead of a hold after sixteen kills: the voice
		-- (he alone), the frost (ice elementals shield him), the statue (the frozen brothers of the Guard shield him)
		miniboss("necromancer", "quest.foe.ilvar", { at = "frostpeak.summit" }, {
			{ at = 0.66, guard = "iceElemental", guards = 3, shield = true, say = "quest.voiceOfWinter.phase2" },
			{ at = 0.33, guard = "frozenKnight", guards = 3, shield = true, say = "quest.voiceOfWinter.phase3" },
		}),
		-- the rite is broken only once he has fallen (Logic/SideQuests.waiting)
		after(2, use("summit_rite", "quest.use.breakRite", 5, "rite")),
	},
	weight = 0.6,
	reward = { gold = gold(99) * 2, items = { { id = "blessing_sage_4", n = 1 } } },
	barks = { accept = 1, half = 1, near = 1, done = 1 },
	choices = Talk.onPage(4, {
		Talk.answer("alone"),
		Talk.answer("turn"),
		Talk.answer("supplies", Talk.gift("potion_mana_5", 2)),
	}),
	-- where dragonsBrood left her, before the wyrm's ribs
	companion = Talk.joinAt(
		Talk.follow("trapper_sigrun", "frostpeak", { 1 }, { join = 1, wait = 1, back = 1 }),
		"frostpeak.wyrmBonesEdge"
	),
})
-- S105 finale: the Thorn of Vael in the Heart of Winter, the hundredth level, and the first spring of Vaelthorn
-- S105 finale: the Thorn of Vael in the Heart of Winter and the first spring of Vaelthorn. Q-fabula: the epilogue right
-- after the rite, without the wall of level 100 (fabula.md §3); level 100 is endAndBeginning
q({
	id = "firstSpring",
	level = 99,
	giver = "scout_frostpeak",
	turnIn = "captain",
	pages = 4,
	objectives = {
		use("summit_thorn", "quest.use.thorn", 5, "thorn"),
	},
	weight = 1,
	-- gold, the title thornbearer (Data/Titles) and the skin
	reward = { gold = gold(100) * 3, items = { { id = "stone_return", n = 1 } }, cosmetic = "mountskin_spring" },
	barks = { accept = 1, done = 1 }, -- Q-fabula: one step, no half
	choices = Talk.onPage(4, { Talk.answer("stay"), Talk.answer("city"), Talk.answer("thorn") }),
	recall = { done = "eveOfBattle" },
})
-- Q-fabula: level 100 on its own after the story (fabula.md §3, "The End and the Beginning"): the title springwarden
q({
	id = "endAndBeginning",
	level = 100,
	giver = "captain",
	turnIn = "captain",
	pages = 2,
	objectives = { { type = "level", n = 1, level = 100 } },
	-- level 100 needs no EXP (nothing left to earn)
	reward = { exp = 0, gold = gold(100) },
	barks = { accept = 1, done = 1 },
	choices = Talk.onPage(2, {
		Talk.answer("hundred"),
		Talk.answer("thanks"),
	}),
})

-- S102 (B2a): one EXP rule for the story. A quest with `weight` gets floor(scale(band) x expToNext(level) x weight),
-- where scale is STORY_STEP in the band 1-19 (frozen in S91: the old story already gives more than TARGET.main there)
-- and, in every band listed in STORY_BANDS (S103 adds 20, S104 45, S105 70), the share that makes the band's story
-- EXP (the fixed rewards of its quests without a boss objective plus the weighted ones) equal TARGET.main of the
-- band's EXP. Fixed rewards stay only on the boss quests (chapter finales) and the old quests 1-19 (S109:
-- toDuskwood weighted too).
local STORY_STEP = 0.05
local STORY_BANDS: { number } = {
	20, -- S103: chapter II
	45, -- S104: chapter III
	70, -- S105: chapter IV
}
local STORY_SCALE: { [number]: number } = {}

local function hasBoss(quest: MainQuest): boolean
	for _, objective in quest.objectives do
		if objective.type == "boss" then
			return true
		end
	end
	return false
end

local function settleStory()
	local weighted: { [number]: number } = {} -- band start -> sum of expToNext x weight
	for _, quest in list do
		local weight = STORY_WEIGHT[quest.id]
		if weight then
			local lo = QuestBudget.bandOf(quest.level)
			weighted[lo] = (weighted[lo] or 0) + Exp.expToNext(quest.level) * weight
		end
	end
	for lo, sum in weighted do
		if table.find(STORY_BANDS, lo) then
			local fixed = 0
			for _, quest in list do
				if STORY_WEIGHT[quest.id] == nil and not hasBoss(quest) and QuestBudget.bandOf(quest.level) == lo then
					fixed += quest.reward.exp
				end
			end
			local budget = math.floor(QuestBudget.bandExp(lo) * QuestBudgetData.TARGET.main) - fixed
			assert(budget > 0, `Main: no story EXP left in the band from {lo} (fixed {fixed})`)
			STORY_SCALE[lo] = budget / sum
		elseif lo == 1 then
			STORY_SCALE[1] = STORY_STEP
		else
			for _, quest in list do
				if STORY_WEIGHT[quest.id] and QuestBudget.bandOf(quest.level) == lo then
					error(`Main: {quest.id} has a weight in the band from {lo}: add the band to STORY_BANDS`)
				end
			end
		end
	end
	for _, quest in list do
		local weight = STORY_WEIGHT[quest.id]
		if weight then
			local lo = QuestBudget.bandOf(quest.level)
			quest.reward.exp = math.floor(STORY_SCALE[lo] * Exp.expToNext(quest.level) * weight)
		end
	end
end
settleStory()

local byId: { [string]: MainQuest } = {}
local indexOf: { [string]: number } = {}
for i, quest in list do
	byId[quest.id] = quest
	indexOf[quest.id] = i
end

-- S102: chapters by region (story.chapter.<n>); a chapter starts at its `first` quest. S105: the finale (n = 5).
export type Chapter = { n: number, first: string, region: string?, final: boolean? }
local CHAPTERS: { Chapter } = {
	{ n = 1, first = "arrival", region = "meadows" },
	{ n = 2, first = "toDuskwood", region = "duskwood" },
	{ n = 3, first = "ashen", region = "ashen" },
	{ n = 4, first = "frostpeak", region = "frostpeak" },
	{ n = 5, first = "snowInSummer", region = "frostpeak", final = true }, -- S105: the finale "The First Spring"
}

-- The chapter of a story quest (the highest one whose first quest is not after it; unknown ids: 1).
local function chapterOf(questId: string): number
	local index = indexOf[questId]
	if not index then
		return 1
	end
	local best = 1
	for _, chapter in CHAPTERS do
		local first = indexOf[chapter.first]
		if first and first <= index and chapter.n > best then
			best = chapter.n
		end
	end
	return best
end

-- Q-nagrody (docs/zespol/questy/R01/nagrody.md, proposal 4): the story's gear ladder from level 16. Every 4-5 story
-- quests one item of Config.SideQuest.choiceCount to choose ("normal": Unique class gear, item level = the quest's,
-- capped at the character's, Logic/SideQuests.rollChoice), and the last quest of every chapter a Heroic one ("final").
-- Quests under 16 keep their rewards (the first hour has its own owner).
local CHOICE_FROM = 16
local GEAR_STEPS: { string } = {
	-- chapter II
	"ruins",
	"elderHeart",
	"barrow",
	-- chapter III
	"warcampCages",
	"emberCores",
	"burntTemple",
	"ashRoad",
	"ghashaVision",
	-- chapter IV
	"trappersCamp",
	"harpyRocks",
	"mammothTundra",
	"frozenLake",
	"oathWords",
	"dragonTemple",
	-- the finale
	"firstSpring",
}

-- The chapter `questId` ends (its last quest in Main.list order), nil when it ends none.
local function chapterEnd(questId: string): number?
	local index = indexOf[questId]
	if not index then
		return nil
	end
	local n = chapterOf(questId)
	local nextQuest = list[index + 1]
	if nextQuest == nil or chapterOf(nextQuest.id) ~= n then
		return n
	end
	return nil
end

for _, id in GEAR_STEPS do
	local quest = byId[id]
	assert(quest, `Main: unknown gear step {id}`)
	assert(quest.level >= CHOICE_FROM, `Main: gear step {id} under level {CHOICE_FROM}`)
	quest.reward.choice = "normal"
end
for _, quest in list do
	if quest.level >= CHOICE_FROM and chapterEnd(quest.id) then
		quest.reward.choice = "final"
	end
end

return table.freeze({
	list = list,
	byId = byId,
	indexOf = indexOf,
	get = function(id: string): MainQuest?
		return byId[id]
	end,
	CHAPTERS = table.freeze(CHAPTERS),
	chapterOf = chapterOf,
	-- Q-nagrody: the chapter a quest ends (the chapter card, the Heroic choice), the gear ladder's first level
	chapterEnd = chapterEnd,
	CHOICE_FROM = CHOICE_FROM,
	-- S102 (B2a): the story EXP rule (tests and the S109 audit read it)
	STORY_STEP = STORY_STEP,
	STORY_BANDS = table.freeze(STORY_BANDS),
	STORY_SCALE = table.freeze(STORY_SCALE),
	STORY_WEIGHT = table.freeze(STORY_WEIGHT),
	-- A quest can be accepted this many levels before its recommended level.
	LEVEL_SLACK = 2,
})
