--!strict
-- Q-fundament (docs/zespol/questy/R01/SPOJNE.md §5-§7, docs/UI-ZASADY.md §3 "Słownik questów"): the goal sentence of
-- every story quest (quest.<id>.goal, Logic/QuestGoal), the "Now" line built on it, the quest glossary's words and
-- the one quest palette (Data/UiPalette.mark).

local QuestGoal = require("../src/shared/Logic/QuestGoal")
local QuestRows = require("../src/shared/Logic/QuestRows")
local Quests = require("../src/shared/Data/Quests")
local TextCaps = require("../src/shared/Logic/TextCaps")
local UiPalette = require("../src/shared/Data/UiPalette")
local Test = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function fail(problems: { string }, what: string)
	if #problems > 0 then
		error(`{#problems} {what}:\n{table.concat(problems, "\n", 1, math.min(#problems, 30))}`, 0)
	end
end

describe("quest.<id>.goal", function()
	-- Q-teksty (2026-12-16): the story, the side quests and the boss quests (each one shows "Now" from its goal)
	local function goalQuests(): { { id: string } }
		local list: { { id: string } } = {}
		for _, group in { Quests.Main.list :: { any }, Quests.Side.list :: { any }, Quests.Boss.list :: { any } } do
			for _, quest in group do
				table.insert(list, quest)
			end
		end
		return list
	end

	it("every story, side and boss quest has one goal sentence of at most 60 characters in pl and en", function()
		expect(QuestGoal.GOAL_MAX).toBe(TextCaps.SURFACES.line.chars)
		local problems = {}
		for _, quest in goalQuests() do
			for lang, tbl in { pl = pl, en = en } :: { [string]: { [string]: string } } do
				local key = QuestGoal.key(quest.id)
				local text = tbl[key]
				if text == nil then
					table.insert(problems, `{lang} {key}: missing`)
				else
					local ok, why = TextCaps.check("line", text)
					if not ok then
						table.insert(problems, `{lang} {key}: {why}`)
					end
					if string.find(text, "—", 1, true) or string.find(text, "{", 1, true) then
						table.insert(problems, `{lang} {key}: an em dash or a placeholder`)
					end
				end
			end
		end
		fail(problems, "story goals missing or too long")
	end)

	it("a goal is no copy of the quest's title", function()
		local problems = {}
		for _, quest in goalQuests() do
			local key = QuestGoal.key(quest.id)
			if pl[key] == pl[`quest.{quest.id}.title`] then
				table.insert(problems, key)
			end
		end
		fail(problems, "goals equal to the title")
	end)
end)

