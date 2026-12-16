--!strict
-- Owner 2026-12-09 ("pets could give some small % bonus, two small bonuses per pet, so they mean more than a look"):
-- the pet the account has out gives its character two small bonuses (CosmeticService's "pet" modifier source,
-- Logic/StatCalc flat points of Data/Stats). Never damage, attack speed or defence that decides a fight (most pets are
-- bought with Dragon Shards, so no pay2win): gold, loot, EXP, a little speed, a touch of crit, a resistance, cheaper
-- potions. Each pet its own pair (tests/petbonuses.spec). A new pet needs its entry here.
-- Owner 2026-12-15 (pets variant A, docs/zespol/pety/R02/LICZBY.md §1): the pair is level 1; a pet's level grows the
-- stats of its category (Data/PetLevels.GROWTH, linear to level 30, never below the pair). `atLevel` / `flatAt` give
-- the bonuses of a level (rounded to 0.1), LIMITS the most a pet may give at level 30.

local PetLevels = require("./PetLevels")

export type Bonus = { stat: string, value: number }

local BONUSES: { [string]: { Bonus } } = {
	pet_fox = { { stat = "goldBonus", value = 3 }, { stat = "dropBonus", value = 1 } },
	pet_owl = { { stat = "expBonus", value = 2 }, { stat = "critChance", value = 0.5 } },
	pet_dragon = { { stat = "expBonus", value = 2 }, { stat = "goldBonus", value = 2 } },
	pet_wisp = { { stat = "dropBonus", value = 2 }, { stat = "potionDiscount", value = 3 } },
	pet_cat = { { stat = "moveSpeed", value = 2 }, { stat = "critChance", value = 0.5 } },
	pet_frog = { { stat = "potionDiscount", value = 4 }, { stat = "resPoison", value = 3 } },
	pet_hound = { { stat = "moveSpeed", value = 2 }, { stat = "goldBonus", value = 2 } },
	pet_s1_snowfox = { { stat = "resIce", value = 3 }, { stat = "expBonus", value = 2 } },
	-- powroty/przepustka 2026-12-15: the season pass pets (no fight stat, like the shop's)
	pet_s1_snowpup = { { stat = "resIce", value = 2 }, { stat = "goldBonus", value = 2 } },
	pet_s1_icewolf = { { stat = "resIce", value = 3 }, { stat = "moveSpeed", value = 2 } },
	pet_s2_wolfpup = { { stat = "moveSpeed", value = 1 }, { stat = "dropBonus", value = 1 } },
	pet_s2_nightowl = { { stat = "expBonus", value = 1 }, { stat = "resLightning", value = 2 } },
	pet_s2_duskwolf = { { stat = "resFire", value = 3 }, { stat = "goldBonus", value = 2 } },
}

-- The stats a pet may give and the most of each (tests/petbonuses.spec).
local LIMITS: { [string]: number } = {
	goldBonus = 15,
	dropBonus = 6,
	expBonus = 8,
	moveSpeed = 10,
	critChance = 0.5,
	potionDiscount = 12,
	resPoison = 10,
	resIce = 10,
	resFire = 10,
	resLightning = 10,
	questDrop = 25,
}

local function round1(v: number): number
	return math.floor(v * 10 + 0.5) / 10
end

-- The bonuses of pet `id` at `level` (1..MAX_LEVEL): the pair's stats first, then the category's own (by name).
local function atLevel(id: string?, level: number?): { Bonus }
	local pair = if id then BONUSES[id] else nil
	if not id or not pair then
		return {}
	end
	local growth: { [string]: { number } } = PetLevels.GROWTH[id] or {}
	local n = math.clamp(math.floor(level or 1), 1, PetLevels.MAX_LEVEL)
	local t = (n - 1) / (PetLevels.MAX_LEVEL - 1)
	local out: { Bonus } = {}
	local seen: { [string]: boolean } = {}
	local function value(stat: string, v1: number): number
		local span = growth[stat]
		return if span then round1(span[1] + (span[2] - span[1]) * t) else v1
	end
	for _, b in pair do
		seen[b.stat] = true
		table.insert(out, { stat = b.stat, value = value(b.stat, b.value) })
	end
	local extra: { string } = {}
	for stat in growth do
		if not seen[stat] then
			table.insert(extra, stat)
		end
	end
	table.sort(extra)
	for _, stat in extra do
		local v = value(stat, 0)
		if v > 0 then
			table.insert(out, { stat = stat, value = v })
		end
	end
	return out
end

return table.freeze({
	byPet = BONUSES,
	LIMITS = LIMITS,
	-- the two bonuses of pet `id` ({} for none)
	get = function(id: string?): { Bonus }
		return if id then BONUSES[id] or {} else {}
	end,
	atLevel = atLevel,
	-- the flat points of pet `id` at `level` for Logic/StatCalc (nil for none)
	flatAt = function(id: string?, level: number?): { [string]: number }?
		local list = atLevel(id, level)
		if #list == 0 then
			return nil
		end
		local out: { [string]: number } = {}
		for _, b in list do
			out[b.stat] = (out[b.stat] or 0) + b.value
		end
		return out
	end,
	-- the flat points of pet `id` for Logic/StatCalc (nil for none)
	flat = function(id: string?): { [string]: number }?
		local list = if id then BONUSES[id] else nil
		if not list then
			return nil
		end
		local out: { [string]: number } = {}
		for _, b in list do
			out[b.stat] = (out[b.stat] or 0) + b.value
		end
		return out
	end,
})
