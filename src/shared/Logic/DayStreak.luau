--!strict
-- One account-wide streak of days in Vaelthorn (owner 2026-12-15, audit "powroty": one series instead of the login
-- streak and the full-dailies streak). A day counts when the account enters the world on that UTC day
-- (LoginRewardService calls `touch` on CharacterEntered; the daily set's chest touches too, QuestService). One missed
-- day per ISO week is forgiven by a shield; owner 2026-12-15 (audit R01 powtarzalne): a longer break keeps HALF of the
-- series (rounded down) and today counts on top, so a 30-day series becomes 16, never 0; it never takes away calendar
-- progress (Logic/LoginReward owns that).
-- Readers: the login calendar flame, the daily chest tier (Logic/Dailies), the HUD line "Tomorrow: day N".
-- Pure: no Roblox API; state lives in account.dayStreak (AccountSchema; sanitize every read).

local DayStreak = {}

export type State = {
	count: number, -- days in the running series (0 = never)
	last: number, -- UTC day (os.time() // 86400) of the last counted day (0 = never)
	best: number, -- the longest series ever
	shieldWeek: number, -- ISO-ish week (day // 7) whose shield was used (0 = none)
}

DayStreak.SECONDS_PER_DAY = 86400

function DayStreak.today(now: number): number
	return now // DayStreak.SECONDS_PER_DAY
end

local function weekOf(day: number): number
	-- 1970-01-01 was a Thursday; +3 makes weeks start on Monday
	return (day + 3) // 7
end

function DayStreak.default(): State
	return { count = 0, last = 0, best = 0, shieldWeek = 0 }
end

-- A valid state from whatever the save holds.
function DayStreak.sanitize(raw: any): State
	if type(raw) ~= "table" then
		return DayStreak.default()
	end
	local function int(v: any): number
		if type(v) ~= "number" or v ~= v then
			return 0
		end
		return math.max(0, math.floor(v))
	end
	local s = { count = int(raw.count), last = int(raw.last), best = int(raw.best), shieldWeek = int(raw.shieldWeek) }
	s.best = math.max(s.best, s.count)
	return s
end

-- Is the shield of the week of `today` still unused?
function DayStreak.shieldReady(state: State, today: number): boolean
	return state.shieldWeek ~= weekOf(today)
end

-- The series as it stands on `today` without counting today (what the player keeps if they come in today):
-- the running count, or 0 when the break is too long.
function DayStreak.alive(state: State, today: number): boolean
	if state.last == 0 then
		return false
	end
	local gap = today - state.last
	if gap <= 1 then
		return true
	end
	return gap == 2 and DayStreak.shieldReady(state, today)
end

-- Counts `today`. Returns the new state and whether today was newly counted. Idempotent within a day; a clock moved
-- back (last > today) changes nothing.
function DayStreak.touch(raw: State, today: number): (State, boolean)
	local state = DayStreak.sanitize(raw)
	if state.last >= today then
		return state, false
	end
	local gap = today - state.last
	local nextState = table.clone(state)
	if state.last ~= 0 and gap == 1 then
		nextState.count = state.count + 1
	elseif state.last ~= 0 and gap == 2 and DayStreak.shieldReady(state, today) then
		nextState.count = state.count + 1
		nextState.shieldWeek = weekOf(today)
	else
		-- owner 2026-12-15: a break halves the series instead of zeroing it
		nextState.count = (if state.last ~= 0 then state.count // 2 else 0) + 1
	end
	nextState.last = today
	nextState.best = math.max(state.best, nextState.count)
	return nextState, true
end

-- The count shown on `today` (today counted or not yet): the running count if alive, else the half a break keeps
-- (owner 2026-12-15).
function DayStreak.current(raw: State, today: number): number
	local state = DayStreak.sanitize(raw)
	if state.last == today then
		return state.count
	end
	return if DayStreak.alive(state, today) then state.count else state.count // 2
end

-- The count `touch` would give on `today` (what the daily chest pays if today's set is finished now).
function DayStreak.next(raw: State, today: number): number
	local touched = DayStreak.touch(raw, today)
	return touched.count
end

-- Owner 2026-12-15: whether a missed day this week would still be forgiven (the board's "Protection: 1").
function DayStreak.shields(raw: State, today: number): number
	return if DayStreak.shieldReady(DayStreak.sanitize(raw), today) then 1 else 0
end

-- Owner 2026-12-15: the shared series takes over the old streak of full daily sets (account.dailies, S159) once: a save
-- that never counted a day here starts from that streak while it is still alive (last full day today or yesterday).
function DayStreak.adopt(raw: State, legacyCount: number, legacyLast: number, today: number): State
	local state = DayStreak.sanitize(raw)
	if state.last ~= 0 or legacyCount <= 0 or legacyLast <= 0 or legacyLast > today or today - legacyLast > 1 then
		return state
	end
	return { count = legacyCount, last = legacyLast, best = math.max(state.best, legacyCount), shieldWeek = 0 }
end

-- The first milestone of `milestones` (ascending day counts) above `count`; nil past the last.
function DayStreak.nextMilestone(count: number, milestones: { number }): number?
	for _, days in milestones do
		if days > count then
			return days
		end
	end
	return nil
end

-- Position in a 7-day cycle (1..7) of a series count (count 0 or 1 -> 1, 7 -> 7, 8 -> 1).
function DayStreak.cycleDay(count: number): number
	return (math.max(1, count) - 1) % 7 + 1
end

return DayStreak
