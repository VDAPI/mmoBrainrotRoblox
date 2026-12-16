--!strict
-- Damage formula (DESIGN §4.5). Pure; all randomness comes from the injected Rng.
--
--   raw        = (attack x multiplier + flat) x (1 + skillDmg | basicDmg)   (S62: params.isSkill / params.basic)
--   effective  = armor x (1 - armorBreak) x (1 - pierce)   or   mres x (1 - magicPierce)   (Damage.defenseOf)
--   reduction  = effective / (effective + 40 x attackerLevel + 200)
--   crit       = 1 + (critDmg/100 - 1) x (1 - defender critResist)   (S62: Damage.critMultiplier)
--   damage     = raw x (1 - reduction) x random(0.92..1.08) x crit x (1 - elementRes) x pvp(0.6)
--   dodge      = clamp(targetDodge - attackerAccuracy, 0, 30 %)
--   S61: dodge + miss (the attacker's misfortune) + block <= dodgeCap + avoidBonus, one roll (Damage.avoidance)
--   S64: the block (regular hits only) is the third outcome of that roll; melee / ranged protection is a reduction
--        entry in CombatService (Damage.guard), not part of this formula

local BuffCategories = require("../Data/BuffCategories")
local Combat = require("../Data/Combat")
local Rng = require("./Rng")
local Stats = require("../Data/Stats")

export type Element = "fire" | "ice" | "lightning" | "poison"

export type Attacker = {
	level: number,
	physAtk: number,
	magAtk: number,
	critChance: number, -- %
	critDmg: number, -- %, 150 = x1.5
	accuracy: number?, -- %
	pierce: number?, -- % armour ignored, cap Data/Stats
	magicPierce: number?, -- % magic resistance ignored, cap Data/Stats
	skillDmg: number?, -- % more skill damage (params.isSkill)
	basicDmg: number?, -- % more basic attack damage (params.basic)
	lifesteal: number?, -- % of damage dealt
}

export type Defender = {
	armor: number,
	mres: number,
	dodge: number?, -- %
	res: { [string]: number }?, -- element -> %
	level: number?, -- for the level advantage (Damage.levelGap); nil = none
	critResist: number?, -- % of the crit bonus removed
	-- owner 2026-12-11: physical hits from monsters on a player x this (Combat.monsterAtkArmourComp, set by
	-- Damage.fromStats), the counterweight of Combat.playerArmorMul; not in PvP, not on magic hits
	physTaken: number?,
	-- 2026-12-15 pvp_balans: the player's max HP (Damage.fromStats), for Damage.pvpKnee in the PvP branch
	maxHp: number?,
}

export type Params = {
	kind: "phys" | "magic",
	multiplier: number?, -- skill multiplier (1 for basic attacks)
	flat: number?,
	element: Element?,
	pvp: boolean?,
	canCrit: boolean?, -- default true
	canDodge: boolean?, -- default true
	forceCrit: boolean?, -- always crit (Hunter's Camouflage)
	noCrit: boolean?, -- Kapłan A (Z, Logic/Drawbacks): never crits, over forceCrit too (the noCrit hook)
	miss: number?, -- S61: % chance the attacker misses (misfortune on the attacker; already x0.5 in PvP)
	armorBreak: number?, -- % armour removed by armour break, before pierce; set by CombatService
	isSkill: boolean?, -- skill damage: attacker.skillDmg
	basic: boolean?, -- basic attack (also its double hit): attacker.basicDmg
	block: number?, -- % chance the defender blocks; already capped and PvP-scaled by the caller (Traits.blockChance)
	critAdd: number?, -- S77: points of crit chance on this hit (Draw a Bead), up to the critChance cap
	critDmgAdd: number?, -- S77: points of crit damage on this hit (Draw a Bead)
}

export type Result = {
	amount: number,
	crit: boolean,
	dodged: boolean, -- also true on a miss: nothing landed
	missed: boolean?, -- S61: the attacker missed (misfortune), shown as "Miss"
	blocked: boolean?, -- S64: the defender blocked (dodged is true too: nothing landed), shown as "Blocked"
	element: Element?,
	lifesteal: number, -- HP the attacker heals
	-- S63: the hit before Combat.pvpModifier, after armor, crit and resistances: base of damage over time (0 when
	-- nothing landed; equal to amount outside PvP).
	dotBase: number?,
}

local Damage = {}

local RES_KEYS: { [string]: string } = {
	fire = "resFire",
	ice = "resIce",
	lightning = "resLightning",
	poison = "resPoison",
}

local function capOf(id: string): number
	local def = Stats.get(id)
	return if def and def.cap then def.cap else 100
end
local PIERCE_CAP, MAGIC_PIERCE_CAP, CRIT_RESIST_CAP = capOf("pierce"), capOf("magicPierce"), capOf("critResist")
local CRIT_CAP = capOf("critChance")
local LIFESTEAL_CAP = capOf("lifesteal")

-- S62 (STATY 4, 13): defence that counts against a hit. Physical: armour after armour break, then pierce; magic:
-- magic resistance after magic pierce.
function Damage.defenseOf(kind: "phys" | "magic", attacker: Attacker, defender: Defender, armorBreak: number?): number
	if kind == "magic" then
		return math.max(0, defender.mres) * (1 - math.clamp(attacker.magicPierce or 0, 0, MAGIC_PIERCE_CAP) / 100)
	end
	return math.max(0, defender.armor)
		* (1 - math.clamp(armorBreak or 0, 0, 100) / 100)
		* (1 - math.clamp(attacker.pierce or 0, 0, PIERCE_CAP) / 100)
end

-- S62: crit multiplier; critResist removes part of the bonus above x1 (not of the whole hit).
function Damage.critMultiplier(critDmg: number, critResist: number?): number
	return 1 + math.max(0, critDmg / 100 - 1) * (1 - math.clamp(critResist or 0, 0, CRIT_RESIST_CAP) / 100)
end

-- S62: skill / basic attack damage bonus of the attacker for this hit.
function Damage.bonusMul(attacker: Attacker, params: Params): number
	local mul = 1
	if params.isSkill then
		mul *= 1 + (attacker.skillDmg or 0) / 100
	end
	if params.basic then
		mul *= 1 + (attacker.basicDmg or 0) / 100
	end
	return mul
end

-- S63: damage multiplier of an elemental resistance (capped at 75 %); also poison ticks against resPoison.
function Damage.resMul(res: number): number
	return 1 - math.clamp(res, 0, 75) / 100
end

-- S63 (STATY 8): armour break from items on a player: at most Combat.pvp.armorBreakStacks stacks, item cap.
function Damage.pvpArmorBreak(unit: number, stacks: number): number
	return math.min(
		math.max(0, unit) * math.clamp(stacks, 0, Combat.pvp.armorBreakStacks),
		BuffCategories.caps.enemyArmorItem
	)
end

-- HP the attacker heals from a hit of `amount` (the final damage): lifesteal % capped by Data/Stats; against players
-- half (S63, STATY 8). CombatService recomputes it after its own multipliers, so it stays a share of what was dealt.
function Damage.lifestealOf(amount: number, lifesteal: number?, pvp: boolean?): number
	local heal = math.floor(math.max(0, amount) * math.clamp(lifesteal or 0, 0, LIFESTEAL_CAP) / 100)
	if pvp then
		heal = math.floor(heal * Combat.pvp.lifesteal)
	end
	return heal
end

-- Chance (0..1) that the defender dodges.
function Damage.dodgeChance(defenderDodge: number, attackerAccuracy: number): number
	return math.clamp(defenderDodge - attackerAccuracy, 0, Combat.dodgeCap) / 100
end

-- S66 (STATY 6, 7): monsters dodge only players' basic attacks; any other player hit on a monster cannot be dodged.
-- Never changes `params` (an area skill reuses it for the next targets).
function Damage.paramsVsMonster(params: Params, basic: boolean?): Params
	if basic or params.canDodge == false then
		return params
	end
	local copy = table.clone(params)
	copy.canDodge = false
	return copy
end

-- S61 (ROZWOJ 7.6): chances (0..1) of dodge, miss and block. Their sum is capped at dodgeCap + avoidBonus, cut in
-- this order: the dodge stays, the miss gets at most the rest, the block what is left.
function Damage.avoidance(dodge: number, accuracy: number, miss: number?, block: number?): (number, number, number)
	local total = (Combat.dodgeCap + Combat.avoidBonus) / 100
	local d = Damage.dodgeChance(dodge, accuracy)
	local m = math.min(math.clamp(miss or 0, 0, BuffCategories.caps.enemyMiss) / 100, math.max(0, total - d))
	local b = math.min(math.clamp(block or 0, 0, Combat.blockCap) / 100, math.max(0, total - d - m))
	return d, m, b
end

-- Exactly one roll, like rollHit: with miss and block 0 the outcome and the roll sequence are the same as before S61.
function Damage.rollAvoid(dodge: number, miss: number, block: number, rng: Rng.Rng): ("dodge" | "miss" | "block")?
	local r = rng:next()
	if r < dodge then
		return "dodge"
	elseif r < dodge + miss then
		return "miss"
	elseif r < dodge + miss + block then
		return "block"
	end
	return nil
end

-- S64 (STATY 6): % melee / ranged protection that counts against a blow of `delivery` (nil: neither, e.g. red
-- zones). The cap of 30 comes from Data/Stats through StatCalc.
function Damage.guard(delivery: string?, melee: number, ranged: number): number
	if delivery == "melee" then
		return math.clamp(melee, 0, 100)
	elseif delivery == "ranged" then
		return math.clamp(ranged, 0, 100)
	end
	return 0
end

-- S67 (STATY 4, 7): share of a monster family's damage left after the defender's res_<family> lines.
function Damage.familyResMul(res: number): number
	return 1 - math.clamp(res, 0, Combat.familyResCap) / 100
end

-- S67 (STATY 8): PvP class lines on top of pvpModifier, each side capped at Combat.classLineCap.
function Damage.classLineMul(vs: number, res: number): number
	local cap = Combat.classLineCap
	return (1 + math.clamp(vs, 0, cap) / 100) * (1 - math.clamp(res, 0, cap) / 100)
end

-- 2026-12-15 pvp_balans (audit pvp_strefy P5): multiplier of a player's hits and ticks on a player on top of
-- Combat.pvpModifier, by the attacker's level (Combat.pvp.levelFrom..levelTo, 1 -> levelMulTo).
function Damage.pvpLevelMul(level: number): number
	local P = Combat.pvp
	local t = math.clamp((level - P.levelFrom) / (P.levelTo - P.levelFrom), 0, 1)
	return P.levelMulFrom + (P.levelMulTo - P.levelMulFrom) * t
end

-- The whole PvP multiplier of a hit at the attacker's `level` (Combat.pvpModifier x Damage.pvpLevelMul).
function Damage.pvpModifier(level: number): number
	return Combat.pvpModifier * Damage.pvpLevelMul(level)
end

-- 2026-12-15 pvp_balans: one player hit of `amount` on a player of `maxHp`: the part above Combat.pvp.hitKnee x maxHp
-- counts x Combat.pvp.hitOver (no max HP: unchanged). Piecewise linear, so a model of average hits stays exact while
-- every hit lies on one side of the knee.
function Damage.pvpKnee(amount: number, maxHp: number?): number
	if not maxHp or maxHp <= 0 then
		return amount
	end
	local knee = Combat.pvp.hitKnee * maxHp
	if amount <= knee then
		return amount
	end
	return knee + (amount - knee) * Combat.pvp.hitOver
end

-- Fraction of damage removed by `defense` against an attacker of `attackerLevel`.
function Damage.reduction(defense: number, attackerLevel: number): number
	local def = math.max(0, defense)
	return def / (def + Combat.reductionPerLevel * attackerLevel + Combat.reductionBase)
end

-- Level advantage (Data/Combat.levelGap*): damage multiplier and extra crit chance (%) of an attacker
-- `attackerLevel` against a defender `defenderLevel`. Below Combat.levelGapFrom levels of advantage: (1, 0).
function Damage.levelGap(attackerLevel: number, defenderLevel: number?): (number, number)
	if defenderLevel == nil then
		return 1, 0
	end
	local steps = math.clamp(attackerLevel - defenderLevel - Combat.levelGapFrom + 1, 0, Combat.levelGapMaxSteps)
	return 1 + steps * Combat.levelGapDmg, steps * Combat.levelGapCrit
end

-- S77: crit chance (%) of one hit. `critAdd` (Draw a Bead) raises the attacker's chance up to the critChance cap
-- (Data/Stats) and never lowers it; the level advantage (gapCrit) comes on top, as before.
function Damage.critChance(attacker: Attacker, params: Params, gapCrit: number): number
	local base = attacker.critChance
	local withSight = math.max(base, math.min(CRIT_CAP, base + (params.critAdd or 0)))
	return math.clamp(withSight + gapCrit, 0, 100)
end

function Damage.computeDamage(attacker: Attacker, defender: Defender, params: Params, rng: Rng.Rng): Result
	local element: Element? = params.element
	if params.canDodge ~= false then
		local d, m, b = Damage.avoidance(defender.dodge or 0, attacker.accuracy or 0, params.miss, params.block)
		local outcome = Damage.rollAvoid(d, m, b, rng)
		if outcome ~= nil then
			return {
				amount = 0,
				crit = false,
				dodged = true,
				missed = outcome == "miss",
				blocked = if outcome == "block" then true else nil,
				element = element,
				lifesteal = 0,
				dotBase = 0,
			}
		end
	end

	local attack = if params.kind == "magic" then attacker.magAtk else attacker.physAtk
	local raw = math.max(0, attack * (params.multiplier or 1) + (params.flat or 0)) * Damage.bonusMul(attacker, params)

	local defense = Damage.defenseOf(params.kind, attacker, defender, params.armorBreak)
	if params.pvp and params.kind ~= "magic" and defender.physTaken then
		-- owner 2026-12-11: Combat.playerArmorMul is for monster hits; against players armour keeps Combat.pvp.armor
		-- (a player defender from Damage.fromStats carries physTaken and the playerArmorMul armour)
		defense *= Combat.pvp.armor / Combat.playerArmorMul
	end
	-- 2026-12-15 pvp_ochrona (audit pvp_strefy P1): no level advantage player on player, either way
	local gapMul, gapCrit = 1, 0
	if not params.pvp then
		gapMul, gapCrit = Damage.levelGap(attacker.level, defender.level)
	end
	local amount = raw * (1 - Damage.reduction(defense, attacker.level)) * gapMul
	amount *= rng:float(Combat.randomMin, Combat.randomMax)

	local crit = false
	local critChance = Damage.critChance(attacker, params, gapCrit) / 100
	if not params.noCrit and (params.forceCrit or (params.canCrit ~= false and rng:chance(critChance))) then
		crit = true
		amount *= Damage.critMultiplier(attacker.critDmg + (params.critDmgAdd or 0), defender.critResist)
	end

	if element and defender.res then
		local res = defender.res[RES_KEYS[element] or element] or 0
		amount *= Damage.resMul(res)
	end
	if params.kind ~= "magic" and not params.pvp and defender.physTaken then
		amount *= defender.physTaken
	end
	local dotBase = math.max(Combat.minDamage, math.floor(amount + 0.5))
	if params.pvp then
		amount *= Damage.pvpModifier(attacker.level)
	end

	local final = math.max(Combat.minDamage, math.floor(amount + 0.5))
	-- S63 (STATY 8): lifesteal against players heals half.
	local lifesteal = Damage.lifestealOf(final, attacker.lifesteal, params.pvp)
	return {
		amount = final,
		crit = crit,
		dodged = false,
		element = element,
		lifesteal = lifesteal,
		dotBase = dotBase,
	}
end

-- Armour of a player as it counts against hits (Combat.playerArmorMul); monsters use their armour as is.
function Damage.playerArmor(armor: number): number
	return math.max(0, armor) * Combat.playerArmorMul
end

-- walka-E (walka-tempo P7): the share (0-1) a player's shown armour takes off a physical blow of a monster of the
-- player's own level (Damage.playerArmor, the same reduction as a real hit); the character window's (i).
function Damage.armorShare(armor: number, level: number): number
	return Damage.reduction(Damage.playerArmor(armor), math.max(1, level))
end

-- Builds Attacker/Defender tables from StatCalc values (players).
function Damage.fromStats(level: number, values: { [string]: number }): (Attacker, Defender)
	return {
		level = level,
		physAtk = values.physAtk or 0,
		magAtk = values.magAtk or 0,
		critChance = values.critChance or 0,
		critDmg = values.critDmg or 150,
		accuracy = values.accuracy or 0,
		pierce = values.pierce or 0,
		magicPierce = values.magicPierce or 0,
		skillDmg = values.skillDmg or 0,
		basicDmg = values.basicDmg or 0,
		lifesteal = values.lifesteal or 0,
	}, {
		level = level,
		armor = Damage.playerArmor(values.armor or 0),
		mres = values.mres or 0,
		dodge = values.dodge or 0,
		res = {
			resFire = values.resFire or 0,
			resIce = values.resIce or 0,
			resLightning = values.resLightning or 0,
			resPoison = values.resPoison or 0,
		},
		critResist = values.critResist or 0,
		physTaken = Combat.monsterAtkArmourComp,
		maxHp = values.maxHp,
	}
end

return Damage
