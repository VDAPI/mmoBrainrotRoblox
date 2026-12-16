--!strict
-- Hunter A P6b (lowca/A/PROJEKT.md §1, numbers Data/HunterRules/Marksman): the pure rules of the Marksman's nodes.
-- Services/HunterMarksmanService reads the hooks (HunterRules.HOOKS "marks*") and calls these; nothing here knows a
-- player. S1 / S2 / S3 are the skill roles of the weapon pools (Data/Skills role), so the Bow and the Crossbow follow
-- the same rules: Aimed Shot / Heavy Bolt, Double Shot / Venom Arrow, Heartseeker / Deadly Bolt.

local MarksmanData = require("../Data/HunterRules/Marksman")
local SkillData = require("../Data/Skills")

export type Rules = typeof(MarksmanData)

-- Weak Spot: the selected target the stacks belong to
export type WeakState = { target: string?, stacks: number }

-- Countdown: crits counted toward the S3's reset, the last reset, the cast the last counted crit came from
export type CountdownState = { count: number, resetAt: number?, skill: string?, at: number? }

local HunterMarksman = {}

HunterMarksman.RULES = MarksmanData
HunterMarksman.CLASS = "Hunter"

local function rulesOf(rules: Rules?): Rules
	return rules or MarksmanData
end

-- The pool role of a skill (Data/Skills role: "S1", "S3", "A1", ...); nil for a basic attack or an unknown id.
function HunterMarksman.roleOf(skillId: string?): string?
	if skillId == nil then
		return nil
	end
	local def = SkillData.get(skillId)
	return if def then def.role else nil
end

-- Every Hunter skill with this role, in data order (both pools: S1 = aimedShot, heavyBolt).
function HunterMarksman.roleSkills(role: string): { string }
	local out: { string } = {}
	local list: { SkillData.SkillDef } = SkillData.byClass[HunterMarksman.CLASS] or {}
	for _, def in list do
		if def.role == role then
			table.insert(out, def.id)
		end
	end
	return out
end

-- The S3 skill's own finisher line (Heartseeker: hp 20), nil without one.
function HunterMarksman.ownFinisherHp(skillId: string?): number?
	local def = if skillId then SkillData.get(skillId) else nil
	local finisher: any = def and def.finisher
	return if finisher and type(finisher.hp) == "number" then finisher.hp else nil
end

-- HP % of a target (0..100); a target without numbers counts as full.
function HunterMarksman.hpPct(hp: number?, maxHp: number?): number
	if not hp or not maxHp or maxHp <= 0 then
		return 100
	end
	return math.clamp(hp / maxHp * 100, 0, 100)
end

-- Weak Spot: the multiplier of a hit on `target` (`selected` = the hunter's selected target) and the state after it.
-- Hits on another enemy neither build nor reset; a new selected target starts from nothing; noProc hits do not count.
function HunterMarksman.weakSpot(
	state: WeakState,
	target: string,
	selected: string?,
	noProc: boolean,
	rules: Rules?
): number
	local r = rulesOf(rules)
	if noProc or selected == nil or target ~= selected then
		return 1
	end
	if state.target ~= target then
		state.target = target
		state.stacks = 0
	end
	local mul = 1 + state.stacks * r.weakSpotPerStack / 100
	state.stacks = math.min(r.weakSpotMax, state.stacks + 1)
	return mul
end

-- Finisher: S1 / S2 under finisherHp %.
function HunterMarksman.finisherMul(role: string?, hpPct: number, rules: Rules?): number
	local r = rulesOf(rules)
	if (role == "S1" or role == "S2") and hpPct < r.finisherHp then
		return r.finisherMul
	end
	return 1
end

-- Deadly Arrow: the S3 under deadlyHp %, except where the skill's own finisher already works (they never multiply).
function HunterMarksman.deadlyMul(role: string?, hpPct: number, ownFinisherHp: number?, rules: Rules?): number
	local r = rulesOf(rules)
	if role ~= "S3" or hpPct >= r.deadlyHp then
		return 1
	end
	if ownFinisherHp and hpPct < ownFinisherHp then
		return 1
	end
	return r.deadlyMul
end

-- One Shot (keystone): the S3 x oneShotMul and a sure crit; every other hit (basic attacks too) loses oneShotOthers %.
function HunterMarksman.oneShot(role: string?, rules: Rules?): (number, boolean)
	local r = rulesOf(rules)
	if role == "S3" then
		return r.oneShotMul, true
	end
	return 1 - r.oneShotOthers / 100, false
end

-- Lone Wolf: `alliesNear` = living party members (the hunter not counted) within loneRadius.
function HunterMarksman.loneMul(alliesNear: number, rules: Rules?): number
	local r = rulesOf(rules)
	return if alliesNear <= 0 then 1 + r.loneBonus / 100 else 1
end

-- King's Arrow: the S3's aim time.
function HunterMarksman.aimTime(castTime: number, rules: Rules?): number
	local r = rulesOf(rules)
	if castTime <= 0 then
		return castTime
	end
	return math.max(math.min(castTime, r.kingsAimMin), castTime - r.kingsAim)
end

-- Verdict: an S3 killing blow on a target that stood under verdictHp % before the hit.
function HunterMarksman.verdict(role: string?, hpBefore: number, rules: Rules?): boolean
	local r = rulesOf(rules)
	return role == "S3" and hpBefore < r.verdictHp
end

-- Countdown: does this crit count? Only skills other than the S3 (no basic attacks, no noProc hits), and the hits of
-- one cast (the same skill within castWindow) count once. Counts into `state` (up to countdownCrits).
function HunterMarksman.countCrit(
	state: CountdownState,
	skillId: string?,
	noProc: boolean,
	now: number,
	rules: Rules?
): boolean
	local r = rulesOf(rules)
	if skillId == nil or noProc or HunterMarksman.roleOf(skillId) == "S3" then
		return false
	end
	if state.skill == skillId and state.at ~= nil and now - state.at < r.castWindow then
		return false
	end
	state.skill = skillId
	state.at = now
	state.count = math.min(r.countdownCrits, state.count + 1)
	return true
end

-- Countdown: may the S3 be reset now (enough crits, the gap since the last reset passed, no One Shot)?
function HunterMarksman.countdownReady(state: CountdownState, now: number, oneShot: boolean, rules: Rules?): boolean
	local r = rulesOf(rules)
	if oneShot or state.count < r.countdownCrits then
		return false
	end
	return state.resetAt == nil or now - state.resetAt >= r.countdownGap
end

-- Countdown: the S3 was reset (the crits are spent, the gap starts).
function HunterMarksman.countdownSpent(state: CountdownState, now: number)
	state.count = 0
	state.resetAt = now
end

-- Unmoved: full Focus (`charges` at `max`, max > 0).
function HunterMarksman.unmoved(charges: number, max: number): boolean
	return max > 0 and charges >= max
end

-- Hunter's Eye (P6e): which candidate gets the Mark by itself: the strongest (a boss or an Elite II first, then the most
-- max HP; a tie the first listed); nil when there is none or the strongest already carries the hunter's Mark.
export type EyeCandidate = { key: any, maxHp: number, boss: boolean, marked: boolean }
function HunterMarksman.eyePick(eye: number, candidates: { EyeCandidate }): any
	if eye <= 0 then
		return nil
	end
	local best: EyeCandidate? = nil
	for _, c in candidates do
		if best == nil or (c.boss and not best.boss) or (c.boss == best.boss and c.maxHp > best.maxHp) then
			best = c
		end
	end
	if best == nil or best.marked then
		return nil
	end
	return best.key
end

return HunterMarksman
