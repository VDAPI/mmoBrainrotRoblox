--!strict
-- The Falconer's Guide and Skirmisher (Hunter A P6d; lowca/A/PROJEKT.md §3, Data/HunterRules/Scout). Pure: every
-- function takes the hook totals (0 = the node is missing) and returns the value as it was when the hook is 0.
-- Services/HunterScoutService, Skills/HunterScout, Skills/Context (the Mark), SkillService (Quick Mark, Retreat),
-- StatusEffectService (Harass) call it; Vigilance and Warning are CombatService's red-zone rule (S77) with the
-- new hooks added to the old ones.

local Scout = require("../Data/HunterRules/Scout")

local HunterScout = {}

export type Mark = { value: number, duration: number, jump: number? }

local function on(value: number?): boolean
	return (value or 0) > 0
end

-- The Hunter's Mark as it lands: Deep Mark (+deep %, on a monster it lasts deepMarkDuration: "it does not fall"; on a
-- player the skill's own duration stays, PvP marks still end) and Wounded Trail (the Mark jumps `trail` studs when its
-- monster dies, at least the breakpoint's markJump).
function HunterScout.mark(base: Mark, deep: number?, trail: number?, onPlayer: boolean): Mark
	local out: Mark = { value = base.value, duration = base.duration, jump = base.jump }
	if on(deep) then
		out.value += deep :: number
		if not onPlayer then
			out.duration = math.max(out.duration, Scout.deepMarkDuration)
		end
	end
	if on(trail) then
		out.jump = math.max(out.jump or 0, trail :: number)
	end
	return out
end

-- Quick Mark: the Hunter's Mark cooldown cut by `fast` % (at most maxMarkCdr %).
function HunterScout.markCooldown(cooldown: number, fast: number?): number
	if not on(fast) then
		return cooldown
	end
	return cooldown * (1 - math.min(fast :: number, Scout.maxMarkCdr) / 100)
end

-- Harass: a slow of the bearer `harass` % stronger (StatusEffectService.SlowFactor still caps the speed lost).
function HunterScout.slow(value: number, harass: number?): number
	if not on(harass) then
		return value
	end
	return value * (1 + (harass :: number) / 100)
end

-- Duel: x (1 + duel %) on a player target while no other living player stands within duelRadius of either of you
-- (`others` = those players, the two duelists left out).
function HunterScout.duelMul(targetIsPlayer: boolean, others: number, duel: number?): number
	if not on(duel) or not targetIsPlayer or others > 0 then
		return 1
	end
	return 1 + (duel :: number) / 100
end

-- Commander: the crit points a hit gets from the Marks on its target: the largest commander hook among the Marks'
-- owners that are the attacker or its allies (`marks` = { { ally = boolean, commander = hook } }).
function HunterScout.commanderCrit(marks: { { ally: boolean, commander: number } }): number
	local best = 0
	for _, entry in marks do
		if entry.ally and entry.commander > best then
			best = entry.commander
		end
	end
	return best
end

-- The keystone Elusive's drawback: the % of max HP (negative, for a stat source's pct) the frailty hook takes.
function HunterScout.frailtyPct(frailty: number?): number
	if not on(frailty) then
		return 0
	end
	return -math.min(frailty :: number, Scout.maxFrailty)
end

-- Whether `skillId` is a Hunter pool's O1 (Shadow Step, Decoy).
function HunterScout.isEscape(skillId: string): boolean
	return Scout.ESCAPE_SKILLS[skillId] == true
end

return HunterScout
