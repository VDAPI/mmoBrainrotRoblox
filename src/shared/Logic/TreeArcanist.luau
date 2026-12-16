--!strict
-- Mage tree 2.0, the Arcanist direction (Data/Paths/MageTree `arcanist_*`, zespol/drzewka/mag/WDROZENIE.md): the pure
-- rules of its nodes. The server side is Skills/Tree/Arcanist; the numbers are the nodes' values (passive hooks).
-- Pure (Lune).
--   chargeMax(hook)                          Arcane Charges a character may hold (Overflow raises ARCANE_CHARGES.max)
--   gain(current, gain, max)                 charges after a gain, 0..max
--   recoup(spent, charges, need, pct)        Recoup: mana back from a Discharge of `need`+ charges (pct % of the
--                                            mana the spells that built them cost)
--   stack(state, targetId, per, max)         Stacking: the bonus % of this spell and the counter after it
--   oath(pvp, v)                             Duel Oath: (damage x, damage taken reduction %) on / from the challenged
--   oathFled(distance, range)                the challenged went beyond the oath's range
--   charges model (Shadow Step's Blink)      blinkUse / blinkRefresh: a few uses with one cooldown each
--   escapist(fraction, threshold, ready, now) Escapist: Blink recovers now
--   mageHunter(casting, shielded, pct)       Mage Hunter's damage factor
--   recent(at, now, window)                  `at` within the last `window` s (Mirror Shield, Power Window, Fuel)
--   echoStart(stoppedTick, stoppedAt, now, window)  Torrent Echo: the tick a recast Torrent starts at (1 = fresh)
--   decay(gathered, share)                   Decay: the burst % of the tick % gathered in its window
--   counterLock(bossLike, lock)              seconds the countered skill / ability stays locked (bosses: none)

local SkillData = require("../Data/Skills")

local CHARGES = SkillData.ARCANE_CHARGES

local TreeArcanist = {}

function TreeArcanist.chargeMax(hook: number?): number
	return math.max(CHARGES.max, math.floor(hook or 0))
end

function TreeArcanist.gain(current: number, gain: number, max: number): number
	return math.clamp(current + gain, 0, max)
end

-- Recoup: a Discharge of at least `need` charges gives back pct % of `spent` (the mana of the spells since the last
-- Discharge); fewer charges, nothing.
function TreeArcanist.recoup(spent: number, charges: number, need: number, pct: number): number
	if pct <= 0 or spent <= 0 or charges < math.max(1, need) then
		return 0
	end
	return spent * pct / 100
end

export type Stack = { target: string, count: number }

-- Stacking: every spell on the same target `per` % more (the first nothing), at most `max` %; another target starts
-- again. Returns the bonus % of this spell and the state after it.
function TreeArcanist.stack(state: Stack?, targetId: string, per: number, max: number): (number, Stack)
	if not state or state.target ~= targetId then
		return 0, { target = targetId, count = 1 }
	end
	local bonus = math.min(max, state.count * per)
	return bonus, { target = targetId, count = state.count + 1 }
end

export type OathValues = { oathDmg: number, oathGuard: number, oathPvpDmg: number, oathPvpGuard: number }

-- Duel Oath: (multiplier of your damage on the challenged, % less damage from it); PvP has its own (halved) numbers.
function TreeArcanist.oath(pvp: boolean, v: OathValues): (number, number)
	if pvp then
		return 1 + v.oathPvpDmg / 100, v.oathPvpGuard
	end
	return 1 + v.oathDmg / 100, v.oathGuard
end

function TreeArcanist.oathFled(distance: number?, range: number): boolean
	return distance == nil or distance > range
end

-- Shadow Step: Blink with `max` uses, each refilling `cooldown` s after the previous refill started.
export type Uses = { left: number, nextAt: number? }

function TreeArcanist.blinkRefresh(state: Uses, now: number, cooldown: number, max: number): Uses
	local left, nextAt = math.min(state.left, max), state.nextAt
	while nextAt and now >= nextAt and left < max do
		left += 1
		nextAt = if left < max then nextAt + cooldown else nil
	end
	if left >= max then
		nextAt = nil
	end
	return { left = left, nextAt = nextAt }
end

-- One Blink: the uses after it (refreshed first) and the seconds until the next use (0 = another one is ready).
function TreeArcanist.blinkUse(state: Uses, now: number, cooldown: number, max: number): (Uses, number)
	local s = TreeArcanist.blinkRefresh(state, now, cooldown, max)
	local left = math.max(0, s.left - 1)
	local nextAt = s.nextAt or (now + cooldown)
	local wait = if left > 0 then 0 else math.max(0, nextAt - now)
	return { left = left, nextAt = nextAt }, wait
end

-- Escapist: health below `threshold` % with the rest over.
function TreeArcanist.escapist(fraction: number?, threshold: number, readyAt: number, now: number): boolean
	return threshold > 0 and fraction ~= nil and fraction * 100 < threshold and now >= readyAt
end

function TreeArcanist.mageHunter(casting: boolean, shielded: boolean, pct: number): number
	if pct <= 0 or not (casting or shielded) then
		return 1
	end
	return 1 + pct / 100
end

function TreeArcanist.recent(at: number?, now: number, window: number): boolean
	return at ~= nil and window > 0 and now >= at and now - at <= window
end

-- Torrent Echo: a Torrent stopped at tick `stoppedTick` and recast within `window` s starts at half that tick.
function TreeArcanist.echoStart(stoppedTick: number?, stoppedAt: number?, now: number, window: number): number
	if not stoppedTick or not TreeArcanist.recent(stoppedAt, now, window) then
		return 1
	end
	return math.max(1, math.floor(stoppedTick / 2))
end

function TreeArcanist.decay(gathered: number, share: number): number
	return math.max(0, gathered) * math.max(0, share) / 100
end

-- Counterspell: the interrupted skill of a player (or a monster's ability) stays locked `lock` s; a boss never.
function TreeArcanist.counterLock(bossLike: boolean, lock: number): number
	if bossLike then
		return 0
	end
	return math.max(0, lock)
end

return TreeArcanist
