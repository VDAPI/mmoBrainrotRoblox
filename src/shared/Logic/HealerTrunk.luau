--!strict
-- Cleric A, the Healer's trunk and the crown's Clean Touch (package G1). Pure rules; Skills/Context, SkillService,
-- ResourceService, StatusEffectService, Skills/Types/Support and UI/Screens/PartyFrames apply them.
--   relief        Soothing Hand (hook reliefHeal = reduction %): a heal on a living target below
--                 HEALER.reliefBelow % of max HP (before the heal) gives it that damage reduction (0 = none)
--   dying         the party frames pulse a living member below HEALER.reliefBelow % (only with the reliefHeal hook)
--   manaRegenMul  Calm Breath (hook idleRegen = extra %): mana regenerates x(1 + hook / 100) after
--                 HEALER.idleSeconds without a cast and with no channel running (`sinceCast` nil = never cast)
--   cleanseLimit  the breakpoint field cleanse: true = every harmful effect (nil limit), n = at most n of them
--   mergeCleanse  two sources of cleanse on one skill: true wins, numbers add up
--   cleansePick   which harmful effects a limited cleanse takes: the ones with the most time left (ties: the
--                 newest); indices in descending order, so removing them one by one keeps the others in place
-- Steady Hand (hook uninterruptible) lives in Logic/Channel.resists.

local SkillData = require("../Data/Skills")

local HEALER = SkillData.HEALER

local HealerTrunk = {}

HealerTrunk.HOOKS = table.freeze({
	relief = "reliefHeal",
	idleRegen = "idleRegen",
	uninterruptible = "uninterruptible",
})

local function below(hp: number, maxHp: number): boolean
	return maxHp > 0 and hp > 0 and hp / maxHp * 100 < HEALER.reliefBelow
end

function HealerTrunk.relief(hook: number, hpBefore: number, maxHp: number): number
	if hook <= 0 or not below(hpBefore, maxHp) then
		return 0
	end
	return hook
end

function HealerTrunk.dying(hp: number, maxHp: number, dead: boolean?): boolean
	return not dead and below(hp, maxHp)
end

function HealerTrunk.manaRegenMul(hook: number, sinceCast: number?, channelling: boolean): number
	if hook <= 0 or channelling or (sinceCast ~= nil and sinceCast < HEALER.idleSeconds) then
		return 1
	end
	return 1 + hook / 100
end

-- (cleanses at all, the limit: nil = every harmful effect)
function HealerTrunk.cleanseLimit(field: (boolean | number)?): (boolean, number?)
	if field == true then
		return true, nil
	end
	if type(field) == "number" and field >= 1 then
		return true, math.floor(field)
	end
	return false, nil
end

function HealerTrunk.mergeCleanse(a: (boolean | number)?, b: (boolean | number)?): (boolean | number)?
	if a == true or b == true then
		return true
	end
	local sum = (if type(a) == "number" then a else 0) + (if type(b) == "number" then b else 0)
	if sum > 0 then
		return sum
	end
	return if a == false or b == false then false else nil
end

export type Entry = { harmful: boolean, expiresAt: number, appliedAt: number? }

function HealerTrunk.cleansePick(entries: { Entry }, limit: number?): { number }
	local picked: { number } = {}
	for i, entry in entries do
		if entry.harmful then
			table.insert(picked, i)
		end
	end
	if limit ~= nil and #picked > limit then
		table.sort(picked, function(a: number, b: number): boolean
			local ea, eb = entries[a], entries[b]
			if ea.expiresAt ~= eb.expiresAt then
				return ea.expiresAt > eb.expiresAt
			end
			local aa, ab = ea.appliedAt or 0, eb.appliedAt or 0
			if aa ~= ab then
				return aa > ab
			end
			return a > b
		end)
		for i = #picked, limit + 1, -1 do
			table.remove(picked, i)
		end
	end
	table.sort(picked, function(a: number, b: number): boolean
		return a > b
	end)
	return picked
end

return HealerTrunk
