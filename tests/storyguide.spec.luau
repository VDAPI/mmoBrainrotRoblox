--!strict
-- Owner 2026-12-10 (the first hour): the golden guide after the tutorial (Logic/StoryGuide).

local Config = require("../src/shared/Config")
local Npcs = require("../src/shared/Data/Npcs")
local Quests = require("../src/shared/Data/Quests")
local StoryGuide = require("../src/shared/Logic/StoryGuide")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function state(main: any, mainDone: number): any
	return {
		main = main,
		mainDone = mainDone,
		daily = { day = 1, list = {}, rerolls = 0 },
		contract = { done = Quests.Contracts.MAX_LEVEL },
	}
end

-- the first story quest that waits for a level after the one before it, and how many come before it
local function waiting(): (number, Quests.MainQuest)
	for i, quest in Quests.Main.list do
		local before = Quests.Main.list[i - 1]
		if before and quest.level - Quests.Main.LEVEL_SLACK > before.level then
			return i - 1, quest
		end
	end
	error("no waiting story quest")
end

describe("StoryGuide", function()
	it("leads to the tracked quest's target, and not above the level cap", function()
		local target = { map = "meadows", x = 100, z = 0 }
		local pick = StoryGuide.pick(state(nil, 0), 3, nil, target, nil)
		expect(pick and pick.why).toBe("track")
		expect(StoryGuide.pick(state(nil, 0), Config.Onboarding.guideMaxLevel + 1, nil, target, nil)).toBe(nil)
	end)

	it("stays quiet in a hunting ground the player already stands in, never at an NPC", function()
		local place = { map = "meadows", x = 100, z = 0 }
		local here = { map = "meadows", x = 140, z = 30 }
		expect(StoryGuide.pick(state(nil, 0), 3, nil, place, here)).toBe(nil)
		local npc = { map = "meadows", x = 100, z = 0, npc = "scout_meadows" }
		local pick = StoryGuide.pick(state(nil, 0), 3, nil, npc, here)
		expect(pick and pick.why).toBe("track")
	end)

	it("leads to the next story quest's giver when none is taken", function()
		local first = Quests.Main.list[1]
		local pick = StoryGuide.pick(state(nil, 0), 1, nil, nil, nil)
		expect(pick and pick.why).toBe("giver")
		expect(pick and pick.target.npc).toBe(first.giver)
	end)

	it("while the story waits for a level: the nearest gold '!' on this map, and says from which level", function()
		local done, quest = waiting()
		local level = Quests.Main.list[done].level
		local quests = state(nil, done)
		expect(StoryGuide.waitLevel(quests, level)).toBe(quest.level - Quests.Main.LEVEL_SLACK)
		expect(StoryGuide.waitLevel(quests, quest.level)).toBe(nil)
		local giver = Npcs.get(quest.giver)
		assert(giver, "giver")
		local here = { map = giver.map, x = giver.position.x, z = giver.position.z }
		local pick = StoryGuide.pick(quests, level, nil, nil, here)
		assert(pick, "a side quest to point at")
		expect(pick.why == "side" or pick.why == "turnIn").toBe(true)
		-- this map's, else the town's (the Meadows' first side arc starts at the city granary)
		expect(pick.target.map == giver.map or pick.target.map == Config.StartingMap).toBe(true)
		expect(pick.target.npc ~= nil).toBe(true)
	end)
end)

local Items = require("../src/shared/Data/Items")
local Tutorial = require("../src/shared/Logic/Tutorial")
local TutorialData = require("../src/shared/Data/Tutorial")

describe("Level gifts 2-10 (Data/Tutorial.GIFTS)", function()
	it("a new character gets each level's gift once, in order, never at the reward level", function()
		local state = Tutorial.newState()
		expect(#Tutorial.giftsDue(state, 1)).toBe(0)
		local due = Tutorial.giftsDue(state, 4)
		expect(#due).toBe(3)
		expect(due[1].level).toBe(2)
		state = Tutorial.withGifts(state, 4)
		expect(#Tutorial.giftsDue(state, 4)).toBe(0)
		for _, gift in Tutorial.giftsDue(state, 10) do
			expect(gift.level ~= TutorialData.REWARD_LEVEL).toBe(true)
		end
	end)

	it("an older save (no gifts field) gets nothing back, and the field survives the copy", function()
		local old = Tutorial.sanitize({ step = 7, done = true, skipped = false, reward = true })
		expect(old.gifts).toBe(nil)
		expect(#Tutorial.giftsDue(old, 9)).toBe(0)
		local settled = Tutorial.withGifts(old, 9)
		expect(settled.gifts).toBe(9)
		expect(Tutorial.sanitize(settled).gifts).toBe(9)
		expect(#Tutorial.giftsDue(settled, 10)).toBe(1)
	end)

	it("every gift item exists, for every class, and none gives EXP, gold or Fortune", function()
		for _, class in { "Warrior", "Hunter", "Mage", "Cleric" } do
			for _, gift in TutorialData.GIFTS do
				for _, entry in Tutorial.giftItems(gift, class) do
					expect(`{entry.id} {Items.get(entry.id) ~= nil}`).toBe(`{entry.id} true`)
					expect(string.find(entry.id, "fortune") == nil).toBe(true)
					expect(entry.n > 0).toBe(true)
				end
			end
		end
	end)
end)
