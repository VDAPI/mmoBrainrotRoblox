--!strict
-- Pets fight (owner 2026-12-15, docs/zespol/pety/R02/LICZBY.md §2): the active pet hits the monster its owner fights
-- every BASIC.interval s, from level 10 casts its category's first skill, from level 20 its second (a utility). The
-- numbers are shares of HPref = the HP of a normal monster at the owner's level (Logic/PetProgress.hpRef), the same
-- budget for every species. Never against players (PVP = false), monsters never aim at it, half on bosses / Elite II
-- / the world boss, nothing in the ranked arena. Server: PetService; the client only draws (PetController).

export type Style = { reach: number, ranged: boolean }

-- how a species attacks (its look; the damage is the same)
local STYLE: { [string]: Style } = {
	pet_fox = { reach = 6, ranged = false },
	pet_dragon = { reach = 30, ranged = true },
	pet_wisp = { reach = 30, ranged = true },
	pet_s1_snowfox = { reach = 6, ranged = false },
	pet_owl = { reach = 20, ranged = true },
	pet_hound = { reach = 6, ranged = false },
	pet_cat = { reach = 6, ranged = false },
	pet_frog = { reach = 10, ranged = false },
}

return table.freeze({
	LEASH = 30, -- studs from the owner: farther monsters are never hit
	STYLE = STYLE,
	HP = table.freeze({ base = 0.25, perLevel = 0.15 }), -- x HPref x (base + perLevel x t), t = (level - 1) / 29
	MANA = table.freeze({ max = 100, regenCombat = 3, regenIdle = 20 }),
	BASIC = table.freeze({ interval = 2.0, base = 0.014, perLevel = 0.006 }), -- x HPref x CLASS_MUL
	-- travel: dmg / 2 to at most 2 targets; guard: dmg as poison over `poisonSec` s
	SKILL1 = table.freeze({ level = 10, mana = 40, cooldown = 12, dmg = 0.03, travelTargets = 2, poisonSec = 6 }),
	SKILL2 = table.freeze({ level = 20, mana = 60, cooldown = 20, guardCooldown = 30 }),
	UTILITY = table.freeze({
		hamstringSlow = 30, -- % slower
		hamstringSec = 4,
		fetchRadius = 25,
		roadMove = 15, -- moveSpeed points after a fight, on foot
		roadSec = 6,
		wardPct = 0.08, -- of the owner's max HP
		wardSec = 6,
		wardBelowHp = 0.5,
	}),
	CLASS_MUL = table.freeze({ Warrior = 1.0, Hunter = 1.15, Mage = 1.15, Cleric = 0.8 }),
	BOSS_MUL = 0.5,
	PVP = false,
})
