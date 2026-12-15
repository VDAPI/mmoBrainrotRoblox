--!strict
-- Quest talk steps (owner 2026-12-09: "powinienem klikać konkretne opcje dialogowe, żeby misje się robiły, a nie tylko
-- kliknąć NPC i tyle"). A `talk` / `deliver` objective of an active story or side quest no longer counts when the
-- NPC's window opens: the conversation shows the step and the player says something (remote QuestTalk(npcId,
-- questId), the server asks `find` again). Pure (Lune tests). Saved progress is unchanged: a step already counted
-- stays counted.
-- Q-dialogi (audit questy/R01 dialogi.md, SPOJNE §11): no guessing any more. A step is one line of the player
-- ("» Say: <ask>"), one click; where the step has a line of its own in another tone (`wrong<i>`, the old wrong
-- answer), the player picks the tone, and both count: only the NPC's reply differs. The fillers anyone could say
-- (quest.talk.off1-6) are gone.
--
-- A step is offered only once every objective before it in the quest is done (the sergeant before the escort, the
-- escort before Anzelm), the first open step of a quest at this NPC.
--
-- Texts (PL and EN, tests/questtalk.spec):
--   quest.<id>.ask<i>           the player's line for objective i (default: quest.talk.ask / quest.talk.askDeliver)
--   quest.<id>.wrong<i>         the same in another tone (optional), the NPC's reply to it quest.<id>.wrong<i>.reply
--   quest.talk.open<n>          what the NPC says when the exchange starts
--   the objective's `line`      what the NPC says once the step counts (default quest.talk.ok / quest.talk.okDeliver)

local Locale = require("../Util/Locale")
local QuestLogic = require("./QuestLogic")
local Quests = require("../Data/Quests")
local SideQuests = require("./SideQuests")

export type Kind = "main" | "side"
export type Step = {
	kind: Kind,
	quest: string,
	index: number,
	objective: Quests.Objective,
}
export type Option = {
	id: string, -- "say" (the plain line) or "tone" (the same in another tone)
	key: string,
	args: { [string]: any }?,
	reply: string?, -- the NPC's first answer to this tone (locale key), before the objective's line
}

local QuestTalk = {}

QuestTalk.OPENS = 3 -- quest.talk.open1..3
QuestTalk.MAX_OPTIONS = 2 -- the plain line and, where the step has one, another tone

local function has(key: string): boolean
	return Locale.has(key, "pl")
end

