--!strict
-- Diligence Points of the weekly ranking (powroty/rankingi 2026-12-15, owner accepted the audit), pure (Lune,
-- tests/weekpoints.spec). One state per ACCOUNT (account.weekPts), so deleting and creating a character on a slot
-- never resets the week:
--   * 1 point = 1 minute of typical EXP gain on the level the EXP was earned at: EXP before every EXP bonus (pets,
--     elixirs, VIP: nothing bought moves the ranking) / Data/Leaderboards.WEEK_RATE[level] (EXP per minute);
--   * counted from WEEK_POINTS.minLevel, at most WEEK_POINTS.dayCap points a UTC day (the EXP itself is never capped);
--   * stored in tenths (WEEK_SCALE); `at` = the last moment the points grew (on a tie the earlier one is higher:
--     the sort key Logic/WeekPoints.encode);
--   * the goals I-III (Data/Leaderboards.WEEK_TIERS) are claimed in order, `got` = how many this week;
--   * a new week moves the old points to `pw` / `pp` (the previous week, for the top 10% title) and starts from 0;
--   * the distribution of a week (`Dist`): the count and the score at every whole percent from the top, built from
--     one scan of the week's map; it gives "top N%" and the score of the top 10% line.

local Leaderboards = require("../Data/Leaderboards")
local Time = require("./Time")

