--!strict
-- Owner 2026-12-10: the Monk of Oblivion's EXP freeze and level down (Logic/ExpFreeze).

local Config = require("../src/shared/Config")
local ExpFreeze = require("../src/shared/Logic/ExpFreeze")
local Npcs = require("../src/shared/Data/Npcs")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("ExpFreeze", function()
	it("each freeze time has its price by level; unknown, too long and the top level are refused", function()
		local options = Config.ExpFreeze.options
		expect(#options).toBe(4)
		local last = 0
		for _, option in options do
			local price = ExpFreeze.freezeCost(40, option.id)
			expect(price).toBe(math.max(option.goldMin, option.goldPerLevel * 40))
			expect(price > last).toBe(true)
			last = price
			expect((ExpFreeze.checkFreeze(40, option.id, 0, price, 100))).toBe(true)
			expect(select(2, ExpFreeze.checkFreeze(40, option.id, 0, price - 1, 100))).toBe("shop.error.gold")
			expect(select(2, ExpFreeze.checkFreeze(100, option.id, 0, price, 100))).toBe("expfreeze.error.max")
		end
		expect(select(2, ExpFreeze.checkFreeze(40, "2h", 0, 10 ^ 9, 100))).toBe("error.badRequest")
		local max = Config.ExpFreeze.maxSeconds
		expect(select(2, ExpFreeze.checkFreeze(40, "1w", max - 3600, 10 ^ 9, 100))).toBe("expfreeze.error.long")
		expect(select(2, ExpFreeze.checkFreeze(40, "1h", math.huge, 10 ^ 9, 100))).toBe("expfreeze.error.long")
	end)

	it("a purchase adds to the time left; the old switch stays frozen", function()
		local now = 1_000_000
		expect(ExpFreeze.extendedUntil(nil, now, "1h")).toBe(now + 3600)
		expect(ExpFreeze.extendedUntil(now - 10, now, "6h")).toBe(now + 6 * 3600)
		expect(ExpFreeze.extendedUntil(now + 600, now, "1h")).toBe(now + 4200)
		expect(ExpFreeze.isFrozen(nil, now + 1, now)).toBe(true)
		expect(ExpFreeze.isFrozen(nil, now, now)).toBe(false)
		expect(ExpFreeze.isFrozen(true, nil, now)).toBe(true)
		expect(ExpFreeze.left(nil, nil, now)).toBe(0)
		expect((ExpFreeze.leftText(90 * 60))).toBe("expfreeze.left.hours")
		expect((ExpFreeze.leftText(3 * 86400))).toBe("expfreeze.left.days")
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
