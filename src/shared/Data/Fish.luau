--!strict
-- Fish per fishing spot (DESIGN §12). The server rolls the fish when the bobber bites; the minigame uses
-- its difficulty: `zone` = green zone width (fraction of the bar), `speed` = indicator sweeps per second.
-- After every hit the zone shrinks by ZONE_SHRINK and the indicator speeds up by SPEED_UP.
-- Owner 2026-12-10 ("łowienie ryb jest zbyt trudne"): zones x1.6 wider, the indicator x0.55 slower, a hit narrows and
-- speeds up far less, and MISSES misses are forgiven before the fish escapes (the client counts them; the server only
-- needs all HITS within TIME_LIMIT).
-- Owner 2026-12-15 (round lowienie-R01, variant B "Żywe łowiska", docs/zespol/lowienie/R01/PROJEKT.md): every spot has
-- a water type; a rod that reaches that water (Data/Rods) also catches the spot's `deep` fish and, with FIND_BASE +
-- the rod's luck (percentage points), a find of the spot (`finds`) instead of a fish. Every rod keeps today's `fish`
-- and chests everywhere. Shoals (Services/ShoalService) make one spot bite faster, double its finds and may give its
-- water's legendary fish. Rare-material shards are capped per character per day (SHARD_DAILY).

export type Water = "fresh" | "coastal" | "deep" | "lava" | "ice"

export type FishEntry = {
	id: string,
	weight: number,
	rarity: number, -- 1..5, colours the result
	zone: number,
	speed: number,
}

-- A find: an item (n from min..max) or a chest (`chest = true`: the chest loot + gold). `shard` = counts against
-- SHARD_DAILY (a rolled shard over the cap falls back to the next roll without shards).
export type Find = {
	id: string,
	weight: number,
	min: number,
	max: number,
	chest: boolean?,
	shard: boolean?,
}

export type Spot = {
	water: Water,
	fish: { FishEntry }, -- every rod
	deep: { FishEntry }?, -- only a rod that reaches the water
	finds: { Find }, -- only a rod that reaches the water
	legendary: FishEntry, -- shoals only, a rod that reaches the water
	chestChance: number,
}

local function find(id: string, weight: number, min: number?, max: number?): Find
	return { id = id, weight = weight, min = min or 1, max = max or min or 1 }
end

local LEGEND_ZONE, LEGEND_SPEED = 0.17, 0.85
local function legend(id: string): FishEntry
	return { id = id, weight = 1, rarity = 5, zone = LEGEND_ZONE, speed = LEGEND_SPEED }
end

local spots: { [string]: Spot } = {
	meadows = {
		water = "fresh",
		chestChance = 0.02,
		fish = {
			{ id = "fish_carp", weight = 65, rarity = 1, zone = 0.42, speed = 0.39 },
			{ id = "fish_pike", weight = 30, rarity = 2, zone = 0.35, speed = 0.47 },
			{ id = "fish_goldfin", weight = 2, rarity = 5, zone = 0.22, speed = 0.66 },
		},
		-- Blessings (Recipes: the reed root stands in for the Meadowsweet) and upgrades
		finds = { find("find_reedroot", 60, 1, 2), find("essence_dust", 40, 2, 3) },
		legendary = legend("fish_oldwhisker"),
	},
	duskwood = {
		water = "fresh",
		chestChance = 0.03,
		fish = {
			{ id = "fish_pike", weight = 50, rarity = 2, zone = 0.35, speed = 0.5 },
			{ id = "fish_eel", weight = 40, rarity = 3, zone = 0.29, speed = 0.55 },
			{ id = "fish_goldfin", weight = 3, rarity = 5, zone = 0.21, speed = 0.72 },
		},
		-- the Witch Marsh's drowned charms (Legendary jewellery part of the Duskwood) and ectoplasm (Rare blessings)
		finds = { find("witch_charm", 25), find("ectoplasm", 45, 1, 2), find("essence_dust", 30, 2, 4) },
		legendary = legend("fish_oldwhisker"),
	},
	-- Wybrzeże Mgieł (docs/zespol/swiat/PLAN.md v3): the bay by the river mouth and the deep water off the pier, the
	-- lighthouse rocks and the smugglers' wreck. The region is built in stage S2; its nodes (fishing_coast_bay,
	-- fishing_coast_deep) are placed by the coast's generator.
	coast_bay = {
		water = "coastal",
		chestChance = 0.03,
		fish = {
			{ id = "fish_carp", weight = 40, rarity = 1, zone = 0.42, speed = 0.42 },
			{ id = "fish_mackerel", weight = 55, rarity = 2, zone = 0.36, speed = 0.48 },
			{ id = "fish_goldfin", weight = 3, rarity = 5, zone = 0.21, speed = 0.7 },
		},
		deep = { { id = "fish_cod", weight = 60, rarity = 2, zone = 0.34, speed = 0.5 } },
		-- pearls for the jeweller's rings and necklaces (Data/Crafting: a pearl for a monster part, half at most)
		finds = { find("find_pearl", 70), find("essence_dust", 30, 2, 4) },
		legendary = legend("fish_mistking"),
	},
	coast_deep = {
		water = "deep",
		chestChance = 0.03,
		fish = {
			{ id = "fish_mackerel", weight = 60, rarity = 2, zone = 0.36, speed = 0.5 },
			{ id = "fish_cod", weight = 35, rarity = 2, zone = 0.34, speed = 0.52 },
			{ id = "fish_goldfin", weight = 3, rarity = 5, zone = 0.2, speed = 0.74 },
		},
		deep = {
			{ id = "fish_cuttlefish", weight = 45, rarity = 3, zone = 0.3, speed = 0.56 },
			{ id = "fish_mistshark", weight = 35, rarity = 3, zone = 0.27, speed = 0.62 },
			{ id = "fish_lanternfish", weight = 20, rarity = 4, zone = 0.24, speed = 0.68 },
		},
		-- black pearls (Legendary jewellery), cuttlefish ink (Scroll of Protection), the wreck's chests
		finds = {
			{ id = "find_black_pearl", weight = 25, min = 1, max = 1 },
			find("find_ink", 45),
			{ id = "wreck_chest", weight = 30, min = 1, max = 1, chest = true },
		},
		legendary = legend("fish_mistking"),
	},
	ashen = {
		water = "lava",
		chestChance = 0.03,
		fish = {
			{ id = "fish_eel", weight = 40, rarity = 3, zone = 0.29, speed = 0.58 },
			{ id = "fish_magmafin", weight = 50, rarity = 3, zone = 0.26, speed = 0.63 },
			{ id = "fish_goldfin", weight = 3, rarity = 5, zone = 0.19, speed = 0.77 },
		},
		deep = { { id = "fish_emberscale", weight = 45, rarity = 4, zone = 0.24, speed = 0.68 } },
		-- ember shards (5 = Ember Heart at the alchemist), golem cores (Legendary jewellery), essence shards
		finds = {
			{ id = "find_ember_shard", weight = 30, min = 1, max = 1, shard = true },
			find("golem_core", 35),
			find("essence_shard", 35),
		},
		legendary = legend("fish_cinderwyrm"),
	},
	frostpeak = {
		water = "ice",
		chestChance = 0.04,
		fish = {
			{ id = "fish_magmafin", weight = 30, rarity = 3, zone = 0.26, speed = 0.66 },
			{ id = "fish_icefin", weight = 60, rarity = 4, zone = 0.22, speed = 0.72 },
			{ id = "fish_goldfin", weight = 4, rarity = 5, zone = 0.18, speed = 0.83 },
		},
		deep = { { id = "fish_icecatfish", weight = 45, rarity = 4, zone = 0.22, speed = 0.74 } },
		-- frost shards (5 = Frost Core), harpy plumes (Legendary jewellery), frozen chests
		finds = {
			{ id = "find_frost_shard", weight = 30, min = 1, max = 1, shard = true },
			find("harpy_plume", 35),
			{ id = "frozen_chest", weight = 35, min = 1, max = 1, chest = true },
		},
		legendary = legend("fish_frostjaw"),
	},
}

