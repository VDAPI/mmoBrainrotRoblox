--!strict
-- Q-fundament (docs/zespol/questy/R01/SPOJNE.md §6): the one sentence of a quest's goal and the "Now" line built on it,
-- for the tracker, the journal and the offer. `quest.<id>.goal` (at most GOAL_MAX characters, one imperative sentence
-- with the goal and the place) says what the whole quest is about; the "Now" line is that sentence (or, without it,
-- the current step's own text) with the current step's progress, and "Return to: <NPC>" once every step is done.
-- Pure (Lune): the client passes the localized texts (UI/QuestText.goalLine).

local QuestRows = require("./QuestRows")

local QuestGoal = {}

-- The cap of a `.goal` sentence (Logic/TextCaps `line`, docs/UI-ZASADY.md §2).
QuestGoal.GOAL_MAX = 60

-- The locale key of a quest's goal sentence.
function QuestGoal.key(questId: string): string
	return `quest.{questId}.goal`
end

export type Line = {
	text: string, -- the goal sentence, or the current step without its count (the fallback)
	progress: string?, -- the current step's count ("3/8"), the steps done ("1/3") or "✓" when ready
	step: string?, -- the current step's whole line (its own count included), for a second line or a tooltip
	index: number?, -- the current step (nil when ready)
	ready: boolean, -- every step done: hand it in
	fromGoal: boolean, -- `text` is the `.goal` sentence
}

-- The "Now" line of a quest from its rows (QuestRows.build with localized labels).
--   goal      the localized `.goal` sentence, nil or "" when the quest has none
--   returnTo  the localized "Return to: <NPC>" ("" when the quest has no turn-in NPC)
--   focus     the step the player leads with first (Dialogue.focusOf), used while it is still open
function QuestGoal.now(list: QuestRows.List, goal: string?, returnTo: string?, focus: number?): Line
	local hasGoal = goal ~= nil and goal ~= ""
	if list.complete then
		local back = returnTo or ""
		return {
			text = if back ~= "" then back elseif hasGoal then goal :: string else "",
			progress = QuestRows.DONE_MARK,
			step = nil,
			index = nil,
			ready = true,
			fromGoal = back == "" and hasGoal,
		}
	end
	local index = list.current
	if focus and list.rows[focus] and not list.rows[focus].done then
		index = focus
	end
	local row = if index then list.rows[index] else nil
	if not row then
		return { text = goal or "", progress = nil, step = nil, index = nil, ready = false, fromGoal = hasGoal }
	end
	local count = if row.need > 1 then `{row.have}/{row.need}` else nil
	if hasGoal then
		-- a quest of several steps with an uncounted current step: how many steps are done
		local progress = count
		if progress == nil and #list.rows > 1 then
			progress = QuestRows.compact(list)
		end
		return {
			text = goal :: string,
			progress = progress,
			step = row.text,
			index = index,
			ready = false,
			fromGoal = true,
		}
	end
	return {
		text = QuestRows.withoutCount(row.text, row.have, row.need),
		progress = count,
		step = row.text,
		index = index,
		ready = false,
		fromGoal = false,
	}
end

-- 2026-12-27: the "Now" line of a quest with several steps names the step the player is at. Its goal sentence names the
-- whole quest, so it still said "Hunt the rabbits" with the count of a later step. One step: the sentence stays.
-- `live`: the step tells something that changes now (a running ambush), so it is said for one step too.
function QuestGoal.step(line: Line, list: QuestRows.List, live: boolean?): Line
	local row = if line.index then list.rows[line.index] else nil
	if row == nil or line.ready or not line.fromGoal or (#list.rows < 2 and not live) then
		return line
	end
	local out = table.clone(line)
	out.text = QuestRows.withoutCount(row.text, row.have, row.need)
	out.fromGoal = false
	return out
end

-- The line as one string ("Hunt the wolves on the fields 3/8").
function QuestGoal.format(line: Line): string
	if line.progress and line.progress ~= "" and line.text ~= "" then
		return `{line.text} {line.progress}`
	end
	return line.text
end

return QuestGoal
