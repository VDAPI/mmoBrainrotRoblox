--!strict
-- R01 znaczniki: the hunting zone of the led quest (Logic/QuestZone).

local Areas = require("../src/shared/Data/Areas")
local QuestLogic = require("../src/shared/Logic/QuestLogic")
local QuestZone = require("../src/shared/Logic/QuestZone")
local Quests = require("../src/shared/Data/Quests")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- The first story quest whose first objective hunts in a named area.
local function huntQuest(): Quests.MainQuest?
	for _, quest in Quests.Main.list do
		local first = quest.objectives[1]
		if first.type == "kill" and first.area and Areas.areaById(first.area) and not first.variant then
			return quest
		end
	end
	return nil
end

describe("QuestZone", function()
	it("a story hunt in an area is that whole area with its count", function()
		local quest = huntQuest() :: Quests.MainQuest
		expect(quest ~= nil).toBe(true)
		local progress = QuestLogic.emptyProgress(quest.objectives)
		progress[1] = 1
		local zone =
			QuestZone.of({ main = { id = quest.id, progress = progress } }, "main", quest.level) :: QuestZone.Zone
		expect(zone ~= nil).toBe(true)
		local area, map = Areas.areaById(quest.objectives[1].area :: string)
		expect(zone.area).toBe((area :: any).id)
		expect(zone.map).toBe(map)
		expect(zone.have).toBe(1)
		expect(zone.need).toBe(quest.objectives[1].n)
		local r = zone.rect
		expect(QuestZone.inside(zone, map, (r[1] + r[3]) / 2, (r[2] + r[4]) / 2)).toBe(true)
		expect(QuestZone.inside(zone, map, r[3] + 50, r[4] + 50)).toBe(false)
		expect(QuestZone.inside(zone, "nowhere", (r[1] + r[3]) / 2, (r[2] + r[4]) / 2)).toBe(false)
	end)

	it("no zone once the hunt is done, for a finished quest or nothing taken", function()
		local quest = huntQuest() :: Quests.MainQuest
		local done = {}
		for i, objective in quest.objectives do
			done[i] = objective.n
		end
		expect(QuestZone.of({ main = { id = quest.id, progress = done } }, "main", quest.level)).toBeNil()
		expect(QuestZone.of({}, "main", 1)).toBeNil()
		expect(QuestZone.of(nil, "main", 1)).toBeNil()
	end)

	it("a hunting contract hunts in its area", function()
		local contract = Quests.Contracts.forLevel(1) :: any
		local quests = { contract = { done = 0, active = { { level = 1, progress = { 0 } } } } }
		local zone = QuestZone.of(quests, "contract", 1) :: QuestZone.Zone
		expect(zone ~= nil).toBe(true)
		expect(zone.area).toBe(contract.area)
		expect(QuestZone.of(quests, `contract:{contract.id}`, 1) ~= nil).toBe(true)
	end)
end)

return nil
