--!strict
-- Owner 2026-12-10: the Monk of Oblivion's EXP freeze and level down (Logic/ExpFreeze).

local Config = require("../src/shared/Config")
local ExpFreeze = require("../src/shared/Logic/ExpFreeze")
local Npcs = require("../src/shared/Data/Npcs")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("ExpFreeze", function()
	it("freezing costs gold by level, unfreezing is free", function()
		local price = ExpFreeze.freezeCost(40)
		expect(price).toBe(math.max(Config.ExpFreeze.goldMin, Config.ExpFreeze.goldPerLevel * 40))
		expect((ExpFreeze.checkFreeze(40, false, price, 100))).toBe(true)
		expect(select(2, ExpFreeze.checkFreeze(40, false, price - 1, 100))).toBe("shop.error.gold")
		expect(select(2, ExpFreeze.checkFreeze(100, false, price, 100))).toBe("expfreeze.error.max")
		local ok, err, free = ExpFreeze.checkFreeze(40, true, 0, 100)
		expect(ok).toBe(true)
		expect(err).toBeNil()
		expect(free).toBe(0)
	end)

	it("level down: floor, cooldown, gear and gold", function()
		local rules = Config.LevelDown
		local price = ExpFreeze.levelDownCost(40)
		local now = 1_000_000
		expect((ExpFreeze.checkLevelDown(40, price, nil, now, 39))).toBe(true)
		expect(select(2, ExpFreeze.checkLevelDown(rules.minLevel, 10 ^ 9, nil, now, 1))).toBe("leveldown.error.min")
		expect((ExpFreeze.checkLevelDown(rules.minLevel + 1, 10 ^ 9, nil, now, 1))).toBe(true)
		expect(select(2, ExpFreeze.checkLevelDown(40, price, now - 60, now, 1))).toBe("leveldown.error.cooldownNow")
		expect((ExpFreeze.checkLevelDown(40, price, now - rules.cooldown, now, 1))).toBe(true)
		expect(select(2, ExpFreeze.checkLevelDown(40, price, nil, now, 40))).toBe("leveldown.error.gearNow")
		expect(select(2, ExpFreeze.checkLevelDown(40, price - 1, nil, now, 1))).toBe("shop.error.gold")
		expect(ExpFreeze.cooldownLeft(now - 60, now)).toBe(rules.cooldown - 60)
		expect(ExpFreeze.cooldownLeft(nil, now)).toBe(0)
	end)

	it("lives at the monk", function()
		local monk = Npcs.get("oblivion_monk")
		expect(monk and table.find(monk.services, "expfreeze") ~= nil).toBe(true)
		expect(monk and table.find(monk.services, "leveldown") ~= nil).toBe(true)
	end)
end)
