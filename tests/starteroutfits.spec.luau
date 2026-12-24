--!strict
-- Data/StarterOutfits: the simple starting outfits of the creator (owner 2026-12-24): the class's own and four cuts of it, free,
-- each a body B look with fewer pieces, a name in both languages and a cell of its own on the tiles' sheets.

local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local Classes = require("../src/shared/Data/Classes")
local CosmeticRules = require("../src/shared/Logic/CosmeticRules")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local LookLayout = require("../src/shared/Logic/LookLayout")
local LookTileArt = require("../src/shared/Logic/LookTileArt")
local OutfitDye = require("../src/shared/Logic/OutfitDye")
local OutfitsB = require("../src/shared/Data/OutfitsB")
local StarterOutfits = require("../src/shared/Data/StarterOutfits")
local T = require("./Test")
local en = require("../src/shared/Data/Localization/en") :: { [string]: string }
local pl = require("../src/shared/Data/Localization/pl") :: { [string]: string }

T.describe("StarterOutfits", function()
	for _, classId in Classes.order do
		T.it(`{classId}: the class's own outfit first, then free ones only this class wears`, function()
			local list = StarterOutfits.of(classId)
			local class = assert(ClassLooks.get(classId))
			T.expect(#list).toBe(LookLayout.K.columnsOutfit)
			T.expect({ list[1].id, list[1].cosmetic == nil }).toEqual({ class.outfit.bodyB :: any, true })
			T.expect(StarterOutfits.byCosmetic(classId, nil)).toBe(list[1])
			for i, starter in list do
				local key = `look.outfit.{starter.id}`
				T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
				if i > 1 then
					local def = assert(Cosmetics.get(starter.cosmetic :: string), starter.id)
					T.expect({ def.price, def.free == true, def.weekly == true, def.class }).toEqual({
						0,
						true,
						false,
						classId,
					} :: { any })
					T.expect(CosmeticRules.ownsIn(def, nil)).toBe(true)
					T.expect(StarterOutfits.byCosmetic(classId, def.id)).toBe(starter)
					T.expect(pl[def.nameKey]).toBe(pl[key])
					T.expect(en[def.nameKey]).toBe(en[key])
				end
			end
		end)

		T.it(`{classId}: a cut leaves out exactly the pieces it names`, function()
			for _, starter in StarterOutfits.of(classId) do
				local base, cut = OutfitsB.outfits[starter.base], OutfitsB.outfits[starter.id]
				for _, piece in starter.off do
					local asset = `lb_{starter.base}_{piece}`
					local found = table.find(base.layers, asset) ~= nil
					for name in base.pieces do
						if string.sub(name, 1, #asset + 2) == `{asset}__` then
							found = true
							T.expect(cut.pieces[name]).toBeNil()
						end
					end
					T.expect({ asset, found }).toEqual({ asset, true })
					T.expect(table.find(cut.layers, asset)).toBeNil()
				end
				if #starter.off == 0 then
					T.expect(#cut.layers).toBe(#base.layers)
				end
				T.expect(cut.kit).toBe(base.kit)
			end
		end)
	end

	T.it("a cut is worn in its own colour, in the dye's once there is one", function()
		local function tint(outfitId: string?, dye: string?): string?
			return CharacterLook.resolve({
				classId = "Mage",
				look = ClassLooks.DEFAULT_LOOK,
				outfitId = outfitId,
				dye = dye,
				robloxAvatar = false,
			}).bodyBTint
		end
		T.expect(tint(nil, nil)).toBeNil()
		T.expect(tint("outfit_start_zielarz", nil)).toBe(OutfitDye.tint("#2F5C4A"))
		T.expect(tint("outfit_start_zielarz", "dye_crimson")).toBe(tint(nil, "dye_crimson"))
	end)

	T.it("every outfit has a cell of its own inside its sheet, clear of the tab's picture", function()
		local seen: { [string]: boolean } = {}
		for _, classId in Classes.order do
			for _, starter in StarterOutfits.of(classId) do
				local cell = assert(StarterOutfits.picture(starter.id), starter.id)
				local slot = `{cell.sheet}:{cell.x}:{cell.y}`
				T.expect(seen[slot]).toBeNil()
				seen[slot] = true
				T.expect(cell.x + cell.w <= 1024 and cell.y + cell.h <= StarterOutfits.TAB.y).toBe(true)
				T.expect(#(LookTileArt.layers(starter.id) or {})).toBe(1)
			end
		end
	end)
end)
