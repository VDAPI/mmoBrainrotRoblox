--!strict
-- Dyes and the body B outfits (postac R11): which look a class wears decides whether a dye may be bought or put on
-- (CosmeticService.DyeRefusal: Logic/CharacterLook.bodyBOf, then Util/BodyB.takesDye).

local Test = require("./Test")
local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local OutfitDye = require("../src/shared/Logic/OutfitDye")
local OutfitDyes = require("../src/shared/Data/OutfitDyes")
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

	it("knows the main cloth of every body B outfit and no other", function()
		for id in OutfitsB.outfits do
			expect(string.match(OutfitDyes.cloth[id] or id, "^#%x%x%x%x%x%x$") ~= nil).toBe(true)
		end
		for id in OutfitDyes.cloth do
			expect(OutfitsB.outfits[id] ~= nil).toBe(true)
		end
	end)

	it("tints softer and lighter than the swatch, never past white, and lands near the dye", function()
		-- the values tools/postac/barwniki.py (tint_of) draws the board with
		expect(OutfitDye.tint("#7A1E22")).toBe("#82292C")
		expect(OutfitDye.tint("#FFF2C8")).toBe("#FFF3CF")
		expect(OutfitDye.tint("#000000")).toBe("#000000")
	end)

	it("puts the worn dye into the look of a body B outfit only", function()
		local function look(outfit: string, dye: string?): any
			return CharacterLook.resolve({ classId = "Mage", outfitId = outfit, dye = dye })
		end
		expect(look("outfit_b_astrolog", "dye_crimson").bodyBTint).toBe(OutfitDye.tint("#7A1E22"))
		expect(look("outfit_b_astrolog", nil).bodyBTint).toBeNil()
		expect(look("outfit_lc_plate_azure", "dye_crimson").bodyBTint).toBeNil()
	end)

	it("tells the dyes that hardly show on an outfit", function()
		expect(OutfitDye.same("lowca_nocy", "#1A2440")).toBe(true)
		expect(OutfitDye.same("szlachcic", "#7A1E22")).toBe(false)
		expect(OutfitDye.same(nil, "#7A1E22")).toBe(false)
		-- no outfit is left with fewer than half of the dyes
		local dyes: { string } = {}
		for _, def in Cosmetics.list do
			if def.dye then
				table.insert(dyes, def.dye.main)
			end
		end
		for id in OutfitDyes.cloth do
			local shows = 0
			for _, main in dyes do
				if not OutfitDye.same(id, main) then
					shows += 1
				end
			end
			expect(shows > #dyes / 2).toBe(true)
		end
	end)
end)
