--!strict
--!native
--!optimize 2
-- Natural edge of a region map (owner 2026-12-08: "the maps are all square"): instead of the old square with
-- mountain balls and four invisible walls (World/Build.border), the playable land ends at a free outline, a closed
-- smooth curve through hand-placed control points, pushed in and out by noise. Inside the edge the ground rises in a
-- band of foothills, at the edge a cliff goes up and past it the ground keeps climbing into ridges and peaks. Canyons
-- (corridors along a polyline) cut through the rim to the portals; near the calm spots (portals, cave mouths) the
-- noise fades out so their walls stand where the data puts them.
--
-- Pure: the height functions (Logic/MeadowsTerrain), the generators (trees, rocks, nodes keep inside), the server's
-- invisible walls (`walls`, a contour of the signed distance) and the map sketch (`contour`) all read the same rim.
--
-- Signed distance `s`: negative inside the land, 0 on the edge, positive in the rim. Exact within REACH studs of the
-- outline (a 32-stud grid of nearby segments), +-REACH further away.

local TerrainLayers = require("./TerrainLayers")

local MapRim = {}

export type Canyon = {
	half: number, -- half-width of the floor
	pts: { { number } }, -- polyline { x, z }, from the land out through the rim
}

export type Config = {
	seed: number,
	outline: { { number } }, -- closed list of control points { x, z } (either winding)
	canyons: { Canyon }?,
	calm: { { number } }?, -- { x, z, r, foot? }: the edge's noise fades out within r; `foot` narrows the foothill band
	-- there (a cave mouth set right against the cliff face)
	wobble: { amp: number, scale: number }, -- noise on the edge (studs)
	foot: { band: number, h: number }, -- foothills: rise of `h` over `band` studs inside the edge
	cliff: { width: number, h: number, vary: number }, -- cliff: `h` (+- vary) over `width` studs past the edge
	-- past the cliff: slope, cap and ridge noise; `terrace` (studs) steps the mountains into flat-topped tiers
	peaks: { rise: number, max: number, amp: number, scale: number, terrace: number? },
	-- { x, z, r, h, w }: within r (smooth falloff) the cliff and the mountains stand `h` times as tall and the cliff is
	-- `w` times as wide (low mossy banks by a swamp, a towering wall by a glacier); one map, many faces
	moods: { { number } }?,
	wall: number, -- the invisible wall stands this far past the edge
}

export type Rim = {
	config: Config,
	calm: { { number } }, -- the config's calm spots { x, z, r, foot? }
	signed: (x: number, z: number) -> number,
	lift: (x: number, z: number) -> number,
	liftAt: (x: number, z: number, s: number) -> number,
	inside: (x: number, z: number, margin: number?) -> boolean,
	bounds: { x1: number, z1: number, x2: number, z2: number },
	half: number, -- half side of the smallest centred square holding the land (canyons included)
	contour: (level: number, step: number?) -> { { number } },
	walls: (step: number?) -> { { number } },
}

local smoothstep = TerrainLayers.smoothstep
local smootherstep = TerrainLayers.smootherstep
local fbm = TerrainLayers.fbm

MapRim.REACH = 150
local CELL = 32
local SPACING = 8 -- studs between the points of the sampled outline

-- Closed Catmull-Rom curve through the control points, sampled every ~SPACING studs.
local function sampleOutline(ctrl: { { number } }): { { number } }
	local n = #ctrl
	assert(n >= 4, "MapRim: the outline needs at least 4 points")
	local out: { { number } } = {}
	for i = 1, n do
		local p0 = ctrl[(i - 2) % n + 1]
		local p1 = ctrl[i]
		local p2 = ctrl[i % n + 1]
		local p3 = ctrl[(i + 1) % n + 1]
		local len = math.sqrt((p2[1] - p1[1]) ^ 2 + (p2[2] - p1[2]) ^ 2)
		local steps = math.max(1, math.ceil(len / SPACING))
		for k = 0, steps - 1 do
			local t = k / steps
			local t2, t3 = t * t, t * t * t
			local function c(a: number, b: number, cc: number, d: number): number
				return 0.5
					* (2 * b + (-a + cc) * t + (2 * a - 5 * b + 4 * cc - d) * t2 + (-a + 3 * b - 3 * cc + d) * t3)
			end
			table.insert(out, { c(p0[1], p1[1], p2[1], p3[1]), c(p0[2], p1[2], p2[2], p3[2]) })
		end
	end
	return out