describe("QuestGoal.now", function()
	local objectives: { Quests.Objective } = {
		{ type = "kill", monster = "wolf", n = 8 },
		{ type = "talk", npc = "elder", n = 1 },
	}
	local function label(objective: Quests.Objective, have: number): string
		return `{objective.type} {have}/{objective.n}`
	end

	it("is the goal with the current step's count", function()
		local list = QuestRows.build(objectives, { 3, 0 }, "elder", label)
		local line = QuestGoal.now(list, "Hunt the wolves", "Return to: Elder")
		expect(line.text).toBe("Hunt the wolves")
		expect(line.progress).toBe("3/8")
		expect(line.step).toBe("kill 3/8")
		expect(line.index).toBe(1)
		expect(line.fromGoal).toBe(true)
		expect(QuestGoal.format(line)).toBe("Hunt the wolves 3/8")
	end)

	it("an uncounted step of several shows how many steps are done", function()
		local list = QuestRows.build(objectives, { 8, 0 }, "elder", label)
		local line = QuestGoal.now(list, "Hunt the wolves", "Return to: Elder")
		expect(line.progress).toBe("✓ 1/2")
		expect(line.index).toBe(2)
	end)

	it("a quest of several steps names the step the player is at (2026-12-27)", function()
		local list = QuestRows.build(objectives, { 8, 0 }, "elder", label)
		local line = QuestGoal.step(QuestGoal.now(list, "Hunt the wolves", "Return to: Elder"), list)
		expect(line.text).toBe("talk")
		expect(line.progress).toBe("✓ 1/2")
		-- one step: the goal's sentence stays, and so does "Return to"
		local one = QuestRows.build({ objectives[1] }, { 3 }, "elder", label)
		expect(QuestGoal.step(QuestGoal.now(one, "Hunt the wolves", ""), one).text).toBe("Hunt the wolves")
		-- Studio check 2026-12-31: a running ambush is said in a quest of one step too (the foes left, the wagon)
		expect(QuestGoal.step(QuestGoal.now(one, "Hunt the wolves", ""), one, true).fromGoal).toBe(false)
		local done = QuestRows.build(objectives, { 8, 1 }, "elder", label)
		expect(QuestGoal.step(QuestGoal.now(done, "Hunt the wolves", "Return to: Elder"), done).text).toBe(
			"Return to: Elder"
		)
	end)

	it("falls back to the current step's own text without a goal", function()
		local list = QuestRows.build(objectives, { 3, 0 }, "elder", label)
		local line = QuestGoal.now(list, nil, "")
		expect(line.text).toBe("kill")
		expect(line.progress).toBe("3/8")
		expect(line.fromGoal).toBe(false)
		expect(QuestGoal.format(QuestGoal.now(list, "", ""))).toBe("kill 3/8")
	end)

	it("follows the saved answer's step first while it is open", function()
		local list = QuestRows.build(objectives, { 3, 0 }, "elder", label)
		expect(QuestGoal.now(list, nil, "", 2).index).toBe(2)
		local done = QuestRows.build(objectives, { 3, 1 }, "elder", label)
		expect(QuestGoal.now(done, nil, "", 2).index).toBe(1)
	end)

	it("says where to hand in once every step is done", function()
		local list = QuestRows.build(objectives, { 8, 1 }, "elder", label)
		local line = QuestGoal.now(list, "Hunt the wolves", "Return to: Elder")
		expect(line.ready).toBe(true)
		expect(line.text).toBe("Return to: Elder")
		expect(line.progress).toBe(QuestRows.DONE_MARK)
		-- without a turn-in NPC the goal stays
		expect(QuestGoal.now(list, "Hunt the wolves", "").text).toBe("Hunt the wolves")
	end)
end)

describe("quest glossary (UI-ZASADY §3)", function()
	-- the words the glossary replaced, and the keys that must carry the new ones
	local REPLACED = { "Minutnik", "Pokaż drogę", "Dotychczasowa historia", "Strzałka do" }
	local KEPT: { [string]: string } = {
		["hud.stack.timers"] = "Odliczanie",
		["timers.title"] = "Odliczanie",
		["quest.history"] = "Kronika",
		["tracker.pick.walk"] = "Prowadź",
		["tracker.group.daily"] = "Ogłoszenia",
		["tracker.group.weekly"] = "Ogłoszenia",
		["tracker.group.contracts"] = "Zlecenia łowieckie",
	}

	it("no Polish text uses a replaced word", function()
		local problems = {}
		for key, text in pl :: { [string]: string } do
			for _, word in REPLACED do
				if string.find(text, word, 1, true) then
					table.insert(problems, `{key}: {word}`)
				end
			end
		end
		table.sort(problems)
		fail(problems, "texts with a word the quest glossary replaced")
	end)

	it("the HUD and journal labels use the glossary's words", function()
		for key, word in KEPT do
			expect(string.find(pl[key], word, 1, true) ~= nil).toBe(true)
			expect(en[key] ~= nil).toBe(true)
		end
	end)
end)

describe("quest palette (UiPalette.mark)", function()
	it("has one colour per kind and state, gold shared by the story, the map and the marks", function()
		local mark = UiPalette.mark :: { [string]: string }
		for _, key in { "story", "side", "repeat", "ready", "primary" } do
			expect(type(mark[key])).toBe("string")
		end
		expect(mark.story).toBe(mark.available)
		expect(mark.story).toBe(mark.turnIn)
		expect(UiPalette.map.quest).toBe(mark.story)
		expect(UiPalette.map.catQuest).toBe(mark.story)
		expect(mark.primary).toBe(mark.side)
		-- the kinds differ from each other, and the blue of repeatable quests from the party's blue
		expect(mark.story ~= mark.side and mark.side ~= mark["repeat"] and mark["repeat"] ~= mark.ready).toBe(true)
		expect(mark["repeat"] ~= UiPalette.map.party).toBe(true)
	end)
end)
