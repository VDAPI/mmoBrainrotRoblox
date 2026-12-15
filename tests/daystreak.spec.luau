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
	it("forgives one missed day per week, then resets", function()
		local s = DayStreak.touch(DayStreak.default(), 100)
		s = DayStreak.touch(s, 102) -- one missed day, shield
		expect(s.count).toBe(2)
		expect(DayStreak.shieldReady(s, 102)).toBe(false)
		s = DayStreak.touch(s, 104) -- second miss same week (if same week) or new shield
		if (102 + 3) // 7 == (104 + 3) // 7 then
			expect(s.count).toBe(1)
		else
			expect(s.count).toBe(3)
		end
		s = DayStreak.touch(s, 110)
		expect(s.count).toBe(1)
		expect(s.best >= 2).toBe(true)
	end)
	it("current and cycle day", function()
		local s = DayStreak.touch(DayStreak.default(), 100)
		expect(DayStreak.current(s, 101)).toBe(1)
		expect(DayStreak.current(s, 120)).toBe(0)
		expect(DayStreak.cycleDay(8)).toBe(1)
		expect(DayStreak.cycleDay(7)).toBe(7)
		expect(DayStreak.cycleDay(0)).toBe(1)
	end)
	it("sanitizes junk", function()
		local s = DayStreak.sanitize({ count = "x", last = 0 / 0 })
		expect(s.count).toBe(0)
		expect(s.last).toBe(0)
	end)
end)
