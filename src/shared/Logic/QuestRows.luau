--!strict
-- Objective rows of a quest (S29, DESIGN §20): one list for the tracker, the journal, the NPC dialog and the world
-- map cards. Every objective stays in the list; finished ones are marked done (the UI draws them green with a "✓")
-- and, once all are done, the list carries the turn-in NPC ("Return to: <NPC>"). Pure functions (Lune tests).
-- `seen` remembers which rows were already done, so a row pulses once in the moment it is finished.

local Quests = require("../Data/Quests")
local Time = require("./Time")

local QuestRows = {}

type Objective = Quests.Objective

export type Row = {
	index: number,
	objective: Objective,
	text: string,
	have: number,
	need: number,
	done: boolean,
}

export type List = {
	rows: { Row },
	-- every objective done
	complete: boolean,
	-- the NPC to return to when complete (nil while objectives are open or without a turn-in NPC)
	turnIn: string?,
	-- the first open objective (nil when complete)
	current: number?,
}

-- quest key -> objective index -> done
export type Seen = { [string]: { [number]: boolean } }

export type Label = (objective: Objective, have: number) -> string

QuestRows.DONE_MARK = "✓"
QuestRows.OPEN_MARK = "•"

-- Rows of a quest's objectives with their progress. `label` names an objective (the client passes the localized
-- QuestText.objective); without it the text is empty.
function QuestRows.build(objectives: { Objective }, progress: { number }?, turnIn: string?, label: Label?): List
	local rows: { Row } = {}
	local complete = true
	local current: number? = nil
	for i, objective in objectives do
		local raw = if type(progress) == "table" then progress[i] else nil
		local need = math.max(objective.n, 1)
		local have = math.clamp(if type(raw) == "number" then raw else 0, 0, need)
		local done = have >= need
		if not done then
			complete = false
			if current == nil then
				current = i
			end
		end
		table.insert(rows, {
			index = i,
			objective = objective,
			text = if label then label(objective, have) else "",
			have = have,
			need = need,
			done = done,
		})
	end
	return {
		rows = rows,
		complete = complete,
		turnIn = if complete then turnIn else nil,
		current = current,
	}
end

-- The row's line with its mark: "✓ Defeat: Grey Wolf 8/8" / "• Defeat: Grey Wolf 3/8".
function QuestRows.line(row: Row): string
	return `{if row.done then QuestRows.DONE_MARK else QuestRows.OPEN_MARK} {row.text}`
end

