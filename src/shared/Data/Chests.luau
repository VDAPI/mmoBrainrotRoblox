--!strict
-- Chests of the Dragon Shop (owner 2026-12-25: "different chests for the currency, better and worse things, more
-- currency, skins, effects, and a preview of what can drop"). Bought for Dragon Shards, so every one is a Roblox "paid
-- random item" (docs production/monetization/paid-random-items): the window lists every outcome with its chance before
-- the purchase (Logic/Chests.outcomes), a restricted player cannot buy one, and no outcome is worth nothing.
-- A chest is a list of groups, the plainest first: `weight` = the group's share, split evenly between its rewards. The
-- share of a group with nothing left for the player goes to the nearest plainer one, never up to the best things. To change what drops,
-- edit the groups only; the window, the odds and the server read them from here. Allowed on purpose (tests/chests.spec):
--   shop  the goods of a Dragon Shop entry (Data/Products), only of the kinds in Logic/Chests.SHOP_KINDS; never the
--         entries with a daily limit that guards item power (protection scroll, smith's stones)
--   pool  cosmetics on sale of these kinds priced min..max; what the player owns or could not use is left out
-- Never Dragon Shards (winning the currency that was paid is a wager, not a purchase; gold instead) and never
-- equipment (no pay-to-win).

export type Reward = { shop: string }
export type Pool = { kinds: { string }, min: number, max: number }
export type Group = {
	id: string, -- text premium.chest.group.<id>
	weight: number, -- percent; the groups of a chest add up to 100
	tier: number, -- 1..5, the colour (Data/Rarities ids)
	rewards: { Reward }?,
	pool: Pool?,
}
export type Chest = {
	key: string, -- texts premium.chest.<key>, .short
	price: number, -- Dragon Shards
	dailyLimit: number, -- per account and UTC day
	tier: number, -- the colour of its gem and light (Data/Rarities ids)
	-- its own colours over the loot chest's (Logic/LootShapes.PALETTE keys)
	paint: { [string]: string },
	trim: string?, -- "bow" | "horns" (Logic/LootShapes.trim); such a chest holds no gold, so its model shows none
	groups: { Group },
}

local LIST: { Chest } = {
	{
		key = "chest_traveler",
		price = 50,
		dailyLimit = 2,
		tier = 2,
		paint = {},
		groups = {
			{ id = "goldSmall", weight = 30, tier = 1, rewards = { { shop = "gold_small" } } },
			{ id = "goldMedium", weight = 10, tier = 1, rewards = { { shop = "gold_medium" } } },
			{ id = "comfort", weight = 30, tier = 2, rewards = { { shop = "autopotion_1d" }, { shop = "hunt_1h" } } },
			{
				id = "trinkets",
				weight = 16,
				tier = 2,
				pool = { kinds = { "emote", "title", "frame" }, min = 50, max = 120 },
			},
			{ id = "elixirs", weight = 8, tier = 3, rewards = { { shop = "potion_full_5" } } },
			{
				id = "scrolls",
				weight = 6,
				tier = 3,
				rewards = { { shop = "scroll_oblivion" }, { shop = "scroll_skillreset" } },
			},
		},
	},
	{
		key = "chest_merchant",
		price = 120,
		dailyLimit = 1,
		tier = 3,
		paint = { wood = "#5E2A20", woodLid = "#6E3326", woodDark = "#3E1A14", iron = "#A87B3E", brass = "#D9B163" },
		groups = {
			{ id = "goldMedium", weight = 10, tier = 1, rewards = { { shop = "gold_medium" } } },
			{ id = "hunt", weight = 20, tier = 1, rewards = { { shop = "hunt_1h" } } },
			{ id = "elixirs", weight = 20, tier = 2, rewards = { { shop = "potion_full_5" } } },
			{
				id = "scrolls",
				weight = 20,
				tier = 2,
				rewards = { { shop = "scroll_oblivion" }, { shop = "scroll_skillreset" }, { shop = "scroll_unbind" } },
			},
			{
				id = "looksSmall",
				weight = 16,
				tier = 3,
				pool = { kinds = { "emote", "title", "frame", "trail" }, min = 100, max = 300 },
			},
			{ id = "goldLarge", weight = 5, tier = 3, rewards = { { shop = "gold_large" } } },
			{
				id = "supplies",
				weight = 9,
				tier = 4,
				rewards = { { shop = "potion_full_20" }, { shop = "hunt_5h" }, { shop = "autopotion_7d" } },
			},
		},
	},
	{
		key = "chest_tailor",
		price = 250,
		dailyLimit = 10,
		tier = 4,
		paint = { wood = "#3A3566", woodLid = "#464080", woodDark = "#252145", iron = "#AEB6C4", brass = "#D5DBE6" },
		trim = "bow",
		groups = {
			{ id = "elixirs", weight = 10, tier = 1, rewards = { { shop = "potion_full_5" } } },
			{
				id = "trinkets",
				weight = 34,
				tier = 1,
				pool = { kinds = { "emote", "title", "frame" }, min = 100, max = 300 },
			},
			{
				id = "effects",
				weight = 32,
				tier = 2,
				pool = { kinds = { "trail", "levelup", "weapon", "light" }, min = 250, max = 500 },
			},
			{ id = "outfits", weight = 20, tier = 3, pool = { kinds = { "outfit" }, min = 300, max = 700 } },
			{ id = "outfitsMaster", weight = 4, tier = 5, pool = { kinds = { "outfit" }, min = 1200, max = 1800 } },
		},
	},
	{
		key = "chest_dragon",
		price = 600,
		dailyLimit = 10,
		tier = 5,
		paint = { wood = "#241F24", woodLid = "#7A1A1C", woodDark = "#151216", iron = "#C79A3C", brass = "#F0CB6A" },
		trim = "horns",
		groups = {
			{ id = "supplies", weight = 8, tier = 1, rewards = { { shop = "potion_full_20" }, { shop = "hunt_5h" } } },
			{ id = "effects", weight = 10, tier = 2, pool = { kinds = { "weapon", "levelup" }, min = 400, max = 500 } },
			{ id = "outfits", weight = 20, tier = 3, pool = { kinds = { "outfit" }, min = 500, max = 700 } },
			{
				id = "companions",
				weight = 34,
				tier = 3,
				pool = { kinds = { "pet", "aura", "light" }, min = 500, max = 900 },
			},
			{ id = "mountLooks", weight = 8, tier = 3, pool = { kinds = { "mountskin" }, min = 500, max = 1100 } },
			{ id = "outfitsMaster", weight = 17, tier = 4, pool = { kinds = { "outfit" }, min = 1200, max = 1800 } },
			{ id = "dragonPet", weight = 3, tier = 5, pool = { kinds = { "pet" }, min = 1200, max = 1200 } },
		},
	},
}

local byKey: { [string]: Chest } = {}
for _, chest in LIST do
	byKey[chest.key] = chest
end

-- The reworked outfits next to the `outfit_b_` ones. The other old outfits leave the game soon (wardrobe thread,
-- 2026-12-25), so a chest never gives them; once Data/Cosmetics marks those itself (`retiring`), this list goes.
local REWORKED: { [string]: boolean } = {
	outfit_warrior_bannerlord = true,
	outfit_cleric_inquisitor = true,
	outfit_cleric_dawnguard = true,
	outfit_hunter_wolfpelt = true,
	outfit_mage_warlock = true,
	outfit_mage_autumn = true,
	outfit_lc_wizard_star = true,
	outfit_lc_shade_night = true,
	outfit_lc_tailcoat_count = true,
	outfit_lc_nightlord_black = true,
	outfit_lc_wanderer_indigo = true,
	outfit_lc_rose_starry = true,
}

return table.freeze({
	list = LIST,
	-- whether the outfit `id` stays in the game
	outfitStays = function(id: string): boolean
		return REWORKED[id] == true or string.sub(id, 1, 9) == "outfit_b_"
	end,
	get = function(key: string): Chest?
		return byKey[key]
	end,
})
