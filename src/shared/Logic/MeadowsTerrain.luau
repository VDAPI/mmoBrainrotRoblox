--!strict
--!native
--!optimize 2
-- Ground of the Whispering Meadows (S26): one pure height function shared by the terrain writer (server), the
-- layout (buildings, trees, props), the monster groups (Logic/AreaSpawns), the client decorations and the tests.
-- Shape data: Data/Terrain/meadows; roads, lakes, streams and sites: Data/Areas/meadows.
--
-- Layers, in order (see Data/Terrain/meadows): rolling ground, hills, the eastern highland, Bear Ravine, the Old
-- Quarry, the marsh, flats, roads (each road follows a smoothed, grade-limited profile of the ground under it),
-- ramps, lakes and streams. Every stream's water surface falls monotonically from its source to its mouth and
-- stays at least a stud under the banks, so water never stands above the ground beside it.
--
-- Queries along polylines (roads, streams) go through a 64-stud grid of candidate segments, so a column costs
-- the same anywhere on the map.

local AreaTypes = require("../Data/Areas/Types")
local Areas = require("../Data/Areas/meadows")
local CityGround = require("./CityGround")
local MapRim = require("./MapRim")
local Portals = require("../Data/Portals")
local Shape = require("../Data/Terrain/meadows")
local TerrainLayers = require("./TerrainLayers")
local TunnelCover = require("./TunnelCover")

local MeadowsTerrain = {}

local smoothstep = TerrainLayers.smoothstep
local smootherstep = TerrainLayers.smootherstep
local lerp = TerrainLayers.lerp
local fbm = TerrainLayers.fbm
local softRect = TerrainLayers.softRect

local SEED = Shape.seed
local LAKE = Shape.lakeLevel
local ROAD_SHOULDER = 11 -- studs beside a road over which the ground blends back to its own height
local ROAD_GRADE = 0.11 -- max rise per stud of a road profile
local RAMP_SHOULDER = 6
local STEP = 4 -- sampling step of the road and stream profiles
-- Streams run in a gentle valley: outside the channel the ground may rise at most VALLEY per stud of distance from
-- the water's edge (about 10 degrees), up to VALLEY_REACH studs away; roads keep their embankment across it.
local VALLEY = 0.17
local VALLEY_REACH = 50
local VALLEY_FADE = 20
local CELL = 64

