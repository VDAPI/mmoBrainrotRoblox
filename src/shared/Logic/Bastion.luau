--!strict
-- Cleric A, the Bastion road of the Healer (package E; Data/Skills.BASTION). Pure rules; Skills/Types/Support,
-- Skills/Bastion, Skills/Context and StatusEffectService apply them.
--   extraTargets   Twin Shield (bp.extraTargets): up to `n` more bearers of a shield cast, allies without any shield,
--                  the most wounded first (full HP counts too: the shield comes before the blow); ties: the first
--   passTarget     Passing Shield (bp.shieldPass): the most wounded ally below full HP without a shield (nil when none)
--   passRest       the part of an expiring shield that moves on: its unspent rest, never from a passed shield (once
--                  per cast) and never from a broken one (rest 0)
--   lethalSaved    a shield took a blow that would have killed: before the shield it was at least the HP, after it
--                  less (Warden, hook wardenSave)
--   wardenShield   Warden's shield: `pct` % of the saved ally's max HP
--   autoShieldDue  Last Ward (hook autoShield %): an ally alive below the hook % of max HP and the Cleric's cooldown
--                  over (`readyAt` = the time it ends, nil = never used)
--   shieldDuration Living Fortress (hook fortressShield): the shields of BASTION.shields last BASTION.fortressFuse s
--   fortressGrow   Living Fortress: the overheal added to the Cleric's running shield on the target, so that it never
--                  goes over `capPct` % of the target's max HP (0 when it already is there)

local SkillData = require("../Data/Skills")

local BASTION = SkillData.BASTION

local Bastion = {}

export type Candidate = { fraction: number, shielded: boolean }

function Bastion.extraTargets(candidates: { Candidate }, n: number): { number }
	local picked: { number } = {}
	local taken: { [number]: boolean } = {}
	for _ = 1, math.max(0, math.floor(n)) do
		local best, bestFraction = nil, math.huge
		for i, c in candidates do
			if not taken[i] and not c.shielded and c.fraction < bestFraction then
				best, bestFraction = i, c.fraction
			end
		end
		if not best then
			break
		end
		taken[best] = true
		table.insert(picked, best)
	end
	return picked
end

function Bastion.passTarget(candidates: { Candidate }): number?
	local best, bestFraction = nil, 1
	for i, c in candidates do
		if not c.shielded and c.fraction < bestFraction then
			best, bestFraction = i, c.fraction
		end
	end
	return best
end

function Bastion.passRest(rest: number, passed: boolean): number
	if passed or rest < 1 then
		return 0
	end
	return rest
end

function Bastion.lethalSaved(hp: number, before: number, after: number): boolean
	return hp > 0 and before >= hp and after < hp
end

function Bastion.wardenShield(maxHp: number, pct: number): number
	if pct <= 0 or maxHp <= 0 then
		return 0
	end
	return maxHp * pct / 100
end

function Bastion.autoShieldDue(hp: number, maxHp: number, hookPct: number, readyAt: number?, now: number): boolean
	if hookPct <= 0 or hp <= 0 or maxHp <= 0 or hp / maxHp * 100 >= hookPct then
		return false
	end
	return readyAt == nil or now >= readyAt
end

function Bastion.autoShieldReadyAt(now: number): number
	return now + BASTION.autoCooldown
end

function Bastion.shieldDuration(skillId: string, duration: number, fortressHook: number): number
	if fortressHook > 0 and BASTION.shields[skillId] then
		return BASTION.fortressFuse
	end
	return duration
end

function Bastion.fortressGrow(current: number, overflow: number, maxHp: number, capPct: number): number
	if overflow <= 0 or capPct <= 0 or maxHp <= 0 then
		return 0
	end
	local cap = maxHp * capPct / 100
	return math.max(0, math.min(current + overflow, cap) - current)
end

return Bastion
