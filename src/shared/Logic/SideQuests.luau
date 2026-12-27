--!strict
-- Side quest rules (S27, DESIGN §20). Pure (Lune tests): what an NPC offers, what can be handed in, progress from
-- gameplay events (the same events as the story: QuestLogic.amount), arcs for the journal and the reward choice.
-- The server (SideQuestService), the NPC dialog, the journal and the quest marks (Logic/NpcMarks) all ask here.
-- `quests` is `character.quests` (the save or the replicated client copy; old or partial tables are tolerated).
-- S102: the `use` / `deliver` machinery works for the active story quest too (QuestLike, mainEntry: the story entry
-- quests.main = { id, progress, used? }); its anchors join usableAnchors / doneAnchors (the story first).

local Config = require("../Config")
local DevPreset = require("./DevPreset")
local ItemRoll = require("./ItemRoll")
local QuestLogic = require("./QuestLogic")
local Quests = require("../Data/Quests")
local Rng = require("./Rng")
local StoryProgress = require("./StoryProgress")
local Types = require("../Types")

type SideQuest = Quests.SideQuest
type SideEntry = Types.SideEntry

export type Reason = "done" | "active" | "level" | "requires" | "limit" | "unknown"
-- S102: what the progress machinery needs of a quest (the common part of SideQuest and MainQuest).
export type QuestLike = { objectives: { Quests.Objective }, turnIn: string, id: string }
-- S102: a progress entry (a side quest's SideEntry or the normalised story entry of mainEntry).
export type Entry = { progress: { number }, used: { string } }
-- Anchor id -> the quest and objective that may use it (`main` = the active story quest).
export type AnchorTarget = { quest: string, index: number, main: boolean? }

local SideQuests = {}

local function side(quests: any): ({ [string]: any }, { [string]: boolean })
	local s = if type(quests) == "table" then quests.side else nil
	if type(s) ~= "table" then
		return {}, {}
	end
	return (if type(s.active) == "table" then s.active else {}), (if type(s.done) == "table" then s.done else {})
end

function SideQuests.activeOf(quests: any): { [string]: any }
	local active = side(quests)
	return active
end

function SideQuests.isDone(quests: any, id: string): boolean
	local _, done = side(quests)
	return done[id] == true
end

function SideQuests.isActive(quests: any, id: string): boolean
	local active = side(quests)
	return type(active[id]) == "table"
end

function SideQuests.activeCount(quests: any): number
	local n = 0
	for _, entry in side(quests) do
		if type(entry) == "table" then
			n += 1
		end
	end
	return n
end

-- A requirement is a side quest handed in or a story quest already completed.
local function requirementDone(quests: any, id: string): boolean
	if SideQuests.isDone(quests, id) then
		return true
	end
	return StoryProgress.isDone(quests, id)
end

-- S102: the active story quest and its normalised entry (progress and used cloned, or empty); nil, nil without one.
function SideQuests.mainEntry(quests: any): (Quests.MainQuest?, Entry?)
	local main = if type(quests) == "table" then quests.main else nil
	if type(main) ~= "table" or type(main.id) ~= "string" then
		return nil, nil
	end
	local quest = Quests.Main.get(main.id)
	if not quest then
		return nil, nil
	end
	local progress: { number } = if type(main.progress) == "table" then table.clone(main.progress) else {}
	local used: { string } = if type(main.used) == "table" then table.clone(main.used) else {}
	return quest, { progress = progress, used = used }
end

function SideQuests.requirementsMet(quests: any, quest: SideQuest): boolean
	local requires: { string } = quest.requires or {}
	for _, id in requires do
		if not requirementDone(quests, id) then
			return false
		end
	end
	return true
end

-- Lowest character level that may take the quest (S96: never below the quest's own `minLevel`).
function SideQuests.minLevel(quest: SideQuest): number
	return math.max(1, quest.level - Config.SideQuest.levelSlack, quest.minLevel or 1)
end

-- Whether the character may take the quest now; the reason when not.
function SideQuests.canAccept(quests: any, level: number, quest: SideQuest): (boolean, Reason?)
	if SideQuests.isDone(quests, quest.id) then
		return false, "done"
	end
	if SideQuests.isActive(quests, quest.id) then
		return false, "active"
	end
	if not SideQuests.requirementsMet(quests, quest) then
		return false, "requires"
	end
	if level < SideQuests.minLevel(quest) then
		return false, "level"
	end
	if SideQuests.activeCount(quests) >= Config.SideQuest.maxActive then
		return false, "limit"
	end
	return true, nil
end

local function byLevel(list: { SideQuest }): { SideQuest }
	table.sort(list, function(a, b)
		if a.level ~= b.level then
			return a.level < b.level
		end
		return a.id < b.id
	end)
	return list
end

-- Quests this NPC hands out that the character can take now (the active limit does not hide them: the dialog
-- explains it), lowest level first.
function SideQuests.available(quests: any, level: number, npcId: string): { SideQuest }
	local out = {}
	for _, quest in Quests.npcList do
		if quest.giver == npcId then
			local ok, reason = SideQuests.canAccept(quests, level, quest)
			if ok or reason == "limit" then
				table.insert(out, quest)
			end
		end
	end
	return byLevel(out)
end

-- The quests that come later: not taken or done, and the level is too low or an earlier quest is missing; from the
-- lowest level they open at up (owner 2026-12-27). `npcId`: only this giver's; `category`: only "side" or "boss".
function SideQuests.future(quests: any, level: number, npcId: string?, category: string?): { SideQuest }
	local out: { SideQuest } = {}
	for _, quest in Quests.npcList do
		if (npcId == nil or quest.giver == npcId) and (category == nil or (quest.category or "side") == category) then
			local _, reason = SideQuests.canAccept(quests, level, quest)
			if reason == "level" or reason == "requires" then
				table.insert(out, quest)
			end
		end
	end
	table.sort(out, function(a, b)
		local la, lb = SideQuests.minLevel(a), SideQuests.minLevel(b)
		if la ~= lb then
			return la < lb
		end
		return a.id < b.id
	end)
	return out
end

function SideQuests.isComplete(entry: any, quest: SideQuest): boolean
	return type(entry) == "table" and QuestLogic.isComplete(entry.progress or {}, quest.objectives)
end

-- Active quests that end at this NPC: ready to hand in, and still in progress.
function SideQuests.atTurnIn(quests: any, npcId: string): ({ SideQuest }, { SideQuest })
	local ready, open = {}, {}
	for id, entry in side(quests) do
		local quest = Quests.npcQuest(id)
		if quest and quest.turnIn == npcId and type(entry) == "table" then
			table.insert(if SideQuests.isComplete(entry, quest) then ready else open, quest)
		end
	end
	return byLevel(ready), byLevel(open)
end

function SideQuests.turnInReady(quests: any, npcId: string): { SideQuest }
	local ready = SideQuests.atTurnIn(quests, npcId)
	return ready
end

-- NPCs with a quest the character can take now (Wacław's gossip, S27), nearest level first; `except` skipped.
function SideQuests.giversWithWork(quests: any, level: number, except: string?): { string }
	local best: { [string]: number } = {}
	for _, quest in Quests.npcList do
		if quest.giver ~= except and SideQuests.canAccept(quests, level, quest) then
			local d = math.abs(quest.level - level)
			if best[quest.giver] == nil or d < best[quest.giver] then
				best[quest.giver] = d
			end
		end
	end
	local out = {}
	for npc in best do
		table.insert(out, npc)
	end
	table.sort(out, function(a, b)
		if best[a] ~= best[b] then
			return best[a] < best[b]
		end
		return a < b
	end)
	return out
end

-- Done / total quests of an arc.
function SideQuests.arcProgress(quests: any, arc: string): (number, number)
	local list: { SideQuest } = Quests.Side.byArc[arc] or {}
	local done = 0
	for _, quest in list do
		if SideQuests.isDone(quests, quest.id) then
			done += 1
		end
	end
	return done, #list
end

-- A fresh save entry for an accepted quest.
function SideQuests.newEntry(quest: SideQuest): SideEntry
	return { progress = QuestLogic.emptyProgress(quest.objectives), used = {} }
end

-- Applies a gameplay event to an active entry in place: progress, and for `use` the anchor joins `used`. Returns
-- the changed objective indices.
function SideQuests.advance(
	entry: Entry,
	quest: QuestLike,
	kind: string,
	data: { [string]: any },
	rng: Rng.Rng
): { number }
	-- owner 2026-12-09 (Logic/QuestTalk): a talk answer names its quest and objective; only that one counts
	if kind == "talk" and data.quest ~= nil then
		local i = data.index
		local objective = if data.quest == quest.id and type(i) == "number" then quest.objectives[i] else nil
		if not objective or (entry.progress[i] or 0) >= objective.n then
			return {}
		end
		local event = table.clone(data)
		event.turnIn = quest.turnIn
		if QuestLogic.amount(objective, kind, event, 0) <= 0 then
			return {}
		end
		entry.progress[i] = objective.n
		return { i }
	end
	-- Q-typy-zadan: an encounter event (QuestEncounterService) names its quest and objective; only that one counts. A
	-- failed defence ("fail") sets that objective back to 0; a guardian's point adds its anchor to `used`.
	if kind == "encounter" then
		local i = data.index
		local objective = if data.quest == quest.id and type(i) == "number" then quest.objectives[i] else nil
		if not objective or (entry.progress[i] or 0) >= objective.n then
			return {}
		end
		if data.step == "fail" then
			if objective.type ~= "defend" or (entry.progress[i] or 0) <= 0 then
				return {}
			end
			entry.progress[i] = 0
			return { i }
		end
		local event = table.clone(data)
		event.used = entry.used
		local add = QuestLogic.amount(objective, kind, event, 0)
		if add <= 0 then
			return {}
		end
		entry.progress[i] = math.min(objective.n, (entry.progress[i] or 0) + add)
		if type(data.anchor) == "string" and not table.find(entry.used, data.anchor) then
			table.insert(entry.used, data.anchor)
		end
		return { i }
	end
	local event = data
	if kind == "talk" or kind == "use" then
		event = table.clone(data)
		event.turnIn = quest.turnIn
		event.used = entry.used
	end
	local changed = QuestLogic.advance(entry.progress, quest.objectives, kind, event, rng)
	if kind == "use" and #changed > 0 and type(data.anchor) == "string" then
		table.insert(entry.used, data.anchor)
	end
	return changed
end

-- Q-fabula: an objective with `after` waits (no anchor of it is open) until that earlier objective is complete.
function SideQuests.waiting(
	objective: Quests.Objective,
	progress: { number }?,
	objectives: { Quests.Objective }
): boolean
	local after = objective.after
	if after == nil or objectives[after] == nil then
		return false
	end
	return ((progress or {})[after] or 0) < objectives[after].n
end

-- The `use` objective of an active quest that still needs this anchor (index), or nil (Q-typy-zadan: `mechanic` and
-- `track` too, SideQuests.anchorsOpen).
function SideQuests.pendingUse(entry: any, quest: QuestLike, anchor: string): number?
	if type(entry) ~= "table" then
		return nil
	end
	local used: { string } = entry.used or {}
	if table.find(used, anchor) then
		return nil
	end
	for i, objective in quest.objectives do
		if
			((entry.progress or {})[i] or 0) < objective.n
			and not SideQuests.waiting(objective, entry.progress, quest.objectives)
			and table.find(SideQuests.anchorsOpen(objective, used), anchor) ~= nil
		then
			return i
		end
	end
	return nil
end

-- The anchors an objective may use now (not used yet): every one of a `use` or (Q-typy-zadan) `mechanic` objective, the
-- next one of a `track` trail only; none for other types.
function SideQuests.anchorsOpen(objective: Quests.Objective, used: { string }): { string }
	local t = objective.type
	if t == "track" then
		local next = QuestLogic.trackNext(objective, used)
		return if next then { next } else {}
	end
	if t ~= "use" and t ~= "mechanic" then
		return {}
	end
	local out: { string } = {}
	local anchors: { string } = objective.anchors or { objective.anchor :: string }
	for _, anchor in anchors do
		if not table.find(used, anchor) then
			table.insert(out, anchor)
		end
	end
	return out
end

-- The open `use` objectives of one quest entry into `out` (anchors not used yet, first come first served).
-- Q-typy-zadan: the objects of `mechanic` and the next trace of `track` objectives too.
local function openAnchors(out: { [string]: AnchorTarget }, id: string, quest: QuestLike, entry: any, main: boolean?)
	for i, objective in quest.objectives do
		if
			((entry.progress or {})[i] or 0) < objective.n
			and not SideQuests.waiting(objective, entry.progress, quest.objectives)
		then
			for _, anchor in SideQuests.anchorsOpen(objective, entry.used or {}) do
				if out[anchor] == nil then
					out[anchor] = { quest = id, index = i, main = main }
				end
			end
		end
	end
end

-- Every anchor the character may use now: anchor id -> { quest, objective index, main? }. S102: the active story
-- quest first (it wins an anchor shared with a side quest).
function SideQuests.usableAnchors(quests: any): { [string]: AnchorTarget }
	local out: { [string]: AnchorTarget } = {}
	local story, storyEntry = SideQuests.mainEntry(quests)
	if story and storyEntry then
		openAnchors(out, story.id, story, storyEntry, true)
	end
	for id, entry in side(quests) do
		local quest = Quests.npcQuest(id)
		if quest and type(entry) == "table" then
			openAnchors(out, id, quest, entry, nil)
		end
	end
	return out
end

-- Q-poboczne: the objectives whose anchors keep a done look (`fx`): `use`, and the objects of `mechanic` and the traces
-- of `track` when they name one.
local function hasFx(objective: Quests.Objective): boolean
	local t = objective.type
	return objective.fx ~= nil and (t == "use" or t == "mechanic" or t == "track")
end

-- The `fx` of the anchors an entry already used.
local function usedFx(out: { [string]: string }, quest: QuestLike, used: { string })
	for _, anchor in used do
		for _, objective in quest.objectives do
			if hasFx(objective) and QuestLogic.usesAnchor(objective, anchor) then
				out[anchor] = objective.fx :: string
			end
		end
	end
end

-- Every anchor of the `use` objectives of a handed-in quest (Q-poboczne: `mechanic` / `track` with an fx too).
local function allFx(out: { [string]: string }, quest: QuestLike)
	for _, objective in quest.objectives do
		if hasFx(objective) then
			local anchors: { string } = objective.anchors or { objective.anchor :: string }
			for _, anchor in anchors do
				out[anchor] = objective.fx :: string
			end
		end
	end
end

-- Anchors whose "done" look the client shows: used by an active quest or by any handed-in quest (S102: the story
-- too, so the frosted crest stays after hand-in and after a new login).
function SideQuests.doneAnchors(quests: any): { [string]: string }
	local out: { [string]: string } = {}
	local active, done = side(quests)
	for id, entry in active do
		local quest = Quests.npcQuest(id)
		if quest and type(entry) == "table" then
			usedFx(out, quest, entry.used or {})
		end
	end
	for id in done do
		local quest = Quests.npcQuest(id)
		if quest then
			allFx(out, quest)
		end
	end
	local story, storyEntry = SideQuests.mainEntry(quests)
	if story and storyEntry then
		usedFx(out, story, storyEntry.used)
	end
	for _, quest in Quests.Main.list do
		if StoryProgress.isDone(quests, quest.id) then
			allFx(out, quest)
		end
	end
	return out
end

-- Item ids offered as the reward choice for a class at a level: the class weapon and armour pieces of the
-- highest generated tier <= level (DevPreset), `count` of them, the weapon always first. `rng` picks the pieces.
function SideQuests.choiceIds(class: string, level: number, count: number, rng: Rng.Rng): { string }
	local weapon: string? = nil
	local armour: { string } = {}
	for _, entry in DevPreset.pick(class, level) do
		if entry.slot == "weapon" then
			weapon = entry.id
		elseif entry.slot == "helmet" or entry.slot == "armor" or entry.slot == "gloves" or entry.slot == "boots" then
			table.insert(armour, entry.id)
		end
	end
	local out: { string } = {}
	if weapon then
		table.insert(out, weapon)
	end
	while #out < count and #armour > 0 do
		table.insert(out, table.remove(armour, rng:int(1, #armour)) :: string)
	end
	return out
end

-- Item level of a quest's reward choice: the character's level capped at the quest's (owner 2026-12-11: a quest
-- taken up to 2 levels early never offers gear the player cannot equip yet; ItemRoll.requiredLevel = ilvl).
function SideQuests.choiceLevel(questLevel: number, charLevel: number?): number
	return math.max(1, math.min(questLevel, charLevel or questLevel))
end

-- Rolled reward items for a finished quest (class items, item level = SideQuests.choiceLevel).
function SideQuests.rollChoice(
	quest: SideQuest,
	class: string,
	rng: Rng.Rng,
	newUid: () -> string,
	charLevel: number?
): { Types.ItemInstance }
	local kind = quest.reward.choice
	if not kind then
		return {}
	end
	local rarity = Config.SideQuest.choiceRarity[kind] or 2
	local out = {}
	local level = SideQuests.choiceLevel(quest.level, charLevel)
	for _, id in SideQuests.choiceIds(class, level, Config.SideQuest.choiceCount, rng) do
		table.insert(out, ItemRoll.rollItem(id, level, rarity, rng, newUid()))
	end
	return out
end

-- Which objective a tracker / guide should point at: the first unfinished one (or nil when complete).
function SideQuests.currentObjective(entry: any, quest: QuestLike): number?
	for i, objective in quest.objectives do
		if ((if type(entry) == "table" then entry.progress or {} else {})[i] or 0) < objective.n then
			return i
		end
	end
	return nil
end

return SideQuests
