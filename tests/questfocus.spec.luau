--!strict
-- Q-fundament (docs/zespol/questy/R01/SPOJNE.md §4): Logic/QuestFocus, "Prowadź" = exactly one led quest, the tracker =
-- every quest under way (2026-12-27), old saves without the field (or with the old follow list) read as the default.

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
	it("a save without the field leads to the story; junk and the old follow list are dropped", function()
		local saved = QuestFocus.read(nil)
		expect(saved.lead).toBeNil()
		expect(QuestFocus.write(saved)).toBeNil()
		expect(QuestFocus.lead(saved, quests(true, { SIDE[1] }))).toBe("main")
		expect(QuestFocus.read({ lead = "side:noSuchQuest", follow = { side(SIDE[1]) } }).lead).toBeNil()
		expect(QuestFocus.write(QuestFocus.read({ lead = side(SIDE[1]), follow = { side(SIDE[2]) } }))).toEqual({
			lead = side(SIDE[1]),
		})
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

describe("QuestFocus.tracker", function()
	it("shows every quest under way: the story, the led one, the rest from the highest level down", function()
		local q = quests(true, SIDE, { CONTRACT_A.level, CONTRACT_B.level })
		local list = QuestFocus.tracker(side(SIDE[5]), q)
		expect(#list).toBe(1 + #SIDE + 2)
		expect(list[1]).toBe("main")
		expect(list[2]).toBe(side(SIDE[5]))
		local last = math.huge
		for i = 3, 1 + #SIDE do
			local ref = assert(QuestFocus.parse(list[i]), "a quest")
			local level = (Quests.npcQuest(ref.id :: string) :: any).level
			expect(level <= last).toBe(true)
			last = level
		end
		expect(list[#list - 1]).toBe(`contract:{CONTRACT_B.id}`)
		expect(list[#list]).toBe(`contract:{CONTRACT_A.id}`)
	end)

	it("a quest taken later never pushes an earlier one out", function()
		local one = QuestFocus.tracker(side(SIDE[1]), quests(true, { SIDE[1] }))
		local two = QuestFocus.tracker(side(SIDE[2]), quests(true, { SIDE[1], SIDE[2] }))
		expect(one).toEqual({ "main", side(SIDE[1]) })
		expect(two).toEqual({ "main", side(SIDE[2]), side(SIDE[1]) })
	end)

	it("leaves the story out while none is accepted and a led quest that ended", function()
		expect(QuestFocus.tracker(side(SIDE[2]), quests(false, { SIDE[1] }))).toEqual({ side(SIDE[1]) })
		expect(QuestFocus.tracker(nil, quests(false, {}))).toEqual({})
	end)
end)
