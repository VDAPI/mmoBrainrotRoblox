--!strict
-- Cleric A, Fortune, Enemy's Misfortune road (drzewka/kaplan pakiet J). Pure; numbers in Data/Skills.HEX and
-- Data/Combat.pvp, the node numbers are passive hooks (Logic/Paths.passiveTotals), e.g.
-- passive = { hooks = { misfortuneOnSkill = "miss" } } with values = { miss = 5 }.
--   * misfortuneOnSkill (hook = % miss per stack, Evil Eye): the first hit of each skill cast on an enemy adds one
--     stack of Misfortune (the S61 `misfortune` kind, enemyMiss, skillId HEX.key, HEX.duration s, at most
--     HEX.maxStacks); on bosses and Elite II one stack is worth x HEX.bossMul (Skills/Context -> CombatService.AddHex).
--   * blackCat (flag, Black Cat): an enemy with the player's stacks misses (Damage.Result.missed) -> one stack jumps
--     to the nearest other enemy within HEX.catRadius (the missing one keeps its stacks).
--   * illOmen (flag, Ill Omen): a stack that fills the stacks trips the enemy: stun HEX.omenStun s and a player's
--     channel is broken; bosses and Elite II only lose the blow they wind up. The player's stacks are gone; at most
--     once per HEX.omenGap s per enemy.
--   * exposedCrit (hook = % crit, Doom): full stacks put the `exposedCrit` effect on the enemy for HEX.duration s:
--     every attacker's hits on it gain that crit chance (on a player x Combat.pvp.misfortune).
--   * cursedChance (flag, Cursed Chance keystone): stacks on bosses at full worth; every HEX.cursedTick s the enemies
--     in combat within HEX.cursedRadius hold full stacks (HEX.cursedHold s, refreshed). Its drawback is pakiet Z's
--     noCrit hook.
--   * PvP: misfortune on an attacking player counts x Combat.pvp.misfortune and at most Combat.pvp.missCap %.

local Combat = require("../Data/Combat")
local SkillData = require("../Data/Skills")

local HEX = SkillData.HEX

local Hex = {}

Hex.KEY = HEX.key
Hex.DOOM_KEY = HEX.doomKey
Hex.MAX = HEX.maxStacks

-- Hook ids on path nodes (passive.hooks).
Hex.HOOKS = table.freeze({
	onSkill = "misfortuneOnSkill",
	blackCat = "blackCat",
	illOmen = "illOmen",
	exposedCrit = "exposedCrit",
	cursed = "cursedChance",
})

-- The miss % of one stack on the target (0 = the hook is off).
function Hex.unit(pct: number, bossLike: boolean, cursed: boolean): number
	if pct <= 0 then
		return 0
	end
	return if bossLike and not cursed then pct * HEX.bossMul else pct
end

-- The miss % an attacking player has against a player from the strongest misfortune `miss` (already capped by the
-- enemyMiss category): x Combat.pvp.misfortune, at most Combat.pvp.missCap.
function Hex.pvpMiss(miss: number): number
	return math.clamp(miss * Combat.pvp.misfortune, 0, Combat.pvp.missCap)
end

-- Doom's crit chance on a bearer (pvp = the bearer is a player).
function Hex.critBonus(value: number, pvp: boolean): number
	if value <= 0 then
		return 0
	end
	return if pvp then value * Combat.pvp.misfortune else value
end

-- Whether Doom goes on: full stacks with the hook on.
function Hex.doomOn(stacks: number, critPct: number): boolean
	return critPct > 0 and stacks >= HEX.maxStacks
end

-- Whether a stack that left the enemy at `stacks` trips it (Ill Omen): full stacks, and no trip of this enemy within
-- HEX.omenGap s (lastAt = the last trip's time or nil).
function Hex.omenFires(on: boolean, stacks: number, lastAt: number?, now: number): boolean
	return on and stacks >= HEX.maxStacks and (lastAt == nil or now - lastAt >= HEX.omenGap)
end

-- What a trip does: the stun seconds (0 on bosses and Elite II) and whether the blow / channel is broken.
function Hex.omenOutcome(bossLike: boolean): (number, boolean)
	return if bossLike then 0 else HEX.omenStun, true
end

export type Candidate = { id: any, x: number, z: number, stacks: number }

-- Black Cat: the id of the enemy a stack jumps to from `fromId` at (x, z): the nearest other one within HEX.catRadius
-- (flat) that is not full; nil when none.
function Hex.catTarget(fromId: any, x: number, z: number, list: { Candidate }): any?
	local best: any = nil
	local bestD = HEX.catRadius * HEX.catRadius
	for _, c in list do
		local dx, dz = c.x - x, c.z - z
		local d = dx * dx + dz * dz
		if c.id ~= fromId and c.stacks < HEX.maxStacks and d <= bestD then
			if best == nil or d < bestD then
				best = c.id
				bestD = d
			end
		end
	end
	return best
end

-- Cursed Chance: whether an enemy at `distance` studs that is (not) in combat holds full stacks.
function Hex.cursedHolds(on: boolean, inCombat: boolean, distance: number): boolean
	return on and inCombat and distance <= HEX.cursedRadius
end

return Hex
