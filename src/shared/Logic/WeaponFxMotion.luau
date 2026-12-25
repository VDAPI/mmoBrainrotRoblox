--!strict
-- How the pieces of a weapon's signature (Data/WeaponFx) stand and move, pure: the one function behind the game
-- (Controllers/CosmeticFxController), the wardrobe's preview (Vfx/PreviewFx) and the review renders (tools/postac/bron).
-- Everything is in the weapon's frame (Data/WeaponFx): +Y to the tip, +X the edge, Z the sides, studs; `t` in seconds.
-- `swing` 0..1 = how hard the weapon is swung now, `sx`, `sy`, `sz` = the way its tip flies then (a unit vector).

local WeaponFx = require("../Data/WeaponFx")
local WeaponWork = require("../Data/WeaponWork")

local WeaponFxMotion = {}

export type Vec = { number }
-- A piece's root, its length's direction, the direction square to its face (both unit, square to each other), its size.
-- `fade` = how far it has faded (0..1, nil = it never does).
export type Pose = { at: Vec, up: Vec, face: Vec, size: number, fade: number? }

local TAU = math.pi * 2
WeaponFxMotion.GONE = 0.02 -- the size of a piece that is not there now
local NEAR = 0.75 -- studs over the palm: no small piece on a handle comes nearer to the fist

-- studs a pair of wings or sickles stands higher on a staff: its head is beside the wearer's own, and the inner one of the
-- pair cut into the helmet
local OVER_HELMET = 0.4
-- On a bow a wing or a sickle stands on each limb at this share of it, clear of the fist, and leans out of the bow's plane:
-- the lowered bow points away from the camera and only what stands off its side and its back is seen from behind.
local WING_ROOT, SICKLE_ROOT = 0.42, 0.45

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

-- The front of a bow at the share `k` of a limb: it bends back from the riser.
local function bent(seat: WeaponFx.Seat, k: number): number
	return seat.wide - seat.sag * k * k
end

-- How long a bow's limb is: the upper one (`side` 1) or the lower one (-1).
local function limb(seat: WeaponFx.Seat, side: number): number
	return if side > 0 then seat.to else seat.low
end

-- Under how much smaller a broadhead stands: a wide head carries a lighter one.
local function headed(sign: WeaponFx.Broadhead, seat: WeaponFx.Seat): number
	return seat.size * (if seat.form == "head" then sign.small else 1)
end

-- Where the signature sits against the middle line of the working part (Logic/WeaponWork) and its axis.
local function centre(sign: WeaponFx.Sign, seat: WeaponFx.Seat): (Vec, Vec)
	local form = seat.form
	local tip: Vec = { 0, 1, 0 }
	local from, to = seat.from, seat.to
	local middle = (from + to) / 2
	if sign.kind == "broadhead" then
		if form == "bow" then
			return { seat.wide + 0.3, 0, 0 }, { 1, 0, 0 }
		elseif form == "head" then
			return { 0, to + sign.over - (sign.sunk[seat.kind] or 0) + sign.foot * headed(sign, seat), 0 }, tip
		end
		return { 0, to + sign.past * seat.size, 0 }, tip
	elseif sign.kind == "wings" then
		if form == "bow" then
			-- the root of the upper limb's wing
			return { bent(seat, WING_ROOT), WING_ROOT * seat.to, 0 }, tip
		elseif form == "crossbow" then
			return { 0, 0.42 + to * 0.05, 0 }, tip
		end
		-- at the guard of a blade, at the foot of a head
		local up = if form == "blade" then -0.02 elseif form == "staff" then OVER_HELMET else 0
		return { 0, from + up - (if form == "blade" then 0 else 0.1 * seat.size), 0 }, tip
	elseif sign.kind == "slabs" then
		return { 0, if form == "bow" then 0 else middle, 0 }, tip
	elseif form == "bow" then
		return { seat.wide + (if sign.kind == "flakes" then 0.08 else 0), 0, 0 }, tip
	elseif form == "crossbow" then
		return { math.max(0.06, seat.wide * 0.5), to - 0.05, 0 }, tip
	elseif sign.kind == "flakes" and form == "blade" and seat.out then
		-- a blade behind the pauldron: by the tip and out from the body
		return { 0, from + (to - from) * 0.8, seat.out * WeaponWork.HIDDEN.out }, tip
	elseif sign.kind == "flakes" and form == "blade" then
		return { 0, from + (to - from) * 0.16, 0 }, tip
	elseif sign.kind == "crescents" and form == "staff" then
		return { 0, middle + OVER_HELMET, 0 }, tip
	elseif sign.kind == "crescents" and form == "spear" then
		return { 0, to - 0.35 * (to - from), 0 }, tip -- by the point
	end
	return { 0, middle, 0 }, tip
