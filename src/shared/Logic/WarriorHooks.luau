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

-- Czempion -------------------------------------------------------------------------------------------------------
-- The Champion's node hooks (Data/WarriorRules.champion; WarriorService "Champion").

-- Whether any of `ids` (WarriorRules.champion.trackHooks) is > 0 through `hookOf`: then single-target hits mark the
-- Challenged one.
function WarriorHooks.tracksChallenge(hookOf: (id: string) -> number, ids: { string }): boolean
	for _, id in ids do
		if hookOf(id) > 0 then
			return true
		end
	end
	return false
end

-- "At most once per `gap` seconds": whether a thing last done at `last` may happen again at `now`.
function WarriorHooks.gapReady(last: number?, now: number, gap: number): boolean
	return last == nil or now - last >= gap
end

-- A fight that ramps up (Giant Slayer's bossRamp, Titanslayer): who, since when and the last hit on it.
export type Ramp = { id: string, since: number, last: number }

-- After a hit on `id` at `now`: the same one within `gap` s of the last hit goes on, anything else starts anew.
function WarriorHooks.rampStep(state: Ramp?, id: string, now: number, gap: number): Ramp
	if state and state.id == id and now - state.last <= gap then
		return { id = id, since = state.since, last = now }
	end
	return { id = id, since = now, last = now }
end

-- % of the ramp against `id` at `now`: `step` for every full `interval` s since it began, at most `cap`; 0 once the
-- break is longer than `gap` or for another target.
function WarriorHooks.rampBonus(
	state: Ramp?,
	id: string?,
	now: number,
	gap: number,
	interval: number,
	step: number,
	cap: number
): number
	if not state or id == nil or state.id ~= id or now - state.last > gap then
		return 0
	end
	if step <= 0 or interval <= 0 or cap <= 0 then
		return 0
	end
	return math.min(cap, step * math.floor((now - state.since) / interval + 1e-9))
end

-- Titanslayer's interval: `base` s minus Quick Ramp's hook, at least `min`.
function WarriorHooks.titanInterval(base: number, hook: number, min: number): number
	return math.max(min, base - math.max(0, hook))
end

-- Whether a ramp of `bonus` stands at its `cap` (Final Blow).
function WarriorHooks.rampFull(bonus: number, cap: number): boolean
	return cap > 0 and bonus >= cap - 1e-9
end

-- Whether a target at `fraction` of its HP is under a finisher threshold of `hpPct` % (Fate's Verdict).
function WarriorHooks.belowFinisher(fraction: number?, hpPct: number): boolean
	return fraction ~= nil and hpPct > 0 and fraction * 100 < hpPct
end

-- Seconds of a crowd control on the player: `duration` as Apply has it (already x pvpMul when `pvp`), `reduce` % the
-- player's own shortening (Will to Fight, Unbending), at most `maxCut` % together with the PvP rule (never longer
-- than the PvP rule alone gives).
function WarriorHooks.ccDuration(duration: number, pvp: boolean, pvpMul: number, reduce: number, maxCut: number): number
	if reduce <= 0 or duration <= 0 then
		return duration
	end
	local ruleFactor = if pvp then pvpMul else 1
	local base = if pvp and pvpMul > 0 then duration / pvpMul else duration
	local factor = ruleFactor * (1 - math.clamp(reduce, 0, 100) / 100)
	local floor = math.min(ruleFactor, 1 - math.clamp(maxCut, 0, 100) / 100)
	return base * math.max(factor, floor)
end

-- Bloody Duel: the heal cut on the Challenged one, at most `cap`.
function WarriorHooks.healCutPct(hook: number, cap: number): number
	if hook <= 0 then
		return 0
	end
	return math.min(hook, cap)
end

-- Sidestep: whether a Charge leaps away (the node and the target already within `near` studs).
function WarriorHooks.sidesteps(hook: number, distance: number, near: number): boolean
	return hook > 0 and distance <= near
end

-- Blood on Sand: HP healed by one stun / interrupt, `pct` % of `maxHp` (x pvpScale on a player).
function WarriorHooks.ccHeal(maxHp: number, pct: number, pvp: boolean, pvpScale: number): number
	if pct <= 0 or maxHp <= 0 then
		return 0
	end
	local amount = maxHp * pct / 100
	return if pvp then amount * pvpScale else amount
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

-- (% more damage dealt, % less damage taken, % more damage taken) with `enemies` enemies nearby. Czempion: `two`
-- (Arena Master, soloArenaTwo) lets 2 enemies count too at hook x two, `relief` (Lone Wolf, soloArenaRelief) takes
-- points off the crowd penalty; both default 0 (the Cleric's Arena Law and the plain keystone stay as they were).
function WarriorHooks.soloArena(
	hook: number,
	enemies: number,
	crowd: number,
	penalty: number,
	two: number?,
	relief: number?
): (number, number, number)
	if hook <= 0 then
		return 0, 0, 0
	end
	if enemies == 1 then
		return hook, hook, 0
	elseif enemies >= crowd then
		return 0, 0, math.max(0, penalty - math.max(0, relief or 0))
	elseif enemies == 2 and (two or 0) > 0 then
		local share = hook * (two :: number)
		return share, share, 0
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
