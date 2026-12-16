--!strict
-- Diligence Points of the weekly ranking (powroty/rankingi 2026-12-15, Logic/WeekPoints): 1 point = 1 minute of
-- typical EXP gain on the level, the daily cap, the minimum level, the week roll, the sort key, the goals and the
-- distribution ("top N%" and the top-share line).

local Balance = require("./Balance")
local Leaderboards = require("../src/shared/Data/Leaderboards")
local T = require("./Test")
local Time = require("../src/shared/Logic/Time")
local WeekPoints = require("../src/shared/Logic/WeekPoints")

local MONDAY = 1791763200 -- 2026-10-12 00:00 UTC, week 2963
local W = 2963
local SCALE = WeekPoints.SCALE
local CAP = Leaderboards.WEEK_POINTS.dayCap

T.describe("WeekPoints (powroty/rankingi)", function()
	T.it("has a rate for every level, growing with the level", function()
		local rates = Leaderboards.WEEK_RATE
		T.expect(#rates >= 99).toBe(true)
		for level, r in rates do
			T.expect({ level, r > 0 and r == math.floor(r) }).toEqual({ level, true })
		end
		T.expect(rates[90] > rates[10]).toBe(true)
		T.expect(WeekPoints.rate(0)).toBe(rates[1])
		T.expect(WeekPoints.rate(500)).toBe(rates[#rates])
		-- an hour of grinding at the typical pace is 60 points
		T.expect(WeekPoints.worth(40, WeekPoints.rate(40) * 60)).toBe(60)
		T.expect(WeekPoints.worth(40, -5)).toBe(0)
		T.expect(WeekPoints.worth(40, 0 / 0)).toBe(0)
	end)

	T.it("keeps WEEK_RATE within 35% of the paced EXP per minute of tests/Balance (tools/week_rate.luau)", function()
		local bad = {}
		for level = 1, 99 do
			local pace = Balance.paceAt("Warrior", level, { kind = Balance.kindAt(level) })
			local want = math.max(1, math.floor(pace.expPerKill / pace.secondsPerKill * 60 + 0.5))
			local have = Leaderboards.WEEK_RATE[level] or 0
			if math.abs(have - want) > want * 0.35 then
				table.insert(bad, `{level}: {have} (model {want})`)
			end
		end
		T.expect(bad).toEqual({})
	end)

	T.it("counts from the minimum level, at most the daily cap, the cap per UTC day", function()
		local min = Leaderboards.WEEK_POINTS.minLevel
		local s0 = WeekPoints.new()
		local low, none = WeekPoints.gain(s0, MONDAY + 60, min - 1, 1e9)
		T.expect(none).toBe(0)
		T.expect(low.p).toBe(0)
		T.expect(low.w).toBe(W)
		local rate = WeekPoints.rate(min)
		local s1, a1 = WeekPoints.gain(s0, MONDAY + 60, min, rate * 100)
		T.expect(a1).toBe(100 * SCALE)
		T.expect(s1.at).toBe(MONDAY + 60)
		T.expect(s0.p).toBe(0) -- the input is not changed
		local s2, a2 = WeekPoints.gain(s1, MONDAY + 120, min, rate * 1000)
		T.expect(a2).toBe((CAP - 100) * SCALE)
		T.expect(WeekPoints.score(s2, W)).toBe(CAP * SCALE)
		T.expect(WeekPoints.leftToday(s2, MONDAY + 130)).toBe(0)
		local s3, a3 = WeekPoints.gain(s2, MONDAY + 200, min, rate * 10)
		T.expect(a3).toBe(0)
		T.expect(s3.at).toBe(MONDAY + 120)
		-- the next UTC day the cap starts again
		local s4, a4 = WeekPoints.gain(s3, MONDAY + 86400 + 5, min, rate * 10)
		T.expect(a4).toBe(10 * SCALE)
		T.expect(WeekPoints.score(s4, W)).toBe((CAP + 10) * SCALE)
		T.expect(WeekPoints.leftToday(s4, MONDAY + 86400 + 10)).toBe(CAP - 10)
		-- seven full days are the most a week can hold
		local s = WeekPoints.new()
		for day = 0, 6 do
			s = (WeekPoints.gain(s, MONDAY + day * 86400 + 30, 50, 1e12))
		end
		T.expect(WeekPoints.score(s, W)).toBe(7 * CAP * SCALE)
	end)

	T.it("rolls a new week: the old points become the previous week, the goals start again", function()
		local s = (WeekPoints.gain(WeekPoints.new(), MONDAY + 60, 30, WeekPoints.rate(30) * 50))
		s.got = 1
		local next = WeekPoints.roll(s, W + 1)
		T.expect({ next.w, next.p, next.got, next.pw, next.pp }).toEqual({ W + 1, 0, 0, W, 50 * SCALE })
		T.expect(WeekPoints.roll(s, W)).toBe(s)
		T.expect(WeekPoints.roll(s, W - 1)).toBe(s)
		T.expect(WeekPoints.score(s, W + 1)).toBe(0)
		-- a gain in the next week rolls by itself
		local later = (WeekPoints.gain(s, Time.weekStart(W + 1) + 10, 30, WeekPoints.rate(30) * 5))
		T.expect({ later.w, later.pp, WeekPoints.score(later, W + 1) }).toEqual({ W + 1, 50 * SCALE, 5 * SCALE })
	end)

	T.it("sanitizes a stored state", function()
		T.expect(WeekPoints.sanitize(nil)).toEqual(WeekPoints.new())
		local s = WeekPoints.sanitize({ w = "2963", p = 12.5, got = 99, at = -4, seen = 0 / 0 })
		T.expect({ s.w, s.p, s.got, s.at, s.seen }).toEqual({ W, 12.5, #Leaderboards.WEEK_TIERS, 0, 0 })
	end)

	T.it("sorts by points, then who got there first, and decodes back", function()
		local early = WeekPoints.encode(5000, MONDAY + 10, W)
		local late = WeekPoints.encode(5000, MONDAY + 9000, W)
		local more = WeekPoints.encode(5001, MONDAY + 600000, W)
		T.expect(early > late).toBe(true)
		T.expect(more > early).toBe(true)
		T.expect(WeekPoints.decode(early)).toBe(5000)
		T.expect(WeekPoints.decode(late)).toBe(5000)
		T.expect(WeekPoints.decode(WeekPoints.encode(0, MONDAY, W))).toBe(0)
		local max = WeekPoints.encode(7 * CAP * SCALE, MONDAY, W)
		T.expect(max < 2 ^ 53).toBe(true)
		T.expect(WeekPoints.whole(3609)).toBe(360)
	end)

	T.it("reaches and claims the goals in order", function()
		local tiers = Leaderboards.WEEK_TIERS
		T.expect(#tiers).toBe(3)
		-- 2, 5 and 10 hours
		T.expect({ tiers[1].points, tiers[2].points, tiers[3].points }).toEqual({ 120, 300, 600 })
		T.expect(WeekPoints.reached(0)).toBe(0)
		T.expect(WeekPoints.reached(120 * SCALE - 1)).toBe(0)
		T.expect(WeekPoints.reached(120 * SCALE)).toBe(1)
		T.expect(WeekPoints.reached(600 * SCALE)).toBe(3)
		local s = WeekPoints.new()
		s.w = W
		s.p = 310 * SCALE
		T.expect(WeekPoints.claimable(s, W)).toBe(1)
		s.got = 1
		T.expect(WeekPoints.claimable(s, W)).toBe(2)
		s.got = 2
		T.expect(WeekPoints.claimable(s, W)).toBeNil()
		T.expect(WeekPoints.claimable(s, W + 1)).toBeNil()
		s.p = 700 * SCALE
		T.expect(WeekPoints.claimable(s, W)).toBe(3)
		s.got = 3
		T.expect(WeekPoints.claimable(s, W)).toBeNil()
	end)

	T.it("builds the distribution: top N% and the top 10% line", function()
		local scores = {}
		for i = 1, 200 do
			table.insert(scores, i * 10)
		end
		table.insert(scores, 0)
		local d = WeekPoints.dist(scores, W, MONDAY + 5)
		T.expect(d.n).toBe(200)
		T.expect(#d.q).toBe(100)
		T.expect(d.q[1]).toBe(1990)
		T.expect(d.q[100]).toBe(10)
		T.expect(WeekPoints.cut(d, 10)).toBe(1810)
		T.expect(WeekPoints.pctOf(d, 2000)).toBe(1)
		T.expect(WeekPoints.pctOf(d, 1810)).toBe(10)
		T.expect(WeekPoints.pctOf(d, 1805)).toBe(11)
		T.expect(WeekPoints.pctOf(d, 10)).toBe(100)
		T.expect(WeekPoints.pctOf(d, 0)).toBeNil()
		T.expect(WeekPoints.pctOf(nil, 50)).toBeNil()
		local empty = WeekPoints.dist({}, W, 0)
		T.expect(WeekPoints.cut(empty, 10)).toBeNil()
		T.expect(WeekPoints.readDist(d)).toEqual(d)
		T.expect(WeekPoints.readDist("x")).toBeNil()
		-- one player: top 1%
		T.expect(WeekPoints.pctOf(WeekPoints.dist({ 50 }, W, 0), 50)).toBe(1)
	end)
end)

return nil