MeadowsTerrain.VOXEL = TerrainLayers.VOXEL
MeadowsTerrain.LAKE_LEVEL = LAKE
-- 2026-12-08: the land ends at a free outline (Logic/MapRim, Data/Terrain/meadows `rim`), no longer a square
local Rim = MapRim.new(Shape.rim :: any)
MeadowsTerrain.rim = Rim
-- the edge's calm spots { x, z, r, foot? } (portal ends, cave mouths): scenery keeps off them
MeadowsTerrain.rimCalm = (Shape.rim.calm or {}) :: { { number } }
-- half side of the square holding the land (open world S1: the west canyon runs on past the edge into the city's
-- square, Data/Terrain/meadows `halfCap` keeps the square at the map's size)
MeadowsTerrain.HALF = math.ceil(math.min(Rim.half, Shape.halfCap or math.huge) / 16) * 16
-- open world S1: the canyon's new floor up to the seam, { x, z, r } kept clear of scenery (empty when off)
MeadowsTerrain.seamClear = Shape.clear :: { { number } }
MeadowsTerrain.MATERIALS = {
	"Grass",
	"LeafyGrass",
	"Ground",
	"Mud",
	"Rock",
	"Slate",
	"Sand",
	"Salt",
	"Limestone",
	"Basalt",
	"Snow", -- the frosted wolf's patch (Data/Terrain/meadows `patches`)
	"Water",
	"Air",
}
-- Audit 2026-10-21: the decoration-free strip beside the roads (TerrainLayers.clearPaths). LeafyGrass is the
-- Meadows' own darker forest floor and patches, so the strip is a material nothing else here uses, tinted like the
-- Grass on this map (Data/MapLooks meadows `terrainColors`): no dark stripes along the roads.
MeadowsTerrain.VERGE = "Limestone"
-- W31: the portals, gates and cave mouths of the Meadows, kept free of decoration grass (TerrainLayers.clearPortals)
local PORTAL_SPOTS: { { number } } = {}
for _, p in Portals.onMap("meadows") do
	table.insert(PORTAL_SPOTS, { p.x, p.z })
end

-- Spatial index of polyline segments ---------------------------------------------------------------------------

type Seg = { line: number, seg: number, ax: number, az: number, bx: number, bz: number }
type Grid = { [number]: { Seg } }

local function key(cx: number, cz: number): number
	return (cx + 512) * 1024 + (cz + 512)
end

-- Every segment of every line goes into the cells its bounding box (grown by `reach(line)`) touches.
local function index(lines: { TerrainLayers.Line }, reach: (line: number) -> number): Grid
	local grid: Grid = {}
	for li, line in lines do
		local r = reach(li)
		local pts = line.pts
		for si = 1, #pts - 1 do
			local a, b = pts[si], pts[si + 1]
			local seg: Seg = { line = li, seg = si, ax = a[1], az = a[2], bx = b[1], bz = b[2] }
			local x1 = math.floor((math.min(a[1], b[1]) - r) / CELL)
			local x2 = math.floor((math.max(a[1], b[1]) + r) / CELL)
			local z1 = math.floor((math.min(a[2], b[2]) - r) / CELL)
			local z2 = math.floor((math.max(a[2], b[2]) + r) / CELL)
			for cx = x1, x2 do
				for cz = z1, z2 do
					local k = key(cx, cz)
					local list = grid[k]
					if not list then
						list = {}
						grid[k] = list
					end
					table.insert(list, seg)
				end
			end
		end
	end
	return grid
end

-- Nearest indexed segment: distance, line, segment index, parameter (math.huge when no candidate is near).
local function nearestIn(grid: Grid, x: number, z: number): (number, number, number, number)
	local list = grid[key(math.floor(x / CELL), math.floor(z / CELL))]
	local best, bl, bs, bt = math.huge, 0, 0, 0
	if list then
		for _, s in list do
			-- `segDist`, written out
			local ax, az = s.ax, s.az
			local vx, vz = s.bx - ax, s.bz - az
			local len2 = vx * vx + vz * vz
			local t = 0
			if len2 > 0 then
				t = math.clamp(((x - ax) * vx + (z - az) * vz) / len2, 0, 1)
			end
			local dx, dz = x - (ax + vx * t), z - (az + vz * t)
			local d = math.sqrt(dx * dx + dz * dz)
			if d < best then
				best, bl, bs, bt = d, s.line, s.seg, t
			end
		end
	end
	return best, bl, bs, bt
end

-- Arc length at segment `si`, parameter `t` of a line.
local function arcAt(line: TerrainLayers.Line, si: number, t: number): number
	return line.along[si] + (line.along[si + 1] - line.along[si]) * t
end

-- Value of a profile sampled every STEP studs at arc length s.
local function profileAt(profile: { number }, s: number): number
	local f = s / STEP + 1
	local i = math.clamp(math.floor(f), 1, #profile)
	local j = math.min(i + 1, #profile)
	return lerp(profile[i], profile[j], math.clamp(f - i, 0, 1))
end

-- Data --------------------------------------------------------------------------------------------------------

local ROADS = Areas.roads
local roadLines: { TerrainLayers.Line } = {}
for _, road in ROADS do
	table.insert(roadLines, TerrainLayers.line(TerrainLayers.pairs(road.points)))
end
local roadGrid = index(roadLines, function(li: number): number
	return ROADS[li].width / 2 + ROAD_SHOULDER + 2
end)

local STREAMS: { AreaTypes.Stream } = Areas.streams or {}
local streamLines: { TerrainLayers.Line } = {}
local streamMaxReach = 0
for _, stream in STREAMS do
	table.insert(streamLines, TerrainLayers.line(TerrainLayers.pairs(stream.points)))
	local widest = 0
	for _, w in stream.widths do
		widest = math.max(widest, w)
	end
	streamMaxReach = math.max(streamMaxReach, widest / 2 + stream.bank)
end
local streamGrid = index(streamLines, function(li: number): number
	local widest = 0
	for _, w in STREAMS[li].widths do
		widest = math.max(widest, w)
	end
	return widest / 2 + math.max(STREAMS[li].bank, VALLEY_REACH) + 2
end)

local RAVINE = Shape.ravine
local ravinePts: { { number } } = {}
local ravineReach = 0
for _, p in RAVINE.pts do
	table.insert(ravinePts, { p.x, p.z })
	ravineReach = math.max(ravineReach, p.half + RAVINE.wall + 6)
end
local ravineLine = TerrainLayers.line(ravinePts)
local ravineBox = {
	ravineLine.box[1] - ravineReach,
	ravineLine.box[2] - ravineReach,
	ravineLine.box[3] + ravineReach,
	ravineLine.box[4] + ravineReach,
}

local LAKES = Areas.lakes
local lakeBoxes: { { number } } = {}
for _, lake in LAKES do
	local r = lake.r + Shape.lakeShore + 10
	table.insert(lakeBoxes, { lake.x - r, lake.z - r, lake.x + r, lake.z + r })
end

-- 2026-12-24: the shapes whose reach touches a CELL x CELL square, in the data's order, listed when its first column
-- asks (as in Logic/RegionTerrain); each layer still tests the point itself, so the ground is the same to the last bit.
type Cell = {
	cx: number,
	cz: number,
	zones: { any },
	hills: { any },
	flats: { number },
	patches: { any },
	roads: { Seg }?,
}
local function pick(list: { any }, asIndex: boolean, cx: number, cz: number, boxOf: (any) -> { number }): { any }
	local x1, z1 = cx * CELL - 0.01, cz * CELL - 0.01
	local x2, z2 = x1 + CELL + 0.02, z1 + CELL + 0.02
	local out = {}
	for i, item in list do
		local b = boxOf(item)
		if b[1] <= x2 and b[3] >= x1 and b[2] <= z2 and b[4] >= z1 then
			table.insert(out, if asIndex then i else item)
		end
	end
	return out
end
local cells: { [number]: Cell } = {}
local lastCell: Cell? = nil
local function cellAt(x: number, z: number): Cell
	local cx, cz = math.floor(x / CELL), math.floor(z / CELL)
	local was = lastCell
	if was and was.cx == cx and was.cz == cz then
		return was
	end
	local k = key(cx, cz)
	local cell = cells[k]
	if not cell or cell.cx ~= cx or cell.cz ~= cz then
		cell = {
			cx = cx,
			cz = cz,
			zones = pick(Shape.zones :: any, false, cx, cz, function(zone: any): { number }
				local r, by = zone.rect, zone.blend
				return { r[1] - by, r[2] - by, r[3] + by, r[4] + by }
			end),
			hills = pick(Shape.hills :: any, false, cx, cz, function(hill: any): { number }
				local r = math.max(hill.rx, hill.rz)
				return { hill.x - r, hill.z - r, hill.x + r, hill.z + r }
			end),
			flats = pick(Shape.flats :: any, true, cx, cz, function(flat: any): { number }
				local r = flat.r + flat.blend
				return { flat.x - r, flat.z - r, flat.x + r, flat.z + r }
			end),
			patches = pick(Shape.patches :: any, false, cx, cz, function(patch: any): { number }
				local r = patch.r + 2 -- the edge wanders by 2 studs (materialAt)
				local ax, az, bx, bz = patch.x, patch.z, patch.x2 or patch.x, patch.z2 or patch.z
				return { math.min(ax, bx) - r, math.min(az, bz) - r, math.max(ax, bx) + r, math.max(az, bz) + r }
			end),
			roads = roadGrid[k],
		}
		cells[k] = cell :: Cell
	end
	lastCell = cell
	return cell :: Cell
end

-- Layers ------------------------------------------------------------------------------------------------------

local function baseHeight(x: number, z: number): number
	local amp = Shape.detail.amp
	for _, zone in cellAt(x, z).zones do
		local w = softRect(zone.rect, zone.blend, x, z)
		if w > 0 then
			amp = lerp(amp, zone.amp, w)
		end
	end
	return Shape.swell.amp * fbm(x, z, Shape.swell.scale, SEED, 2)
		+ amp * fbm(x, z, Shape.detail.scale, SEED + 1, 3)
		+ Shape.fine.amp * fbm(x, z, Shape.fine.scale, SEED + 2, 2)
end

local function hills(x: number, z: number): number
	local add = 0
	for _, hill in cellAt(x, z).hills do
		local reach = math.max(hill.rx, hill.rz)
		if math.abs(x - hill.x) < reach and math.abs(z - hill.z) < reach then
			local d = TerrainLayers.ellipse(hill.x, hill.z, hill.rx, hill.rz, hill.rot, x, z)
			if d < 1 then
				add += hill.h * smoothstep((1 - d) / (1 - hill.flat))
			end
		end
	end
	return add
end

-- Bear Ravine: distance to the centre line, local floor half-width and height (nil far away).
local function ravineAt(x: number, z: number): (number?, number, number)
	if x < ravineBox[1] or x > ravineBox[3] or z < ravineBox[2] or z > ravineBox[4] then
		return nil, 0, 0
	end
	local d, _, si, t = TerrainLayers.nearest(ravineLine, x, z)
	local a, b = RAVINE.pts[si], RAVINE.pts[si + 1]
	local half = lerp(a.half, b.half, t) + 6 * (fbm(x, z, 26, SEED + 5, 2) - 0.5)
	return d, half, lerp(a.floor, b.floor, t)
end

-- 2026-12-25: the dells (Data/Terrain/meadows `gullies`): how far a point is lowered by them.
type GullyLine = { line: TerrainLayers.Line, halves: { number }, depths: { number }, wall: number, box: { number } }
local gullies: { GullyLine } = {}
for _, g in Shape.gullies do
	local pts: { { number } }, halves: { number }, depths: { number } = {}, {}, {}
	local reach = 0
	for _, p in g.pts do
		table.insert(pts, { p.x, p.z })
		table.insert(halves, p.half)
		table.insert(depths, p.depth)
		reach = math.max(reach, p.half + g.wall + 6)
	end
	local line = TerrainLayers.line(pts)
	local b = line.box
	table.insert(gullies, {
		line = line,
		halves = halves,
		depths = depths,
		wall = g.wall,
		box = { b[1] - reach, b[2] - reach, b[3] + reach, b[4] + reach },
	})
end
local function gullyCut(x: number, z: number): number
	local cut = 0
	for _, g in gullies do
		local b = g.box
		if x >= b[1] and x <= b[3] and z >= b[2] and z <= b[4] then
			local d, _, si, t = TerrainLayers.nearest(g.line, x, z)
			local half = TerrainLayers.atSegment(g.halves, si, t) + 6 * (fbm(x, z, 26, SEED + 51, 2) - 0.5)
			local depth = TerrainLayers.atSegment(g.depths, si, t)
			cut = math.max(cut, depth * (1 - smootherstep(math.clamp((d - half) / g.wall, 0, 1))))
		end
	end
	return cut
end

-- R13: the quarry rim's height, fade and hold at the angle `a` (degrees), linear between its points round the circle.
local RIM_FADE_MAX = 0
for _, p in (Shape.quarry.rim or {}) :: { any } do
	RIM_FADE_MAX = math.max(RIM_FADE_MAX, p.fade + (p.hold or 0))
end
local function rimAt(rim: { any }, a: number): (number, number, number)
	a %= 360
	local n = #rim
	for i = 1, n do
		local p, nx = rim[i], rim[i % n + 1]
		local b = if i == n then nx.a + 360 else nx.a
		local from = if i == n and a < p.a then a + 360 else a
		if from >= p.a and from <= b then
			local t = (from - p.a) / math.max(b - p.a, 1e-6)
			return lerp(p.y, nx.y, t), lerp(p.fade, nx.fade, t), lerp(p.hold or 0, nx.hold or 0, t)
		end
	end
	return rim[1].y, rim[1].fade, rim[1].hold or 0
end

local function quarryE(x: number, z: number): number
	local q = Shape.quarry
	return TerrainLayers.ellipse(q.x, q.z, q.rx, q.rz, 0, x, z)
end

-- Marsh weight 0..1: a soft ellipse whose edge is pushed in and out by noise.
local function marshWeight(x: number, z: number): number
	local m = Shape.marsh
	if math.abs(x - m.x) > m.rx * 1.6 or math.abs(z - m.z) > m.rz * 1.6 then
		return 0
	end
	local e = TerrainLayers.ellipse(m.x, m.z, m.rx, m.rz, 0, x, z)
	e += m.ragged * (fbm(x, z, 60, SEED + 14, 2) - 0.5) * 2
	return 1 - smoothstep((e - (1 - m.edge)) / m.edge)
end
MeadowsTerrain.marshWeight = marshWeight

-- Owner 2026-12-17 ("Szepczące Łąki all round the city"): with the open world the west edge (local x -HALF = the
-- city's east edge, Data/WorldLayout) has no rim; within WEST_SEAM studs of it the ground blends from the city's own
-- edge (Logic/CityGround, its last column carried straight in) into the Meadows', so the two writes meet without a
-- step (the canyon's road keeps its ramp at the way's seam height, as the city's cutting). Along the edge the blend
-- fades out past the city's square (z +-CITY_HALF; north of it the mountains, south of it Mill Vale's own seam).
local WEST_SEAM: number? = Shape.westSeam
local CITY_HALF = 600 -- Data/Town city.size / 2 (Data/Maps requires this module's neighbours: no Maps here)
local cityEdge: ((z: number) -> number)? = nil
if WEST_SEAM then
	local ground = CityGround.open()
	local cache: { [number]: number } = {}
	cityEdge = function(z: number): number
		local k = math.floor(z / 2 + 0.5)
		local v = cache[k]
		if v == nil then
			v = ground(CITY_HALF - 2, math.clamp(k * 2, -CITY_HALF, CITY_HALF))
			cache[k] = v
		end
		return v
	end
end
local function westSeam(x: number, z: number, h: number): number
	local band, edge = WEST_SEAM, cityEdge
	if not band or not edge then
		return h
	end
	local d = x + MeadowsTerrain.HALF
	if d >= band then
		return h
	end
	local along = math.max(math.abs(z) - CITY_HALF, 0)
	if along >= band then
		return h
	end
	local w = smoothstep(math.max(d, 0) / band)
	w = 1 - (1 - w) * (1 - smoothstep(along / band))
	local e = edge(z)
	return e + (h - e) * w
end

-- What the last call of `raw` found at its point (2026-12-24: `sample` reads it right after, never across points): the
-- ravine, the quarry's radius, the marsh's weight, the edge's distance.
local lastRavine: number? = nil
local lastRavineHalf, lastQuarry, lastMarsh, lastRim = 0, 0, 0, 0
-- Ground before flats, roads and water: base, hills, highland, ravine, quarry, marsh.
local function raw(x: number, z: number): number
	local h = baseHeight(x, z) + hills(x, z)
	local hl = Shape.highland
	local w = softRect(hl.rect, hl.blend, x, z)
	if w > 0 then
		h += hl.h * w
	end
	h -= gullyCut(x, z)
	local d, half, floor = ravineAt(x, z)
	lastRavine, lastRavineHalf = d, half
	if d then
		local wall = RAVINE.wall + 3 * (fbm(x, z, 11, SEED + 6, 2) - 0.5)
		if d < half then
			h = floor + 0.9 * (fbm(x, z, 9, SEED + 7, 2) - 0.5)
		elseif d < half + wall then
			h = floor + (h - floor) * smootherstep((d - half) / wall)
		end
	end
	local e = quarryE(x, z)
	lastQuarry = e
	local q = Shape.quarry
	local levels = q.levels
	-- R13: the ground at the pit's edge as high as the old quarry model's rim, easing back outside it
	local rim = q.rim
	if rim and e < 1 + RIM_FADE_MAX then
		local y, fade, hold = rimAt(rim, math.deg(math.atan2((z - q.z) / q.rz, (x - q.x) / q.rx)))
		if e <= 1 + hold then
			h = y
		elseif e < 1 + hold + fade then
			h = lerp(y, h, smoothstep((e - 1 - hold) / fade))
		end
	end
	if e < levels[1].e then
		for i = 1, #levels - 1 do
			local a, b = levels[i], levels[i + 1]
			if e <= a.e and e >= b.e then
				local ya = a.y or h
				local yb = b.y or h
				if ya == yb then
					h = ya
				else
					h = lerp(ya, yb, smootherstep((a.e - e) / (a.e - b.e)))
				end
				break
			end
		end
		h += (q.noise or 0.35) * (fbm(x, z, 7, SEED + 8, 1) - 0.5)
	end
	local m = Shape.marsh
	local mw = marshWeight(x, z)
	lastMarsh = mw
	if mw > 0 then
		local target = m.level + m.amp * (fbm(x, z, m.scale, SEED + 9, 2) - 0.5) * 2
		h = lerp(h, target, mw * m.strength)
	end
	-- 2026-12-08: foothills, the cliff and the mountains of the map's edge
	lastRim = Rim.signed(x, z)
	return westSeam(x, z, h + Rim.liftAt(x, z, lastRim))
end

local flatTargets: { number } = {}
for i, flat in Shape.flats do
	flatTargets[i] = flat.y or raw(flat.x, flat.z)
end

local function flats(x: number, z: number, h: number): number
	for _, i in cellAt(x, z).flats do
		local flat = Shape.flats[i]
		local reach = flat.r + flat.blend
		local dx, dz = x - flat.x, z - flat.z
		if math.abs(dx) < reach and math.abs(dz) < reach then
			local d = math.sqrt(dx * dx + dz * dz)
			if d < reach then
				local w = if d <= flat.r then 1 else 1 - smoothstep((d - flat.r) / flat.blend)
				h = lerp(h, flatTargets[i], w)
			end
		end
	end
	return h
end

-- 2026-12-08 (owner: walk into a cave, the portal in a hall inside): the rock over the walk-in caves' passages and
-- halls (Logic/TunnelCover; World/Build.tunnel carves them)
local COVER = TunnelCover.new("meadows", function(x: number, z: number): number
	return flats(x, z, raw(x, z))
end, function(x: number, z: number): number
	return (fbm(x, z, 13, SEED + 77, 2) - 0.5) * 2
end)
MeadowsTerrain.tunnelFloors = COVER.floors

local function preRoad(x: number, z: number): number
	return COVER.apply(x, z, flats(x, z, raw(x, z)))
end

-- Road profiles: the ground along the centre line every STEP studs, averaged over +-24 studs and limited to
-- ROAD_GRADE both ways.
local roadProfiles: { { number } } = {}
for li, line in roadLines do
	local n = math.floor(line.length / STEP) + 1
	local rawY = table.create(n, 0)
	for i = 1, n do
		local x, z = TerrainLayers.pointAt(line, (i - 1) * STEP)
		rawY[i] = preRoad(x, z)
	end
	local smooth = table.create(n, 0)
	for i = 1, n do
		local sum, count = 0, 0
		for k = math.max(1, i - 6), math.min(n, i + 6) do
			sum += rawY[k]
			count += 1
		end
		smooth[i] = sum / count
	end
	local g = ROAD_GRADE * STEP
	for i = 2, n do
		smooth[i] = math.clamp(smooth[i], smooth[i - 1] - g, smooth[i - 1] + g)
	end
	for i = n - 1, 1, -1 do
		smooth[i] = math.clamp(smooth[i], smooth[i + 1] - g, smooth[i + 1] + g)
	end
	roadProfiles[li] = smooth
end

-- Junctions: a road that starts or ends on another road takes that road's height there, blended over 40 studs,
-- so the surfaces meet without a step (each profile is smoothed along its own road).
for ri, line in roadLines do
	local profile = roadProfiles[ri]
	local n = #profile
	for _, endAt in { 0, line.length } do
		local ex, ez = TerrainLayers.pointAt(line, endAt)
		for oi, other in roadLines do
			if oi ~= ri and oi < ri then
				local d, _, si, t = TerrainLayers.nearest(other, ex, ez)
				if d < 3 then
					local target = profileAt(roadProfiles[oi], arcAt(other, si, t))
					local here = profileAt(profile, endAt)
					for i = 1, n do
						local off = math.abs((i - 1) * STEP - endAt)
						if off < 40 then
							profile[i] += (target - here) * (1 - smoothstep(off / 40))
						end
					end
					break
				end
			end
		end
	end
end

-- Nearest road: distance, half width and the road surface there.
local function roadAt(x: number, z: number): (number, number, number)
	local d, li, si, t = nearestIn(roadGrid, x, z)
	if li == 0 then
		return math.huge, 0, 0
	end
	return d, ROADS[li].width / 2, profileAt(roadProfiles[li], arcAt(roadLines[li], si, t))
end

-- How much a road owns a point: 1 on it, falling to 0 at the end of its shoulder.
local function roadWeight(d: number, half: number): number
	if d < half + 1 then
		return 1
	elseif d < half + ROAD_SHOULDER then
		return 1 - smoothstep((d - half - 1) / (ROAD_SHOULDER - 1))
	end
	return 0
end

-- Road surface over the ground `h`: the nearest road, and where two roads meet (junctions, roads side by side)
-- the two nearest roads mixed by distance, so their surfaces join without a step.
-- (and the nearest road: its distance and index, as `roadAt`'s, for `sample`)
local function roads(x: number, z: number, h: number): (number, number, number)
	local list = cellAt(x, z).roads
	if not list then
		return h, math.huge, 0
	end
	local d1, l1, s1, t1 = math.huge, 0, 0, 0
	local d2, l2, s2, t2 = math.huge, 0, 0, 0
	-- nearest segment of each road, keeping the best two roads
	for _, seg in list do
		local ax, az = seg.ax, seg.az
		local vx, vz = seg.bx - ax, seg.bz - az
		local len2 = vx * vx + vz * vz
		local t = 0
		if len2 > 0 then
			t = math.clamp(((x - ax) * vx + (z - az) * vz) / len2, 0, 1)
		end
		local dx, dz = x - (ax + vx * t), z - (az + vz * t)
		local d = math.sqrt(dx * dx + dz * dz)
		if d >= d2 then
			continue -- farther than the second road's nearest (d1 <= d2)
		end
		local line = seg.line
		if line == l1 then
			if d < d1 then
				d1, s1, t1 = d, seg.seg, t
			end
		elseif line == l2 then
			d2, s2, t2 = d, seg.seg, t
			if d2 < d1 then
				d1, l1, s1, t1, d2, l2, s2, t2 = d2, l2, s2, t2, d1, l1, s1, t1
			end
		elseif d < d1 then
			d2, l2, s2, t2 = d1, l1, s1, t1
			d1, l1, s1, t1 = d, line, seg.seg, t
		else
			d2, l2, s2, t2 = d, line, seg.seg, t
		end
	end
	if l1 == 0 then
		return h, math.huge, 0
	end
	local w1 = roadWeight(d1, ROADS[l1].width / 2)
	if w1 <= 0 then
		return h, d1, l1
	end
	local y1 = profileAt(roadProfiles[l1], arcAt(roadLines[l1], s1, t1))
	local w2 = if l2 > 0 then roadWeight(d2, ROADS[l2].width / 2) else 0
	if w2 <= 0 then
		return lerp(h, y1, w1), d1, l1
	end
	local y2 = profileAt(roadProfiles[l2], arcAt(roadLines[l2], s2, t2))
	local k1, k2 = w1 / (d1 + 2), w2 / (d2 + 2)
	return lerp(h, (y1 * k1 + y2 * k2) / (k1 + k2), math.max(w1, w2)), d1, l1
end

-- Ramps: explicit heights (nil ends take the ground there before the ramp).
type RampData = { line: TerrainLayers.Line, ys: { number }, half: number, box: { number } }
local ramps: { RampData } = {}
for _, ramp in Shape.ramps do
	local pts: { { number } } = {}
	local ys: { number } = {}
	for _, p in ramp.pts do
		table.insert(pts, { p[1], p[2] })
		table.insert(ys, p[3] or (roads(p[1], p[2], preRoad(p[1], p[2]))))
	end
	local line = TerrainLayers.line(pts)
	local r = ramp.w / 2 + RAMP_SHOULDER + 1
	table.insert(ramps, {
		line = line,
		ys = ys,
		half = ramp.w / 2,
		box = { line.box[1] - r, line.box[2] - r, line.box[3] + r, line.box[4] + r },
	})
end

-- Nearest ramp: distance, half width, ramp height (math.huge when none is near).
local function rampAt(x: number, z: number): (number, number, number)
	local best, bestHalf, bestY = math.huge, 0, 0
	for _, ramp in ramps do
		local b = ramp.box
		if x >= b[1] and x <= b[3] and z >= b[2] and z <= b[4] then
			local d, _, si, t = TerrainLayers.nearest(ramp.line, x, z)
			if d < best then
				best, bestHalf, bestY = d, ramp.half, TerrainLayers.atSegment(ramp.ys, si, t)
			end
		end
	end
	return best, bestHalf, bestY
end

local function applyRamps(x: number, z: number, h: number): number
	local d, half, y = rampAt(x, z)
	if d < half then
		return y
	elseif d < half + RAMP_SHOULDER then
		return lerp(y, h, smoothstep((d - half) / RAMP_SHOULDER))
	end
	return h
end

-- Signed distance to the union of the lake circles (negative inside), with a ragged shore line (+-LAKE_RAGGED).
local LAKE_RAGGED = 9
local function lakeDist(x: number, z: number): number
	local best = math.huge
	for i, lake in LAKES do
		local b = lakeBoxes[i]
		if x >= b[1] and x <= b[3] and z >= b[2] and z <= b[4] then
			local d = math.sqrt((x - lake.x) ^ 2 + (z - lake.z) ^ 2) - lake.r
			if d < best then
				best = d
			end
		end
	end
	if best < Shape.lakeShore + LAKE_RAGGED then
		best += LAKE_RAGGED * (fbm(x, z, 34, SEED + 13, 2) - 0.5) * 2
	end
	return best
end

local function lakes(h: number, d: number): number
	if d <= 0 then
		return math.min(h, LAKE - math.clamp(0.6 + -d * 0.16, 0, Shape.lakeDepth))
	elseif d < Shape.lakeShore then
		return math.min(h, lerp(LAKE + 0.35, h, smoothstep(d / Shape.lakeShore)))
	end
	return h
end

-- Ground with everything but the streams (their water profiles are measured on it).
local function preStream(x: number, z: number): number
	local h = applyRamps(x, z, (roads(x, z, preRoad(x, z))))
	return lakes(h, lakeDist(x, z))
end

-- Stream channel depth at a point (shallows lower it).
local function depthAt(stream: AreaTypes.Stream, x: number, z: number): number
	local depth = stream.depth
	for _, s in (stream.shallows or {}) :: { { x: number, z: number, r: number, depth: number } } do
		local d = math.sqrt((x - s.x) ^ 2 + (z - s.z) ^ 2)
		if d < s.r then
			depth = lerp(depth, math.min(depth, s.depth), smoothstep((s.r - d) / (s.r * 0.5)))
		end
	end
	return depth
end

-- Water profiles of the streams: the lowest ground across the channel (or the centre line) minus a stud, never
-- rising downstream, never under the level of what the stream flows into.
local streamProfiles: { { number } } = {}
for si, stream in STREAMS do
	local line = streamLines[si]
	local n = math.floor(line.length / STEP) + 1
	local profile = table.create(n, 0)
	local level = math.huge
	for i = 1, n do
		local x, z, dx, dz = TerrainLayers.pointAt(line, (i - 1) * STEP)
		local low = preStream(x, z)
		if not stream.centreOnly then
			local _, _, segI, t = TerrainLayers.nearest(line, x, z)
			local reach = TerrainLayers.atSegment(stream.widths, segI, t) / 2 + stream.bank
			low = math.min(low, preStream(x - dz * reach, z + dx * reach), preStream(x + dz * reach, z - dx * reach))
		end
		level = math.min(level, low - 1.1)
		profile[i] = level
	end
	-- the mouth: a lake level, or the level of the stream it joins there
	local floorLevel = LAKE
	local into = stream.into
	if string.sub(into, 1, 7) == "stream:" then
		local target = tonumber(string.sub(into, 8)) or 1
		local tp = streamProfiles[target]
		if tp then
			local last = line.pts[#line.pts]
			local _, _, segI, t = TerrainLayers.nearest(streamLines[target], last[1], last[2])
			floorLevel = profileAt(tp, arcAt(streamLines[target], segI, t))
		end
	elseif into == "fall" then
		floorLevel = -math.huge
	end
	for i = 1, n do
		profile[i] = math.max(profile[i], floorLevel)
	end
	-- the clamp may have lifted a later sample over an earlier one: keep it monotone
	for i = n - 1, 1, -1 do
		profile[i] = math.max(profile[i], profile[i + 1])
	end
	streamProfiles[si] = profile
end

-- Fords: the road dips to the water (0.4 over it) where it crosses a stream at a "ford" hint, at the road's grade.
for ri, rline in roadLines do
	local profile = roadProfiles[ri]
	local changed = false
	for _, hint in Shape.crossings do
		if hint.kind == "ford" then
			local d, _, segI, t = TerrainLayers.nearest(rline, hint.x, hint.z)
			if d < 2 then
				local sd, sli, ssi, st = nearestIn(streamGrid, hint.x, hint.z)
				if sli > 0 and sd < 4 then
					local water = profileAt(streamProfiles[sli], arcAt(streamLines[sli], ssi, st))
					local stream = STREAMS[sli]
					local reach = TerrainLayers.atSegment(stream.widths, ssi, st) / 2 + stream.bank
					local at = arcAt(rline, segI, t)
					for i = 1, #profile do
						local off = math.abs((i - 1) * STEP - at)
						local target = water + 0.4 + math.max(0, off - reach) * ROAD_GRADE * 0.8
						if target < profile[i] then
							profile[i] = target
							changed = true
						end
					end
				end
			end
		end
	end
	if changed then
		roadProfiles[ri] = profile
	end
end

-- Nearest stream: distance, stream index, water level, half width, arc length (index 0 when none is near).
local function streamAt(x: number, z: number): (number, number, number, number, number)
	local d, li, si, t = nearestIn(streamGrid, x, z)
	if li == 0 then
		return math.huge, 0, 0, 0, 0
	end
	local s = arcAt(streamLines[li], si, t)
	return d, li, profileAt(streamProfiles[li], s), TerrainLayers.atSegment(STREAMS[li].widths, si, t) / 2, s
end

-- Studio review 2026-10-21: the plunge pool under the waterfall (Data/Terrain/meadows `plunge`). Its water stands at
-- the level of the brook's head (the pool). Weight 0..1 of the cut at a column with ground `h`: inside the circle and
-- on the low bank only (fading out from 1.5 to 4.5 studs over the pool), so the wall above keeps its face.
local PLUNGE = Shape.plunge
local POOL = streamProfiles[1][1]
-- the low bank a cut by the pool may take: all of it up to 1.5 studs over the pool's water, none from 4.5 (the wall)
local function lowBank(h: number): number
	return 1 - smoothstep((h - POOL - 1.5) / 3)
end
local function plungeWeight(x: number, z: number, h: number): number
	local dx, dz = x - PLUNGE.x, z - PLUNGE.z
	local reach = PLUNGE.r + PLUNGE.blend
	if math.abs(dx) > reach or math.abs(dz) > reach then
		return 0
	end
	local d = math.sqrt(dx * dx + dz * dz)
	if d >= reach then
		return 0
	end
	local w = if d <= PLUNGE.r then 1 else 1 - smoothstep((d - PLUNGE.r) / PLUNGE.blend)
	return w * lowBank(h)
end

-- 2026-12-08 (owner: "jeziorko pobugowane", Data/Terrain/meadows `pond`): the pond under the waterfall. The ground `h`
-- of a column with the pond's basin cut into it, and the pond's share of the column (0 outside its shore and blend).
local POND = Shape.pond
local function pondCut(x: number, z: number, h: number): (number, number)
	local dx, dz = x - POND.x, z - POND.z
	local reach = POND.r + POND.ragged + POND.blend
	if math.abs(dx) > reach or math.abs(dz) > reach then
		return h, 0
	end
	local d = math.sqrt(dx * dx + dz * dz)
	local r = POND.r + POND.ragged * (fbm(x, z, 9, SEED + 41, 2) - 0.5) * 2
	if d >= r + POND.blend then
		return h, 0
	end
	local edge = POOL + POND.shore
	local target, share
	if d <= r then
		target = edge - (POND.deep + POND.shore) * math.sqrt(1 - smoothstep(d / r)) -- a short shelf, then deep
		share = 1
	else
		local k = smoothstep((d - r) / POND.blend)
		target = lerp(edge, h, k)
		share = 1 - k
	end
	local w = lowBank(h)
	if w <= 0 then
		return h, 0
	end
	-- (the brook's bed runs deeper than the bowl in places: still the pond, its ground kept)
	return math.min(h, lerp(h, target, w)), share * w
end

-- Column record shared by the height, material and water of one column.
export type Info = {
	road: number, -- distance past the road edge (negative on the road)
	ramp: boolean,
	rampD: number, -- distance past the nearest ramp's edge (negative on it)
	stream: number, -- index of the nearest stream (0: none)
	streamD: number, -- distance past the water edge of that stream
	streamW: number, -- its water level
	streamDepth: number,
	lake: number, -- signed distance to the lake shore line
	marsh: number, -- marsh weight 0..1
	ravine: boolean, -- inside Bear Ravine (floor or walls)
	quarry: number, -- normalised quarry radius (1 = rim)
	plunge: number, -- weight of the plunge pool's cut (0: outside it)
	pond: number, -- 2026-12-08: the pond under the waterfall's share of the column (0: outside its shore and blend)
	rim: number, -- signed distance to the land's edge (Logic/MapRim: > 0 in the cliffs and mountains)
}

-- Height and the column record.
-- `into`: a record to fill again (nil: a new one), as in Logic/RegionTerrain.
function MeadowsTerrain.sample(x: number, z: number, into: Info?): (number, Info)
	local h, rd, rli = roads(x, z, preRoad(x, z))
	local rhalf = if rli > 0 then ROADS[rli].width / 2 else 0
	local rv, ravineHalf, quarry, marsh, rim = lastRavine, lastRavineHalf, lastQuarry, lastMarsh, lastRim
	local pd, phalf, py = rampAt(x, z)
	if pd < phalf then
		h = py
	elseif pd < phalf + RAMP_SHOULDER then
		h = lerp(py, h, smoothstep((pd - phalf) / RAMP_SHOULDER))
	end
	local ld = lakeDist(x, z)
	h = lakes(h, ld)
	local inRavine = rv ~= nil and rv < ravineHalf + RAVINE.wall + 12
	local sd, sIndex, sw, shalf = streamAt(x, z)
	local depth = 0
	if sIndex > 0 then
		local stream = STREAMS[sIndex]
		depth = depthAt(stream, x, z)
		if sd < shalf then
			h = math.min(h, sw + 0.2 - (depth + 0.2) * (1 - (sd / shalf) ^ 2))
		else
			local over = sd - shalf
			-- no valley in Bear Ravine (the gorge is the valley) nor above the waterfall
			-- 2026-12-08: by a walk-in cave the valley eases back into the ground over the last VALLEY_FADE studs of its
			-- reach (the ground past it is not cut off at the edge of the stream index's cells: the rock over the Moss
			-- Cave); elsewhere as it was (the monster groups and the frozen heights keep their places)
			local fade = COVER.near(x, z)
			local target = if inRavine
					or stream.centreOnly
					or (fade and over >= VALLEY_REACH)
				then math.huge
				else sw + 0.2 + over * VALLEY
			if fade and over > VALLEY_REACH - VALLEY_FADE and target < h then
				target = lerp(target, h, smoothstep((over - VALLEY_REACH + VALLEY_FADE) / VALLEY_FADE))
			end
			if over < stream.bank then
				target = math.min(target, lerp(sw + 0.2, h, smoothstep(over / stream.bank)))
			end
			if rd < rhalf + ROAD_SHOULDER then
				-- the road crosses on an embankment up to the water's edge; the bridge spans the channel
				local onRoad = if rd < rhalf + 1 then 1 else 1 - smoothstep((rd - rhalf - 1) / (ROAD_SHOULDER - 1))
				target = lerp(target, h, onRoad)
			end
			h = math.min(h, target)
		end
	end
	local pond
	h, pond = pondCut(x, z, h)
	local plunge = plungeWeight(x, z, h)
	if plunge > 0 then
		h = lerp(h, math.min(h, PLUNGE.floor), plunge)
	end
	local info: Info = into or ({} :: any)
	info.road = rd - rhalf
	info.ramp = pd < phalf + 0.5
	info.rampD = pd - phalf
	info.stream = sIndex
	info.streamD = sd - shalf
	info.streamW = sw
	info.streamDepth = depth
	info.lake = ld
	info.marsh = marsh
	info.ravine = rv ~= nil and rv < ravineHalf + RAVINE.wall + 2
	info.quarry = quarry
	info.plunge = plunge
	info.pond = pond
	info.rim = rim
	return h, info
end

local spare: Info = {} :: any -- (one record for the questions that only read it)
function MeadowsTerrain.height(x: number, z: number): number
	return (MeadowsTerrain.sample(x, z, spare))
end

-- Water surface over a column (nil when dry): streams (only as deep as their channel, so the end of a stream at a
-- cliff never makes a hanging column of water), lakes and marsh pools.
local function waterOf(h: number, info: Info): number?
	-- 2026-12-08: the pond under the waterfall holds the pool's one level; the brook (a little lower already) runs
	-- through it and leaves it at its outlet, so its own surface shows from there on, not as a step in the pond
	if info.pond > 0.5 and h < POOL then
		return POOL
	end
	if info.stream > 0 and info.streamD < STREAMS[info.stream].bank and h < info.streamW then
		if info.streamW - h <= info.streamDepth + 0.8 then
			return info.streamW
		end
	end
	-- the plunge pool (its cut may lie nearer the upper brook's end than the brook's head) and the pond round it
	if (info.plunge > 0 or info.pond > 0) and h < POOL then
		return POOL
	end
	if (info.lake < Shape.lakeShore or info.marsh > 0.02) and h < LAKE then
		return LAKE
	end
	return nil
end

function MeadowsTerrain.water(x: number, z: number): number?
	local h, info = MeadowsTerrain.sample(x, z, spare)
	return waterOf(h, info)
end
MeadowsTerrain.waterOf = waterOf -- 2026-12-08: the water over a sampled column (Logic/MapRelief)

-- Whether a point is under water.
function MeadowsTerrain.isWater(x: number, z: number): boolean
	return MeadowsTerrain.water(x, z) ~= nil
end

-- Steepest rise per stud around a point (central differences over `step` studs).
function MeadowsTerrain.slope(x: number, z: number, step: number?): number
	local s = step or 2
	local gx = (MeadowsTerrain.height(x + s, z) - MeadowsTerrain.height(x - s, z)) / (2 * s)
	local gz = (MeadowsTerrain.height(x, z + s) - MeadowsTerrain.height(x, z - s)) / (2 * s)
	return math.sqrt(gx * gx + gz * gz)
end

MeadowsTerrain.WALKABLE_SLOPE = math.tan(math.rad(32))

-- Dry ground a monster group or a player can stand on: no water and gentle slope at the point and 4 studs
-- around it (cliffs of the ravine and the quarry are not walkable).
function MeadowsTerrain.walkable(x: number, z: number): boolean
	-- 2026-12-08: never in the cliffs of the edge nor on their foot (Logic/MapRim)
	if not Rim.inside(x, z, 4) then
		return false
	end
	if MeadowsTerrain.isWater(x, z) then
		return false
	end
	for _, o in { { 0, 0 }, { 4, 0 }, { -4, 0 }, { 0, 4 }, { 0, -4 } } do
		if MeadowsTerrain.slope(x + o[1], z + o[2]) > MeadowsTerrain.WALKABLE_SLOPE then
			return false
		end
	end
	return true
end

-- Surface theme at a point (borders dithered by noise, so neighbouring themes mix over ~50 studs).
function MeadowsTerrain.themeAt(x: number, z: number): string
	local j = Shape.themeJitter
	local jx = x + j * (fbm(x, z, 37, SEED + 11, 2) - 0.5) * 2
	local jz = z + j * (fbm(x, z, 37, SEED + 12, 2) - 0.5) * 2
	if marshWeight(jx, jz) > 0.45 then
		return "marsh"
	end
	for _, theme in Shape.themes do
		local r = theme.rect
		if jx >= r[1] and jx <= r[3] and jz >= r[2] and jz <= r[4] then
			return theme.theme
		end
	end
	return "meadow"
end

local STEEP = math.tan(math.rad(42))
local ROCKY = math.tan(math.rad(30))

local THEME_GROUND: { [string]: (n: number) -> string } = {
	meadow = function(n)
		return if n > 0.66 then "LeafyGrass" else "Grass"
	end,
	hills = function(n)
		return if n > 0.72 then "Salt" elseif n < 0.24 then "LeafyGrass" else "Grass"
	end,
	marsh = function(n)
		return if n > 0.5 then "Mud" elseif n > 0.3 then "LeafyGrass" else "Grass"
	end,
	wet = function(n)
		return if n > 0.7 then "Mud" elseif n > 0.45 then "LeafyGrass" else "Grass"
	end,
	forest = function(n)
		return if n > 0.76 then "Mud" elseif n < 0.24 then "Grass" else "LeafyGrass"
	end,
	grove = function(n)
		return if n > 0.8 then "Mud" elseif n > 0.52 then "LeafyGrass" else "Grass"
	end,
	field = function(n)
		return if n > 0.56 then "Ground" elseif n > 0.3 then "Grass" else "LeafyGrass"
	end,
	road = function(n)
		return if n > 0.78 then "Ground" elseif n < 0.22 then "LeafyGrass" else "Grass"
	end,
	quarry = function(n)
		return if n > 0.62 then "Ground" elseif n < 0.26 then "Salt" else "Grass"
	end,
	goblin = function(n)
		return if n > 0.56 then "Ground" elseif n < 0.24 then "Mud" else "LeafyGrass"
	end,
	ravine = function(n)
		return if n > 0.74 then "Rock" elseif n > 0.42 then "LeafyGrass" else "Grass"
	end,
}

-- Surface material of a column (first match wins): the wet rock round the waterfall, the pond's, stream and lake beds,
-- ramps and roads, the pond's shore, the edge's cliffs, the ravine's walls (rock, moss), cliffs (slate in the quarry,
-- rock elsewhere), banks and shores, rocky slopes, quarry terraces, the ravine floor, painted patches (camps, the
-- wallow, the vegetable plot), then the area theme.
function MeadowsTerrain.materialAt(x: number, z: number, h: number, slope: number, info: Info): string
	local n = fbm(x, z, 21, SEED + 20, 2)
	local water = waterOf(h, info)
	-- the plunge pool's bed and the wet rock round the waterfall: the wall and the bank under the plateau within
	-- `wet` studs (a ragged edge), dark as if the spray kept them wet
	local wet = (x - PLUNGE.x) ^ 2 + (z - PLUNGE.z) ^ 2 < (PLUNGE.wet + 5 * (n - 0.5)) ^ 2 and h < PLUNGE.wetTop
	if wet and (water == nil or info.plunge > 0.5) then
		return "Basalt"
	end
	if water then
		-- 2026-12-08: the pond under the waterfall, sand in the shallows (a bright rim), grey gravel in the deep
		if info.pond > 0.5 then
			return if water - h < 1.4 then "Sand" else "Salt"
		end
		if info.stream > 0 and info.streamD < 0 then
			return if info.ravine or n > 0.62 then "Salt" else "Sand"
		end
		return "Mud"
	end
	if info.ramp then
		return "Ground"
	end
	if info.road < -0.6 + 1.6 * (n - 0.5) then
		return "Ground"
	end
	-- 2026-12-08: the pond's dry shore, a ring of sand (not up the walls)
	if info.pond > 0.05 and slope < ROCKY then
		return "Sand"
	end
	-- 2026-12-08: the cliffs and mountains past the edge: rock and slate, grassy ledges and tops, barer higher up
	if info.rim > 2 then
		if slope > ROCKY or n > 0.7 - math.min(info.rim, 120) / 400 then
			return if n > 0.55 then "Slate" else "Rock"
		end
		return if n < 0.3 then "LeafyGrass" else "Grass"
	end
	-- 2026-12-08 (owner: the pond by the Moss Cave "pobugowane"; Studio: the walls of Bear Ravine and of the bowl under
	-- the waterfall were Slate, which the game draws as a smooth brown sheet, so they read as a slab of ground lying
	-- over the water): the ravine's walls are Rock, stacked stone, with moss on the gentler pitches
	if info.ravine and slope > ROCKY then
		return if slope > STEEP or n > 0.3 then "Rock" else "LeafyGrass"
	end
	if slope > STEEP then
		return if info.quarry < 1.1 then "Slate" else "Rock"
	end
	if info.stream > 0 and info.streamD < 2.5 then
		return if info.marsh > 0.3 or n < 0.3 then "Mud" elseif info.ravine then "Salt" else "Sand"
	end
	if info.lake < 4 and info.lake > -1 then
		return if info.marsh > 0.3 then "Mud" else "Sand"
	end
	if slope > ROCKY and n > 0.42 then
		return "Rock" -- (the ravine's pitches are its walls' above)
	end
	if info.quarry < 1.0 then
		return if n > 0.55 then "Ground" else "Salt"
	end
	if info.ravine then
		return if n > 0.7 then "Salt" elseif n > 0.4 then "LeafyGrass" else "Ground"
	end
	for _, patch in cellAt(x, z).patches do
		local x2, z2 = patch.x2, patch.z2
		local d = if x2 and z2
			then TerrainLayers.segDist(patch.x, patch.z, x2, z2, x, z)
			else math.sqrt((x - patch.x) ^ 2 + (z - patch.z) ^ 2)
		if d < patch.r + 4 * (n - 0.5) then
			return patch.material
		end
	end
	local theme = MeadowsTerrain.themeAt(x, z)
	local pick = THEME_GROUND[theme] or THEME_GROUND.meadow
	-- no decoration grass beside the roads and ramps (TerrainLayers.PATH_CLEAR) nor round the portals (PORTAL_CLEAR)
	local ground =
		TerrainLayers.clearPaths(pick(fbm(x, z, 31, SEED + 21, 3)), info.road, info.rampD, MeadowsTerrain.VERGE)
	return TerrainLayers.clearPortals(ground, x, z, PORTAL_SPOTS, MeadowsTerrain.VERGE)
end

-- Material of the surface at a point (tools, admin).
function MeadowsTerrain.material(x: number, z: number): string
	local h, info = MeadowsTerrain.sample(x, z)
	local s = MeadowsTerrain.slope(x, z, 2)
	return MeadowsTerrain.materialAt(x, z, h, s, info)
end

-- 2026-12-08: map-relative top of a terrain block (World/TerrainWriter `topOf`): the highest ground on a 16-stud grid
-- over the block (its edges included) and 12 studs of headroom, on the 4-stud grid.
function MeadowsTerrain.blockTop(x0: number, z0: number, side: number): number
	local top = -math.huge
	for i = 0, side, 16 do
		for k = 0, side, 16 do
			top = math.max(top, MeadowsTerrain.height(x0 + i, z0 + k))
		end
	end
	-- the rock over a walk-in cave peaks between the samples
	top = math.max(top, COVER.top(x0, z0, side))
	return math.ceil((top + 12) / 4) * 4
end

-- 2026-12-24: the column records of the block being written and of the one before it, the same two sets for every block
-- (as in Logic/RegionTerrain).
local POOLS: { { Info } } = { {}, {} }
local turn = 1
local function pooledSample(): (x: number, z: number) -> (number, Info)
	turn = 3 - turn
	local pool = POOLS[turn]
	local at = 0
	return function(x: number, z: number): (number, Info)
		at += 1
		local info = pool[at]
		if not info then
			info = {} :: any
			pool[at] = info
		end
		return MeadowsTerrain.sample(x, z, info)
	end
end

-- Voxel block for Terrain:WriteVoxels (see TerrainLayers.voxels).
function MeadowsTerrain.voxels(
	x0: number,
	z0: number,
	nx: number,
	nz: number,
	yBottom: number,
	ny: number,
	palette: TerrainLayers.Palette?
): TerrainLayers.Voxels
	return TerrainLayers.voxels(
		pooledSample(),
		MeadowsTerrain.materialAt,
		function(_x: number, _z: number, h: number, info: any): number?
			return waterOf(h, info)
		end,
		x0,
		z0,
		nx,
		nz,
		yBottom,
		ny,
		palette
	)
end

-- Features for the layout, the map and the client ---------------------------------------------------------------

export type Crossing = {
	x: number,
	z: number,
	dirX: number, -- along the road
	dirZ: number,
	span: number, -- length a bridge needs along the road (the water channel, plus 4 studs)
	deck: number, -- road surface height at the crossing (before the stream cut it)
	water: number,
	kind: string, -- "stone" | "wood" | "ford"
	road: number,
	stream: number,
}

local crossingCache: { Crossing }? = nil

-- Where roads cross streams (segment intersections), with the bridge kind from Data/Terrain (nearest hint within
-- 24 studs; "wood" without one).
function MeadowsTerrain.crossings(): { Crossing }
	if crossingCache then
		return crossingCache
	end
	local out: { Crossing } = {}
	for ri, rline in roadLines do
		for si, sline in streamLines do
			local rp, sp = rline.pts, sline.pts
			for i = 1, #rp - 1 do
				local a, b = rp[i], rp[i + 1]
				for k = 1, #sp - 1 do
					local c, d = sp[k], sp[k + 1]
					local rx, rz = b[1] - a[1], b[2] - a[2]
					local sx, sz = d[1] - c[1], d[2] - c[2]
					local den = rx * sz - rz * sx
					if math.abs(den) > 1e-9 then
						local t = ((c[1] - a[1]) * sz - (c[2] - a[2]) * sx) / den
						local u = ((c[1] - a[1]) * rz - (c[2] - a[2]) * rx) / den
						if t >= -1e-6 and t <= 1 + 1e-6 and u >= -1e-6 and u <= 1 + 1e-6 then
							local x, z = a[1] + rx * t, a[2] + rz * t
							local len = math.sqrt(rx * rx + rz * rz)
							local stream = STREAMS[si]
							local half = TerrainLayers.atSegment(stream.widths, k, u) / 2
							-- the channel measured along the road (an oblique crossing needs a longer bridge)
							local slen = math.sqrt(sx * sx + sz * sz)
							local sin = math.max(math.abs(rx * sz - rz * sx) / (len * slen), 0.4)
							local cos = math.abs(rx * sx + rz * sz) / (len * slen)
							local kind = "wood"
							for _, hint in Shape.crossings do
								if (hint.x - x) ^ 2 + (hint.z - z) ^ 2 < 24 * 24 then
									kind = hint.kind
								end
							end
							local s = arcAt(sline, k, u)
							local dupe = false
							for _, other in out do
								if (other.x - x) ^ 2 + (other.z - z) ^ 2 < 36 then
									dupe = true
								end
							end
							if dupe then
								continue
							end
							table.insert(out, {
								x = x,
								z = z,
								dirX = rx / len,
								dirZ = rz / len,
								span = (2 * (half + 1.5) + ROADS[ri].width * cos) / sin + 4,
								deck = profileAt(roadProfiles[ri], arcAt(rline, i, t)),
								water = profileAt(streamProfiles[si], s),
								kind = kind,
								road = ri,
								stream = si,
							})
						end
					end
				end
			end
		end
	end
	crossingCache = out
	return out
end

-- Water level at a point of a stream's centre line (arc length s) and the stream's line (layout, waterfall).
function MeadowsTerrain.streamLevel(index: number, s: number): number
	return profileAt(streamProfiles[index], s)
end

function MeadowsTerrain.streamLine(index: number): TerrainLayers.Line
	return streamLines[index]
end

function MeadowsTerrain.roadLine(index: number): TerrainLayers.Line
	return roadLines[index]
end

-- Distance to the nearest road edge (negative on the road) and to the nearest stream's water edge.
function MeadowsTerrain.roadDistance(x: number, z: number): number
	local d, half = roadAt(x, z)
	return d - half
end

function MeadowsTerrain.streamDistance(x: number, z: number): number
	local d, li, _, half = streamAt(x, z)
	return if li == 0 then math.huge else d - half
end

-- Signed distance to the Toad Pond shore line (negative in the water).
MeadowsTerrain.lakeDistance = lakeDist

-- Bear Ravine: whether a point is on its floor, and its floor height there.
function MeadowsTerrain.ravineFloor(x: number, z: number): (boolean, number)
	local d, half, floor = ravineAt(x, z)
	return d ~= nil and d < half, floor
end

-- Normalised radius of the Old Quarry pit (1 = rim).
MeadowsTerrain.quarryRadius = quarryE

return MeadowsTerrain
