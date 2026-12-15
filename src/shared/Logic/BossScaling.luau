--!strict
-- Boss numbers (DESIGN §16). Pure functions (Lune tests).

local Bosses = require("../Data/Bosses")
local Config = require("../Config")
local Time = require("./Time")
local Types = require("../Types")

local BossScaling = {}

-- HP multiplier on top of a normal monster of the boss's level (x the boss's own hpMul). S134: the same for every
-- party (Data/Bosses.HP_BASE; before: 30 x (1 + 0.6 x (players - 1))), a bigger party only kills it faster.
function BossScaling.hpMultiplier(): number
	return Bosses.HP_BASE
end

-- Owner 2026-12-09 (Data/Bosses.FEW): HP and damage multipliers of a dungeon boss against a party of `party` players
-- (HP: the party at the start of the fight; damage: the members on the arena map now). 2026-12-15: every party size
-- has its row (5+ = the last), 2+ players also x the boss's `partyHp`. The world boss: 1.
function BossScaling.fewMul(def: Bosses.BossDef, party: number): (number, number)
	if def.world then
		return 1, 1
	end
	local n = math.clamp(math.floor(party), 1, #Bosses.FEW)
	local few = Bosses.FEW[n]
	local hp = few.hp * (if n >= 2 then def.partyHp or 1 else 1)
	return hp, few.damage
end

-- 2026-12-15 (Data/Bosses.FEW `channel`): the share of the boss's max HP a channel's breakPct counts from (a party of
-- `party` at the start of the fight): the break needs as much damage as before the party HP rows. The world boss: 1.
function BossScaling.channelShare(def: Bosses.BossDef, party: number): number
	if def.world then
		return 1
	end
	local hp = BossScaling.fewMul(def, party)
	local few = Bosses.FEW[math.clamp(math.floor(party), 1, #Bosses.FEW)]
	return few.channel / hp
end

-- Owner 2026-12-09 (Data/Bosses.FURY): the share of max HP the fury pulse number `pulse` (1-based) takes off.
function BossScaling.furyPct(pulse: number): number
	local fury = Bosses.FURY
	return fury.pct + fury.grow * math.max(0, pulse - 1)
end

-- Seconds of fight when the first fury pulse lands (a dungeon boss; nil for the world boss).
function BossScaling.furyStart(def: Bosses.BossDef): number?
	if def.world then
		return nil
	end
	return def.enrageAfter + Bosses.FURY.after
end

-- Seconds of fight by which the fury has taken a whole max HP off a fighter who heals nothing (the hard wall).
function BossScaling.furyWall(def: Bosses.BossDef): number?
	local start = BossScaling.furyStart(def)
	if not start then
		return nil
	end
	local total, pulse = 0, 0
	while total < 1 do
		pulse += 1
		total += BossScaling.furyPct(pulse)
	end
	return start + (pulse - 1) * Bosses.FURY.every
end

-- Item drops: 3–4 (rolled by the caller) + 1 per player above 3.
-- Phase (1-based) for an HP fraction and descending thresholds like { 0.7, 0.35 }.
function BossScaling.phaseFor(hpFraction: number, thresholds: { number }): number
	local phase = 1
	for i, threshold in thresholds do
		if hpFraction <= threshold then
			phase = i + 1
		end
	end
	return phase
end

-- lochy-R01 (Grimrok P6): the helpers of a summon for a party of `party` (Data/Bosses Summon.byParty: [1] solo, [2] a
-- pair; a bigger party and a summon without it: `count`).
function BossScaling.summonCount(summon: Bosses.Summon, party: number): number
	local byParty = summon.byParty
	local n = math.max(1, math.floor(party))
	return if byParty and byParty[n] then byParty[n] else summon.count
end

-- Attempts at this boss today (S30: runs store { day = UTC day number, n = attempts that day }). Since 2026-10-10 a
-- failed run (timeout or wipe) uses an attempt too; `k` counts the kills only (older entries: k = n).
function BossScaling.runsToday(runs: { [string]: Types.BossRun }?, bossId: string, now: number): number
	local entry = runs and runs[bossId]
	if type(entry) ~= "table" or entry.day ~= Time.dayNumber(now) then
		return 0
	end
	return math.max(0, tonumber(entry.n) or 0)
end

-- Kills of this boss today (they raise the Legendary / Mythic chances; a failed attempt does not).
function BossScaling.killsToday(runs: { [string]: Types.BossRun }?, bossId: string, now: number): number
	local entry = runs and runs[bossId]
	if type(entry) ~= "table" or entry.day ~= Time.dayNumber(now) then
		return 0
	end
	return math.max(0, tonumber(entry.k) or tonumber(entry.n) or 0)
end

-- Whether the character used all its attempts at this boss today (`limit` defaults to Config.Boss.dailyRuns).
function BossScaling.isLocked(runs: { [string]: Types.BossRun }?, bossId: string, now: number, limit: number?): boolean
	return BossScaling.runsToday(runs, bossId, now) >= (limit or Config.Boss.dailyRuns)
end

-- The runs entry after one more attempt now (`killed` = the boss died, which also counts a kill).
function BossScaling.addRun(
	runs: { [string]: Types.BossRun }?,
	bossId: string,
	now: number,
	killed: boolean?
): Types.BossRun
	return {
		day = Time.dayNumber(now),
		n = BossScaling.runsToday(runs, bossId, now) + 1,
		k = BossScaling.killsToday(runs, bossId, now) + (if killed == false then 0 else 1),
	}
end

-- Seconds until the daily reset (00:00 UTC).
function BossScaling.untilReset(now: number): number
	return (Time.dayNumber(now) + 1) * 86400 - now
end

-- Minimum character level to enter a boss dungeon (S134c: boss level - Bosses.ENTRY_GAP; before: - 5).
function BossScaling.requiredLevel(bossLevel: number): number
	return bossLevel - Bosses.ENTRY_GAP
end

-- S134c: the level of the boss quest and the weekly boss contract (boss level - Bosses.QUEST_GAP, the old entry
-- level: both stay in the S98 quest budget bands) and the reference level of a lower winner's EXP (Exp.bossExpFor).
function BossScaling.questLevel(bossLevel: number): number
	return bossLevel - Bosses.QUEST_GAP
end

return BossScaling
