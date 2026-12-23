--!strict
-- Dyes and the body B outfits (postac R11): which look a class wears decides whether a dye may be bought or put on
-- (CosmeticService.DyeRefusal: Logic/CharacterLook.bodyBOf, then Util/BodyB.takesDye).

local Test = require("./Test")
local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local OutfitsB = require("../src/shared/Data/OutfitsB")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("dyes on body B outfits", function()
	it("finds the body B look of the worn outfit, none for a kit outfit", function()
		expect(CharacterLook.bodyBOf("outfit_b_astrolog", "Mage")).toBe("astrolog")
		expect(CharacterLook.bodyBOf("outfit_b_szlachcic", "Hunter")).toBe("szlachcic")
		expect(CharacterLook.bodyBOf("outfit_lc_plate_azure", "Warrior")).toBeNil()
	end)

	it("falls back to the class's own outfit when nothing is worn or it is another class's", function()
		local classLook = ClassLooks.get("Warrior")
		local own = if classLook then classLook.outfit.bodyB else nil
		expect(CharacterLook.bodyBOf(nil, "Warrior")).toBe(own)
		expect(CharacterLook.bodyBOf("outfit_b_astrolog", "Warrior")).toBe(own)
		expect(CharacterLook.bodyBOf(nil, nil)).toBeNil()
	end)

	it("dresses every class without a cosmetic in its own body B outfit, the kit as the fallback (R10)", function()
		for _, classId in { "Warrior", "Mage", "Cleric", "Hunter" } do
			local id = CharacterLook.bodyBOf(nil, classId) :: string
			local def = OutfitsB.outfits[id]
			expect(def ~= nil).toBe(true)
			expect(def.hair).toBe("all") -- bare head: every hairstyle shows whole
			local spec = CharacterLook.resolve({
				classId = classId,
				look = table.clone(ClassLooks.DEFAULT_LOOK) :: any,
				robloxAvatar = false,
			})
			expect(spec.bodyB).toBe(id)
			expect(spec.kit ~= nil).toBe(true)
			-- the description leaves the kit's classic clothes out on body B: it is another one than the kit's
			expect(string.find(spec.catalogKey, `|B{id}`, 1, true) ~= nil).toBe(true)
		end
	end)
end)
