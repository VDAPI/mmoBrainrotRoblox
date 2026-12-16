--!strict
-- walka-A: the shared target list (Logic/TargetCycle): Tab, Shift+Tab and the phone's "Target" button.

local TargetCycle = require("../src/shared/Logic/TargetCycle")
local T = require("./Test")

local describe, it, expect = T.describe, T.it, T.expect

describe("TargetCycle (walka-A)", function()
	it("puts those hitting us first, then the nearest", function()
		local list = TargetCycle.order({
			{ ref = "far", distance = 30, attacksMe = false },
			{ ref = "near", distance = 5, attacksMe = false },
			{ ref = "hitFar", distance = 25, attacksMe = true },
			{ ref = "hitNear", distance = 10, attacksMe = true },
		})
		expect(list[1]).toBe("hitNear")
		expect(list[2]).toBe("hitFar")
		expect(list[3]).toBe("near")
		expect(list[4]).toBe("far")
	end)

	it("walks the whole list and wraps round, also backwards", function()
		local list = { "A", "B", "C" }
		expect(TargetCycle.step(list, nil)).toBe("A")
		expect(TargetCycle.step(list, "A")).toBe("B")
		expect(TargetCycle.step(list, "B")).toBe("C")
		expect(TargetCycle.step(list, "C")).toBe("A")
		expect(TargetCycle.step(list, "A", true)).toBe("C")
		expect(TargetCycle.step(list, "gone", true)).toBe("C")
		expect(TargetCycle.step({}, "A")).toBeNil()
		expect(TargetCycle.step({ "A" }, "A")).toBe("A")
	end)

	it("keeps the old order while pressing, dropping the gone and adding the new", function()
		local kept = TargetCycle.keep({ "A", "B", "C" }, { "C", "D", "A" })
		expect(#kept).toBe(3)
		expect(kept[1]).toBe("A")
		expect(kept[2]).toBe("C")
		expect(kept[3]).toBe("D")
	end)
end)
