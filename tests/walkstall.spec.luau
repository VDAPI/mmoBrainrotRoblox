--!strict
-- Owner 2026-12-07: the stall watch of the automatic walks (Logic/WalkStall).

local Test = require("./Test")
local WalkStall = require("../src/shared/Logic/WalkStall")

local describe, it, expect = Test.describe, Test.it, Test.expect

local P: WalkStall.Params = { window = 0.6, gain = 0.5, recover = 8 }

describe("WalkStall", function()
	it("a walk that keeps closing in never stalls", function()
		local s = WalkStall.new()
		local d = 50
		for i = 0, 100 do
			expect(WalkStall.step(s, i * 0.1, 1, d, d, P)).toBe(nil)
			d -= 1
		end
	end)

	it("standing still climbs the ladder and then gives up", function()
		local s = WalkStall.new()
		local seen = {}
		for i = 0, 60 do
			local action = WalkStall.step(s, i * 0.1, 1, 10, 30, P)
			if action then
				table.insert(seen, action)
			end
		end
		expect(seen[1]).toBe("jump")
		expect(seen[2]).toBe("repath")
		expect(seen[3]).toBe("sidestep")
		expect(seen[4]).toBe("repath")
		expect(seen[5]).toBe("giveup")
	end)

	it("a new waypoint counts as progress", function()
		local s = WalkStall.new()
		for i = 0, 30 do
			expect(WalkStall.step(s, i * 0.1, i // 5, 10, 30, P)).toBe(nil)
		end
	end)

	it("real progress towards the goal restarts the ladder", function()
		local s = WalkStall.new()
		expect(WalkStall.step(s, 0, 1, 10, 50, P)).toBe(nil)
		expect(WalkStall.step(s, 0.7, 1, 10, 50, P)).toBe("jump")
		expect(WalkStall.step(s, 1.4, 1, 10, 50, P)).toBe("repath")
		-- walked on, stuck again much nearer the goal
		expect(WalkStall.step(s, 1.5, 2, 10, 30, P)).toBe(nil)
		expect(WalkStall.step(s, 2.2, 2, 10, 30, P)).toBe("jump")
	end)
end)
