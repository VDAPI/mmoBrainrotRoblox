--!strict
-- Cleric A, Slayer (drzewka/kaplan pakiet M): the mark. Pure; numbers in Data/Skills.MARK, the node numbers are passive
-- hooks (Logic/Paths.passiveTotals). The server (CombatService: DealDamage, the monster's death) only calls these.
--   * mark (hook = vulnerability %): a player's skill hit on an enemy without a live mark marks it for MARK.duration s.
--     The mark is a vulnerability (effect skillId MARK.key, category enemyWeak) that counts only for its owner's hits.
--     One mark per enemy: a marked enemy is never marked again, by anyone.
--   * markRefresh (hook = seconds): the owner's hit keeps the mark alive at least that long (a mark hit every <= that
--     many seconds never fades).
--   * markExecute (hook = % HP): the owner's hit that leaves the bearer under that share of its HP (a kill too) arms
--     the mark; an armed mark moves on the bearer's death, with the time left, to the nearest unmarked enemy within
--     MARK.jumpRadius (not armed again until it is brought low there).
--   * The bearer's death pays the owner: markMana % of max mana, lastMark = a blast of that % magic attack within
--     MARK.blastRadius, markTorch = a heal of that % max HP for the party within MARK.torchRadius.

local SkillData = require("../Data/Skills")

local MARK = SkillData.MARK

local Mark = {}

Mark.KEY = MARK.key

-- Hook ids on path nodes (passive.hooks), e.g. passive = { hooks = { mark = "vuln", markMana = "mana" } }.
Mark.HOOKS = table.freeze({
	mark = "mark",
	mana = "markMana",
	refresh = "markRefresh",
	execute = "markExecute",
	lastMark = "lastMark",
	torch = "markTorch",
})

-- A running effect entry as far as the mark needs it (StatusEffectService.Effect fits).
export type Entry = { kind: string?, skillId: string?, source: any, expiresAt: number }

-- What a hit does to the mark: "new" = mark the target until `expiresAt`, "refresh" = the owner's running mark lasts
-- until `expiresAt`; nil = nothing.
export type HitAction = { action: "new" | "refresh", expiresAt: number }

export type Payout = {
	mana: number, -- mana points for the owner
	blast: number, -- magic attack multiplier of the blast around the bearer (0 = none)
	torch: number, -- % of max HP healed for the party around the bearer (0 = none)
}

-- The live mark among a target's effects (any owner), nil when unmarked.
function Mark.current(entries: { Entry }, now: number): Entry?
	for _, entry in entries do
		if
			entry.skillId == MARK.key
			and (entry.kind == nil or entry.kind == "vulnerability")
			and entry.expiresAt > now
		then
			return entry
		end
	end
	return nil
end

-- One mark per enemy.
function Mark.canMark(entries: { Entry }, now: number): boolean
	return Mark.current(entries, now) == nil
end

-- A skill hit of `owner` (vuln = its mark hook, refresh = its markRefresh hook) on a target with these effects.
function Mark.onHit(entries: { Entry }, owner: any, now: number, vuln: number, refresh: number): HitAction?
	local live = Mark.current(entries, now)
	if live == nil then
		if vuln > 0 then
			return { action = "new", expiresAt = now + MARK.duration }
		end
		return nil
	end
	if live.source == owner and refresh > 0 then
		local expiresAt = now + refresh
		if expiresAt > live.expiresAt then
			return { action = "refresh", expiresAt = expiresAt }
		end
	end
	return nil
end

-- Execution: the owner's hit leaves the bearer under `pct` % of its max HP (hpAfter <= 0 is a kill).
function Mark.executes(hpAfter: number, maxHp: number, pct: number): boolean
	return pct > 0 and maxHp > 0 and hpAfter < maxHp * pct / 100
end

-- The owner's rewards for the bearer's death; hooks by Mark.HOOKS id (missing = 0).
function Mark.payout(hooks: { [string]: number }, maxMana: number): Payout
	local function get(id: string): number
		return math.max(0, hooks[id] or 0)
	end
	return {
		mana = maxMana * get(Mark.HOOKS.mana) / 100,
		blast = get(Mark.HOOKS.lastMark) / 100,
		torch = get(Mark.HOOKS.torch),
	}
end

export type Candidate = { id: string, x: number, z: number, marked: boolean }

-- Where an armed mark goes when its bearer dies at (x, z): the nearest unmarked candidate within MARK.jumpRadius
-- (ties: the lower id), nil without one.
function Mark.jumpTarget(x: number, z: number, candidates: { Candidate }): string?
	local radius = MARK.jumpRadius
	local best: Candidate? = nil
	local bestDist = math.huge
	for _, c in candidates do
		if c.marked then
			continue
		end
		local d = (c.x - x) ^ 2 + (c.z - z) ^ 2
		if d <= radius * radius and (d < bestDist or (d == bestDist and best ~= nil and c.id < best.id)) then
			best = c
			bestDist = d
		end
	end
	return if best then best.id else nil
end

return Mark
