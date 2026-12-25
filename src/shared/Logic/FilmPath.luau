--!strict
-- Film camera paths (admin /film, 2026-12-10): the pure maths behind Data/FilmShots for FilmController. A shot moves
-- the camera along a Catmull-Rom spline through its keys (camera positions and look targets) with an ease on the
-- time; a follow shot keeps an offset from a moving character (side, height, ahead) that blends from its start value
-- to its end value; an orbit shot circles a fixed point. Positions are plain {x, y, z} tables so Lune can test them.

export type Vec = { x: number, y: number, z: number }
export type Ease = "linear" | "inOut" | "in" | "out"
-- {start, finish}: a value blended over the shot (one number = constant)
export type Pair = { number }

-- Camera beside a moving character. `dir` is the travel direction, side is to its right.
export type Follow = {
	side: Pair,
	up: Pair,
	ahead: Pair,
	lookUp: number?,
	lookAhead: number?,
}

-- Camera circling a point. Angle 0 = behind the point (opposite `face`), 90 = to its right; degrees.
export type Orbit = {
	angle: Pair,
	radius: Pair,
	height: Pair,
	lookUp: number?,
	lookAhead: number?,
}

local FilmPath = {}

local function vec(x: number, y: number, z: number): Vec
	return { x = x, y = y, z = z }
end

-- The eased fraction of a shot for a linear time fraction t (clamped to 0..1).
function FilmPath.ease(kind: Ease?, t: number): number
	local u = math.clamp(t, 0, 1)
	if kind == "linear" then
		return u
	elseif kind == "in" then
		return u * u * u
	elseif kind == "out" then
		local v = 1 - u
		return 1 - v * v * v
	end
	return 0.5 - 0.5 * math.cos(math.pi * u)
end

-- A pair blended at u (0..1); a missing pair is `default`.
function FilmPath.blend(pair: Pair?, u: number, default: number): number
	if not pair or #pair == 0 then
		return default
	end
	local a = pair[1]
	local b = pair[2] or a
	return a + (b - a) * math.clamp(u, 0, 1)
end

local function catmull(p0: number, p1: number, p2: number, p3: number, t: number): number
	local t2 = t * t
	local t3 = t2 * t
	return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
end

-- The point of a uniform Catmull-Rom spline through `keys` at u (0 = first key, 1 = last key). The ends repeat
-- their key, so the path starts and stops on the first and last key exactly.
function FilmPath.sample(keys: { Vec }, u: number): Vec
	local n = #keys
	assert(n > 0, "FilmPath.sample needs at least one key")
	if n == 1 then
		local k = keys[1]
		return vec(k.x, k.y, k.z)
	end
	local s = math.clamp(u, 0, 1) * (n - 1)
	local i = math.min(math.floor(s), n - 2) -- segment from keys[i + 1] to keys[i + 2]
	local f = s - i
	local p0 = keys[math.max(i, 1)]
	local p1 = keys[i + 1]
	local p2 = keys[i + 2]
	local p3 = keys[math.min(i + 3, n)]
	return vec(
		catmull(p0.x, p1.x, p2.x, p3.x, f),
		catmull(p0.y, p1.y, p2.y, p3.y, f),
		catmull(p0.z, p1.z, p2.z, p3.z, f)
	)
end

-- The flat unit direction from a to b (x, z); nil when they are (almost) on the same spot.
function FilmPath.flatDir(a: Vec, b: Vec): Vec?
	local dx, dz = b.x - a.x, b.z - a.z
	local len = math.sqrt(dx * dx + dz * dz)
	if len < 1e-3 then
		return nil
	end
	return vec(dx / len, 0, dz / len)
end

-- The right of a flat direction (dir x up).
function FilmPath.right(dir: Vec): Vec
	return vec(-dir.z, 0, dir.x)
end

-- Camera position and look target beside a character at `root` going along the flat `dir`, at blend u.
function FilmPath.follow(f: Follow, root: Vec, dir: Vec, u: number): (Vec, Vec)
	local side = FilmPath.right(dir)
	local s = FilmPath.blend(f.side, u, 0)
	local up = FilmPath.blend(f.up, u, 0)
	local ahead = FilmPath.blend(f.ahead, u, 0)
	local pos = vec(root.x + side.x * s + dir.x * ahead, root.y + up, root.z + side.z * s + dir.z * ahead)
	local lookUp = f.lookUp or 2.5
	local lookAhead = f.lookAhead or 2
	local look = vec(root.x + dir.x * lookAhead, root.y + lookUp, root.z + dir.z * lookAhead)
	return pos, look
end

-- Camera position and look target circling `center` that faces the flat `face` direction, at blend u.
function FilmPath.orbit(o: Orbit, center: Vec, face: Vec, u: number): (Vec, Vec)
	local a = math.rad(FilmPath.blend(o.angle, u, 0))
	local r = FilmPath.blend(o.radius, u, 10)
	local h = FilmPath.blend(o.height, u, 5)
	local right = FilmPath.right(face)
	-- behind = -face; the camera sits at behind * cos(a) + right * sin(a)
	local dx = -face.x * math.cos(a) + right.x * math.sin(a)
	local dz = -face.z * math.cos(a) + right.z * math.sin(a)
	local pos = vec(center.x + dx * r, center.y + h, center.z + dz * r)
	local lookAhead = o.lookAhead or 0
	local look = vec(center.x + face.x * lookAhead, center.y + (o.lookUp or 2), center.z + face.z * lookAhead)
	return pos, look
end

-- An orbit grown k times (radius, height and look height), for a focus bigger than the one it was drawn for.
function FilmPath.scaleOrbit(o: Orbit, k: number): Orbit
	local function times(pair: Pair): Pair
		local out = {}
		for i, value in pair do
			out[i] = value * k
		end
		return out
	end
	return {
		angle = o.angle,
		radius = times(o.radius),
		height = times(o.height),
		lookUp = (o.lookUp or 2) * k,
		lookAhead = if o.lookAhead then o.lookAhead * k else nil,
	}
end

-- Where a shot is at `elapsed` seconds: -1 before the move (pre-roll), 0..1 during it, > 1 after it.
function FilmPath.phase(elapsed: number, preroll: number, seconds: number): number
	if elapsed < preroll then
		return -1
	end
	return (elapsed - preroll) / math.max(seconds, 0.01)
end

-- The (vertical) field of view that shows `share` of the height: a closer lens from the same place.
function FilmPath.lens(fov: number, share: number): number
	return math.deg(2 * math.atan(math.tan(math.rad(fov) / 2) * share))
end

return FilmPath
