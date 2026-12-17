--!strict
-- Ground of a walked pass between two maps of the open world (S1 prototype, Data/WorldLayout; PLAN §3, §4): a
-- corridor along the way's polyline (Data/WorldWays, world studs) with a walkable floor, steep rock walls on both
-- sides and mountains behind them (shape: Data/Terrain/Passes). Pure, shared by:
--   * the neighbour maps' height functions, which take the pass over their own ground (`weight`, `height`): the
--     city's outside terrain (Logic/TownTerrain) and a region with a free edge (Logic/RegionTerrain, which also cuts
--     the pass's canyon through its rim: `canyon`, `calm`, drops its rim walls that the pass's own replace and puts
--     the pass's river into its water: `water`),
--   * the strip between the maps' terrains that only the pass writes (Logic/PassGap, World/PassWriter),
--   * the invisible walls on the gorge's rims (`walls`), the gap they need in a square's edge wall (`edgeGapAt`) and
--     the burnt bridge's timbers by a ford (`props`, World/PassWriter),
--   * the tests (tests/passterrain.spec, tests/regionpass.spec).
-- S2: a pass may join two regions (both ends canyons through their rims), climb in stairs, cross a shallow river and
-- change its look along the way (Data/Terrain/Passes `look`, `turn`, `stairs`, `river`, `ford`).
--
-- Along the way: the floor height is interpolated between the way points' `floor` values; the floor is `half` wide
-- each side (the way's half-width, wider in a hollow, narrower at a narrowing) and dishes up `dish` studs to its
-- edge; past it a cliff climbs `cliff.h` (+- vary) studs over `cliff.width` studs, then the mountains climb on.
-- Boulders stand on the floor. A point takes the way position `s` of its nearest point on the polyline, blended
-- over the segments within a few studs of the nearest so the inside of a bend has no crease.

local Passes = require("../Data/Terrain/Passes")
local TerrainLayers = require("./TerrainLayers")
local TunnelWay = require("./TunnelWay")
local WorldLayout = require("../Data/WorldLayout")
local WorldWays = require("../Data/WorldWays")

local PassTerrain = {}

local smoothstep = TerrainLayers.smoothstep
local smootherstep = TerrainLayers.smootherstep
local fbm = TerrainLayers.fbm
local segDist = TerrainLayers.segDist

PassTerrain.WALKABLE_SLOPE = math.tan(math.rad(35))
-- every material `material` paints (and the river's water: the strip's writer needs it too)
PassTerrain.MATERIALS = { "Ground", "Mud", "Rock", "LeafyGrass", "Slate", "Basalt", "Snow", "Water" }

-- Wolf Gorge's look (the default): grey rock, brown ground, grass over the walls
local DEFAULT_LOOK: Passes.Look =
	{ floor = "Ground", patch = "Mud", rock = "Rock", scree = "Ground", top = "LeafyGrass" }

local BLEND = 14 -- studs: segments this much farther than the nearest still lend their position (bends)

export type Shape = Passes.Pass
export type Way = WorldWays.Way

export type Boulder = { x: number, z: number, s: number, r: number, h: number }
-- a timber of the burnt bridge: from a to b ({ x, y, z } world studs), `w` studs thick, `kind` "post" | "beam"
export type Prop = { kind: string, a: { number }, b: { number }, w: number }

export type Pass = {
	id: string,
	way: Way,
	shape: Shape,
	line: TerrainLayers.Line,
	boulders: { Boulder },
	-- world box outside which the pass changes nothing (`weight` 0)
	box: { x1: number, z1: number, x2: number, z2: number },
	at: (pos: { number }) -> number,
	near: (x: number, z: number) -> (number, number),
	floorAt: (s: number) -> number,
	halfAt: (s: number) -> number,
	wallAt: (s: number) -> number,
	height: (x: number, z: number) -> number,
	weight: (x: number, z: number) -> number,
	material: (x: number, z: number, h: number, slope: number) -> string,
	-- the river's surface over ground `h` at (x, z), nil when dry (no river, or not on its bed)
	water: (x: number, z: number, h: number) -> number?,
	walls: () -> { { number } },
	edgeGap: (z: number) -> (number?, number?),
	edgeGapAt: (axis: string, value: number) -> (number?, number?),
	props: () -> { Prop },
	canyon: (mapId: string, offset: { x: number, z: number }) -> { half: number, pts: { { number } } }?,
	calm: (mapId: string, offset: { x: number, z: number }) -> { { number } },
	-- the canyon's points in world studs (land first), for keeping trees and rocks off it (Logic/DuskwoodGen)
	canyonWorld: (mapId: string) -> { { number } },
}

local function wayById(id: string): Way?
	for _, way in WorldWays do
		if way.id == id then
			return way
		end
	end
	return nil
end

function PassTerrain.new(way: Way, shape: Shape): Pass
	assert(#shape.floor == #way.pts, `PassTerrain {way.id}: one floor height per way point`)
	local line = TerrainLayers.line(way.pts)
	local pts = line.pts
	local along = line.along
	local n = #pts
	local seed = shape.seed
	local baseHalf = way.half
	local cliff = shape.cliff
	local mtn = shape.mountains

	local function at(pos: { number }): number
		local i = math.clamp(math.floor(pos[1]), 1, n - 1)
		return along[i] + (along[i + 1] - along[i]) * math.clamp(pos[2], 0, 1)
	end

	-- point and unit direction at `s`
	local function pointAt(s: number): (number, number, number, number)
		return TerrainLayers.pointAt(line, s)
	end

	local enter0, enter1 = at(shape.enter[1]), at(shape.enter[2])
	local leave0, leave1 = at(shape.leave[1]), at(shape.leave[2])

	local hollows: { { number } } = {}
	local maxHalf = baseHalf
	for _, h in shape.hollows do
		table.insert(hollows, { at(h.at), h.half, h.len })
		maxHalf = math.max(maxHalf, h.half)
	end
	local narrows: { { number } } = {}
	for _, h in shape.narrows do
		table.insert(narrows, { at(h.at), h.half, h.len })
	end

	local function linearFloor(s: number): number
		s = math.clamp(s, 0, line.length)
		for i = 1, n - 1 do
			if s <= along[i + 1] or i == n - 1 then
				local seg = along[i + 1] - along[i]
				local t = if seg > 0 then (s - along[i]) / seg else 0
				return shape.floor[i] + (shape.floor[i + 1] - shape.floor[i]) * math.clamp(t, 0, 1)
			end
		end
		return shape.floor[n]
	end

	-- S2: stairs { s0, s1, f0, stair height (signed), count, riser }: the floor's height between s0 and s1 in whole
	-- stairs from f0, each a tread and then a riser over the last `riser` of its length
	local stairs: { { number } } = {}
	if shape.stairs then
		for _, st in shape.stairs do
			local s0, s1 = at(st.from), at(st.to)
			local f0, f1 = linearFloor(s0), linearFloor(s1)
			local count = math.max(1, math.floor(math.abs(f1 - f0) / st.step + 0.5))
			table.insert(stairs, { s0, s1, f0, (f1 - f0) / count, count, st.riser })
		end
	end

	local function floorAt(s: number): number
		local f = linearFloor(s)
		for _, st in stairs do
			if s > st[1] and s < st[2] and st[4] ~= 0 then
				local u = math.clamp((f - st[3]) / st[4], 0, st[5])
				local base = math.floor(u)
				local rise = smootherstep((u - base - (1 - st[6])) / st[6])
				return st[3] + st[4] * (base + rise)
			end
		end
		return f
	end

	local function halfAt(s: number): number
		local half = baseHalf
		for _, h in hollows do
			local k = 1 - smoothstep(math.abs(s - h[1]) / h[3])
			if k > 0 then
				half = math.max(half, baseHalf + (h[2] - baseHalf) * k)
			end
		end
		for _, h in narrows do
			local k = 1 - smoothstep(math.abs(s - h[1]) / h[3])
			if k > 0 then
				half = math.min(half, baseHalf - (baseHalf - h[2]) * k)
			end
		end
		return half
	end

	local function wallAt(s: number): number
		return cliff.h + cliff.vary * (fbm(s, 31.7, cliff.scale, seed + 1, 2) - 0.5) * 2
	end

	local boulders: { Boulder } = {}
	for _, b in shape.boulders do
		local s = at(b.at)
		local x, z, dx, dz = pointAt(s)
		-- right of the direction of travel in the x-z plane (z south): (-dz, dx)
		table.insert(boulders, { x = x - dz * b.off, z = z + dx * b.off, s = s, r = b.r, h = b.h })
	end

	-- S2: the river across the floor: its line, its surface (the floor where it crosses the way, less `below`)
	local river = shape.river
	local riverLine: TerrainLayers.Line? = nil
	local riverLevel = -math.huge
	local riverCross = 0 -- way position of the crossing
	if river then
		local rl = TerrainLayers.line(river.pts)
		riverLine = rl
		local best = math.huge
		for k = 0, 40 do
			local x, z = TerrainLayers.pointAt(rl, rl.length * k / 40)
			local d, s = TerrainLayers.nearest(line, x, z)
			if d < best then
				best, riverCross = d, s
			end
		end
		riverLevel = floorAt(riverCross) - river.below
	end
	-- distance from the river's line (math.huge without one)
	local function riverDist(x: number, z: number): number
		if not riverLine then
			return math.huge
		end
		return (TerrainLayers.nearest(riverLine, x, z))
	end

	local reach = maxHalf + cliff.width + shape.reach.core + shape.reach.fade + 2
	local box = { x1 = math.huge, z1 = math.huge, x2 = -math.huge, z2 = -math.huge }
	for _, p in pts do
		box.x1, box.z1 = math.min(box.x1, p[1] - reach), math.min(box.z1, p[2] - reach)
		box.x2, box.z2 = math.max(box.x2, p[1] + reach), math.max(box.z2, p[2] + reach)
	end

	-- distance to the polyline and the (blended) way position there
	local ds: { number } = table.create(n - 1, 0) -- scratch of `near` (no yield inside, so one pair serves all calls)
	local ss: { number } = table.create(n - 1, 0)
	local function near(x: number, z: number): (number, number)
		local dmin, smin = math.huge, 0
		for i = 1, n - 1 do
			local a, b = pts[i], pts[i + 1]
			local d, t = segDist(a[1], a[2], b[1], b[2], x, z)
			ds[i] = d
			ss[i] = along[i] + (along[i + 1] - along[i]) * t
			if d < dmin then
				dmin, smin = d, ss[i]
			end
		end
		local wsum, ssum = 0, 0
		for i = 1, n - 1 do
			local over = ds[i] - dmin
			if over < BLEND then
				local w = (1 - over / BLEND) ^ 2
				wsum += w
				ssum += w * ss[i]
			end
		end
		return dmin, if wsum > 0 then ssum / wsum else smin
	end

	local function inBox(x: number, z: number): boolean
		return x >= box.x1 and x <= box.x2 and z >= box.z1 and z <= box.z2
	end

	local function boulderAt(x: number, z: number): number
		local top = -math.huge
		for _, b in boulders do
			local dx, dz = x - b.x, z - b.z
			local d2 = dx * dx + dz * dz
			if d2 < b.r * b.r then
				local k = math.sqrt(1 - d2 / (b.r * b.r))
				local lump = 0.85 + 0.3 * fbm(x, z, 7, seed + 9, 2)
				top = math.max(top, floorAt(b.s) + b.h * k * lump)
			end
		end
		return top
	end

	local function height(x: number, z: number): number
		local d, s = near(x, z)
		local fy = floorAt(s)
		local hw = halfAt(s)
		local h
		if d <= hw then
			local r = d / hw
			h = fy + shape.dish * r * r + 0.6 * (fbm(x, z, 12, seed + 2, 2) - 0.5)
		else
			local e = d - hw
			local ledge = 0.14 * (fbm(x, z, 10, seed + 3, 2) - 0.5)
			local c = smootherstep(math.clamp(e / cliff.width + ledge, 0, 1))
			-- the floor's noise fades into the cliff foot (no step at the floor's edge)
			local foot = 0.6 * (fbm(x, z, 12, seed + 2, 2) - 0.5) * (1 - smoothstep(e / 4))
			h = fy + shape.dish + foot + wallAt(s) * c
			if e > cliff.width then
				local over = e - cliff.width
				local ridge = 1 - math.abs(fbm(x, z, mtn.scale, seed + 4, 3) - 0.5) * 2
				h += math.min(mtn.max, over * mtn.rise) * (0.55 + 0.45 * ridge) + mtn.amp * (ridge - 0.5) * smoothstep(
					over / 24
				)
			end
		end
		if river then
			-- the channel: a smooth bed under the surface, steep banks up to the ground (a narrow cleft where it runs
			-- out of and into the rock)
			local rd = riverDist(x, z)
			if rd < river.half + 40 then
				h = math.min(h, riverLevel + math.max(0, rd - river.half) * 2.5)
				if rd < river.half then
					h = math.min(h, riverLevel - river.depth * (1 - smoothstep(rd / river.half)))
				end
			end
		end
		if #boulders > 0 then
			h = math.max(h, boulderAt(x, z))
		end
		return h
	end

	local function water(x: number, z: number, h: number): number?
		if not river or h >= riverLevel then
			return nil
		end
		return if riverDist(x, z) < river.half + 1 then riverLevel else nil
	end

	local function weight(x: number, z: number): number
		if not inBox(x, z) then
			return 0
		end
		local d, s = near(x, z)
		local a = smoothstep((s - enter0) / math.max(enter1 - enter0, 1))
			* (1 - smoothstep((s - leave0) / math.max(leave1 - leave0, 1)))
		if a <= 0 then
			return 0
		end
		local core = halfAt(s) + cliff.width + shape.reach.core
		if d <= core then
			return a
		end
		return a * (1 - smoothstep((d - core) / shape.reach.fade))
	end

	local STEEP = 0.9 -- about 42 degrees: bare rock
	local look = shape.look or DEFAULT_LOOK
	local turn = shape.turn
	-- the look at way position s: the second one dithered in between the turn's fractions of the length
	local function lookAt(x: number, z: number, s: number): Passes.Look
		if not turn then
			return look
		end
		local k = smoothstep((s / line.length - turn.from) / math.max(turn.to - turn.from, 1e-3))
		if k <= 0 then
			return look
		elseif k >= 1 then
			return turn.look
		end
		return if fbm(x, z, 9, seed + 6, 2) < k then turn.look else look
	end
	local function material(x: number, z: number, h: number, slope: number): string
		local d, s = near(x, z)
		local L = lookAt(x, z, s)
		for _, b in boulders do
			if (x - b.x) ^ 2 + (z - b.z) ^ 2 < (b.r * 0.95) ^ 2 and h > floorAt(b.s) + 1 then
				return L.rock
			end
		end
		if river and h < riverLevel + 0.3 and riverDist(x, z) < river.half + 1.5 then
			return "Mud" -- the river's bed
		end
		local noise = fbm(x, z, 18, seed + 5, 2)
		if d <= halfAt(s) + 1.5 then
			return if noise > 0.7 then L.patch else L.floor
		end
		if slope > STEEP then
			return L.rock
		end
		if slope > 0.5 then
			return if noise > 0.42 then L.rock else L.scree
		end
		return if noise > 0.6 then L.scree else L.top
	end

	-- Invisible wall segments { ax, az, bx, bz, bottom } (world studs; `bottom` = the floor's y minus 10 there), `gap`
	-- studs past the floor's edge on both sides, from walls.from to walls.to. Directions are smoothed over +-24 studs
	-- so the walls round the bends; a piece that would come closer to the floor than half the gap is left out.
	local wallCache: { { number } }? = nil
	local function walls(): { { number } }
		if wallCache then
			return wallCache
		end
		local out: { { number } } = {}
		local s0, s1 = at(shape.walls.from), at(shape.walls.to)
		local gap = shape.walls.gap
		local STEP = 8
		local count = math.max(1, math.ceil((s1 - s0) / STEP))
		local function ok(x: number, z: number): boolean
			local d, s = near(x, z)
			return d >= halfAt(s) + gap * 0.5
		end
		for _, side in { -1, 1 } do
			local prev: { number }? = nil
			for k = 0, count do
				local s = s0 + (s1 - s0) * k / count
				local x, z = pointAt(s)
				local ax, az = pointAt(s - 24)
				local bx, bz = pointAt(s + 24)
				local dx, dz = bx - ax, bz - az
				local len = math.max(1e-6, math.sqrt(dx * dx + dz * dz))
				dx, dz = dx / len, dz / len
				local off = (halfAt(s) + gap) * side
				local p = { x - dz * off, z + dx * off, floorAt(s) - 10 }
				if prev then
					local mx, mz = (prev[1] + p[1]) / 2, (prev[2] + p[2]) / 2
					if ok(prev[1], prev[2]) and ok(p[1], p[2]) and ok(mx, mz) then
						table.insert(out, { prev[1], prev[2], p[1], p[2], math.min(prev[3], p[3]) })
					end
				end
				prev = p
			end
		end
		wallCache = out
		return out
	end

	-- The range between the two walls where they cross the line `axis` = `value` (axis "z": a square's north or south
	-- edge, the range along x; axis "x": an east or west edge, the range along z), or nil.
	local function edgeGapAt(axis: string, value: number): (number?, number?)
		local lo, hi = math.huge, -math.huge
		local across = if axis == "z" then 2 else 1 -- the coordinate the line fixes
		local along_ = if axis == "z" then 1 else 2
		for _, w in walls() do
			local a, b = w[across], w[across + 2]
			if (a - value) * (b - value) <= 0 and a ~= b then
				local t = (value - a) / (b - a)
				local c = w[along_] + (w[along_ + 2] - w[along_]) * t
				lo, hi = math.min(lo, c), math.max(hi, c)
			end
		end
		if lo > hi then
			return nil, nil
		end
		return lo, hi
	end

	-- The x range between the walls where they cross the line z = `zEdge` (the city's square edge), or nil.
	local function edgeGap(zEdge: number): (number?, number?)
		return edgeGapAt("z", zEdge)
	end

	local function canyonWorld(mapId: string): { { number } }
		local cfg = shape.canyons[mapId]
		local out: { { number } } = {}
		if not cfg then
			return out
		end
		local dir = if cfg.out >= cfg.land then 1 else -1
		for i = cfg.land, cfg.out, dir do
			table.insert(out, { pts[i][1], pts[i][2] })
		end
		return out
	end

	-- The burnt bridge beside the ford: two rows of charred posts on both banks and one in the water, a beam fallen
	-- from the near bank into the river, a beam still lying over the far bank's posts.
	local propCache: { Prop }? = nil
	local function props(): { Prop }
		if propCache then
			return propCache
		end
		local out: { Prop } = {}
		local ford = shape.ford
		if ford and river then
			local cx, cz, dx, dz = pointAt(riverCross)
			local rx, rz = -dz, dx -- right of the direction of travel
			local bank = river.half + 2
			local function spot(t: number, side: number): (number, number)
				local lat = ford.off + side * ford.width / 2
				return cx + rx * lat + dx * t, cz + rz * lat + dz * t
			end
			local floorY = floorAt(riverCross) + shape.dish
			-- { t along the way, side, height over the floor }
			for _, post in { { -bank, -1, 4.5 }, { -bank, 1, 2.5 }, { bank, -1, 3.5 }, { bank, 1, 5 }, { 1.5, 1, 1.8 } } do
				local x, z = spot(post[1], post[2])
				local foot = math.min(height(x, z), floorY) - 1.5
				-- a slight lean away from the river, the char eats the tops unevenly
				local lean = if post[1] < 0 then -0.6 else 0.6
				table.insert(out, {
					kind = "post",
					a = { x, foot, z },
					b = { x + dx * lean, floorY + post[3], z + dz * lean },
					w = 1.6,
				})
			end
			local ax, az = spot(-bank - 5, 0)
			local bx, bz = spot(-river.half * 0.3, 0.2)
			table.insert(out, {
				kind = "beam",
				a = { ax, floorY + 0.6, az },
				b = { bx, riverLevel - 0.6, bz },
				w = 1.4,
			})
			local ex, ez = spot(bank, -1)
			local fx, fz = spot(bank, 1)
			table.insert(out, {
				kind = "beam",
				a = { ex - rx * 1.5, floorY + 3.2, ez - rz * 1.5 },
				b = { fx + rx * 1.5, floorY + 4.4, fz + rz * 1.5 },
				w = 1.2,
			})
		end
		propCache = out
		return out
	end

	local function canyon(mapId: string, offset: { x: number, z: number }): { half: number, pts: { { number } } }?
		local cfg = shape.canyons[mapId]
		if not cfg then
			return nil
		end
		local local_: { { number } } = {}
		for _, p in canyonWorld(mapId) do
			table.insert(local_, { p[1] - offset.x, p[2] - offset.z })
		end
		return { half = cfg.half, pts = local_ }
	end

	-- calm spots of the region's rim along its canyon (Logic/MapRim: no edge noise, no scree there)
	local function calm(mapId: string, offset: { x: number, z: number }): { { number } }
		local out: { { number } } = {}
		local c = canyon(mapId, offset)
		if c then
			for _, p in c.pts do
				table.insert(out, { p[1], p[2], 60 })
			end
		end
		return out
	end

	return {
		id = way.id,
		way = way,
		shape = shape,
		line = line,
		boulders = boulders,
		box = box,
		at = at,
		near = near,
		floorAt = floorAt,
		halfAt = halfAt,
		wallAt = wallAt,
		height = height,
		weight = weight,
		material = material,
		water = water,
		walls = walls,
		edgeGap = edgeGap,
		edgeGapAt = edgeGapAt,
		props = props,
		canyon = canyon,
		calm = calm,
		canyonWorld = canyonWorld,
	}
end

local cache: { [string]: Pass } = {}

-- The pass of a way (nil for a way without a shape in Data/Terrain/Passes), built once.
function PassTerrain.get(id: string): Pass?
	local cached = cache[id]
	if cached then
		return cached
	end
	local shape = Passes[id]
	local way = wayById(id)
	if not shape or not way then
		return nil
	end
	local pass = PassTerrain.new(way, shape)
	cache[id] = pass
	return pass
end

-- The passes that touch a map under the given layout (on = prototype; default: the place's switch): empty when the
-- map is not part of the open world.
function PassTerrain.forMap(mapId: string, on: boolean?): { Pass }
	local out: { Pass } = {}
	if not WorldLayout.isOpen(mapId, on) then
		return out
	end
	for _, way in WorldWays do
		if way.from == mapId or way.to == mapId then
			local pass = PassTerrain.get(way.id)
			if pass then
				table.insert(out, pass)
			end
		end
	end
	return out
end

-- Whether (x, z) lies in the box of any of the passes (outside every box they change nothing).
function PassTerrain.touches(passes: { Pass }, x: number, z: number): boolean
	for _, pass in passes do
		local b = pass.box
		if x >= b.x1 and x <= b.x2 and z >= b.z1 and z <= b.z2 then
			return true
		end
	end
	return false
end

-- Whether (x, z) lies on a pass's floor or its rock walls (`margin` studs more) where the pass is laid over a map:
-- the neighbour map's generators keep their trees and props off it.
function PassTerrain.onCorridor(passes: { Pass }, x: number, z: number, margin: number): boolean
	for _, pass in passes do
		if pass.weight(x, z) > 0.05 then
			local d, s = pass.near(x, z)
			if d < pass.halfAt(s) + pass.shape.cliff.width + margin then
				return true
			end
		end
	end
	return false
end

-- The neighbour's ground `h` at world (x, z) with the passes over it (and the largest pass weight there).
function PassTerrain.overlay(passes: { Pass }, x: number, z: number, h: number, mask: number?): (number, number)
	local best = 0
	for _, pass in passes do
		local w = pass.weight(x, z) * (mask or 1)
		if w > 0 then
			h = h + (pass.height(x, z) - h) * w
			best = math.max(best, w)
		end
	end
	return h, best
end

-- The material of the pass that weighs most at (x, z), when it weighs more than half; else nil.
function PassTerrain.materialOver(
	passes: { Pass },
	x: number,
	z: number,
	h: number,
	slope: number,
	mask: number?
): string?
	local best, pick = 0.5, nil :: Pass?
	for _, pass in passes do
		local w = pass.weight(x, z) * (mask or 1)
		if w > best then
			best, pick = w, pass
		end
	end
	return if pick then pick.material(x, z, h, slope) else nil
end

-- Clearings { x, z, r } (map-relative) along every pass of a map over the map's square (its way from the road, its
-- canyon and on through the rim to the square's margin): the generators keep trees, rocks and props off them
-- (Logic/DuskwoodGen, AshenGen, FrostpeakGen). Empty when the map is not part of the open world.
function PassTerrain.clearings(mapId: string, on: boolean?): { { number } }
	local out: { { number } } = {}
	local offset = WorldLayout.offset(mapId, if on == nil then WorldLayout.proto else on)
	if not offset then
		return out
	end
	local reach = 1072 -- the largest square's half (the Meadows' 1008) and a writer's margin (no Data/Maps: it needs us)
	for _, pass in PassTerrain.forMap(mapId, on) do
		-- the canyon from its land end (S1: the floor of the canyon through the rim)
		local pts = pass.canyonWorld(mapId)
		for i = 1, #pts - 1 do
			local a, b = pts[i], pts[i + 1]
			local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
			local steps = math.max(1, math.ceil(len / 12))
			for k = 0, steps do
				local wx, wz = a[1] + (b[1] - a[1]) * k / steps, a[2] + (b[2] - a[2]) * k / steps
				local _, s = pass.near(wx, wz)
				table.insert(out, { wx - offset.x, wz - offset.z, pass.halfAt(s) + 8 })
			end
		end
		-- S2: and the whole way over the map's square: from the road through the forest to the canyon's mouth (the
		-- pass's floor starts there), on through the rim to the margin
		local s = 0
		while s <= pass.line.length do
			local x, z = TerrainLayers.pointAt(pass.line, s)
			local lx, lz = x - offset.x, z - offset.z
			if math.abs(lx) <= reach and math.abs(lz) <= reach then
				table.insert(out, { lx, lz, pass.halfAt(s) + 8 })
			end
			s += 12
		end
	end
	-- S5: and the beaten paths to the tunnels' mouths and their fronts (Logic/TunnelWay)
	for _, c in TunnelWay.clearings(mapId, on) do
		table.insert(out, c)
	end
	return out
end

-- S2: the river's surface of the pass that weighs most at (x, z), when it weighs more than half; else nil.
function PassTerrain.waterOver(passes: { Pass }, x: number, z: number, h: number, mask: number?): number?
	local best, pick = 0.5, nil :: Pass?
	for _, pass in passes do
		if pass.shape.river then
			local w = pass.weight(x, z) * (mask or 1)
			if w > best then
				best, pick = w, pass
			end
		end
	end
	return if pick then pick.water(x, z, h) else nil
end

return PassTerrain
