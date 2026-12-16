--!strict
-- Audit R01 (mikstury P2): a bar slot is a kind; an emptied quality falls back to the nearest one carried.
local Potions = require("../src/shared/Logic/Potions")
local T = require("./Test")

local function carrying(ids: { string }): (string) -> boolean
	local set: { [string]: boolean } = {}
	for _, id in ids do
		set[id] = true
	end
	return function(id: string): boolean
		return set[id] == true
	end
end

T.describe("Potions.fallback", function()
	T.it("lists the five qualities of a resource in order", function()
		-- the alchemist's herbal potions (same resource) sit among them by tier; the shop's five keep their order
		local ids = {}
		local lastTier = 0
		for _, def in Potions.ofResource("hp") do
			T.expect((def.tier or 0) >= lastTier).toBe(true)
			lastTier = def.tier or 0
			if string.sub(def.id, 1, 7) == "potion_" then
				table.insert(ids, def.id)
			end
		end
		T.expect(ids).toEqual({ "potion_hp_1", "potion_hp_2", "potion_hp_3", "potion_hp_4", "potion_hp_5" })
	end)

	T.it("takes the nearest lower quality first, then the nearest higher", function()
		local has = carrying({ "potion_hp_1", "potion_hp_2", "potion_hp_5" })
		T.expect(Potions.fallback("potion_hp_3", "hp", 80, has)).toBe("potion_hp_2")
		T.expect(Potions.fallback("potion_hp_1", "hp", 80, carrying({ "potion_hp_2", "potion_hp_4" })))
			.toBe("potion_hp_2")
	end)

	T.it("skips qualities above the character's level", function()
		local has = carrying({ "potion_mana_4", "potion_mana_5" })
		T.expect(Potions.fallback("potion_mana_1", "mana", 20, has)).toBeNil()
		T.expect(Potions.fallback("potion_mana_1", "mana", 45, has)).toBe("potion_mana_4")
	end)

	-- walka-E: the Large potion from level 25
	T.it("an empty slot or the elixir takes the best quality carried", function()
		local has = carrying({ "potion_energy_1", "potion_energy_3" })
		T.expect(Potions.fallback(nil, "energy", 25, has)).toBe("potion_energy_3")
		T.expect(Potions.fallback("potion_full", "energy", 25, has)).toBe("potion_energy_3")
	end)

	T.it("never returns another resource or nothing carried", function()
		T.expect(Potions.fallback("potion_hp_2", "hp", 50, carrying({ "potion_mana_2" }))).toBeNil()
		T.expect(Potions.fallback("potion_hp_2", "hp", 50, carrying({ "potion_hp_2" }))).toBeNil()
	end)
end)
