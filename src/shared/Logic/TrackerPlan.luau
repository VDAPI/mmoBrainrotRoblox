--!strict
-- Q-cele (docs/zespol/questy/R01/cele.md, SPOJNE §4): the plan of the HUD tracker "Cele" (Hud/QuestTracker).
--   * at most ROWS_MAX entry lines: the quests of UI/QuestTrack.Shown (the story, the led one, the followed ones),
--     then one "+N in Quests" line for the active side quests it leaves out, then one folding "Hunts 2 · Achievements 1"
--     line (the hunting contracts the tracker does not follow and the tracked achievements);
--   * an unfolded entry shows its finished steps as one "✓ Done: 2" line, the current step and the next ones dimmed;
--   * a finished step flashes its entry once (FLASH_TIME), never twice within COOLDOWN, and entries finishing together
--     flash one after another (STAGGER), so a pull of monsters that ends three steps does not strobe the column.
-- Pure (Lune): tests/trackerplan.spec.

local Config = require("../Config")
local QuestRows = require("./QuestRows")

local TrackerPlan = {}

TrackerPlan.ROWS_MAX = Config.Quest.trackerRows
-- the flash of an entry whose step was finished (seconds; cele.md: 0.6-1 s)
TrackerPlan.FLASH_TIME = 0.8
-- an entry flashed this recently does not flash again (its next step finished right after)
TrackerPlan.COOLDOWN = 3
-- the gap between the flashes of entries that finished together
TrackerPlan.STAGGER = 0.45

export type Layout = {
	entries: number, -- the quest entries drawn
	more: number, -- the side quests behind "+N in Quests" (0: no line)
	extras: boolean, -- the "Hunts · Achievements" line
}

-- The lines of the tracker: `entries` quest entries (the story or its waiting line first, then the led and followed
-- quests), `others` active side quests the tracker does not follow, `extras` whether a hunting contract or a tracked
-- achievement waits for the folding line. The first two entries (the story and the led quest) always stay; the
-- followed ones give way to the "+N" and the extras lines and are counted into the "+N".
function TrackerPlan.layout(entries: number, others: number, extras: boolean): Layout
	local rows = TrackerPlan.ROWS_MAX - (if extras then 1 else 0)
	local shown = entries
	local more = others
	if shown + (if more > 0 then 1 else 0) > rows then
		-- one line for "+N", the rest for the entries (never fewer than 2)
		shown = math.max(math.min(entries, 2), rows - 1)
		more += entries - shown
	end
	return { entries = math.max(0, shown), more = math.max(0, more), extras = extras }
end

export type Step = { index: number, state: "now" | "next" }
export type Steps = { done: number, rows: { Step } }

-- The steps of an unfolded entry: how many are done (one "✓ Done: n" line) and the open ones, the current one (`focus`
-- while it is open, else the first open one) as "now", the others "next" (dimmed). `rows` = QuestRows.List.rows.
function TrackerPlan.steps(rows: { QuestRows.Row }, focus: number?): Steps
	local done = 0
	local current: number? = nil
	for _, row in rows do
		if row.done then
			done += 1
		elseif current == nil then
			current = row.index
		end
	end
	if focus ~= nil then
		for _, row in rows do
			if row.index == focus and not row.done then
				current = focus
			end
		end
	end
	local out: { Step } = {}
	for _, row in rows do
		if not row.done then
			table.insert(out, { index = row.index, state = if row.index == current then "now" else "next" })
		end
	end
	return { done = done, rows = out }
end

export type Flashes = { busyUntil: number, last: { [string]: number } }

function TrackerPlan.flashes(): Flashes
	return { busyUntil = 0, last = {} }
end

-- When the entry `key` whose step was just finished at `now` flashes: its start time (now, or after the flash before
-- it), nil when it flashed less than COOLDOWN ago (the new step stays quiet). Updates `f` in place.
function TrackerPlan.flashAt(f: Flashes, key: string, now: number): number?
	local last = f.last[key]
	if last ~= nil and now - last < TrackerPlan.COOLDOWN then
		return nil
	end
	local start = math.max(now, f.busyUntil)
	f.busyUntil = start + TrackerPlan.STAGGER
	f.last[key] = start
	return start
end

-- How far the flash of an entry that starts at `start` is at `now`: 0 before it starts, 0..1 while it runs, nil after.
function TrackerPlan.flashPhase(start: number?, now: number): number?
	if start == nil then
		return nil
	end
	local t = (now - start) / TrackerPlan.FLASH_TIME
	if t >= 1 then
		return nil
	end
	return math.max(0, t)
end

-- The parts of the folding line, in order: { kind, n } for the hunting contracts and the achievements it holds.
export type Extra = { kind: "hunts" | "ach", n: number }
function TrackerPlan.extras(hunts: number, ach: number): { Extra }
	local out: { Extra } = {}
	if hunts > 0 then
		table.insert(out, { kind = "hunts", n = hunts })
	end
	if ach > 0 then
		table.insert(out, { kind = "ach", n = ach })
	end
	return out
end

-- A distance in studs as the "Now" line says it: whole metres, rounded to 5 past 50 (it does not tick every frame);
-- nil when the target is reached or unknown.
function TrackerPlan.metres(studs: number?): number?
	if studs == nil or studs ~= studs or studs < 8 then
		return nil
	end
	if studs < 50 then
		return math.floor(studs)
	end
	return math.floor(studs / 5 + 0.5) * 5
end

return TrackerPlan
