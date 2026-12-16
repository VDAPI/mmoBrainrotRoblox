--!strict
-- Mage tree 2.0, Destroyer (drzewka 2.0, zespol/drzewka/mag/A/PROJEKT.md): the pure rules of the direction's nodes.
-- The server side is server/Skills/Tree/Destroyer (TreeHooks); numbers in Data/Paths/DestroyerRules and the nodes.
--   heavy spells: a damaging spell whose base cooldown is at least Rules.heavyCd (Burden, Gravity, Rift, Bedrock,
--     Doom Echo, Apocalypse);
--   Burden and Calm do not multiply: the larger bonus counts; Apocalypse multiplies heavy spells, with Burden / Calm at
--     most apocalypseCap; its drawback cuts projectiles;
--   Elemental Burst's charges (recharged one at a time), the Endless Storm's life, chains (Chain of Elements, Converge,
--     Living Bolt, Storm Heart) and Elemental Trail's ice counter.

local Rules = require("../Data/Paths/DestroyerRules")

local TreeDestroyer = {}

TreeDestroyer.Rules = Rules

export type SpellDef = { type: string?, cooldown: number?, values: { [string]: any }? }

-- A damaging spell with a base cooldown of at least heavyCd seconds (default Rules.heavyCd).
function TreeDestroyer.isHeavy(def: SpellDef, heavyCd: number?): boolean
	local values = def.values
	if not values or values.dmg == nil then
		return false
	end
	return (def.cooldown or 0) >= (heavyCd or Rules.heavyCd)
end

-- `wait` s without a cast (0 = node not taken): the next area spell is a Calm one.
function TreeDestroyer.calmReady(lastCastAt: number?, now: number, wait: number): boolean
	if wait <= 0 then
		return false
	end
	return lastCastAt == nil or now - lastCastAt >= wait
end

export type PowerOpts = {
	heavy: boolean,
	calm: boolean, -- this cast is a Calm one (an area spell after the wait)
	burden: number, -- % (0 without the node)
	calmPct: number, -- % (0 without the node)
	apocalypse: number, -- multiplier (0 = no keystone)
	apocalypseCap: number, -- the most Burden / Calm and Apocalypse give together
}

-- The multiplier of one hit of a cast: Burden (heavy spells) and Calm (a Calm cast) do not stack, the larger counts;
-- Apocalypse multiplies heavy spells, capped at apocalypseCap together with the bonus.
function TreeDestroyer.powerMul(o: PowerOpts): number
	local bonus = 0
	if o.heavy and o.burden > 0 then
		bonus = o.burden
	end
	if o.calm and o.calmPct > bonus then
		bonus = o.calmPct
	end
	local mul = 1 + bonus / 100
	if o.heavy and o.apocalypse > 0 then
		mul *= o.apocalypse
		if o.apocalypseCap > 0 then
			mul = math.min(mul, o.apocalypseCap)
		end
	end
	return mul
end

-- Apocalypse's drawback: projectiles deal `missiles` % more (a negative number).
function TreeDestroyer.missileMul(skillType: string?, missiles: number): number
	if skillType ~= "projectile" or missiles == 0 then
		return 1
	end
	return math.max(0, 1 + missiles / 100)
end

-- Skupiony Krąg: an area spell's hit that struck exactly one enemy (not zone ticks, not secondary hits).
function TreeDestroyer.focusMul(
	tag: string,
	areaHits: number,
	secondary: boolean,
	lingering: boolean,
	pct: number
): number
	if pct <= 0 or tag ~= "area" or secondary or lingering or areaHits ~= 1 then
		return 1
	end
	return 1 + pct / 100
end

-- Pogromca Hord: the area cost cut only after an area cast that hit at least `min` enemies.
function TreeDestroyer.hordesActive(lastAreaHits: number?, min: number): boolean
	return (lastAreaHits or 0) >= math.max(1, min)
end

-- Chain of Elements: an area spell with a base cooldown of at most chainCd.
function TreeDestroyer.chains(tag: string, cooldown: number?, chainCd: number): boolean
	return chainCd > 0 and tag == "area" and (cooldown or 0) <= chainCd
end

export type Candidate = { x: number, z: number, hp: number }

