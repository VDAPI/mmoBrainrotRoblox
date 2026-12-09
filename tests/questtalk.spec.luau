--!strict
-- Owner 2026-12-09 ("powinienem klikać konkretne opcje dialogowe, żeby misje się robiły"): quest talk steps
-- (Logic/QuestTalk). Opening an NPC counts nothing; the right answer of the open step counts exactly its objective.

local NpcMarks = require("../src/shared/Logic/NpcMarks")
local QuestTalk = require("../src/shared/Logic/QuestTalk")
local Rng = require("../src/shared/Logic/Rng")
local SideQuests = require("../src/shared/Logic/SideQuests")
local Test = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local Quests = require("../src/shared/Data/Quests")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function quests(main: any, active: { [string]: any }?): any
	return {
		main = main,
		mainDone = 0,
		daily = { day = 0, list = {}, rerolls = 0 },
		side = { active = active or {}, done = {} },
		said = {},
	}
end

local function firstDeliver(): any
	for _, quest in Quests.npcList do
		if quest.objectives[1] and quest.objectives[1].type == "deliver" and quest.objectives[1].npc == nil then
			return quest
		end
	end
	return nil
end

describe("QuestTalk", function()
	it("offers a step only once every objective before it is done", function()
		-- frostSign: talk sergeant, escort, talk Anzelm
		local q = quests({ id = "frostSign", progress = { 0, 0, 0 }, used = {} })
		expect(#QuestTalk.pending(q, "warrior", "sergeant")).toBe(1)
		expect(#QuestTalk.pending(q, "warrior", "brother_anzelm")).toBe(0)
		q.main.progress = { 1, 0, 0 }
		expect(#QuestTalk.pending(q, "warrior", "sergeant")).toBe(0)
		expect(#QuestTalk.pending(q, "warrior", "brother_anzelm")).toBe(0)
		q.main.progress = { 1, 1, 0 }
		local steps = QuestTalk.pending(q, "warrior", "brother_anzelm")
		expect(#steps).toBe(1)
		expect(steps[1].index).toBe(3)
		expect(QuestTalk.find(q, "warrior", "brother_anzelm", "frostSign") ~= nil).toBe(true)
		expect(QuestTalk.find(q, "warrior", "brother_anzelm", "smith")).toBe(nil)
	end)

	it("finds side deliveries at the turn-in NPC and marks that NPC", function()
		local quest = assert(firstDeliver(), "a side delivery")
		local q = quests(nil, { [quest.id] = SideQuests.newEntry(quest) })
		expect(#QuestTalk.pending(q, "warrior", quest.turnIn)).toBe(1)
		expect(NpcMarks.all(q, 50, "warrior")[quest.turnIn]).toBe("turnIn")
	end)

	it("counts only the named quest and objective", function()
		local main = { id = "queensLegacy", progress = { 0, 0, 0 }, used = {} }
		local q = quests(main)
		local quest, entry = SideQuests.mainEntry(q)
		assert(quest and entry, "queensLegacy entry")
		local data = { npc = "brother_anzelm", quest = "queensLegacy", index = 1 }
		expect(#SideQuests.advance(entry, quest, "talk", data, Rng.new(1))).toBe(1)
		expect(entry.progress[1]).toBe(1)
		expect(entry.progress[2]).toBe(0) -- the second delivery at Anzelm is its own step
		-- another quest's answer or another NPC counts nothing here
		local other = { npc = "brother_anzelm", quest = "frostSign", index = 2 }
		expect(#SideQuests.advance(entry, quest, "talk", other, Rng.new(1))).toBe(0)
		local wrongNpc = { npc = "alchemist", quest = "queensLegacy", index = 2 }
		expect(#SideQuests.advance(entry, quest, "talk", wrongNpc, Rng.new(1))).toBe(0)
	end)

	it("gives every step 3 answers, exactly one right, the same on every visit", function()
		for _, step in QuestTalk.all() do
			local a, b = QuestTalk.options(step), QuestTalk.options(step)
			expect(#a).toBe(QuestTalk.OPTIONS)
			local right, ids = 0, {}
			for i, option in a do
				expect(option.id).toBe(b[i].id)
				expect(ids[option.id]).toBe(nil)
				ids[option.id] = true
				if option.right then
					right += 1
				else
					expect(type(option.reply)).toBe("string")
				end
			end
			expect(right).toBe(1)
		end
	end)

	it("has every text in both languages, short", function()
		local problems: { string } = {}
		local function check(key: string, cap: number)
			local p, e = (pl :: any)[key], (en :: any)[key]
			if type(p) ~= "string" or type(e) ~= "string" then
				table.insert(problems, `{key}: missing`)
			elseif utf8.len(p) > cap or utf8.len(e) > cap then
				table.insert(problems, `{key}: longer than {cap}`)
			end
		end
		for _, step in QuestTalk.all() do
			for _, option in QuestTalk.options(step) do
				check(option.key, 70)
				if option.reply then
					check(option.reply, 140)
				end
			end
			check(QuestTalk.openOf(step), 140)
			check(QuestTalk.doneOf(step), 140)
		end
		for _, key in { "quest.talk.row", "quest.talk.rowDeliver", "quest.talk.nothing" } do
			check(key, 60)
		end
		-- a quest's own wrong answer always comes with its reply
		for key in pl :: any do
			if string.match(key, "^quest%.[%w_]+%.wrong%d+$") then
				check(`{key}.reply`, 140)
			end
		end
		expect(problems).toEqual({})
	end)
end)
