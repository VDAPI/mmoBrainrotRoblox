--!strict
-- Hunter A, the Falconer (lowca/A/PROJEKT.md §3; numbers Data/HunterRules.Falcon): pure rules of the permanent falcon
-- (hook falconCompanion), Dive (falconDive) and their nodes. Skills/Companion and Services/HunterFalconService read
-- them; every rule is off while its hook is 0.
-- Marks: { [targetKey]: { [hunterKey]: expiresAt } } (Marked Prey: the falcon's target, the hunter's party +%).

local HunterRules = require("../Data/HunterRules")

local RULES = HunterRules.Falcon

local Falcon = {}

export type Marks = { [any]: { [any]: number } }

-- Rank of the permanent falcon's strikes: the Bow's Falcon bought in the bow pool, else the rank the character's level
-- would allow (at least 1: the Falconer starts at level 10, before the Falcon's unlock).
function Falcon.rank(bought: number, levelRank: number): number
	if bought > 0 then
		return bought
	end
	return math.max(1, levelRank)
end

-- % of a strike of the permanent falcon: RULES.strikePct grown like the Falcon's dmg from rank 1 (`dmgAtRank` /
-- `dmgAtRank1`), x RULES.talonsMul with Talons.
function Falcon.strikePct(dmgAtRank: number, dmgAtRank1: number, talons: number): number
	local growth = if dmgAtRank1 > 0 then dmgAtRank / dmgAtRank1 else 1
	return RULES.strikePct * growth * (if talons > 0 then RULES.talonsMul else 1)
end

-- Seconds between the permanent falcon's strikes (Lord of the Hunt: a dive every RULES.sovereignDive s).
function Falcon.interval(sovereign: number): number
	return if sovereign > 0 then RULES.sovereignDive else RULES.interval
end

-- Whether the permanent falcon's strike is a dive (x RULES.autoDiveMul, the Dive debuffs): Lord of the Hunt.
function Falcon.strikeIsDive(sovereign: number): boolean
	return sovereign > 0
end

-- The second bird of the Bow's Falcon (K2) while the permanent falcon is on: its seconds (nil = the old Falcon).
function Falcon.secondBird(companion: number): number?
	return if companion > 0 then RULES.secondBirdDuration else nil
end

-- Marked Prey's % for the party on the falcon's target (Lord of the Hunt adds RULES.sovereignMark); 0 without the node.
function Falcon.markPct(mark: number, sovereign: number): number
	if mark <= 0 then
		return 0
	end
	return RULES.markedParty + (if sovereign > 0 then RULES.sovereignMark else 0)
end

-- Multiplier of the hunter's own hit: Lord of the Hunt's drawback on every hit but the falcon's.
function Falcon.shotMul(sovereign: number, falconHit: boolean): number
	if sovereign > 0 and not falconHit then
		return 1 - RULES.sovereignShots / 100
	end
	return 1
end

-- Marks `target` by `hunter` until now + RULES.markDuration.
function Falcon.mark(marks: Marks, target: any, hunter: any, now: number)
	local entry = marks[target]
	if not entry then
		entry = {}
		marks[target] = entry
	end
	entry[hunter] = now + RULES.markDuration
end

-- The hunters whose live mark is on `target` (expired ones are dropped; an empty entry goes).
function Falcon.markers(marks: Marks, target: any, now: number): { any }
	local entry = marks[target]
	local out = {}
	if not entry then
		return out
	end
	for hunter, expiresAt in entry do
		if expiresAt > now then
			table.insert(out, hunter)
		else
			entry[hunter] = nil
		end
	end
	if next(entry) == nil then
		marks[target] = nil
	end
	return out
end

-- Drops every mark of `hunter` (the hunter left) and the empty entries.
function Falcon.unmark(marks: Marks, hunter: any)
	for target, entry in marks do
		entry[hunter] = nil
		if next(entry) == nil then
			marks[target] = nil
		end
	end
end

-- Drops every expired mark and the empty entries (a killed monster's entry would stay otherwise).
function Falcon.sweep(marks: Marks, now: number)
	for target, entry in marks do
		for hunter, expiresAt in entry do
			if expiresAt <= now then
				entry[hunter] = nil
			end
		end
		if next(entry) == nil then
			marks[target] = nil
		end
	end
end

-- Perfect Duet: whether a crit at `now` may send a dive (the last one at `last`, nil = never).
function Falcon.duetReady(last: number?, now: number): boolean
	return last == nil or now - last >= RULES.duetGap
end

-- Whether a damage option set is a falcon's own hit (the permanent falcon, the second bird, Dive): never Lord of the
-- Hunt's drawback, never a Perfect Duet trigger.
function Falcon.isFalconSkill(skillId: string?): boolean
	return skillId == "falcon" or skillId == "falconDive"
end

-- Guardian Falcon (P6e): who the falcon guards among `allies` (the hunter's living allies near it, the hunter left out):
-- the lowest share of max HP, a tie the first listed; nil when nobody (or the hook is 0).
export type Ally = { key: any, hp: number, maxHp: number }
function Falcon.guardPick(guard: number, allies: { Ally }): any
	if guard <= 0 then
		return nil
	end
	local best, bestShare = nil, math.huge
	for _, ally in allies do
		if ally.hp > 0 and ally.maxHp > 0 then
			local share = ally.hp / ally.maxHp
			if share < bestShare then
				best, bestShare = ally.key, share
			end
		end
	end
	return best
end

-- Guardian Falcon: % less damage for the guarded ally (the largest hook among its guards, at most 100); 0 = none.
function Falcon.guardPct(guards: { number }): number
	local best = 0
	for _, value in guards do
		best = math.max(best, value)
	end
	return math.min(best, 100)
end

return table.freeze(Falcon)
