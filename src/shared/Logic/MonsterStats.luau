--!strict
-- Monster statistics from level, kind multipliers and variant (DESIGN §15.1). Pure.

local Combat = require("../Data/Combat")
local Damage = require("./Damage")
local Exp = require("./Exp")
local LevelCurves = require("./LevelCurves")

export type Variant = "normal" | "elite" | "elite2" | "boss"

-- Kind multipliers (subset of a Data/Monsters entry).
export type Kind = {
	hpMul: number,
	atkMul: number,
	defMul: number,
	mresMul: number?, -- S66: magic resistance multiplier (default 1)
	dodge: number?, -- S66: % dodge against players' basic attacks
	family: string?, -- S66: Data/Families id
	speed: number, -- attack speed multiplier (2 = twice as fast)
	attack: "melee" | "ranged",
	damageKind: ("phys" | "magic")?,
	range: number?,
	king: { hpMul: number, atkMul: number, size: number }?, -- its Elite's own multipliers (Data/Monsters King)
}

export type MonsterStats = {
	level: number,
	maxHp: number,
	attack: number,
	armor: number,
	mres: number,
	attackInterval: number,
	range: number,
	aggroRange: number,
	scale: number,
	variant: Variant,
	damageKind: "phys" | "magic",
	dodge: number, -- S66: % against basic attacks only
	family: string?, -- S66: Data/Families id (read by S67 / S68)
}

local MonsterStats = {}

-- S87: monster HP above 20 (balance plan D1, LevelCurves.monsterHp); exactly the old formula x 1 up to 20.
function MonsterStats.baseHp(level: number): number
	return (Combat.monsterHpBase + Combat.monsterHpComp * Combat.monsterHpFactor * level ^ Combat.monsterHpExponent)
		* LevelCurves.at("monsterHp", level)
end

-- S87: monster attack above 20 (balance plan D1, LevelCurves.monsterAtk).
function MonsterStats.baseAttack(level: number): number
	return (Combat.monsterAtkBase + Combat.monsterAtkFactor * level ^ Combat.monsterAtkExponent)
		* LevelCurves.at("monsterAtk", level)
end

-- S87 (balance plan D4): Elite and Elite II level curves on top of the monster curves, at the monster's final level.
local VARIANT_CURVES: { [string]: { hp: string, dmg: string } } = {
	elite = { hp = "eliteHp", dmg = "eliteDmg" },
	elite2 = { hp = "elite2Hp", dmg = "elite2Dmg" },
}

-- HP and damage multipliers of the variant's level curves (1, 1 for normal monsters and bosses).
function MonsterStats.variantCurves(variant: string, finalLevel: number): (number, number)
	local curves = VARIANT_CURVES[variant]
	if not curves then
		return 1, 1
	end
	return LevelCurves.at(curves.hp, finalLevel), LevelCurves.at(curves.dmg, finalLevel)
end

