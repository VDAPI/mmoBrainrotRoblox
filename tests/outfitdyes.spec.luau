--!strict
-- Dyes and the body B outfits (postac R11): which look a class wears decides whether a dye may be bought or put on
-- (CosmeticService.DyeRefusal: Logic/CharacterLook.bodyBOf, then Util/BodyB.takesDye).

local Test = require("./Test")
local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local HairTint = require("../src/shared/Logic/HairTint")
local OutfitDye = require("../src/shared/Logic/OutfitDye")
local OutfitDyes = require("../src/shared/Data/OutfitDyes")
local OutfitsB = require("../src/shared/Data/OutfitsB")

-- every dye: its id and its colour on a body B outfit
local function dyes(): { { id: string, dye: any, color: string } }
	local out = {}
	for _, def in Cosmetics.list do
		if def.dye then
			table.insert(out, { id = def.id, dye = def.dye, color = OutfitDye.colorOf(def.dye) })
		end
	end
	return out
end

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("dyes on body B outfits", function()
	it("finds the body B look of the worn outfit", function()
		expect(CharacterLook.bodyBOf("outfit_b_astrolog", "Mage")).toBe("astrolog")
		expect(CharacterLook.bodyBOf("outfit_b_szlachcic", "Hunter")).toBe("szlachcic")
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

	it("knows the main cloth of body B outfits only", function()
		-- an outfit without an entry has no dye map yet and takes no dye
		for id, cloth in OutfitDyes.cloth do
			expect(OutfitsB.outfits[id] ~= nil).toBe(true)
			expect(string.match(cloth, "^#%x%x%x%x%x%x$") ~= nil).toBe(true)
		end
		for id in OutfitDyes.back do
			expect(OutfitDyes.cloth[id] ~= nil).toBe(true)
		end
	end)

	it("tints softer and lighter than the swatch, never past white, and lands near the dye", function()
		-- the values tools/postac/barwniki.py (tint_of) draws the board with
		expect(OutfitDye.tint("#7A1E22")).toBe("#8D2D31")
		expect(OutfitDye.tint("#FFF2C8")).toBe("#FFF3CF")
		expect(OutfitDye.tint("#000000")).toBe("#000000")
	end)

	it("puts the worn dye into the look of a body B outfit only", function()
		local function look(outfit: string, dye: string?): any
			return CharacterLook.resolve({ classId = "Mage", outfitId = outfit, dye = dye })
		end
		expect(look("outfit_b_astrolog", "dye_crimson").bodyBTint).toBe(
			OutfitDye.tint(OutfitDye.colorOf((Cosmetics.get("dye_crimson") :: any).dye))
		)
		expect(look("outfit_b_astrolog", nil).bodyBTint).toBeNil()
		-- a kit look (body B in none of its fields) takes the dye on its colours, never on the body B map
		local kitOnly: any = table.clone((Cosmetics.get("outfit_b_astrolog") :: any).outfit)
		kitOnly.bodyB = nil
		expect(CharacterLook.resolve({ classId = "Mage", spec = kitOnly, dye = "dye_crimson" }).bodyBTint).toBeNil()
	end)

	it("keeps every two dyes apart on a body B outfit", function()
		local close: { string } = {}
		local all = dyes()
		expect(#all >= 26).toBe(true)
		for i, a in all do
			for j = i + 1, #all do
				local b = all[j]
				local d = HairTint.distance(OutfitDye.dyed(a.color), OutfitDye.dyed(b.color))
				if d < OutfitDyes.APART then
					table.insert(close, string.format("%s / %s %.1f", a.id, b.id, d))
				end
			end
		end
		expect(table.concat(close, ", ")).toBe("")
	end)

	it("gives a dye its own colour on body B only", function()
		local crimson = Cosmetics.get("dye_crimson") :: any
		expect(crimson.dye.main).toBe("#7A1E22")
		expect(OutfitDye.colorOf(crimson.dye) ~= crimson.dye.main).toBe(true)
		expect(OutfitDye.colorOf({ main = "#1F4E8C" })).toBe("#1F4E8C")
	end)

	it("keeps a red dye from the colour of blood", function()
		-- a deep pure red: hue near 0 with little blue, dark
		for _, d in dyes() do
			local r, g, b = HairTint.channels(OutfitDye.dyed(d.color))
			local blood = r < 0.62 and r > 2.2 * g and b < g * 1.12
			expect(if blood then d.id else "").toBe("")
		end
	end)

	it("tells the dyes that hardly show on an outfit", function()
		local bloodmoon = Cosmetics.get("dye_s2_bloodmoon") :: any
		local crimson = Cosmetics.get("dye_crimson") :: any
		expect(OutfitDye.same("zelazny_lord", bloodmoon.dye)).toBe(true)
		expect(OutfitDye.same("szlachcic", crimson.dye)).toBe(false)
		expect(OutfitDye.same(nil, crimson.dye)).toBe(false)
		-- a dye that shows nothing is the exception on every outfit
		for id in OutfitDyes.cloth do
			local same = 0
			for _, d in dyes() do
				if OutfitDye.same(id, d.dye) then
					same += 1
				end
			end
			expect(same <= 3).toBe(true)
		end
	end)
end)
