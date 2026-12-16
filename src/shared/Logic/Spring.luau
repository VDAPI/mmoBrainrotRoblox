--!strict
-- Cleric A, the Spring road of the Healer (package F; Data/Skills.SPRING). Pure rules; Skills/Types/Support,
-- Skills/Spring, Skills/Context, SkillService and StatusEffectService apply them.
--   copyTarget   Stream (Heal's bp.renewRefresh): the nearest wounded ally (below full HP) without the healer's Renew
--                within SPRING.copyRadius of the healed one (nil when none)
--   hopTarget    Eternal Spring (Renew's bp.renewHop): the most wounded ally below SPRING.hopBelow % HP without the
--                healer's Renew that this cast's Renew has not visited yet (nil when none)
--   hopsLeft     whether a cast's Renew may hop once more (SPRING.hopMax)
--   dormantWait  Dormant Renew (Renew's bp.dormantHot): SPRING.dormantMax s on a target at full HP, else 0
--   wake         a dormant heal over time woken by a blow: its next tick and end move back by the wait left
--   zoneCap      Eternal Spring (bp.uncappedZone or the hook uncappedZone): the allies cap of one tick of a healing
--                field (the skill's zoneCap, a node's over it; nil = no cap), like Logic/Drawbacks.areaCap
--   zoneTargets  the allies one field tick heals under the cap: the most wounded first, returned in original order
--   charges      Twin Springs (bp.zoneLimit): a field skill with a zone limit gets that many charges (an explicit
--                cdCharges wins)
--   evictCount   Twin Springs: how many of the caster's oldest fields of the skill end before a new one starts
--   manaBack     Dew (hook hotManaBack % of max mana per tick): the mana one tick gives, at most SPRING.manaCap % of
--                max mana per second per healer (`state` keeps the second's window)

local Drawbacks = require("./Drawbacks")
local SkillData = require("../Data/Skills")

local SPRING = SkillData.SPRING

local Spring = {}

-- An ally near the healed one / the ended Renew: its HP share, distance and whether it already has the healer's Renew.
export type Candidate = { fraction: number, distance: number, renewed: boolean, visited: boolean? }

export type ManaWindow = { at: number, given: number }

function Spring.copyTarget(candidates: { Candidate }): number?
	local best, bestDistance = nil, math.huge
	for i, c in candidates do
		if not c.renewed and c.fraction < 1 and c.distance <= SPRING.copyRadius and c.distance < bestDistance then
			best, bestDistance = i, c.distance
		end
	end
	return best
end

function Spring.hopTarget(candidates: { Candidate }): number?
	local best, bestFraction = nil, SPRING.hopBelow / 100
	for i, c in candidates do
		if not c.renewed and not c.visited and c.distance <= SPRING.hopRadius and c.fraction < bestFraction then
			best, bestFraction = i, c.fraction
		end
	end
	return best
end

function Spring.hopsLeft(hops: number): boolean
	return hops < SPRING.hopMax
end

function Spring.dormantWait(hp: number, maxHp: number, enabled: boolean?): number
	if not enabled or maxHp <= 0 or hp < maxHp - 0.5 then
		return 0
	end
	return SPRING.dormantMax
end

-- (nextTick, expiresAt) after waking at `now` an effect that would start ticking at `wakeAt`.
function Spring.wake(wakeAt: number, nextTick: number, expiresAt: number, now: number): (number, number)
	local shift = math.max(0, wakeAt - now)
	return nextTick - shift, expiresAt - shift
end

function Spring.zoneCap(
	skillCap: number?,
	behaviour: { zoneCap: number?, uncappedZone: boolean? }?,
	uncappedHook: number?
): number?
	local lifted = if behaviour then behaviour.uncappedZone else nil
	return Drawbacks.areaCap(
		skillCap,
		{ maxTargets = if behaviour then behaviour.zoneCap else nil, uncappedArea = lifted },
		uncappedHook
	)
end

function Spring.zoneTargets(fractions: { number }, cap: number?): { number }
	local order: { number } = {}
	for i in fractions do
		table.insert(order, i)
	end
	if cap == nil or #order <= cap then
		return order
	end
	table.sort(order, function(a, b)
		if fractions[a] ~= fractions[b] then
			return fractions[a] < fractions[b]
		end
		return a < b
	end)
	local kept = table.move(order, 1, cap, 1, {})
	table.sort(kept)
	return kept
end

function Spring.charges(behaviour: { cdCharges: number?, zoneLimit: number? }): number?
	return behaviour.cdCharges or behaviour.zoneLimit
end

function Spring.evictCount(live: number, limit: number?): number
	if limit == nil then
		return 0
	end
	return math.max(0, live - math.max(1, math.floor(limit)) + 1)
end

function Spring.manaBack(state: ManaWindow, now: number, maxMana: number, pct: number): number
	if pct <= 0 or maxMana <= 0 then
		return 0
	end
	if now - state.at >= 1 then
		state.at = now
		state.given = 0
	end
	local cap = maxMana * SPRING.manaCap / 100
	local amount = math.max(0, math.min(maxMana * pct / 100, cap - state.given))
	state.given += amount
	return amount
end

return Spring
