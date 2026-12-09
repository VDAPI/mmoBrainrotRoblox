--!strict
-- Owner 2026-12-08 (POPRAWKI1 #14): the Monk of Oblivion's EXP reset (Logic/ExpReset).

local Config = require("../src/shared/Config")
local ExpReset = require("../src/shared/Logic/ExpReset")
local Npcs = require("../src/shared/Data/Npcs")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("ExpReset", function()
	it("costs gold by level with a floor", function()
		local rules = Config.ExpReset
		expect(ExpReset.cost(1)).toBe(rules.goldMin)
		expect(ExpReset.cost(40)).toBe(math.max(rules.goldMin, rules.goldPerLevel * 40))
		expect(ExpReset.cost(99) > ExpReset.cost(40)).toBe(true)
	end)

	it("resets only progress inside a level, for gold", function()
		local price = ExpReset.cost(40)
		local ok, err = ExpReset.check(40, 5000, price, 100)
		expect(ok).toBe(true)
		expect(err).toBeNil()
		expect(select(2, ExpReset.check(40, 0, price, 100))).toBe("expreset.error.nothing")
		expect(select(2, ExpReset.check(40, 5000, price - 1, 100))).toBe("shop.error.gold")
		expect(select(2, ExpReset.check(100, 0, price, 100))).toBe("expreset.error.max")
	end)

	it("has its monk in the city", function()
		local monk = Npcs.get("oblivion_monk")
		expect(monk ~= nil).toBe(true)
		expect(monk and monk.map).toBe("city")
		expect(monk and table.find(monk.services, "expreset") ~= nil).toBe(true)
	end)
end)
