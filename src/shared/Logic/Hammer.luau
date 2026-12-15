--!strict
-- Cleric A, Slayer, Hammer road (drzewka/kaplan pakiet C). Pure; numbers in Data/Skills.HAMMER, the node numbers are
-- passive hooks (Logic/Paths.passiveTotals) or breakpoint fields of a modify node (Logic/Skills.effective).
--   * stunSpread (hook = % of the duration, Wave): a stun of the player on an enemy also stuns the other enemies within
--     HAMMER.spreadRadius for that share of its time; never bosses or Elite II, and the copies never spread again
--     (StatusEffectService.Stunned -> CombatService).
--   * emberStacks (hook = the most stacks, Embers): every enemy an area skill of the player hits adds one stack (once
--     per enemy and cast, not the cast that spent them); at the most stacks the cast of HAMMER.emberSkill spends them
--     all: it costs nothing and its radius is x HAMMER.emberRadiusMul (SkillService.cast, Skills/Context.damage).
--   * cdrEveryN (hook = N, Forge of Wrath): every N-th enemy an area skill hits in one cast takes HAMMER.cdrSec s off
--     every running cooldown, at most HAMMER.cdrMax times per cast (Skills/Context.damage, services.ReduceCooldowns).
--   * breakpoint fields: `followZone` (Burning Trail, Wandering Spring: the cast's healing field and lingering zones
--     move with the caster, Skills/Context), `pullReach` (Pull: the cast first pulls the enemies within its radius +
--     pullReach to Logic/Knockback.PULL_GAP of the caster, Logic/Skills.pullRadius; circleSelf waits Push.DURATION).
--   * uncapped area skills of the keystone are Logic/Drawbacks' `uncappedArea` hook (pakiet Z).

local SkillData = require("../Data/Skills")

local HAMMER = SkillData.HAMMER

local Hammer = {}

Hammer.SPREAD_KEY = HAMMER.spreadKey
Hammer.EMBER_KEY = HAMMER.emberKey

-- Hook ids on path nodes (passive.hooks), e.g. passive = { hooks = { stunSpread = "share" } }.
Hammer.HOOKS = table.freeze({
	stunSpread = "stunSpread",
	embers = "emberStacks",
	cdrEveryN = "cdrEveryN",
})

-- Seconds of a spread copy of a stun of `duration` s (0 = no spread).
function Hammer.spreadDuration(duration: number, pct: number): number
	if pct <= 0 or duration <= 0 then
		return 0
	end
	return duration * pct / 100
end

-- Whether a stun application spreads: a player's (source) stun that is not itself a copy, with the hook on.
function Hammer.spreads(fromPlayer: boolean, copy: boolean, pct: number): boolean
	return fromPlayer and not copy and pct > 0
end

export type Candidate = { id: any, x: number, z: number, bossLike: boolean }

-- Ids of the enemies a stun on `fromId` at (x, z) spreads to: within HAMMER.spreadRadius (flat), never the stunned
-- one, never bosses; in the order of the list.
function Hammer.spreadTargets(fromId: any, x: number, z: number, list: { Candidate }): { any }
	local found = {}
	local radius = HAMMER.spreadRadius
	for _, c in list do
		local dx, dz = c.x - x, c.z - z
		if c.id ~= fromId and not c.bossLike and dx * dx + dz * dz <= radius * radius then
			table.insert(found, c.id)
		end
	end
	return found
end

-- Whether a hit adds an Embers stack: an area skill's main hit on an enemy not counted yet in this cast, and the
-- cast did not spend the Embers.
function Hammer.emberGains(maxStacks: number, area: boolean, main: boolean, counted: boolean, spent: boolean): boolean
	return maxStacks > 0 and area and main and not counted and not spent
end

-- Whether the Embers are full (the ember skill's next cast spends them).
function Hammer.emberFull(stacks: number, maxStacks: number): boolean
	return maxStacks > 0 and stacks >= maxStacks
end

-- Whether `skillId` is the skill that spends full Embers.
function Hammer.spendsEmbers(skillId: string): boolean
	return skillId == HAMMER.emberSkill
end

-- The radius of the cast that spent the Embers.
function Hammer.emberRadius(radius: number): number
	return radius * HAMMER.emberRadiusMul
end

-- Forge of Wrath: seconds off every cooldown after the `count`-th distinct enemy of an area cast (`used` cuts so far
-- in this cast); 0 = none.
function Hammer.forgeCut(n: number, count: number, used: number): number
	if n <= 0 or count <= 0 or used >= HAMMER.cdrMax then
		return 0
	end
	n = math.max(1, math.floor(n))
	return if count % n == 0 then HAMMER.cdrSec else 0
end

return Hammer
