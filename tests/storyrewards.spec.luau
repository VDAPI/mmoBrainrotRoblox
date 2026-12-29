--!strict
-- Q-nagrody (2026-12-16, docs/zespol/questy/R01/nagrody.md): the story's gear ladder (reward.choice from level 16, a
-- Heroic choice at every chapter's end), the chapter card's data (Logic/StoryRewards.card), the reward summary of a
-- hand-in, the chapter titles and the region chronicle's account looks.

local Config = require("../src/shared/Config")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local Exp = require("../src/shared/Logic/Exp")
local Locale = require("../src/shared/Util/Locale")
local Quests = require("../src/shared/Data/Quests")
local Rng = require("../src/shared/Logic/Rng")
local SideQuests = require("../src/shared/Logic/SideQuests")
local StoryRewards = require("../src/shared/Logic/StoryRewards")
local TitleData = require("../src/shared/Data/Titles")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local Main = Quests.Main

local function both(key: string): boolean
	return Locale.has(key, "pl") and Locale.has(key, "en")
end

describe("Story gear ladder (Q-nagrody)", function()
	it("puts no reward choice under level 16 and a Heroic one on every chapter's last quest", function()
		local ends = 0
		for _, quest in Main.list do
			if quest.level < Main.CHOICE_FROM then
				expect(quest.reward.choice).toBeNil()
			elseif Main.chapterEnd(quest.id) then
				ends += 1
				expect(quest.reward.choice).toBe("final")
			end
		end
		expect(ends).toBe(#Main.CHAPTERS)
	end)

	it("offers an item every 4-5 story quests from level 16 (at most 5 quests apart)", function()
		local last: number? = nil
		local count = 0
		for i, quest in Main.list do
			if quest.level >= Main.CHOICE_FROM and not last then
				last = i - 1
			end
			if quest.reward.choice then
				count += 1
				if last then
					expect(i - last <= 5).toBe(true)
				end
				last = i
			end
		end
		expect(count >= 18).toBe(true)
	end)

	it("knows the chapter a quest ends", function()
		expect(Main.chapterEnd("warCouncil")).toBe(1)
		expect(Main.chapterEnd("queensLegacy")).toBe(2)
		expect(Main.chapterEnd("coldFire")).toBe(3)
		expect(Main.chapterEnd("vaelgrath")).toBe(4)
		expect(Main.chapterEnd("endAndBeginning")).toBe(5)
		expect(Main.chapterEnd("morvane")).toBeNil()
		expect(Main.chapterEnd("nope")).toBeNil()
	end)

	it("rolls class gear for a story quest like for a side arc (Unique steps, Heroic chapter ends)", function()
		local rng = Rng.new(7)
		local n = 0
		local function uid(): string
			n += 1
			return `uid{n}`
		end
		for _, class in { "Warrior", "Hunter", "Mage", "Cleric" } do
			for _, quest in Main.list do
				local kind = quest.reward.choice
				if kind then
					local items = SideQuests.rollChoice(quest :: any, class, rng, uid, quest.level)
					expect(#items).toBe(Config.SideQuest.choiceCount)
					for _, item in items do
						expect(item.rarity).toBe(Config.SideQuest.choiceRarity[kind])
						expect(item.ilvl).toBe(quest.level)
					end
				end
			end
		end
	end)
end)

describe("StoryRewards", function()
	it("reads EXP as a whole share of the level", function()
		local need = Exp.expToNext(30)
		expect(StoryRewards.levelShare(math.floor(need * 0.45), 30)).toBe(45)
		expect(StoryRewards.levelShare(1, 30)).toBe(0)
		expect(StoryRewards.levelShare(0, 30)).toBeNil()
		expect(StoryRewards.levelShare(1000, Config.MaxLevel)).toBeNil()
		expect(StoryRewards.levelShare(need * 2, 30)).toBe(200)
	end)

	it("names the mount of a reward (the hand-in's card shows it)", function()
		expect(StoryRewards.summary({ exp = 0, gold = 0, mount = "horse" }, 5).mount).toBe("horse")
	end)

	it("summarises a reward (no zero marks or shards, items copied, the window flag)", function()
		local s = StoryRewards.summary(
			{ exp = 100, gold = 50, items = { { id = "potion_hp_1", n = 2 } }, marks = 0, shards = 3 },
			5,
			nil,
			true
		)
		expect(s.exp).toBe(100)
		expect(s.gold).toBe(50)
		expect(s.marks).toBeNil()
		expect(s.shards).toBe(3)
		expect(#s.items).toBe(1)
		expect(s.window).toBe(true)
		expect(s.pct ~= nil).toBe(true)
	end)

	it("gives every chapter's end a title, a card and its texts", function()
		for _, chapter in Main.CHAPTERS do
			local last: string? = nil
			for _, quest in Main.list do
				if Main.chapterEnd(quest.id) == chapter.n then
					last = quest.id
				end
			end
			assert(last, `chapter {chapter.n} has no end`)
			local titleId = StoryRewards.titleOf(last)
			assert(titleId, `no title for the end of chapter {chapter.n}`)
			local def = assert(TitleData.get(titleId))
			expect(both(def.nameKey)).toBe(true)
			local quest = assert(Main.get(last))
			local card = assert(StoryRewards.card(last, quest.reward, quest.level, { id = "x", rarity = 3 }))
			expect(card.n).toBe(chapter.n)
			expect(card.title).toBe(titleId)
			expect(card.final).toBe(chapter.final == true)
			expect(card.reward.item ~= nil).toBe(true)
			expect(both(`story.card.chapter.{chapter.n}`)).toBe(true)
			expect(both(`story.card.headline.{chapter.n}`)).toBe(true)
		end
		expect(StoryRewards.card("ruins", { exp = 1, gold = 1 }, 24)).toBeNil()
		expect(StoryRewards.titleOf("ruins")).toBeNil()
	end)
end)

describe("Region chronicle looks (Q-nagrody)", function()
	it("has one account look per side region, never sold", function()
		for _, region in Quests.Side.REGION_ORDER do
			local found = 0
			for _, def in Cosmetics.list do
				if StoryRewards.regionOf(def.id) == region then
					found += 1
					expect(def.price).toBe(0)
					expect(def.weekly).toBeNil()
					expect(both(def.nameKey)).toBe(true)
				end
			end
			expect(found).toBe(1)
		end
	end)

	it("is earned with every side arc of the region", function()
		local done: { [string]: boolean } = {}
		local character = { quests = { side = { done = done, active = {} } } }
		expect(#StoryRewards.regionLooks(character)).toBe(0)
		for _, arc in Quests.Side.REGIONS.meadows do
			for _, quest in Quests.Side.byArc[arc] do
				done[quest.id] = true
			end
		end
		local looks = StoryRewards.regionLooks(character)
		expect(#looks).toBe(1)
		expect(StoryRewards.regionOf(looks[1])).toBe("meadows")
		expect(#StoryRewards.regionLooks(nil)).toBe(0)
	end)
end)
