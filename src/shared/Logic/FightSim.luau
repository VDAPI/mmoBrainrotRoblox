--!strict
-- Expected-value fight model (S32, DESIGN §15.1). Pure: no randomness, numbers from Logic/Damage and
-- Logic/MonsterStats. Used by tests/Balance.luau (balance.spec, tools/balance_report) and the admin commands
-- /simfight and /balance (with the player's real stats).
--
-- A fight: the player kills the members one by one; every living member attacks (one swing right away, then
-- every interval); Elite II abilities land `specialHit` of the time; in-combat regeneration heals.
-- Player values come from Logic/StatCalc (from S54 DEX crit, speed and dodge fall off above level 20). Skills count as
-- a flat SKILL_DPS share, so the weapon speed normalisation of skill damage (S54) does not change the model.
-- S64: regular blows count the block (hooks.block) and melee / ranged protection (m.delivery); counters, Beheading,
-- Easy Prey, Reaping, the block's heal and cooldown reduction stay out of the model (the balance sessions weigh them).

local AreaSpawns = require("./AreaSpawns")
local Bonuses = require("../Data/Bonuses")
local Combat = require("../Data/Combat")
local Damage = require("./Damage")
local MonsterAbilities = require("../Data/MonsterAbilities")
local MonsterStats = require("./MonsterStats")
local Stats = require("../Data/Stats")
local Traits = require("./Traits")

local FightSim = {}

-- Share of telegraphed special attacks that still hit (most are dodged by moving out).
FightSim.SPECIAL_HIT = 0.5
-- Damage share of 1-2 skills used on cooldown on top of basic attacks (single target).
FightSim.SKILL_DPS = 1.2

export type Player = {
	level: number,
	values: { [string]: number }, -- StatCalc values
	hooks: { [string]: number }, -- legendary effects (doubleAttack, ...)
	magic: boolean, -- basic attack kind of the class
}

export type Fight = { seconds: number, hpLost: number, playerHp: number }

-- Expected damage per second of the player's basic attacks (x `skill`) against a monster.
-- S62: pierce, magicPierce, skillDmg (skill share of SKILL_DPS), basicDmg, critResist
-- walka-E: seconds of rest that bring back `hpLost` (a share of max HP) after a fight: the rest rate
-- (Stats.Formula.hpRegenPct a second) reached over regenRamp seconds (half of the ramp lost); the 5 s combat timeout
-- passes during the break and the walk to the next group.
function FightSim.restSeconds(hpLost: number): number
	if hpLost <= 0 then
		return 0
	end
	return hpLost / (Stats.Formula.hpRegenPct / 100) + Stats.Formula.regenRamp / 2
end

function FightSim.dps(p: Player, m: MonsterStats.MonsterStats, skill: number?): number
	local v = p.values
	local attacker = Damage.fromStats(p.level, v)
	local attack = if p.magic then v.magAtk or 0 else v.physAtk or 0
	local defense = Damage.defenseOf(if p.magic then "magic" else "phys", attacker, MonsterStats.asDefender(m), 0)
	local gapMul, gapCrit = Damage.levelGap(p.level, m.level)
	local critFactor = 1 + math.min((v.critChance or 0) + gapCrit, 100) / 100 * ((v.critDmg or 150) / 100 - 1)
	local double = 1 + (p.hooks.doubleAttack or 0) / 100
	-- S67: vs_<family> lines against the monster's family (additive like the game's offensiveMultiplier)
	local familyMul = if m.family then 1 + (p.hooks[Bonuses.familyLine("vs_", m.family)] or 0) / 100 else 1
	local perHit = attack * (1 - Damage.reduction(defense, p.level)) * critFactor * gapMul
	-- S66: monsters dodge only basic attacks (Damage.paramsVsMonster); skills always land.
	local hitShare = 1 - Damage.dodgeChance(m.dodge or 0, v.accuracy or 0)
	local s = skill or 1
	local share = (1 + (v.basicDmg or 0) / 100) * hitShare + math.max(0, s - 1) * (1 + (v.skillDmg or 0) / 100)
	return perHit * math.max(0.1, v.atkSpeed or 1) * double * share * familyMul
end

