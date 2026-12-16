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

-- One quest mark source at one NPC before folding (an NPC can have several): `low` = an offer more than greyGap levels
-- under the character (the grey "!"), `kind` = which family the quest belongs to (R01 znaczniki: the shape).
export type Kind = "story" | "side" | "repeat"
type Source = { npc: string, mark: Mark, kind: Kind }

-- Every mark source of the character in the S25-S134k order (the story, side quests, side offers, the board, the
-- hunting contracts, the talk steps), hidden NPCs left out. `all` and `allKinds` fold it two ways.
local function collect(quests: any, level: number, class: string?): { Source }
	local out: { Source } = {}
	if type(quests) ~= "table" then
		return out
	end
	local function add(npcId: string, mark: Mark, kind: Kind)
		table.insert(out, { npc = npcId, mark = mark, kind = kind })
	end
	local main = quests.main
	if type(main) == "table" then
		local quest = Quests.Main.get(main.id)
		if quest then
			add(
				quest.turnIn,
				if QuestLogic.isComplete(main.progress or {}, quest.objectives) then "turnIn" else "active",
				"story"
			)
		end
	else
		local nextQuest, ready = QuestLogic.nextMain(tonumber(quests.mainDone) or 0, level)
		if nextQuest and ready then
			add(
				nextQuest.giver,
				if NpcMarks.isLow(nextQuest.level, level) then "availableLow" else "available",
				"story"
			)
		end
	end
	-- S27: side quests
	for id, entry in SideQuests.activeOf(quests) do
		local quest = Quests.npcQuest(id)
		if quest and type(entry) == "table" then
			add(quest.turnIn, if SideQuests.isComplete(entry, quest) then "turnIn" else "active", "side")
		end
	end
	-- S98: every offer at an NPC (the fold keeps the highest, so a grey offer gives way to a gold one)
	for _, quest in Quests.npcList do
		if SideQuests.canAccept(quests, level, quest) then
			add(quest.giver, if NpcMarks.isLow(quest.level, level) then "availableLow" else "available", "side")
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
			add(NpcMarks.BOARD, "turnIn", "repeat")
		elseif open then
			add(NpcMarks.BOARD, "active", "repeat")
		end
	end
	-- S99: the hunting contracts at the board and at the scout of their region; S134k: also the Huntmaster, several at
	-- once: ? at the givers of a finished one, ! at the givers of one to take (gold while any of them is not low), grey
	-- ? at the givers of one in progress (the fold keeps the highest)
	local state = Contracts.stateOf(quests)
	for _, taken in Contracts.activeList(state) do
		local mark: Mark = if Contracts.isTakenComplete(taken) then "turnIn" else "active"
		for _, npcId in Contracts.giversOf(taken.contract) do
			add(npcId, mark, "repeat")
		end
	end
	for _, contract in Contracts.eligible(state, level) do
		local mark: Mark = if NpcMarks.isLow(contract.level, level) then "availableLow" else "available"
		for _, npcId in Contracts.giversOf(contract) do
			add(npcId, mark, "repeat")
		end
	end
	-- Owner 2026-12-09 (Logic/QuestTalk): an NPC with an open talk step waits for the player's answer (?)
	for _, step in QuestTalk.open(quests, class) do
		add(step.npc, "turnIn", if step.kind == "main" then "story" else "side")
	end
	-- S104: no mark over an NPC the character does not see yet
	local hidden = NpcVisibility.hiddenIds(quests)
	local kept: { Source } = {}
	for _, source in out do
		if not hidden[source.npc] then
			table.insert(kept, source)
		end
	end
	return kept
end

-- Marks of every NPC for the character's quest state (`character.quests`) and level.
-- `class` (optional) finds the class vendor of a "talk to your class vendor" step.
function NpcMarks.all(quests: any, level: number, class: string?): { [string]: Mark }
	local marks: { [string]: Mark } = {}
	for _, source in collect(quests, level, class) do
		if NpcMarks.priority(source.mark) > NpcMarks.priority(marks[source.npc]) then
			marks[source.npc] = source.mark
		end
	end
	return marks
end

-- R01 znaczniki (owner: shape = kind, colour = state): the one mark of an NPC with the family of the quest behind it
-- and how many other quests wait there (`more`: offers and hand-ins besides the shown one, the "+2" badge).
export type Entry = { mark: Mark, kind: Kind, more: number }

-- Order of the shown mark at one NPC: "?" of the story > "?" of the rest > "!" story > "!" side > "!" repeatable >
-- grey "!" > in progress. The story never greys out (its offer is always the gold shield).
function NpcMarks.rank(mark: Mark?, kind: Kind?): number
	if mark == nil then
		return 0
	end
	local k = if kind == "story" then 3 elseif kind == "side" then 2 else 1
	if mark == "turnIn" then
		return if k == 3 then 90 else 80 + k
	elseif mark == "available" then
		return 50 + k * 3
	elseif mark == "availableLow" then
		return 30 + k
	end
	return 10 + k
end

-- Every marked NPC with its shown mark, kind and the count of the others (R01 znaczniki; `all` keeps the S25 marks).
function NpcMarks.allKinds(quests: any, level: number, class: string?): { [string]: Entry }
	local out: { [string]: Entry } = {}
	local counts: { [string]: number } = {}
	for _, source in collect(quests, level, class) do
		local mark: Mark = if source.kind == "story" and source.mark == "availableLow" then "available" else source.mark
		if mark ~= "active" then
			counts[source.npc] = (counts[source.npc] or 0) + 1
		end
		local current = out[source.npc]
		if not current or NpcMarks.rank(mark, source.kind) > NpcMarks.rank(current.mark, current.kind) then
			out[source.npc] = { mark = mark, kind = source.kind, more = 0 }
		end
	end
	for npcId, entry in out do
		local n = counts[npcId] or 0
		entry.more = if entry.mark == "active" then n else math.max(0, n - 1)
	end
	return out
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
