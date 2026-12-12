--!strict
-- Owner 2026-12-11 ("stroje mają się dopasowywać"): the base class kits' cloth as Roblox layered clothing, modelled in
-- Blender on the game's block body (tools/layered: garments.py, build.py; FBX in Downloads/do_wgrania/stroje_warstwowe).
-- Each look is a stack of layers, one accessory each (an Accessory whose Handle has a WrapLayer, kept as
-- ReplicatedStorage.Assets.Layered.<asset> by tools/studio/sort_imports.luau after Import 3D): a layer's inner cage is
-- the outer cage of the one under it and the first one's is the block body's own cage, so Roblox fits every layer back
-- where it was modelled, on any body the sliders make, and it bends with the arms and legs. A layer's handle takes the
-- colour and the material of its kit colour role (Data/ClassKits.ROLES), so an outfit's colours and its dye show.
-- A character in a base class kit wears its look instead of the kit's rigid cloth pieces (`replaces`, Lua patterns of
-- kit piece names); until every layer of the look is in the place, and in a preview (a ViewportFrame does not fit
-- layered clothing), the kit stays as it was. Looks only.
-- (2026-12-07/08: the first robes were modelled on the clothing template's slim mannequin cage, so Roblox blew them up
-- over the block body, POPRAWKI1 #9; their assets, Layered.mage_robe and the rest, are no longer read.)

export type Layer = {
	asset: string, -- Assets.Layered.<asset>
	role: string, -- ClassKits.ROLES key: the handle's colour and material
}

export type Item = {
	layers: { Layer }, -- bottom to top
	replaces: { string }, -- patterns of the kit pieces it covers
}

local LayeredOutfits = require("./LayeredOutfits")

local LayeredLooks = {}

LayeredLooks.FOLDER = "Layered"

LayeredLooks.ENABLED = true

-- WrapLayer.Order of a look's first layer (the face's brows and lashes are 1 and 2, Util/AvatarBuild).
LayeredLooks.ORDER = 5

local ITEMS: { [string]: Item } = {
	mage_robe = {
		layers = {
			{ asset = "lc_mage_robe", role = "cloth2" },
			{ asset = "lc_mage_robe_trim", role = "cloth" },
			{ asset = "lc_mage_robe_gold", role = "gold" },
		},
		replaces = {
			"^m_tunic$",
			"^m_skirt_",
			"^m_underskirt_",
			"^m_sleeve_",
			"^m_upsleeve_",
			"^m_cuffpipe_",
			"^m_cuffrunes_",
			"^m_hempipe_",
			"^m_hemrunes_",
			"^m_sash",
			"^m_wrap",
			"^robe_mage%-", -- the robe core (Data/ClassKits.PATCH)
		},
	},
	cleric_robe = {
		layers = {
			{ asset = "lc_cleric_robe", role = "cloth2" },
			{ asset = "lc_cleric_robe_trim", role = "cloth" },
			{ asset = "lc_cleric_robe_gold", role = "gold" },
		},
		replaces = {
			"^c_tunic$",
			"^c_skirt_",
			"^c_underskirt_",
			"^c_sleeve_",
			"^c_upsleeve_",
			"^c_cuffpipe_",
			"^c_cuffstuds_",
			"^c_hempipe_",
			"^c_hemsuns_",
			"^c_belt",
			"^c_cord%d$",
			"^c_knot$",
			"^robe_cleric%-", -- the robe core (Data/ClassKits.PATCH)
		},
	},
	hunter_coat = {
		layers = {
			{ asset = "lc_hunter_coat", role = "cloth2" },
			{ asset = "lc_hunter_coat_leather", role = "leather" },
			{ asset = "lc_hunter_coat_belt", role = "darkleather" },
			{ asset = "lc_hunter_coat_metal", role = "metal" },
		},
		replaces = {
			"^h_tunic$",
			"^h_jerkin$",
			"^h_jstuds$",
			"^h_lace%d$",
			"^h_skirt_",
			"^h_sleeve_",
			"^h_upsleeve_",
			"^h_belt",
			"^h_buckle$",
			"^h_stitch$",
		},
	},
}

-- The layered looks each base kit wears (variants and NPC kits keep their rigid cloth; the warrior's cape stays a
-- swinging kit piece).
local BY_KIT: { [string]: { string } } = {
	kit_mage = { "mage_robe" },
	kit_cleric = { "cleric_robe" },
	kit_hunter = { "hunter_coat" },
}

-- owner 2026-12-12: the outfits of the pattern sheet (generated, Data/LayeredOutfits): a kit each (its capes, hoods,
-- helmets and the layers cut into rigid pieces for the wardrobe's preview) wearing its layered look
for id, item in LayeredOutfits.items do
	ITEMS[id] = { layers = item.layers, replaces = item.replaces }
end
for kit, ids in LayeredOutfits.byKit do
	BY_KIT[kit] = ids
end

LayeredLooks.ITEMS = table.freeze(ITEMS)
LayeredLooks.BY_KIT = table.freeze(BY_KIT)

return table.freeze(LayeredLooks)
