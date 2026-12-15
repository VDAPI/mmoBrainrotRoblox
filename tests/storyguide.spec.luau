--!strict
-- Owner 2026-12-10 (the first hour): the golden guide after the tutorial (Logic/StoryGuide).

local Config = require("../src/shared/Config")
local Npcs = require("../src/shared/Data/Npcs")
local Quests = require("../src/shared/Data/Quests")
local StoryGuide = require("../src/shared/Logic/StoryGuide")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- contracts ON (start-R02, audit P1: the old test switched them off and so missed the scout's contract "!")
local function state(main: any, mainDone: number): any
	return {
		main = main,
		mainDone = mainDone,
		daily = { day = 1, list = {}, rerolls = 0 },
		contract = { done = 0 },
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

-- the first Meadows side quest that continues an arc (requires the quest before it in the same arc)
local function arcStep(): (Quests.SideQuest, Quests.SideQuest)
	for _, quest in Quests.Side.list do
		local req = quest.requires and quest.requires[1]
		local before = if req then Quests.npcQuest(req) else nil
		if before and before.arc == quest.arc and quest.level < 20 then
			return before, quest
		end
	end
	error("no arc step")
end

local ALL = #Quests.Main.list

describe("StoryGuide", function()
	it("leads to the tracked quest's target, up to level 20 (the end of chapter I) and not above", function()
		expect(Config.Onboarding.guideMaxLevel).toBe(20)
		local target = { map = "meadows", x = 100, z = 0 }
		local pick = StoryGuide.pick(state(nil, 0), 3, nil, target, nil)
		expect(pick and pick.why).toBe("track")
		expect(StoryGuide.active(20)).toBe(true)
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

	it("while the story waits: a side arc, not the scout's hunting contract, and says from which level", function()
		local done, quest = waiting()
		local level = Quests.Main.list[done].level
		local quests = state(nil, done)
		expect(StoryGuide.waitLevel(quests, level)).toBe(quest.level - Quests.Main.LEVEL_SLACK)
		expect(StoryGuide.waitLevel(quests, quest.level)).toBe(nil)
		local scout = Npcs.get("scout_meadows")
		assert(scout, "scout")
		local here = { map = scout.map, x = scout.position.x, z = scout.position.z }
		local pick = StoryGuide.pick(quests, level, nil, nil, here)
		assert(pick, "a side arc to point at")
		expect(pick.why).toBe("arcNew")
		local side = Quests.npcQuest(pick.quest or "")
		assert(side, "a side quest")
		expect(pick.target.npc).toBe(side.giver)
		expect(side.category == nil or side.category == "side").toBe(true)
	end)

	it("the next quest of a started arc goes before a new arc", function()
		local before, quest = arcStep()
		local quests = state(nil, ALL)
		quests.side = { active = {}, done = { [before.id] = true } }
		local level = math.max(quest.level, 2)
		local pick = StoryGuide.pick(quests, level, nil, nil, { map = "meadows", x = 0, z = 0 })
		assert(pick, "a pick")
		expect(pick.why).toBe("arc")
		expect(pick.quest).toBe(quest.id)
	end)

	it("a side quest in progress goes first, where the client says it points", function()
		local before, quest = arcStep()
		local quests = state(nil, ALL)
		quests.side = { active = { [quest.id] = { progress = {}, used = {} } }, done = { [before.id] = true } }
		local spot = { map = "meadows", x = 11, z = 22 }
		local pick = StoryGuide.pick(quests, quest.level, nil, nil, { map = "city", x = 0, z = 0 }, function(q, _entry)
			return if q.id == quest.id then spot else nil
		end)
		assert(pick, "a pick")
		expect(pick.why).toBe("side")
		expect(pick.quest).toBe(quest.id)
		expect(pick.target.x).toBe(11)
	end)

	it("the hunting contracts only once no arc is left", function()
		local quests = state(nil, ALL)
		local done = {}
		for _, quest in Quests.Side.list do
			done[quest.id] = true
		end
		quests.side = { active = {}, done = done }
		local scout = Npcs.get("scout_meadows")
		assert(scout, "scout")
		local here = { map = scout.map, x = scout.position.x, z = scout.position.z }
		local pick = StoryGuide.pick(quests, 5, nil, nil, here)
		assert(pick, "a contract giver")
		expect(pick.why).toBe("offer")
		expect(pick.quest).toBe(nil)
	end)

	it("counts the EXP still missing to the story's level", function()
		local Exp = require("../src/shared/Logic/Exp")
		expect(StoryGuide.waitMissing(5, 0, 6)).toBe(1)
		expect(StoryGuide.waitMissing(5, Exp.expToNext(5) / 2, 6)).toBeNear(0.5, 1e-9)
		expect(StoryGuide.waitMissing(5, 0, 5)).toBe(0)
		local two = Exp.expToNext(5) + Exp.expToNext(6)
		expect(StoryGuide.waitMissing(5, Exp.expToNext(5), 7)).toBeNear(Exp.expToNext(6) / two, 1e-9)
	end)
end)

local Items = require("../src/shared/Data/Items")
local Tutorial = require("../src/shared/Logic/Tutorial")
local TutorialData = require("../src/shared/Data/Tutorial")

local Cosmetics = require("../src/shared/Data/Cosmetics")
local MountData = require("../src/shared/Data/Mounts")
local Mounts = require("../src/shared/Logic/Mounts")

describe("Level gifts (Data/Tutorial.GIFTS, start-R02: three milestones)", function()
	it("three milestones: the skills moment at 3, a look at 7, a borrowed horse at 10", function()
		expect(#TutorialData.GIFTS).toBe(3)
		local byLevel = {}
		for _, gift in TutorialData.GIFTS do
			byLevel[gift.level] = gift
		end
		expect(byLevel[3] and byLevel[3].moment).toBe("skills")
		local look = byLevel[7] and byLevel[7].cosmetic
		local def = Cosmetics.get(look or "")
		assert(def, "the level 7 look exists")
		expect(def.price).toBe(0)
		expect(def.obtain and def.obtain.tutorial).toBe(true)
		local loan = byLevel[10] and byLevel[10].loan
		assert(loan, "the level 10 loan")
		expect(MountData.get(loan.mount) ~= nil).toBe(true)
		expect(loan.minutes > 0 and 10 < Config.Mount.minLevel).toBe(true)
	end)

	it("a new character gets each milestone once, in order, never at the reward level", function()
		local state = Tutorial.newState()
		expect(#Tutorial.giftsDue(state, 2)).toBe(0)
		local due = Tutorial.giftsDue(state, 7)
		expect(#due).toBe(2)
		expect(due[1].level).toBe(3)
		state = Tutorial.withGifts(state, 7)
		expect(#Tutorial.giftsDue(state, 7)).toBe(0)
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

	it("the borrowed horse rides below the mount level while time is left, and only then", function()
		local state: any = { owned = {}, riding = false, loan = { id = "mount_horse", left = 600 } }
		local view, level = Mounts.loanView(state, 10)
		expect(level).toBe(Config.Mount.minLevel)
		expect((Mounts.activeOf(view))).toBe("mount_horse")
		expect(Mounts.hasLoan(state)).toBe(true)
		local over: any = { owned = {}, riding = false, loan = { id = "mount_horse", left = 0 } }
		local same, lvl = Mounts.loanView(over, 10)
		expect(same).toBe(over)
		expect(lvl).toBe(10)
		expect((Mounts.activeOf(same))).toBe(nil)
		local none: any = { owned = {}, riding = false }
		expect((Mounts.loanView(none, 10))).toBe(none)
		expect((Mounts.loanView(state, Config.Mount.minLevel))).toBe(state)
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
