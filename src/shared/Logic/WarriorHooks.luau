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

-- Strażnik (Guardian: trunk, Bastion, Keeper, Standard; BRAKI-HAKOW.md) ------------------------------------------

-- Grit (gritBastion): whether a blow that took HP from `before` to `after` (fractions of max HP) is the first drop below
-- `below`, with the hook and the `gap` since the last cut over.
function WarriorHooks.gritDrop(
	hook: number,
	before: number,
	after: number,
	below: number,
	lastAt: number?,
	now: number,
	gap: number
): boolean
	if hook <= 0 or before < below or after >= below or after <= 0 then
		return false
	end
	return lastAt == nil or now - lastAt >= gap
end

-- Block cap (blockCap): Combat.blockCap raised by the hook, never above `max` (nor below the base).
function WarriorHooks.blockCap(base: number, hook: number, max: number): number
	return math.clamp(base + math.max(0, hook), base, math.max(base, max))
end

-- The block chance of a blow: block + parry clamped to `cap`, x pvpMul on players (Logic/Traits.blockChance with the
-- raised cap).
function WarriorHooks.guardChance(block: number, parry: number, cap: number, pvp: boolean, pvpMul: number): number
	local chance = math.clamp(WarriorHooks.blockChance(block, parry), 0, cap)
	return if pvp then chance * pvpMul else chance
end

-- Living Fortress (blockZone): the damage of a red-zone blow the guard caught: the hook's % off (at most zoneMax).
function WarriorHooks.zoneGuarded(amount: number, hook: number, zoneMax: number): number
	if amount <= 0 then
		return 0
	end
	local cut = math.clamp(hook, 0, zoneMax) / 100
	return math.max(1, math.floor(amount * (1 - cut)))
end

-- Spiked Shield (blockThorns): the share of a blow the guard stopped (full - landed) that goes back to the attacker.
function WarriorHooks.blockThorns(full: number, landed: number, hook: number): number
	if hook <= 0 then
		return 0
	end
	local stopped = math.max(0, full - math.max(0, landed))
	return math.floor(stopped * hook / 100)
end

-- Iron Answer (ironAnswer): a block / parry / counter primes the next single-target hit until `now + window`.
export type Answer = { readyUntil: number }

function WarriorHooks.answerPrime(now: number, window: number): Answer
	return { readyUntil = now + window }
end

-- Whether a hit spends the primed answer: a hit that is the player's own swing or a single-target skill (never a
-- secondary, proc or area hit) while the answer lasts.
function WarriorHooks.answerSpends(state: Answer?, now: number, singleTarget: boolean, proc: boolean): boolean
	return state ~= nil and now <= state.readyUntil and singleTarget and not proc
end

-- Citadel (wallStance): the Still Stance % that counts now: the node's when standing still or while Shield Wall's
-- stance runs (then at least `minPct`), else 0.
function WarriorHooks.stancePct(still: number, held: boolean, wallUntil: number?, now: number, minPct: number): number
	local walled = wallUntil ~= nil and now < wallUntil
	if walled then
		return math.max(still, minPct)
	end
	if held and still > 0 then
		return still
	end
	return 0
end

-- Two Wards (wardSecond): the ward list after the Warrior selected `pick` (the newest first, at most `max` people).
function WarriorHooks.wardPick<T>(list: { T }, pick: T, max: number): { T }
	local out: { T } = { pick }
	for _, ward in list do
		if #out >= math.max(1, max) then
			break
		end
		if ward ~= pick then
			table.insert(out, ward)
		end
	end
	return out
end

-- The share every ward gets: the keystone's for one ward, the Two Wards hook's for each of two or more.
function WarriorHooks.wardShare(ward: number, second: number, count: number): number
	if second > 0 and count >= 2 then
		return second
	end
	return ward
end

-- Armour Bond (wardArmor): the flat armour a ward gets from the Warrior's armour.
function WarriorHooks.wardArmor(armor: number, hook: number): number
	if hook <= 0 or armor <= 0 then
		return 0
	end
	return math.floor(armor * hook / 100)
end

-- Last Sacrifice (wardSave): whether a blow of `amount` on a ward with `hp` goes on the Warrior: lethal, the hook on
-- and its lock (until `lockedUntil`) over.
function WarriorHooks.wardSaves(hp: number, amount: number, hook: number, lockedUntil: number?, now: number): boolean
	if hook <= 0 or amount < hp or hp <= 0 then
		return false
	end
	return lockedUntil == nil or now >= lockedUntil
end

-- Standard Never Falls (allySave): a blow of `amount` on an ally with `hp`: lethal and this fight's save not used yet
-- (`usedIn` = the fight key of the last save on that ally) leaves 1 HP. Returns the amount that goes through and
-- whether it saved.
function WarriorHooks.allySave(
	hp: number,
	amount: number,
	has: boolean,
	usedIn: number?,
	fight: number?
): (number, boolean)
	if not has or fight == nil or amount < hp or hp <= 1 then
		return amount, false
	end
	if usedIn ~= nil and usedIn == fight then
		return amount, false
	end
	return math.max(0, hp - 1), true
end

-- Legion Bearer (legionOrder): a copy of the skill whose ally radius grows by `radius` (at most `maxRadius`) and whose
-- durations (the skill's and every effect's) are `mul` times as long. Scaled numbers keep their shape.
local function scaledTimes(value: any, mul: number): any
	if type(value) == "number" then
		return value * mul
	elseif type(value) == "table" then
		local out = table.clone(value)
		for i, v in out do
			if type(v) == "number" then
				out[i] = v * mul
			end
		end
		return out
	end
	return value
end

function WarriorHooks.legionOrder(skill: any, radius: number, mul: number, maxRadius: number): any
	local out: any = table.clone(skill)
	if out.radius then
		out.radius = math.min(out.radius + radius, math.max(out.radius, maxRadius))
	end
	if out.duration then
		out.duration = scaledTimes(out.duration, mul)
	end
	for _, field in { "effects", "allyEffects" } do
		local list = out[field]
		if type(list) == "table" then
			local copy = {}
			for i, effect in list do
				local e = table.clone(effect)
				e.duration = scaledTimes(e.duration, mul)
				copy[i] = e
			end
			out[field] = copy
		end
	end
	return out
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
