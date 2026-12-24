--!strict
-- Packs and patrols that move together (docs/zespol/swiat/PLAN.md §10-§11, owner: "packs move together and aggro
-- together"; first written for the Duskwood, exp-bor 2026-12-17, generic for every region). Pure (Lune):
--   * `route`: a closed loop of `points` waypoints round a centre (radius `radius`, each point jittered), every point
--     passing the caller's ground test (`ok`: walkable, off reserved places...); points that fail are retried closer
--     in and dropped when nothing fits, so a pack in a cramped corner walks a shorter loop or stays home,
--   * `formation`: the slot of member `i` of `n` round the walking point (the leader in front, the others in rows
--     behind it), so a pack walks as a body and not in single file,
--   * `offsetRoute`: the route a member walks (every waypoint moved by its slot, re-tested on the ground; the shared
--     waypoint where its own fails),
--   * `members`: the kinds of a pack of `size` (the area's first kind leads; the others repeat it `keep` of the time).
-- The server (MonsterService) gives every member its own route and the same pause, so they leave each waypoint
-- together; they fight together through their spawner group as before.

local Rng = require("./Rng")

local PackMove = {}

export type Point = { x: number, z: number }
export type RouteOpts = {
	radius: number, -- studs from the centre to a waypoint
	points: number, -- waypoints in the loop (2 = back and forth)
	jitter: number?, -- 0..1 of the radius each waypoint may move in or out (default 0.3)
}
export type Ok = (x: number, z: number) -> boolean

PackMove.SPACING = 4 -- studs between the slots of a formation
PackMove.SHRINK = { 1, 0.75, 0.5 } -- a waypoint whose ground fails is tried again at these parts of its distance

-- A closed loop of waypoints round (cx, cz), starting from a random angle, each passing `ok`. Fewer than two points
-- that pass = no route ({}).
function PackMove.route(cx: number, cz: number, opts: RouteOpts, rng: Rng.Rng, ok: Ok): { Point }
	local n = math.max(2, opts.points)
	local jitter = opts.jitter or 0.3
	local start = rng:float(0, math.pi * 2)
	local out: { Point } = {}
	for i = 0, n - 1 do
		local a = start + i * math.pi * 2 / n + rng:float(-0.25, 0.25) * math.pi / n
		local d = opts.radius * (1 + rng:float(-jitter, jitter))
		for _, k in PackMove.SHRINK do
			local x, z = cx + math.cos(a) * d * k, cz + math.sin(a) * d * k
			if ok(x, z) then
				table.insert(out, { x = x, z = z })
				break
			end
		end
	end
	if #out < 2 then
		return {}
	end
	return out
end

-- Slot (dx, dz) of member `i` (1 = the leader) in a pack of `n`, in the frame of the walk: -z ahead, x across.
-- The leader walks in front, then rows of up to three, `spacing` studs apart.
function PackMove.formation(i: number, n: number, spacing: number?): (number, number)
	local s = spacing or PackMove.SPACING
	if i <= 1 or n <= 1 then
		return 0, 0
	end
	local k = i - 2 -- 0-based among the followers
	local row = k // 3 + 1
	local inRow = math.min(3, n - 1 - (row - 1) * 3)
	local col = k % 3
	local x = (col - (inRow - 1) / 2) * s
	return x, row * s
end

-- Whether the ground round a waypoint has room for a pack of `n`, whatever way it comes from: the middle and a circle as
-- wide as the farthest slot of its formation.
function PackMove.roomy(x: number, z: number, n: number, spacing: number, ok: Ok): boolean
	if not ok(x, z) then
		return false
	end
	local far = 0
	for i = 2, n do
		local dx, dz = PackMove.formation(i, n, spacing)
		far = math.max(far, math.sqrt(dx * dx + dz * dz))
	end
	if far > 0 then
		for k = 0, 7 do
			local a = k * math.pi / 4
			if not ok(x + math.cos(a) * far, z + math.sin(a) * far) then
				return false
			end
		end
	end
	return true
end

-- The route of one member: every waypoint moved by its slot turned to the direction of travel towards it (the leg
-- from the previous waypoint), kept only where `ok` passes (else the shared waypoint).
function PackMove.offsetRoute(route: { Point }, dx: number, dz: number, ok: Ok?): { Point }
	local out: { Point } = {}
	local n = #route
	for i, p in route do
		local prev = route[(i - 2) % n + 1]
		local fx, fz = p.x - prev.x, p.z - prev.z
		local len = math.sqrt(fx * fx + fz * fz)
		if len < 1e-6 then
			fx, fz, len = 0, -1, 1
		end
		fx, fz = fx / len, fz / len
		-- across = forward turned right (x right when walking -z), behind = -forward
		local rx, rz = -fz, fx
		local x, z = p.x + rx * dx - fx * dz, p.z + rz * dx - fz * dz
		if ok == nil or ok(x, z) then
			table.insert(out, { x = x, z = z })
		else
			table.insert(out, { x = p.x, z = p.z })
		end
	end
	return out
end

-- Index of the waypoint nearest (x, z): where a member that spawned there starts walking.
function PackMove.nearest(route: { Point }, x: number, z: number): number
	local best, bestD = 1, math.huge
	for i, p in route do
		local d = (p.x - x) ^ 2 + (p.z - z) ^ 2
		if d < bestD then
			best, bestD = i, d
		end
	end
	return best
end

-- Kinds of a pack of `size`: the first pick leads, each other member repeats it with chance `keep` (default 0.65),
-- else a fresh pick (by `weights` when given, else even over `kinds`).
function PackMove.members(
	kinds: { string },
	size: number,
	rng: Rng.Rng,
	weights: { [string]: number }?,
	keep: number?
): { string }
	local function pick(): string
		return if weights then rng:weighted(weights) else rng:pick(kinds)
	end
	local lead = pick()
	local out = { lead }
	for _ = 2, size do
		table.insert(out, if #kinds > 1 and not rng:chance(keep or 0.65) then pick() else lead)
	end
	return out
end

return PackMove
