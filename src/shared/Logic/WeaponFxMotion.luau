--!strict
-- How the pieces of a weapon's signature (Data/WeaponFx) stand and move, pure: the one function behind the game
-- (Controllers/CosmeticFxController), the wardrobe's preview (Vfx/PreviewFx) and the review renders (tools/postac/bron).
-- Everything is in the weapon's frame (Data/WeaponFx): +Y to the tip, +X the edge, Z the sides, studs; `t` in seconds.
-- `swing` 0..1 = how hard the weapon is swung now, `sx`, `sy`, `sz` = the way its tip flies then (a unit vector).

local WeaponFx = require("../Data/WeaponFx")

local WeaponFxMotion = {}

export type Vec = { number }
-- A piece's root, its length's direction, the direction square to its face (both unit, square to each other), its size.
export type Pose = { at: Vec, up: Vec, face: Vec, size: number }

local TAU = math.pi * 2

local function smooth(u: number): number
	local v = math.clamp(u, 0, 1)
	return v * v * (3 - 2 * v)
end

-- Overshoots its end by a tenth, then settles.
local function spring(u: number): number
	local v = math.clamp(u, 0, 1) - 1
	return 1 + v * v * (2.7 * v + 1.7)
end

local function add(a: Vec, b: Vec, k: number): Vec
	return { a[1] + b[1] * k, a[2] + b[2] * k, a[3] + b[3] * k }
end

local function dot(a: Vec, b: Vec): number
	return a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
end

local function cross(a: Vec, b: Vec): Vec
	return { a[2] * b[3] - a[3] * b[2], a[3] * b[1] - a[1] * b[3], a[1] * b[2] - a[2] * b[1] }
end

local function unit(a: Vec): Vec
	local n = math.sqrt(dot(a, a))
	return if n < 1e-9 then { 0, 1, 0 } else { a[1] / n, a[2] / n, a[3] / n }
end

-- `v` turned by `degrees` round the unit `axis`.
local function turn(v: Vec, axis: Vec, degrees: number): Vec
	local a = math.rad(degrees)
	local c, s = math.cos(a), math.sin(a)
	return add(add({ v[1] * c, v[2] * c, v[3] * c }, cross(axis, v), s), axis, dot(axis, v) * (1 - c))
end

-- `face` made square to the unit `up`.
local function square(up: Vec, face: Vec): Vec
	return unit(add(face, up, -dot(face, up)))
end

-- Where the signature sits (the light rays and sparks marked `sign` in Data/CosmeticStyles are born there too) and its axis.
-- `long` = the weapon from the palm to its tip.
function WeaponFxMotion.heart(sign: WeaponFx.Sign, seat: WeaponFx.Seat, long: number): (Vec, Vec)
	local form = seat.form
	if sign.kind == "broadhead" then
		if form == "bow" then
			-- a nocked arrow's head before the riser
			return { seat.wide + 0.75 * seat.size + sign.past, 0, 0 }, { 1, 0, 0 }
		end
		return { 0, long + sign.past * seat.size, 0 }, { 0, 1, 0 }
	elseif sign.kind == "wings" then
		if form == "bow" then
			return { seat.wide * 0.6, 0, 0 }, { 0, 1, 0 }
		elseif form == "staff" then
			return { 0, long - 1.35 * seat.size, 0 }, { 0, 1, 0 }
		elseif form == "head" then
			return { 0, long * 0.42, 0 }, { 0, 1, 0 }
		elseif form == "spear" then
			return { 0, long - 1.45, 0 }, { 0, 1, 0 }
		end
		return { 0, if form == "blade" then 0.36 + long * 0.17 else 0.42 + long * 0.05, 0 }, { 0, 1, 0 }
	end
	return { 0, if form == "bow" then 0 else long * 0.6, 0 }, { 0, 1, 0 }
end

-- How far apart the broadhead's shard number `i` is at `t` (0 = whole, 1 = apart), and how much of its turn-over is done.
local function apart(s: WeaponFx.Broadhead, i: number, t: number): (number, number)
	local u = t % s.every - s.shut - s.stagger * (i - 1)
	local back = s.every - s.shut - s.slam - s.stagger * 2
	if u <= 0 then
		return 0, 0
	elseif u < back then
		return spring(u / s.burst), smooth(u / back)
	end
	return 1 - smooth((u - back) / s.slam) ^ 1.6, 1
