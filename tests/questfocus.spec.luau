--!strict
-- Q-fundament (docs/zespol/questy/R01/SPOJNE.md §4): Logic/QuestFocus, "Prowadź" = exactly one led quest, "Śledź" =
-- the story plus at most 3 others (phone 1), old saves without the field read as the old default.

local Config = require("../src/shared/Config")
local QuestFocus = require("../src/shared/Logic/QuestFocus")
local Quests = require("../src/shared/Data/Quests")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- Five side quests and two contracts that exist in the data (the tests do not depend on their names).
local SIDE: { string } = {}
for i = 1, 5 do
	SIDE[i] = Quests.Side.list[i].id
end
local CONTRACT_A = Quests.Contracts.forLevel(3)
local CONTRACT_B = Quests.Contracts.forLevel(4)
assert(CONTRACT_A and CONTRACT_B, "contracts of levels 3 and 4")

local function side(id: string): string
	return `side:{id}`
end

-- character.quests with the story quest accepted, the given side quests active and contracts of the given levels.
local function quests(story: boolean, sides: { string }, contractLevels: { number }?): any
	local active = {}
	for _, id in sides do
		active[id] = { progress = { 0 }, used = {} }
	end
	local contracts = {}
	for _, level in contractLevels or {} do
		table.insert(contracts, { level = level, progress = { 0 } })
	end
	return {
		main = if story then { id = Quests.Main.list[3].id, progress = { 0, 0 } } else nil,
		mainDone = 2,
		side = { active = active, done = {} },
		contract = {
			done = 0,
			extra = {},
			active = contracts,
			marks = 0,
			auto = false,
			shopWeek = { week = 0, counts = {} },
		},
	}
end

describe("QuestFocus keys", function()
	it("names the story, a side quest and a contract, and refuses junk", function()
		expect(QuestFocus.key(nil)).toBe("main")
		expect(QuestFocus.key({ kind = "side", id = SIDE[1] })).toBe(side(SIDE[1]))
		expect(QuestFocus.key({ kind = "contract" })).toBe("contract")
		expect((QuestFocus.parse(side(SIDE[1])) :: any).id).toBe(SIDE[1])
		expect((QuestFocus.parse(`contract:{CONTRACT_A.id}`) :: any).kind).toBe("contract")
		expect(QuestFocus.parse("side:noSuchQuest")).toBeNil()
		expect(QuestFocus.parse("main:x")).toBeNil()
		expect(QuestFocus.parse(42)).toBeNil()
		expect(QuestFocus.parse(string.rep("a", 200))).toBeNil()
	end)

	it("round-trips the client's legacy focus (nil = the story)", function()
		expect(QuestFocus.fromLegacy(nil)).toBe("main")
		expect(QuestFocus.toLegacy("main")).toBeNil()
		local focus = QuestFocus.toLegacy(side(SIDE[2]))
		expect(QuestFocus.fromLegacy(focus)).toBe(side(SIDE[2]))
		expect(QuestFocus.fromLegacy({ kind = "contract" })).toBe("contract")
		expect(QuestFocus.toLegacy("side:noSuchQuest")).toBeNil()
	end)
end)

