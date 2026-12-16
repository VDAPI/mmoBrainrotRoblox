--!strict
-- drzewka 2.0 Mag, Runist (zespol/drzewka/mag/WDROZENIE.md "Runy"): the pure rules of runes on the ground. Numbers in
-- Data/Skills.RUNE, the skills' values and the tree nodes' values (hooks); RuneService (server) only calls these.
--   * A Mage keeps at most `limit` runes (RUNE.max, Field Lord's fieldRunes when higher); a new one pushes out the
--     oldest (place).
--   * Lone Warden: no ally within its radius makes runes stronger (strength); Rune Circle makes them wider (radius).
--   * Rune Circle: an enemy that stood ccWait s in a rune is controlled by the weapon's element (circleKind).
--   * Rune Web: lines between the Mage's runes (webPairs) catch enemies within RUNE.webWidth (segmentDistance).
--   * Seal Cage: an enemy outside the cage's circle is put back on its rim (cageClamp).
--   * Warden / Field Lord: the Mage's outgoing damage (damageMul, never below 0.1).

local SkillData = require("../Data/Skills")

local RUNE = SkillData.RUNE

export type Flat = { x: number, z: number }
export type Rune = { id: number, x: number, z: number, radius: number, placedAt: number, endsAt: number }

local Runes = {}

-- Runes a Mage may keep at once.
function Runes.limit(fieldRunes: number): number
	return math.max(RUNE.max, math.floor(fieldRunes))
end

-- Adds `rune` to `list` (in place, oldest first) and returns the runes pushed out to stay within `limit`.
function Runes.place(list: { Rune }, rune: Rune, limit: number): { Rune }
	table.insert(list, rune)
	local out: { Rune } = {}
	while #list > math.max(1, limit) do
		table.insert(out, table.remove(list, 1) :: Rune)
	end
	return out
end

-- Takes the runes that ended at `now` out of `list` (in place) and returns them.
function Runes.expire(list: { Rune }, now: number): { Rune }
	local out: { Rune } = {}
	for i = #list, 1, -1 do
		if list[i].endsAt <= now then
			table.insert(out, 1, table.remove(list, i) :: Rune)
		end
	end
	return out
end

-- Radius of a rune: the base x (1 + Rune Circle %) x Pen's multiplier (1 = none).
function Runes.radius(base: number, circlePct: number, mul: number?): number
	return base * (1 + math.max(0, circlePct) / 100) * math.max(1, mul or 1)
end

-- Lone Warden: true when the hook is on and no ally stands within `radius` (nearest = nil: no ally at all).
function Runes.lone(hook: number, nearest: number?, radius: number): boolean
	return hook > 0 and (nearest == nil or nearest > radius)
end

-- Strength multiplier of a rune's effects (armor, ticks): Lone Warden's runes % while alone.
function Runes.strength(alone: boolean, loneRunes: number): number
	return if alone then 1 + loneRunes / 100 else 1
end

function Runes.inside(rune: Rune, p: Flat, margin: number?): boolean
	local dx, dz = p.x - rune.x, p.z - rune.z
	local r = rune.radius + (margin or 0)
	return dx * dx + dz * dz <= r * r
end

-- Rune Circle's control by the weapon's element: fire fear, ice freeze, lightning a stun that breaks a cast.
function Runes.circleKind(element: string?): string
	if element == "fire" then
		return "fear"
	elseif element == "ice" then
		return "freeze"
	end
	return "stun"
end

-- Seconds of Rune Circle's control: the node's own (fire / ice) or RUNE.circleStun (lightning).
function Runes.circleDuration(element: string?, nodeCc: number): number
	if element == "fire" or element == "ice" then
		return math.max(0, nodeCc)
	end
	return RUNE.circleStun
end

-- Whether an enemy that entered at `enteredAt` has stood long enough (Rune Circle's wait).
function Runes.ready(enteredAt: number?, now: number, wait: number): boolean
	return enteredAt ~= nil and now - enteredAt >= wait
end

-- Once-per-gap gates (Cleanse per ally, Last Breath, Unbroken Circle, Great Shield, Stillness).
function Runes.off(last: number?, now: number, gap: number): boolean
	return last == nil or now - last >= gap
end

-- Rune Web: every pair of the Mage's runes, oldest first ({ i, j } indexes).
function Runes.webPairs(count: number): { { number } }
	local out: { { number } } = {}
	for i = 1, count - 1 do
		for j = i + 1, count do
			table.insert(out, { i, j })
		end
	end
	return out
end

-- Flat distance from `p` to the segment a-b.
function Runes.segmentDistance(a: Flat, b: Flat, p: Flat): number
	local abx, abz = b.x - a.x, b.z - a.z
	local length2 = abx * abx + abz * abz
	local t = 0
	if length2 > 0 then
		t = math.clamp(((p.x - a.x) * abx + (p.z - a.z) * abz) / length2, 0, 1)
	end
	local cx, cz = a.x + abx * t, a.z + abz * t
	return math.sqrt((p.x - cx) ^ 2 + (p.z - cz) ^ 2)
end

-- Seal Cage: the point on the rim (a stud inside) for a position outside the circle; nil while inside.
function Runes.cageClamp(center: Flat, radius: number, p: Flat): Flat?
	local dx, dz = p.x - center.x, p.z - center.z
	local d = math.sqrt(dx * dx + dz * dz)
	if d <= radius then
		return nil
	end
	local keep = math.max(0, radius - 1) / d
	return { x = center.x + dx * keep, z = center.z + dz * keep }
end

-- Shield multiplier of Woven Shields: alone (no ally in reach) x RUNE.aloneMul; Warden x its hook (2).
function Runes.shieldMul(alone: boolean, warden: number): number
	local mul = if alone then RUNE.aloneMul else 1
	if warden > 0 then
		mul *= warden
	end
	return mul
end

-- The Mage's damage multiplier: Warden's wardenDmg % always, Field Lord's fieldDmg % on targets not under the Mage's
-- control (both negative numbers of the nodes).
function Runes.damageMul(wardenDmg: number, fieldDmg: number, controlled: boolean): number
	local mul = 1 + math.min(0, wardenDmg) / 100
	if not controlled then
		mul *= 1 + math.min(0, fieldDmg) / 100
	end
	return math.max(0.1, mul)
end

-- Control seconds with Field Lord's +fieldCc %.
function Runes.ccDuration(base: number, fieldCc: number): number
	return base * (1 + math.max(0, fieldCc) / 100)
end

return Runes