end

local function broadhead(
	s: WeaponFx.Broadhead,
	seat: WeaponFx.Seat,
	long: number,
	i: number,
	t: number,
	swing: number,
	way: Vec
): Pose
	local at, axis = WeaponFxMotion.heart(s, seat, long)
	local open, flip = apart(s, i, t)
	open = math.max(open, swing * 0.8)
	-- the first shard on the edge's side, turning slowly together, faster in a swing
	local start: Vec = if seat.form == "bow" then { 0, 1, 0 } else { 1, 0, 0 }
	local out = turn(start, axis, 120 * (i - 1) + s.turn * t)
	-- round a wide head the three stand a little apart even when whole
	local gap = if seat.form == "blade" or seat.form == "bow" then 0 else 0.55 * math.min(seat.wide, 0.6)
	local size = seat.size
	local place = add(at, out, gap + open * s.apart * size)
	place = add(place, axis, (if i == 1 then 1 else -0.35) * open * s.ahead * size)
	place = add(place, way, -swing * s.drag * size * (0.4 + 0.3 * i))
	local side = cross(axis, out)
	local up = turn(axis, side, open * s.lean + gap * 14)
	-- its flat faces look round the axis; it turns over once about its own length while it is out
	local face = turn(square(up, side), up, 360 * flip)
	return { at = place, up = up, face = square(up, face), size = size }
end

-- Crystal number `i` of `n`: its root on the weapon, the way it points before the rake, and the rake's way.
local function station(s: WeaponFx.Spines, seat: WeaponFx.Seat, long: number, i: number): (Vec, Vec, Vec)
	local n = #s.sizes
	local side = if i % 2 == 0 then 1 else -1
	local form = seat.form
	local tip: Vec = { 0, 1, 0 }
	if form == "bow" then
		-- three on each limb, the front of the bow
		local half = n / 2
		local up = if i > half then 1 else -1
		local k = (if i > half then i - half else half + 1 - i) -- 1 = by the riser
		local y = (0.2 + 0.24 * k) * long
		local bent = seat.wide - 0.34 * (y / long) ^ 2 * seat.size
		return { bent, up * y, 0 }, turn({ 1, 0, 0 }, tip, side * s.fan), { 0, up, 0 }
	elseif form == "crossbow" then
		-- on both arms of the prod, forwards
		local half = n / 2
		local arm = if i > half then 1 else -1
		local k = (if i > half then i - half else half + 1 - i)
		local z = (0.12 + 0.27 * k) * seat.deep
		local way = unit({ 0.45 + 0.25 * side, 1, 0 })
		return { 0.06, long * 0.96 - 0.22 * (z / seat.deep) ^ 2, arm * z }, way, { 0, 0, arm }
	elseif form == "head" or form == "staff" then
		-- a crown of claws round the head
		local a = 360 / n * (i - 0.5)
		local out: Vec = turn({ 1, 0, 0 }, tip, a)
		local under = if form == "staff" then 1.05 else 0.5
		local place: Vec = { out[1] * seat.wide * 0.75, long - under * seat.size, out[3] * seat.deep * 0.75 }
		return place, unit(add(out, tip, 0.35)), tip
	end
	local from, to = if form == "spear" then 0.62 else 0.2, 0.9
	local y = long * (from + (to - from) * (i - 1) / (n - 1))
	return { seat.wide * 0.55, y, 0 }, turn({ 1, 0, 0 }, tip, side * s.fan), tip
end

