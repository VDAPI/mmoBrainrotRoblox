--!strict
-- Cooldown charges granted by hooks (Hunter A P6d: Retreat / Elusive give Disengage 2 / 3 charges). Pure. The charges
-- themselves are Logic/Roll's (Roll.newCharges, chargeCast...: any skill, SkillService castCharges); this only says how
-- many a cast has: the skill's own (behaviour cdCharges, Logic/Spring.charges) plus the hook's extra ones, under a cap.
-- A skill without a hook entry keeps exactly its own value, so nothing changes for the other skills.

local SkillCharges = {}

-- The charges of one cast: `base` (the skill's own, nil = 1 charge) + `extra` (a hook total, whole charges, never
-- below 0), at most `cap` (nil = no cap; the cap never takes away the skill's own charges). nil when the result is a
-- plain cooldown (1 charge), so the caller can hand it straight to castCharges.
function SkillCharges.count(base: number?, extra: number?, cap: number?): number?
	local own = math.max(1, math.floor(base or 1))
	local added = math.max(0, math.floor(extra or 0))
	if added == 0 then
		return base
	end
	local total = own + added
	if cap ~= nil then
		total = math.max(own, math.min(total, math.floor(cap)))
	end
	return if total > 1 then total else nil
end

-- The hook that adds charges to `skillId` in `hooks` (skill id -> hook id), nil for every other skill.
function SkillCharges.hookFor(hooks: { [string]: string }, skillId: string): string?
	return hooks[skillId]
end

return SkillCharges
