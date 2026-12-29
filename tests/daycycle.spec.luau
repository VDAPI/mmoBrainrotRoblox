--!strict
-- S21: day and night clock (Logic/DayCycle).

local DayCycle = require("../src/shared/Logic/DayCycle")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local LENGTH = 2400
local SHARE = 0.25

describe("DayCycle", function()
	it("starts the cycle at dawn and reaches dusk after the day share", function()
		expect(DayCycle.clock(0, LENGTH, SHARE)).toBeNear(6, 1e-9)
		expect(DayCycle.clock(LENGTH * 0.75, LENGTH, SHARE)).toBeNear(19, 1e-9)
		expect(DayCycle.clock(LENGTH, LENGTH, SHARE)).toBeNear(6, 1e-9)
		expect(DayCycle.clock(LENGTH * 0.375, LENGTH, SHARE)).toBeNear(12.5, 1e-9)
	end)

	it("spends the night share of real time in the night", function()
		local night = 0
		local samples = 4800
		for i = 0, samples - 1 do
			if DayCycle.isNight(DayCycle.clock(i * LENGTH / samples, LENGTH, SHARE)) then
				night += 1
			end
		end
		expect(night / samples).toBeNear(SHARE, 0.005)
	end)

	it("runs the clock forward and wraps past midnight", function()
		local previous = DayCycle.clock(0, LENGTH, SHARE)
		local wraps = 0
		for s = 1, LENGTH, 5 do
			local c = DayCycle.clock(s, LENGTH, SHARE)
			expect(c >= 0 and c < 24).toBe(true)
			if c < previous then
				wraps += 1
			end
			previous = c
		end
		expect(wraps).toBe(1)
	end)

	it("finds the offset that shows a wanted hour", function()
		for _, now in { 0, 123.4, 99999.9, 1.7e9 } do
			for _, hour in { 0, 3.5, 6, 12, 18.9, 19, 22, 23.99 } do
				local offset = DayCycle.offsetFor(now, hour, LENGTH, SHARE)
				expect(offset >= 0 and offset < LENGTH).toBe(true)
				local shown = DayCycle.clock(now + offset, LENGTH, SHARE)
				local diff = math.abs(shown - hour)
				expect(math.min(diff, 24 - diff) < 1e-4).toBe(true)
			end
		end
	end)

	it("shows a held hour over the running clock and ignores attributes that are not numbers (2026-12-09)", function()
		for _, now in { 0, 777.7, 1.7e9 } do
			expect(DayCycle.shown(now, nil, 14, LENGTH, SHARE)).toBe(14)
			expect(DayCycle.shown(now, 300, 14, LENGTH, SHARE)).toBe(14)
			expect(DayCycle.shown(now, nil, 24, LENGTH, SHARE)).toBe(0)
			expect(DayCycle.shown(now, nil, nil, LENGTH, SHARE)).toBe(DayCycle.clock(now, LENGTH, SHARE))
			expect(DayCycle.shown(now, 300, nil, LENGTH, SHARE)).toBe(DayCycle.clock(now + 300, LENGTH, SHARE))
			expect(DayCycle.shown(now, "x", "14", LENGTH, SHARE)).toBe(DayCycle.clock(now, LENGTH, SHARE))
			expect(DayCycle.shown(now, 0 / 0, 0 / 0, LENGTH, SHARE)).toBe(DayCycle.clock(now, LENGTH, SHARE))
		end
		-- the held hour stays put while the shared time runs on (the review's light does not drift into the night)
		local offset = DayCycle.offsetFor(1.7e9, 18.5, LENGTH, SHARE)
		expect(DayCycle.nightness(DayCycle.shown(1.7e9 + 120, offset, nil, LENGTH, SHARE)) > 0).toBe(true)
		expect(DayCycle.nightness(DayCycle.shown(1.7e9 + 120, nil, 14, LENGTH, SHARE))).toBe(0)
	end)

	it("is dark at night and bright at noon", function()
		expect(DayCycle.nightness(12)).toBe(0)
		expect(DayCycle.nightness(0)).toBe(1)
		expect(DayCycle.nightness(23)).toBe(1)
		expect(DayCycle.nightness(4)).toBe(1)
		expect(DayCycle.nightness(DayCycle.SUNSET)).toBeNear(0.5, 1e-9)
		-- 2026-12-29: dark once Roblox's sun is down (18:00), the lamps lit before that
		expect(DayCycle.nightness(16.9)).toBe(0)
		expect(DayCycle.nightness(18.5)).toBe(1)
		expect(DayCycle.lampsLit(17.7)).toBe(false)
		expect(DayCycle.lampsLit(18)).toBe(true)
		expect(DayCycle.lampsLit(3)).toBe(true)
		expect(DayCycle.lampsLit(6)).toBe(false)
		expect(DayCycle.nightness(6)).toBeNear(0.5, 1e-9)
		expect(DayCycle.isNight(19)).toBe(true)
		expect(DayCycle.isNight(6)).toBe(false)
	end)

	it("lights a stable ~60% of windows", function()
		local lit = 0
		local total = 0
		for x = -200, 200, 7 do
			for z = -200, 200, 11 do
				local y = 4 + (x + z) % 9
				total += 1
				if DayCycle.windowLit(x + 0.3, y, z - 0.6) then
					lit += 1
				end
				expect(DayCycle.windowLit(x + 0.3, y, z - 0.6)).toBe(DayCycle.windowLit(x + 0.3, y, z - 0.6))
			end
		end
		expect(lit / total).toBeBetween(0.55, 0.65)
	end)
	it("HUD R02 minimapa: names the part of the day and writes the clock in 10-minute steps", function()
		expect(DayCycle.period(5.5)).toBe("dawn")
		expect(DayCycle.period(6.9)).toBe("dawn")
		expect(DayCycle.period(7)).toBe("day")
		expect(DayCycle.period(13)).toBe("day")
		expect(DayCycle.period(18.2)).toBe("dusk")
		expect(DayCycle.period(20)).toBe("night")
		expect(DayCycle.period(23.9)).toBe("night")
		expect(DayCycle.period(2)).toBe("night")
		expect(DayCycle.hhmm(21 + 47 / 60)).toBe("21:40")
		expect(DayCycle.hhmm(6.1)).toBe("06:00")
		expect(DayCycle.hhmm(13.5, 1)).toBe("13:30")
		expect(DayCycle.hhmm(24 + 0.25)).toBe("00:10")
	end)

	it("HUD R02 minimapa: counts the real seconds to the next dawn or dusk", function()
		-- the cycle starts at dawn: by day the next turn is the dusk after the day share
		local s, toDusk = DayCycle.untilTurn(0, nil, nil, LENGTH, SHARE)
		expect(s).toBeNear(LENGTH * 0.75, 1e-6)
		expect(toDusk).toBe(true)
		-- at night (just after dusk) the next turn is the dawn at the cycle's end
		local s2, toDusk2 = DayCycle.untilTurn(LENGTH * 0.8, nil, nil, LENGTH, SHARE)
		expect(s2).toBeNear(LENGTH * 0.2, 1e-6)
		expect(toDusk2).toBe(false)
		-- the offset shifts the clock like DayCycle.shown; a held hour has no countdown
		local s3 = DayCycle.untilTurn(0, LENGTH * 0.8, nil, LENGTH, SHARE)
		expect(s3).toBeNear(LENGTH * 0.2, 1e-6)
		expect(DayCycle.untilTurn(0, nil, 22, LENGTH, SHARE)).toBe(nil)
	end)
end)