-- Weighted pick with a roll in [0, 1) from any list with `weight`.
local function pickFrom<T>(list: { T }, roll: number): T
	local total = 0
	for _, entry in list do
		total += (entry :: any).weight
	end
	local target = roll * total
	for _, entry in list do
		target -= (entry :: any).weight
		if target < 0 then
			return entry
		end
	end
	return list[#list]
end

-- A spot's fish for every rod.
local function pick(spot: Spot, roll: number): FishEntry
	return pickFrom(spot.fish, roll)
end

return table.freeze({
	spots = spots,
	get = function(spotId: string): Spot?
		return spots[spotId]
	end,
	pick = pick,
	pickFrom = pickFrom,
	HITS = 3,
	MISSES = 2, -- owner 2026-12-10: forgiven misses (the next one lets the fish go)
	ZONE_SHRINK = 0.9,
	SPEED_UP = 1.08,
	-- Bite delay range (s, counted from the bobber landing) and how long the player has to finish the minigame after
	-- the bite.
	BITE_MIN = 2.5,
	BITE_MAX = 6,
	TIME_LIMIT = 20,
	-- Owner 2026-12-10 (the rod in the hand, Logic/FishPose): the cast takes CAST_SECONDS before the bobber floats (it
	-- lands at CAST_LAND of them), the reel after the end REEL_SECONDS; CAST_RANGE = the farthest a click on the water
	-- may cast (studs from the player), POND_RANGE = how far from the spot's buoys that water may be.
	CAST_SECONDS = 1.0,
	CAST_LAND = 0.85,
	REEL_SECONDS = 1.2,
	CAST_RANGE = 22,
	POND_RANGE = 20,
	-- Fastest plausible minigame: three hits need at least this many seconds after the bite.
	MIN_DURATION = 0.6,
	-- Finds (owner 2026-12-15, variant B): the base chance of a find instead of a fish when the rod reaches the water
	-- (+ the rod's luck in percentage points), the shoal's multipliers, the legendary fish's chance in a shoal and the
	-- daily cap of rare-material shards per character (5 shards = 1 rare material at the alchemist).
	FIND_BASE = 0.10,
	FIND_MAX = 0.35,
	SHOAL_FIND_MUL = 2,
	SHOAL_BITE_MUL = 0.5,
	SHOAL_LEGEND = 0.01,
	SHARD_DAILY = 3,
	-- shoals: one on a server every SHOAL_EVERY_MIN..MAX minutes, for SHOAL_MINUTES (Services/ShoalService)
	SHOAL_EVERY_MIN = 40,
	SHOAL_EVERY_MAX = 60,
	SHOAL_MINUTES = 8,
	-- Treasure chest: gold = level x CHEST_GOLD, plus essences.
	CHEST_GOLD = 15,
	CHEST_LOOT = {
		{ id = "essence_dust", min = 3, max = 6, chance = 1 },
		{ id = "essence_shard", min = 1, max = 1, chance = 0.35 },
		{ id = "essence_crystal", min = 1, max = 1, chance = 0.05 },
	},
})
