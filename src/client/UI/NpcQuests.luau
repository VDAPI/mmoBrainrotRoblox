--!strict
-- What an NPC has for the local character (S27): one list for the NPC dialog and the world map card. Rows in the
-- order of DESIGN §20: to hand in (?), new (!), in progress (…), later (level too low or an earlier quest
-- missing; the conversation folds them under "Later", owner 2026-12-27). Story and side quests alike
-- (S98: the scouts' boss quests too, with their category). S99: the hunting contract at the board and the scout of its
-- region (kind "contract", id = contract_<level>). S134k: at most one contract row per mode at a giver (the board, the
-- Huntmaster, the region's scout) for every contract it takes back ("turnIn"), gives ("offer") or has running ("active"),
-- `count` = how many; the row opens the board window or the journal's hunting tab.
-- Q-dialogi (audit questy/R01 dialogi.md): one "Rozmowa" window shows a quest (UI/Screens/NpcDialog with the pane
-- UI/Screens/QuestDialog). `Request` is the matter asked from outside (QuestController.OpenQuest: a row of this list);
-- `Hooks` are what QuestController does after the conversation's accept / hand-in (the arrow to a new side quest, the
-- reopen after a cutscene closed every window).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local QuestLogic = require(ReplicatedStorage.Shared.Logic.QuestLogic)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local SideQuests = require(ReplicatedStorage.Shared.Logic.SideQuests)

export type Mode = "turnIn" | "offer" | "active" | "later"
-- S98: `kind` is the machinery ("side" = every quest taken at an NPC, boss quests too), `category` the journal tab
-- (Data/Quests.categoryOf).
export type Kind = "main" | "side" | "contract"
export type Row = { kind: Kind, id: string, mode: Mode, level: number, category: Quests.Category, count: number? }

local NpcQuests = {}

local scope = Fusion.scoped(Fusion)

-- The quest row the conversation should show (and at which NPC); the conversation takes it and clears it.
NpcQuests.Request = scope:Value(nil :: { npc: string, row: Row }?)

-- The conversation shows the reward of a hand-in (until "Next"): a story scene waits for it (CutsceneController).
NpcQuests.Rewarding = scope:Value(false)
-- The conversation window is open (NpcDialog): a level-up card waits for it to close (UI/LevelUpCard).
NpcQuests.Talking = scope:Value(false)

-- Set by QuestController.Init: `accepted(row)` after a successful accept, `acted(npcId, handedIn)` after an accept or
-- hand-in (it reopens the conversation once a cutscene that closed it has played).
NpcQuests.Hooks = {
	accepted = nil :: ((row: Row) -> ())?,
	acted = nil :: ((npcId: string, handedIn: boolean) -> ())?,
}

-- The hand-in of `questId` pays in the open conversation: its reward card (NpcDialog.onDone) says the EXP and the gold, so
-- the line over the skill bar stays out (2026-12-30). The event comes before the hand-in's answer, hence not `Rewarding`.
-- A chapter's end has no reward in the window (ChapterCardController).
function NpcQuests.paysInWindow(questId: any): boolean
	return type(questId) == "string" and Fusion.peek(NpcQuests.Talking) and not Quests.Main.chapterEnd(questId)
end

local ORDER: { [Mode]: number } = { turnIn = 1, offer = 2, active = 3, later = 4 }
local KIND_ORDER: { [Kind]: number } = { main = 1, side = 2, contract = 3 }

local function row(kind: Kind, id: string, mode: Mode, level: number): Row
	return {
		kind = kind,
		id = id,
		mode = mode,
		level = level,
		category = Quests.categoryOf(id) or (if kind == "main" then "main" else "side"),
	}
end

-- Minimum level of a row's quest (for "from level N").
function NpcQuests.minLevel(row: Row): number
	if row.kind == "main" then
		local quest = Quests.Main.get(row.id)
		return if quest then quest.level - Quests.Main.LEVEL_SLACK else 1
	elseif row.kind == "contract" then
		return row.level -- S99: no slack
	end
	local quest = Quests.npcQuest(row.id)
	return if quest then SideQuests.minLevel(quest) else 1
end

function NpcQuests.rows(quests: any, level: number, npcId: string): { Row }
	local rows: { Row } = {}
	if type(quests) ~= "table" then
		return rows
	end
	-- Story
	local main = quests.main
	if type(main) == "table" then
		local quest = Quests.Main.get(main.id)
		if quest and quest.turnIn == npcId then
			local done = QuestLogic.isComplete(main.progress or {}, quest.objectives)
			table.insert(rows, row("main", quest.id, if done then "turnIn" else "active", quest.level))
		end
	else
		local nextQuest, ready = QuestLogic.nextMain(tonumber(quests.mainDone) or 0, level)
		if nextQuest and nextQuest.giver == npcId then
			table.insert(rows, row("main", nextQuest.id, if ready then "offer" else "later", nextQuest.level))
		end
	end
	-- Side quests
	local ready, open = SideQuests.atTurnIn(quests, npcId)
	for _, quest in ready do
		table.insert(rows, row("side", quest.id, "turnIn", quest.level))
	end
	for _, quest in SideQuests.available(quests, level, npcId) do
		table.insert(rows, row("side", quest.id, "offer", quest.level))
	end
	for _, quest in open do
		table.insert(rows, row("side", quest.id, "active", quest.level))
	end
	-- Active quests given here that end elsewhere: the giver still talks about them.
	for id, entry in SideQuests.activeOf(quests) do
		local quest = Quests.npcQuest(id)
		if quest and quest.giver == npcId and quest.turnIn ~= npcId and type(entry) == "table" then
			table.insert(rows, row("side", quest.id, "active", quest.level))
		end
	end
	for _, quest in SideQuests.future(quests, level, npcId) do
		table.insert(rows, row("side", quest.id, "later", quest.level))
	end
	-- S99: the hunting contract (only at its givers: the board and the scout of its region); S134k: one row per mode
	-- with the number of contracts (the Huntmaster too)
	local state = Contracts.stateOf(quests)
	local function contractRow(mode: Mode, list: { Quests.ContractQuest })
		if #list > 0 then
			local r = row("contract", list[1].id, mode, list[1].level)
			r.count = #list
			table.insert(rows, r)
		end
	end
	local readyContracts, running = {}, {}
	for _, taken in Contracts.activeList(state) do
		if Contracts.isGiver(npcId, taken.contract) then
			table.insert(if Contracts.isTakenComplete(taken) then readyContracts else running, taken.contract)
		end
	end
	contractRow("turnIn", readyContracts)
	contractRow("offer", Contracts.acceptable(state, level, npcId))
	contractRow("active", running)
	table.sort(rows, function(a, b)
		if ORDER[a.mode] ~= ORDER[b.mode] then
			return ORDER[a.mode] < ORDER[b.mode]
		end
		if a.mode == "later" then
			-- owner 2026-12-27: what comes later from the lowest level up, whatever its kind
			local la, lb = NpcQuests.minLevel(a), NpcQuests.minLevel(b)
			if la ~= lb then
				return la < lb
			end
			return a.id < b.id
		end
		if a.kind ~= b.kind then
			return KIND_ORDER[a.kind] < KIND_ORDER[b.kind]
		end
		return a.level < b.level
	end)
	return rows
end

return NpcQuests
