--!strict
-- Q-cele (docs/zespol/questy/R01/cele.md, SPOJNE §4): the plan of the HUD tracker "Cele" (Hud/QuestTracker).
--   * every quest under way (UI/QuestTrack.Shown: the story, the led one, the rest), one line each; past ROWS_MAX lines
--     the list scrolls (`bodyMax`); then one folding "Achievements 1" line;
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

-- How tall the list may grow by itself: the "Now" line and ROWS_MAX entry lines (`gap` between them); the rest scrolls.
-- A tracker the player sized keeps its own height.
function TrackerPlan.bodyMax(now: number, row: number, gap: number): number
	return now + TrackerPlan.ROWS_MAX * (row + gap)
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