describe("QuestFocus.read: old and broken saves", function()
	it("a save without the field is the old default: the story led, nothing else followed", function()
		local saved = QuestFocus.read(nil)
		expect(saved.lead).toBeNil()
		expect(#saved.follow).toBe(0)
		expect(QuestFocus.write(saved)).toBeNil()
		local q = quests(true, { SIDE[1] })
		expect(QuestFocus.lead(saved, q)).toBe("main")
		expect(QuestFocus.tracker(saved, q)).toEqual({ "main" })
	end)

	it("drops junk, duplicates, the story and keys past the limit", function()
		local saved = QuestFocus.read({
			lead = "side:noSuchQuest",
			follow = { "main", side(SIDE[1]), side(SIDE[1]), 7, "junk", side(SIDE[2]), side(SIDE[3]), side(SIDE[4]) },
		})
		expect(saved.lead).toBeNil()
		expect(saved.follow).toEqual({ side(SIDE[1]), side(SIDE[2]), side(SIDE[3]) })
		expect(#QuestFocus.read({ follow = "x" }).follow).toBe(0)
	end)
end)

describe("QuestFocus: Prowadź = one quest", function()
	it("leads to an active quest and back to the story", function()
		local q = quests(true, { SIDE[1] })
		local ok, err, saved = QuestFocus.setLead(QuestFocus.read(nil), side(SIDE[1]), q)
		expect(ok).toBe(true)
		expect(err).toBeNil()
		expect(QuestFocus.lead(saved, q)).toBe(side(SIDE[1]))
		local ok2, _, back = QuestFocus.setLead(saved, "main", q)
		expect(ok2).toBe(true)
		expect(back.lead).toBeNil()
		expect(QuestFocus.lead(back, q)).toBe("main")
	end)

	it("refuses a quest that is not under way or unknown", function()
		local q = quests(true, { SIDE[1] })
		local ok, err = QuestFocus.setLead(QuestFocus.read(nil), side(SIDE[2]), q)
		expect(ok).toBe(false)
		expect(err).toBe("quest.focus.inactive")
		local ok2, err2 = QuestFocus.setLead(QuestFocus.read(nil), "side:noSuchQuest", q)
		expect(ok2).toBe(false)
		expect(err2).toBe("quest.focus.unknown")
	end)

	it("falls back to the story when the led quest ends", function()
		local saved = QuestFocus.read({ lead = side(SIDE[1]) })
		expect(QuestFocus.lead(saved, quests(true, { SIDE[1] }))).toBe(side(SIDE[1]))
		expect(QuestFocus.lead(saved, quests(true, {}))).toBe("main")
	end)

	it("leads to a hunting contract by id or to the first active one", function()
		local q = quests(true, {}, { CONTRACT_A.level })
		expect(QuestFocus.isActive(`contract:{CONTRACT_A.id}`, q)).toBe(true)
		expect(QuestFocus.isActive(`contract:{CONTRACT_B.id}`, q)).toBe(false)
		expect(QuestFocus.isActive("contract", q)).toBe(true)
		expect(QuestFocus.isActive("contract", quests(true, {}))).toBe(false)
	end)
end)

describe("QuestFocus: Śledź = the story plus up to 3", function()
	it("follows at most followMax quests besides the story", function()
		expect(QuestFocus.FOLLOW_MAX).toBe(Config.Quest.followMax)
		expect(Config.Quest.followMax).toBe(3)
		expect(Config.Quest.followPhone).toBe(1)
		local q = quests(true, SIDE)
		local saved = QuestFocus.read(nil)
		for i = 1, 3 do
			local ok, _, nextSaved = QuestFocus.setFollow(saved, side(SIDE[i]), true, q)
			expect(ok).toBe(true)
			saved = nextSaved
		end
		local ok, err = QuestFocus.setFollow(saved, side(SIDE[4]), true, q)
		expect(ok).toBe(false)
		expect(err).toBe("quest.focus.full")
		-- following one again changes nothing; the story is always followed
		local again, _, same = QuestFocus.setFollow(saved, side(SIDE[2]), true, q)
		expect(again).toBe(true)
		expect(same.follow).toEqual(saved.follow)
		expect(QuestFocus.isFollowed(saved, q, "main")).toBe(true)
		-- stop following one, then another fits
		local _, _, fewer = QuestFocus.setFollow(saved, side(SIDE[2]), false, q)
		expect(fewer.follow).toEqual({ side(SIDE[1]), side(SIDE[3]) })
		local okMore, _, more = QuestFocus.setFollow(fewer, side(SIDE[4]), true, q)
		expect(okMore).toBe(true)
		expect(#more.follow).toBe(3)
	end)

	it("frees the place of a quest that ended", function()
		local saved = QuestFocus.read({ follow = { side(SIDE[1]), side(SIDE[2]), side(SIDE[3]) } })
		local q = quests(true, { SIDE[2], SIDE[3], SIDE[4] })
		expect(QuestFocus.followed(saved, q)).toEqual({ side(SIDE[2]), side(SIDE[3]) })
		local ok, _, after = QuestFocus.setFollow(saved, side(SIDE[4]), true, q)
		expect(ok).toBe(true)
		expect(after.follow).toEqual({ side(SIDE[2]), side(SIDE[3]), side(SIDE[4]) })
	end)

	it("refuses to follow a quest that is not under way", function()
		local ok, err = QuestFocus.setFollow(QuestFocus.read(nil), side(SIDE[1]), true, quests(true, {}))
		expect(ok).toBe(false)
		expect(err).toBe("quest.focus.inactive")
	end)
end)

describe("QuestFocus.tracker", function()
	it("shows the story, the led quest, then the followed ones; fewer on a phone", function()
		local q = quests(true, SIDE)
		local saved =
			QuestFocus.read({ lead = side(SIDE[5]), follow = { side(SIDE[1]), side(SIDE[2]), side(SIDE[3]) } })
		expect(QuestFocus.tracker(saved, q)).toEqual({ "main", side(SIDE[5]), side(SIDE[1]), side(SIDE[2]) })
		expect(QuestFocus.tracker(saved, q, true)).toEqual({ "main", side(SIDE[5]) })
		local followedOnly = QuestFocus.read({ follow = { side(SIDE[1]), side(SIDE[2]) } })
		expect(QuestFocus.tracker(followedOnly, q, true)).toEqual({ "main", side(SIDE[1]) })
		expect(#QuestFocus.tracker(saved, q) <= Config.Quest.trackerRows).toBe(true)
	end)

	it("leaves the story out while no story quest is accepted", function()
		local saved = QuestFocus.read({ follow = { side(SIDE[1]) } })
		expect(QuestFocus.tracker(saved, quests(false, { SIDE[1] }))).toEqual({ side(SIDE[1]) })
		expect(QuestFocus.tracker(QuestFocus.read(nil), quests(false, {}))).toEqual({})
	end)

	it("a followed quest that is also led shows once", function()
		local q = quests(true, { SIDE[1] })
		local saved = QuestFocus.read({ lead = side(SIDE[1]), follow = { side(SIDE[1]) } })
		expect(QuestFocus.tracker(saved, q)).toEqual({ "main", side(SIDE[1]) })
	end)
end)
