--!strict
-- Cleric A, the crown of the Healer and of Fortune (package G2). Pure rules; SkillService, ResourceService (the
-- fight's start) and Skills/Context.healFrom apply them. Numbers: Data/Skills.HEALER_CROWN; the hooks come from
-- the nodes (Logic/Paths.hooks):
--   resets      Second Breath (resetOnce = 100) / Second Chance (resetOnce = 33, a d6 showing 5 or 6): the first
--               cast of HEALER_CROWN.resetSkill in a fight rolls once; a hit leaves it without a cooldown. A fight
--               is keyed by its start (ResourceService.CombatStart), so the roll comes back in the next one.
--   share       Bond (selfShare = %): that share of the HP a heal restored to another player heals the healer
--   boostReady  Rescue Flash (nextHealBoost = extra %): the next HEALER_CROWN.boostSkill every boostEvery s ignores
--               its cooldown and cast time and heals x boostMul; `usedAt` nil = never used (ready)
--   freeCast    Tireless (freeOpen = seconds): a cast of the skill types in HEALER_CROWN.freeTypes costs no mana in
--               the first seconds of a fight; out of a fight (`combatAge` nil) the cast opens one, so it is free too

local SkillData = require("../Data/Skills")

local CROWN = SkillData.HEALER_CROWN

local HealerCrown = {}

HealerCrown.HOOKS = table.freeze({
	resetOnce = "resetOnce",
	selfShare = "selfShare",
	nextHealBoost = "nextHealBoost",
	freeOpen = "freeOpen",
})

-- (the cooldown is skipped, the fight's roll is spent). `usedIn` = the fight key of the last roll, `fight` = this
-- fight's key, `roll` in [0, 1) (Logic/Rng.next).
function HealerCrown.resets(
	hook: number,
	skillId: string,
	usedIn: number?,
	fight: number?,
	roll: number
): (boolean, boolean)
	if hook <= 0 or skillId ~= CROWN.resetSkill or fight == nil or usedIn == fight then
		return false, false
	end
	return roll < math.min(hook, 100) / 100, true
end

function HealerCrown.share(hook: number, healed: number, onSelf: boolean): number
	if hook <= 0 or onSelf or healed <= 0 then
		return 0
	end
	return healed * hook / 100
end

function HealerCrown.boostReady(hook: number, skillId: string, usedAt: number?, t: number): boolean
	return hook > 0 and skillId == CROWN.boostSkill and (usedAt == nil or t - usedAt >= CROWN.boostEvery)
end

function HealerCrown.boostMul(hook: number): number
	return 1 + math.max(0, hook) / 100
end

-- Seconds until the boost is back (0 = ready).
function HealerCrown.boostIn(usedAt: number?, t: number): number
	return if usedAt == nil then 0 else math.max(0, CROWN.boostEvery - (t - usedAt))
end

function HealerCrown.freeCast(hook: number, skillType: string, resource: string?, combatAge: number?): boolean
	if hook <= 0 or resource ~= "mana" or not (CROWN.freeTypes :: { [string]: boolean })[skillType] then
		return false
	end
	return combatAge == nil or combatAge < hook
end

return HealerCrown
