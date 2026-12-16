--!strict
-- audyt-plecak2 (R01 ikony P1 + P4): the slot's bottom-left plaque (Logic/ItemBadge).

local ItemBadge = require("../src/shared/Logic/ItemBadge")
local Items = require("../src/shared/Data/Items")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("ItemBadge", function()
	it("equipment shows its tier", function()
		expect(ItemBadge.of("sword1h_30")).toBe("30")
		expect(ItemBadge.of("ring_30")).toBe("30")
		expect(ItemBadge.of("sword1h_1")).toBe("1")
	end)

	it("potions and blessings show their level in Roman numerals", function()
		expect(ItemBadge.of("potion_hp_1")).toBe("I")
		expect(ItemBadge.of("potion_mana_4")).toBe("IV")
		expect(ItemBadge.of("potion_energy_5")).toBe("V")
		expect(ItemBadge.of("blessing_warrior_3")).toBe("III")
	end)

	it("everlasting stones show the infinity sign, one-use stones and the rest nothing", function()
		expect(ItemBadge.of("stone_return_perm")).toBe("∞")
		expect(ItemBadge.of("stone_return")).toBeNil()
		expect(ItemBadge.of("essence_dust")).toBeNil()
		expect(ItemBadge.of("nope")).toBeNil()
		expect(ItemBadge.of(nil)).toBeNil()
	end)

	it("every item gets at most a 3-character plaque", function()
		for _, def in Items.byId do
			local text = ItemBadge.of(def)
			if text then
				expect({ def.id, utf8.len(text) :: number <= 3 }).toEqual({ def.id, true })
			end
		end
	end)
end)

return nil