end

-- The signatures are laid round the middle line of the working part: how far it is from the palm's (a bow and a
-- crossbow count X from the palm: their front, their top).
local function shifted(seat: WeaponFx.Seat, at: Vec): Vec
	local own = seat.form ~= "bow" and seat.form ~= "crossbow"
	return { at[1] + (if own then seat.x else 0), at[2], at[3] + seat.z }
end

-- Where the signature sits (the light rays and sparks marked `sign` in Data/CosmeticStyles are born there too) and its axis.
function WeaponFxMotion.heart(sign: WeaponFx.Sign, seat: WeaponFx.Seat): (Vec, Vec)
	local at, axis = centre(sign, seat)
	return shifted(seat, at), axis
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
	i: number,
	t: number,
	swing: number,
	way: Vec
): Pose
	local open, flip = apart(s, i, t)
	open = math.max(open, swing * 0.8)
	local size = headed(s, seat)
	if seat.form == "bow" then
		-- the limbs end in a shard each, the riser carries the smallest: never farther than `near` from the wood
		size *= s.limb[i]
		local side = if i == 1 then 1 else -1
		local up: Vec = if i == 3 then { 1, 0, 0 } else unit({ 0.32, side, 0 })
		local wood: Vec = if i == 3 then { seat.wide, 0, 0 } else { bent(seat, 1), side * limb(seat, side), 0 }
		local place = add(wood, up, 0.8 * s.foot * size + math.min(1, open) * s.near) -- whole, it bites the wood
		local face = turn(square(up, { 0, 0, 1 }), up, 360 * flip + 45)
		return { at = place, up = up, face = square(up, face), size = size }
	end
	local at, axis = centre(s, seat)
	-- the first shard on the edge's side, turning slowly together, faster in a swing
	local out = turn({ 1, 0, 0 }, axis, 120 * (i - 1) + s.turn * t)
	-- round an orb or a prod the three stand a little apart even when whole
	local gap = if seat.form == "blade" or seat.form == "head" then 0 else 0.55 * math.min(seat.wide, 0.6)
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
local function station(s: WeaponFx.Spines, seat: WeaponFx.Seat, i: number): (Vec, Vec, Vec)
	local n = #s.sizes
	local side = if i % 2 == 0 then 1 else -1
	local form = seat.form
	local tip: Vec = { 0, 1, 0 }
	if form == "bow" then
		-- three on each limb, the front of the bow
		local half = n / 2
		local up = if i > half then 1 else -1
		local k = (if i > half then i - half else half + 1 - i) -- 1 = by the riser
		local share = 0.2 + 0.24 * k
		local place: Vec = { bent(seat, share), up * share * limb(seat, up), 0 }
		return place, turn({ 1, 0, 0 }, tip, side * s.fan), { 0, up, 0 }
	elseif form == "crossbow" then
		-- on both arms of the prod, forwards
		local half = n / 2
		local arm = if i > half then 1 else -1
		local k = (if i > half then i - half else half + 1 - i)
		local z = (0.12 + 0.27 * k) * seat.deep
		local way = unit({ 0.45 + 0.25 * side, 1, 0 })
		return { seat.wide * 0.5, seat.to - 0.08 - 0.22 * (z / seat.deep) ^ 2, arm * z }, way, { 0, 0, arm }
	elseif form == "head" or form == "staff" then
		-- a crown of claws round the head
		local a = 360 / n * (i - 0.5)
		local out: Vec = turn({ 1, 0, 0 }, tip, a)
		local y = seat.from + (seat.to - seat.from) * (if form == "staff" then 0.12 else 0.35)
		local place: Vec = { out[1] * seat.wide * 0.75, y, out[3] * seat.deep * 0.75 }
		return place, unit(add(out, tip, 0.35)), tip
	end
	local y = seat.from + (seat.to - seat.from) * (0.05 + 0.83 * (i - 1) / (n - 1))
	return { seat.wide * 0.55, y, 0 }, turn({ 1, 0, 0 }, tip, side * s.fan), tip
