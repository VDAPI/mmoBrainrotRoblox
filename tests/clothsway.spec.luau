--!strict
-- Owner 2026-12-07: swinging kit pieces (Logic/ClothSway, Data/ClassKits.SWAY).

local ClassKitPieces = require("../src/shared/Data/ClassKitPieces")
local ClassKits = require("../src/shared/Data/ClassKits")
local ClothSway = require("../src/shared/Logic/ClothSway")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("ClothSway", function()
	it("a cape swings out backwards when running and further when falling", function()
		local still = ClothSway.target("back", 1, 0, 0, 0, 0, 0)
		local run = ClothSway.target("back", 1, 18, 0, 0, 0, 0)
		local fall = ClothSway.target("back", 1, 18, 0, -45, 0, 0)
		expect(run < still).toBe(true)
		expect(fall < run).toBe(true)
	end)

	it("front pieces swing less than back pieces", function()
		local back = ClothSway.target("back", 1, 18, 0, 0, 0, 0)
		local front = ClothSway.target("front", 1, 18, 0, 0, 0, 0)
		expect(front < 0).toBe(true)
		expect(math.abs(front) < math.abs(back)).toBe(true)
	end)

	it("trails a side move and springs towards the target", function()
		local _, roll = ClothSway.target("back", 1, 0, 10, 0, 0, 0)
		expect(roll < 0).toBe(true)
		local v = ClothSway.step(0, 1, 0.016)
		expect(v > 0 and v < 1).toBe(true)
		expect(ClothSway.step(0, 1, 10)).toBe(1)
	end)

	it("every swinging piece is a kit piece with a known side", function()
		for name, sway in ClassKits.SWAY do
			local found = false
			for _, pieces in ClassKitPieces do
				if pieces[name] then
					found = true
				end
			end
			expect(found).toBe(true)
			expect(sway.side == "back" or sway.side == "front").toBe(true)
			expect(#sway.hinge).toBe(3)
		end
	end)
end)
