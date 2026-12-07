--!strict
-- Weapon pools of every class (S137, DESIGN-18 §4, §5, §9): the equipped weapon selects the pool, each pool has its
-- own skill points, ranks and 8-slot bar. LADDER / COMMON_LADDER = the shared ladder (the same role unlocks at the
-- same level in every pool of every class; S145: every class follows it, tests/skillpools.spec).
-- Rules: Logic/SkillPools, Logic/SkillPoints.

local Cleric = require("@self/Cleric")
local Hunter = require("@self/Hunter")
local Mage = require("@self/Mage")
local Types = require("@self/Types")
local Warrior = require("@self/Warrior")

export type PoolDef = Types.PoolDef
export type PoolWeapon = Types.PoolWeapon
export type ClassPools = Types.ClassPools
export type Rung = Types.Rung

-- The school of every pool: 9 actives and 2 passives (DESIGN-18 §5).
local LADDER: { Rung } = {
	{ code = "S1", level = 1 },
	{ code = "A1", level = 3 },
	{ code = "K1", level = 6 },
	{ code = "O1", level = 10 },
	{ code = "S2", level = 15 },
	{ code = "P1", level = 20, passive = true },
	{ code = "A2", level = 26 },
	{ code = "K2", level = 33 },
	{ code = "S3", level = 40 },
	{ code = "P2", level = 50, passive = true },
	{ code = "U", level = 60 },
}

-- The common skills of a class, in every pool of it (DESIGN-18 §5).
local COMMON_LADDER: { Rung } = {
	{ code = "C1", level = 4 },
	{ code = "C2", level = 12 },
	{ code = "C3", level = 30 },
	{ code = "C4", level = 45, passive = true },
	-- 2026-12-07 (owner: too many skill points): four more common passives of 10 ranks, so a pool always has more
	-- ranks open than points (C5 / C6 a rank every 2 levels, Data/Skills rankStep). `extra`: outside the old automatic
	-- ranks (SkillPoints.legacy) and bought last by the balance model (tests/SkillModel.rankOrder)
	{ code = "C5", level = 2, passive = true, extra = true },
	{ code = "C6", level = 5, passive = true, extra = true },
	{ code = "C7", level = 25, passive = true, extra = true },
	{ code = "C8", level = 55, passive = true, extra = true },
}

local byClass: { [string]: ClassPools } = {
	Warrior = Warrior,
	Hunter = Hunter,
	Mage = Mage,
	Cleric = Cleric,
}

return table.freeze({
	LADDER = table.freeze(LADDER),
	COMMON_LADDER = table.freeze(COMMON_LADDER),
	COMMON = "common", -- SkillDef.pool of a common skill
	byClass = byClass,
	get = function(classId: string): ClassPools?
		return byClass[classId]
	end,
})