end

-- Its root, the way it points, and its flat side.
local function crystal(s: WeaponFx.Spines, seat: WeaponFx.Seat, i: number, swing: number): (Vec, Vec, Vec)
	local place, out, along = station(s, seat, i)
	local axis = unit(cross(out, along))
	local onEdge = seat.form == "blade" or seat.form == "spear"
	local rake = s.rake + s.lay * swing + (if onEdge and i > #s.sizes - 2 then s.last * (1 - swing) else 0)
	local up = turn(out, axis, rake)
	return place, up, square(up, axis)
end

local function spine(s: WeaponFx.Spines, seat: WeaponFx.Seat, i: number, t: number, swing: number): Pose
	local u = t % s.every
	local began = u - s.step * (i - 1)
	local grown = if began < 0 then 0 else spring(began / s.grow)
	-- it snaps off short, the ones at the tip last (the big pieces that fly are loose ones)
	grown *= 1 - smooth((u - (s.every - s.fall) - 0.05 * (i - 1)) / s.snap)
	local share = s.stub + (1 - s.stub) * math.max(grown, swing)
	local place, up, face = crystal(s, seat, i, swing)
	return { at = place, up = up, face = face, size = seat.size * s.sizes[i] * share }
end

-- How far the wings are spread at `t` (0 = folded, 1 = open): folding, folded, the blow with an overshoot, wide open, and
-- back to half open, breathing.
function WeaponFxMotion.spread(s: WeaponFx.Wings, t: number): number
	local u = t % s.every
	local fold, wait, blow, wide = s.beat[1], s.beat[2], s.beat[3], s.beat[4]
	local breath = s.breath * math.sin(TAU * u / s.breathe)
	local rest = s.rest + breath * smooth((s.every - u) / 0.6)
	if u < fold then
		return s.rest * (1 - smooth(u / fold))
	end
	u -= fold + wait
	if u < 0 then
		return 0
	elseif u < blow + wide then
		return spring(u / blow)
	end
	return 1 + (rest - 1) * smooth((u - blow - wide) / 0.7)
end

local CROSSBOW_WINGS = 160 -- degrees the pair is turned round the stock

local function feather(s: WeaponFx.Wings, seat: WeaponFx.Seat, i: number, t: number, swing: number, way: Vec): Pose
	local n = #s.models
	local side = if i > n then 1 else -1
	local k = (i - 1) % n + 1
	local at, axis = centre(s, seat)
	-- in a swing they draw in, but stay a pair
	local spread = WeaponFxMotion.spread(s, t)
	spread += (0.25 - spread) * swing
	local angle = s.shut[k] + (s.open[k] - s.shut[k]) * spread
	local size = seat.size * s.scale
	local out: Vec
	if seat.form == "bow" then
		-- a wing on each limb, its feathers towards the limb's end; the longest stands up from the bow's side, the shorter
		-- ones turn to its back, so it is a wing from beside the archer and from behind
		local reach = limb(seat, side)
		local tip: Vec = { 0, side, 0 }
		local fan = math.rad(12 + 30 * (k - 1) * (0.4 + 0.6 * spread))
		out = { -math.sin(fan), 0, math.cos(fan) }
		local up = turn(tip, unit(cross(tip, out)), 28 + 0.75 * angle)
		local root: Vec = { bent(seat, WING_ROOT) - 0.05 * k, side * (WING_ROOT + 0.05 * (3 - k)) * reach, 0.05 }
		local broad = add(cross(tip, out), tip, 1.3)
		return { at = root, up = up, face = square(up, broad), size = size * 0.95 }
	elseif seat.form == "crossbow" then
		-- one lifted off the stock's side, one hanging off the other: two wings from the side, and the bolt's way stays free
		out = turn({ 0, 0, side }, axis, CROSSBOW_WINGS)
	else
		-- the pair turned round the weapon: two wings from the side and two from behind
		out = turn({ 0, 0, side }, axis, s.round)
	end
	local place = add(at, out, math.max(s.out * seat.size * (0.55 + 0.45 * spread), math.min(seat.deep, 0.5) * 0.7))
	local face = unit(cross(axis, out))
	local up = turn(axis, face, angle)
	-- the feathers overlap like roof tiles and are left a little behind by a swing
	place = add(place, face, (k - 2) * 0.05 * side)
	if seat.form == "head" and seat.deep < seat.wide / 2 then
		place = add(place, out, 0.15) -- clear of an axe's blade
	end
	up = unit(add(up, way, -0.35 * swing))
	return { at = place, up = up, face = square(up, face), size = size }
end

-- How far the glacier stands open at `t`: three jerks, each with its own stop, and the slam.
function WeaponFxMotion.cracked(s: WeaponFx.Slabs, t: number): number
	local u = t % s.every - s.shut
	if u <= 0 then
		return 0
	end
	local slam = s.every - s.shut - s.slam
	if u >= slam then
		return 1 - smooth((u - slam) / s.slam) ^ 1.5
	end
	local k = math.min(2, math.floor(u / s.jerk))
	return math.min(1, (k + spring((u - k * s.jerk) / (s.jerk * 0.35))) / 3)
end

-- Block number `i` of the glacier: where it stands shut, the way it leaves the weapon, and its length's way.
local function block(seat: WeaponFx.Seat, i: number): (Vec, Vec, Vec)
	local form = seat.form
	local side = if i % 2 == 0 then -1 else 1
	local k = math.floor((i - 1) / 2) -- 0, 1, 2 from the grip
	local tip: Vec = { 0, 1, 0 }
	if form == "bow" then
		local way = if i > 3 then -1 else 1
		local share = 0.2 + 0.25 * ((i - 1) % 3)
		local place: Vec = { bent(seat, share) + 0.07, way * share * limb(seat, way), 0 }
		return place, { 1, 0, 0 }, unit({ -0.16, way, 0 })
	elseif form == "crossbow" then
		local arm = if i > 3 then -1 else 1
		local z = (0.1 + 0.3 * ((i - 1) % 3)) * seat.deep
		local place: Vec = { seat.wide * 0.4, seat.to - 0.04 - 0.25 * (z / seat.deep) ^ 2, arm * z }
		return place, unit({ 0.25, 1, 0 }), unit({ 0, -0.3, arm })
	elseif form == "head" or form == "staff" then
		-- standing stones round the head
		local out = turn({ 1, 0, 0 }, tip, 60 * i - 30)
		local wide, deep = seat.wide * 0.8 + 0.1, seat.deep * 0.8 + 0.14
		local y = seat.from + ((if form == "staff" then -0.1 else 0) + 0.16 * (i % 3)) * seat.size
		return { out[1] * wide, y, out[3] * deep }, out, unit(add(tip, out, 0.22))
	end
	local y = seat.from + (seat.to - seat.from) * (0.02 + 0.3 * k + (if side < 0 then 0.126 else 0))
	return { side * seat.wide * (0.62 - 0.1 * k), y, 0 }, { side, 0, 0 }, unit({ -0.05 * side, 1, 0 })
end

local function slab(s: WeaponFx.Slabs, seat: WeaponFx.Seat, i: number, t: number, swing: number, way: Vec): Pose
	local open = math.max(WeaponFxMotion.cracked(s, t), swing * 0.7)
	local at, out, up = block(seat, i)
	local size = seat.size * s.sizes[i]
	local place = add(at, out, open * s.apart * size)
	place = add(place, up, (if i % 3 == 0 then 1 elseif i % 3 == 1 then -0.6 else 0.35) * open * s.slide * size)
	place = add(place, way, -swing * s.drag * size * (0.4 + 0.12 * i))
	-- a leaning block grinds a little round as it leaves
	local leaned = turn(up, unit(cross(up, out)), open * (4 + 3 * (i % 3)))
	local away = square(leaned, out)
	return { at = place, up = leaned, face = cross({ -away[1], -away[2], -away[3] }, leaned), size = size }
end

-- The duel at `t`: the half turn done (0..1), and how far the blades are drawn back (1) or driven in (-1).
function WeaponFxMotion.duel(s: WeaponFx.Crescents, t: number): (number, number)
	local u = t % s.every
	local strike = s.every - s.strike
	if u >= strike then
		local v = (u - strike) / s.strike
		return 1, 1 - 2 * v * v
	end
	local start = strike - s.circle
	local turned = smooth((u - start) / s.circle)
	local drawn = smooth((u - (strike - s.wind)) / (s.wind * 0.8))
	-- thrown apart by the blow, and settling
	local rebound = -math.exp(-u * 9) * math.cos(u * 16)
	return turned, drawn + rebound * (1 - drawn)
end

local function crescent(s: WeaponFx.Crescents, seat: WeaponFx.Seat, i: number, t: number, swing: number, way: Vec): Pose
	local at, axis = centre(s, seat)
	if i == 5 then
		-- the star of the blow: there as the blades hit, gone in a blink
		local u = (t % s.every) / s.flash
		local on = u < 1 and swing < 0.5
		return {
			at = at,
			up = axis,
			face = square(axis, turn({ 0, 0, 1 }, axis, s.round)),
			size = if on then seat.size * s.sizes[i] * (0.6 + 0.4 * math.min(1, u * 3)) else WeaponFxMotion.GONE,
			fade = if on then u * u else 1,
		}
	end
	local turned, drawn = WeaponFxMotion.duel(s, t)
	drawn *= 1 - swing
	local small = i > 2
	local side = if i % 2 == 0 then -1 else 1
	local size = seat.size * s.sizes[i]
	if small and (seat.form == "blade" or seat.form == "crossbow" or seat.form == "bow") then
		-- there they would close the great pair's gaps: a duel of two
		return { at = at, up = axis, face = square(axis, { 0, 0, 1 }), size = WeaponFxMotion.GONE }
	end
	local off = s.gap + (if drawn > 0 then drawn * s.back else drawn * (s.gap - s.touch))
	if seat.form == "bow" then
		-- one behind each limb, leaning up from the bow's side with its broad face to the archer: they run in to the
		-- hand and strike
		local up = unit({ -0.15, side * 0.68, 0.72 })
		size *= 0.9
		local y = SICKLE_ROOT * limb(seat, side) + (off - s.gap) * 0.6
		local out = square(up, { -1, 0, 0 })
		local place = add({ bent(seat, SICKLE_ROOT) - 0.3, side * y, 0 }, up, 0.8 * size)
		return { at = place, up = up, face = cross({ -out[1], -out[2], -out[3] }, up), size = size }
	elseif seat.form == "crossbow" then
		-- a blade on each arm, lifted off the prod to show from beside the archer: they run in to the middle and strike
		local arm: Vec = { 0, 0, side }
		local share = 0.78
		local wood: Vec = { at[1], seat.to - 0.1 - 0.25 * share * share, 0 }
		size *= 0.88
		local place = add(wood, arm, seat.deep * share + (off - s.gap) * 0.6)
		local out = square(arm, { 0.9, 0.7, 0 })
		return { at = place, up = arm, face = cross({ -out[1], -out[2], -out[3] }, arm), size = size }
	end
	local angle = s.round + s.sway * math.sin(TAU * t / s.every) * (1 - turned)
	-- the small pair stands across the great one and circles the other way; every round starts where the last one ended
	turned += math.floor(t / s.every)
	angle += if small then 55 - 180 * turned else 180 * turned
	local out = turn({ side, 0, 0 }, axis, angle)
	local wide = math.sqrt((out[1] * seat.wide) ^ 2 + (out[3] * seat.deep) ^ 2) * 0.7
	local low = if small then math.max(-0.75 * seat.size, NEAR - at[2]) + (s.lift[seat.kind] or 0) else 0
	local far = wide + off * size * (if small then 0.6 else 1)
	if not small then
		-- (never nearer than they come in the blow: they do not cut into a wide head)
		far = math.max(far * (s.close[seat.kind] or 1), math.min(far, wide + s.touch * size))
	end
	local place = add(add(at, axis, low + swing * 0.12 * seat.to), out, far)
	place = add(place, way, -swing * s.drag * size)
	local face = cross({ -out[1], -out[2], -out[3] }, axis)
	return { at = place, up = axis, face = face, size = size }
end

-- How much of the snowflake's turn is done at `t` (0..1), and its jump as it locks.
function WeaponFxMotion.locked(s: WeaponFx.Flakes, t: number): (number, number)
	local u = t % s.every
	local since = u - s.spin
	return smooth(u / s.spin),
		if since > 0 then math.exp(-since * 7) * math.sin(math.min(1, since * 12) * math.pi / 2) else 0
end

local function flake(s: WeaponFx.Flakes, seat: WeaponFx.Seat, i: number, t: number, swing: number, way: Vec): Pose
	local at, axis = centre(s, seat)
	local done, kick = WeaponFxMotion.locked(s, t)
	local side = if i % 2 == 0 then -1 else 1
	local small = i == 3 or i == 4
	local form = seat.form
	local size = seat.size * s.sizes[i] * (1 + s.kick * kick)
	if form == "blade" and seat.out and not small then
		size *= WeaponWork.HIDDEN.flake
	end
	local ring = i == 5
	local fade: number? = nil
	if ring then
		-- flies out of the lock and is gone
		local u = (t % s.every - s.spin) / s.burst
		size = if u > 0 and u < 1
			then seat.size * s.sizes[i] * (0.3 + 0.7 * (1 - (1 - u) ^ 2)) * (1 - swing)
			else WeaponFxMotion.GONE
		size = math.max(WeaponFxMotion.GONE, size)
		fade = if u > 0 and u < 1 then u * u else 1
	end
	local place = at
	local normal: Vec = turn(turn({ 0, 0, 1 }, { 1, 0, 0 }, s.lean), axis, s.round)
	if form == "bow" then
		normal = unit({ 0.5, 0, -1 })
		size *= if small then 1 else 0.8
		if small then
			-- one on each limb's end
			place = { bent(seat, 1) + 0.1, side * limb(seat, side) * 0.93, 0 }
			size = seat.size * 0.99
		end
	elseif form == "crossbow" then
		normal = unit({ 0.82, -0.03, 0.55 }) -- turned to the camera behind and beside the archer
		size *= if small then 1 else 0.85
		if small then
			place = { at[1], seat.to - 0.35, side * seat.deep * 0.95 }
		end
	elseif small then
		local up = if form == "head"
				or form == "staff"
				or form == "spear"
			then math.max(NEAR + (if i == 3 then 0.45 else 0), at[2] - (if i == 3 then 0.95 else 1.6) * seat.size)
			else seat.from + (seat.to - seat.from) * (if i == 3 then 0.6 else 0.86)
		place = { 0, up, 0 }
	end
	if form ~= "bow" and form ~= "crossbow" then
		place = add(place, axis, swing * s.slide * seat.to * (if small then 0.5 else 1))
	end
	-- in a swing every flake lies in its plane, like a saw
	local plane = cross(axis, way)
	if swing > 0 and dot(plane, plane) > 0.04 then
		plane = unit(plane)
		local sign = if dot(plane, normal) < 0 then -1 else 1
		normal = unit(
			add({ normal[1] * (1 - swing), normal[2] * (1 - swing), normal[3] * (1 - swing) }, plane, sign * swing)
		)
	end
	-- the layers of the great one turn against each other, the small ones against their neighbour
	local angle = side * s.turn * done + side * s.whirl * swing + (if i == 4 then 30 else 0)
	local up = turn(square(normal, axis), normal, angle)
	return { at = place, up = up, face = square(up, normal), size = size, fade = fade }
end

-- How long the loose piece number `n` has been flying at `t`, nil while it is not.
function WeaponFxMotion.flying(sign: WeaponFx.Sign, n: number, t: number): number?
	local loose = sign.loose
	if not loose then
		return nil
	end
	local age = (t - loose.from - loose.step * (n - 1)) % sign.every
	return if age < loose.life then age else nil
end

-- Where the loose piece number `n` breaks off, the way it is thrown, and its length's way.
local function broken(sign: WeaponFx.Sign, seat: WeaponFx.Seat, n: number): (Vec, Vec, Vec)
	if sign.kind == "spines" then
		-- the four great crystals
		local i = #sign.sizes - 4 + n
		local place, up = crystal(sign, seat, i, 0)
		return add(place, up, 0.35 * seat.size * sign.sizes[i]), up, up
	elseif sign.kind == "slabs" then
		local at, out, up = block(seat, ({ 5, 6, 4, 3 })[n] or n)
		return add(add(at, up, 0.35 * seat.size), out, 0.2 * seat.size), unit(add(out, up, 0.5)), up
	end
	local at, axis = centre(sign, seat)
	local count = (sign.loose :: WeaponFx.Loose).count
	if sign.kind == "wings" then
		local side = if n % 2 == 0 then 1 else -1
		local out = if seat.form == "bow" then { -0.3, 0, 0.95 } else turn({ 0, 0, side }, axis, sign.round)
		return add(add(at, axis, 0.35 * n * seat.size), out, (0.95 - 0.12 * n) * seat.size),
			unit(add(out, axis, 0.7)),
			axis
	end
	local out = turn(square(axis, { 0.3, 0.1, 1 }), axis, 360 / count * n)
	return add(at, out, 0.2), unit(add(out, axis, if n % 2 == 0 then 0.9 else 0.2)), out
end

local function flight(
	sign: WeaponFx.Sign,
	loose: WeaponFx.Loose,
	seat: WeaponFx.Seat,
	n: number,
	t: number,
	down: Vec
): Pose
	local at, way, up = broken(sign, seat, n)
	local age = WeaponFxMotion.flying(sign, n, t)
	local side = square(up, cross(up, if math.abs(up[1]) < 0.8 then { 1, 0, 0 } else { 0, 0, 1 }))
	if not age then
		return { at = at, up = up, face = side, size = WeaponFxMotion.GONE }
	end
	local k = loose.drag
	local gone = if k > 0 then (1 - math.exp(-k * age)) / k else age
	local fell = if k > 0 then (age - gone) / k else age * age / 2
	local place = add(add(at, way, loose.throw * gone), down, loose.fall * fell)
	local axis = unit(add(side, way, 0.4))
	local angle = loose.spin * age * (if n % 2 == 0 then -1 else 1)
	if k > 0 then
		-- a feather rocks to and fro as it sinks
		angle = loose.spin * math.sin(age * 4 + n) * math.min(1, age * 3)
		place = add(place, cross(way, down), 0.3 * math.sin(age * 4 + n * 2) * math.min(1, age))
	end
	local turned = unit(turn(up, axis, angle))
	local left = age / loose.life
	return {
		at = place,
		up = turned,
		face = square(turned, turn(side, axis, angle)),
		size = math.max(
			WeaponFxMotion.GONE,
			seat.size * loose.size * math.min(1, 0.4 + age * 12) * (1 - smooth((left - 0.65) / 0.35))
		),
	}
end

local function placed(
	sign: WeaponFx.Sign,
	seat: WeaponFx.Seat,
	i: number,
	t: number,
	hard: number,
	to: Vec,
	down: Vec?
): Pose
	local loose = sign.loose
	local fixed = if loose then WeaponFx.fixedOf(sign) else math.huge
	if loose and i > fixed then
		return flight(sign, loose, seat, i - fixed, t, down or { 0, -1, 0 })
	elseif sign.kind == "broadhead" then
		return broadhead(sign, seat, i, t, hard, to)
	elseif sign.kind == "spines" then
		return spine(sign, seat, i, t, hard)
	elseif sign.kind == "wings" then
		return feather(sign, seat, i, t, hard, to)
	elseif sign.kind == "slabs" then
		return slab(sign, seat, i, t, hard, to)
	elseif sign.kind == "crescents" then
		return crescent(sign, seat, i, t, hard, to)
	end
	return flake(sign, seat, i, t, hard, to)
end

-- Piece number `i` of `sign` on the working part `seat`. `down` = the world's down in the weapon's
-- frame, for the loose pieces.
function WeaponFxMotion.pose(
	sign: WeaponFx.Sign,
	seat: WeaponFx.Seat,
	i: number,
	t: number,
	swing: number?,
	way: Vec?,
	down: Vec?
): Pose
	local pose = placed(sign, seat, i, t, math.clamp(swing or 0, 0, 1), way or { 0, 0, 0 }, down)
	pose.at = shifted(seat, pose.at)
	return pose
end

-- How hard a weapon is swung when its tip flies at `speed`, eased from `last` over `dt` seconds.
function WeaponFxMotion.swing(last: number, speed: number, dt: number): number
	local S = WeaponFx.SWING
	local want = smooth((speed - S.from) / (S.full - S.from))
	local rate = if want > last then S.take else S.letGo
	return last + (want - last) * (1 - math.exp(-rate * math.max(0, dt)))
end

-- One curved beam of a swing's ribbon: a cubic from `a` to `b` leaving along `da` and arriving along `db` (unit), its
-- handles `reach` studs long; `ua`, `ub` = the share of the ribbon at its ends.
export type Bow = { a: Vec, b: Vec, da: Vec, db: Vec, reach: number, ua: number, ub: number }

-- The places of `points` a ribbon goes through (WeaponFxMotion.arc), by number.
local function kept(points: { Vec }, ages: { number }, life: number, trim: boolean?): { number }
	local all: { number } = {}
	for i, p in points do
		local before = all[#all]
		if ages[i] <= life and (not before or dot(add(p, points[before], -1), add(p, points[before], -1)) > 0.0025) then
			table.insert(all, i)
		end
	end
	if trim then
		-- the way the ribbon comes to every point over half a stud and the way it leaves it: opposite at a turn back
		local function ahead(k: number, step: number, stop: number): Vec
			local d: Vec = { 0, 0, 0 }
			for j = k + step, stop, step do
				d = add(points[all[j]], points[all[k]], -1)
				if dot(d, d) > 0.25 then
					break
				end
			end
			return unit(d)
		end
		for k = 2, #all - 1 do
			if dot(ahead(k, -1, 1), ahead(k, 1, #all)) > 0.2 then
				for j = #all, k + 1, -1 do
					all[j] = nil
				end
				break
			end
		end
	end
	return all
end

-- The bright line on a ribbon's outer rim: its points and their ages, for WeaponFxMotion.arc without `trim`. It goes
-- through the places of the ribbon itself, so it ends where that does, moved by `rims` (the way to the rim when each was
-- left), less and less with their age, as the ribbon gets narrower.
function WeaponFxMotion.rim(
	points: { Vec },
	rims: { Vec },
	ages: { number },
	life: number,
	trim: boolean?
): ({ Vec }, { number })
	local all = kept(points, ages, life, trim)
	local oldest = math.max(1e-3, if #all > 0 then ages[all[#all]] else 0)
	local out, own = {}, {}
	for k, i in all do
		out[k], own[k] = add(points[i], rims[i], math.max(0, 1 - ages[i] / oldest)), ages[i]
	end
	return out, own
end

-- The ribbon through `points` (the newest first, `ages` in seconds), at most `most` beams. Where a weapon has been are a
-- few points a swing, 20 degrees apart or more: straight lines between them make corners. Every tangent here is the one
-- of the circle through three neighbours, and the handles are the circle's, so a swing's arc is drawn round. `trim` = it
-- ends where the weapon turned back.
function WeaponFxMotion.arc(points: { Vec }, ages: { number }, life: number, most: number, trim: boolean?): { Bow }
	local all = kept(points, ages, life, trim)
	local n = math.min(#all, most + 1)
	if n < 2 then
		return {}
	end
	local pick: { number } = {}
	for k = 1, n do
		pick[k] = all[1 + math.round((k - 1) * (#all - 1) / (n - 1))]
	end
	local chord: { Vec }, span: { number } = {}, {}
	for k = 1, n - 1 do
		local d = add(points[pick[k + 1]], points[pick[k]], -1)
		span[k] = math.sqrt(dot(d, d))
		chord[k] = unit(d)
	end
	local tangent: { Vec } = {}
	for k = 2, n - 1 do
		local d = add({ 0, 0, 0 }, chord[k - 1], span[k])
		d = add(d, chord[k], span[k - 1])
		tangent[k] = if dot(d, d) > 1e-8 then unit(d) else chord[k]
	end
	-- the ends mirror their neighbour over the chord, as on a circle
	local function mirrored(d: Vec, over: Vec): Vec
		return unit(add({ -d[1], -d[2], -d[3] }, over, 2 * dot(d, over)))
	end
	tangent[1] = if n > 2 then mirrored(tangent[2], chord[1]) else chord[1]
	tangent[n] = if n > 2 then mirrored(tangent[n - 1], chord[n - 1]) else chord[1]
	-- a ribbon that has just begun is short, and thin at its end too
	local oldest = math.max(1e-3, ages[pick[n]])
	local out: { Bow } = {}
	for k = 1, n - 1 do
		local bend = math.acos(math.clamp(dot(tangent[k], tangent[k + 1]), -1, 1))
		out[k] = {
			a = points[pick[k]],
			b = points[pick[k + 1]],
			da = tangent[k],
			db = tangent[k + 1],
			reach = span[k] / (3 * math.cos(math.min(bend, 2.6) / 4) ^ 2),
			ua = ages[pick[k]] / oldest,
			ub = ages[pick[k + 1]] / oldest,
		}
	end
	return out
end

return WeaponFxMotion
