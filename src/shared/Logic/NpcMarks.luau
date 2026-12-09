--!strict
-- Quest marks over NPCs (S25, DESIGN §20): "available" (gold !) a quest to take, "turnIn" (?) a quest ready to hand
-- in, "active" (grey ?) a quest in progress that ends at this NPC. S27: side quests too (Logic/SideQuests); an NPC
-- with several shows the most important mark (turnIn > available > availableLow > active). S98 (docs/DESIGN-15.md
-- §3.1): four marks: "availableLow" (grey !) an offer more than Config.Quest.greyGap levels under the character;
-- every quest taken at an NPC (Data/Quests.npcList: side arcs and the boss quests of the scouts). One rule for the
-- plates over the NPCs in the world, the world map and the minimap. The quest board shows "turnIn" when a daily,
-- weekly or boss contract is done and not collected, "active" while some are still open. S99: the hunting contract
-- marks the board and the scout of its region (gold / grey ! to take, ? to hand in, grey ? in progress; S134k: and the
-- Huntmaster, for every active and every eligible contract). S104: an NPC
-- hidden from the character (Logic/NpcVisibility, NpcDef.showFrom) has no mark. Pure (Lune).

local Config = require("../Config")
local Contracts = require("./Contracts")
local NpcVisibility = require("./NpcVisibility")
local QuestLogic = require("./QuestLogic")
local QuestTalk = require("./QuestTalk")
local Quests = require("../Data/Quests")
local SideQuests = require("./SideQuests")

export type Mark = "available" | "availableLow" | "turnIn" | "active"

local NpcMarks = {}

NpcMarks.BOARD = "questboard"

-- Marks of every NPC for the character's quest state (`character.quests`) and level.
-- `class` (optional) finds the class vendor of a "talk to your class vendor" step.
function NpcMarks.all(quests: any, level: number, class: string?): { [string]: Mark }
	local marks: { [string]: Mark } = {}
	if type(quests) ~= "table" then
		return marks
	end
	local main = quests.main
	if type(main) == "table" then
		local quest = Quests.Main.get(main.id)
		if quest then
			marks[quest.turnIn] = if QuestLogic.isComplete(main.progress or {}, quest.objectives)
				then "turnIn"
				else "active"
		end
	else
		local nextQuest, ready = QuestLogic.nextMain(tonumber(quests.mainDone) or 0, level)
		if nextQuest and ready then
			marks[nextQuest.giver] = if NpcMarks.isLow(nextQuest.level, level) then "availableLow" else "available"
		end
	end
	-- S27: side quests
	local function put(npcId: string, mark: Mark)
		if NpcMarks.priority(mark) > NpcMarks.priority(marks[npcId]) then
			marks[npcId] = mark
		end
	end
	for id, entry in SideQuests.activeOf(quests) do
		local quest = Quests.npcQuest(id)
		if quest and type(entry) == "table" then
			put(quest.turnIn, if SideQuests.isComplete(entry, quest) then "turnIn" else "active")
		end
	end
	-- S98: put() keeps the higher mark, so a grey offer gives way to a gold one
	for _, quest in Quests.npcList do
		if marks[quest.giver] ~= "turnIn" and SideQuests.canAccept(quests, level, quest) then
			put(quest.giver, if NpcMarks.isLow(quest.level, level) then "availableLow" else "available")
		end
	end
	do
		local ready, open = false, false
		local daily = quests.daily
		if type(daily) == "table" and type(daily.list) == "table" then
			for _, entry in daily.list do
				if type(entry) == "table" and not entry.claimed and type(entry.objective) == "table" then
					if (tonumber(entry.progress) or 0) >= (tonumber(entry.objective.n) or 1) then
						ready = true
					else
						open = true
					end
				end
			end
		end
		-- S98: weekly contracts and the boss contract
		local weeklyReady, weeklyOpen = QuestLogic.weeklyOpen(quests.weekly)
		ready = ready or weeklyReady > 0
		open = open or weeklyOpen > 0
		if ready then
			put(NpcMarks.BOARD, "turnIn")
		elseif open then
			put(NpcMarks.BOARD, "active")
		end
	end
	-- S99: the hunting contracts at the board and at the scout of their region; S134k: also the Huntmaster, several at
	-- once: ? at the givers of a finished one, ! at the givers of one to take (gold while any of them is not low), grey
	-- ? at the givers of one in progress (put() keeps the highest)
	local state = Contracts.stateOf(quests)
	for _, taken in Contracts.activeList(state) do
		local mark: Mark = if Contracts.isTakenComplete(taken) then "turnIn" else "active"
		for _, npcId in Contracts.giversOf(taken.contract) do
			put(npcId, mark)
		end
	end
	for _, contract in Contracts.eligible(state, level) do
		local mark: Mark = if NpcMarks.isLow(contract.level, level) then "availableLow" else "available"
		for _, npcId in Contracts.giversOf(contract) do
			put(npcId, mark)
		end
	end
	-- Owner 2026-12-09 (Logic/QuestTalk): an NPC with an open talk step waits for the player's answer (gold ?)
	for _, step in QuestTalk.open(quests, class) do
		put(step.npc, "turnIn")
	end
	-- S104: no mark over an NPC the character does not see yet
	for npcId in NpcVisibility.hiddenIds(quests) do
		marks[npcId] = nil
	end
	return marks
end

-- Mark of one NPC (nil = nothing to do there).
function NpcMarks.of(npcId: string, quests: any, level: number, class: string?): Mark?
	return NpcMarks.all(quests, level, class)[npcId]
end

-- Map priority of a mark (S25: overlapping map icons keep the most important one).
function NpcMarks.priority(mark: Mark?): number
	return if mark == "turnIn"
		then 4
		elseif mark == "available" then 3
		elseif mark == "availableLow" then 2
		elseif mark == "active" then 1
		else 0
end

-- S98: an offer of `questLevel` is "low" (grey !) for a character of `level` more than greyGap levels above it.
function NpcMarks.isLow(questLevel: number, level: number): boolean
	return questLevel < level - Config.Quest.greyGap
end

return NpcMarks
