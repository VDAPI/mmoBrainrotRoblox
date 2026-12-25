--!strict
-- S101b (DESIGN-15 §3.5): quest dialogue. Answers (Logic/Dialogue: canSay, pages, recall, focus, hint, validation),
-- comments (Logic/Barks: events, limiter, speaker, picks, validation), the texts of both languages and the content
-- minimums every quest session fills in: S102-S105 add their story quests to NEW_QUESTS.S10x and their chapter to
-- COMPANION_GROUPS.S10x (S103-S105 also BARKS_ONLY.S10x: the chapter's existing quests), S106-S108 their side quests
-- and region. S109 audits the whole data ("Dialogue audit (S109)" at the end).

local fs = require("@lune/fs")

local Barks = require("../src/shared/Logic/Barks")
local Config = require("../src/shared/Config")
local Dialogue = require("../src/shared/Logic/Dialogue")
local Quests = require("../src/shared/Data/Quests")
local Talk = require("../src/shared/Data/Quests/Talk")
local Test = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- Content minimums (DESIGN-15 §3.5) -------------------------------------------------------------------------------

-- New quests of a session (S102-S105: story ids, S106-S108: side ids of the region), e.g.
-- NEW_QUESTS.S102 = { "frostSign", ... }: each has a page with 2-3 answers and every event of Barks.required.
local NEW_QUESTS: { [string]: { string } } = {
	S102 = { "frostRuins", "frostSign", "warrenCharms", "warCouncil" },
	S103 = {
		"moonstone",
		"lostHunters",
		"houseOfVael",
		"elderHeart",
		"turncoat",
		"barrow",
		"witchCounsel",
		"cryptGate",
		"queensLegacy",
	},
	S104 = {
		"deadOasis",
		"warcampCages",
		"mineDepths",
		"emberCores",
		"burntTemple",
		"wyvernLair",
		"ashRoad",
		"runesOfBinding",
		"forgeChains",
		"coldFire",
	},
	-- S105: chapter IV (the Frost Peaks) and the finale
	S105 = {
		"trappersCamp",
		"iceGrotto",
		"harpyRocks",
		"mammothTundra",
		"frozenHold",
		"frozenLake",
		"iceWatch",
		"oathWords",
		"dragonTemple",
		"wyrmSpire",
		"eveOfBattle",
	},
	S105f = { "snowInSummer", "dragonsBrood", "voiceOfWinter", "firstSpring" },
	-- Q-pierwsza-godzina (2026-12-16): the first mini-boss of the story (SPOJNE §9, Basior at 7)
	QpierwszaGodzina = { "wolfAlpha" },
	-- Q-fabula (2026-12-15): Mira's arc, the bridges of 45-99 and level 100
	Qfabula = {
		"miraSign",
		"miraLetters",
		"ribcageSpy",
		"springDefence",
		"emberWatch",
		"miraFountain",
		"wyvernMother",
		"miraTaken",
		"miraTrail",
		"ghashaVision",
		"azgorGate",
		"miraNorth",
		"ribbonCairn",
		"sigrunSnares",
		"avalancheWatch",
		"colossusRoad",
		"tundraStone",
		"breachWatch",
		"miraRescue",
		"miraBlood",
		"vaelBanner",
		"pilgrimCamp",
		"stairsCamp",
		"endAndBeginning",
	},
	-- S106: the Duskwood side arcs
	S106 = {
		"side_moonOil",
		"side_darkLanterns",
		"side_boneTree",
		"side_lampLighter",
		"side_clayJars",
		"side_smokedHives",
		"side_stolenHoney",
		"side_oldShaggy",
		"side_nameless",
		"side_servantTokens",
		"side_householdRoll",
		"side_restingPlace",
		"side_rotSap",
		"side_ghoulBurrows",
		"side_rotCure",
		"side_falseMarks",
		"side_lostLetters",
		"side_cultCages",
		"side_eelTraps",
		"side_trollToll",
		"side_trollHoard",
		"side_hexCharms",
		"side_hexPouches",
		"side_witchCauldron",
		"side_roadCut",
		"side_batRoost",
		"side_apprentice",
	},
	-- S107: the Ashen side arcs
	S107 = {
		"side_ash_salve",
		"side_ash_glands",
		"side_ash_den",
		"side_ash_cask",
		"side_ash_wells",
		"side_ash_seals",
		"side_ash_rite",
		"side_ash_drum",
		"side_ash_fang",
		"side_ash_silver",
		"side_ash_partners",
		"side_ash_columns",
		"side_ash_claim",
		"side_ash_chimneys",
		"side_ash_heirlooms",
		"side_ash_names",
		"side_ash_lookout",
		"side_ash_eyes",
		"side_ash_nest",
		"side_ash_king",
		"side_ash_wards",
		"side_ash_altar",
		"side_ash_masks",
		"side_ash_wagons",
		"side_ash_avenue",
		"side_ash_mirror",
	},
	-- S108: the Frost Peaks side arcs
	S108 = {
		"side_fp_flask",
		"side_fp_ribbons",
		"side_fp_howl",
		"side_fp_snares",
		"side_fp_ledge",
		"side_fp_sledge",
		"side_fp_horn",
		"side_fp_boulders",
		"side_fp_matriarch",
		"side_fp_colossi",
		"side_fp_thrones",
		"side_fp_verse",
		"side_fp_icehole",
		"side_fp_boat",
		"side_fp_hoard",
		"side_fp_tusks",
		"side_fp_stampede",
		"side_fp_warhorn",
		"side_fp_squire",
		"side_fp_shields",
		"side_fp_spurs",
		"side_fp_letter",
		"side_fp_clutches",
		"side_fp_bonetrail",
		"side_fp_treatise",
	},
	-- Q-poboczne (2026-12-15): the new side quests (the lantern arc's trail and end, five Frost Peaks encounters)
	Qpoboczne = {
		"side_lanternTrail",
		"side_lastLight",
		"side_fp_cairnNight",
		"side_fp_snareThief",
		"side_fp_giantThane",
		"side_fp_watchNight",
		"side_fp_broodWarden",
	},
}

-- Groups of a session that need at least two quests with a companion among its NEW_QUESTS: S102-S105
-- { chapter = n } (story quests of the chapter's level band), S106-S108 { map = "duskwood" | "ashen" | "frostpeak" }
-- (side quests whose companion walks on that map).
local COMPANION_GROUPS: { [string]: { { chapter: number?, map: string? } } } = {
	S102 = { { chapter = 1 } },
	S103 = { { chapter = 2 } },
	S104 = { { chapter = 3 } },
	S105 = { { chapter = 4 } },
	S105f = { { chapter = 5 } },
	S106 = { { map = "duskwood" } },
	S107 = { { map = "ashen" } }, -- Orren (side_ash_wells) and Ezra (side_ash_king) lead
	-- Sigrun (side_fp_ledge) and Torvi (side_fp_boat) lead, Ragnvald follows (side_fp_thrones)
	S108 = { { map = "frostpeak" } },
}

-- Existing quests that got comments only (no answers): every event of Barks.required.
local BARKS_ONLY: { [string]: { string } } = {
	S101b = {
		-- the story 1-20
		"arrival",
		"healer",
		"smith",
		"portal",
		"firstHunt",
		"gearUp",
		"wolves",
		"wolfFangs",
		"boars",
		"herbs",
		"banditRoad",
		"banditOrders",
		"goblinCamp",
		"mosshollow",
		"grimrok",
		-- the 28 side quests of the Meadows
		"side_granary",
		"side_rabbits",
		"side_fence",
		"side_sheep",
		"side_grainCart",
		"side_shrine",
		"side_stoneCircle",
		"side_father",
		"side_toads",
		"side_venom",
		"side_net",
		"side_roast",
		"side_woodcutter",
		"side_logs",
		"side_shiny",
		"side_mill",
		"side_smugglers",
		"side_wagon",
		"side_goods",
		"side_wanted",
		"side_ore",
		"side_tools",
		"side_tunnels",
		"side_totem",
		"side_foreman",
		"side_hunter",
		"side_bears",
		"side_den",
		-- the stable arc (S96)
		"side_stable_harness",
		"side_stable_stallion",
		"side_stable_ride",
	},
	-- S103: the old quests of story chapter II
	S103 = { "toDuskwood", "werewolves", "ruins", "ents", "cult", "swamp", "crypt", "morvane" },
	-- S104: the old quests of story chapter III
	S104 = { "ashen", "orcs", "golems", "deepforge", "azgor" },
	-- S105: the old quests of story chapter IV
	S105 = { "frostpeak", "giants", "glacier", "vaelgrath" },
}

-- Existing quests that got answers, page variants and a companion in S101b (every effect kind is in the data).
local RETROFIT = {
	S101b = {
		choices = { "side_venom", "side_bears", "side_den" },
		recall = { "side_den" },
		companion = { "side_den" },
	},
}

-- S105: chapter 5 = the finale (97-100)
local CHAPTER_LEVELS = { { 1, 20 }, { 20, 45 }, { 45, 70 }, { 70, 100 }, { 97, 100 } }

local function questOf(id: string): any
	return Quests.Main.get(id) or Quests.npcQuest(id)
end

local function hasKey(key: string): boolean
	return (pl :: any)[key] ~= nil and (en :: any)[key] ~= nil
end

local function has(key: string): boolean
	return hasKey(key)
end

-- character.quests for the tests
local function quests(fields: { [string]: any }?): any
	local out: any = {
		main = nil,
		mainDone = 0,
		daily = { day = 0, list = {}, rerolls = 0 },
		side = { active = {}, done = {} },
		said = {},
	}
	for key, value in fields or {} do
		out[key] = value
	end
	return out
end

-- A side quest of the tests (Wit gives, Ysolde takes, two objectives).
local function fakeSide(choices: any?): any
	return {
		id = "test_side",
		level = 5,
		giver = "fisher_wit",
		turnIn = "alchemist",
		arc = "pond",
		pages = 3,
		requires = { "side_toads" },
		objectives = {
			{ type = "kill", n = 2, monster = "swampToad" },
			{ type = "collect", n = 2, item = "toadVenom", monster = "swampToad", chance = 1 },
		},
		reward = { exp = 1, gold = 1 },
		choices = choices or Talk.onPage(2, { Talk.answer("a"), Talk.answer("b", Talk.focus(2)) }),
		barks = { accept = 1, half = 2, done = 1 },
	}
end

-- The story's healer quest with answers on its single page (or on the hand-in page).
local function fakeMain(choices: any?): any
	local quest: any = table.clone(assert(Quests.Main.get("healer")))
	quest.pages = nil -- S102: healer has offer pages now; the fake is a story quest without them
	quest.choices = choices or Talk.onText({ Talk.answer("yes"), Talk.answer("no") })
	return quest
end

describe("Dialogue: answers (S101b T1)", function()
	it("the data is valid", function()
		expect(Dialogue.validate()).toEqual({})
	end)

	it("canSay on a side quest: offered, active, answered, not offered, wrong NPC, unknown", function()
		local quest = fakeSide()
		local ready = quests({ side = { active = {}, done = { side_toads = true } } })
		expect(Dialogue.canSay(ready, 5, "side", quest, "a", "fisher_wit")).toBe(true)
		local active = quests({
			side = { active = { test_side = { progress = { 1, 0 }, used = {} } }, done = { side_toads = true } },
		})
		expect(Dialogue.canSay(active, 5, "side", quest, "b", "fisher_wit")).toBe(true)
		-- Q-dialogi: every answer may be given, each once (the first in said[questId], later ones "<questId>/<id>")
		local said = quests({ side = { active = {}, done = { side_toads = true } }, said = { test_side = "a" } })
		expect(select(2, Dialogue.canSay(said, 5, "side", quest, "a", "fisher_wit"))).toBe("quest.say.already")
		expect(Dialogue.canSay(said, 5, "side", quest, "b", "fisher_wit")).toBe(true)
		said.said["test_side/b"] = "b"
		expect(select(2, Dialogue.canSay(said, 5, "side", quest, "b", "fisher_wit"))).toBe("quest.say.already")
		-- level too low, requirement missing, done, wrong NPC
		expect(select(2, Dialogue.canSay(ready, 1, "side", quest, "a", "fisher_wit"))).toBe("quest.say.notOffered")
		expect(select(2, Dialogue.canSay(quests(), 5, "side", quest, "a", "fisher_wit"))).toBe("quest.say.notOffered")
		local done = quests({ side = { active = {}, done = { side_toads = true, test_side = true } } })
		expect(select(2, Dialogue.canSay(done, 5, "side", quest, "a", "fisher_wit"))).toBe("quest.say.notOffered")
		expect(select(2, Dialogue.canSay(ready, 5, "side", quest, "a", "alchemist"))).toBe("quest.say.notOffered")
		expect(select(2, Dialogue.canSay(ready, 5, "side", quest, "zzz", "fisher_wit"))).toBe("quest.say.unknown")
		local bare = fakeSide()
		bare.choices = nil
		expect(select(2, Dialogue.canSay(ready, 5, "side", bare, "a", "fisher_wit"))).toBe("quest.say.unknown")
		-- complete: the offer page is not shown any more
		local complete = quests({
			side = { active = { test_side = { progress = { 2, 2 }, used = {} } }, done = { side_toads = true } },
		})
		expect(select(2, Dialogue.canSay(complete, 5, "side", quest, "a", "fisher_wit"))).toBe("quest.say.notOffered")
	end)

	it("canSay on a hand-in page: only with every objective done, at the turn-in NPC", function()
		local quest = fakeSide(Talk.onDone({ Talk.answer("a"), Talk.answer("b", Talk.gift("potion_hp_1", 1)) }))
		local open = quests({
			side = { active = { test_side = { progress = { 2, 1 }, used = {} } }, done = { side_toads = true } },
		})
		local complete = quests({
			side = { active = { test_side = { progress = { 2, 2 }, used = {} } }, done = { side_toads = true } },
		})
		expect(select(2, Dialogue.canSay(open, 5, "side", quest, "a", "alchemist"))).toBe("quest.say.notOffered")
		expect(select(2, Dialogue.canSay(complete, 5, "side", quest, "a", "fisher_wit"))).toBe("quest.say.notOffered")
		expect(Dialogue.canSay(complete, 5, "side", quest, "a", "alchemist")).toBe(true)
		-- the story: hand-in at the turn-in NPC with the quest complete
		local main = fakeMain(Talk.onDone({ Talk.answer("yes"), Talk.answer("no") }))
		local mainOpen = quests({ main = { id = "healer", progress = { 0 } }, mainDone = 1 })
		local mainDone = quests({ main = { id = "healer", progress = { 1 } }, mainDone = 1 })
		expect(select(2, Dialogue.canSay(mainOpen, 5, "main", main, "yes", "healer"))).toBe("quest.say.notOffered")
		expect(Dialogue.canSay(mainDone, 5, "main", main, "yes", "healer")).toBe(true)
		expect(select(2, Dialogue.canSay(mainDone, 5, "main", main, "yes", "captain"))).toBe("quest.say.notOffered")
	end)

	it("canSay on the story's text page: the next quest at its giver, or in progress at the turn-in NPC", function()
		-- start-R02: the healer's quest is the 4th, from Mira after the first hunt
		local quest = fakeMain()
		expect(Dialogue.canSay(quests({ mainDone = 3 }), 1, "main", quest, "yes", "scout_meadows")).toBe(true)
		expect(select(2, Dialogue.canSay(quests({ mainDone = 3 }), 1, "main", quest, "yes", "healer"))).toBe(
			"quest.say.notOffered"
		)
		-- not the next story quest (chain)
		expect(select(2, Dialogue.canSay(quests({ mainDone = 2 }), 1, "main", quest, "yes", "scout_meadows"))).toBe(
			"quest.say.notOffered"
		)
		local running = quests({ main = { id = "healer", progress = { 0 } }, mainDone = 1 })
		expect(Dialogue.canSay(running, 1, "main", quest, "no", "healer")).toBe(true)
		-- another story quest is active
		local other = quests({ main = { id = "arrival", progress = { 0 } }, mainDone = 1 })
		expect(select(2, Dialogue.canSay(other, 1, "main", quest, "no", "captain"))).toBe("quest.say.notOffered")
		-- the level does not allow the next quest yet
		local later = fakeMain()
		later.id = "wolfFangs"
		later.level = 4
		later.giver = "scout_meadows"
		expect(select(2, Dialogue.canSay(quests({ mainDone = 7 }), 1, "main", later, "yes", "scout_meadows"))).toBe(
			"quest.say.notOffered"
		)
		expect(Dialogue.canSay(quests({ mainDone = 7 }), 4, "main", later, "yes", "scout_meadows")).toBe(true)
	end)

	it("pageOf for every mode of both kinds", function()
		local side = fakeSide()
		local main = fakeMain()
		expect(Dialogue.pageOf(side, "side", "offer", 2)).toBe("p2")
		expect(Dialogue.pageOf(side, "side", "active", 1)).toBe("progress")
		expect(Dialogue.pageOf(side, "side", "turnIn", 1)).toBe("done")
		expect(Dialogue.pageOf(main, "main", "offer", 1)).toBe("text")
		expect(Dialogue.pageOf(main, "main", "active", 1)).toBe("text")
		expect(Dialogue.pageOf(main, "main", "turnIn", 1)).toBe("done")
		-- S102: a story quest with pages
		local paged = fakeMain()
		paged.pages = 3
		expect(Dialogue.pageOf(paged, "main", "offer", 3)).toBe("p3")
		expect(Dialogue.pageName(2)).toBe("p2")
		expect(Dialogue.pageName("done")).toBe("done")
	end)

	it("pageKey picks the variant of an earlier answer when the text exists", function()
		local quest = fakeSide()
		quest.recall = { p1 = "side_bears", done = "test_side" }
		local q = quests({ said = { side_bears = "quiet", test_side = "b" } })
		local known = { ["quest.test_side.p1.quiet"] = true }
		local function lookup(key: string): boolean
			return known[key] == true
		end
		expect(Dialogue.pageKey(quest, "p1", q, lookup)).toBe("quest.test_side.p1.quiet")
		expect(Dialogue.pageKey(quest, "done", q, lookup)).toBe("quest.test_side.done")
		expect(Dialogue.pageKey(quest, "p2", q, lookup)).toBe("quest.test_side.p2")
		expect(Dialogue.pageKey(quest, "p1", quests(), lookup)).toBe("quest.test_side.p1")
		-- a broken `said` is ignored
		expect(Dialogue.pageKey(quest, "p1", quests({ said = 5 }), lookup)).toBe("quest.test_side.p1")
		expect(Dialogue.saidOf({ said = { x = 3 } }, "x")).toBeNil()
		expect(Dialogue.saidOf(nil, "x")).toBeNil()
	end)

	it("focusOf and hintOf read the saved answer", function()
		local quest = fakeSide(Talk.onPage(1, {
			Talk.answer("a", Talk.focus(2)),
			Talk.answer("b", Talk.hint("meadows", 1, 2, "area.meadows_toadmire")),
		}))
		expect(Dialogue.focusOf(quest, quests({ said = { test_side = "a" } }))).toBe(2)
		expect(Dialogue.hintOf(quest, quests({ said = { test_side = "a" } }))).toBeNil()
		local hint: any = Dialogue.hintOf(quest, quests({ said = { test_side = "b" } }))
		expect(hint.x).toBe(1)
		expect(hint.map).toBe("meadows")
		expect(Dialogue.focusOf(quest, quests())).toBeNil()
		-- Q-dialogi: a later answer's effect counts too
		local both = quests({ said = { test_side = "a", ["test_side/b"] = "b" } })
		expect(Dialogue.focusOf(quest, both)).toBe(2)
		expect((Dialogue.hintOf(quest, both) :: any).map).toBe("meadows")
		expect(Dialogue.saidAll(both, quest)).toEqual({ "a", "b" })
		expect(Dialogue.badgeOf(Dialogue.option(quest, "b"))).toBe("hint")
	end)

	it("saidSlot keeps the first answer where an old save has it, later ones apart (Q-dialogi)", function()
		local quest = fakeSide()
		local q = quests()
		expect(Dialogue.saidSlot(q, "test_side", "b")).toBe("test_side")
		q.said.test_side = "b"
		expect(Dialogue.saidSlot(q, "test_side", "a")).toBe("test_side/a")
		expect(Dialogue.hasSaid(q, "test_side", "b")).toBe(true)
		expect(Dialogue.hasSaid(q, "test_side", "a")).toBe(false)
		q.said["test_side/a"] = "a"
		expect(Dialogue.hasSaid(q, "test_side", "a")).toBe(true)
		-- the first answer still picks the `recall` variants
		expect(Dialogue.saidOf(q, "test_side")).toBe("b")
		expect(Dialogue.saidAll(q, quest)).toEqual({ "b", "a" })
	end)

	it("the validator catches broken pages", function()
		local function problems(quest: any, kind: any): number
			return #Dialogue.validate({ { kind = kind, quest = quest } })
		end
		expect(problems(fakeSide(), "side")).toBe(0)
		expect(problems(fakeMain(), "main")).toBe(0)
		expect(problems(fakeSide(Talk.onPage(1, { Talk.answer("a") })), "side")).toBe(1)
		local four = { Talk.answer("a"), Talk.answer("b"), Talk.answer("c"), Talk.answer("d") }
		expect(problems(fakeSide(Talk.onPage(1, four)), "side")).toBe(1)
		expect(problems(fakeSide(Talk.onPage(1, { Talk.answer("a"), Talk.answer("a") })), "side")).toBe(1)
		expect(problems(fakeSide(Talk.onPage(1, { Talk.answer("a b"), Talk.answer("c") })), "side")).toBe(1)
		expect(problems(fakeSide(Talk.onPage(4, { Talk.answer("a"), Talk.answer("b") })), "side")).toBe(1)
		expect(problems(fakeSide(Talk.onText({ Talk.answer("a"), Talk.answer("b") })), "side")).toBe(1)
		local paged = fakeMain()
		paged.pages = 2
		expect(problems(paged, "main")).toBe(1)
		local hintDone =
			Talk.onDone({ Talk.answer("a", Talk.hint("meadows", 0, 0, "area.meadows_toadmire")), Talk.answer("b") })
		expect(problems(fakeSide(hintDone), "side")).toBe(1)
		local twoItems = Talk.onPage(1, {
			Talk.answer("a", Talk.gift("potion_hp_1", 1)),
			Talk.answer("b", Talk.gift("potion_mana_1", 1)),
		})
		expect(problems(fakeSide(twoItems), "side")).toBe(1)
		local notGift = Talk.onPage(1, { Talk.answer("a", Talk.gift("backpack_30", 1)), Talk.answer("b") })
		expect(problems(fakeSide(notGift), "side")).toBe(1)
		local tooMany = Talk.onPage(1, { Talk.answer("a", Talk.gift("potion_hp_1", 99)), Talk.answer("b") })
		expect(problems(fakeSide(tooMany), "side")).toBe(1)
		local badHint =
			Talk.onPage(1, { Talk.answer("a", Talk.hint("nowhere", 0, 0, "no.such.key")), Talk.answer("b") })
		expect(problems(fakeSide(badHint), "side")).toBe(2)
		expect(problems(fakeSide(Talk.onPage(1, { Talk.answer("a", Talk.focus(3)), Talk.answer("b") })), "side")).toBe(
			1
		)
		-- recall from a later quest, from a quest without answers, on a page that does not exist
		local laterRecall = fakeSide()
		laterRecall.recall = { p1 = "side_den" }
		expect(problems(laterRecall, "side")).toBe(1)
		local noChoices = fakeSide()
		noChoices.recall = { p1 = "side_toads" }
		expect(problems(noChoices, "side")).toBe(1)
		local badPage = fakeSide()
		badPage.requires = { "side_bears" }
		badPage.recall = { p9 = "side_bears", text = "side_bears" }
		expect(problems(badPage, "side")).toBe(2)
		local earlierRecall = fakeSide()
		earlierRecall.requires = { "side_bears" }
		earlierRecall.recall = { p1 = "side_bears", progress = "side_bears" }
		expect(problems(earlierRecall, "side")).toBe(0)
		local unknown = fakeSide()
		unknown.recall = { p1 = "no_such_quest" }
		expect(problems(unknown, "side")).toBe(1)
	end)

	it("every gift is a small consumable that exists", function()
		for id, n in Config.Dialogue.gifts do
			-- S104: an elixir too (elixir_resFire before the Wyvern Lair)
			expect(string.match(id, "^potion_") ~= nil or string.match(id, "^elixir_") ~= nil).toBe(true)
			expect(n >= 1 and n <= 5).toBe(true)
		end
	end)
end)

-- Comments ---------------------------------------------------------------------------------------------------------

local function sideState(active: { [string]: any }): any
	return quests({ side = { active = active, done = {} } })
end

describe("Barks: comments (S101b T2)", function()
	it("the data is valid", function()
		expect(Barks.validate()).toEqual({})
	end)

	it("events: accept, half, done, half and done at once, gone, without barks", function()
		local before = sideState({})
		local accepted = sideState({ side_bears = { progress = { 0, 0 }, used = {} } })
		expect(Barks.events(before, accepted)).toEqual({ { quest = "side_bears", kind = "side", event = "accept" } })
		-- Q-poboczne: side_bears = the scarred bear (1) + 4 claws, half at 3 of 5
		local almost = sideState({ side_bears = { progress = { 1, 1 }, used = {} } })
		local half = sideState({ side_bears = { progress = { 1, 2 }, used = {} } })
		expect(Barks.events(accepted, almost)).toEqual({})
		expect(Barks.events(almost, half)).toEqual({ { quest = "side_bears", kind = "side", event = "half" } })
		expect(Barks.events(half, half)).toEqual({})
		local full = sideState({ side_bears = { progress = { 1, 4 }, used = {} } })
		expect(Barks.events(half, full)).toEqual({ { quest = "side_bears", kind = "side", event = "done" } })
		expect(Barks.events(accepted, full)).toEqual({ { quest = "side_bears", kind = "side", event = "done" } })
		expect(Barks.events(full, sideState({}))).toEqual({})
		-- the S98 boss quests have no comments
		expect(Barks.events(before, sideState({ boss_grimrok = { progress = { 0 }, used = {} } }))).toEqual({})
		-- the story first; a story quest that appears complete says done
		local main = quests({ main = { id = "portal", progress = { 1 } }, side = accepted.side })
		expect(Barks.events(before, main)).toEqual({
			{ quest = "portal", kind = "main", event = "done" },
			{ quest = "side_bears", kind = "side", event = "accept" },
		})
		-- missing tables are tolerated
		expect(Barks.events(nil, nil)).toEqual({})
	end)

	it("the limiter keeps the pace", function()
		local c = Config.Barks
		local l = Barks.newLimiter()
		expect(Barks.allow(l, "a", "accept", 0)).toBe(true)
		expect(Barks.allow(l, "b", "accept", c.gap - 1)).toBe(false)
		expect(Barks.allow(l, "b", "accept", c.gap)).toBe(true)
		expect(Barks.allow(l, "a", "accept", c.gap * 2)).toBe(c.gap * 2 >= c.sameEvent)
		local m = Barks.newLimiter()
		local t = 0
		local said = 0
		for i = 1, 10 do
			if Barks.allow(m, `q{i}`, "half", t) then
				said += 1
			end
			t += 1
		end
		expect(said).toBe(1)
		local stuck = Barks.newLimiter()
		expect(Barks.allow(stuck, "q", "stuck", 0)).toBe(true)
		expect(Barks.allow(stuck, "q", "stuck", c.stuckRepeat - 1)).toBe(false)
		expect(Barks.allow(stuck, "q", "stuck", c.stuckRepeat)).toBe(true)
		local death = Barks.newLimiter()
		expect(Barks.allow(death, "q", "death", 0)).toBe(true)
		expect(Barks.allow(death, "q", "death", c.deathRepeat - 1)).toBe(false)
		expect(Barks.allow(death, "q", "death", c.deathRepeat)).toBe(true)
		local same = Barks.newLimiter()
		expect(Barks.allow(same, "q", "half", 0)).toBe(true)
		expect(Barks.allow(same, "q", "half", c.sameEvent - 1)).toBe(false)
		expect(Barks.allow(same, "q", "half", c.sameEvent)).toBe(true)
	end)

	it("perMinute caps a window of 60 seconds", function()
		local c = Config.Barks
		local l = Barks.newLimiter()
		l.recent = {}
		for i = 1, c.perMinute do
			table.insert(l.recent, 100 + i)
		end
		l.last = 100
		expect(Barks.allow(l, "x", "half", 100 + c.gap)).toBe(false)
		expect(Barks.allow(l, "x", "half", 100 + c.perMinute + 60)).toBe(true)
	end)

	it("isStuck counts only outside town", function()
		local after = Config.Barks.stuckAfter
		expect(Barks.isStuck(0, after, false)).toBe(true)
		expect(Barks.isStuck(0, after - 1, false)).toBe(false)
		expect(Barks.isStuck(0, after * 3, true)).toBe(false)
	end)

	it("nearHit on the same map only", function()
		local target = { map = "meadows", x = 100, z = 100 }
		expect(Barks.nearHit(target, { x = 110, z = 100 }, "meadows", 35)).toBe(true)
		expect(Barks.nearHit(target, { x = 110, z = 100 }, "city", 35)).toBe(false)
		expect(Barks.nearHit(target, { x = 200, z = 100 }, "meadows", 35)).toBe(false)
		expect(Barks.nearHit({ map = "meadows" }, { x = 0, z = 0 }, "meadows", 35)).toBe(false)
	end)

	it("pick is deterministic and in range", function()
		local quest = fakeSide()
		expect(Barks.pick(quest, "half", 0)).toBe("quest.test_side.bark.half1")
		expect(Barks.pick(quest, "half", 1)).toBe("quest.test_side.bark.half2")
		expect(Barks.pick(quest, "half", 2)).toBe("quest.test_side.bark.half1")
		expect(Barks.pick(quest, "half", -3)).toBe("quest.test_side.bark.half2")
		expect(Barks.pick(quest, "accept", 7)).toBe("quest.test_side.bark.accept1")
		expect(Barks.pick(quest, "near", 7)).toBeNil()
		local den = assert(Quests.Side.get("side_den"))
		expect(Barks.pickComp(den, "join", 3)).toBe("quest.side_den.comp.join2")
		expect(Barks.pickComp(den, "arrive", 3)).toBeNil()
	end)

	it("speaker: by, companion, turn-in NPC for done, giver", function()
		local quest = fakeSide()
		expect(Barks.speaker(quest, "accept", nil)).toBe("fisher_wit")
		expect(Barks.speaker(quest, "done", nil)).toBe("alchemist")
		expect(Barks.speaker(quest, "half", "hunter_borys")).toBe("hunter_borys")
		quest.barks = { by = "fishwife", accept = 1 }
		expect(Barks.speaker(quest, "done", "hunter_borys")).toBe("fishwife")
	end)

	it("required: half only with two objective units or more", function()
		expect(Barks.required(assert(Quests.Main.get("portal")))).toEqual({ "accept", "done" })
		expect(Barks.required(assert(Quests.Main.get("arrival")))).toEqual({ "accept", "half", "done" })
		-- Q-pierwsza-godzina: the healer's quest is a single talk now (the potion moved to the wolves)
		expect(Barks.required(assert(Quests.Main.get("healer")))).toEqual({ "accept", "done" })
		expect(Barks.required(assert(Quests.Main.get("smith")))).toEqual({ "accept", "half", "done" })
		expect(Barks.required(assert(Quests.Side.get("side_den")))).toEqual({ "accept", "half", "done" })
	end)

	it("the validator catches dead and unknown comments", function()
		local function problems(quest: any): number
			return #Barks.validate({ quest })
		end
		local arrival: any = table.clone(assert(Quests.Main.get("healer")))
		arrival.objectives = { { type = "talk", n = 1, npc = "captain" } }
		arrival.barks = { accept = 1, half = 1, done = 1 }
		expect(problems(arrival)).toBe(1)
		arrival.barks = { accept = 1, near = 1 }
		expect(problems(arrival)).toBe(0) -- talk points at the captain
		local toads: any = table.clone(assert(Quests.Side.get("side_rabbits")))
		toads.barks = { accept = 5, grumble = 1, by = "nobody" }
		expect(problems(toads)).toBe(3)
		local venom: any = table.clone(assert(Quests.Side.get("side_venom")))
		venom.barks = { near = 1 }
		expect(problems(venom)).toBe(1) -- collect without an area and no `where`
	end)
end)

-- Texts --------------------------------------------------------------------------------------------------------------

local MAX = { bark = 90, comp = 90, say = 60, reply = 140, page = 220 }
local BANNED_TEXT = { "—", "!!", ":)", ":(", "xD", "XD" }
local BANNED_WORDS =
	{ "%f[%a]quests?%f[%A]", "%f[%a]level", "%f[%a]poziom", "%f[%a]exp%f[%A]", "%f[%a]klik", "%f[%a]lol%f[%A]" }

local function textProblems(key: string, kind: string, problems: { string })
	for lang, tbl in { pl = pl :: any, en = en :: any } do
		local text = tbl[key]
		if type(text) ~= "string" then
			table.insert(problems, `{lang} {key}: missing`)
			continue
		end
		local length = utf8.len(text) or #text
		if length > MAX[kind] then
			table.insert(problems, `{lang} {key}: {length} > {MAX[kind]}`)
		end
		if kind ~= "page" then
			for _, banned in BANNED_TEXT do
				if string.find(text, banned, 1, true) then
					table.insert(problems, `{lang} {key}: "{banned}"`)
				end
			end
			local lower = string.lower(text)
			for _, pattern in BANNED_WORDS do
				if string.find(lower, pattern) then
					table.insert(problems, `{lang} {key}: {pattern}`)
				end
			end
		end
	end
end

describe("Dialogue texts (S101b T3)", function()
	it("answers, replies, page variants, comments and companion lines exist in both languages", function()
		local problems: { string } = {}
		for _, item in Dialogue.allQuests() do
			local quest = item.quest
			local page = quest.choices
			if page then
				for _, option in page.options do
					textProblems(`quest.{quest.id}.say.{option.id}`, "say", problems)
					textProblems(`quest.{quest.id}.say.{option.id}.reply`, "reply", problems)
				end
			end
			if quest.recall then
				for pageKey, sourceId in quest.recall do
					local source = questOf(sourceId)
					for _, option in (if source and source.choices then source.choices.options else {}) :: { any } do
						local key = `quest.{quest.id}.{pageKey}.{option.id}`
						if (pl :: any)[key] ~= nil or (en :: any)[key] ~= nil then
							textProblems(key, "page", problems)
						end
					end
				end
			end
			for _, event in Barks.EVENTS do
				for n = 1, Barks.count(quest, event) do
					textProblems(`quest.{quest.id}.bark.{event}{n}`, "bark", problems)
				end
			end
			for _, event in Barks.COMPANION_EVENTS do
				for n = 1, Barks.compCount(quest, event) do
					textProblems(`quest.{quest.id}.comp.{event}{n}`, "comp", problems)
				end
			end
		end
		expect(problems).toEqual({})
	end)

	it("the general texts exist", function()
		for _, key in
			{
				"quest.say.unknown",
				"quest.say.already",
				"quest.say.notOffered",
				"quest.say.later",
				"menu.barks",
				"companion.tag",
				"companion.waiting",
				"companion.back",
				"quest.obj.escort",
				"admin.companion.info",
				"admin.companion.none",
				"admin.companion.reset",
				"admin.usage.companion",
			}
		do
			expect(hasKey(key)).toBe(true)
		end
	end)
end)

-- Content minimums -----------------------------------------------------------------------------------------------------

local function missingEvents(quest: any): { string }
	local out = {}
	for _, event in Barks.required(quest) do
		if Barks.count(quest, event) < 1 then
			table.insert(out, event)
		end
	end
	return out
end

describe("Dialogue content minimums (S101b T4, DESIGN-15 §3.5)", function()
	it("every new quest has a page with answers and the required comments", function()
		for session, ids in NEW_QUESTS do
			for _, id in ids do
				local quest = questOf(id)
				expect(`{session} {id} {quest ~= nil}`).toBe(`{session} {id} true`)
				if quest then
					local page = Dialogue.choicePage(quest)
					local options = if page then #page.options else 0
					expect(`{id} {options >= 2 and options <= 3}`).toBe(`{id} true`)
					expect(`{id}: {table.concat(missingEvents(quest), ",")}`).toBe(`{id}: `)
				end
			end
		end
	end)

	it("every chapter and region of a session has two quests with a companion", function()
		for session, groups in COMPANION_GROUPS do
			for _, group in groups do
				local count = 0
				for _, id in NEW_QUESTS[session] or {} do
					local quest = questOf(id)
					local def = quest and quest.companion
					if def then
						local inGroup = false
						if group.chapter then
							local band = CHAPTER_LEVELS[group.chapter]
							inGroup = Quests.Main.get(id) ~= nil
								and band ~= nil
								and quest.level >= band[1]
								and quest.level <= band[2]
						elseif group.map then
							inGroup = def.map == group.map
						end
						if inGroup then
							count += 1
						end
					end
				end
				local name = group.map or `chapter {group.chapter}`
				expect(`{session} {name}: {count >= 2}`).toBe(`{session} {name}: true`)
			end
		end
	end)

	it("every quest with comments only has the required events", function()
		local seen = 0
		for _, ids in BARKS_ONLY do
			for _, id in ids do
				local quest = questOf(id)
				expect(`{id} {quest ~= nil}`).toBe(`{id} true`)
				if quest then
					seen += 1
					expect(`{id}: {table.concat(missingEvents(quest), ",")}`).toBe(`{id}: `)
				end
			end
		end
		expect(#BARKS_ONLY.S101b).toBe(15 + 28 + 3)
		expect(seen >= 46).toBe(true)
	end)

	it("S101b retrofit: answers, a page variant and a companion; every effect kind is in the data", function()
		for _, id in RETROFIT.S101b.choices do
			expect(Dialogue.choicePage(questOf(id)) ~= nil).toBe(true)
		end
		for _, id in RETROFIT.S101b.recall do
			expect(questOf(id).recall ~= nil).toBe(true)
		end
		for _, id in RETROFIT.S101b.companion do
			expect(questOf(id).companion ~= nil).toBe(true)
		end
		local function kinds(id: string): { [string]: boolean }
			local out = {}
			for _, option in (Dialogue.choicePage(questOf(id)) :: any).options do
				if option.effect then
					out[option.effect.kind] = true
				end
			end
			return out
		end
		expect(kinds("side_venom").hint).toBe(true)
		expect(kinds("side_bears").item).toBe(true)
		expect(kinds("side_den").focus).toBe(true)
	end)
end)

-- The Meadows content ---------------------------------------------------------------------------------------------

describe("Dialogue on the Meadows (S101b T5)", function()
	it("side_den's first page answers what was said in side_bears", function()
		local den = assert(Quests.Side.get("side_den"))
		local function page(answer: string?): string
			return Dialogue.pageKey(den, "p1", quests({ said = { side_bears = answer } }), has)
		end
		expect(page("quiet")).toBe("quest.side_den.p1.quiet")
		expect(page("fire")).toBe("quest.side_den.p1.fire")
		expect(page("supplies")).toBe("quest.side_den.p1")
		expect(page(nil)).toBe("quest.side_den.p1")
	end)

	it("Wit's hint points into Toad Pond's marsh", function()
		local venom = assert(Quests.Side.get("side_venom"))
		local hint: any = Dialogue.hintOf(venom, quests({ said = { side_venom = "where" } }))
		expect(hint ~= nil).toBe(true)
		expect(hint.map).toBe("meadows")
		local Areas = require("../src/shared/Data/Areas")
		local area = assert(Areas.areaById("meadows_toadmire"))
		local r = area.rect :: { number }
		expect(hint.x >= r[1] and hint.x <= r[3] and hint.z >= r[2] and hint.z <= r[4]).toBe(true)
	end)

	it("Borys takes an answer about the bears while the quest runs, not after", function()
		local bears = assert(Quests.Side.get("side_bears"))
		local running = quests({
			side = { active = { side_bears = { progress = { 0, 0 }, used = {} } }, done = { side_hunter = true } },
		})
		expect(Dialogue.canSay(running, 17, "side", bears, "quiet", "hunter_borys")).toBe(true)
		local handedIn = quests({ side = { active = {}, done = { side_hunter = true, side_bears = true } } })
		expect(select(2, Dialogue.canSay(handedIn, 17, "side", bears, "quiet", "hunter_borys"))).toBe(
			"quest.say.notOffered"
		)
		-- the gift is the only item answer and fits Config.Dialogue.gifts
		local option: any = Dialogue.option(bears, "supplies")
		expect(option.effect.id).toBe("potion_hp_1")
		expect(option.effect.n <= Config.Dialogue.gifts.potion_hp_1).toBe(true)
	end)
end)

describe("Dialogue in story chapter I (S102 T11)", function()
	local Locale = require("../src/shared/Util/Locale")
	local function has(key: string): boolean
		return Locale.has(key, "pl") and Locale.has(key, "en")
	end

	it("recall picks the variants of frostSign.done and warCouncil.p1", function()
		local frostSign = assert(Quests.Main.get("frostSign"))
		local warCouncil = assert(Quests.Main.get("warCouncil"))
		expect(Dialogue.pageKey(frostSign, "done", quests({ said = { frostSign = "chance" } }), has)).toBe(
			"quest.frostSign.done.chance"
		)
		expect(Dialogue.pageKey(frostSign, "done", quests({ said = { frostSign = "same" } }), has)).toBe(
			"quest.frostSign.done"
		)
		for _, choice in { "jewelry", "ready" } do
			expect(Dialogue.pageKey(warCouncil, "p1", quests({ said = { warrenCharms = choice } }), has)).toBe(
				`quest.warCouncil.p1.{choice}`
			)
		end
		expect(Dialogue.pageKey(warCouncil, "p1", quests({ said = { warrenCharms = "count" } }), has)).toBe(
			"quest.warCouncil.p1"
		)
	end)

	it("answers stand on a page number of story quests with pages", function()
		for _, id in { "frostRuins", "frostSign", "warrenCharms", "warCouncil" } do
			local quest = assert(Quests.Main.get(id))
			local page = assert(Dialogue.choicePage(quest), id)
			expect(type(page.page)).toBe("number")
			expect((page.page :: number) <= (quest.pages or 0)).toBe(true)
		end
		-- Mirela offers frostRuins (page 3) right after herbs
		local frostRuins = assert(Quests.Main.get("frostRuins"))
		local ready = quests({ mainDone = Quests.Main.indexOf.herbs })
		expect(Dialogue.canSay(ready, frostRuins.level, "main", frostRuins, "go", "healer")).toBe(true)
		expect(Dialogue.canSay(ready, frostRuins.level, "main", frostRuins, "go", "captain")).toBe(false)
		-- review S102: in progress only the journal page shows, so the offer page's answer is gone (even at turnIn)
		local running = quests({
			main = { id = "frostRuins", progress = { 0, 0, 0 } },
			mainDone = Quests.Main.indexOf.herbs,
		})
		expect(select(2, Dialogue.canSay(running, frostRuins.level, "main", frostRuins, "go", frostRuins.turnIn))).toBe(
			"quest.say.notOffered"
		)
	end)
end)

describe("Dialogue in story chapter II (S103)", function()
	local Locale = require("../src/shared/Util/Locale")
	local Maps = require("../src/shared/Data/Maps")
	local function has(key: string): boolean
		return Locale.has(key, "pl") and Locale.has(key, "en")
	end

	it("the answers of the plan: effects, hints on Duskwood with named places, gifts of Config.Dialogue", function()
		local want: { [string]: { [string]: string } } = {
			moonstone = { believe = "hint", wolves = "item" },
			lostHunters = { bears = "item" },
			houseOfVael = { way = "hint" },
			elderHeart = { ghouls = "focus", path = "hint" },
			turncoat = { hunters = "focus" },
			barrow = { book = "focus", supplies = "item" },
			witchCounsel = { way = "hint" },
			cryptGate = { supplies = "item" },
			queensLegacy = { east = "focus" },
		}
		for id, effects in want do
			local quest = assert(Quests.Main.get(id), id)
			local page = assert(Dialogue.choicePage(quest), id)
			expect(page.page).toBe(quest.pages)
			for _, option in page.options do
				local effect: any = option.effect
				expect(`{id}.{option.id} {if effect then effect.kind else "none"}`).toBe(
					`{id}.{option.id} {effects[option.id] or "none"}`
				)
				if effect and effect.kind == "hint" then
					local map = assert(Maps.get(effect.map))
					expect(effect.map).toBe("duskwood")
					expect(math.abs(effect.x) <= map.size.x / 2 and math.abs(effect.z) <= map.size.z / 2).toBe(true)
					expect(has(effect.place)).toBe(true)
				elseif effect and effect.kind == "item" then
					expect(Config.Dialogue.gifts[effect.id] ~= nil).toBe(true)
				end
			end
		end
	end)

	it("recall picks the variants of lostHunters, elderHeart and turncoat", function()
		local lostHunters = assert(Quests.Main.get("lostHunters"))
		local elderHeart = assert(Quests.Main.get("elderHeart"))
		local turncoat = assert(Quests.Main.get("turncoat"))
		expect(Dialogue.pageKey(lostHunters, "p1", quests({ said = { moonstone = "doubt" } }), has)).toBe(
			"quest.lostHunters.p1.doubt"
		)
		expect(Dialogue.pageKey(lostHunters, "p1", quests({ said = { moonstone = "believe" } }), has)).toBe(
			"quest.lostHunters.p1"
		)
		expect(Dialogue.pageKey(lostHunters, "done", quests({ said = { lostHunters = "son" } }), has)).toBe(
			"quest.lostHunters.done.son"
		)
		expect(Dialogue.pageKey(elderHeart, "p1", quests({ said = { houseOfVael = "ghosts" } }), has)).toBe(
			"quest.elderHeart.p1.ghosts"
		)
		expect(Dialogue.pageKey(turncoat, "done", quests({ said = { turncoat = "trust" } }), has)).toBe(
			"quest.turncoat.done.trust"
		)
	end)

	it("Radomir leads lostHunters, Ragna follows witchCounsel; Barks of the old eight", function()
		local lostHunters = assert(Quests.Main.get("lostHunters"))
		local radomir = assert(lostHunters.companion, "Radomir")
		expect(radomir.npc).toBe("forester_radomir")
		expect(radomir.mode).toBe("lead")
		expect(radomir.during).toEqual({ 1 })
		expect(lostHunters.objectives[1].type).toBe("escort")
		local ragna = assert(assert(Quests.Main.get("witchCounsel")).companion, "Ragna")
		expect(ragna.npc).toBe("witch_ragna")
		expect(ragna.mode).toBe("follow")
		expect(ragna.during).toEqual({ 2 }) -- Q-fabula: one marsh step
		expect(Barks.validate()).toEqual({})
		expect(#BARKS_ONLY.S103).toBe(8)
	end)
end)

describe("Dialogue in story chapter III (S104)", function()
	local Locale = require("../src/shared/Util/Locale")
	local Maps = require("../src/shared/Data/Maps")
	local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
	local T = assert(RegionTerrain.get("ashen"))
	local function has(key: string): boolean
		return Locale.has(key, "pl") and Locale.has(key, "en")
	end

	it("the answers of the plan: pages, effects, hints on dry ground of the Wastes, the elixir gift", function()
		local want: { [string]: { page: number, effects: { [string]: string } } } = {
			deadOasis = { page = 2, effects = {} },
			warcampCages = { page = 2, effects = { gate = "focus", cages = "hint" } },
			mineDepths = { page = 2, effects = {} },
			emberCores = { page = 1, effects = { colossus = "focus" } },
			burntTemple = { page = 2, effects = { way = "hint" } },
			wyvernLair = { page = 2, effects = { heat = "item" } },
			ashRoad = { page = 3, effects = { hunt = "focus" } },
			runesOfBinding = { page = 2, effects = { where = "hint" } },
			forgeChains = { page = 2, effects = { smiths = "focus" } },
			coldFire = { page = 2, effects = { dorgan = "focus", anzelm = "focus" } },
		}
		for id, row in want do
			local quest = assert(Quests.Main.get(id), id)
			local page = assert(Dialogue.choicePage(quest), id)
			expect(`{id} {page.page}`).toBe(`{id} {row.page}`)
			for _, option in page.options do
				local effect: any = option.effect
				expect(`{id}.{option.id} {if effect then effect.kind else "none"}`).toBe(
					`{id}.{option.id} {row.effects[option.id] or "none"}`
				)
				if effect and effect.kind == "hint" then
					local map = assert(Maps.get(effect.map))
					expect(effect.map).toBe("ashen")
					expect(math.abs(effect.x) <= map.size.x / 2 and math.abs(effect.z) <= map.size.z / 2).toBe(true)
					expect(T.isWater(effect.x, effect.z)).toBe(false)
					expect(T.walkable(effect.x, effect.z)).toBe(true)
					expect(has(effect.place)).toBe(true)
				elseif effect and effect.kind == "item" then
					expect(Config.Dialogue.gifts[effect.id] ~= nil).toBe(true)
				end
			end
		end
		expect(Config.Dialogue.gifts.elixir_resFire).toBe(1)
	end)

	it("recall picks the variants of warcampCages, emberCores, runesOfBinding, forgeChains and coldFire", function()
		local function key(id: string, page: string, said: { [string]: string }): string
			return Dialogue.pageKey(assert(Quests.Main.get(id)), page, quests({ said = said }), has)
		end
		expect(key("warcampCages", "p1", { deadOasis = "count" })).toBe("quest.warcampCages.p1.count")
		expect(key("warcampCages", "p1", { deadOasis = "notes" })).toBe("quest.warcampCages.p1")
		expect(key("emberCores", "p3", { deadOasis = "notes" })).toBe("quest.emberCores.p3.notes")
		expect(key("runesOfBinding", "done", { emberCores = "why" })).toBe("quest.runesOfBinding.done.why")
		expect(key("forgeChains", "p1", { warcampCages = "gate" })).toBe("quest.forgeChains.p1.gate")
		expect(key("coldFire", "p3", { burntTemple = "empty" })).toBe("quest.coldFire.p3.empty")
		expect(key("coldFire", "p3", { burntTemple = "way" })).toBe("quest.coldFire.p3")
	end)

	it("Brokk leads deadOasis and follows forgeChains in Deepforge; comments of the old five", function()
		local oasis = assert(Quests.Main.get("deadOasis"))
		local lead = assert(oasis.companion, "lead")
		expect(lead.npc).toBe("runesmith_brokk")
		expect(lead.mode).toBe("lead")
		expect(lead.during).toEqual({ 1 })
		expect(lead.map).toBe("ashen")
		expect(oasis.objectives[1].type).toBe("escort")
		expect(oasis.objectives[1].npc).toBe("runesmith_brokk")
		local chains = assert(Quests.Main.get("forgeChains"))
		local follow = assert(chains.companion, "follow")
		expect(follow.npc).toBe("runesmith_brokk")
		expect(follow.mode).toBe("follow")
		expect(follow.map).toBe("ashen_cave")
		expect(follow.from ~= nil).toBe(true)
		expect(Barks.validate()).toEqual({})
		expect(Dialogue.validate()).toEqual({})
		expect(#BARKS_ONLY.S104).toBe(5)
		-- the companion lines of both (S101b: one variant picked per event)
		expect(Barks.compCount(oasis, "arrive")).toBe(2)
		expect(Barks.compCount(chains, "join")).toBe(1)
	end)
end)

describe("Dialogue in story chapter IV and the finale (S105)", function()
	local Locale = require("../src/shared/Util/Locale")
	local Lands = require("../src/shared/Data/Lands")
	local MapTerrain = require("../src/shared/Logic/MapTerrain")
	local Maps = require("../src/shared/Data/Maps")
	local WorldLayout = require("../src/shared/Data/WorldLayout")
	local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
	local T = assert(RegionTerrain.get("frostpeak"))
	local function has(key: string): boolean
		return Locale.has(key, "pl") and Locale.has(key, "en")
	end

	it("the answers of the plan: pages, effects, hints on dry ground of the Peaks, the great potions", function()
		local want: { [string]: { page: number, effects: { [string]: string } } } = {
			trappersCamp = { page = 3, effects = { where = "hint" } },
			iceGrotto = { page = 3, effects = { supplies = "item" } },
			harpyRocks = { page = 2, effects = { where = "hint" } },
			mammothTundra = { page = 2, effects = { herd = "focus" } },
			frozenHold = { page = 3, effects = {} },
			frozenLake = { page = 2, effects = { where = "hint" } },
			iceWatch = { page = 3, effects = {} },
			oathWords = { page = 4, effects = {} },
			dragonTemple = { page = 3, effects = { fires = "focus" } },
			wyrmSpire = { page = 2, effects = { obelisk = "hint" } },
			eveOfBattle = { page = 3, effects = { captain = "focus", anzelm = "focus" } },
			snowInSummer = { page = 3, effects = { where = "hint" } },
			dragonsBrood = { page = 2, effects = { trail = "hint" } },
			voiceOfWinter = { page = 4, effects = { supplies = "item" } },
			firstSpring = { page = 4, effects = {} },
		}
		for id, row in want do
			local quest = assert(Quests.Main.get(id), id)
			local page = assert(Dialogue.choicePage(quest), id)
			expect(`{id} {page.page}`).toBe(`{id} {row.page}`)
			for _, option in page.options do
				local effect: any = option.effect
				expect(`{id}.{option.id} {if effect then effect.kind else "none"}`).toBe(
					`{id}.{option.id} {row.effects[option.id] or "none"}`
				)
				if effect and effect.kind == "hint" then
					local map = assert(Maps.get(effect.map))
					expect(effect.map).toBe("frostpeak")
					-- (2026-12-25: on the square, or on the Frost Peaks' land in the west: the harpies' climbers)
					local onSquare = math.abs(effect.x) <= map.size.x / 2 and math.abs(effect.z) <= map.size.z / 2
					local at = WorldLayout.offset("frostpeak") :: any
					local land = Lands.at(at.x + effect.x, at.z + effect.z)
					expect(onSquare or (land ~= nil and land.map == "frostpeak")).toBe(true)
					expect(onSquare and T.isWater(effect.x, effect.z)).toBe(false)
					expect(`{id} {MapTerrain.walkable("frostpeak", effect.x, effect.z)}`).toBe(`{id} true`)
					expect(has(effect.place)).toBe(true)
				elseif effect and effect.kind == "item" then
					expect(Config.Dialogue.gifts[effect.id] ~= nil).toBe(true)
					expect(effect.n <= Config.Dialogue.gifts[effect.id]).toBe(true)
				end
			end
		end
		expect(Config.Dialogue.gifts.potion_hp_5).toBe(2)
		expect(Config.Dialogue.gifts.potion_mana_5).toBe(2)
	end)

	it("recall picks the variants of iceGrotto, iceWatch, oathWords, dragonsBrood and firstSpring", function()
		local function key(id: string, page: string, said: { [string]: string }): string
			return Dialogue.pageKey(assert(Quests.Main.get(id)), page, quests({ said = said }), has)
		end
		expect(key("iceGrotto", "p1", { trappersCamp = "sigrun" })).toBe("quest.iceGrotto.p1.sigrun")
		expect(key("iceGrotto", "p1", { trappersCamp = "where" })).toBe("quest.iceGrotto.p1")
		expect(key("iceGrotto", "done", { iceGrotto = "promise" })).toBe("quest.iceGrotto.done.promise")
		expect(key("iceWatch", "p1", { iceGrotto = "wind" })).toBe("quest.iceWatch.p1.wind")
		expect(key("oathWords", "done", { oathWords = "you" })).toBe("quest.oathWords.done.you")
		expect(key("dragonsBrood", "p1", { iceGrotto = "wind" })).toBe("quest.dragonsBrood.p1.wind")
		expect(key("dragonsBrood", "p1", { iceGrotto = "promise" })).toBe("quest.dragonsBrood.p1")
		expect(key("firstSpring", "done", { eveOfBattle = "afraid" })).toBe("quest.firstSpring.done.afraid")
	end)

	it("Sigrun and Halvar walk with the player: two companions in the chapter, two in the finale", function()
		local function companion(id: string): any
			return assert(assert(Quests.Main.get(id)).companion, id)
		end
		local grotto, hold = companion("iceGrotto"), companion("frozenHold")
		expect(grotto.npc).toBe("trapper_sigrun")
		expect(grotto.mode).toBe("follow")
		expect(grotto.during).toEqual({ 1 })
		expect(hold.npc).toBe("scout_frostpeak")
		expect(hold.mode).toBe("lead")
		expect(assert(Quests.Main.get("frozenHold")).objectives[1].type).toBe("escort")
		local brood, voice = companion("dragonsBrood"), companion("voiceOfWinter")
		expect(brood.npc).toBe("trapper_sigrun")
		expect(brood.mode).toBe("lead")
		expect(brood.during).toEqual({ 2 })
		expect(assert(Quests.Main.get("dragonsBrood")).objectives[2].type).toBe("escort")
		expect(voice.npc).toBe("trapper_sigrun")
		expect(voice.mode).toBe("follow")
		expect(voice.from).toEqual({ x = 532, z = -528 })
		expect(Barks.validate()).toEqual({})
		expect(Dialogue.validate()).toEqual({})
		expect(#BARKS_ONLY.S105).toBe(4)
		expect(Barks.compCount(assert(Quests.Main.get("dragonsBrood")), "join")).toBe(2)
		expect(Barks.compCount(assert(Quests.Main.get("dragonsBrood")), "wait")).toBe(2)
	end)
end)

-- S109 (DESIGN-15 §3.5): the audit of the whole data, not of the session tables. Every story quest inserted after
-- S101b and every side quest from level 20 (but the S96 stable arc of BARKS_ONLY) is in NEW_QUESTS, has a page with
-- 2-3 answers and every required comment; every story chapter (Main.chapterOf, the finale as its own chapter 5 like
-- S105) and every side region (the giver's map) has two quests with a companion. The report prints the table.
describe("Dialogue audit (S109)", function()
	local Companion = require("../src/shared/Logic/Companion")
	local Npcs = require("../src/shared/Data/Npcs")
	local StoryProgress = require("../src/shared/Logic/StoryProgress")

	local listed: { [string]: string } = {}
	for session, ids in NEW_QUESTS do
		for _, id in ids do
			listed[id] = session
		end
	end
	local barksOnly: { [string]: boolean } = {}
	for _, ids in BARKS_ONLY do
		for _, id in ids do
			barksOnly[id] = true
		end
	end
	local REGIONS = { "duskwood", "ashen", "frostpeak" }
	local function regionOf(quest: any): string?
		local npc = Npcs.get(quest.giver)
		return npc and npc.map
	end
	-- the new side quests of the series: every side quest from 20 on a region map, but the stable arc (S96, S101b)
	local function newSide(): { any }
		local out = {}
		for _, quest in Quests.Side.list do
			if quest.level >= 20 and not barksOnly[quest.id] then
				table.insert(out, quest)
			end
		end
		return out
	end

	it("every story quest inserted after S101b and every side quest from 20 is in NEW_QUESTS", function()
		local missing = {}
		for _, id in StoryProgress.inserted() do
			if not listed[id] then
				table.insert(missing, id)
			end
		end
		for _, quest in newSide() do
			if not listed[quest.id] then
				table.insert(missing, quest.id)
			end
		end
		expect(missing).toEqual({})
	end)

	it("each of them has a page with 2-3 answers and every required comment", function()
		local problems = {}
		local quests: { any } = {}
		for _, id in StoryProgress.inserted() do
			table.insert(quests, (assert(Quests.Main.get(id), id)))
		end
		for _, quest in newSide() do
			table.insert(quests, quest)
		end
		for _, quest in quests do
			local page = Dialogue.choicePage(quest)
			local options = if page then #page.options else 0
			if options < 2 or options > 3 then
				table.insert(problems, `{quest.id}: {options} answers`)
			end
			local missing = missingEvents(quest)
			if #missing > 0 then
				table.insert(problems, `{quest.id}: no {table.concat(missing, ",")}`)
			end
		end
		expect(problems).toEqual({})
		expect(#quests >= 38 + 78).toBe(true)
	end)

	it("every story chapter and every side region has two quests with a companion", function()
		local byChapter: { [number]: number } = {}
		for _, quest in Quests.Main.list do
			if quest.companion then
				local n = Quests.Main.chapterOf(quest.id)
				byChapter[n] = (byChapter[n] or 0) + 1
			end
		end
		for _, chapter in Quests.Main.CHAPTERS do
			expect(`chapter {chapter.n}: {(byChapter[chapter.n] or 0) >= 2}`).toBe(`chapter {chapter.n}: true`)
		end
		local byRegion: { [string]: number } = {}
		for _, quest in Quests.Side.list do
			local region = regionOf(quest)
			if quest.companion and region then
				byRegion[region] = (byRegion[region] or 0) + 1
			end
		end
		for _, region in REGIONS do
			expect(`{region}: {(byRegion[region] or 0) >= 2}`).toBe(`{region}: true`)
		end
	end)

	it("the comments-only quests keep their comments; the S101b validators find nothing", function()
		for _, ids in BARKS_ONLY do
			for _, id in ids do
				local quest = questOf(id)
				expect(`{id}: {table.concat(missingEvents(quest), ",")}`).toBe(`{id}: `)
			end
		end
		expect(Dialogue.validate()).toEqual({})
		expect(Barks.validate()).toEqual({})
		expect(Companion.validate()).toEqual({})
	end)

	it("S109 dialogue report", function()
		type Row = {
			name: string,
			quests: number,
			choice: number,
			effect: number,
			recall: number,
			follow: number,
			lead: number,
		}
		local rows: { Row } = {}
		local function rowFor(name: string): Row
			for _, r in rows do
				if r.name == name then
					return r
				end
			end
			local r = { name = name, quests = 0, choice = 0, effect = 0, recall = 0, follow = 0, lead = 0 }
			table.insert(rows, r)
			return r
		end
		local function count(r: Row, quest: any)
			r.quests += 1
			local page = Dialogue.choicePage(quest)
			if page then
				r.choice += 1
				for _, option in page.options do
					if option.effect then
						r.effect += 1
						break
					end
				end
			end
			if quest.recall then
				r.recall += 1
			end
			if quest.companion then
				if quest.companion.mode == "lead" then
					r.lead += 1
				else
					r.follow += 1
				end
			end
		end
		for _, quest in Quests.Main.list do
			count(rowFor(`rozdział {Quests.Main.chapterOf(quest.id)}`), quest)
		end
		for _, quest in Quests.Side.list do
			local region = regionOf(quest) or "?"
			if region == "city" or region == "meadows" then
				region = "meadows/city"
			end
			count(rowFor(`poboczne {region}`), quest)
		end
		print("  | grupa | zadania | z wyborem | ze skutkiem | z recall | follow | lead |")
		for _, r in rows do
			print(`  | {r.name} | {r.quests} | {r.choice} | {r.effect} | {r.recall} | {r.follow} | {r.lead} |`)
		end
		expect(#rows >= 8).toBe(true)
	end)
end)

-- Pages that fit the window (owner 2026-11-10, UI pass package E) --------------------------------------------------
-- A conversation page holds at most TextCaps dialogPage (140) characters in pl and en; the rest goes on under the
-- page's continuation keys (Logic/Dialogue.parts, "Dalej ▸"), never deleted. An NPC greeting is one sentence of at
-- most npcGreeting (60) characters, the lore behind the (i) of `<greeting key>.info`.

local Npcs = require("../src/shared/Data/Npcs")
local TextCaps = require("../src/shared/Logic/TextCaps")

-- The placeholders of a text, sorted and joined ("{npc} … {n}" -> "n,npc").
local function placeholdersOf(text: string): string
	local names: { string } = {}
	for name in string.gmatch(text, "{([%w_]+)}") do
		table.insert(names, name)
	end
	table.sort(names)
	return table.concat(names, ",")
end

-- Every page key a conversation shows: offer pages (or the story text), a side quest's progress, the hand-in, and
-- the variants of a page by an earlier answer.
local function conversationPages(): { string }
	local out: { string } = {}
	for _, item in Dialogue.allQuests() do
		local quest = item.quest
		for _, name in Dialogue.pageKeys(quest, item.kind) do
			table.insert(out, `quest.{quest.id}.{name}`)
		end
		if quest.recall then
			for pageKey, sourceId in quest.recall do
				local source = questOf(sourceId)
				for _, option in (if source and source.choices then source.choices.options else {}) :: { any } do
					local key = `quest.{quest.id}.{pageKey}.{option.id}`
					if hasKey(key) then
						table.insert(out, key)
					end
				end
			end
		end
	end
	return out
end

-- The problems of `key` on `surface` in both languages ("en quest.x.p1: 152 > 140 chars").
local function capProblems(key: string, surface: string, problems: { string })
	for lang, tbl in { pl = pl :: any, en = en :: any } do
		local text = tbl[key]
		if type(text) ~= "string" then
			table.insert(problems, `{lang} {key}: missing`)
			continue
		end
		local ok, why = TextCaps.check(surface, TextCaps.expand(text))
		if not ok then
			table.insert(problems, `{lang} {key}: {why}`)
		end
		if string.find(text, "—", 1, true) then
			table.insert(problems, `{lang} {key}: em dash`)
		end
	end
end

describe("Dialogue pages fit the window (owner 2026-11-10)", function()
	it("partKey: a key that ends in a digit takes a letter, any other a number", function()
		expect(Dialogue.partKey("quest.x.p1", 1)).toBe("quest.x.p1")
		expect(Dialogue.partKey("quest.x.p1", 2)).toBe("quest.x.p1b")
		expect(Dialogue.partKey("quest.x.p1", 3)).toBe("quest.x.p1c")
		expect(Dialogue.partKey("quest.x.done", 2)).toBe("quest.x.done2")
		expect(Dialogue.partKey("quest.x.text", 3)).toBe("quest.x.text3")
		expect(Dialogue.partKey("quest.x.p2.why", 2)).toBe("quest.x.p2.why2")
	end)

	it("parts stop at the first gap, and paged gives the last part of each page", function()
		local known = { ["q.p1"] = true, ["q.p1b"] = true, ["q.p1d"] = true, ["q.done"] = true, ["q.done2"] = true }
		local function has(key: string): boolean
			return known[key] == true
		end
		expect(Dialogue.parts("q.p1", has)).toEqual({ "q.p1", "q.p1b" })
		expect(Dialogue.parts("q.p2", has)).toEqual({ "q.p2" })
		local shown, ends = Dialogue.paged({ "q.p1", "q.p2", "q.done" }, has)
		expect(shown).toEqual({ "q.p1", "q.p1b", "q.p2", "q.done", "q.done2" })
		expect(ends).toEqual({ 2, 3, 5 })
	end)

	it("whole reads a split page as one text (the journal's recall, the wiki)", function()
		local key = "quest.ashRoad.done"
		expect(hasKey(Dialogue.partKey(key, 2))).toBe(true)
		for lang, tbl in { pl = pl :: any, en = en :: any } do
			expect(Dialogue.whole(key, nil, lang)).toBe(`{tbl[key]} {tbl[Dialogue.partKey(key, 2)]}`)
		end
		expect(Dialogue.whole("quest.healer.p1", nil, "en")).toBe((en :: any)["quest.healer.p1"])
	end)

	it("every page and every part of it holds at most 140 characters in pl and en", function()
		local problems: { string } = {}
		for _, key in conversationPages() do
			if not hasKey(key) then
				continue -- a page a quest does not have (a story quest without `done`): Dialogue.validate's job
			end
			for _, part in Dialogue.parts(key, hasKey) do
				capProblems(part, "dialogPage", problems)
			end
		end
		expect(problems).toEqual({})
	end)

	it("continuation keys exist in both languages, with the page's placeholders and no gap", function()
		local problems: { string } = {}
		local reached: { [string]: boolean } = {}
		for _, key in conversationPages() do
			if not hasKey(key) then
				continue
			end
			local pagePl, pageEn = {}, {}
			local gap = false
			for n = 1, Dialogue.MAX_PARTS + 1 do
				local part = Dialogue.partKey(key, n)
				local inPl, inEn = (pl :: any)[part] ~= nil, (en :: any)[part] ~= nil
				if inPl ~= inEn then
					table.insert(problems, `{part}: only in {if inPl then "pl" else "en"}`)
				end
				if not (inPl and inEn) then
					gap = true
					continue
				end
				if gap or n > Dialogue.MAX_PARTS then
					table.insert(problems, `{part}: never shown (a gap before it, or past {Dialogue.MAX_PARTS} parts)`)
					continue
				end
				if n > 1 then
					reached[part] = true
				end
				table.insert(pagePl, (pl :: any)[part])
				table.insert(pageEn, (en :: any)[part])
			end
			-- a placeholder may move to another part of the page, but the page as a whole keeps the same ones
			local plNames = placeholdersOf(table.concat(pagePl, " "))
			local enNames = placeholdersOf(table.concat(pageEn, " "))
			if plNames ~= enNames then
				table.insert(problems, `{key}: placeholders pl [{plNames}] en [{enNames}]`)
			end
		end
		-- a continuation key no page reaches would never be shown
		for key in pl :: any do
			local base = string.match(key, "^(quest%.[%w_]+%.p%d)[b-z]$")
				or string.match(key, "^(quest%.[%w_]+%.done)%d$")
				or string.match(key, "^(quest%.[%w_]+%.text)%d$")
				or string.match(key, "^(quest%.[%w_]+%.progress)%d$")
				or string.match(key, "^(quest%.[%w_]+%.p%d%.%a+)%d$")
				or string.match(key, "^(quest%.[%w_]+%.done%.%a+)%d$")
			if base and hasKey(base) and not reached[key] then
				table.insert(problems, `{key}: a continuation no page reaches`)
			end
		end
		expect(problems).toEqual({})
		expect(reached["quest.ashRoad.done2"]).toBe(true)
	end)

	it("NPC greetings are one sentence of at most 60, the lore in .info in both languages", function()
		local problems: { string } = {}
		local seen: { [string]: boolean } = {}
		local function greeting(key: string)
			if seen[key] or not hasKey(key) then
				return
			end
			seen[key] = true
			capProblems(key, "npcGreeting", problems)
			local info = `{key}.info`
			local inPl, inEn = (pl :: any)[info] ~= nil, (en :: any)[info] ~= nil
			if inPl ~= inEn then
				table.insert(problems, `{info}: only in {if inPl then "pl" else "en"}`)
			elseif inPl then
				capProblems(info, "infoTip", problems)
			end
		end
		for id, def in Npcs.byId do
			greeting(def.greetingKey)
			greeting(`npc.{id}.greetingSpring`)
		end
		expect(problems).toEqual({})
		expect(hasKey("npc.blacksmith.greeting.info")).toBe(true)
	end)

	it("NPC lines and the innkeeper's gossip fit the dialogue's line box (140)", function()
		local problems: { string } = {}
		for id, def in Npcs.byId do
			for n = 1, (def :: any).lines or 0 do
				capProblems(`npc.{id}.line{n}`, "dialogPage", problems)
			end
			if (def :: any).gossip then
				for n = 1, 3 do
					capProblems(`npc.{id}.gossip{n}`, "dialogPage", problems)
				end
			end
		end
		expect(problems).toEqual({})
	end)

	-- the same box shows a quest's line at the NPC of its talk / deliver objective (UI/Screens/NpcDialog.questLine);
	-- a longer line keeps the rest behind the (i) of `<line key>.info`
	it("a quest's line at an NPC fits the line box (140), the rest in .info in both languages", function()
		local problems: { string } = {}
		local seen: { [string]: boolean } = {}
		for _, item in Dialogue.allQuests() do
			for _, objective in item.quest.objectives or {} do
				local line = (objective :: any).line
				if type(line) ~= "string" or seen[line] then
					continue
				end
				seen[line] = true
				capProblems(line, "dialogPage", problems)
				local info = `{line}.info`
				local inPl, inEn = (pl :: any)[info] ~= nil, (en :: any)[info] ~= nil
				if inPl ~= inEn then
					table.insert(problems, `{info}: only in {if inPl then "pl" else "en"}`)
				elseif inPl then
					capProblems(info, "infoTip", problems)
				end
			end
		end
		expect(problems).toEqual({})
		expect(seen["quest.burntTemple.kaspar"]).toBe(true)
		expect(hasKey("quest.burntTemple.kaspar.info")).toBe(true)
	end)

	it("the hunting contract's pages fit the conversation (140) after the sample area and monster", function()
		local problems: { string } = {}
		for _, key in { "contract.text", "contract.progress", "contract.done" } do
			capProblems(key, "dialogPage", problems)
		end
		expect(problems).toEqual({})
	end)
end)

-- Quest lines teach no controls (review 2026-11-10, UI pass package E) --------------------------------------------
-- An objective is a line of the HUD tracker on every device (UI-ZASADY §3: no control words, no "(K)" key hints), and
-- the text scan never sees it, since QuestText.rows builds its key as `quest.obj.{type}`. A quest's text and its pages
-- are read on a phone too. The tutorial tile (package A) teaches each control in the device's own words.
-- UI pass package E, adoption (owner 2026-11-10): the unlock toasts and the guild chat line lost their PC keys ("(U)",
-- "(J)", "(G)"). A toast keeps UI-ZASADY §3: no key and no window name; the HUD shows the way (☰, "!" on a button).
-- Review 2026-11-11: skills.toast.many and bp.toast.many had no reader since S137 and are deleted.

local TextScan = require("./TextScan")

-- The control word or key hint in a quest text (nil when none). A story may still say that wolves drag their prey.
local function controlIn(text: string, story: boolean): string?
	local found = TextScan.control(text)
	if found and story and string.find(found, "^drag") then
		found = nil
	end
	if not found and string.find(string.lower(text), "dwuklik", 1, true) then
		found = "dwuklik"
	end
	return found
end

describe("Quest lines teach no controls (review 2026-11-10)", function()
	it("objective lines (the HUD tracker) have no control word or key hint in pl and en", function()
		local problems: { string } = {}
		local count = 0
		for key in pl :: any do
			if string.sub(key, 1, 10) ~= "quest.obj." then
				continue
			end
			count += 1
			for lang, tbl in { pl = pl :: any, en = en :: any } do
				local text = tbl[key]
				local found = if type(text) == "string" then controlIn(text, false) else "missing"
				if found then
					table.insert(problems, `{lang} {key}: {found}`)
				end
			end
		end
		table.sort(problems)
		expect(problems).toEqual({})
		expect(count >= 20).toBe(true)
		expect(controlIn("Podnieś łup (F)", false)).toBe("(F)")
		expect(controlIn("Załóż nowy plecak (dwuklik)", false)).toBe("dwuklik")
		expect(controlIn("Equip the new backpack (double-click)", false)).toBe("click")
	end)

	it("quest texts and conversation pages have no click or key hint in pl and en", function()
		local problems: { string } = {}
		local keys: { string } = {}
		for _, item in Dialogue.allQuests() do
			table.insert(keys, `quest.{item.quest.id}.text`)
		end
		for _, key in conversationPages() do
			table.insert(keys, key)
		end
		local seen: { [string]: boolean } = {}
		for _, key in keys do
			if seen[key] or not hasKey(key) then
				continue
			end
			seen[key] = true
			for _, part in Dialogue.parts(key, hasKey) do
				for lang, tbl in { pl = pl :: any, en = en :: any } do
					local found = controlIn(tbl[part], true)
					if found then
						table.insert(problems, `{lang} {part}: {found}`)
					end
				end
			end
		end
		table.sort(problems)
		expect(problems).toEqual({})
		expect(seen["quest.firstHunt.text"]).toBe(true)
		expect(seen["quest.gearUp.p2"]).toBe(true)
		expect(controlIn("The wolves dragged it to their den.", true)).toBe(nil)
		expect(controlIn("Kliknij królika.", true)).toBe("kliknij")
	end)

	-- A window named in a toast ("w oknie Umiejętności", "the Skills window"): nil when none.
	local function windowIn(text: string): string?
		return string.match(text, "okn%a* %u%S*") or string.match(text, "%u%a* window")
	end

	it("E's unlock toasts have no key hint and name no window, the guild goal line has no key hint", function()
		local problems: { string } = {}
		local keys: { string } = { "guild.sys.goalDone" }
		for key in pl :: any do
			if string.sub(key, 1, 7) == "unlock." then
				table.insert(keys, key)
			end
		end
		expect(#keys >= 4).toBe(true)
		for _, key in keys do
			for lang, tbl in { pl = pl :: any, en = en :: any } do
				local text = tbl[key]
				local found = if type(text) ~= "string"
					then "missing"
					else controlIn(text, false) or (if key ~= "guild.sys.goalDone" then windowIn(text) else nil)
				if found then
					table.insert(problems, `{lang} {key}: {found}`)
				end
			end
		end
		table.sort(problems)
		expect(problems).toEqual({})
		expect(controlIn("Zajrzyj do okna Umiejętności (K).", false)).toBe("(K)")
		expect(windowIn("Zajrzyj do okna Umiejętności.")).toBe("okna Umiejętności.")
		expect(windowIn("Check the Skills window.")).toBe("Skills window")
		expect(windowIn("Stajnia w mieście, okno pod ☰.")).toBeNil()
	end)

	it("the NPC's quest list names a quest's category as its window does (final UI review 2026-11-11)", function()
		-- the story quest read 'FABUŁA' in the NPC's list and 'GŁÓWNE' one tap later in its window, on the map's card
		-- and on the journal's tab; a scout's boss quest 'POBOCZNE' but under the journal's 'Bossowie'
		local list = fs.readFile("src/client/UI/Screens/NpcDialog.luau")
		expect(string.find(list, "TextCase.upper(Text.get(use, `quest.tab.{row.category}`))", 1, true) ~= nil).toBe(
			true
		)
		expect(string.find(list, "quest.tag.", 1, true)).toBeNil()
		-- Q-dialogi: the quest pane's head reads the row's category
		local window = fs.readFile("src/client/UI/Screens/QuestDialog.luau")
		expect(string.find(window, "TextCase.upper(Text.get(use, `quest.tab.{category}`))", 1, true) ~= nil).toBe(true)
		expect(string.find(window, "v.row.category,", 1, true) ~= nil).toBe(true)
		local card = fs.readFile("src/client/UI/Screens/WorldMap/Cards.luau")
		expect(string.find(card, "T(`quest.tab.{row.category}`)", 1, true) ~= nil).toBe(true)
		for _, category in { "main", "side", "boss", "contract" } do
			for lang, tbl in { pl = pl :: any, en = en :: any } do
				expect({ lang, category, type(tbl[`quest.tab.{category}`]) }).toEqual({ lang, category, "string" })
				expect({ lang, category, tbl[`quest.tag.{category}`] }).toEqual({ lang, category, nil })
			end
		end
	end)
end)

-- Q-dialogi (audit questy/R01 dialogi.md) -----------------------------------------------------------------------------

describe("Dialogue: one conversation screen (Q-dialogi)", function()
	local function hasIn(set: { [string]: boolean }): (string) -> boolean
		return function(key: string): boolean
			return set[key] == true
		end
	end

	it("offerParts: the hook over the offer, the rest of the story in at most 3 pages", function()
		local first, pages = Dialogue.offerParts({ "p1", "p2", "p3" }, "hook", hasIn({ hook = true }))
		expect(first).toBe("hook")
		expect(pages).toEqual({ { "p1" }, { "p2" }, { "p3" } })
		-- no hook text: the first part is the line, the rest folds
		first, pages = Dialogue.offerParts({ "p1", "p2", "p3" }, "hook", hasIn({}))
		expect(first).toBe("p1")
		expect(pages).toEqual({ { "p2" }, { "p3" } })
		-- a long story keeps 3 pages (parts read together)
		first, pages = Dialogue.offerParts({ "a", "b", "c", "d", "e", "f", "g" }, nil, hasIn({}))
		expect(first).toBe("a")
		expect(#pages).toBe(Dialogue.STORY_PAGES)
		expect(pages[1]).toEqual({ "b", "c" })
		local count = 0
		for _, page in pages do
			count += #page
		end
		expect(count).toBe(6)
		first, pages = Dialogue.offerParts({}, nil, hasIn({}))
		expect(first).toBeNil()
		expect(pages).toEqual({})
	end)

	it("firstMatter: hand-in, then a talk step, then the story, then a side offer; contracts never", function()
		local rows = {
			{ kind = "side", mode = "offer", id = "s1" },
			{ kind = "main", mode = "offer", id = "m1" },
			{ kind = "side", mode = "turnIn", id = "s2" },
			{ kind = "contract", mode = "turnIn", id = "c1" },
		}
		local steps = { { quest = "talkQuest" } }
		expect(Dialogue.firstMatter(rows, steps)).toBe(3)
		table.remove(rows, 3)
		expect(select(2, Dialogue.firstMatter(rows, steps))).toBe("talkQuest")
		expect(Dialogue.firstMatter(rows, {})).toBe(2)
		table.remove(rows, 2)
		expect(Dialogue.firstMatter(rows, {})).toBe(1)
		-- after an accept a side offer waits for the list
		expect(Dialogue.firstMatter(rows, {}, true)).toBeNil()
		-- only a contract or nothing: the list
		expect(Dialogue.firstMatter({ { kind = "contract", mode = "turnIn", id = "c1" } }, {})).toBeNil()
		expect(Dialogue.firstMatter({ { kind = "side", mode = "active", id = "s1" } }, {})).toBeNil()
	end)

	it("hooks, where written, fit one bubble in both languages", function()
		local problems: { string } = {}
		for _, item in Dialogue.allQuests() do
			local key = Dialogue.hookKey(item.quest.id)
			local p, e = (pl :: any)[key], (en :: any)[key]
			if (p == nil) ~= (e == nil) then
				table.insert(problems, `{key}: only in one language`)
			elseif p and (utf8.len(p) > 140 or utf8.len(e) > 140) then
				table.insert(problems, `{key}: longer than 140`)
			end
		end
		expect(problems).toEqual({})
	end)
end)
