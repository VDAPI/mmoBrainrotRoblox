--!strict
-- Quest talk steps (owner 2026-12-09: "powinienem klikać konkretne opcje dialogowe, żeby misje się robiły, a nie tylko
-- kliknąć NPC i tyle"). A `talk` / `deliver` objective of an active story or side quest no longer counts when the
-- NPC's window opens: the NPC's window lists it as a row, the row opens a short exchange with 3 answers of the player,
-- and only the right one counts the step (remote QuestTalk(npcId, questId), the server asks `find` again). Pure (Lune
-- tests). Saved progress is unchanged: a step already counted stays counted.
--
-- A step is offered only once every objective before it in the quest is done (the sergeant before the escort, the
-- escort before Anzelm), the first open step of a quest at this NPC.
--
-- Texts (PL and EN, tests/questtalk.spec):
--   quest.<id>.ask<i>           the right answer for objective i (default: quest.talk.ask / quest.talk.askDeliver)
--   quest.<id>.wrong<i>         a wrong answer that belongs to the story (optional), its reply quest.<id>.wrong<i>.reply
--   quest.talk.off<n>           wrong answers anyone could give (fill up to 3 answers), replies quest.talk.offReply<n>
--   quest.talk.open<n>          what the NPC says when the exchange starts
--   the objective's `line`      what the NPC says after the right answer (default quest.talk.ok / quest.talk.okDeliver)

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
	id: string, -- "right", "wrong" or "off<n>"
	key: string,
	args: { [string]: any }?,
	right: boolean,
	reply: string?, -- the NPC's answer to a wrong option (locale key)
}

local QuestTalk = {}

QuestTalk.OFF = 6 -- quest.talk.off1..6
QuestTalk.OFF_REPLIES = 3 -- quest.talk.offReply1..3
QuestTalk.OPENS = 3 -- quest.talk.open1..3
QuestTalk.OPTIONS = 3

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

-- The right answer's key and arguments.
function QuestTalk.rightOf(step: Step): (string, { [string]: any }?)
	local own = `quest.{step.quest}.ask{step.index}`
	if has(own) then
		return own, nil
	end
	if step.objective.type == "deliver" and step.objective.item then
		return "quest.talk.askDeliver", { item = `@quest.item.{step.objective.item}` }
	end
	return "quest.talk.ask", { quest = `@quest.{step.quest}.title` }
end

-- The 3 answers of a step, in a fixed order for the step (the same on every visit, the right one not always first).
function QuestTalk.options(step: Step): { Option }
	local seed = hash(`{step.quest}:{step.index}`)
	local rightKey, rightArgs = QuestTalk.rightOf(step)
	local list: { Option } = { { id = "right", key = rightKey, args = rightArgs, right = true } }
	local wrong = `quest.{step.quest}.wrong{step.index}`
	if has(wrong) then
		table.insert(list, { id = "wrong", key = wrong, right = false, reply = `{wrong}.reply` })
	end
	local n = 0
	while #list < QuestTalk.OPTIONS do
		local off = (seed + n * 2) % QuestTalk.OFF + 1
		n += 1
		table.insert(list, {
			id = `off{off}`,
			key = `quest.talk.off{off}`,
			right = false,
			reply = `quest.talk.offReply{(seed + off) % QuestTalk.OFF_REPLIES + 1}`,
		})
	end
	-- the right answer goes to slot 1..3 by the seed
	local slot = seed % QuestTalk.OPTIONS + 1
	if slot ~= 1 then
		list[1], list[slot] = list[slot], list[1]
	end
	return list
end

-- What the NPC says when the exchange starts.
function QuestTalk.openOf(step: Step): string
	return `quest.talk.open{hash(step.quest) % QuestTalk.OPENS + 1}`
end

-- What the NPC says after the right answer: the objective's own line, else a short word.
function QuestTalk.doneOf(step: Step): string
	if step.objective.line then
		return step.objective.line
	end
	return if step.objective.type == "deliver" then "quest.talk.okDeliver" else "quest.talk.ok"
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
