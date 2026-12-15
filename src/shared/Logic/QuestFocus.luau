--!strict
-- Q-fundament (docs/zespol/questy/R01/SPOJNE.md §4): which quests the HUD follows and which one the world guide leads
-- to. Two separate choices:
--   Lead   ("Prowadź") always exactly ONE quest: the target of the arrow, the diamond, the path and the phone's "Now"
--          pill. Default (and fallback when the led quest ends): the story.
--   Follow ("Śledź")  the story plus at most Config.Quest.followMax other quests in the tracker (followPhone on a
--          phone). The led quest always shows in the tracker, followed or not.
-- A quest is named by a key: "main" (the story, whichever quest of it is active), "side:<id>" (any quest taken at an
-- NPC, Data/Quests.npcQuest), "contract:<id>" (a hunting contract, "contract_<level>") or "contract" (the first
-- active hunting contract, the S99 focus without an id).
-- Saved in character.quests.focus = { lead = key?, follow = { key }? } (no migration: nil = the old default, the story
-- led and no other quest followed; `read` cleans anything else). Keys of quests that ended stay in the save until the
-- next change and are skipped when read (`lead`, `followed`). Pure (Lune).

local Config = require("../Config")
local Contracts = require("./Contracts")
local Quests = require("../Data/Quests")
local SideQuests = require("./SideQuests")

local QuestFocus = {}

QuestFocus.MAIN = "main"
QuestFocus.CONTRACT = "contract"
QuestFocus.FOLLOW_MAX = Config.Quest.followMax
QuestFocus.FOLLOW_PHONE = Config.Quest.followPhone
QuestFocus.ROWS_MAX = Config.Quest.trackerRows
-- A key longer than this is never a quest (the remote's string argument).
local KEY_MAX = 80

export type Kind = "main" | "side" | "contract"
export type Ref = { kind: Kind, id: string? }
export type Saved = { lead: string?, follow: { string } }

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

-- The saved choice, cleaned: a missing or broken save reads as the default (story led, nothing else followed);
-- unknown keys, "main", duplicates and keys past FOLLOW_MAX leave the follow list.
function QuestFocus.read(raw: any): Saved
	local out: Saved = { lead = nil, follow = {} }
	if type(raw) ~= "table" then
		return out
	end
	if QuestFocus.parse(raw.lead) ~= nil and raw.lead ~= QuestFocus.MAIN then
		out.lead = raw.lead
	end
	if type(raw.follow) == "table" then
		local seen: { [string]: boolean } = {}
		for _, key in raw.follow do
			if
				#out.follow < QuestFocus.FOLLOW_MAX
				and type(key) == "string"
				and key ~= QuestFocus.MAIN
				and not seen[key]
				and QuestFocus.parse(key) ~= nil
			then
				seen[key] = true
				table.insert(out.follow, key)
			end
		end
	end
	return out
end

-- The save form of a choice (nil = the default, nothing to keep).
function QuestFocus.write(saved: Saved): { lead: string?, follow: { string }? }?
	if saved.lead == nil and #saved.follow == 0 then
		return nil
	end
	return { lead = saved.lead, follow = if #saved.follow > 0 then table.clone(saved.follow) else nil }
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

-- The followed quests besides the story that are still active, in the order they were followed.
function QuestFocus.followed(saved: Saved, quests: any): { string }
	local out: { string } = {}
	for _, key in saved.follow do
		if QuestFocus.isActive(key, quests) then
			table.insert(out, key)
		end
	end
	return out
end

-- Whether the tracker follows a quest (the story always; the led one too).
function QuestFocus.isFollowed(saved: Saved, quests: any, key: string): boolean
	if key == QuestFocus.MAIN or QuestFocus.lead(saved, quests) == key then
		return true
	end
	return table.find(QuestFocus.followed(saved, quests), key) ~= nil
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
	return true, nil, { lead = if key == QuestFocus.MAIN then nil else key, follow = table.clone(saved.follow) }
end

-- Follows (on) or stops following (off) the quest of `key` in the tracker. The story is always followed (a no-op);
-- at most FOLLOW_MAX others: one more is refused ("quest.focus.full"). Keys of quests that ended are dropped from
-- the list on the way. (ok, errorKey?, new saved choice).
function QuestFocus.setFollow(saved: Saved, key: string, on: boolean, quests: any): (boolean, string?, Saved)
	if QuestFocus.parse(key) == nil then
		return false, "quest.focus.unknown", saved
	end
	if key == QuestFocus.MAIN then
		return true, nil, saved
	end
	local list = QuestFocus.followed(saved, quests)
	local at = table.find(list, key)
	if on then
		if at then
			return true, nil, { lead = saved.lead, follow = list }
		end
		if not QuestFocus.isActive(key, quests) then
			return false, "quest.focus.inactive", saved
		end
		if #list >= QuestFocus.FOLLOW_MAX then
			return false, "quest.focus.full", saved
		end
		table.insert(list, key)
	elseif at then
		table.remove(list, at)
	end
	return true, nil, { lead = saved.lead, follow = list }
end

-- The quests the tracker shows, in order: the story (while a story quest is accepted), the led quest, then the
-- followed ones; at most 1 + FOLLOW_MAX (phone: 1 + FOLLOW_PHONE) keys. The led quest is never cut.
function QuestFocus.tracker(saved: Saved, quests: any, phone: boolean?): { string }
	local limit = 1 + (if phone then QuestFocus.FOLLOW_PHONE else QuestFocus.FOLLOW_MAX)
	local out: { string } = {}
	local function add(key: string)
		if #out < limit and table.find(out, key) == nil then
			table.insert(out, key)
		end
	end
	if QuestFocus.isActive(QuestFocus.MAIN, quests) then
		add(QuestFocus.MAIN)
	end
	local lead = QuestFocus.lead(saved, quests)
	if lead ~= QuestFocus.MAIN then
		add(lead)
	end
	for _, key in QuestFocus.followed(saved, quests) do
		add(key)
	end
	return out
end

return QuestFocus
