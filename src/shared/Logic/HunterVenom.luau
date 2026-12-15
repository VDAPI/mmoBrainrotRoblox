--!strict
-- The Trapper's venom (Hunter A, lowca/A/PROJEKT.md §2, WDROZENIE P6c; numbers in Data/HunterRules.Trapper): pure
-- rules of the tip poison's stacks and the Poisoner's nodes, for CombatService (ToxicTip, ApplyPoison, the death
-- spread), Skills/Context (the tips of A1 / A2) and Services/HunterVenomService (snares, clouds, Plague, Basilisk,
-- Reaper). Every hook works only above 0 (its value is "on", the numbers are Trapper's): a character without the
-- nodes plays as before. Nothing here changes its input.

local HunterRules = require("../Data/HunterRules")
local SkillData = require("../Data/Skills")

local Trapper = HunterRules.Trapper
local Snare = HunterRules.Snare

local HunterVenom = {}

HunterVenom.RULES = Trapper
HunterVenom.TIP_KEY = SkillData.CROSSBOW.tipKey

-- Venom Tips: the tip of a main hit of a skill with `role` (Data/Skills `role`) from `pool`: Trapper.tipPct % and
-- the stacks it adds (a Crossbow skill crossbowStacks, any other bowStacks) for A1 and A2; 0, 0 otherwise.
function HunterVenom.tip(role: string?, pool: string?, venomTips: number): (number, number)
	if venomTips <= 0 or role == nil or not Trapper.TIP_ROLES[role] then
		return 0, 0
	end
	return Trapper.tipPct, if pool == SkillData.CROSSBOW.pool then Trapper.crossbowStacks else Trapper.bowStacks
end

-- Venom Tips on your snares: the stacks a caught enemy gets (by the hunter's main weapon); 0 without the hook.
function HunterVenom.snareStacks(venomTips: number, crossbow: boolean): number
	if venomTips <= 0 then
		return 0
	end
	return if crossbow then Trapper.crossbowStacks else Trapper.bowStacks
end

-- The tip poison's stack limit: Data/Skills.CROSSBOW.tipStacks, Virulent Venom (poisonCap) Trapper.capVirulent.
function HunterVenom.cap(poisonCap: number): number
	return if poisonCap > 0 then Trapper.capVirulent else SkillData.CROSSBOW.tipStacks
end

-- The stacks after adding `add` to `current`: at least 1, at most `cap`.
function HunterVenom.addStacks(current: number, add: number, cap: number): number
	local limit = math.max(1, math.floor(cap))
	return math.clamp(math.floor(current) + math.max(1, math.floor(add)), 1, limit)
end

-- Contagion / Epidemic: how many enemies a dying bearer passes your poison to (on top of the old spreads).
function HunterVenom.spreadCount(contagion: number, epidemic: number): number
	if epidemic > 0 then
		return Trapper.epidemicTargets
	elseif contagion > 0 then
		return Trapper.contagionTargets
	end
	return 0
end

-- Thrift: energy back for `caught` enemies in one of your snares (at most Trapper.thriftMax count).
function HunterVenom.thriftEnergy(thrift: number, caught: number): number
	if thrift <= 0 or caught <= 0 then
		return 0
	end
	return Snare.thriftEnergy * math.min(math.floor(caught), Trapper.thriftMax)
end

-- Toxicologist: % less damage from an attacker that carries your poison.
function HunterVenom.guard(toxicologist: number, carrying: boolean): number
	return if toxicologist > 0 and carrying then Trapper.toxicologistGuard else 0
end

-- Venom Burst: does this hit spend the target's stacks (the main hit of an S3 skill)?
function HunterVenom.bursts(venomBurst: number, role: string?): boolean
	return venomBurst > 0 and role == Trapper.BURST_ROLE
end

-- Venom Burst: x the S3 hit for `stacks` stacks spent (at most Trapper.burstMaxStacks count).
function HunterVenom.burstMul(stacks: number): number
	local n = math.clamp(math.floor(stacks), 0, Trapper.burstMaxStacks)
	return 1 + n * Trapper.burstPerStack / 100
end

-- Paralysis: does the target with `stacks` of your poison get slowed?
function HunterVenom.paralyzed(paralysis: number, stacks: number): boolean
	return paralysis > 0 and stacks >= Trapper.paralysisStacks
end

-- Toxic Cloud: does a hit of a skill with `role` leave a cloud (A1 and A2)?
function HunterVenom.leavesCloud(toxicCloud: number, role: string?): boolean
	return toxicCloud > 0 and role ~= nil and Trapper.TIP_ROLES[role] == true
end

-- Is this another target of the cast that already left its cloud (same skill within Trapper.cloudCastWindow)?
export type Cast = { skill: string, at: number }
function HunterVenom.sameCast(last: Cast?, skill: string, now: number): boolean
	return last ~= nil and last.skill == skill and now - last.at <= Trapper.cloudCastWindow
end

-- Is the point (x, z) inside any of the circles?
export type Circle = { x: number, z: number, radius: number }
function HunterVenom.inCircle(x: number, z: number, circles: { Circle }): boolean
	for _, c in circles do
		local dx, dz = x - c.x, z - c.z
		if dx * dx + dz * dz <= c.radius * c.radius then
			return true
		end
	end
	return false
end

-- Reaper: the extra damage of one poison tick of `tick` on a target at `hpFraction` (0..1) of its HP; 0 above
-- Trapper.reaperBelow % or without the hook.
function HunterVenom.reaperExtra(reaper: number, hpFraction: number?, tick: number): number
	if reaper <= 0 or hpFraction == nil or tick <= 0 or hpFraction * 100 >= Trapper.reaperBelow then
		return 0
	end
	return tick * (Trapper.reaperMul - 1)
end

-- Forest Cure: HP healed for a kill that carried your poison.
function HunterVenom.forestHeal(forestCure: number, maxHp: number): number
	return if forestCure > 0 and maxHp > 0 then maxHp * Trapper.forestCureHeal / 100 else 0
end

-- Plague's drawback: x your direct hits (poison ticks never pass here).
function HunterVenom.plagueMul(plague: number): number
	return if plague > 0 then 1 - Trapper.plagueDirectPenalty / 100 else 1
end

-- Plague: the stacks one jump carries from a bearer of `stacks`; 0 = no jump (the bearer count is full).
function HunterVenom.plagueJump(stacks: number, bearers: number): number
	if stacks <= 0 or bearers >= Trapper.plagueBearers then
		return 0
	end
	return math.min(math.floor(stacks), Trapper.plagueStacks)
end

-- Basilisk Venom: do your poisons on this target stop running out (a boss-like target within basiliskRange)?
function HunterVenom.basiliskHolds(basilisk: number, bossLike: boolean, distance: number?): boolean
	return basilisk > 0 and bossLike and distance ~= nil and distance <= Trapper.basiliskRange
end

return table.freeze(HunterVenom)
