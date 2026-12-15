--!strict
-- Warrior tree, variant A (art/zespol/drzewka/wojownik/HAKI.md): the pure rules of the Warrior's new path hooks.
-- The rules' fixed numbers are Data/WarriorRules; hook values come from the nodes. The server keeps the state
-- (WarriorService, CombatService, StatusEffectService) and asks these functions; times are seconds of one clock.
-- Nothing here changes its input. Fury without Rage (furyAny) lives in Logic/Fury.cap.

local WarriorHooks = {}

-- Parry --------------------------------------------------------------------------------------------------------

-- The block chance of a regular blow before the cap (Logic/Traits.blockChance): block and parry share one chance.
function WarriorHooks.blockChance(block: number, parry: number): number
	return math.max(0, block) + math.max(0, parry)
end

-- Whether a "block" roll is a parry: the parry hook with a two-handed weapon and no shield on the arm.
function WarriorHooks.parries(parry: number, twoHanded: boolean, hasShield: boolean): boolean
	return parry > 0 and twoHanded and not hasShield
end

-- The damage of a parried blow: `mul` of it, at least 1 when the blow hurt at all.
function WarriorHooks.parried(amount: number, mul: number): number
	if amount <= 0 then
		return 0
	end
	return math.max(1, math.floor(amount * math.clamp(mul, 0, 1)))
end

-- Challenged ---------------------------------------------------------------------------------------------------

export type Challenge = {
	duel: string?, -- the entity id the Duel challenged
	duelUntil: number,
	last: string?, -- the last enemy hit by a single-target skill
	lastAt: number,
}

function WarriorHooks.newChallenge(): Challenge
	return { duel = nil, duelUntil = -math.huge, last = nil, lastAt = -math.huge }
end

-- After a single-target skill hit `id` at `now`.
function WarriorHooks.markHit(state: Challenge, id: string, now: number): Challenge
	return { duel = state.duel, duelUntil = state.duelUntil, last = id, lastAt = now }
end

-- After the Duel challenged `id` until `untilAt`.
function WarriorHooks.markDuel(state: Challenge, id: string, untilAt: number): Challenge
	return { duel = id, duelUntil = untilAt, last = id, lastAt = math.max(state.lastAt, untilAt) }
end

-- The challenged entity id at `now`: the Duel's while it lasts, else the last single-target hit within `memory` s.
function WarriorHooks.challenged(state: Challenge?, now: number, memory: number): string?
	if not state then
		return nil
	end
	if state.duel and now < state.duelUntil then
		return state.duel
	end
	if state.last and now - state.lastAt <= memory then
		return state.last
	end
	return nil
end

-- Whether the Duel itself (not only the memory of a hit) holds `id`.
function WarriorHooks.inDuel(state: Challenge?, id: string, now: number): boolean
	return state ~= nil and state.duel == id and now < state.duelUntil
end

-- % of the challenged hook against the challenged one (more damage dealt, less taken), at most `cap`.
function WarriorHooks.challengedPct(hook: number, isChallenged: boolean, cap: number): number
	if not isChallenged or hook <= 0 then
		return 0
	end
	return math.min(hook, cap)
end

-- Bleeds ---------------------------------------------------------------------------------------------------------

-- The stacks a bleed of the player may reach: its own (a skill breakpoint, an item) or the bleedStacks hook, at most
-- `max` (never below the own one).
function WarriorHooks.bleedMaxStacks(own: number?, hook: number, max: number): number
	local base = math.max(1, own or 1)
	if hook <= 0 then
		return base
	end
	return math.max(base, math.min(math.floor(hook), max))
end

-- Whether the Bleed Burst falls: the hook's stacks reached and the target's gap over.
function WarriorHooks.burstReady(
	stacks: number,
	threshold: number,
	lastBurst: number?,
	now: number,
	gap: number
): boolean
	if threshold <= 0 or stacks < math.floor(threshold) then
		return false
	end
	return lastBurst == nil or now - lastBurst >= gap
end

-- The unpaid rest of one damage over time: tickAmount for every tick from nextTick up to expiresAt.
function WarriorHooks.restOf(tickAmount: number, nextTick: number, expiresAt: number, interval: number): number
	if tickAmount <= 0 or nextTick > expiresAt or interval <= 0 then
		return 0
	end
	return tickAmount * (math.floor((expiresAt - nextTick) / interval + 1e-9) + 1)
end

-- The Burst's damage on the target and on each other enemy nearby.
function WarriorHooks.burstAmounts(rest: number, splash: number): (number, number)
	local main = math.max(0, math.floor(rest))
	return main, math.floor(main * math.max(0, splash))
end

-- Interrupt ------------------------------------------------------------------------------------------------------

-- Seconds a broken skill stays locked: the hook, x pvpMul on players, at most `max`.
function WarriorHooks.lockSeconds(hook: number, pvp: boolean, pvpMul: number, max: number): number
	if hook <= 0 then
		return 0
	end
	local seconds = math.min(hook, max)
	return if pvp then seconds * pvpMul else seconds
end

-- Arena Law ------------------------------------------------------------------------------------------------------

-- (% more damage dealt, % less damage taken, % more damage taken) with `enemies` enemies nearby.
function WarriorHooks.soloArena(hook: number, enemies: number, crowd: number, penalty: number): (number, number, number)
	if hook <= 0 then
		return 0, 0, 0
	end
	if enemies == 1 then
		return hook, hook, 0
	elseif enemies >= crowd then
		return 0, 0, math.max(0, penalty)
	end
	return 0, 0, 0
end

-- Still Stance ---------------------------------------------------------------------------------------------------

export type Stance = { x: number, z: number, since: number }

-- A new sample at (x, z): a step longer than `tolerance` from the anchor moves the anchor and restarts the clock.
function WarriorHooks.stanceStep(state: Stance?, x: number, z: number, now: number, tolerance: number): Stance
	if state then
		local dx, dz = x - state.x, z - state.z
		if dx * dx + dz * dz <= tolerance * tolerance then
			return state
		end
	end
	return { x = x, z = z, since = now }
end

-- Whether the character has stood still for `after` seconds.
function WarriorHooks.stanceHeld(state: Stance?, now: number, after: number): boolean
	return state ~= nil and now - state.since >= after
end

-- Last stand (shared) --------------------------------------------------------------------------------------------

-- A blow of `amount` on `hp`: with the hook and the shared lock over, a lethal blow leaves 1 HP. Returns the amount
-- that goes through, whether it saved and the time the lock ends (unchanged without a save). Only monster blows,
-- intercepted parts and players' hits (never damage over time, admin or world damage).
function WarriorHooks.lastStand(
	hp: number,
	amount: number,
	source: string,
	has: boolean,
	lockedUntil: number?,
	now: number,
	lock: number
): (number, boolean, number?)
	if not has or amount < hp or hp <= 1 then
		return amount, false, lockedUntil
	end
	if lockedUntil ~= nil and now < lockedUntil then
		return amount, false, lockedUntil
	end
	if source ~= "monster" and source ~= "intercept" and source ~= "pvp" then
		return amount, false, lockedUntil
	end
	return math.max(0, hp - 1), true, now + math.max(0, lock)
end

return table.freeze(WarriorHooks)
