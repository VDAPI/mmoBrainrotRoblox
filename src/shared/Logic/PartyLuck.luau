--!strict
-- Kaplan A (pakiet I2), the Party Luck road of the Fortune Cleric and its crown. Pure rules; Skills/Context (rollDice,
-- Context.healDie), Skills/Dice (sharedChance, autoRoll) and StatusEffectService.Extend apply them. Every number comes
-- from the node's data (breakpoint fields of Roll of the Dice / Heal, the hook autoRoll):
--   healDie      Lucky Heal (Heal bp.healDie = { sides, on }): a die of `sides` faces at each Heal; `on` or more
--                gives the healed ally one face of Roll of the Dice for half its time (one rng:int)
--   extendBy     Long Streak (dice bp.rollExtend = { seconds, max }): each roll in a fight lengthens the faces the
--                ally already has by `seconds`, at most `max` s in total per face application (`added` so far)
--   boldMul      Fortune Favours the Bold (dice bp.rollBold = { hp, mul }): below `hp` % of the caster's max HP the
--                faces of the roll are `mul` times as strong
--   sharedMana   Shared Chance (dice bp.rollSharedCrit = { pct, every }): a crit of an ally holding the caster's face
--                gives the caster `pct` % of max mana, at most once per `every` s (`lastAt` = the last time, nil = never)
--   autoDue      Eternal Wheel (hook autoRoll = seconds): a roll for the party is due every `interval` s while the
--                caster fights (`lastAt` = the last one, nil = never: due at once)

local Rng = require("./Rng")

local PartyLuck = {}

export type HealDie = { sides: number, on: number }
export type Extend = { seconds: number, max: number }
export type Bold = { hp: number, mul: number }
export type SharedCrit = { pct: number, every: number }

function PartyLuck.healDie(rng: Rng.Rng, spec: HealDie?): (boolean, number)
	if spec == nil or spec.sides < 1 then
		return false, 0
	end
	local sides = math.floor(spec.sides)
	local face = rng:int(1, sides)
	return face >= spec.on, face
end

function PartyLuck.extendBy(added: number, spec: Extend?): number
	if spec == nil or spec.seconds <= 0 then
		return 0
	end
	return math.max(0, math.min(spec.seconds, spec.max - added))
end

function PartyLuck.boldMul(hp: number, maxHp: number, spec: Bold?): number
	if spec == nil or maxHp <= 0 or hp <= 0 then
		return 1
	end
	return if hp / maxHp * 100 < spec.hp then spec.mul else 1
end

function PartyLuck.sharedMana(maxMana: number, spec: SharedCrit?, lastAt: number?, now: number): number
	if spec == nil or maxMana <= 0 or spec.pct <= 0 then
		return 0
	end
	if lastAt ~= nil and now - lastAt < spec.every then
		return 0
	end
	return maxMana * spec.pct / 100
end

function PartyLuck.autoDue(lastAt: number?, now: number, interval: number): boolean
	if interval <= 0 then
		return false
	end
	return lastAt == nil or now - lastAt >= interval
end

return PartyLuck
