--!strict
-- Hunter A P1 (Data/HunterRules/Focus, lowca/A/PROJEKT.md §1): the Marksman's Focus. Pure. Standing still charges
-- Focus (one charge per chargeTime seconds of standing, x the Slayer's factor on a boss, up to the charges Long Breath
-- allows); the next shot (a basic attack or a skill's main hit) spends one charge for +bonus % (a crossbow
-- +crossbowBonus %) and pierces (pierce % of the hit on the next enemy behind). Services/HunterFocusService keeps the
-- state per player (10 Hz, only characters with the hook); nothing here changes its input.

local Focus = require("../Data/HunterRules/Focus")

export type Rules = typeof(Focus)
-- The last sampled flat position and the seconds stood still toward the next charge (already x the speed).
export type State = { x: number, z: number, still: number }
-- The DealOptions fields that tell a shot (CombatService.DealDamage options).
export type ShotOptions = { noProc: boolean?, consumeShot: boolean?, basic: boolean?, skill: string? }

local HunterFocus = {}

HunterFocus.RULES = Focus

local CROSSBOWS: { [string]: boolean } = { crossbow = true, heavycrossbow = true }

-- Is the main weapon's item type a crossbow (Data/Classes hunter weaponTypes)?
function HunterFocus.isCrossbow(weaponType: string?): boolean
	return weaponType ~= nil and CROSSBOWS[weaponType] == true
end

-- Charges the character may hold: maxCharges, with Long Breath (`longBreath` hook > 0) its count (a value of 2 or more
-- is the count itself, else rules.longBreathCharges).
function HunterFocus.maxCharges(longBreath: number, rules: Rules?): number
	local r = rules or Focus
	if longBreath <= 0 then
		return r.maxCharges
	end
	local count = if longBreath >= 2 then math.floor(longBreath) else r.longBreathCharges
	return math.max(r.maxCharges, count)
end

-- Charge speed: x1, with the Slayer (`slayer` hook > 0) on a boss its factor (a value of 2 or more is the factor
-- itself, else rules.bossChargeMul).
function HunterFocus.chargeSpeed(slayer: number, onBoss: boolean, rules: Rules?): number
	local r = rules or Focus
	if slayer <= 0 or not onBoss then
		return 1
	end
	return if slayer >= 2 then slayer else r.bossChargeMul
end

-- Did the character stay put since the sampled state (at most stillTolerance studs flat)?
function HunterFocus.still(state: State, x: number, z: number, rules: Rules?): boolean
	local r = rules or Focus
	return math.sqrt((x - state.x) ^ 2 + (z - state.z) ^ 2) <= r.stillTolerance
end

-- One sample: the character stands at (x, z) `dt` seconds after the last one, holding `charges` of `max`. A move over
-- stillTolerance studs since the last sample starts the count again; a full character banks nothing. Returns the new
-- state and how many charges to add now.
function HunterFocus.step(
	state: State?,
	x: number,
	z: number,
	dt: number,
	speed: number,
	charges: number,
	max: number,
	rules: Rules?
): (State, number)
	local r = rules or Focus
	if state == nil then
		return { x = x, z = z, still = 0 }, 0
	end
	if not HunterFocus.still(state, x, z, r) then
		return { x = x, z = z, still = 0 }, 0
	end
	if charges >= max then
		return { x = x, z = z, still = 0 }, 0
	end
	local still = state.still + math.max(0, dt) * math.max(0, speed)
	local gain = math.min(math.floor(still / r.chargeTime + 1e-9), max - charges)
	if gain > 0 then
		still -= gain * r.chargeTime
		if charges + gain >= max then
			still = 0
		end
	end
	return { x = x, z = z, still = math.max(0, still) }, gain
end

-- Does this hit spend a charge: a basic attack or a skill's own hit that consumes "next shot" buffs (not a second hit,
-- a splash, a pierce, a pet's or a zone's tick without a skill).
function HunterFocus.spends(options: ShotOptions?): boolean
	if options == nil or options.noProc == true or options.consumeShot == false then
		return false
	end
	return options.basic == true or options.skill ~= nil
end

-- The last charged skill shot: the skill and when (os.clock) its charge was spent.
export type Spent = { skill: string, at: number }

-- Is this hit another target of the cast that just spent a charge (same skill within castWindow)? Then it shares the
-- bonus without a charge of its own, so an area skill never drains every charge at once.
function HunterFocus.sameCast(last: Spent?, options: ShotOptions?, now: number, rules: Rules?): boolean
	local r = rules or Focus
	if last == nil or options == nil or options.basic == true or options.skill ~= last.skill then
		return false
	end
	return now - last.at <= r.castWindow
end

-- The charged shot: (damage multiplier, pierce %) for the weapon.
function HunterFocus.shot(crossbow: boolean, rules: Rules?): (number, number)
	local r = rules or Focus
	local bonus = if crossbow then r.crossbowBonus else r.bonus
	return 1 + bonus / 100, r.pierce
end

return HunterFocus