-- The NPC an objective points at for this class (a deliver without its own NPC: the quest's turn-in NPC).
local function targetOf(objective: Quests.Objective, quest: any, class: string?): string?
	if objective.type == "talk" then
		return QuestLogic.npcFor(objective.npc, class)
	elseif objective.type == "deliver" then
		return QuestLogic.npcFor(objective.npc, class) or quest.turnIn
	end
	return nil
end

-- The first open objective of a quest when it is a talk / deliver step: its index and NPC, else nil.
function QuestTalk.firstStep(quest: any, progress: { number }, class: string?): (number?, string?)
	for i, objective in quest.objectives do
		if (progress[i] or 0) < objective.n then
			if objective.type == "talk" or objective.type == "deliver" then
				local npc = targetOf(objective, quest, class)
				if npc then
					return i, npc
				end
			end
			return nil, nil -- an earlier objective is still open
		end
	end
	return nil, nil
end

-- The open talk step of a quest at `npcId` (its objective index), or nil.
function QuestTalk.stepOf(quest: any, progress: { number }, class: string?, npcId: string): number?
	local index, npc = QuestTalk.firstStep(quest, progress, class)
	return if npc == npcId then index else nil
end

-- Every open talk step of the character (any NPC): the story first, then side quests by id. `npc` = where.
function QuestTalk.open(quests: any, class: string?): { Step & { npc: string } }
	local out: { Step & { npc: string } } = {}
	local story, entry = SideQuests.mainEntry(quests)
	if story and entry then
		local index, npc = QuestTalk.firstStep(story, entry.progress, class)
		if index and npc then
			table.insert(out, {
				kind = "main" :: Kind,
				quest = story.id,
				index = index,
				objective = story.objectives[index],
				npc = npc,
			})
		end
	end
	local active = SideQuests.activeOf(quests)
	local ids: { string } = {}
	for id, e in active do
		if type(e) == "table" then
			table.insert(ids, id)
		end
	end
	table.sort(ids)
	for _, id in ids do
		local quest = Quests.npcQuest(id)
		local e = active[id]
		local progress: { number } = if type(e.progress) == "table" then e.progress else {}
		if quest then
			local index, npc = QuestTalk.firstStep(quest, progress, class)
			if index and npc then
				table.insert(out, {
					kind = "side" :: Kind,
					quest = id,
					index = index,
					objective = quest.objectives[index],
					npc = npc,
				})
			end
		end
	end
	return out
end

-- Talk steps the character can do at this NPC now.
function QuestTalk.pending(quests: any, class: string?, npcId: string): { Step }
	local out: { Step } = {}
	for _, step in QuestTalk.open(quests, class) do
		if step.npc == npcId then
			table.insert(out, { kind = step.kind, quest = step.quest, index = step.index, objective = step.objective })
		end
	end
	return out
end

-- The step of `questId` at this NPC now, or nil (the server checks the remote with it).
function QuestTalk.find(quests: any, class: string?, npcId: string, questId: string): Step?
	for _, step in QuestTalk.pending(quests, class, npcId) do
		if step.quest == questId then
			return step
		end
	end
	return nil
end

local function hash(text: string): number
	local h = 7
	for i = 1, #text do
		h = (h * 31 + string.byte(text, i)) % 1000003
	end
	return h
end

-- The player's plain line: its key and arguments.
function QuestTalk.sayOf(step: Step): (string, { [string]: any }?)
	local own = `quest.{step.quest}.ask{step.index}`
	if has(own) then
		return own, nil
	end
	if step.objective.type == "deliver" and step.objective.item then
		return "quest.talk.askDeliver", { item = `@quest.item.{step.objective.item}` }
	end
	return "quest.talk.ask", { quest = `@quest.{step.quest}.title` }
end

-- What the player may say (1 or 2 lines, every one counts the step), in a fixed order for the step: the plain line,
-- and the other tone where the step has one (first or second by the step, the same on every visit).
function QuestTalk.options(step: Step): { Option }
	local key, args = QuestTalk.sayOf(step)
	local list: { Option } = { { id = "say", key = key, args = args } }
	local tone = `quest.{step.quest}.wrong{step.index}`
	if has(tone) then
		local option: Option = { id = "tone", key = tone, reply = `{tone}.reply` }
		if hash(`{step.quest}:{step.index}`) % 2 == 0 then
			table.insert(list, option)
		else
			table.insert(list, 1, option)
		end
	end
	return list
end

-- Whether the step lets the player pick a tone (2 lines) rather than say its one line.
function QuestTalk.hasTone(step: Step): boolean
	return #QuestTalk.options(step) > 1
end

-- What the NPC says when the exchange starts.
function QuestTalk.openOf(step: Step): string
	return `quest.talk.open{hash(step.quest) % QuestTalk.OPENS + 1}`
end

-- What the NPC says once the step counts: the objective's own line, else a short word.
function QuestTalk.doneOf(step: Step): string
	if step.objective.line then
		return step.objective.line
	end
	return if step.objective.type == "deliver" then "quest.talk.okDeliver" else "quest.talk.ok"
end

-- What the NPC answers to option `optionId`, in order: the tone's own reply (if any), then the step's line.
function QuestTalk.replyOf(step: Step, optionId: string?): { string }
	local out: { string } = {}
	for _, option in QuestTalk.options(step) do
		if option.id == optionId and option.reply then
			table.insert(out, option.reply)
		end
	end
	table.insert(out, QuestTalk.doneOf(step))
	return out
end

-- Every talk / deliver objective of the game as a step (tests and the wiki dump).
function QuestTalk.all(): { Step }
	local out: { Step } = {}
	local function add(kind: Kind, quest: any)
		for i, objective in quest.objectives do
			if objective.type == "talk" or objective.type == "deliver" then
				table.insert(out, { kind = kind, quest = quest.id, index = i, objective = objective })
			end
		end
	end
	for _, quest in Quests.Main.list do
		add("main", quest)
	end
	for _, quest in Quests.npcList do
		add("side", quest)
	end
	return out
end

return QuestTalk
