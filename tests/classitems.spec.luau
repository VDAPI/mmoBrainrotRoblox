--!strict
-- Logic/ClassItems (2026-12-28): mana potions of quests for the classes without mana.

local ClassItems = require("../src/shared/Logic/ClassItems")
local Classes = require("../src/shared/Data/Classes")
local Items = require("../src/shared/Data/Items")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("ClassItems", function()
	it("gives health for mana to a class on energy, tier for tier, and nothing else changes", function()
		for _, classId in Classes.order do
			local mana = (Classes.get(classId) :: any).resource == "mana"
			for tier = 1, 5 do
				local id = ClassItems.idFor(`potion_mana_{tier}`, classId)
				expect(id).toBe(if mana then `potion_mana_{tier}` else `potion_hp_{tier}`)
				expect(Items.get(id) ~= nil).toBe(true)
			end
			expect(ClassItems.idFor("essence_dust", classId)).toBe("essence_dust")
		end
		expect(ClassItems.idFor("potion_mana_1", nil)).toBe("potion_mana_1")
	end)

	it("leaves the quest's own table alone", function()
		local reward = { gold = 5, items = { { id = "potion_mana_1", n = 5 } } }
		local mine = ClassItems.reward(reward, "Warrior")
		expect(mine.items[1].id).toBe("potion_hp_1")
		expect(mine.gold).toBe(5)
		expect(reward.items[1].id).toBe("potion_mana_1")
		expect(ClassItems.reward(reward, "Mage")).toBe(reward)
	end)
end)
