--!strict
-- start-R02 (audit "pierwsza godzina" P1/P2): the goblin raid on the market (Logic/TutorialRaid, Data/Tutorial.RAID).

local T = require("./Test")
local Monsters = require("../src/shared/Data/Monsters")
local Quests = require("../src/shared/Data/Quests")
local TownPlaces = require("../src/shared/Logic/TownPlaces")
local Tutorial = require("../src/shared/Logic/Tutorial")
local TutorialData = require("../src/shared/Data/Tutorial")
local TutorialRaid = require("../src/shared/Logic/TutorialRaid")
local en = require("../src/shared/Data/Localization/en") :: any
local pl = require("../src/shared/Data/Localization/pl") :: any

local RAID = TutorialData.RAID

local function feed(events: { string }): Tutorial.State
	local s = Tutorial.newState()
	for _, e in events do
		s = Tutorial.advance(s, e)
	end
	return s
end

T.describe("TutorialRaid: data", function()
	T.it("the arrival quest is the first story quest and kills RAID.count raid goblins", function()
		T.expect(Quests.Main.list[1].id).toBe(TutorialRaid.QUEST)
		local index = TutorialRaid.objective() :: number
		T.expect(index ~= nil).toBe(true)
		local objective = (Quests.Main.get(TutorialRaid.QUEST) :: any).objectives[index]
		T.expect({ objective.type, objective.monster, objective.area, objective.n })
			.toEqual({ "kill", RAID.monster, RAID.area, RAID.count })
		T.expect(Monsters.get(RAID.monster) ~= nil).toBe(true)
		T.expect(RAID.level).toBe(1)
		T.expect(RAID.hpMul > 0 and RAID.hpMul <= 1).toBe(true)
		T.expect(RAID.atkMul > 0 and RAID.atkMul <= 1).toBe(true)
		for _, key in { RAID.nameKey, RAID.placeKey } do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
		end
	end)

	T.it("the healer and the smith come after the first hunt; the smith's +1 after the first drop", function()
		local order: { string } = {}
		for i = 1, 6 do
			table.insert(order, Quests.Main.list[i].id)
		end
		T.expect(order).toEqual({ "arrival", "portal", "firstHunt", "healer", "smith", "gearUp" })
	end)
end)

T.describe("TutorialRaid: wanted", function()
	local taken = { main = { id = "arrival", progress = { 0 } } }
	T.it("the missing kills while the arrival quest wants them, only in the city", function()
		T.expect(TutorialRaid.wanted(RAID.map, taken, feed({ "move", "quest" }))).toBe(RAID.count)
		T.expect(TutorialRaid.wanted(RAID.map, { main = { id = "arrival", progress = { 2 } } }, nil)).toBe(1)
		T.expect(TutorialRaid.wanted("meadows", taken, nil)).toBe(0)
		T.expect(TutorialRaid.wanted(nil, taken, nil)).toBe(0)
	end)

	T.it("nothing before the quest is taken or after the tutorial's fight steps", function()
		T.expect(TutorialRaid.wanted(RAID.map, {}, feed({ "move" }))).toBe(0)
		T.expect(TutorialRaid.wanted(RAID.map, nil, nil)).toBe(0)
		local done = { main = { id = "arrival", progress = { RAID.count } } }
		T.expect(TutorialRaid.wanted(RAID.map, done, feed({ "move", "quest", "attack", "skill" }))).toBe(0)
		T.expect(TutorialRaid.wanted(RAID.map, { main = { id = "portal", progress = { 0 } } }, nil)).toBe(0)
	end)

	T.it("one straggler while the attack or skill step still waits", function()
		local done = { main = { id = "arrival", progress = { RAID.count } } }
		T.expect(TutorialRaid.wanted(RAID.map, done, feed({ "move", "quest" }))).toBe(1)
		T.expect(TutorialRaid.wanted(RAID.map, done, feed({ "move", "quest", "attack" }))).toBe(1)
		T.expect(TutorialRaid.wanted(RAID.map, done, Tutorial.skip(feed({ "move", "quest" })))).toBe(0)
	end)
end)

T.describe("TutorialRaid: spots", function()
	T.it("RAID.count free points near the market, apart from each other", function()
		local spots = TutorialRaid.spots()
		T.expect(#spots).toBe(RAID.count)
		for i, p in spots do
			T.expect({ i, TownPlaces.isFree(p[1], p[2]) }).toEqual({ i, true })
			local d = math.sqrt((p[1] - RAID.x) ^ 2 + (p[2] - RAID.z) ^ 2)
			T.expect({ i, d <= RAID.spread + 40 }).toEqual({ i, true })
			for k = i + 1, #spots do
				local q = spots[k]
				T.expect({ i, k, (p[1] - q[1]) ^ 2 + (p[2] - q[2]) ^ 2 >= 16 }).toEqual({ i, k, true })
			end
		end
		T.expect(TutorialRaid.spots()).toBe(spots) -- computed once
	end)
end)
