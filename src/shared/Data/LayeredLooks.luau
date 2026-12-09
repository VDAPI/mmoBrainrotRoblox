--!strict
-- Owner 2026-12-07: layered (caged) versions of the robes and the cape, modelled in Blender on Roblox's clothing cage
-- template (Graphics/blender/warstwowe.blend, its text block robes.py builds and exports them; FBX in
-- Downloads/do_wgrania/warstwowe). Imported
-- as layered clothing and kept as ReplicatedStorage.Assets.Layered.<id> (an Accessory whose Handle has a WrapLayer).
-- A character in a base class kit wears them over its body instead of the kit's rigid cloth pieces (`replaces`, Lua
-- patterns of kit piece names), so the cloth bends with the legs and arms; until the accessory is in the place, or in a
-- preview (a ViewportFrame does not fit layered clothing), the kit stays as it was. The handle's colour is the kit's
-- colour `role` (Data/ClassKits.ROLES): the texture's transparent main cell shows it, the trim and belt stay painted.
-- Looks only.

export type Item = {
	role: string, -- ClassKits.ROLES key giving the handle's colour (the outfit's colour and its dye)
	replaces: { string }, -- patterns of the kit pieces it covers
}

local LayeredLooks = {}

LayeredLooks.FOLDER = "Layered"

-- Owner 2026-12-08 (POPRAWKI1 #9, "zepsuty strój kapłana"): in the game the robes did not wrap the block body, they
-- ballooned it (a black bulk with white shreds over the cleric). Off: the base kits wear their own Blender cloth again,
-- which swings clear of the legs (Logic/ClothSway.bound). The items stay listed for a later remake.
LayeredLooks.ENABLED = false

LayeredLooks.ITEMS = table.freeze({
	mage_robe = {
		role = "cloth2",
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
			"^m_mantle",
			"^m_collar",
			"^m_sash",
			"^m_wrap",
			"^robe_mage%-", -- the robe core (Data/ClassKits.PATCH)
		},
	},
	cleric_robe = {
		role = "cloth2",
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
			"^robe_cleric%-", -- the robe core (Data/ClassKits.PATCH)
		},
	},
	hunter_coat = {
		role = "cloth2",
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
		},
	},
	cape_long = {
		role = "cloth",
		replaces = { "^w_cape" },
	},
	warrior_surcoat = {
		role = "cloth",
		replaces = {},
	},
} :: { [string]: Item })

-- The layered pieces each base kit wears (variants and NPC kits keep their rigid cloth).
LayeredLooks.BY_KIT = table.freeze({
	kit_mage = { "mage_robe" },
	kit_cleric = { "cleric_robe" },
	kit_hunter = { "hunter_coat" },
	kit_warrior = { "cape_long" },
} :: { [string]: { string } })

return table.freeze(LayeredLooks)
