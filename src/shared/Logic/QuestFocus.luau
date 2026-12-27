--!strict
-- Q-fundament (docs/zespol/questy/R01/SPOJNE.md §4): which quest the world guide leads to and which the HUD lists.
--   Lead   ("Prowadź") always exactly ONE quest: the target of the arrow, the diamond, the path and the phone's "Now"
--          pill. Default (and fallback when the led quest ends): the story.
--   The tracker lists EVERY quest under way (owner's tester 2026-12-27; "Śledź", which picked up to three, is gone:
--   a quest taken after another one pushed that one out of the tracker), but those the player took off it in the
--   journal (owner 2026-12-27: `hidden`; the quest itself goes on). Leading a hidden quest puts it back.
-- A quest is named by a key: "main" (the story, whichever quest of it is active), "side:<id>" (any quest taken at an
-- NPC, Data/Quests.npcQuest), "contract:<id>" (a hunting contract, "contract_<level>") or "contract" (the first
-- active hunting contract, the S99 focus without an id).
-- Saved in character.quests.focus = { lead = key?, hidden = { key }? } (nil = the story, nothing hidden; an old save's
-- `follow` list is ignored and goes with the next change). In `hidden` a story quest is "main:<id>", so the next one
-- shows again; a side quest or contract taken again shows too (`forget`). The key of a quest that ended stays in the save until the next change and is skipped when read
-- (`lead`). Pure (Lune).

local Contracts = require("./Contracts")
local Quests = require("../Data/Quests")
local SideQuests = require("./SideQuests")

local QuestFocus = {}

