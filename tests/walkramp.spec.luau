--!strict
local Test = require("./Test")
local WalkRamp = require("../src/shared/Logic/WalkRamp")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("WalkRamp", function()
	it("gives a slab to stairs a walk goes up, not to walls, steps and narrow edges", function()
		expect(WalkRamp.needsSlab(15, 5, 9.9)).toBe(true) -- the keep's front stair
		expect(WalkRamp.needsSlab(1.4, 5, 9.9)).toBe(false) -- the low wall beside it
		expect(WalkRamp.needsSlab(15, 0.5, 4)).toBe(false)
		expect(WalkRamp.needsSlab(14, 13.5, 1.5)).toBe(false)
	end)

	it("lies on the slope from its foot to its head", function()
		local tilt, along = WalkRamp.slope(3, 4)
		expect(math.abs(along - 5) < 1e-6).toBe(true)
		expect(math.abs(math.sin(tilt) * along - 3) < 1e-6).toBe(true)
	end)
end)
