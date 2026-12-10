--!strict
-- Fish per fishing spot (DESIGN §12). The server rolls the fish when the bobber bites; the minigame uses
-- its difficulty: `zone` = green zone width (fraction of the bar), `speed` = indicator sweeps per second.
-- After every hit the zone shrinks by ZONE_SHRINK and the indicator speeds up by SPEED_UP.
-- Owner 2026-12-10 ("łowienie ryb jest zbyt trudne"): zones x1.6 wider, the indicator x0.55 slower, a hit narrows and
-- speeds up far less, and MISSES misses are forgiven before the fish escapes (the client counts them; the server only
-- needs all HITS within TIME_LIMIT).

export type FishEntry = {
	id: string,
	weight: number,
	rarity: number, -- 1..5, colours the result
	zone: number,
	speed: number,
}

export type Spot = {
	fish: { FishEntry },
	chestChance: number,
}

local spots: { [string]: Spot } = {
	meadows = {
		chestChance = 0.02,
		fish = {
			{ id = "fish_carp", weight = 65, rarity = 1, zone = 0.42, speed = 0.39 },
			{ id = "fish_pike", weight = 30, rarity = 2, zone = 0.35, speed = 0.47 },
			{ id = "fish_goldfin", weight = 2, rarity = 5, zone = 0.22, speed = 0.66 },
		},
	},
	duskwood = {
		chestChance = 0.03,
		fish = {
			{ id = "fish_pike", weight = 50, rarity = 2, zone = 0.35, speed = 0.5 },
			{ id = "fish_eel", weight = 40, rarity = 3, zone = 0.29, speed = 0.55 },
			{ id = "fish_goldfin", weight = 3, rarity = 5, zone = 0.21, speed = 0.72 },
		},
	},
	ashen = {
		chestChance = 0.03,
		fish = {
			{ id = "fish_eel", weight = 40, rarity = 3, zone = 0.29, speed = 0.58 },
			{ id = "fish_magmafin", weight = 50, rarity = 3, zone = 0.26, speed = 0.63 },
			{ id = "fish_goldfin", weight = 3, rarity = 5, zone = 0.19, speed = 0.77 },
		},
	},
	frostpeak = {
		chestChance = 0.04,
		fish = {
			{ id = "fish_magmafin", weight = 30, rarity = 3, zone = 0.26, speed = 0.66 },
			{ id = "fish_icefin", weight = 60, rarity = 4, zone = 0.22, speed = 0.72 },
			{ id = "fish_goldfin", weight = 4, rarity = 5, zone = 0.18, speed = 0.83 },
		},
	},
}

-- Weighted pick with a roll in [0, 1).
local function pick(spot: Spot, roll: number): FishEntry
	local total = 0
	for _, fish in spot.fish do
		total += fish.weight
	end
	local target = roll * total
	for _, fish in spot.fish do
		target -= fish.weight
		if target < 0 then
			return fish
		end
	end
	return spot.fish[#spot.fish]
end

return table.freeze({
	spots = spots,
	get = function(spotId: string): Spot?
		return spots[spotId]
	end,
	pick = pick,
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
	-- Treasure chest: gold = level x CHEST_GOLD, plus essences.
	CHEST_GOLD = 15,
	CHEST_LOOT = {
		{ id = "essence_dust", min = 3, max = 6, chance = 1 },
		{ id = "essence_shard", min = 1, max = 1, chance = 0.35 },
		{ id = "essence_crystal", min = 1, max = 1, chance = 0.05 },
	},
})