-- Expected damage of one monster attack (`mul` x attack) on the player, after armour / magic resistance. Regular
-- blows (canDodge ~= false) also lose the dodge, block and protection share; abilities have no delivery. S134e:
-- `canCrit = false` (a lethal Elite II blow, Damage.Params.canCrit) leaves the expected crit out.
function FightSim.hit(m: any, p: Player, mul: number?, kind: string?, canDodge: boolean?, canCrit: boolean?): number
	local v = p.values
	local magic = (kind or m.damageKind) == "magic"
	local defense = if magic then v.mres or 0 else Damage.playerArmor(v.armor or 0)
	local gapMul, gapCrit = Damage.levelGap(m.level, p.level)
	local critMul = Damage.critMultiplier(Combat.monsterCritDmg, v.critResist)
	local crit = if canCrit == false
		then 1
		else 1 + math.min(Combat.monsterCritChance + gapCrit, 100) / 100 * (critMul - 1)
	local avoid, guard = 0, 0
	if canDodge ~= false then
		local d, _, b = Damage.avoidance(v.dodge or 0, 0, 0, Traits.blockChance(p.hooks.block or 0, false))
		avoid = d + b
		guard = Damage.guard(m.delivery, v.meleeGuard or 0, v.rangedGuard or 0) / 100
	end
	-- S67: res_<family> counts by source, so abilities too
	local familyRes = if m.family then Damage.familyResMul(p.hooks[Bonuses.familyLine("res_", m.family)] or 0) else 1
	return m.attack
		* (mul or 1)
		* (1 - Damage.reduction(defense, m.level))
		* (if magic then 1 else Combat.monsterAtkArmourComp)
		* crit
		* gapMul
		* (1 - avoid)
		* (1 - guard)
		* familyRes
end

-- S87: character power sqrt(DPS x eHP) (tests/Balance.power): eHP = max HP / one expected monster blow. /balance
-- calls it with SKILL_DPS like its duel; the balance model through Balance.power.
function FightSim.power(p: Player, m: any, skill: number?): number
	local ehp = (p.values.maxHp or 0) / math.max(FightSim.hit(m, p), 1e-6)
	return math.sqrt(FightSim.dps(p, m, skill) * ehp)
end

-- One player against `members` (MonsterStats, optionally with `ability`), killed in order.
function FightSim.groupFight(p: Player, members: { any }, skill: number?): Fight
	local lost = 0
	for _, m in members do
		lost += FightSim.hit(m, p)
	end
	local seconds = 0
	for k, m in members do
		local duration = m.maxHp / math.max(1e-6, FightSim.dps(p, m, skill))
		seconds += duration
		for j = k, #members do
			local other = members[j]
			lost += FightSim.hit(other, p) * duration / other.attackInterval
			local ability = other.ability
			if ability then
				lost += FightSim.hit(other, p, ability.damage, ability.damageKind, false) * FightSim.SPECIAL_HIT * duration / ability.cooldown
			end
		end
	end
	lost -= (p.values.hpRegenCombat or 0) * seconds
	local hp = math.max(1, p.values.maxHp or 1)
	return { seconds = seconds, hpLost = math.max(0, lost) / hp, playerHp = hp }
end

-- `n` members of a monster kind at spawner level `level` (Elite II carry their ability); `mods` (S33) are the
-- hunting ground's HP and attack multipliers.
function FightSim.group(
	kind: any,
	level: number,
	n: number,
	variant: MonsterStats.Variant?,
	mods: MonsterStats.Mods?
): { any }
	local v: MonsterStats.Variant = variant or "normal"
	local members = {}
	for _ = 1, n do
		local m: any = table.clone(MonsterStats.compute(kind, level, v, n, mods))
		m.delivery = kind.attack -- S64: kind of the basic attack for melee / ranged protection
		if v == "elite2" and kind.ability then
			m.ability = MonsterAbilities.get(kind.ability)
		end
		table.insert(members, m)
	end
	return members
end

-- Expected fight over the group sizes of Logic/AreaSpawns: HP lost and seconds per fight, members per fight.
-- S33: `weights` (a hunting ground profile's group sizes) and `mods` (its HP and attack) are optional.
function FightSim.expectedGroup(
	p: Player,
	kind: any,
	level: number,
	skill: number?,
	weights: { [number]: number }?,
	mods: MonsterStats.Mods?
): { hpLost: number, seconds: number, members: number, bySize: { Fight } }
	local total, hpLost, seconds, members = 0, 0, 0, 0
	local bySize: { Fight } = {}
	for n, w in weights or AreaSpawns.GROUP_SIZE_WEIGHTS do
		local fight = FightSim.groupFight(p, FightSim.group(kind, level, n, nil, mods), skill)
		bySize[n] = fight
		total += w
		hpLost += w * fight.hpLost
		seconds += w * fight.seconds
		members += w * n
	end
	return { hpLost = hpLost / total, seconds = seconds / total, members = members / total, bySize = bySize }
end

return FightSim
