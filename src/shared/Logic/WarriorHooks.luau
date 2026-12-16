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

-- Berserker ------------------------------------------------------------------------------------------------------
-- The Berserker's hooks (Data/WarriorRules.berserker; the server in WarriorService "-- Berserker", CombatService and
-- StatusEffectService blocks marked "Berserker").

-- Amok (furyDecay): the Fury rules (Logic/Fury.Rules) with the decay starting `delay` s later; the same table
-- without the hook.
function WarriorHooks.furyRules(rules: any, delay: number): any
	if delay <= 0 then
		return rules
	end
	local out = table.clone(rules)
	out.decayAfter = (rules.decayAfter or 0) + delay
	return out
end

-- Full Fury (Fury Whirl, Steel Hurricane): the cap above 0 and reached.
function WarriorHooks.fullFury(stacks: number, max: number): boolean
	return max > 0 and stacks >= max
end

-- Eternal Whirl (furyHold): Fury holds while at least one enemy stands near.
function WarriorHooks.furyHeld(hook: number, enemies: number): boolean
	return hook > 0 and enemies >= 1
end

-- Eternal Whirl's drawback (loneTargetPenalty) eased by Eye of the Storm (loneTargetRelief): % less damage with
-- exactly one enemy near, never below 0.
function WarriorHooks.loneTarget(penalty: number, relief: number, enemies: number): number
	if penalty <= 0 or enemies ~= 1 then
		return 0
	end
	return math.max(0, penalty - math.max(0, relief))
end

-- Wide Swing (areaFury): the enemies one area cast has hit. The hits of one skill within `window` s of the cast's
-- first hit are one cast.
export type AreaCast = { skill: string, at: number, seen: { [string]: boolean }, count: number, paid: boolean }

-- A main hit of area skill `skill` on enemy `id` at `now`: the new state and whether the cast reached `need`
-- different enemies with this hit (true once per cast).
function WarriorHooks.areaHit(
	state: AreaCast?,
	skill: string,
	id: string,
	now: number,
	window: number,
	need: number
): (AreaCast, boolean)
	local cast: AreaCast
	if state and state.skill == skill and now - state.at <= window then
		cast = { skill = skill, at = state.at, seen = table.clone(state.seen), count = state.count, paid = state.paid }
	else
		cast = { skill = skill, at = now, seen = {}, count = 0, paid = false }
	end
	if not cast.seen[id] then
		cast.seen[id] = true
		cast.count += 1
	end
	if not cast.paid and cast.count >= need then
		cast.paid = true
		return cast, true
	end
	return cast, false
end

-- Centrifugal (areaPull): the point a pull of `studs` towards the player at (px, pz) aims at for a target at
-- (tx, tz), for Skills/Push.pull, which stops `gap` short of its goal. Never past the player.
function WarriorHooks.pullPoint(
	tx: number,
	tz: number,
	px: number,
	pz: number,
	studs: number,
	gap: number
): (number, number)
	local dx, dz = px - tx, pz - tz
	local distance = math.sqrt(dx * dx + dz * dz)
	if distance <= 1e-6 or studs <= 0 then
		return tx, tz
	end
	local move = math.min(studs, math.max(0, distance - gap))
	local reach = math.min(distance, move + gap)
	return tx + dx / distance * reach, tz + dz / distance * reach
end

-- Bloodthirst (bleedStackDamage): % more damage on a target with `stacks` of the player's bleed stacks, at most
-- `maxStacks` of them.
function WarriorHooks.stackDamage(hook: number, stacks: number, maxStacks: number): number
	if hook <= 0 or stacks <= 0 then
		return 0
	end
	return hook * math.min(math.floor(stacks), maxStacks)
end

-- Bloodbath with Infection (bleedStacks + bleedExtraChance): the stack limit of one bleed of the player that already
-- has `current` stacks. The hook's limit (bleedMaxStacks) plus one more, at most `max`; the step onto that extra
-- stack lands with `chance` % (`roll` in [0, 1)), and a bleed already on it keeps it.
function WarriorHooks.bleedLimit(
	own: number?,
	stackHook: number,
	chance: number,
	roll: number,
	current: number,
	max: number
): number
	local base = WarriorHooks.bleedMaxStacks(own, stackHook, max)
	if stackHook <= 0 or chance <= 0 then
		return base
	end
	local full = math.min(base + 1, math.max(base, max))
	if full <= base or current >= full or current + 1 < full then
		return full
	end
	return if roll * 100 < chance then full else base
end

-- Blood Plague with Infection (bleedSpread + bleedExtraChance): how many enemies a dying enemy's bleed jumps to.
function WarriorHooks.spreadCount(hook: number, chance: number, roll: number): number
	if hook <= 0 then
		return 0
	end
	local count = math.floor(hook)
	if chance > 0 and roll * 100 < chance then
		count += 1
	end
	return count
end

-- Taste of Blood (bleedLifesteal): points of life steal for `bleeding` enemies near, at most `max` count (the life
-- steal cap of Data/Stats still applies).
function WarriorHooks.bleedLifesteal(hook: number, bleeding: number, max: number): number
	if hook <= 0 or bleeding <= 0 then
		return 0
	end
	return hook * math.min(bleeding, max)
end

-- Bloodthirsty (bleedBurstHeal): the heal of a Bleed Burst that dealt `dealt` (every target together).
function WarriorHooks.burstHeal(dealt: number, pct: number): number
	if dealt <= 0 or pct <= 0 then
		return 0
	end
	return dealt * pct / 100
end

-- Bloodbath's drawback (healTakenPenalty) eased by Bloodletting (healTakenRelief): % less healing from other
-- sources (potions, other players' and own skills' heals and heals over time), 0..100.
function WarriorHooks.healTakenPct(penalty: number, relief: number): number
	if penalty <= 0 then
		return 0
	end
	return math.clamp(penalty - math.max(0, relief), 0, 100)
end

-- Steel Hurricane, Bloodbath: a periodic effect is due at `now` (`last` nil = never fired).
function WarriorHooks.due(last: number?, now: number, interval: number): boolean
	return interval > 0 and (last == nil or now - last >= interval - 1e-9)
end

-- River of Blood (bleedBurstStun): the burst stuns a target that carried `stacks` of the player's bleeds (never a
-- boss or an Elite II).
function WarriorHooks.burstStuns(hook: number, stacks: number, need: number, bossLike: boolean): boolean
	return hook > 0 and not bossLike and stacks >= need
end

return table.freeze(WarriorHooks)