QuestFocus.MAIN = "main"
QuestFocus.CONTRACT = "contract"
-- A key longer than this is never a quest (the remote's string argument).
local KEY_MAX = 80

export type Kind = "main" | "side" | "contract"
export type Ref = { kind: Kind, id: string? }
export type Saved = { lead: string?, hidden: { string } }

-- The client's legacy focus (UI/QuestTrack.Focus, S27/S99): nil = the story.
export type Legacy = { kind: "side" | "contract", id: string? }?

-- The key of a quest reference (nil = the story).
function QuestFocus.key(ref: Ref?): string
	if ref == nil or ref.kind == "main" then
		return QuestFocus.MAIN
	end
	if ref.id == nil or ref.id == "" then
		return if ref.kind == "contract" then QuestFocus.CONTRACT else QuestFocus.MAIN
	end
	return `{ref.kind}:{ref.id}`
end

-- The reference of a key, nil when it names no known quest (an unknown side quest or contract id, junk).
function QuestFocus.parse(key: any): Ref?
	if type(key) ~= "string" or #key == 0 or #key > KEY_MAX then
		return nil
	end
	if key == QuestFocus.MAIN then
		return { kind = "main" }
	end
	if key == QuestFocus.CONTRACT then
		return { kind = "contract" }
	end
	local kind, id = string.match(key, "^(%a+):(.+)$")
	if kind == "side" and id and Quests.npcQuest(id) ~= nil then
		return { kind = "side", id = id }
	end
	if kind == "contract" and id and Quests.Contracts.get(id) ~= nil then
		return { kind = "contract", id = id }
	end
	return nil
end

-- The key of the client's legacy focus.
function QuestFocus.fromLegacy(focus: Legacy): string
	if focus == nil then
		return QuestFocus.MAIN
	end
	return QuestFocus.key({ kind = focus.kind, id = focus.id })
end

-- The client's legacy focus of a key (nil = the story, also for an unknown key).
function QuestFocus.toLegacy(key: string?): Legacy
	local ref = QuestFocus.parse(key)
	if ref == nil or ref.kind == "main" then
		return nil
	end
	return { kind = ref.kind :: any, id = ref.id }
end

-- The key a quest is hidden under: the story's by its quest ("main:<id>"); nil when it is not under way.
function QuestFocus.hiddenKey(key: string, quests: any): string?
	if key == QuestFocus.CONTRACT or not QuestFocus.isActive(key, quests) then
		return nil
	end
	return if key == QuestFocus.MAIN then `main:{quests.main.id}` else key
end

-- The saved choice, cleaned: a missing or broken save reads as the default (the story led, nothing hidden).
function QuestFocus.read(raw: any): Saved
	local lead = if type(raw) == "table" then raw.lead else nil
	local hidden: { string } = {}
	local list = if type(raw) == "table" then raw.hidden else nil
	if type(list) == "table" then
		for _, key in list do
			if type(key) == "string" and #key <= KEY_MAX and table.find(hidden, key) == nil then
				table.insert(hidden, key)
			end
		end
	end
	if QuestFocus.parse(lead) == nil or lead == QuestFocus.MAIN then
		lead = nil
	end
	return { lead = lead, hidden = hidden }
end

-- The save form of a choice (nil = the default, nothing to keep).
function QuestFocus.write(saved: Saved): { lead: string?, hidden: { string }? }?
	if saved.lead == nil and #saved.hidden == 0 then
		return nil
	end
	return { lead = saved.lead, hidden = if #saved.hidden > 0 then saved.hidden else nil }
end

-- Whether the quest of a key is under way for character.quests `quests` (the story: a story quest accepted).
function QuestFocus.isActive(key: string, quests: any): boolean
	local ref = QuestFocus.parse(key)
	if ref == nil then
		return false
	end
	if ref.kind == "main" then
		return type(quests) == "table" and type(quests.main) == "table"
	elseif ref.kind == "side" then
		return SideQuests.isActive(quests, ref.id :: string)
	end
	local state = Contracts.stateOf(quests)
	if ref.id == nil then
		return #state.active > 0
	end
	local contract = Quests.Contracts.get(ref.id :: string)
	return contract ~= nil and Contracts.activeEntry(state, contract.level) ~= nil
end

-- The led quest: the saved one while it is active, else the story.
function QuestFocus.lead(saved: Saved, quests: any): string
	local key = saved.lead
	if key and QuestFocus.isActive(key, quests) then
		return key
	end
	return QuestFocus.MAIN
end

-- Leads to the quest of `key` ("main" = back to the story). (ok, errorKey?, new saved choice); the input is not
-- changed. A quest that is not under way cannot be led.
function QuestFocus.setLead(saved: Saved, key: string, quests: any): (boolean, string?, Saved)
	if QuestFocus.parse(key) == nil then
		return false, "quest.focus.unknown", saved
	end
	if key ~= QuestFocus.MAIN and not QuestFocus.isActive(key, quests) then
		return false, "quest.focus.inactive", saved
	end
	local _, _, shown = QuestFocus.setHidden(saved, key, false, quests)
	return true, nil, { lead = if key == QuestFocus.MAIN then nil else key, hidden = shown.hidden }
end

-- Whether the player took the quest of `key` off the tracker.
function QuestFocus.isHidden(saved: Saved, key: string, quests: any): boolean
	local own = QuestFocus.hiddenKey(key, quests)
	return own ~= nil and table.find(saved.hidden, own) ~= nil
end

-- Takes a quest under way off the tracker (`hide`) or puts it back. (ok, errorKey?, new saved choice); the input is not
-- changed. Hiding the led quest leads back to the story. Keys of quests that ended go.
function QuestFocus.setHidden(saved: Saved, key: string, hide: boolean, quests: any): (boolean, string?, Saved)
	if QuestFocus.parse(key) == nil then
		return false, "quest.focus.unknown", saved
	end
	local own = QuestFocus.hiddenKey(key, quests)
	if own == nil then
		return false, "quest.focus.inactive", saved
	end
	local story = QuestFocus.hiddenKey(QuestFocus.MAIN, quests)
	local hidden: { string } = {}
	for _, old in saved.hidden do
		if old ~= own and (old == story or (QuestFocus.parse(old) ~= nil and QuestFocus.isActive(old, quests))) then
			table.insert(hidden, old)
		end
	end
	if hide then
		table.insert(hidden, own)
	end
	return true, nil, { lead = if hide and saved.lead == key then nil else saved.lead, hidden = hidden }
end

-- The saved choice without the hidden mark of `key` (that quest is being taken anew), nil when it has none.
function QuestFocus.forget(saved: Saved, key: string): Saved?
	local at = table.find(saved.hidden, key)
	if at == nil then
		return nil
	end
	local hidden = table.clone(saved.hidden)
	table.remove(hidden, at)
	return { lead = saved.lead, hidden = hidden }
end

-- The quests the tracker shows: every one under way that is not hidden (`saved`; nil = none is). The story first (while a story quest is accepted), the led quest
-- (`lead`, a key; nil = the story), then the side quests and the hunting contracts, each from the highest level down
-- (owner 2026-12-10).
function QuestFocus.tracker(lead: string?, quests: any, saved: Saved?): { string }
	local out: { string } = {}
	local function add(key: string)
		if table.find(out, key) == nil and not (saved and QuestFocus.isHidden(saved, key, quests)) then
			table.insert(out, key)
		end
	end
	if QuestFocus.isActive(QuestFocus.MAIN, quests) then
		add(QuestFocus.MAIN)
	end
	if lead and lead ~= QuestFocus.MAIN and lead ~= QuestFocus.CONTRACT and QuestFocus.isActive(lead, quests) then
		add(lead)
	end
	local function addAll(list: { { key: string, level: number } })
		table.sort(list, function(a, b)
			if a.level ~= b.level then
				return a.level > b.level
			end
			return a.key < b.key
		end)
		for _, item in list do
			add(item.key)
		end
	end
	local sides: { { key: string, level: number } } = {}
	for id, entry in SideQuests.activeOf(quests) do
		local quest = Quests.npcQuest(id)
		if quest and type(entry) == "table" then
			table.insert(sides, { key = QuestFocus.key({ kind = "side", id = id }), level = quest.level })
		end
	end
	addAll(sides)
	local contracts: { { key: string, level: number } } = {}
	for _, taken in Contracts.activeList(Contracts.stateOf(quests)) do
		table.insert(contracts, {
			key = QuestFocus.key({ kind = "contract", id = taken.contract.id }),
			level = taken.contract.level,
		})
	end
	addAll(contracts)
	return out
end

return QuestFocus