local function spine(s: WeaponFx.Spines, seat: WeaponFx.Seat, long: number, i: number, t: number, swing: number): Pose
	local u = t % s.every
	local grown = spring((u - s.step * (i - 1)) / s.grow)
	if u < s.step * (i - 1) then
		grown = 0
	end
	-- the breaking off runs the same way, all gone at the end of the round
	local late = u - (s.every - s.fall - 0.05 * (#s.sizes - i))
	local gone = if swing > 0 then smooth(late / s.fall) * (1 - swing) else smooth(late / s.fall)
	local share = (s.stub + (1 - s.stub) * math.max(grown, swing)) * (1 - gone)
	-- it is a stub again as the next round begins: the last tenth of the fall brings the new one out
	share = math.max(share, s.stub * smooth((late / s.fall - 0.75) / 0.25))
	local place, out, along = station(s, seat, long, i)
	local axis = unit(cross(out, along))
	local up = turn(out, axis, s.rake + s.lay * swing)
	-- thrown out, and back in its root before it grows again
	local thrown = if late > 0
		then math.sin(math.pi * math.clamp(late / s.fall, 0, 1) ^ 0.7) * s.fly * (1 - swing)
		else 0
	return {
		at = add(place, up, thrown * seat.size),
		up = up,
		face = square(up, axis),
		size = seat.size * s.sizes[i] * math.max(0.05, share),
	}
end

-- How far the wings are spread at `t`: breathing round the whole, and the strong beat: in, out past the whole, back.
function WeaponFxMotion.spread(s: WeaponFx.Wings, t: number): number
	local rest = 1 - s.breath * (0.5 + 0.5 * math.sin(TAU * t / s.breathe))
	local u = (t % s.every) / s.beat
	if u >= 1 then
		return rest
	end
	local beat = if u < 0.35 then 1 - 0.72 * smooth(u / 0.35) else 0.28 + 0.72 * spring((u - 0.35) / 0.65)
	local blend = smooth(math.min(u, 1 - u) * 8)
	return rest + (beat - rest) * blend
end

local function feather(
	s: WeaponFx.Wings,
	seat: WeaponFx.Seat,
	long: number,
	i: number,
	t: number,
	swing: number,
	way: Vec
): Pose
	local n = #s.models
	local side = if i > n then 1 else -1
	local k = (i - 1) % n + 1
	local at, axis = WeaponFxMotion.heart(s, seat, long)
	local spread = WeaponFxMotion.spread(s, t) * (1 - swing)
	local angle = s.shut[k] + (s.open[k] - s.shut[k]) * spread
	local out: Vec
	local place: Vec
	if seat.form == "bow" then
		-- one wing along each limb, opening forwards and away from the archer's body
		axis = { 0, side, 0 }
		out = unit({ 1, 0, -1 })
		place = add(at, axis, 0.32 * seat.size)
		angle *= 0.82
	else
		-- lifted towards the edge, so from the side they are more than a line
		out = unit({ math.sin(math.rad(s.rise)), 0, side * math.cos(math.rad(s.rise)) })
		place = add(at, out, math.min(seat.deep, 0.5) * 0.7 + 0.05)
	end
	local face = unit(cross(axis, out))
	local up = turn(axis, face, angle)
	-- the feathers overlap like roof tiles and are left a little behind by a swing
	place = add(place, face, (k - 2) * 0.05 * side)
	up = unit(add(up, way, -0.35 * swing))
	return { at = place, up = up, face = square(up, face), size = seat.size * s.scale }
end

-- Piece number `i` of `sign` on a weapon `long` studs from the palm to its tip.
function WeaponFxMotion.pose(
	sign: WeaponFx.Sign,
	seat: WeaponFx.Seat,
	long: number,
	i: number,
	t: number,
	swing: number?,
	way: Vec?
): Pose
	local hard = math.clamp(swing or 0, 0, 1)
	local to: Vec = way or { 0, 0, 0 }
	if sign.kind == "broadhead" then
		return broadhead(sign, seat, long, i, t, hard, to)
	elseif sign.kind == "spines" then
		return spine(sign, seat, long, i, t, hard)
	end
	return feather(sign, seat, long, i, t, hard, to)
end

-- How hard a weapon is swung when its tip flies at `speed`, eased from `last` over `dt` seconds.
function WeaponFxMotion.swing(last: number, speed: number, dt: number): number
	local S = WeaponFx.SWING
	local want = smooth((speed - S.from) / (S.full - S.from))
	local rate = if want > last then S.take else S.letGo
	return last + (want - last) * (1 - math.exp(-rate * math.max(0, dt)))
end

return WeaponFxMotion
