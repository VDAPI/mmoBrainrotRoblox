--!strict
-- 2026-12-26: the 64 outfits of the old block body, sold in the wardrobe until body B replaced them, left the game (test
-- phase, nobody had paid: no refund). A save made before may own or wear them. AccountSchema.migrate (step 15) takes
-- them out of the owned list and off everywhere an outfit is stored: the slot of before S132, worn per class by the man
-- and by the woman, and the saved looks. The class then wears its own look. The list is written out on purpose: an id
-- this server does not know may come from a newer one (a rolled back update) and stays.
-- Pure and idempotent.

local RetiredOutfits = {}

local IDS = {
	"outfit_cleric_dawn",
	"outfit_cleric_oracle",
	"outfit_cleric_pilgrim",
	"outfit_cleric_starseer",
	"outfit_cleric_warden",
	"outfit_druid",
	"outfit_ember",
	"outfit_frost",
	"outfit_hunter_dunerunner",
	"outfit_hunter_greenwarden",
	"outfit_hunter_nightstalker",
	"outfit_hunter_ranger",
	"outfit_hunter_scout",
	"outfit_hunter_tracker",
	"outfit_lc_dread_black",
	"outfit_lc_dread_frost",
	"outfit_lc_dread_warlord",
	"outfit_lc_monk_ash",
	"outfit_lc_monk_forest",
	"outfit_lc_monk_gold",
	"outfit_lc_nightlord_ash",
	"outfit_lc_nightlord_violet",
	"outfit_lc_plate_azure",
	"outfit_lc_plate_crimson",
	"outfit_lc_plate_emerald",
	"outfit_lc_plate_gold",
	"outfit_lc_plate_silver",
	"outfit_lc_priest_azure",
	"outfit_lc_priest_dusk",
	"outfit_lc_priest_gold",
	"outfit_lc_ranger_autumn",
	"outfit_lc_ranger_green",
	"outfit_lc_ranger_snow",
	"outfit_lc_rose_emerald",
	"outfit_lc_rose_frost",
	"outfit_lc_rose_pink",
	"outfit_lc_shade_ash",
	"outfit_lc_shade_crimson",
	"outfit_lc_shade_forest",
	"outfit_lc_tailcoat_noir",
	"outfit_lc_tailcoat_royal",
	"outfit_lc_wanderer_moss",
	"outfit_lc_wanderer_rust",
	"outfit_lc_winter_ice",
	"outfit_lc_winter_royal",
	"outfit_lc_winter_snow",
	"outfit_lc_wizard_crimson",
	"outfit_lc_wizard_witch",
	"outfit_mage_druid",
	"outfit_mage_ember",
	"outfit_mage_frostweave",
	"outfit_mage_scholar",
	"outfit_mage_voidcaller",
	"outfit_paladin",
	"outfit_ranger",
	"outfit_royal",
	"outfit_saint",
	"outfit_shadow",
	"outfit_warrior_berserk",
	"outfit_warrior_blackiron",
	"outfit_warrior_crimson",
	"outfit_warrior_frostborn",
	"outfit_warrior_knight",
	"outfit_warrior_vanguard",
}

local gone: { [string]: boolean } = {}
for _, id in IDS do
	gone[id] = true
end

RetiredOutfits.list = table.freeze(IDS)

function RetiredOutfits.is(id: any): boolean
	return type(id) == "string" and gone[id] == true
end

-- Takes the outfit off a map of equipped cosmetics (kind -> id).
local function undress(equipped: any)
	if type(equipped) == "table" and RetiredOutfits.is(equipped.outfit) then
		equipped.outfit = nil
	end
end

-- `data` = the saved account; broken values are left as they are.
function RetiredOutfits.strip(data: any)
	local cosmetics = data.cosmetics
	if type(cosmetics) == "table" then
		if type(cosmetics.owned) == "table" then
			for _, id in IDS do
				cosmetics.owned[id] = nil
			end
		end
		undress(cosmetics.equipped)
		for _, field in { "classOutfits", "classOutfitsF" } do
			local worn = cosmetics[field]
			if type(worn) == "table" then
				for classId, id in table.clone(worn) do
					if RetiredOutfits.is(id) then
						worn[classId] = nil
					end
				end
			end
		end
	end
	if type(data.outfits) == "table" then
		for _, set in data.outfits do
			if type(set) == "table" then
				undress(set.equipped)
			end
		end
	end
end

return table.freeze(RetiredOutfits)
