--!strict
-- Owner 2026-12-09 ("pets could give some small % bonus, two small bonuses per pet, so they mean more than a look"):
-- the pet the account has out gives its character two small bonuses (CosmeticService's "pet" modifier source,
-- Logic/StatCalc flat points of Data/Stats). Never damage, attack speed or defence that decides a fight (most pets are
-- bought with Dragon Shards, so no pay2win): gold, loot, EXP, a little speed, a touch of crit, a resistance, cheaper
-- potions. Each pet its own pair (tests/petbonuses.spec). A new pet needs its entry here.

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
	goldBonus = 3,
	dropBonus = 2,
	expBonus = 2,
	moveSpeed = 2,
	critChance = 0.5,
	potionDiscount = 4,
	resPoison = 3,
	resIce = 3,
	resFire = 3,
	resLightning = 3,
}

return table.freeze({
	byPet = BONUSES,
	LIMITS = LIMITS,
	-- the two bonuses of pet `id` ({} for none)
	get = function(id: string?): { Bonus }
		return if id then BONUSES[id] or {} else {}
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
