--!strict
-- Pet levels (owner 2026-12-15, variant A "Companion from the fight", docs/zespol/pety/R02/LICZBY.md §1, §3): every
-- owned pet has its own level 1-30 and PD (pet experience) on the account (account.pets.levels[id]). PD come from
-- kills the active pet fought beside (1 normal within LEVEL_WINDOW levels, 5 Elite, 10 Elite II, 30 boss; Auto Hunt
-- x AFK_MUL) and from treats (Data/PetTreats), under two daily limits per account (DAILY). Level 1 is the pair of
-- Data/PetBonuses; a pet's category (CATEGORY, by species) sets which stats grow (GROWTH: { v1, v30 } per stat,
-- v(N) = v1 + (v30 - v1) x (N - 1) / 29). The best of every category is a free pet (tests/petbonuses.spec). Nothing
-- here is sold for Robux or shards (pure: Logic/PetProgress reads it).

export type Category = "treasure" | "hunt" | "travel" | "guard"

local MAX_LEVEL = 30

-- PD from level n to n + 1 (n = 1..29): 30 + 6n, 3480 in all (23.2 h at 150 PD/h)
local function costToNext(n: number): number
	return 30 + 6 * n
end

local EXP = table.freeze({
	kill = 1, -- a normal monster within LEVEL_WINDOW levels of the character
	elite = 5,
	elite2 = 10,
	boss = 30, -- a won dungeon boss or the world boss
	levelWindow = 10,
	afkMul = 0.5, -- Auto Hunt (AutoGrindService) running
})

-- per account and UTC day: PD from fights (kills and the pet task), PD from feeding, Tracker's Rusks fed
local DAILY = table.freeze({ fight = 400, feed = 400, feedRusk = 2 })

local CATEGORY: { [string]: Category } = {
	pet_fox = "treasure",
	pet_dragon = "treasure",
	pet_wisp = "treasure",
	pet_s1_snowfox = "hunt",
	-- powroty/przepustka (Pass 2.0): the season pets, each below its category's free best (fox, snow fox, hound, frog)
	pet_s1_snowpup = "treasure",
	pet_s1_icewolf = "travel",
	pet_s2_wolfpup = "travel",
	pet_s2_nightowl = "hunt",
	pet_s2_duskwolf = "treasure",
	pet_owl = "hunt",
	pet_hound = "travel",
	pet_cat = "travel",
	pet_frog = "guard",
}

-- stat -> { v1, v30 }; v1 is the Data/PetBonuses pair (0 for a stat the pair does not have)
local GROWTH: { [string]: { [string]: { number } } } = {
	pet_fox = { goldBonus = { 3, 15 }, dropBonus = { 1, 6 } },
	pet_dragon = { goldBonus = { 2, 13 }, dropBonus = { 0, 4 }, expBonus = { 2, 2 } },
	pet_wisp = { goldBonus = { 0, 11 }, dropBonus = { 2, 6 }, potionDiscount = { 3, 3 } },
	pet_s1_snowfox = { expBonus = { 2, 8 }, resIce = { 3, 6 } },
	pet_s1_snowpup = { goldBonus = { 2, 12 }, resIce = { 2, 6 } },
	pet_s1_icewolf = { moveSpeed = { 2, 8 }, resIce = { 3, 6 } },
	pet_s2_wolfpup = { moveSpeed = { 1, 7 }, dropBonus = { 1, 4 } },
	pet_s2_nightowl = { expBonus = { 1, 6 }, resLightning = { 2, 6 } },
	pet_s2_duskwolf = { goldBonus = { 2, 11 }, resFire = { 3, 6 } },
	pet_owl = { expBonus = { 2, 7 }, critChance = { 0.5, 0.5 } },
	pet_hound = { moveSpeed = { 2, 10 }, questDrop = { 0, 25 }, goldBonus = { 2, 2 } },
	pet_cat = { moveSpeed = { 2, 9 }, questDrop = { 0, 25 }, critChance = { 0.5, 0.5 } },
	pet_frog = { potionDiscount = { 4, 12 }, resPoison = { 3, 10 } },
}

-- The free way to a pet (R01): an achievement of Data/Achievements that grants it when done (AchievementService; the
-- pet stays for sale too). Pets earned otherwise (the hound, the season's snow fox) are not listed.
local FREE: { [string]: string } = {
	pet_fox = "pet_treasurer", -- "Skarbnik": Elite II kills
	pet_frog = "pet_duelist", -- duels won (the swamp quest of R01 is not made, docs/DECYZJE.md)
}

-- The pet's task of the day (R01 variant C, one a day per account): kills with the pet out, `goal` of `kind`, then
-- `exp` PD (counted in the daily fight limit). Picked by the UTC day (Logic/PetProgress.taskOf).
local TASKS = table.freeze({
	{ id = "kills", kind = "kill", goal = 40 },
	{ id = "elites", kind = "elite", goal = 3 },
})
local TASK_EXP = 150

return table.freeze({
	MAX_LEVEL = MAX_LEVEL,
	costToNext = costToNext,
	EXP = EXP,
	DAILY = DAILY,
	CATEGORY = CATEGORY,
	GROWTH = GROWTH,
	FREE = FREE,
	TASKS = TASKS,
	TASK_EXP = TASK_EXP,
	-- the category of pet `id` (nil for an unknown pet)
	categoryOf = function(id: string?): Category?
		return if id then CATEGORY[id] else nil
	end,
})
