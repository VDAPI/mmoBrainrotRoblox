--!strict
-- Data/RewardOutfits (2026-12-26): the outfits won in the game on body B, each a shop outfit without some pieces, under a
-- map of its own and with one new ornament; their cosmetic ids and sources are the old ones.

local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local HeadPieces = require("../src/shared/Logic/HeadPieces")
local OutfitDye = require("../src/shared/Logic/OutfitDye")
local OutfitDyes = require("../src/shared/Data/OutfitDyes")
local OutfitsB = require("../src/shared/Data/OutfitsB")
local OutfitsK = require("../src/shared/Data/OutfitsK")
local RewardOutfits = require("../src/shared/Data/RewardOutfits")
local StarterOutfits = require("../src/shared/Data/StarterOutfits")
local T = require("./Test")
local en = require("../src/shared/Data/Localization/en") :: { [string]: string }
local pl = require("../src/shared/Data/Localization/pl") :: { [string]: string }

local function piecesOf(asset: string, set: { [string]: any }): number
	local n = 0
	for name in set do
		if string.sub(name, 1, #asset + 2) == `{asset}__` then
			n += 1
		end
	end
	return n
end

T.describe("RewardOutfits", function()
	T.it("every outfit won in the game (none for sale) wears one, for both sexes", function()
		local worn: { [string]: boolean } = {}
		for _, def in Cosmetics.list do
			if def.kind == "outfit" and def.free ~= true and def.price == 0 then
				local look = (def.outfit :: any).bodyB
				local reward = RewardOutfits.get(look)
				T.expect({ def.id, reward ~= nil and reward.cosmetic }).toEqual({ def.id, def.id } :: { any })
				T.expect({ def.id, def.obtain ~= nil, def.weekly == true, def.body == nil }).toEqual({
					def.id,
					true,
					false,
					true,
				} :: { any })
				worn[look] = true
			end
		end
		for _, reward in RewardOutfits.list do
			T.expect({ reward.id, worn[reward.id] == true }).toEqual({ reward.id, true } :: { any })
			-- tools/studio/import_dyes.luau reads only such names
			T.expect({ reward.id, string.match(reward.id, "^nag_[%l_]+$") ~= nil })
				.toEqual({ reward.id, true } :: { any })
			T.expect(StarterOutfits.get(reward.id)).toBeNil()
		end
		T.expect(#RewardOutfits.list).toBe(22)
	end)

	T.it("leaves out exactly the pieces it names, each from an outfit of its own", function()
		local bases: { [string]: boolean } = {}
		for _, reward in RewardOutfits.list do
			local base, cut = OutfitsB.outfits[reward.base], OutfitsB.outfits[reward.id]
			T.expect({ reward.base, bases[reward.base] == nil }).toEqual({ reward.base, true } :: { any })
			bases[reward.base] = true
			local layers, pieces = #base.layers, 0
			for _, piece in reward.off do
				local asset = `lb_{reward.base}_{piece}`
				local layer = table.find(base.layers, asset) ~= nil
				local found = piecesOf(asset, base.pieces)
				T.expect({ asset, layer or found > 0 }).toEqual({ asset, true } :: { any })
				layers -= if layer then 1 else 0
				pieces += found
				T.expect({ asset, table.find(cut.layers, asset) == nil }).toEqual({ asset, true } :: { any })
				for _, set in { cut.pieces, cut.rigid, cut.swing or {} } :: { { [string]: any } } do
					T.expect({ asset, piecesOf(asset, set) }).toEqual({ asset, 0 } :: { any })
				end
			end
			T.expect({ reward.id, #cut.layers }).toEqual({ reward.id, layers } :: { any })
			local left = 0
			for name in base.pieces do
				left += if cut.pieces[name] then 1 else 0
			end
			local all = 0
			for _ in base.pieces do
				all += 1
			end
			T.expect({ reward.id, left }).toEqual({ reward.id, all - pieces } :: { any })
			for name in cut.rigid do
				T.expect({ name, cut.pieces[name] ~= nil }).toEqual({ name, true } :: { any })
			end
			for name in cut.swing or {} do
				T.expect({ name, cut.rigid[name] }).toEqual({ name, true } :: { any })
			end
			T.expect(cut.kit).toBe(base.kit)
		end
	end)

	T.it("brings its ornament, no light of the shop outfit and all of the hair", function()
		for _, reward in RewardOutfits.list do
			local cut = OutfitsB.outfits[reward.id]
			T.expect(cut.ornament).toEqual({
				kit = `kb_{reward.id}`,
				piece = `lb_{reward.id}_ozdoba__UpperTorso`,
				part = "UpperTorso",
			})
			T.expect({ reward.id, cut.glow == nil and cut.glows == nil }).toEqual({ reward.id, true } :: { any })
			T.expect({ reward.id, HeadPieces.hairMode(reward.id) }).toEqual({ reward.id, "all" })
			T.expect(OutfitsB.outfits[reward.base].ornament).toBeNil()
		end
	end)

	T.it(
		"the bosses' outfits lose the lantern, the scarf's ends and the hood with the pieces they leave out",
		function()
			-- 2026-12-27: what hangs on a left-out piece in the shop outfit, for both sexes
			for id, piece in
				{
					nag_smok_wojownik = "lb_rycerz_zmierzchu_latarnia__Cape1",
					nag_smok_lowca = "lb_cien_koniecl__SzalL1",
				}
			do
				local reward = assert(RewardOutfits.get(id), id)
				T.expect({ piece, OutfitsB.outfits[reward.base].rigid[piece] }).toEqual({ piece, true } :: { any })
				T.expect({ piece, OutfitsB.outfits[id].pieces[piece] }).toEqual({ piece, nil } :: { any })
			end
			for _, id in { "nag_smok_wojownik", "nag_smok_mag", "nag_smok_kaplan", "nag_smok_lowca" } do
				local cut = OutfitsB.outfits[id]
				T.expect({ id, next(cut.rigid), cut.swing, cut.hood }).toEqual({ id } :: { any })
			end
		end
	)

	T.it("a woman wears the woman's cut of the outfit it is cut from, unlit too", function()
		for _, reward in RewardOutfits.list do
			local cut = OutfitsK.of(reward.id)
			T.expect({ reward.id, cut ~= nil }).toEqual({ reward.id, true } :: { any })
			if cut then
				T.expect({ reward.id, cut.glow == nil and cut.glows == nil }).toEqual({ reward.id, true } :: { any })
				T.expect(cut.swing).toEqual(OutfitsK.outfits[reward.base].swing)
			end
		end
		T.expect((OutfitsK.of("zakon_lampy") :: any).glows ~= nil).toBe(true)
		-- K04: the shop outfits three of them are cut from stay men only
		for _, id in { "outfit_b_zelazny_lord", "outfit_lc_nightlord_black", "outfit_b_szlachcic" } do
			T.expect({ id, assert(Cosmetics.get(id), id).body }).toEqual({ id, "m" } :: { any })
		end
	end)

	T.it("is worn in its own colour, in the dye's once there is one", function()
		for _, reward in RewardOutfits.list do
			local def = assert(Cosmetics.get(reward.cosmetic), reward.cosmetic)
			local function look(dye: string?): CharacterLook.LookSpec
				return CharacterLook.resolve({
					classId = def.class or "Mage",
					look = ClassLooks.DEFAULT_LOOK,
					outfitId = def.id,
					dye = dye,
					robloxAvatar = false,
				})
			end
			T.expect({ look(nil).bodyB, look(nil).bodyBTint }).toEqual({ reward.id, OutfitDye.tint(reward.cloth) })
			T.expect(look("dye_crimson").bodyBTint)
				.toBe(OutfitDye.tint(OutfitDye.colorOf((Cosmetics.get("dye_crimson") :: any).dye)))
			T.expect(OutfitDyes.cloth[reward.id]).toBe(reward.cloth)
		end
	end)

	T.it("shares its name with no other outfit", function()
		for _, reward in RewardOutfits.list do
			for _, def in Cosmetics.list do
				if def.kind == "outfit" and def.id ~= reward.cosmetic then
					for _, texts in { pl, en } do
						T.expect({ def.id, texts[def.nameKey] ~= texts[`cosmetic.{reward.cosmetic}`] }).toEqual({
							def.id,
							true,
						} :: { any })
					end
				end
			end
		end
	end)
end)