-- Owner 2026-11-10 ("too much text"; UI plan package A): the tracker shows an objective on one line of at most this
-- many characters (Logic/TextCaps hudLine), cut with "…"; the whole line goes into its tooltip.
QuestRows.LINE_MAX = 32
function QuestRows.short(text: string, max: number?): string
	local limit = max or QuestRows.LINE_MAX
	local n = utf8.len(text)
	if n == nil or n <= limit then
		return text
	end
	-- limit - 1 characters and the ellipsis, without a space before it
	local cut = utf8.offset(text, limit) or (#text + 1)
	local head = string.gsub(string.sub(text, 1, cut - 1), "%s+$", "")
	return head .. "…"
end

-- Package A review (owner 2026-11-10): an objective's line on the tracker's one line keeps its count whole and last.
-- `text` is the objective's whole line ("• Defeat: Fire Imp 0/12 (Burnt Ruins)"); the result is the part before the
-- count, cut with "…" so that it, a space and the count fit `max` characters, and the count ("0/12"). The area after
-- the count is left out (the tracker shows the whole line in the tooltip): cut by `short`, "0/12" read "0/1…". An
-- objective without its count in the line ("Talk to ...") comes back cut by `short`, with no count.
function QuestRows.oneLine(text: string, have: number, need: number, max: number?): (string, string?)
	local limit = max or QuestRows.LINE_MAX
	local count = `{math.min(have, need)}/{need}`
	local at: number? = nil
	local from = 1
	while true do
		local found = string.find(text, ` {count}`, from, true)
		if not found then
			break
		end
		at = found
		from = found + 1
	end
	if not at then
		return QuestRows.short(text, limit), nil
	end
	return QuestRows.short(string.sub(text, 1, at - 1), limit - #count - 1), count
end

-- Owner 2026-10-21 (the tracker too tall): the progress of a quest on one tracker line: the mark when complete, the
-- count of a single counted objective ("3/8"), else the finished objectives of all ("1/3"); "" for one uncounted
-- objective that is still open ("Talk to ...").
function QuestRows.compact(list: List): string
	if list.complete then
		return QuestRows.DONE_MARK
	end
	if #list.rows == 1 then
		local row = list.rows[1]
		return if row.need > 1 then `{row.have}/{row.need}` else ""
	end
	local done = 0
	for _, row in list.rows do
		if row.done then
			done += 1
		end
	end
	-- the finished steps, marked as such (2026-12-28: a bare "0/2" beside the step's own "0/3" read as one count)
	return `{QuestRows.DONE_MARK} {done}/{#list.rows}`
end

-- An objective label without its "have/need" count (the tracker shows the count in its own column):
-- "Defeat: Wolf 3/8 (Crow Field)" -> "Defeat: Wolf (Crow Field)". The label is returned as it is without the count.
function QuestRows.withoutCount(text: string, have: number, need: number): string
	local count = ` {math.min(have, need)}/{need}`
	local at: number? = nil
	local from = 1
	while true do
		local found = string.find(text, count, from, true)
		if not found then
			break
		end
		at = found
		from = found + 1
	end
	if not at then
		return text
	end
	return string.sub(text, 1, at - 1) .. string.sub(text, at + #count)
end

-- A label without the note it ends with (" · in the area 4"), which the tracker shows beside the count.
function QuestRows.withoutTail(text: string, tail: string): string
	if tail ~= "" and string.sub(text, -#tail) == tail then
		return string.sub(text, 1, #text - #tail)
	end
	return text
end

-- Rows that turned done since the last call for this quest key (they pulse once). The first call for a key only
-- remembers the state: rows already done when the quest is first shown do not pulse. Updates `seen` in place.
function QuestRows.newlyDone(seen: Seen, key: string, list: List): { number }
	local known = seen[key]
	local fresh: { number } = {}
	local state: { [number]: boolean } = {}
	for _, row in list.rows do
		state[row.index] = row.done
		if known and row.done and not known[row.index] then
			table.insert(fresh, row.index)
		end
	end
	seen[key] = state
	return fresh
end

-- Q-dziennik (audit docs/zespol/questy/R01/dziennik.md): the journal's tabs, its one sort rule, and where a quest is
-- from the player (distance and compass direction). The client (UI/Screens/QuestJournal) builds the entries.

-- The journal's tabs, in order: "now" (everything under way, the default), the kinds, then the chronicle.
QuestRows.TABS = table.freeze({ "now", "main", "side", "notices", "contract", "boss", "chronicle" })

-- The tab of a quest kind (the daily and weekly notices share one tab).
local TAB_OF: { [string]: string } = {
	main = "main",
	side = "side",
	boss = "boss",
	contract = "contract",
	daily = "notices",
	weekly = "notices",
}
function QuestRows.tabOf(kind: string): string?
	return TAB_OF[kind]
end

-- One quest of the journal, as far as its order cares.
export type Entry = {
	key: string, -- unique in the journal ("main", "side:<id>", "contract:<id>", "daily:<n>", ...)
	level: number?, -- the quest's (entry) level
	ready: boolean?, -- every step done: hand it in
	active: boolean?, -- under way (false: on offer)
	led: boolean?, -- the quest "Prowadź" leads to
}

local function rank(entry: Entry, level: number): number
	if entry.ready then
		return 1
	elseif entry.led then
		return 2
	elseif entry.active ~= false then
		return 3
	elseif (entry.level or 0) <= level then
		return 4
	end
	return 5
end

-- The journal's one sort rule (audit §7), a sorted copy: ready to hand in, the led quest, the rest
-- under way, then the offers; within a group the level nearest the player's first: at or under the player's level
-- from the highest down, above it (not yet available) from the lowest up, so the hardest boss is never on top.
-- Ties by key.
function QuestRows.journalSort<T>(list: { T }, level: number): { T }
	local out = table.clone(list)
	table.sort(out, function(x: T, y: T): boolean
		local a, b = (x :: any) :: Entry, (y :: any) :: Entry
		local ra, rb = rank(a, level), rank(b, level)
		if ra ~= rb then
			return ra < rb
		end
		local la, lb = a.level or 0, b.level or 0
		if la ~= lb then
			local overA, overB = la > level, lb > level
			if overA ~= overB then
				return overB
			end
			return if overA then la < lb else la > lb
		end
		return a.key < b.key
	end)
	return out
end

-- The distance shown in the journal (studs = metres), rounded to 10 m (5 m under 50 m), at least 1.
function QuestRows.distance(dx: number, dz: number): number
	local d = math.sqrt(dx * dx + dz * dz)
	local step = if d < 50 then 5 else 10
	return math.max(1, math.floor(d / step + 0.5) * step)
end

QuestRows.DIRECTIONS = table.freeze({ "n", "ne", "e", "se", "s", "sw", "w", "nw" })

-- The compass direction (one of DIRECTIONS) of an offset on the map: north is -Z, east +X (Logic/HorizonGen).
function QuestRows.bearing(dx: number, dz: number): string
	local degrees = math.deg(math.atan2(dx, -dz)) % 360
	local sector = math.floor((degrees + 22.5) / 45) % 8
	return QuestRows.DIRECTIONS[sector + 1]
end

-- The chapter as a Roman numeral for the story tab's badge (1-10; plain digits past that).
local ROMAN = { "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X" }
function QuestRows.roman(n: number): string
	return ROMAN[n] or tostring(n)
end

-- The journal's columns (PC and tablet): the stone tabs, the list and the details panel; a window too narrow for all
-- three (and a phone) shows the tabs as icons on top and the list and the details as two screens.
QuestRows.LAYOUT = table.freeze({
	side = 192, -- the tab column (the label and its count badge on one line)
	gap = 10,
	listMin = 300, -- the list's narrowest (a row's title, its line and the count / place column)
	panelMin = 360, -- the details panel's narrowest ("◎ Prowadź", "◎ Mapa" and "⋯" on one line)
	panelShare = 0.5, -- the details panel's part of what the tab column leaves
})

export type Layout = { columns: boolean, side: number, list: number, panel: number }

-- The columns of a journal `width` wide (`compact`: a phone, always the two screens).
function QuestRows.layout(width: number, compact: boolean?): Layout
	local L = QuestRows.LAYOUT
	local rest = width - L.side - 2 * L.gap
	if compact then
		return { columns = false, side = 0, list = math.max(0, width), panel = math.max(0, width) }
	end
	local panel = math.floor(rest * L.panelShare)
	if rest - panel < L.listMin or panel < L.panelMin then
		return { columns = false, side = 0, list = math.max(0, width), panel = math.max(0, width) }
	end
	return { columns = true, side = L.side, list = rest - panel, panel = panel }
end

-- A finish time (unix seconds, UTC) as "15.12.2026" for the chronicle.
function QuestRows.dateText(t: number): string
	local y, m, d = Time.civil(t)
	return string.format("%02d.%02d.%d", d, m, y)
end

return QuestRows