export type State = {
	w: number, -- week (Logic/Time.weekNumber) of p
	p: number, -- points x WEEK_SCALE this week (a fraction is kept; the map gets the whole number)
	day: number, -- UTC day (Logic/Time.dayNumber) of dp
	dp: number, -- points x WEEK_SCALE on that day
	at: number, -- os.time when p last grew
	got: number, -- goals claimed this week (0..#WEEK_TIERS)
	pw: number, -- the previous week of pw / pp
	pp: number, -- its points x WEEK_SCALE
	top: number, -- the last week whose top-share title was given
	seen: number, -- 1 = the "new rules, counted from 0" notice was shown (the week the points started)
}
export type Dist = { w: number, n: number, q: { number }, at: number }

local WeekPoints = {}

WeekPoints.SCALE = Leaderboards.WEEK_SCALE
-- the sort key = points x TIME_BASE + (TIME_BASE - 1 - seconds since the week started at the last growth)
WeekPoints.TIME_BASE = 1e6

local function num(x: any): number
	local n = tonumber(x) or 0
	if n ~= n or n == math.huge or n == -math.huge then
		return 0
	end
	return n
end

function WeekPoints.new(): State
	return { w = 0, p = 0, day = 0, dp = 0, at = 0, got = 0, pw = 0, pp = 0, top = 0, seen = 0 }
end

-- A clean copy of a stored state (missing or broken fields get their defaults).
function WeekPoints.sanitize(raw: any): State
	local s = WeekPoints.new()
	if type(raw) ~= "table" then
		return s
	end
	for key in s :: any do
		local v = math.max(0, num(raw[key]))
		if key ~= "p" and key ~= "dp" and key ~= "pp" then
			v = math.floor(v)
		end
		(s :: any)[key] = v
	end
	s.got = math.clamp(s.got, 0, #Leaderboards.WEEK_TIERS)
	return s
end

-- EXP per minute of grinding on `level` (the top level uses the last row).
function WeekPoints.rate(level: number): number
	local rates = Leaderboards.WEEK_RATE
	local l = math.clamp(math.floor(num(level)), 1, #rates)
	return math.max(1, rates[l] or 1)
end

-- Points (not scaled, a fraction) that `baseExp` (before EXP bonuses) is worth on `level`.
function WeekPoints.worth(level: number, baseExp: number): number
	local e = num(baseExp)
	if e <= 0 then
		return 0
	end
	return e / WeekPoints.rate(level)
end

-- The state in `week`: another (older) week moves its points to pw / pp and starts from 0; a state of a later week
-- (a clock moved back) is kept.
function WeekPoints.roll(state: State, week: number): State
	if state.w == week or state.w > week then
		return state
	end
	local out = table.clone(state)
	if state.w > 0 then
		out.pw = state.w
		out.pp = state.p
	end
	out.w = week
	out.p = 0
	out.got = 0
	out.at = 0
	return out
end

-- Adds `baseExp` earned on `level` at `now`: (new state, points x SCALE added). Below the minimum level nothing; the
-- day's cap cuts the rest (the cap is counted per UTC day).
function WeekPoints.gain(state: State, now: number, level: number, baseExp: number): (State, number)
	local week = Time.weekNumber(now)
	local out = WeekPoints.roll(state, week)
	if out == state then
		out = table.clone(state)
	end
	if math.floor(num(level)) < Leaderboards.WEEK_POINTS.minLevel then
		return out, 0
	end
	local day = Time.dayNumber(now)
	if out.day ~= day then
		out.day = day
		out.dp = 0
	end
	local cap = Leaderboards.WEEK_POINTS.dayCap * WeekPoints.SCALE
	local add = math.min(WeekPoints.worth(level, baseExp) * WeekPoints.SCALE, math.max(0, cap - out.dp))
	if add <= 0 then
		return out, 0
	end
	out.p += add
	out.dp += add
	out.at = math.floor(now)
	return out, add
end

-- Whole points x SCALE of a state in `week` (0 for another week).
function WeekPoints.score(state: State, week: number): number
	return if state.w == week then math.floor(state.p + 1e-6) else 0
end

-- The points left today (whole, not scaled).
function WeekPoints.leftToday(state: State, now: number): number
	local used = if state.day == Time.dayNumber(now) then state.dp else 0
	return math.max(0, math.floor((Leaderboards.WEEK_POINTS.dayCap * WeekPoints.SCALE - used) / WeekPoints.SCALE))
end

-- The sort key of a score (points x SCALE) reached at `at` in `week`: higher points first, then who got there first.
function WeekPoints.encode(score: number, at: number, week: number): number
	local base = WeekPoints.TIME_BASE
	local since = math.clamp(math.floor(num(at) - Time.weekStart(week)), 0, base - 1)
	return math.max(0, math.floor(num(score))) * base + (base - 1 - since)
end

function WeekPoints.decode(sortKey: number): number
	return math.max(0, math.floor(num(sortKey) / WeekPoints.TIME_BASE))
end

-- "347": whole points of a score x SCALE.
function WeekPoints.whole(score: number): number
	return math.floor(math.max(0, num(score)) / WeekPoints.SCALE)
end

-- Goals: how many are reached with this score (x SCALE), and whether goal `i` may be claimed now (in order).
function WeekPoints.reached(score: number): number
	local n = 0
	for i, tier in Leaderboards.WEEK_TIERS do
		if score >= tier.points * WeekPoints.SCALE then
			n = i
		end
	end
	return n
end

function WeekPoints.claimable(state: State, week: number): number?
	local next = state.got + 1
	if state.w ~= week or next > #Leaderboards.WEEK_TIERS then
		return nil
	end
	return if WeekPoints.reached(WeekPoints.score(state, week)) >= next then next else nil
end

-- The distribution of week `week` from every score (x SCALE, any order): the count and q[k] = the lowest score still
-- inside the top k % (k = 1..100). Scores of 0 are left out.
function WeekPoints.dist(scores: { number }, week: number, now: number): Dist
	local list = {}
	for _, s in scores do
		local v = math.floor(num(s))
		if v > 0 then
			table.insert(list, v)
		end
	end
	table.sort(list, function(a, b)
		return a > b
	end)
	local q = {}
	local n = #list
	if n > 0 then
		for k = 1, 100 do
			q[k] = list[math.clamp(math.ceil(n * k / 100), 1, n)]
		end
	end
	return { w = week, n = n, q = q, at = math.floor(now) }
end

-- "Top N%" of a score (x SCALE): the smallest whole percent whose line it reaches; nil without a distribution or
-- points.
function WeekPoints.pctOf(dist: Dist?, score: number): number?
	if not dist or dist.n <= 0 or score <= 0 or #dist.q == 0 then
		return nil
	end
	for k = 1, 100 do
		if score >= (dist.q[k] or math.huge) then
			return k
		end
	end
	return 100
end

-- The lowest score (x SCALE) inside the top `pct` % (nil without a distribution).
function WeekPoints.cut(dist: Dist?, pct: number): number?
	if not dist or dist.n <= 0 or #dist.q == 0 then
		return nil
	end
	return dist.q[math.clamp(math.floor(pct), 1, 100)]
end

-- A distribution read from a store: a clean copy or nil.
function WeekPoints.readDist(raw: any): Dist?
	if type(raw) ~= "table" or type(raw.q) ~= "table" then
		return nil
	end
	local q = {}
	for k = 1, 100 do
		local v = raw.q[k]
		if type(v) ~= "number" then
			break
		end
		q[k] = math.max(0, math.floor(v))
	end
	return {
		w = math.floor(num(raw.w)),
		n = math.max(0, math.floor(num(raw.n))),
		q = q,
		at = math.floor(num(raw.at)),
	}
end

return WeekPoints