end

-- Point-in-polygon (even-odd) against a closed polyline.
local function insidePoly(poly: { { number } }, x: number, z: number): boolean
	local c = false
	local n = #poly
	local j = n
	for i = 1, n do
		local a, b = poly[i], poly[j]
		if (a[2] > z) ~= (b[2] > z) and x < (b[1] - a[1]) * (z - a[2]) / (b[2] - a[2]) + a[1] then
			c = not c
		end
		j = i
	end
	return c
end

function MapRim.new(config: Config): Rim
	local poly = sampleOutline(config.outline)
	local n = #poly
	-- winding: with the shoelace area > 0 the land is on the left of a -> b, so "outside" is the right normal
	local area = 0
	for i = 1, n do
		local a, b = poly[i], poly[i % n + 1]
		area += a[1] * b[2] - b[1] * a[2]
	end
	local outSign = if area > 0 then 1 else -1
	-- outward unit normals of the segments and the vertices (angle-averaged) for the sign near a vertex
	local segN: { { number } } = {}
	for i = 1, n do
		local a, b = poly[i], poly[i % n + 1]
		local dx, dz = b[1] - a[1], b[2] - a[2]
		local len = math.max(1e-6, math.sqrt(dx * dx + dz * dz))
		-- right normal of (dx, dz) in the x-z plane read as x-y: (dz, -dx)
		segN[i] = { outSign * dz / len, -outSign * dx / len }
	end
	local vertN: { { number } } = {}
	for i = 1, n do
		local p, q = segN[(i - 2) % n + 1], segN[i]
		local vx, vz = p[1] + q[1], p[2] + q[2]
		local len = math.max(1e-6, math.sqrt(vx * vx + vz * vz))
		vertN[i] = { vx / len, vz / len }
	end

	local canyons: { Canyon } = config.canyons or {}
	local calm: { { number } } = config.calm or {}

	-- bounds of everything (outline and canyons), then the grid over them grown by REACH
	local x1, z1, x2, z2 = math.huge, math.huge, -math.huge, -math.huge
	local function grow(x: number, z: number, r: number)
		x1, z1 = math.min(x1, x - r), math.min(z1, z - r)
		x2, z2 = math.max(x2, x + r), math.max(z2, z + r)
	end
	for _, p in poly do
		grow(p[1], p[2], 0)
	end
	for _, c in canyons do
		for _, p in c.pts do
			grow(p[1], p[2], c.half)
		end
	end
	local landBounds = { x1 = x1, z1 = z1, x2 = x2, z2 = z2 }
	local R = MapRim.REACH
	local gx0 = math.floor((x1 - R) / CELL) - 1
	local gz0 = math.floor((z1 - R) / CELL) - 1
	local gx1 = math.floor((x2 + R) / CELL) + 1
	local W = gx1 - gx0 + 1
	local function cellKey(cx: number, cz: number): number
		return (cz - gz0) * W + (cx - gx0)
	end
	local outlineCells: { [number]: { number } } = {}
	local canyonCells: { [number]: { { number } } } = {}
	local function register(cells: { [number]: any }, ax: number, az: number, bx: number, bz: number, value: any)
		local cx0 = math.floor((math.min(ax, bx) - R) / CELL)
		local cx1 = math.floor((math.max(ax, bx) + R) / CELL)
		local cz0 = math.floor((math.min(az, bz) - R) / CELL)
		local cz1 = math.floor((math.max(az, bz) + R) / CELL)
		for cx = cx0, cx1 do
			for cz = cz0, cz1 do
				local k = cellKey(cx, cz)
				local list = cells[k]
				if not list then
					list = {}
					cells[k] = list
				end
				table.insert(list, value)
			end
		end
	end
	for i = 1, n do
		local a, b = poly[i], poly[i % n + 1]
		register(outlineCells, a[1], a[2], b[1], b[2], i)
	end
	for ci, c in canyons do
		for i = 1, #c.pts - 1 do
			local a, b = c.pts[i], c.pts[i + 1]
			register(canyonCells, a[1], a[2], b[1], b[2], { ci, i })
		end
	end
	-- far cells: inside or outside, decided once at the cell centre
	local farInside: { [number]: boolean } = {}
	local function farIn(cx: number, cz: number): boolean
		local k = cellKey(cx, cz)
		local v = farInside[k]
		if v == nil then
			v = insidePoly(poly, (cx + 0.5) * CELL, (cz + 0.5) * CELL)
			farInside[k] = v
		end
		return v :: boolean
	end

	-- exact signed distance to the outline (+-R past REACH)
	local function outlineSigned(x: number, z: number): number
		local cx, cz = math.floor(x / CELL), math.floor(z / CELL)
		local list = outlineCells[cellKey(cx, cz)]
		if not list then
			return if farIn(cx, cz) then -R else R
		end
		local best, bi, bt = math.huge, 0, 0
		for _, i in list do
			local a, b = poly[i], poly[i % n + 1]
			local d, t = TerrainLayers.segDist(a[1], a[2], b[1], b[2], x, z)
			if d < best then
				best, bi, bt = d, i, t
			end
		end
		if best > R then
			return if farIn(cx, cz) then -R else R
		end
		local a = poly[bi]
		local nx, nz
		if bt <= 1e-6 then
			nx, nz = vertN[bi][1], vertN[bi][2]
		elseif bt >= 1 - 1e-6 then
			local j = bi % n + 1
			nx, nz = vertN[j][1], vertN[j][2]
			a = poly[j]
		else
			nx, nz = segN[bi][1], segN[bi][2]
		end
		local side = (x - a[1]) * nx + (z - a[2]) * nz
		if bt > 1e-6 and bt < 1 - 1e-6 then
			-- on the segment's interior the sign is exact against the segment's own line
			local b = poly[bi % n + 1]
			local vx, vz = b[1] - poly[bi][1], b[2] - poly[bi][2]
			side = (x - poly[bi][1]) * (outSign * vz) + (z - poly[bi][2]) * (-outSign * vx)
		end
		return if side >= 0 then best else -best
	end

	-- distance past the floor of the nearest canyon (negative on its floor), +R far away
	local function canyonSigned(x: number, z: number): number
		local list = canyonCells[cellKey(math.floor(x / CELL), math.floor(z / CELL))]
		if not list then
			return R
		end
		local best = R
		for _, e in list do
			local c = canyons[e[1]]
			local a, b = c.pts[e[2]], c.pts[e[2] + 1]
			local d = TerrainLayers.segDist(a[1], a[2], b[1], b[2], x, z) - c.half
			if d < best then
				best = d
			end
		end
		return best
	end

	local wob = config.wobble
	local seed = config.seed
	local function calmAt(x: number, z: number): number
		local f = 1
		for _, c in calm do
			local dx, dz = x - c[1], z - c[2]
			if math.abs(dx) < c[3] and math.abs(dz) < c[3] then
				f = math.min(f, smoothstep(math.sqrt(dx * dx + dz * dz) / c[3]))
			end
		end
		return f
	end

	local function signed(x: number, z: number): number
		local s = outlineSigned(x, z)
		if math.abs(s) < R then
			s += wob.amp * (fbm(x, z, wob.scale, seed, 3) - 0.5) * 2 * calmAt(x, z)
		end
		return math.min(s, canyonSigned(x, z))
	end

	local foot, cliff, peaks = config.foot, config.cliff, config.peaks
	local function bandAt(x: number, z: number): number
		local band = foot.band
		for _, c in calm do
			local want = c[4]
			if want then
				local dx, dz = x - c[1], z - c[2]
				if math.abs(dx) < c[3] and math.abs(dz) < c[3] then
					local k = smoothstep(math.sqrt(dx * dx + dz * dz) / c[3])
					band = math.min(band, want + (foot.band - want) * k)
				end
			end
		end
		return band
	end
	local moods: { { number } } = config.moods or {}
	local function moodAt(x: number, z: number): (number, number)
		local mh, mw = 1, 1
		for _, m in moods do
			local dx, dz = x - m[1], z - m[2]
			if math.abs(dx) < m[3] and math.abs(dz) < m[3] then
				local k = 1 - smoothstep(math.sqrt(dx * dx + dz * dz) / m[3])
				mh += (m[4] - 1) * k
				mw += (m[5] - 1) * k
			end
		end
		return math.max(mh, 0.1), math.max(mw, 0.2)
	end
	local function liftAt(x: number, z: number, s: number): number
		if s <= -foot.band then
			return 0
		end
		if s < 0 then
			local band = bandAt(x, z)
			if s <= -band then
				return 0
			end
			return foot.h * smoothstep((s + band) / band)
		end
		local mh, mw = 1, 1
		if #moods > 0 then
			mh, mw = moodAt(x, z)
		end
		local top = foot.h + (cliff.h + cliff.vary * (fbm(x, z, 140, seed + 3, 2) - 0.5) * 2) * mh
		local width = cliff.width * mw
		if s < width then
			-- the cliff: a steep face with a few ledges (terraces from the noise)
			local t = s / width
			local ledge = 0.12 * (fbm(x, z, 24, seed + 4, 2) - 0.5)
			return foot.h + (top - foot.h) * smootherstep(math.clamp(t + ledge, 0, 1))
		end
		local over = s - width
		local ridge = 1 - math.abs(fbm(x, z, peaks.scale, seed + 5, 3) - 0.5) * 2 -- 1 on ridge lines
		local up = (math.min(peaks.max, over * peaks.rise) * (0.55 + 0.45 * ridge) + peaks.amp * (ridge - 0.5)) * mh
		local step = peaks.terrace
		if step and up > 0 then
			-- tiers: flat treads, short steep risers (a mesa escarpment)
			local f = up / step
			local base = math.floor(f)
			up = (base + smootherstep(math.clamp((f - base - 0.75) / 0.25, 0, 1))) * step
		end
		return top + up
	end

	local function lift(x: number, z: number): number
		return liftAt(x, z, signed(x, z))
	end

	local function inside(x: number, z: number, margin: number?): boolean
		return signed(x, z) < -(margin or 0)
	end

	local half = math.max(-landBounds.x1, landBounds.x2, -landBounds.z1, landBounds.z2)

	-- Contour polylines of `signed` at `level` (marching squares every `step` studs over the land bounds grown by the
	-- level), chained and simplified (Douglas-Peucker, 2 studs). Each polyline is a flat list x1, z1, x2, z2, ...
	local function contour(level: number, step: number?): { { number } }
		local st = step or 8
		local pad = math.max(level, 0) + 3 * st + wob.amp
		local ix0 = math.floor((landBounds.x1 - pad) / st)
		local iz0 = math.floor((landBounds.z1 - pad) / st)
		local ix1 = math.ceil((landBounds.x2 + pad) / st)
		local iz1 = math.ceil((landBounds.z2 + pad) / st)
		local vals: { [number]: number } = {}
		local NW = ix1 - ix0 + 2
		local function v(i: number, k: number): number
			local key = (k - iz0) * NW + (i - ix0)
			local val = vals[key]
			if val == nil then
				val = signed(i * st, k * st) - level
				vals[key] = val
			end
			return val :: number
		end
		-- edge points keyed by edge id; segments link edge ids
		local points: { [number]: { number } } = {}
		local links: { [number]: { number } } = {}
		local function edgePoint(i: number, k: number, horizontal: boolean): number
			local id = ((k - iz0) * NW + (i - ix0)) * 2 + (if horizontal then 0 else 1)
			if not points[id] then
				local a = v(i, k)
				local b = if horizontal then v(i + 1, k) else v(i, k + 1)
				local t = if a == b then 0.5 else math.clamp(a / (a - b), 0, 1)
				points[id] = if horizontal then { (i + t) * st, k * st } else { i * st, (k + t) * st }
			end
			return id
		end
		local function link(a: number, b: number)
			links[a] = links[a] or {}
			links[b] = links[b] or {}
			table.insert(links[a], b)
			table.insert(links[b], a)
		end
		for i = ix0, ix1 - 1 do
			for k = iz0, iz1 - 1 do
				local a, b, c, d = v(i, k), v(i + 1, k), v(i + 1, k + 1), v(i, k + 1)
				local case = (if a > 0 then 1 else 0)
					+ (if b > 0 then 2 else 0)
					+ (if c > 0 then 4 else 0)
					+ (if d > 0 then 8 else 0)
				if case == 0 or case == 15 then
					continue
				end
				local top = function()
					return edgePoint(i, k, true)
				end
				local right = function()
					return edgePoint(i + 1, k, false)
				end
				local bottom = function()
					return edgePoint(i, k + 1, true)
				end
				local left = function()
					return edgePoint(i, k, false)
				end
				if case == 1 or case == 14 then
					link(left(), top())
				elseif case == 2 or case == 13 then
					link(top(), right())
				elseif case == 3 or case == 12 then
					link(left(), right())
				elseif case == 4 or case == 11 then
					link(right(), bottom())
				elseif case == 6 or case == 9 then
					link(top(), bottom())
				elseif case == 7 or case == 8 then
					link(left(), bottom())
				elseif case == 5 then
					link(left(), top())
					link(right(), bottom())
				elseif case == 10 then
					link(top(), right())
					link(left(), bottom())
				end
			end
		end
		-- chain the links into polylines
		local used: { [number]: boolean } = {}
		local chains: { { number } } = {}
		local function walk(start: number): { number }
			local ids = { start }
			used[start] = true
			local cur = start
			while true do
				local nextId: number? = nil
				for _, nb in (links[cur] or {}) :: { number } do
					if not used[nb] then
						nextId = nb
						break
					end
				end
				if not nextId then
					break
				end
				used[nextId] = true
				table.insert(ids, nextId)
				cur = nextId
			end
			return ids
		end
		-- open chains first (ends with one link), then the closed loops
		local ordered: { number } = {}
		for id, nbs in links do
			if #nbs == 1 then
				table.insert(ordered, 1, id)
			else
				table.insert(ordered, id)
			end
		end
		for _, id in ordered do
			if not used[id] then
				local ids = walk(id)
				-- a closed loop: back to its start
				local last = ids[#ids]
				for _, nb in (links[last] or {}) :: { number } do
					if nb == id and #ids > 2 then
						table.insert(ids, id)
						break
					end
				end
				if #ids >= 2 then
					table.insert(chains, ids)
				end
			end
		end
		-- Douglas-Peucker on each chain
		local function simplify(pts: { { number } }, tol: number): { { number } }
			if #pts <= 2 then
				return pts
			end
			local keep = table.create(#pts, false)
			keep[1], keep[#pts] = true, true
			local stack = { { 1, #pts } }
			while #stack > 0 do
				local seg = table.remove(stack) :: { number }
				local a, b = pts[seg[1]], pts[seg[2]]
				local worst, wi = 0, 0
				for i = seg[1] + 1, seg[2] - 1 do
					local d = TerrainLayers.segDist(a[1], a[2], b[1], b[2], pts[i][1], pts[i][2])
					if d > worst then
						worst, wi = d, i
					end
				end
				if worst > tol then
					keep[wi] = true
					table.insert(stack, { seg[1], wi })
					table.insert(stack, { wi, seg[2] })
				end
			end
			local out = {}
			for i, p in pts do
				if keep[i] then
					table.insert(out, p)
				end
			end
			return out
		end
		local lines: { { number } } = {}
		for _, ids in chains do
			local pts = {}
			for _, id in ids do
				table.insert(pts, points[id])
			end
			local flat = {}
			for _, p in simplify(pts, 2) do
				table.insert(flat, math.floor(p[1] * 10 + 0.5) / 10)
				table.insert(flat, math.floor(p[2] * 10 + 0.5) / 10)
			end
			table.insert(lines, flat)
		end
		table.sort(lines, function(a, b)
			return #a > #b
		end)
		return lines
	end

	-- Invisible wall segments { ax, az, bx, bz } on the contour at `config.wall`, none longer than 48 studs.
	local function walls(step: number?): { { number } }
		local out: { { number } } = {}
		for _, line in contour(config.wall, step) do
			for i = 1, #line - 3, 2 do
				local ax, az, bx, bz = line[i], line[i + 1], line[i + 2], line[i + 3]
				local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
				local parts = math.max(1, math.ceil(len / 48))
				for p = 0, parts - 1 do
					local t0, t1 = p / parts, (p + 1) / parts
					table.insert(
						out,
						{ ax + (bx - ax) * t0, az + (bz - az) * t0, ax + (bx - ax) * t1, az + (bz - az) * t1 }
					)
				end
			end
		end
		return out
	end

	return {
		config = config,
		calm = calm,
		signed = signed,
		lift = lift,
		liftAt = liftAt,
		inside = inside,
		bounds = landBounds,
		half = half,
		contour = contour,
		walls = walls,
	}
end

return MapRim