-- Damage multiplier of a member of a group of `size` (S32, Combat.groupDamageMul; 1 alone or unknown).
function MonsterStats.groupDamageMul(size: number?): number
	local list = Combat.groupDamageMul
	if not size or size <= 1 then
		return 1
	end
	return list[math.min(math.floor(size), #list)] or 1
end

-- Hunting ground multipliers (S33, Data/AreaProfiles): HP and attack of the area's monsters.
export type Mods = { hpMul: number?, atkMul: number? }

-- `level` is the spawner's rolled level; the variant adds its own levels on top. `groupSize` (S32) lowers the
-- damage of every member of a bigger group; `mods` (S33) are the area profile's HP and attack multipliers.
function MonsterStats.compute(
	kind: Kind,
	level: number,
	variant: Variant?,
	groupSize: number?,
	mods: Mods?
): MonsterStats
	local v: Variant = variant or "normal"
	local variantMods = Combat.variants[v]
	assert(variantMods, `MonsterStats: unknown variant {v}`)
	local own: { hpMul: number, atkMul: number } = if v == "elite" and kind.king then kind.king else kind
	local hpMul = if mods and mods.hpMul then mods.hpMul else 1
	local atkMul = if mods and mods.atkMul then mods.atkMul else 1
	local finalLevel = math.max(1, math.floor(level + variantMods.levelAdd))
	-- S87: the curves count from the monster's final level (Elites 21-24 on the 20-45 stretch); 1 up to 20
	local curveHp, curveDmg = MonsterStats.variantCurves(v, finalLevel)
	-- walka-E: each Elite of a pair has Combat.elitePairMul HP and damage (in place of the group damage multiplier)
	local paired = v == "elite" and groupSize ~= nil and groupSize >= 2
	local groupHp = if paired then Combat.elitePairMul else 1
	local groupDmg = if paired then Combat.elitePairMul else MonsterStats.groupDamageMul(groupSize)
	return {
		level = finalLevel,
		maxHp = math.floor(
			MonsterStats.baseHp(finalLevel) * own.hpMul * variantMods.hpMul * curveHp * hpMul * groupHp + 0.5
		),
		attack = MonsterStats.baseAttack(finalLevel) * own.atkMul * variantMods.dmgMul * curveDmg * atkMul * groupDmg,
		-- S66 (STATY 7): magic resistance has its own multiplier; dodge only against basic attacks (Damage.paramsVsMonster)
		armor = Combat.monsterArmorPerLevel * finalLevel * kind.defMul,
		mres = Combat.monsterMresPerLevel * finalLevel * (kind.mresMul or 1),
		attackInterval = Combat.monsterAttackInterval / math.max(0.1, kind.speed),
		range = kind.range or (if kind.attack == "ranged" then 30 else Combat.meleeRange),
		aggroRange = variantMods.aggroRange,
		scale = variantMods.scale,
		variant = v,
		damageKind = (kind.damageKind or "phys") :: "phys" | "magic",
		dodge = math.clamp(kind.dodge or 0, 0, Combat.dodgeCap),
		family = kind.family,
	}
end

-- Damage.Attacker / Damage.Defender views of a monster.
function MonsterStats.asAttacker(stats: MonsterStats): Damage.Attacker
	return {
		level = stats.level,
		physAtk = stats.attack,
		magAtk = stats.attack,
		critChance = Combat.monsterCritChance,
		critDmg = Combat.monsterCritDmg,
		accuracy = 0,
		lifesteal = 0,
	}
end

function MonsterStats.asDefender(stats: MonsterStats): Damage.Defender
	return { armor = stats.armor, mres = stats.mres, dodge = stats.dodge, res = {}, level = stats.level }
end

-- EXP and gold factor of a kind (S32): tougher kinds pay more, weak ones less. Bosses use 1. S92: times the kind's
-- own `rewardMul` (Data/Monsters, nil = 1) for kinds whose defence or attack the S32 formula misses.
-- (`variant`: a king's reward follows its own numbers.)
function MonsterStats.kindReward(
	kind: {
		hpMul: number,
		atkMul: number,
		speed: number,
		rewardMul: number?,
		king: { hpMul: number, atkMul: number, size: number }?,
	}?,
	variant: string?
): number
	if not kind then
		return 1
	end
	local own: { hpMul: number, atkMul: number } = if variant == "elite" and kind.king then kind.king else kind
	local hp = math.max(0.05, own.hpMul or 1) ^ Combat.kindRewardHpExponent
	local danger = math.max(0.05, (own.atkMul or 1) * (kind.speed or 1)) ^ Combat.kindRewardAtkExponent
	return hp * danger * (kind.rewardMul or 1)
end

-- Gold multiplier for a player of `playerLevel` killing a monster of `monsterLevel` (S32): a share of the EXP
-- penalty (Exp.levelDiffMultiplier), never a bonus.
function MonsterStats.goldLevelMultiplier(playerLevel: number, monsterLevel: number): number
	local expMul = math.min(1, Exp.levelDiffMultiplier(playerLevel, monsterLevel))
	return 1 - (1 - expMul) * Combat.goldPenaltyShare
end

-- Gold dropped by a monster (before the kind factor, the level penalty and the killer's gold bonus).
function MonsterStats.gold(level: number, variant: string, roll: number): number
	local multiplier = (Combat.goldVariantMultiplier :: any)[variant] or 1
	local factor = Combat.goldRandomMin + (Combat.goldRandomMax - Combat.goldRandomMin) * math.clamp(roll, 0, 1)
	return math.max(1, math.floor(level * Combat.goldPerLevel * factor * multiplier + 0.5))
end

-- Whether a monster attacks a player first (weak monsters leave much stronger players alone).
function MonsterStats.isAggressiveTowards(monsterLevel: number, playerLevel: number): boolean
	return playerLevel - monsterLevel < Combat.passiveLevelGap
end

return MonsterStats
