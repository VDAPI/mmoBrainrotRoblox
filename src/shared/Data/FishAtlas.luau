--!strict
-- The Fish Atlas and the anglers' orders (owner 2026-12-16, round lowienie-R02, docs/zespol/lowienie/R02, mockups in
-- art/zespol/lowienie/): every fish has a weight range (a catch rolls its kilograms, big ones rare), the atlas keeps
-- the count and the record per species (Logic/FishAtlas) and a complete spot unlocks its title (Data/Titles, req.kind
-- "fishAtlas"; no stats). The Master Angler gives 3 orders a day (Logic/FishOrders): fish (or a plain find) from
-- waters the character's rod reaches, paid in gold and essence dust, never EXP nor a currency of its own.

export type Size = { min: number, max: number } -- kilograms

local FishAtlas = {}

-- Weight range per species (kilograms). The roll is min + (max - min) * u^SIZE_SKEW, rounded to 0.1 kg.
FishAtlas.SIZES = table.freeze({
	fish_carp = table.freeze({ min = 0.6, max = 4.2 }),
	fish_pike = table.freeze({ min = 1.2, max = 9.5 }),
	fish_eel = table.freeze({ min = 0.4, max = 3.6 }),
	fish_magmafin = table.freeze({ min = 1.0, max = 6.5 }),
	fish_icefin = table.freeze({ min = 0.8, max = 5.8 }),
	fish_goldfin = table.freeze({ min = 0.5, max = 3.2 }),
	fish_mackerel = table.freeze({ min = 0.3, max = 2.4 }),
	fish_cod = table.freeze({ min = 1.5, max = 12.0 }),
	fish_cuttlefish = table.freeze({ min = 0.5, max = 4.0 }),
	fish_mistshark = table.freeze({ min = 8.0, max = 45.0 }),
	fish_lanternfish = table.freeze({ min = 0.4, max = 3.0 }),
	fish_emberscale = table.freeze({ min = 2.0, max = 14.0 }),
	fish_icecatfish = table.freeze({ min = 3.0, max = 22.0 }),
	fish_oldwhisker = table.freeze({ min = 12.0, max = 38.0 }),
	fish_mistking = table.freeze({ min = 40.0, max = 160.0 }),
	fish_cinderwyrm = table.freeze({ min = 25.0, max = 90.0 }),
	fish_frostjaw = table.freeze({ min = 30.0, max = 110.0 }),
} :: { [string]: Size })
FishAtlas.SIZE_SKEW = 2
-- Size stars by the place in the range: 1 star below STAR2, 2 below STAR3, else 3.
FishAtlas.STAR2 = 0.5
FishAtlas.STAR3 = 0.85

-- The title for a complete spot (every species of the spot caught anywhere), in the atlas's order (by level).
FishAtlas.SPOTS = table.freeze({ "meadows", "coast_bay", "coast_deep", "duskwood", "ashen", "frostpeak" })
FishAtlas.TITLES = table.freeze({
	meadows = "atlas_meadows",
	coast_bay = "atlas_coast_bay",
	coast_deep = "atlas_coast_deep",
	duskwood = "atlas_duskwood",
	ashen = "atlas_ashen",
	frostpeak = "atlas_frostpeak",
} :: { [string]: string })

-- Orders --------------------------------------------------------------------------------------------------------
FishAtlas.ORDERS = 3
FishAtlas.ORDER_SWAPS = 1 -- free swaps a day
-- Who orders (a Locale name fishorder.who.<id> and a place fishorder.where.<id>); finds go to the matching trade.
FishAtlas.CUSTOMERS = table.freeze({ "cook", "innkeeper", "alchemist", "jeweler", "smoker" })
FishAtlas.FIND_CUSTOMER = table.freeze({
	find_pearl = "jeweler",
	find_ink = "alchemist",
	find_reedroot = "alchemist",
} :: { [string]: string })
-- The finds an order may ask for (plain items only: no chests, no rare-material shards).
FishAtlas.ORDER_FINDS = table.freeze({ "find_reedroot", "find_pearl", "find_ink" })
-- How many by rarity (fish rarity 1..4; finds count as FIND_RARITY); legendary fish (5) are never ordered.
FishAtlas.ORDER_COUNT = table.freeze({ { 5, 8 }, { 3, 6 }, { 2, 4 }, { 1, 2 } } :: { { number } })
FishAtlas.FIND_RARITY = 4
FishAtlas.ORDER_MAX_RARITY = 4
-- Reward: gold = item sell price x n x GOLD_MUL (at least GOLD_MIN), dust = DUST_PER_RARITY x rarity (+1 per 3 items).
FishAtlas.GOLD_MUL = 3
FishAtlas.GOLD_MIN = 60
FishAtlas.DUST_PER_RARITY = 2
FishAtlas.DUST_ITEM = "essence_dust"
-- Only the spots up to the character's level + LEVEL_AHEAD (GatherNodes level of the spot).
FishAtlas.LEVEL_AHEAD = 5

return table.freeze(FishAtlas)