-- The next chain target from (x, z) among `candidates` within `radius` (flat): the nearest, or with Converge the one
-- with the most health (ties: the nearer). nil without one.
function TreeDestroyer.chainPick(
	from: { x: number, z: number },
	candidates: { Candidate },
	radius: number,
	converge: boolean
): number?
	local best: number? = nil
	local bestDist, bestHp = math.huge, -math.huge
	for i, c in candidates do
		local d = math.sqrt((c.x - from.x) ^ 2 + (c.z - from.z) ^ 2)
		if d <= radius then
			local better: boolean
			if converge then
				better = c.hp > bestHp or (c.hp == bestHp and d < bestDist)
			else
				better = d < bestDist
			end
			if better then
				best, bestDist, bestHp = i, d, c.hp
			end
		end
	end
	return best
end

-- Chain reach: Living Bolt removes the limit while `inVortex` enemies (at least `need`) stand in the Vortex.
function TreeDestroyer.chainRadius(base: number, inVortex: number, need: number): number
	if need > 0 and inVortex >= need then
		return math.max(base, Rules.livingBoltRadius)
	end
	return base
end

-- Storm Heart: the jump count after one more jump and whether it makes a small vortex (every `every`-th).
function TreeDestroyer.heartStep(count: number, every: number): (number, boolean)
	if every <= 0 then
		return count, false
	end
	local n = count + 1
	if n >= every then
		return 0, true
	end
	return n, false
end

-- Elemental Burst charges ------------------------------------------------------------------------------------------

export type Charges = { count: number, nextAt: number? }

function TreeDestroyer.newCharges(max: number): Charges
	return { count = max, nextAt = nil }
end

-- Charges recharge one at a time, each `recharge` s after the previous one.
function TreeDestroyer.refill(c: Charges, now: number, max: number, recharge: number)
	while c.count < max and c.nextAt ~= nil and now >= c.nextAt do
		c.count += 1
		c.nextAt = if c.count < max then (c.nextAt :: number) + recharge else nil
	end
	if c.count >= max then
		c.count = max
		c.nextAt = nil
	elseif c.nextAt == nil then
		c.nextAt = now + recharge
	end
end

-- Spends one charge (the cast went through); returns the cooldown to set: 0 while charges remain, else the time to the
-- next charge.
function TreeDestroyer.spend(c: Charges, now: number, max: number, recharge: number): number
	TreeDestroyer.refill(c, now, max, recharge)
	c.count = math.max(0, c.count - 1)
	if c.nextAt == nil then
		c.nextAt = now + recharge
	end
	if c.count > 0 then
		return 0
	end
	return math.max(0, (c.nextAt :: number) - now)
end

-- Gives one charge back (Cyclone's Eye); true when the skill is castable now.
function TreeDestroyer.give(c: Charges, now: number, max: number, recharge: number): boolean
	TreeDestroyer.refill(c, now, max, recharge)
	c.count = math.min(max, c.count + 1)
	if c.count >= max then
		c.nextAt = nil
	end
	return c.count > 0
end

-- Endless Storm ----------------------------------------------------------------------------------------------------

-- The Vortex goes on while its last hit is at most `gap` s old, within the safety cap from its start.
function TreeDestroyer.stormGoesOn(startedAt: number, lastHitAt: number?, now: number, gap: number): boolean
	if lastHitAt == nil or now - startedAt > Rules.endlessMax then
		return false
	end
	return now - lastHitAt <= gap
end

-- Mana the Endless Storm burns over `seconds`: pct % of max mana a second.
function TreeDestroyer.stormBurn(maxMana: number, pct: number, seconds: number): number
	return math.max(0, maxMana * pct / 100 * seconds)
end

-- Elemental Trail (ice) -------------------------------------------------------------------------------------------

export type TraceCount = { n: number, at: number }

-- One zone tick on an enemy: consecutive ticks (at most 1.5 s apart) count up; `need` of them freeze (and reset).
function TreeDestroyer.traceTick(prev: TraceCount?, now: number, need: number): (TraceCount, boolean)
	local n = if prev and now - prev.at <= 1.5 then prev.n + 1 else 1
	if need > 0 and n >= need then
		return { n = 0, at = now }, true
	end
	return { n = n, at = now }, false
end

-- Doom Echo: the cooldown of the next heavy spell after Cataclysm, `factor` x faster.
function TreeDestroyer.echoCooldown(seconds: number, factor: number): number
	if factor <= 1 then
		return seconds
	end
	return seconds / factor
end

-- Elemental Burst's charges with Deluge (the larger count).
function TreeDestroyer.burstMax(deluge: number): number
	return math.max(Rules.burstCharges, math.floor(deluge + 0.5))
end

return TreeDestroyer
