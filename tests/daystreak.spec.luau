--!strict
local Test = require("./Test")
local describe, it, expect = Test.describe, Test.it, Test.expect
local DayStreak = require("../src/shared/Logic/DayStreak")

describe("DayStreak", function()
	it("starts at 1 and grows on consecutive days", function()
		local s = DayStreak.default()
		local counted
		s, counted = DayStreak.touch(s, 100)
		expect(counted).toBe(true)
		expect(s.count).toBe(1)
		s = DayStreak.touch(s, 101)
		expect(s.count).toBe(2)
		local same
		s, same = DayStreak.touch(s, 101)
		expect(same).toBe(false)
		expect(s.count).toBe(2)
	end)
	it("forgives one missed day per week, then keeps half (owner 2026-12-15)", function()
		local s = DayStreak.touch(DayStreak.default(), 100)
		s = DayStreak.touch(s, 102) -- one missed day, shield
		expect(s.count).toBe(2)
		expect(DayStreak.shieldReady(s, 102)).toBe(false)
		s = DayStreak.touch(s, 104) -- second miss same week (if same week) or new shield
		local before = s.count
		if (102 + 3) // 7 == (104 + 3) // 7 then
			expect(s.count).toBe(2) -- 2 // 2 + 1
		else
			expect(s.count).toBe(3)
		end
		before = s.count
		s = DayStreak.touch(s, 110)
		expect(s.count).toBe(before // 2 + 1)
		expect(s.best >= 2).toBe(true)
		-- a long series is halved, never zeroed
		local long = { count = 30, last = 200, best = 30, shieldWeek = 0 }
		expect(DayStreak.current(long, 205)).toBe(15)
		expect(DayStreak.next(long, 205)).toBe(16)
		expect(DayStreak.next(long, 201)).toBe(31)
	end)
	it("current and cycle day", function()
		local s = DayStreak.touch(DayStreak.default(), 100)
		expect(DayStreak.current(s, 101)).toBe(1)
		expect(DayStreak.current(s, 120)).toBe(0)
		expect(DayStreak.cycleDay(8)).toBe(1)
		expect(DayStreak.cycleDay(7)).toBe(7)
		expect(DayStreak.cycleDay(0)).toBe(1)
		expect(DayStreak.nextMilestone(0, { 7, 14, 30, 60 })).toBe(7)
		expect(DayStreak.nextMilestone(14, { 7, 14, 30, 60 })).toBe(30)
		expect(DayStreak.nextMilestone(60, { 7, 14, 30, 60 })).toBeNil()
	end)
	it("takes over a living streak of full daily sets once", function()
		local s = DayStreak.adopt(DayStreak.default(), 9, 300, 301)
		expect(s.count).toBe(9)
		expect(DayStreak.next(s, 301)).toBe(10)
		expect(DayStreak.adopt(DayStreak.default(), 9, 300, 305).count).toBe(0) -- dead streak
		local touched = DayStreak.touch(DayStreak.default(), 301)
		expect(DayStreak.adopt(touched, 9, 300, 301).count).toBe(1) -- already counting here
	end)
	it("sanitizes junk", function()
		local s = DayStreak.sanitize({ count = "x", last = 0 / 0 })
		expect(s.count).toBe(0)
		expect(s.last).toBe(0)
	end)
end)
