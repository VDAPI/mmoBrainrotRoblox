--!strict
--!native
--!optimize 2
-- Shared height function of the shaped regions (S45): one pure function per map built from its shape data
-- (Data/Terrain/<map>, types in Data/Terrain/Types) and its roads, lakes, streams and sites (Data/Areas/<map>). The
-- terrain writer (server), the layout and the generator (Logic/WorldGen), the monster groups (Logic/AreaSpawns via
-- Logic/MapTerrain), the client decorations, the tools and the tests read the same numbers.
--
-- The algorithms are the ones the Whispering Meadows proved in S26 (Logic/MeadowsTerrain, which stays as it is): a
-- 64-stud grid of polyline segments, road profiles sampled every 4 studs, averaged over +-24 studs and limited to an
-- 11% grade, the two nearest roads mixed at junctions, stream levels taken from the lowest ground across the channel
-- minus 1.1 studs and never rising downstream, a gentle valley beside the water, embankments up to bridges, fords.
-- What the Meadows had as one-off features (the ravine, the quarry, the marsh) are lists here: hills, ridges with a
-- scarp side, plateaus with per-vertex cliffs, gorges, basins and marshes with islands.

local AreaTypes = require("../Data/Areas/Types")
local Areas = require("../Data/Areas")
local MapRim = require("./MapRim")
local PassTerrain = require("./PassTerrain")
local Shapes = require("../Data/Terrain")
local TerrainLayers = require("./TerrainLayers")
local TunnelCover = require("./TunnelCover")
local ShapeTypes = require("../Data/Terrain/Types")
local WorldLayout = require("../Data/WorldLayout")

local RegionTerrain = {}

local smoothstep = TerrainLayers.smoothstep
local smootherstep = TerrainLayers.smootherstep
local lerp = TerrainLayers.lerp
local fbm = TerrainLayers.fbm
local softRect = TerrainLayers.softRect

local ROAD_SHOULDER = 11 -- studs beside a road over which the ground blends back to its own height
local ROAD_GRADE = 0.11 -- max rise per stud of a road profile
local RAMP_SHOULDER = 6
local STEP = 4 -- sampling step of the road and stream profiles
local CELL = 64
local LAKE_RAGGED = 9
local STEEP = math.tan(math.rad(42))

RegionTerrain.VOXEL = TerrainLayers.VOXEL
RegionTerrain.HALF = 800
RegionTerrain.WALKABLE_SLOPE = math.tan(math.rad(32)) -- the Meadows' limit
-- Monster groups and arrivals keep this far from any water of the terrain (marsh pools, basins, streams).
RegionTerrain.WATER_CLEARANCE = 12
-- S46: ... and this far from lava and glowing cracks (lava is scenery: no damage, nobody stands next to it).
RegionTerrain.LAVA_CLEARANCE = 12
-- S47: ... and this far from a crevasse's lip (nobody stands at the edge; nothing to fall into by accident).
RegionTerrain.CREVASSE_CLEARANCE = 6
-- Every terrain material a region may paint (the writer converts the names to Enum.Material).
RegionTerrain.MATERIALS = {
	"Grass",
	"LeafyGrass",
	"Ground",
	"Mud",
	"Rock",
	"Slate",
	"Sandstone",
	"Cobblestone",
	"Sand",
	"Salt",
	"Basalt",
	"CrackedLava",
	"Snow",
	"Glacier",
	"Ice",
	"Limestone",
	"Pavement",
	"Asphalt",
	"Concrete",
	"Brick",
	"WoodPlanks",
	"Water",
	"Air",
}

local MATERIAL_SET: { [string]: boolean } = {}
for _, name in RegionTerrain.MATERIALS do
	MATERIAL_SET[name] = true
end
RegionTerrain.MATERIAL_SET = MATERIAL_SET

-- Column record shared by the height, material and water of one column.
export type Info = {
	road: number, -- distance past the road edge (negative on the road)
	roadMat: string, -- terrain material of that road
	ramp: boolean,
	rampD: number, -- distance past the nearest ramp's edge (negative on it)
	stream: number, -- index of the nearest stream (0: none)
	streamD: number, -- distance past the water edge of that stream
	streamW: number, -- its water level
	streamDepth: number,
	lake: number, -- signed distance to the lake shore line
	marsh: number, -- weight 0..1 of the strongest marsh
	marshWater: number, -- water level of that marsh
	gorge: boolean, -- inside a gorge (floor or walls)
	plateau: boolean, -- on a plateau's top or edge
	basin: number, -- 0..1 how deep in a basin
	-- S46 (math.huge / false / 0 / "" where the shape has none)
	lava: number, -- distance past the edge of the nearest lava or glowing crack (negative inside)
	lavaD: number, -- distance past the edge of the nearest lava river or pool
	lavaLevel: number, -- its surface
	lavaKind: string, -- "" | "river" | "pool" | "crust" | "island"
	lavaBank: number, -- its bank width
	crack: number, -- distance past the edge of the nearest crack
	crackGlow: boolean,
	rock: boolean, -- on a mesa or a spire (top, wall or scree)
	cap: string, -- material of a mesa's or spire's top here ("" elsewhere)
	dune: number, -- 0..1 weight of a dune field
	duneMat: string,
	dry: number, -- 0..1 weight of a dry lake's floor
	dryE: number, -- normalised distance from the dry lake's centre (1 on the old shore)
	dryLake: number, -- index of that dry lake (0: none)
	-- S47 (false / math.huge / nil where the shape has none)
	mountain: boolean, -- on a peak or a noGroups ridge (it adds more than 4 studs here)
	glacier: boolean, -- on a glacier tongue's ice
	moraine: boolean, -- on its moraine
	rim: number, -- 2026-12-08: signed distance to the land's free edge (> 0 in its cliffs; -math.huge without a rim)
	crevasse: number, -- distance past the lip of the nearest crevasse (negative inside)
	frozen: number, -- signed distance to the nearest frozen lake's shore (negative on the ice)
	ice: number?, -- top of the ice of a frozen lake or stream here
	iceBed: number?, -- bed under the water under that ice (frozen lakes; the voxels put water between)
	bedMat: string?,
	hole: number?, -- water level of an ice hole here
	pass: number?, -- open world S1: weight of a walked pass over the ground here (Logic/PassTerrain; nil: none)
	passWater: number?, -- open world S2: the surface of a pass's river here (Logic/PassTerrain `water`; nil: none)
	-- 2026-12-24 (perf/teren2): on a record filled again (`sample`'s `into`): its S46 and S47 fields hold "none"
	bare: boolean?,
}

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
	stream: number, -- index of the stream (or of the lava river when `lava`)
	lava: boolean?, -- S46: a road over a lava river (`water` is the lava surface)
}

export type Terrain = {
	map: string,
	-- exp-bor (2026-12-17): built as a part of the open world (Options.open with walked passes into it); generators
	-- gate their open-world-only dressing on it, so it always matches the ground it stands on
	open: boolean,
	shape: ShapeTypes.Shape,
	areas: AreaTypes.MapAreas,
	VOXEL: number,
	HALF: number,
	-- 2026-12-08: the free edge of the land (Logic/MapRim; nil on a square map), inside it with a margin (always true
	-- without a rim), the map-relative top of a terrain block (World/TerrainWriter `topOf`)
	rim: MapRim.Rim?,
	inside: (x: number, z: number, margin: number?) -> boolean,
	blockTop: (x0: number, z0: number, side: number) -> number,
	tunnelFloors: { [string]: number }, -- the mouth's floor of every walk-in cave (Logic/TunnelCover)
	WALKABLE_SLOPE: number,
	MATERIALS: { string },
	sample: (x: number, z: number, into: Info?) -> (number, Info), -- `into`: a record to fill again (nil: a new one)
	height: (x: number, z: number) -> number,
	water: (x: number, z: number) -> number?,
	waterOf: (h: number, info: Info) -> number?,
	isWater: (x: number, z: number) -> boolean,
	slope: (x: number, z: number, step: number?) -> number,
	walkable: (x: number, z: number) -> boolean,
	dryAround: (x: number, z: number, r: number) -> boolean,
	themeAt: (x: number, z: number) -> string,
	materialAt: (x: number, z: number, h: number, slope: number, info: Info) -> string,
	material: (x: number, z: number) -> string,
	voxels: (
		x0: number,
		z0: number,
		nx: number,
		nz: number,
		yBottom: number,
		ny: number,
		palette: TerrainLayers.Palette?
	) -> TerrainLayers.Voxels,
	crossings: () -> { Crossing },
	streamLevel: (index: number, s: number) -> number,
	streamLine: (index: number) -> TerrainLayers.Line,
	roadLine: (index: number) -> TerrainLayers.Line,
	roadDistance: (x: number, z: number) -> number,
	streamDistance: (x: number, z: number) -> number,
	lakeDistance: (x: number, z: number) -> number,
	marshWeight: (x: number, z: number) -> number,
	gorgeFloor: (x: number, z: number) -> (boolean, number),
	plateauAt: (x: number, z: number) -> (boolean, number),
	basinWeight: (x: number, z: number) -> number,
	-- S46
	lava: (x: number, z: number) -> number?,
	lavaDistance: (x: number, z: number) -> number,
	crackDistance: (x: number, z: number) -> (number, boolean),
	lavaLine: (index: number) -> TerrainLayers.Line,
	lavaLevel: (index: number, s: number) -> number,
	rockAt: (x: number, z: number) -> boolean,
	duneWeight: (x: number, z: number) -> number,
	dryWeight: (x: number, z: number) -> number,
	-- S47
	windAt: (x: number, z: number) -> (number, number, number),
	ice: (x: number, z: number) -> number?,
	crevasseDistance: (x: number, z: number) -> number,
	glacierAt: (x: number, z: number) -> boolean,
	mountainAt: (x: number, z: number) -> boolean,
	moraineAt: (x: number, z: number) -> boolean,
	-- open world S1 prototype (Logic/PassTerrain; only on a map of the open world, else nil): the ground before the
	-- walked passes go over it (Logic/PassGap blends the strip between the maps from it) and the rim's wall
	-- segments without the ones the passes' own walls replace (World/RegionLayout)
	baseHeight: ((x: number, z: number) -> number)?,
	passCut: ((segments: { { number } }) -> { { number } })?,
}

-- Options of `new`: `open` = build the map as a part of the open world (default: off; `get` passes the place's
-- switch, Data/WorldLayout).
export type Options = { open: boolean? }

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

local function arcAt(line: TerrainLayers.Line, si: number, t: number): number
	return line.along[si] + (line.along[si + 1] - line.along[si]) * t
end

local function profileAt(profile: { number }, s: number): number
	local f = s / STEP + 1
	local i = math.clamp(math.floor(f), 1, #profile)
	local j = math.min(i + 1, #profile)
	return lerp(profile[i], profile[j], math.clamp(f - i, 0, 1))
end

local function inBox(b: { number }, x: number, z: number): boolean
	return x >= b[1] and x <= b[3] and z >= b[2] and z <= b[4]
end

-- Signed distance to a closed polygon { x1, z1, ... } (negative inside), the nearest edge and its parameter.
local function polygonDist(poly: { number }, x: number, z: number): (number, number, number)
	local n = #poly // 2
	local best, bestI, bestT = math.huge, 1, 0
	local inside = false
	for i = 1, n do
		local j = i % n + 1
		local ax, az = poly[2 * i - 1], poly[2 * i]
		local bx, bz = poly[2 * j - 1], poly[2 * j]
		local vx, vz = bx - ax, bz - az
		local len2 = vx * vx + vz * vz
		local t = 0
		if len2 > 0 then
			t = math.clamp(((x - ax) * vx + (z - az) * vz) / len2, 0, 1)
		end
		local dx, dz = x - (ax + vx * t), z - (az + vz * t)
		local d = math.sqrt(dx * dx + dz * dz)
		if d < best then
			best, bestI, bestT = d, i, t
		end
		if (az > z) ~= (bz > z) and x < (bx - ax) * (z - az) / (bz - az) + ax then
			inside = not inside
		end
	end
	return if inside then -best else best, bestI, bestT
end

-- S46: seams of a polygon pattern (salt crust, crusted lava): how close (x, z) lies to the border between two cells
-- of a jittered grid `size` studs wide (0 on the border).
local function cellSeam(x: number, z: number, size: number, seed: number): number
	local gx, gz = math.floor(x / size), math.floor(z / size)
	local d1, d2 = math.huge, math.huge
	for i = -1, 1 do
		for k = -1, 1 do
			local cx, cz = gx + i, gz + k
			local px = (cx + 0.15 + 0.7 * TerrainLayers.hash(cx, cz, seed)) * size
			local pz = (cz + 0.15 + 0.7 * TerrainLayers.hash(cx, cz, seed + 7)) * size
			local d = math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
			if d < d1 then
				d1, d2 = d, d1
			elseif d < d2 then
				d2 = d
			end
		end
	end
	return (d2 - d1) / 2
end
RegionTerrain.cellSeam = cellSeam

-- 2026-12-24: the column records of the terrain block being written and of the one before it (TerrainLayers.voxels takes
-- the columns they share from it), the same two sets for every block of every region and land.
local POOLS: { { Info } } = { {}, {} }
local turn = 1
function RegionTerrain.pooled(
	sample: (x: number, z: number, into: Info?) -> (number, any)
): (x: number, z: number) -> (number, any)
	turn = 3 - turn
	local pool = POOLS[turn]
	local at = 0
	return function(x: number, z: number): (number, any)
		at += 1
		local info = pool[at]
		if not info then
			info = {} :: any
			pool[at] = info
		end
		return sample(x, z, info)
	end
end

-- Builds the height function of one map --------------------------------------------------------------------------

function RegionTerrain.new(shape: ShapeTypes.Shape, areas: AreaTypes.MapAreas, options: Options?): Terrain
	local SEED = shape.seed
	-- open world S1 prototype: the walked passes into this map (Logic/PassTerrain) and the map's world offset
	local OPEN = options ~= nil and options.open == true
	local PASSES: { PassTerrain.Pass } = if OPEN then PassTerrain.forMap(shape.map, true) else {}
	local OFFSET = WorldLayout.offset(shape.map) or { x = 0, z = 0 }
	if #PASSES == 0 then
		OPEN = false
	end
	-- exp-bor (2026-12-17, PLAN §12 "never flat"): the open world adds the shape's `openRelief` (terraces, hillocks and
	-- gullies inside the hunting grounds) to its hills and basins; the live map keeps its own lists
	local HILLS: { ShapeTypes.Hill } = shape.hills
	local BASINS: { ShapeTypes.Basin } = shape.basins
	local relief = shape.openRelief
	if OPEN and relief then
		HILLS = table.clone(shape.hills)
		BASINS = table.clone(shape.basins)
		local moreHills: { ShapeTypes.Hill } = relief.hills or {}
		local moreBasins: { ShapeTypes.Basin } = relief.basins or {}
		for _, hill in moreHills do
			table.insert(HILLS, hill)
		end
		for _, b in moreBasins do
			table.insert(BASINS, b)
		end
	end
	-- R11: the entries of one layout only (Data/Terrain/Types `layout`: the open world's world models reshape the
	-- ground the frozen engine keeps)
	local function inLayout(item: { layout: ShapeTypes.Layout? }): boolean
		return item.layout == nil or (item.layout == "open") == OPEN
	end
	local function ofLayout<T>(list: { T }): { T }
		local out = {}
		for _, item in list do
			if inLayout(item :: any) then
				table.insert(out, item)
			end
		end
		return out
	end
	BASINS = ofLayout(BASINS)
	local FLATS: { ShapeTypes.Flat } = ofLayout(shape.flats)
	local RAMPS: { ShapeTypes.Ramp } = ofLayout(shape.ramps)
	local LAKE = shape.lakeLevel
	local VALLEY = if shape.valley then shape.valley.slope else 0.17
	local VALLEY_REACH = if shape.valley then shape.valley.reach else 50
	-- the valley slope eases back into the ground over the last studs of its reach (higher ground there is not cut
	-- off at the edge of the stream index's cells: a straight step across a glacier, 2026-12-08)
	local VALLEY_FADE = math.min(20, VALLEY_REACH / 2)

	-- Roads
	local ROADS = areas.roads
	local roadLines: { TerrainLayers.Line } = {}
	local roadMats: { string } = {}
	for i, road in ROADS do
		table.insert(roadLines, TerrainLayers.line(TerrainLayers.pairs(road.points)))
		roadMats[i] = if MATERIAL_SET[road.material] then road.material else "Ground"
	end
	local roadGrid = index(roadLines, function(li: number): number
		return ROADS[li].width / 2 + ROAD_SHOULDER + 2
	end)

	-- Streams
	local STREAMS: { AreaTypes.Stream } = areas.streams or {}
	local streamLines: { TerrainLayers.Line } = {}
	for _, stream in STREAMS do
		table.insert(streamLines, TerrainLayers.line(TerrainLayers.pairs(stream.points)))
	end
	local streamGrid = index(streamLines, function(li: number): number
		local widest = 0
		for _, w in STREAMS[li].widths do
			widest = math.max(widest, w)
		end
		return widest / 2 + math.max(STREAMS[li].bank, VALLEY_REACH) + 2
	end)

	-- Ridges
	type RidgeData = {
		line: TerrainLayers.Line,
		hs: { number },
		ws: { number },
		box: { number },
		src: ShapeTypes.Ridge,
		cols: { { s: number, depth: number, width: number } },
	}
	local ridges: { RidgeData } = {}
	for _, ridge in shape.ridges do
		local pts, hs, ws = {}, {}, {}
		local reach = 0
		for _, p in ridge.pts do
			table.insert(pts, { p[1], p[2] })
			table.insert(hs, p[3])
			table.insert(ws, p[4])
			reach = math.max(reach, p[4], ridge.cliff or 0)
		end
		local line = TerrainLayers.line(pts)
		-- S47: saddles by their arc length along the crest
		local cols = {}
		for _, col in ridge.cols or {} :: { ShapeTypes.Col } do
			local _, _, si, t = TerrainLayers.nearest(line, col.x, col.z)
			table.insert(
				cols,
				{ s = line.along[si] + (line.along[si + 1] - line.along[si]) * t, depth = col.depth, width = col.width }
			)
		end
		table.insert(ridges, {
			line = line,
			hs = hs,
			ws = ws,
			box = { line.box[1] - reach, line.box[2] - reach, line.box[3] + reach, line.box[4] + reach },
			src = ridge,
			cols = cols,
		})
	end

	-- Plateaus
	type PlateauData = { src: ShapeTypes.Plateau, box: { number }, maxCliff: number }
	local plateaus: { PlateauData } = {}
	for _, p in ofLayout(shape.plateaus :: any) :: { ShapeTypes.Plateau } do
		local maxCliff = 0
		if type(p.cliff) == "number" then
			maxCliff = p.cliff
		else
			for _, c in p.cliff :: { number } do
				maxCliff = math.max(maxCliff, c)
			end
		end
		local box
		if p.poly then
			box = { math.huge, math.huge, -math.huge, -math.huge }
			for i = 1, #p.poly - 1, 2 do
				box[1], box[2] = math.min(box[1], p.poly[i]), math.min(box[2], p.poly[i + 1])
				box[3], box[4] = math.max(box[3], p.poly[i]), math.max(box[4], p.poly[i + 1])
			end
		else
			local r = math.max(p.rx or 0, p.rz or 0)
			box = { (p.x or 0) - r, (p.z or 0) - r, (p.x or 0) + r, (p.z or 0) + r }
		end
		box = { box[1] - maxCliff, box[2] - maxCliff, box[3] + maxCliff, box[4] + maxCliff }
		table.insert(plateaus, { src = p, box = box, maxCliff = maxCliff })
	end

	-- Gorges
	type GorgeData = { src: ShapeTypes.Gorge, line: TerrainLayers.Line, box: { number } }
	local gorges: { GorgeData } = {}
	for _, g in shape.gorges do
		local pts = {}
		local reach = 0
		for _, p in g.pts do
			table.insert(pts, { p.x, p.z })
			reach = math.max(reach, p.half + g.wall + 14)
		end
		local line = TerrainLayers.line(pts)
		table.insert(gorges, {
			src = g,
			line = line,
			box = { line.box[1] - reach, line.box[2] - reach, line.box[3] + reach, line.box[4] + reach },
		})
	end

	-- Lakes
	local LAKES = areas.lakes
	local lakeBoxes: { { number } } = {}
	for _, lake in LAKES do
		local r = lake.r + shape.lakeShore + 10
		table.insert(lakeBoxes, { lake.x - r, lake.z - r, lake.x + r, lake.z + r })
	end

	-- S46: dunes, mesas, spires, cracks, dry lakes and lava (all optional; maps without them are unchanged).
	local DUNES: { ShapeTypes.Dunes } = shape.dunes or {}
	local MESAS: { ShapeTypes.Mesa } = shape.mesas or {}
	local SPIRES: { ShapeTypes.Spire } = shape.spires or {}
	local CRACKS: { ShapeTypes.Crack } = shape.cracks or {}
	local DRYLAKES: { ShapeTypes.DryLake } = shape.drylakes or {}
	local LAVA: ShapeTypes.Lava = shape.lava or { rivers = {}, pools = {}, falls = {} }
	local CAP = shape.capMaterial or "Basalt"
	local FALLBACK = shape.fallback or "LeafyGrass"
	local LAVA_REACH = 36 -- lava and crack distances are exact up to this far from the edge

	local mesaBoxes: { { number } } = {}
	for _, m in MESAS do
		local reach = m.cliff + m.skirt + m.ragged * 2 + 4
		local box
		if m.poly then
			box = { math.huge, math.huge, -math.huge, -math.huge }
			for i = 1, #m.poly - 1, 2 do
				box[1], box[2] = math.min(box[1], m.poly[i]), math.min(box[2], m.poly[i + 1])
				box[3], box[4] = math.max(box[3], m.poly[i]), math.max(box[4], m.poly[i + 1])
			end
		else
			local r = math.max(m.rx or 0, m.rz or 0)
			box = { (m.x or 0) - r, (m.z or 0) - r, (m.x or 0) + r, (m.z or 0) + r }
		end
		table.insert(mesaBoxes, { box[1] - reach, box[2] - reach, box[3] + reach, box[4] + reach })
	end

	local crackLines: { TerrainLayers.Line } = {}
	for _, c in CRACKS do
		table.insert(crackLines, TerrainLayers.line(TerrainLayers.pairs(c.points)))
	end
	local crackGrid = index(crackLines, function(li: number): number
		return CRACKS[li].width / 2 + LAVA_REACH
	end)

	local RIVERS = LAVA.rivers
	local POOLS = LAVA.pools
	local riverLines: { TerrainLayers.Line } = {}
	for _, r in RIVERS do
		table.insert(riverLines, TerrainLayers.line(TerrainLayers.pairs(r.points)))
	end
	local riverGrid = index(riverLines, function(li: number): number
		local widest = 0
		for _, w in RIVERS[li].widths do
			widest = math.max(widest, w)
		end
		return widest / 2 + math.max(RIVERS[li].bank, LAVA_REACH) + 2
	end)
	local poolBoxes: { { number } } = {}
	for _, p in POOLS do
		local r = math.max(p.rx, p.rz) * 1.1 + math.max(p.bank, LAVA_REACH) + 2
		table.insert(poolBoxes, { p.x - r, p.z - r, p.x + r, p.z + r })
	end
	local dryEdge: { number } = {}
	for i, dl in DRYLAKES do
		dryEdge[i] = math.clamp(dl.shore / ((dl.rx + dl.rz) / 2), 0.05, 0.6)
	end

	-- S47: peaks, winds, frozen lakes (and the ice holes among the lakes), glaciers, crevasses (all optional).
	local PEAKS: { ShapeTypes.Peak } = shape.peaks or {}
	local WINDS: { ShapeTypes.Wind } = shape.winds or {}
	local FROZEN: { ShapeTypes.FrozenLake } = shape.frozenLakes or {}
	local GLACIERS: { ShapeTypes.Glacier } = shape.glaciers or {}
	local CREVASSES: { ShapeTypes.Crevasse } = shape.crevasses or {}

	local frozenBoxes: { { number } } = {}
	for _, fl in FROZEN do
		local box = { math.huge, math.huge, -math.huge, -math.huge }
		for _, lobe in fl.lobes do
			local r = math.max(lobe.rx, lobe.rz) * 1.15 + fl.shore + fl.ragged + 4
			box[1], box[2] = math.min(box[1], lobe.x - r), math.min(box[2], lobe.z - r)
			box[3], box[4] = math.max(box[3], lobe.x + r), math.max(box[4], lobe.z + r)
		end
		table.insert(frozenBoxes, box)
	end

	-- Signed distance to a frozen lake's shore (negative on the ice), studs (approximate, from the lobe ellipses).
	local function frozenDist(i: number, x: number, z: number): number
		local fl = FROZEN[i]
		local best = math.huge
		for _, lobe in fl.lobes do
			local e = TerrainLayers.ellipse(lobe.x, lobe.z, lobe.rx, lobe.rz, lobe.rot, x, z)
			local d = (e - 1) * math.min(lobe.rx, lobe.rz)
			if d < best then
				best = d
			end
		end
		return best + fl.ragged * (fbm(x, z, 41, SEED + 130 + i, 2) - 0.5) * 2
	end

	-- Lakes whose centre lies on a frozen lake are ice holes (open water just under the ice, no bowl of their own).
	local holeOf: { [number]: number } = {} -- lake index -> frozen lake index
	for li, lake in LAKES do
		for fi in FROZEN do
			if inBox(frozenBoxes[fi], lake.x, lake.z) and frozenDist(fi, lake.x, lake.z) < -lake.r * 0.5 then
				holeOf[li] = fi
			end
		end
	end

	type GlacierData = {
		src: ShapeTypes.Glacier,
		line: TerrainLayers.Line,
		ws: { number },
		tops: { number },
		box: { number },
	}
	local glaciers: { GlacierData } = {}
	for _, g in GLACIERS do
		local pts, ws, tops = {}, {}, {}
		local reach = 0
		for _, p in g.pts do
			table.insert(pts, { p[1], p[2] })
			table.insert(ws, p[3])
			table.insert(tops, p[4])
			reach = math.max(reach, p[3] + math.max(g.side, g.front) + (g.moraineW or 0) + 6)
		end
		local line = TerrainLayers.line(pts)
		table.insert(glaciers, {
			src = g,
			line = line,
			ws = ws,
			tops = tops,
			box = { line.box[1] - reach, line.box[2] - reach, line.box[3] + reach, line.box[4] + reach },
		})
	end

	local crevLines: { TerrainLayers.Line } = {}
	for _, c in CREVASSES do
		table.insert(crevLines, TerrainLayers.line(TerrainLayers.pairs(c.points)))
	end
	local crevGrid = index(crevLines, function(li: number): number
		return CREVASSES[li].width / 2 + 12
	end)
	local HIGH = #PEAKS > 0
	for _, r in shape.ridges do
		HIGH = HIGH or r.noGroups == true
	end
	local CREVASSE_RAMP = math.tan(math.rad(24)) -- the floor rises to the surface at the ends and to every bridge
	local BRIDGE_HALF = 5

	-- Cells ---------------------------------------------------------------------------------------------------
	-- 2026-12-24 (the server's start: every column asked every hill, flat, mesa, marsh and rule of its map): the shapes
	-- whose reach touches a CELL x CELL square, listed when the first column of it asks, in the shape's own order (some
	-- layers take the first match, the noise seeds follow the index). Each layer still tests the point itself, so the
	-- lists only leave out what gives nothing there: the ground is the same to the last bit (tests/terrainprint.spec).
	type Cell = {
		cx: number,
		cz: number,
		zones: { ShapeTypes.Zone },
		lift: number, -- the lift of the whole cell, and the lifts that rise over it somewhere in it
		lifts: { ShapeTypes.Lift },
		hills: { ShapeTypes.Hill },
		ridges: { number },
		plateaus: { PlateauData },
		gorges: { number },
		basins: { ShapeTypes.Basin },
		marshes: { number },
		dunes: { ShapeTypes.Dunes },
		mesas: { number },
		spires: { number },
		drylakes: { number },
		peaks: { number },
		frozen: { number },
		glaciers: { number },
		flats: { number },
		lakes: { number },
		pools: { number },
		ramps: { number },
		patches: { ShapeTypes.Patch },
		roads: { Seg }?,
		-- whether a stream, a lava river, a crack or a crevasse is indexed here
		streams: boolean,
		rivers: boolean,
		cracks: boolean,
		crevasses: boolean,
		theme: string?, -- the one theme every column of the cell gets (nil: more than one can; themeAt)
		themes: { ShapeTypes.Theme }, -- ... then the ones that can, and whether a marsh can paint its own
		marshThemes: boolean,
		amp: number, -- the detail's amplitude after the first zones, those that hold the whole cell (not in `zones`)
		bare: boolean, -- none of the S46 and S47 layers reaches in (sand, rock bodies, lava, cracks, peaks, ice)
		cover: boolean?, -- whether the rock over a walk-in cave does (nil: not asked yet)
		passes: { PassTerrain.Pass }?, -- the walked passes that can weigh here (nil: not asked yet)
	}
	local LIFTS: { ShapeTypes.Lift } = shape.lifts or {}
	local NONE: { any } = table.freeze({})
	-- the items of `list` (or their indices) whose box { x1, z1, x2, z2 } reaches into the cell
	local function pick(
		list: { any },
		asIndex: boolean,
		cx: number,
		cz: number,
		boxOf: (any, number) -> { number }
	): { any }
		local x1, z1 = cx * CELL - 0.01, cz * CELL - 0.01
		local x2, z2 = x1 + CELL + 0.02, z1 + CELL + 0.02
		local out: { any }? = nil
		for i, item in list do
			local b = boxOf(item, i)
			if b[1] <= x2 and b[3] >= x1 and b[2] <= z2 and b[4] >= z1 then
				local found = out or {}
				table.insert(found, if asIndex then i else item)
				out = found
			end
		end
		return out or NONE
	end
	local function round(x: number, z: number, r: number): { number }
		return { x - r, z - r, x + r, z + r }
	end
	local function grown(b: { number }, by: number): { number }
		return { b[1] - by, b[2] - by, b[3] + by, b[4] + by }
	end
	local function polyBox(poly: { number }): { number }
		local b = { math.huge, math.huge, -math.huge, -math.huge }
		for i = 1, #poly - 1, 2 do
			b[1], b[2] = math.min(b[1], poly[i]), math.min(b[2], poly[i + 1])
			b[3], b[4] = math.max(b[3], poly[i]), math.max(b[4], poly[i + 1])
		end
		return b
	end
	-- the borders of the themes wander by `themeJitter` studs, the marshes paint their own (themeAt): the theme of a cell
	-- that lies past the reach of both
	local function themesIn(cx: number, cz: number): (string?, { ShapeTypes.Theme }, boolean)
		local j = shape.themeJitter + 0.01
		local x1, z1, x2, z2 = cx * CELL - j, cz * CELL - j, (cx + 1) * CELL + j, (cz + 1) * CELL + j
		local marsh = false
		for _, m in shape.marshes do
			if
				x1 <= m.x + m.rx * 1.6
				and x2 >= m.x - m.rx * 1.6
				and z1 <= m.z + m.rz * 1.6
				and z2 >= m.z - m.rz * 1.6
			then
				marsh = true
				break
			end
		end
		local out: { ShapeTypes.Theme } = {}
		for _, theme in shape.themes do
			local r = theme.rect
			if x1 >= r[1] and x2 <= r[3] and z1 >= r[2] and z2 <= r[4] then
				if #out == 0 and not marsh then
					return theme.theme, out, false
				end
				table.insert(out, theme)
				break -- (no column gets past it)
			elseif x1 <= r[3] and x2 >= r[1] and z1 <= r[4] and z2 >= r[2] then
				table.insert(out, theme)
			end
		end
		return if #out == 0 and not marsh then shape.defaultTheme else nil, out, marsh
	end
	-- distance outside a rectangle, negative inside (to the nearest edge)
	local function signedRect(r: { number }, x: number, z: number): number
		local out = TerrainLayers.rectDist(r, x, z)
		if out > 0 then
			return out
		end
		return -math.min(x - r[1], r[3] - x, z - r[2], r[4] - z)
	end
	-- The lifts of a cell: the highest of those that hold all of it at their full height, and the higher ones that change
	-- within it. Both distances grow by no more than a stud per stud, so the cell's middle tells for every point.
	local function liftsIn(cx: number, cz: number, lifts: { ShapeTypes.Lift }): (number, { ShapeTypes.Lift })
		local full = 0
		local mx, mz = (cx + 0.5) * CELL, (cz + 0.5) * CELL
		local mids: { number } = {}
		for i, lift in lifts do
			local d = if lift.poly
				then (polygonDist(lift.poly, mx, mz))
				else signedRect(lift.rect :: { number }, mx, mz)
			mids[i] = d
			if d + CELL * 0.7072 + 2.01 + math.abs(lift.ragged or 0) <= 0 then
				full = math.max(full, lift.y)
			end
		end
		local out: { ShapeTypes.Lift } = {}
		for i, lift in lifts do
			local past = mids[i] - CELL * 0.7072 - 2.01 - math.abs(lift.ragged or 0)
			-- (with a blend per side the distance is scaled: `pick` alone tells)
			if lift.y > full and (past < lift.blend or lift.sides ~= nil) then
				table.insert(out, lift)
			end
		end
		return full, out
	end
	local function makeCell(cx: number, cz: number): Cell
		local k = key(cx, cz)
		local function boxed(list: { any }): { number }
			return pick(list, true, cx, cz, function(item: any): { number }
				return item.box
			end)
		end
		local function boxes(list: { { number } }): { number }
			return pick(list, true, cx, cz, function(b: any): { number }
				return b
			end)
		end
		local zones: { ShapeTypes.Zone } = pick(shape.zones, false, cx, cz, function(zone: any): { number }
			return grown(zone.rect, zone.blend)
		end)
		local amp = shape.detail.amp
		local whole = 0
		for _, zone in zones do
			local b = zone.rect
			if b[1] > cx * CELL or b[2] > cz * CELL or b[3] < (cx + 1) * CELL or b[4] < (cz + 1) * CELL then
				break
			end
			amp = lerp(amp, zone.amp, 1)
			whole += 1
		end
		if whole > 0 then
			zones = table.move(zones, whole + 1, #zones, 1, {})
		end
		local lift, lifts = liftsIn(
			cx,
			cz,
			pick(LIFTS, false, cx, cz, function(lift: any): { number }
				-- the edge wanders by 2 studs and `ragged` (liftAt: wobble, broad)
				local reach = lift.blend + 2 + math.abs(lift.ragged or 0)
				local sides = lift.sides
				if sides and lift.rect then
					local r, k = lift.rect, reach / lift.blend
					return { r[1] - sides[1] * k, r[2] - sides[2] * k, r[3] + sides[3] * k, r[4] + sides[4] * k }
				end
				return grown(if lift.poly then polyBox(lift.poly) else lift.rect, reach)
			end) :: any
		)
		local theme, themes, marshThemes = themesIn(cx, cz)
		local cell: Cell = {
			cx = cx,
			cz = cz,
			zones = zones,
			amp = amp,
			bare = false,
			cover = nil,
			passes = nil,
			lift = lift,
			lifts = lifts,
			hills = pick(HILLS, false, cx, cz, function(hill: any): { number }
				return round(hill.x, hill.z, math.max(hill.rx, hill.rz))
			end),
			ridges = boxed(ridges),
			plateaus = pick(plateaus, false, cx, cz, function(p: any): { number }
				return p.box
			end),
			gorges = boxed(gorges),
			basins = pick(BASINS, false, cx, cz, function(b: any): { number }
				return round(b.x, b.z, math.max(b.rx, b.rz))
			end),
			marshes = pick(shape.marshes, true, cx, cz, function(m: any): { number }
				return { m.x - m.rx * 1.6, m.z - m.rz * 1.6, m.x + m.rx * 1.6, m.z + m.rz * 1.6 }
			end),
			dunes = pick(DUNES, false, cx, cz, function(d: any): { number }
				return grown(d.rect, d.blend + (d.ragged or 0))
			end),
			mesas = boxes(mesaBoxes),
			spires = pick(SPIRES, true, cx, cz, function(sp: any): { number }
				return round(sp.x, sp.z, sp.r * 1.5)
			end),
			drylakes = pick(DRYLAKES, true, cx, cz, function(dl: any): { number }
				return round(dl.x, dl.z, math.max(dl.rx, dl.rz) * 1.3)
			end),
			peaks = pick(PEAKS, true, cx, cz, function(peak: any): { number }
				return round(peak.x, peak.z, peak.r * 1.3 + (peak.lean or 0))
			end),
			frozen = boxes(frozenBoxes),
			glaciers = boxed(glaciers),
			flats = pick(FLATS, true, cx, cz, function(flat: any): { number }
				return round(flat.x, flat.z, flat.r + flat.blend)
			end),
			lakes = boxes(lakeBoxes),
			pools = boxes(poolBoxes),
			ramps = pick(RAMPS, true, cx, cz, function(ramp: any): { number }
				local flat: { number } = {}
				for _, p in ramp.pts do
					table.insert(flat, p[1])
					table.insert(flat, p[2])
				end
				return grown(polyBox(flat), ramp.w / 2 + RAMP_SHOULDER + 1)
			end),
			patches = pick(shape.patches, false, cx, cz, function(patch: any): { number }
				local r = patch.r + 2 -- the edge wanders by 2 studs (surfaceAt)
				if patch.x2 and patch.z2 then
					return grown(polyBox({ patch.x, patch.z, patch.x2, patch.z2 }), r)
				end
				return round(patch.x, patch.z, r)
			end),
			roads = roadGrid[k],
			streams = streamGrid[k] ~= nil,
			rivers = riverGrid[k] ~= nil,
			cracks = crackGrid[k] ~= nil,
			crevasses = crevGrid[k] ~= nil,
			theme = theme,
			themes = themes,
			marshThemes = marshThemes,
		}
		local high = false
		for _, ri in cell.ridges do
			high = high or ridges[ri].src.noGroups == true
		end
		cell.bare = not (high or cell.rivers or cell.cracks or cell.crevasses)
			and #cell.dunes
					+ #cell.mesas
					+ #cell.spires
					+ #cell.drylakes
					+ #cell.peaks
					+ #cell.frozen
					+ #cell.glaciers
					+ #cell.pools
				== 0
		return cell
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
			cell = makeCell(cx, cz)
			cells[k] = cell :: Cell
		end
		lastCell = cell
		return cell :: Cell
	end

	-- Layers --------------------------------------------------------------------------------------------------

	-- S47: the highest lift at a point (benches, steps, highlands under the ridges)
	local function liftAt(cell: Cell, x: number, z: number): number
		if #cell.lifts == 0 then
			return cell.lift
		end
		local best = cell.lift
		local wobble = 4 * (fbm(x, z, 23, SEED + 33, 2) - 0.5)
		local broad = 2 * (fbm(x, z, 90, SEED + 34, 3) - 0.5)
		for _, lift in cell.lifts do
			if lift.y > best then
				local blend = lift.blend
				local d
				local sides = lift.sides
				if sides and lift.rect then
					-- a blend per side: the distance out of the rectangle scaled to `blend` side by side
					local r = lift.rect
					local tx = if x < r[1] then (r[1] - x) / sides[1] elseif x > r[3] then (x - r[3]) / sides[3] else 0
					local tz = if z < r[2] then (r[2] - z) / sides[2] elseif z > r[4] then (z - r[4]) / sides[4] else 0
					d = if tx > 0 or tz > 0 then math.sqrt(tx * tx + tz * tz) * blend else signedRect(r, x, z)
				else
					d = if lift.poly then (polygonDist(lift.poly, x, z)) else signedRect(lift.rect :: { number }, x, z)
				end
				d += wobble + broad * (lift.ragged or 0)
				if d < blend then
					local t = d / blend
					local w = if d <= 0 then 1 elseif lift.linear then 1 - t else 1 - smootherstep(t)
					best = math.max(best, lift.y * w)
				end
			end
		end
		return best
	end

	-- 2026-12-24 (perf/teren2: every column asks for these three): the noise of the row of columns being written, all at
	-- once (TerrainLayers.walked): its x, the z of the first, how many
	local swells: { number }, details: { number }, fines: { number } = {}, {}, {}
	local rowX, rowZ, rowN = math.huge, 0, 0
	local soloX, soloZ = math.huge, 0 -- the last column worked out on its own
	local SWELL, DETAIL, FINE = shape.swell, shape.detail, shape.fine
	local function baseHeight(cell: Cell, x: number, z: number): number
		local amp = cell.amp
		for _, zone in cell.zones do
			local w = softRect(zone.rect, zone.blend, x, z)
			if w > 0 then
				amp = lerp(amp, zone.amp, w)
			end
		end
		local lift = if #cell.lifts > 0 then liftAt(cell, x, z) else cell.lift
		local at = if x == rowX then (z - rowZ) * 0.25 + 1 else 0
		if at < 1 or at > rowN or at % 1 ~= 0 or rowZ + (at - 1) * 4 ~= z then
			local n = TerrainLayers.walked()
			-- (a land's seam asks its neighbour for the same edge point all along a row: a row is one from its second column)
			if n < 2 or x ~= soloX or z ~= soloZ + 4 then
				soloX, soloZ = x, z
				return lift
					+ SWELL.amp * fbm(x, z, SWELL.scale, SEED, 2)
					+ amp * fbm(x, z, DETAIL.scale, SEED + 1, 3)
					+ FINE.amp * fbm(x, z, FINE.scale, SEED + 2, 2)
			end
			TerrainLayers.fbmRow(swells, x, z, n, SWELL.scale, SEED, 2)
			TerrainLayers.fbmRow(details, x, z, n, DETAIL.scale, SEED + 1, 3)
			TerrainLayers.fbmRow(fines, x, z, n, FINE.scale, SEED + 2, 2)
			rowX, rowZ, rowN, at = x, z, n, 1
		end
		return lift + SWELL.amp * swells[at] + amp * details[at] + FINE.amp * fines[at]
	end

	local function hills(cell: Cell, x: number, z: number): number
		local add = 0
		for _, hill in cell.hills do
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

	-- Height the ridges add and the part of it from noGroups ridges (S47).
	local function ridgeAdd(cell: Cell, x: number, z: number): (number, number)
		local add, high = 0, 0
		for _, ri in cell.ridges do
			local r = ridges[ri]
			if inBox(r.box, x, z) then
				local d, _, si, t = TerrainLayers.nearest(r.line, x, z)
				local w = TerrainLayers.atSegment(r.ws, si, t)
				local steep = r.src.steep
				if steep then
					local a, b = r.line.pts[si], r.line.pts[si + 1]
					local cross = (b[1] - a[1]) * (z - a[2]) - (b[2] - a[2]) * (x - a[1])
					-- the left side of travel has a negative cross product with z pointing "down" the map
					local side = if cross < 0 then 1 else -1
					if side == steep then
						w = r.src.cliff or w * 0.25
					end
				end
				if d < w then
					local f = 1 - smoothstep(d / w)
					local sharp = r.src.sharp or 1
					if sharp ~= 1 then
						f = f ^ sharp
					end
					local crest = TerrainLayers.atSegment(r.hs, si, t)
					local src = r.src
					if src.jag or #r.cols > 0 then
						local s = arcAt(r.line, si, t)
						local jag = src.jag
						if jag then
							crest += jag.amp * (fbm(s, ri * 97, jag.wave, SEED + 120 + ri, 2) - 0.5) * 2
						end
						for _, col in r.cols do
							local off = math.abs(s - col.s)
							if off < col.width then
								crest -= col.depth * (1 - smoothstep(off / col.width))
							end
						end
					end
					local h = crest * f
					add += h
					if src.noGroups then
						high += h
					end
				end
			end
		end
		return add, high
	end

	-- Plateau weight 0..1 (1 on the top) and its height, for the strongest plateau at a point.
	local function plateauOf(cell: Cell, x: number, z: number): (number, number)
		local bestW, bestY = 0, 0
		for _, p in cell.plateaus do
			if inBox(p.box, x, z) then
				local src = p.src
				local d, cliff
				if src.poly then
					local i, t
					d, i, t = polygonDist(src.poly, x, z)
					if type(src.cliff) == "number" then
						cliff = src.cliff
					else
						local list = src.cliff :: { number }
						local n = #list
						cliff = lerp(list[i], list[i % n + 1], t)
					end
				else
					local e =
						TerrainLayers.ellipse(src.x or 0, src.z or 0, src.rx or 1, src.rz or 1, src.rot or 0, x, z)
					d = (e - 1) * ((src.rx or 1) + (src.rz or 1)) / 2
					cliff = src.cliff :: number
				end
				-- the edge line wanders a little, so the scarp is not ruled
				d += 4 * (fbm(x, z, 23, SEED + 31, 2) - 0.5)
				local w = if d <= 0 then 1 elseif d < cliff then 1 - smootherstep(d / cliff) else 0
				if w > bestW then
					bestW = w
					bestY = src.y + (src.noise or 0) * (fbm(x, z, 40, SEED + 32, 2) - 0.5) * 2
				end
			end
		end
		return bestW, bestY
	end

	-- Gorge: distance to the centre line, floor half-width, floor height, wall width (nil far away).
	local function gorgeAt(cell: Cell, x: number, z: number): (number?, number, number, number)
		local best: number?, bh, bf, bw = nil, 0, 0, 0
		for _, gi in cell.gorges do
			local g = gorges[gi]
			if inBox(g.box, x, z) then
				local d, _, si, t = TerrainLayers.nearest(g.line, x, z)
				local a, b = g.src.pts[si], g.src.pts[si + 1]
				local half = lerp(a.half, b.half, t) + 6 * (fbm(x, z, 26, SEED + 5 + gi, 2) - 0.5)
				if best == nil or d - half < (best :: number) - bh then
					best, bh, bf, bw = d, half, lerp(a.floor, b.floor, t), g.src.wall
				end
			end
		end
		return best, bh, bf, bw
	end

	local function basins(cell: Cell, x: number, z: number): (number, number)
		local sub, weight = 0, 0
		for _, b in cell.basins do
			local reach = math.max(b.rx, b.rz)
			if math.abs(x - b.x) < reach and math.abs(z - b.z) < reach then
				local d = TerrainLayers.ellipse(b.x, b.z, b.rx, b.rz, b.rot, x, z)
				if d < 1 then
					local w = smoothstep((1 - d) / (1 - b.flat))
					sub += b.depth * w
					weight = math.max(weight, w)
				end
			end
		end
		return sub, weight
	end

	-- Marsh weight 0..1 of one marsh (islands cut out), and of the strongest marsh with its index.
	local function oneMarsh(m: ShapeTypes.Marsh, mi: number, x: number, z: number): number
		if math.abs(x - m.x) > m.rx * 1.6 or math.abs(z - m.z) > m.rz * 1.6 then
			return 0
		end
		local e = TerrainLayers.ellipse(m.x, m.z, m.rx, m.rz, 0, x, z)
		e += m.ragged * (fbm(x, z, 60, SEED + 14 + mi, 2) - 0.5) * 2
		return 1 - smoothstep((e - (1 - m.edge)) / m.edge)
	end

	local function islandMask(m: ShapeTypes.Marsh, x: number, z: number): (number, number)
		local best, h = 0, 0
		for _, isl in m.islands or {} :: { ShapeTypes.Island } do
			local reach = isl.r + 12
			local dx, dz = x - isl.x, z - isl.z
			if math.abs(dx) < reach and math.abs(dz) < reach then
				local d = math.sqrt(dx * dx + dz * dz) + 5 * (fbm(x, z, 17, SEED + 41, 2) - 0.5)
				local w = if d <= isl.r then 1 elseif d < isl.r + 12 then 1 - smoothstep((d - isl.r) / 12) else 0
				if w > best then
					best, h = w, isl.h
				end
			end
		end
		return best, h
	end

	local function marshAt(x: number, z: number): (number, number)
		local best, bestI = 0, 0
		if #shape.marshes == 0 then
			return best, bestI
		end
		for _, mi in cellAt(x, z).marshes do
			local m = shape.marshes[mi]
			local w = oneMarsh(m, mi, x, z)
			if w > 0 then
				local cut = islandMask(m, x, z)
				w *= 1 - cut
			end
			if w > best then
				best, bestI = w, mi
			end
		end
		return best, bestI
	end

	local function marshWater(mi: number): number
		local m = shape.marshes[mi]
		return if m and m.water then m.water else LAKE
	end

	-- S46 layers ---------------------------------------------------------------------------------------------------

	-- Dune field: height added, the field's weight and its material.
	local function dunesAt(cell: Cell, x: number, z: number): (number, number, string)
		for _, d in cell.dunes do
			local ex, ez, ragged = x, z, d.ragged
			if ragged then
				ex += ragged * (fbm(x, z, 90, SEED + 54, 2) - 0.5) * 2
				ez += ragged * (fbm(x, z, 90, SEED + 55, 2) - 0.5) * 2
			end
			local w = softRect(d.rect, d.blend, ex, ez)
			if w > 0 then
				local b = math.rad(d.wind)
				local along = x * math.sin(b) - z * math.cos(b) + d.wander * (fbm(x, z, 170, SEED + 50, 2) - 0.5) * 2
				local u = along / d.wave
				local f = u - math.floor(u)
				local prof
				if f < d.valley then
					prof = 0
				elseif f < 1 - d.lee then
					prof = smoothstep((f - d.valley) / (1 - d.lee - d.valley))
				else
					prof = 1 - smoothstep((f - (1 - d.lee)) / d.lee)
				end
				local amp = d.height * (0.6 + 0.4 * fbm(x, z, 140, SEED + 52, 2))
				return amp * prof * w, w, d.material or "Sand"
			end
		end
		return 0, 0, ""
	end

	-- Body of a mesa over the ground `g`: its height (nil outside) and whether the point is on the flat top.
	local function mesaHeight(mi: number, x: number, z: number, g: number): (number?, boolean)
		local m = MESAS[mi]
		local d
		if m.poly then
			d = polygonDist(m.poly, x, z)
		else
			local rx, rz = m.rx or 1, m.rz or 1
			d = (TerrainLayers.ellipse(m.x or 0, m.z or 0, rx, rz, m.rot or 0, x, z) - 1) * (rx + rz) / 2
		end
		-- a ragged outline cut by gullies
		d += m.ragged * ((fbm(x, z, 23, SEED + 60 + mi, 2) - 0.5) * 2 + 0.6 * (fbm(x, z, 8, SEED + 61 + mi, 1) - 0.5) * 2)
		if d <= 0 then
			return m.top + 0.6 * (fbm(x, z, 15, SEED + 62, 2) - 0.5), true
		end
		local foot = g + m.skirtH
		if d < m.cliff then
			return lerp(m.top, foot, smootherstep(d / m.cliff)), false
		end
		local s = d - m.cliff
		if s < m.skirt then
			return g + m.skirtH * (1 - s / m.skirt) ^ 1.3, false
		end
		return nil, false
	end

	-- Body of a spire over the ground `g`: its height (nil outside) and whether the point is on its cap.
	local function spireHeight(si: number, x: number, z: number, g: number): (number?, boolean)
		local s = SPIRES[si]
		local dx, dz = x - s.x, z - s.z
		if math.abs(dx) > s.r * 1.5 or math.abs(dz) > s.r * 1.5 then
			return nil, false
		end
		local d = math.sqrt(dx * dx + dz * dz)
		local a = math.atan2(dz, dx)
		local wob = fbm(s.x + math.cos(a) * 40, s.z + math.sin(a) * 40, 11, SEED + 70 + si, 2)
		local rr = s.r * (0.8 + 0.4 * wob)
		local k = 1
		if s.lean and s.asym and d > 0.01 then
			local b = math.rad(s.lean)
			k = 1 + s.asym * (dx * math.sin(b) - dz * math.cos(b)) / d
		end
		local t = d * k / rr
		local top = s.top or 0.25
		local f
		if t <= top then
			f = 1
		elseif t < 1 then
			f = 0.1 + 0.9 * (1 - ((t - top) / (1 - top)) ^ 2.4)
		elseif t < 1.4 then
			f = 0.1 * (1 - (t - 1) / 0.4) ^ 2
		else
			return nil, false
		end
		return g + s.h * f, f > 0.86
	end

	local function crackAt(x: number, z: number): (number, number)
		local d, li = nearestIn(crackGrid, x, z)
		if li == 0 then
			return math.huge, 0
		end
		local half = CRACKS[li].width / 2 * (0.7 + 0.6 * fbm(x, z, 13, SEED + 80, 2))
		return d - half, li
	end

	local function dryAt(cell: Cell, x: number, z: number): (number, number, number)
		for _, i in cell.drylakes do
			local dl = DRYLAKES[i]
			local reach = math.max(dl.rx, dl.rz) * 1.3
			if math.abs(x - dl.x) < reach and math.abs(z - dl.z) < reach then
				local e = TerrainLayers.ellipse(dl.x, dl.z, dl.rx, dl.rz, dl.rot, x, z)
					+ 0.06 * (fbm(x, z, 50, SEED + 90 + i, 2) - 0.5) * 2
				if e < 1.25 then
					local edge = dryEdge[i]
					return 1 - smoothstep((e - (1 - edge)) / edge), e, i
				end
			end
		end
		return 0, math.huge, 0
	end

	-- S47 layers --------------------------------------------------------------------------------------------------

	-- Height a horn adds (faces meeting in ragged aretes; the summit leans).
	local function peakAdd(cell: Cell, x: number, z: number): number
		local add = 0
		for _, pi in cell.peaks do
			local p = PEAKS[pi]
			local reach = p.r * 1.3 + (p.lean or 0)
			if math.abs(x - p.x) < reach and math.abs(z - p.z) < reach then
				local b = math.rad(p.leanDir or 0)
				local cx, cz = p.x + (p.lean or 0) * math.sin(b), p.z - (p.lean or 0) * math.cos(b)
				-- the base stays round on the ground, the summit is pushed towards the lean
				local dx0, dz0 = x - p.x, z - p.z
				local k = math.clamp(1 - math.sqrt(dx0 * dx0 + dz0 * dz0) / p.r, 0, 1)
				local ox, oz = p.x + (cx - p.x) * k, p.z + (cz - p.z) * k
				local dx, dz = x - ox, z - oz
				local d = math.sqrt(dx * dx + dz * dz)
				local a = math.atan2(dz, dx) + pi * 1.3
				local n = math.max(p.faces, 3)
				local sector = 2 * math.pi / n
				local u = (a % sector) - sector / 2
				-- distance to the polygon's edge along this bearing: flat faces, sharp aretes at the corners
				local rr = p.r * math.cos(math.pi / n) / math.cos(u)
				rr *= 0.9 + 0.2 * fbm(ox + math.cos(a) * 50, oz + math.sin(a) * 50, 13, SEED + 140 + pi, 2)
				local t = d / rr
				if t < 1 then
					local f = (1 - t) ^ (p.sharp or 1.5)
					local rough = 0.08 * (fbm(x, z, 9, SEED + 141, 2) - 0.5) * 2
					add += p.h * f * (1 + rough)
				end
			end
		end
		return add
	end

	-- Wind at a point: bearing the wind blows towards (degrees), strength 0..1, gustiness 0..1.
	local function windAt(x: number, z: number): (number, number, number)
		local vx, vz, wsum, gust = 0, 0, 0, 0
		for _, w in WINDS do
			local weight
			if w.rect then
				weight = softRect(w.rect, w.blend, x, z)
			else
				local rx, rz = w.rx or 1, w.rz or 1
				local e = TerrainLayers.ellipse(w.x or 0, w.z or 0, rx, rz, 0, x, z)
				local past = (e - 1) * (rx + rz) / 2
				weight = if past <= 0 then 1 else 1 - smoothstep(past / w.blend)
			end
			if weight > 0 then
				local b = math.rad(w.dir)
				vx += weight * w.strength * math.sin(b)
				vz -= weight * w.strength * math.cos(b)
				gust += weight * w.gust
				wsum += weight
			end
		end
		if wsum <= 0 then
			return 90, 0, 0
		end
		vx, vz = vx / wsum, vz / wsum
		return math.deg(math.atan2(vx, -vz)) % 360, math.min(math.sqrt(vx * vx + vz * vz), 1), gust / wsum
	end

	-- Nearest frozen lake: signed distance to its shore (negative on the ice) and its index (0: none).
	local function frozenAt(cell: Cell, x: number, z: number): (number, number)
		local best, bi = math.huge, 0
		for _, i in cell.frozen do
			if inBox(frozenBoxes[i], x, z) then
				local d = frozenDist(i, x, z)
				if d < best then
					best, bi = d, i
				end
			end
		end
		return best, bi
	end

	-- Nearest ice hole: distance past its edge (negative in the water) and its frozen lake (0: none).
	local function holeAt(x: number, z: number): (number, number)
		local best, fi = math.huge, 0
		for li, f in holeOf do
			local lake = LAKES[li]
			local dx, dz = x - lake.x, z - lake.z
			if math.abs(dx) < lake.r + 8 and math.abs(dz) < lake.r + 8 then
				local d = math.sqrt(dx * dx + dz * dz) - lake.r + 0.5 * (fbm(x, z, 7, SEED + 133, 2) - 0.5) * 2
				if d < best then
					best, fi = d, f
				end
			end
		end
		return best, fi
	end

	-- Glacier ice over the ground `g`: surface (nil off the ice) and the moraine height added there. `lift` (the free
	-- edge's mountains) is added to the result later: a glacier `underRim` keeps its own surface, buried where the
	-- mountains rise over it.
	local function glacierAt(cell: Cell, x: number, z: number, g: number, lift: number): (number?, number)
		local surface: number? = nil
		local moraine = 0
		for _, gi in cell.glaciers do
			local gl = glaciers[gi]
			if inBox(gl.box, x, z) then
				local src = gl.src
				local d, _, si, t = TerrainLayers.nearest(gl.line, x, z)
				local pts = gl.line.pts
				local last = #pts - 1
				-- past the front: the overshoot along the last segment's axis and the distance beside that axis
				-- (the tongue ends in a wall across it, not in a half-disc)
				local over = 0
				if si == last and t >= 0.999 then
					local a, b = pts[last], pts[last + 1]
					local ux, uz = b[1] - a[1], b[2] - a[2]
					local len = math.sqrt(ux * ux + uz * uz)
					ux, uz = ux / len, uz / len
					over = (x - b[1]) * ux + (z - b[2]) * uz
					d = math.abs((x - b[1]) * uz - (z - b[2]) * ux)
				end
				local w = TerrainLayers.atSegment(gl.ws, si, t) * (0.92 + 0.16 * fbm(x, z, 47, SEED + 150 + gi, 2))
				local top = TerrainLayers.atSegment(gl.tops, si, t)
				local ice: number? = nil
				if d < w then
					local s = arcAt(gl.line, si, t)
					local body = top + src.bulge * (1 - (d / w) ^ 2)
					local reach = src.seracReach or 0
					if src.seracs and reach > 0 then
						local toFront = gl.line.length - s
						if toFront < reach then
							local k = 1 - toFront / reach
							body += (src.seracs :: number) * k * (fbm(x, z, 7, SEED + 152, 2) - 0.35) * 2
						end
					end
					ice = body
				elseif d < w + src.side then
					ice = lerp(top, g, smoothstep((d - w) / src.side))
				end
				if ice and over > 0 then
					ice = if over < src.front then lerp(ice :: number, g, smoothstep(over / src.front)) else nil
				end
				if ice and src.underRim then
					ice -= lift
				end
				if ice and ice > g + 0.4 and (surface == nil or ice > surface :: number) then
					surface = ice
				end
				local mw = src.moraineW or 0
				local mhMax = src.moraine or 0
				if mhMax > 0 and mw > 0 then
					-- distance past the ice's outline (sides and front, rounded corners)
					local ps, pf = d - (w + src.side), over - src.front
					local past = if over > 0
							and ps > 0
							and pf > 0
						then math.sqrt(ps * ps + pf * pf)
						elseif over > 0 then math.max(ps, pf)
						else ps
					local off = math.abs(past - mw * 0.4)
					if off < mw / 2 then
						local mh = mhMax * (1 - (off / (mw / 2)) ^ 2) * (0.7 + 0.6 * fbm(x, z, 19, SEED + 153, 2))
						moraine = math.max(moraine, mh)
					end
				end
			end
		end
		return surface, moraine
	end

	-- Nearest crevasse: distance past its lip (negative inside) and the depth of its floor here.
	local function crevasseAt(x: number, z: number): (number, number)
		local d, li, si, t = nearestIn(crevGrid, x, z)
		if li == 0 then
			return math.huge, 0
		end
		local c = CREVASSES[li]
		local line = crevLines[li]
		local s = arcAt(line, si, t)
		local half = c.width / 2 * (0.85 + 0.3 * fbm(x, z, 15, SEED + 160 + li, 2))
		local taper = c.depth / CREVASSE_RAMP
		local k = math.min(s, line.length - s) / taper
		for _, b in c.bridges or {} :: { number } do
			k = math.min(k, (math.abs(s - b) - BRIDGE_HALF) / taper)
		end
		return d - half, c.depth * math.clamp(k, 0, 1)
	end

	-- What the last call of `raw` found at its point (read by `sample` right after, never across points).
	local lastRock, lastCap, lastDune, lastDuneMat = false, "", 0, ""
	local lastDry, lastDryE, lastDryI, lastCrack, lastCrackI = 0, math.huge, 0, math.huge, 0
	local lastMountain, lastGlacier, lastMoraine, lastCrev = false, false, false, math.huge
	local lastFrozen, lastFrozenI, lastHole = math.huge, 0, math.huge
	-- 2026-12-24: and what `sample` would work out a second time: the plateau's and the basins' weight, the gorge, the
	-- strongest marsh (`marshAt`)
	local lastPlateau, lastBasin, lastMarsh, lastMarshI = 0, 0, 0, 0
	local lastBare = false -- the S46 and S47 ones all say "none"
	local lastGorge: number? = nil
	local lastGorgeHalf, lastGorgeWall = 0, 0

	-- 2026-12-08: the foothills, cliffs and mountains of the free edge (Logic/MapRim) are part of the raw ground (the
	-- flats of the portals in its canyons and of the cave mouths at its foot level them like any other ground)
	local rimConfig: MapRim.Config? = shape.rim
	if OPEN and rimConfig then
		-- the passes' canyons through the free edge, calm (no edge noise) along them
		local cfg = table.clone(rimConfig)
		local canyons = table.clone(cfg.canyons or {})
		local calm = table.clone(cfg.calm or {})
		for _, pass in PASSES do
			local c = pass.canyon(shape.map, OFFSET)
			if c then
				table.insert(canyons, c)
				for _, spot in pass.calm(shape.map, OFFSET) do
					table.insert(calm, spot)
				end
			end
		end
		cfg.canyons = canyons
		cfg.calm = calm
		rimConfig = cfg
	end
	local RIM: MapRim.Rim? = if rimConfig then MapRim.new(rimConfig) else nil
	local lastRim, lastRimX, lastRimZ = -math.huge, math.huge, math.huge
	local function rimAt(x: number, z: number): number
		if RIM == nil then
			return -math.huge
		end
		if x ~= lastRimX or z ~= lastRimZ then
			lastRim, lastRimX, lastRimZ = RIM.signed(x, z), x, z
		end
		return lastRim
	end

	-- Ground before flats, roads and water.
	local dryFloor: { number } = {}
	local function rawIn(cell: Cell, x: number, z: number, noDry: boolean?): number
		local bare = cell.bare
		local ra, high = 0, 0
		if #cell.ridges > 0 then
			ra, high = ridgeAdd(cell, x, z)
		end
		local h = baseHeight(cell, x, z) + (if #cell.hills > 0 then hills(cell, x, z) else 0) + ra
		if not (bare and lastBare) then
			lastBare = bare
			lastMountain, lastGlacier, lastMoraine, lastCrev = high > 4, false, false, math.huge
			lastFrozen, lastFrozenI, lastHole = math.huge, 0, math.huge
			lastRock, lastCap, lastDune, lastDuneMat = false, "", 0, ""
			lastDry, lastDryE, lastDryI, lastCrack, lastCrackI = 0, math.huge, 0, math.huge, 0
		end
		if #cell.peaks > 0 then
			local pk = peakAdd(cell, x, z)
			h += pk
			lastMountain = lastMountain or pk > 4
		end
		local pw, py = 0, 0
		if #cell.plateaus > 0 then
			pw, py = plateauOf(cell, x, z)
		end
		lastPlateau = pw
		if pw > 0 then
			h = lerp(h, py, pw)
		end
		if #cell.dunes > 0 then
			local add, w, mat = dunesAt(cell, x, z)
			h += add
			lastDune, lastDuneMat = w, mat
		end
		if #cell.mesas > 0 then
			local g = h
			for _, mi in cell.mesas do
				if inBox(mesaBoxes[mi], x, z) then
					local mh, onTop = mesaHeight(mi, x, z, g)
					if mh and mh > h - 0.01 then
						h = math.max(h, mh)
						lastRock = true
						lastCap = if onTop then MESAS[mi].cap or "" else ""
					end
				end
			end
		end
		if #cell.spires > 0 then
			local g = h
			for _, si in cell.spires do
				local sh, onCap = spireHeight(si, x, z, g)
				if sh and sh > h - 0.01 then
					h = math.max(h, sh)
					-- S47: tall spires count as mountains (no groups on them where they rise over 4 studs)
					lastMountain = lastMountain or sh - g > 4
					lastRock = true
					lastCap = if onCap then SPIRES[si].cap or CAP else ""
				end
			end
		end
		local d: number?, half, floor, wallW = nil, 0, 0, 0
		if #cell.gorges > 0 then
			d, half, floor, wallW = gorgeAt(cell, x, z)
		end
		lastGorge, lastGorgeHalf, lastGorgeWall = d, half, wallW
		if d then
			local wall = wallW + 3 * (fbm(x, z, 11, SEED + 6, 2) - 0.5)
			if d < half then
				h = floor + 0.9 * (fbm(x, z, 9, SEED + 7, 2) - 0.5)
			elseif d < half + wall then
				h = floor + (h - floor) * smootherstep((d - half) / wall)
			end
		end
		lastBasin = 0
		if #cell.basins > 0 then
			local sub, bw = basins(cell, x, z)
			lastBasin = bw
			h -= sub
		end
		lastMarsh, lastMarshI = 0, 0
		for _, mi in cell.marshes do
			local m = shape.marshes[mi]
			local mw = oneMarsh(m, mi, x, z)
			if mw > 0 then
				local target = m.level + m.amp * (fbm(x, z, m.scale, SEED + 9 + mi, 2) - 0.5) * 2
				local marshed = lerp(h, target, mw * m.strength)
				local cut, ih = islandMask(m, x, z)
				if cut > 0 then
					marshed = lerp(marshed, marshWater(mi) + ih, cut)
				end
				h = marshed
				local w = mw * (1 - cut)
				if w > lastMarsh then
					lastMarsh, lastMarshI = w, mi
				end
			end
		end
		if #cell.drylakes > 0 and not noDry then
			local w, e, i = dryAt(cell, x, z)
			if i > 0 then
				lastDry, lastDryE, lastDryI = w, e, i
				if w > 0 then
					h = lerp(h, dryFloor[i] + 0.3 * (fbm(x, z, 24, SEED + 91, 2) - 0.5), w)
				end
			end
		end
		-- the free edge's mountains (Logic/MapRim): added last, so the ice and the lakes rise with them
		local lift = if RIM then RIM.liftAt(x, z, rimAt(x, z)) else 0
		if bare then
			return h + lift
		end
		-- S47: glacier ice over the ground, moraines beside it, frozen lakes (flat ice, ice holes), crevasses
		if #cell.glaciers > 0 then
			local ice, moraine = glacierAt(cell, x, z, h, lift)
			if ice then
				h = ice
				lastGlacier = true
			elseif moraine > 0 then
				h += moraine
				lastMoraine = moraine > 0.8
			end
		end
		if #cell.frozen > 0 then
			local fd, fi = frozenAt(cell, x, z)
			if fi > 0 then
				local fl = FROZEN[fi]
				lastFrozen, lastFrozenI = fd, fi
				if fd <= 0 then
					h = fl.ice
					local hd, hf = holeAt(x, z)
					if hf > 0 then
						lastHole = hd
						if hd < 0 then
							h = fl.ice - math.min(fl.depth, 0.3 + -hd * 0.3)
						end
					end
				elseif fd < fl.shore then
					h = lerp(fl.ice + 0.25, h, smoothstep(fd / fl.shore))
				end
			end
		end
		if cell.crevasses then
			local cd, depth = crevasseAt(x, z)
			lastCrev = cd
			if cd < 0 and depth > 0 then
				-- a flat floor and steep walls about a quarter of the half-width wide
				local wall = 1 - smoothstep(math.clamp((cd + 3) / 3, 0, 1))
				h -= depth * wall
			end
		end
		if cell.cracks then
			local cd, ci = crackAt(x, z)
			lastCrack, lastCrackI = cd, ci
			if ci > 0 and cd < 3 then
				h -= CRACKS[ci].depth * (1 - smoothstep(math.max(cd, 0) / 3))
			end
		end
		return h + lift
	end
	local function raw(x: number, z: number, noDry: boolean?): number
		return rawIn(cellAt(x, z), x, z, noDry)
	end

	for i, dl in DRYLAKES do
		dryFloor[i] = dl.y or raw(dl.x, dl.z, true) - dl.depth
	end

	local flatTargets: { number } = {}
	for i, flat in FLATS do
		flatTargets[i] = flat.y or raw(flat.x, flat.z)
	end

	local function flats(cell: Cell, x: number, z: number, h: number): number
		for _, i in cell.flats do
			local flat = FLATS[i]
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

	-- 2026-12-25: measured relief under a landmark model (Data/Terrain/Types Stamp)
	local STAMPS: { ShapeTypes.Stamp } = shape.stamps or {}
	local function stamped(x: number, z: number, h: number): number
		for _, st in STAMPS do
			local fx, fz = (x - st.x - st.ox) / st.step, (z - st.z - st.oz) / st.step
			local nx, nz = st.nx, #st.heights // st.nx
			local edge = math.min(fx, fz, nx - 1 - fx, nz - 1 - fz)
			if edge > 0 then
				local i, k = math.min(math.floor(fx), nx - 2), math.min(math.floor(fz), nz - 2)
				local at = k * nx + i + 1
				local list = st.heights
				local a = lerp(list[at], list[at + 1], fx - i)
				local b = lerp(list[at + nx], list[at + nx + 1], fx - i)
				h = lerp(h, st.y + lerp(a, b, fz - k), smoothstep(math.min(1, edge * st.step / st.blend)))
			end
		end
		return h
	end

	-- 2026-12-08 (owner: walk into a cave, the portal in a hall inside): the rock over the walk-in caves' passages and
	-- halls (Logic/TunnelCover; World/Build.tunnel carves them)
	local COVER = TunnelCover.new(shape.map, function(x: number, z: number): number
		return flats(cellAt(x, z), x, z, raw(x, z))
	end, function(x: number, z: number): number
		return (fbm(x, z, 13, SEED + 77, 2) - 0.5) * 2
	end)

	local function preRoad(cell: Cell, x: number, z: number): number
		local h = rawIn(cell, x, z)
		if #cell.flats > 0 then
			h = flats(cell, x, z, h)
		end
		if #STAMPS > 0 then
			h = stamped(x, z, h)
		end
		local cover = cell.cover
		if cover == nil then
			cover = COVER.top(cell.cx * CELL, cell.cz * CELL, CELL) > -math.huge
			cell.cover = cover
		end
		return if cover then COVER.apply(x, z, h) else h
	end

	-- Road profiles: the ground along the centre line every STEP studs, averaged over +-24 studs and limited to
	-- ROAD_GRADE both ways.
	local roadProfiles: { { number } } = {}
	for li, line in roadLines do
		local n = math.floor(line.length / STEP) + 1
		local rawY = table.create(n, 0)
		for i = 1, n do
			local x, z = TerrainLayers.pointAt(line, (i - 1) * STEP)
			rawY[i] = preRoad(cellAt(x, z), x, z)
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

	-- Junctions: a road that starts or ends on another road takes that road's height there, blended over 40 studs.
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

	local function roadAt(x: number, z: number): (number, number, number, number)
		local d, li, si, t = nearestIn(roadGrid, x, z)
		if li == 0 then
			return math.huge, 0, 0, 0
		end
		return d, ROADS[li].width / 2, profileAt(roadProfiles[li], arcAt(roadLines[li], si, t)), li
	end

	local function roadWeight(d: number, half: number): number
		if d < half + 1 then
			return 1
		elseif d < half + ROAD_SHOULDER then
			return 1 - smoothstep((d - half - 1) / (ROAD_SHOULDER - 1))
		end
		return 0
	end

	-- (and the nearest road: distance, index; the distance of `roadAt`, for `sample`)
	local function roads(cell: Cell, x: number, z: number, h: number): (number, number, number)
		local list = cell.roads
		if not list then
			return h, math.huge, 0
		end
		local d1, l1, s1, t1 = math.huge, 0, 0, 0
		local d2, l2, s2, t2 = math.huge, 0, 0, 0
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
	for _, ramp in RAMPS do
		local pts: { { number } } = {}
		local ys: { number } = {}
		for _, p in ramp.pts do
			table.insert(pts, { p[1], p[2] })
			local cell = cellAt(p[1], p[2])
			table.insert(ys, p[3] or (roads(cell, p[1], p[2], preRoad(cell, p[1], p[2]))))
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

	local function rampAt(cell: Cell, x: number, z: number): (number, number, number)
		local best, bestHalf, bestY = math.huge, 0, 0
		for _, i in cell.ramps do
			local ramp = ramps[i]
			if ramp and inBox(ramp.box, x, z) then
				local d, _, si, t = TerrainLayers.nearest(ramp.line, x, z)
				if d < best then
					best, bestHalf, bestY = d, ramp.half, TerrainLayers.atSegment(ramp.ys, si, t)
				end
			end
		end
		return best, bestHalf, bestY
	end

	local function applyRamps(cell: Cell, x: number, z: number, h: number): number
		local d, half, y = rampAt(cell, x, z)
		if d < half then
			return y
		elseif d < half + RAMP_SHOULDER then
			return lerp(y, h, smoothstep((d - half) / RAMP_SHOULDER))
		end
		return h
	end

	local function lakeDist(cell: Cell, x: number, z: number): number
		local best = math.huge
		for _, i in cell.lakes do
			local lake = LAKES[i]
			if not holeOf[i] and inBox(lakeBoxes[i], x, z) then
				local d = math.sqrt((x - lake.x) ^ 2 + (z - lake.z) ^ 2) - lake.r
				if d < best then
					best = d
				end
			end
		end
		if best < shape.lakeShore + LAKE_RAGGED then
			best += LAKE_RAGGED * (fbm(x, z, 34, SEED + 13, 2) - 0.5) * 2
		end
		return best
	end

	local function lakes(h: number, d: number): number
		if d <= 0 then
			return math.min(h, LAKE - math.clamp(0.6 + -d * 0.16, 0, shape.lakeDepth))
		elseif d < shape.lakeShore then
			return math.min(h, lerp(LAKE + 0.35, h, smoothstep(d / shape.lakeShore)))
		end
		return h
	end

	local function preStream(x: number, z: number): number
		local cell = cellAt(x, z)
		local h = applyRamps(cell, x, z, (roads(cell, x, z, preRoad(cell, x, z))))
		return lakes(h, lakeDist(cell, x, z))
	end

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

	-- Water profiles of the streams.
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
				low =
					math.min(low, preStream(x - dz * reach, z + dx * reach), preStream(x + dz * reach, z - dx * reach))
			end
			level = math.min(level, low - 1.1)
			profile[i] = level
		end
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
		elseif string.sub(into, 1, 6) == "marsh:" then
			floorLevel = marshWater(tonumber(string.sub(into, 7)) or 1)
		elseif into == "fall" then
			floorLevel = -math.huge
		end
		for i = 1, n do
			profile[i] = math.max(profile[i], floorLevel)
		end
		for i = n - 1, 1, -1 do
			profile[i] = math.max(profile[i], profile[i + 1])
		end
		streamProfiles[si] = profile
	end

	-- Fords: the road dips to the water (0.4 over it) where it crosses a stream at a "ford" hint.
	for ri, rline in roadLines do
		local profile = roadProfiles[ri]
		for _, hint in shape.crossings do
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
							end
						end
					end
				end
			end
		end
	end

	local function streamAt(x: number, z: number): (number, number, number, number)
		local d, li, si, t = nearestIn(streamGrid, x, z)
		if li == 0 then
			return math.huge, 0, 0, 0
		end
		local s = arcAt(streamLines[li], si, t)
		return d, li, profileAt(streamProfiles[li], s), TerrainLayers.atSegment(STREAMS[li].widths, si, t) / 2
	end

	-- S46: lava. Pool shores, then the river profiles (like the streams: the lowest ground across the channel minus
	-- `sink`, never rising downstream, never under the pool it flows into; a river leaving a pool keeps its level
	-- while inside it).
	local function poolDist(i: number, x: number, z: number): number
		local p = POOLS[i]
		local e = TerrainLayers.ellipse(p.x, p.z, p.rx, p.rz, p.rot, x, z)
			+ 0.08 * (fbm(x, z, 29, SEED + 101 + i, 2) - 0.5) * 2
		return (e - 1) * (p.rx + p.rz) / 2
	end

	local function poolIndex(ref: string?, prefix: string): number?
		if ref and string.sub(ref, 1, #prefix) == prefix then
			return tonumber(string.sub(ref, #prefix + 1))
		end
		return nil
	end

	local riverProfiles: { { number } } = {}
	for ri, river in RIVERS do
		local line = riverLines[ri]
		local n = math.floor(line.length / STEP) + 1
		local profile = table.create(n, 0)
		local from = poolIndex(river.from, "pool:")
		local level = river.level
		for i = 1, n do
			local x, z, dx, dz = TerrainLayers.pointAt(line, (i - 1) * STEP)
			if not (from and POOLS[from] and poolDist(from, x, z) < 2) then
				local _, _, segI, t = TerrainLayers.nearest(line, x, z)
				local reach = TerrainLayers.atSegment(river.widths, segI, t) / 2 + 2
				local low = math.min(
					preStream(x, z),
					preStream(x - dz * reach, z + dx * reach),
					preStream(x + dz * reach, z - dx * reach)
				)
				level = math.min(level, low - river.sink)
			end
			profile[i] = level
		end
		local into = poolIndex(river.into, "pool:")
		if into and POOLS[into] then
			local floorLevel = POOLS[into].level
			for i = 1, n do
				profile[i] = math.max(profile[i], floorLevel)
			end
		end
		for i = n - 1, 1, -1 do
			profile[i] = math.max(profile[i], profile[i + 1])
		end
		riverProfiles[ri] = profile
	end

	-- Nearest lava: distance past its edge (negative inside), surface, kind, bank width, wall height, lift of a
	-- crust island.
	local function lavaAt(x: number, z: number): (number, number, string, number, number, number)
		local best, level, kind, bank, wall, lift = math.huge, 0, "", 0, 0, 0
		if #RIVERS > 0 then
			local d, li, si, t = nearestIn(riverGrid, x, z)
			if li > 0 then
				local r = RIVERS[li]
				local half = TerrainLayers.atSegment(r.widths, si, t) / 2 * (0.9 + 0.2 * fbm(x, z, 17, SEED + 100, 2))
				best = d - half
				level = profileAt(riverProfiles[li], arcAt(riverLines[li], si, t))
				kind, bank, wall = "river", r.bank, r.wall
			end
		end
		for _, i in cellAt(x, z).pools do
			local p = POOLS[i]
			if inBox(poolBoxes[i], x, z) then
				local pd = poolDist(i, x, z)
				if pd < best then
					best, level, bank, wall, lift = pd, p.level, p.bank, p.wall, 0
					kind = if p.crust then "crust" else "pool"
					if pd < 0 then
						for _, isl in p.islands or {} :: { ShapeTypes.Island } do
							local dd = math.sqrt((x - isl.x) ^ 2 + (z - isl.z) ^ 2)
								+ 4 * (fbm(x, z, 11, SEED + 102, 2) - 0.5)
							if dd < isl.r then
								kind, lift = "island", isl.h * smoothstep((isl.r - dd) / 5)
							end
						end
					end
				end
			end
		end
		return best, level, kind, bank, wall, lift
	end

	local T = {} :: Terrain
	T.map = areas.map
	T.open = OPEN
	T.shape = shape
	T.areas = areas
	T.VOXEL = RegionTerrain.VOXEL
	T.HALF = if RIM then RIM.config.half or math.ceil(RIM.half / 16) * 16 else RegionTerrain.HALF
	T.rim = RIM
	function T.inside(x: number, z: number, margin: number?): boolean
		return RIM == nil or RIM.inside(x, z, margin)
	end
	-- the highest ground on a 16-stud grid over the block (its edges included) and 12 studs of headroom
	-- (2026-12-24, perf/teren2: a block's edges are its neighbours' too: the heights of the last blocks are kept)
	local corners: { [number]: { [number]: number } } = {} -- by x, by z
	local cornerRows = 0
	function T.blockTop(x0: number, z0: number, side: number): number
		local top = -math.huge
		for i = 0, side, 16 do
			local x = x0 + i
			local row = corners[x]
			if not row then
				if cornerRows >= 16 then -- (a strip of blocks needs 5, its neighbour 4 more)
					table.clear(corners)
					cornerRows = 0
				end
				row = {}
				corners[x] = row
				cornerRows += 1
			end
			for k = 0, side, 16 do
				local h = row[z0 + k]
				if not h then
					h = T.height(x, z0 + k)
					row[z0 + k] = h
				end
				top = math.max(top, h)
			end
		end
		-- the rock over a walk-in cave peaks between the samples
		top = math.max(top, COVER.top(x0, z0, side))
		return math.ceil((top + 12) / 4) * 4
	end
	T.tunnelFloors = COVER.floors
	T.WALKABLE_SLOPE = RegionTerrain.WALKABLE_SLOPE
	T.MATERIALS = RegionTerrain.MATERIALS

	function T.sample(x: number, z: number, into: Info?): (number, Info)
		local cell = cellAt(x, z)
		local h, rd, rli = preRoad(cell, x, z), math.huge, 0
		if cell.roads then
			h, rd, rli = roads(cell, x, z, h)
		end
		local rhalf = if rli > 0 then ROADS[rli].width / 2 else 0
		local rimS = rimAt(x, z)
		local pw, bw, mw, mi = lastPlateau, lastBasin, lastMarsh, lastMarshI
		local pd, phalf, py = math.huge, 0, 0
		if #cell.ramps > 0 then
			pd, phalf, py = rampAt(cell, x, z)
			if pd < phalf then
				h = py
			elseif pd < phalf + RAMP_SHOULDER then
				h = lerp(py, h, smoothstep((pd - phalf) / RAMP_SHOULDER))
			end
		end
		local ld = math.huge
		if #cell.lakes > 0 then
			ld = lakeDist(cell, x, z)
			h = lakes(h, ld)
		end
		local gd, gHalf, gWall = lastGorge, lastGorgeHalf, lastGorgeWall
		local inGorge = gd ~= nil and gd < gHalf + gWall + 12
		local sd, sIndex, sw, shalf = math.huge, 0, 0, 0
		if cell.streams then
			sd, sIndex, sw, shalf = streamAt(x, z)
		end
		local depth = 0
		local iceTop: number? = nil
		local iceBed: number? = nil
		local hole: number? = nil
		if lastFrozenI > 0 and lastFrozen <= 0 then
			local fl = FROZEN[lastFrozenI]
			if lastHole < 0 then
				hole = fl.ice - 1
			else
				iceTop, iceBed = fl.ice, fl.ice - fl.depth
			end
		end
		if sIndex > 0 then
			local stream = STREAMS[sIndex]
			depth = depthAt(stream, x, z)
			if sd < shalf then
				h = math.min(h, sw + 0.2 - (depth + 0.2) * (1 - (sd / shalf) ^ 2))
				if stream.frozen then
					-- S47: a flat top of ice at the water level
					h = sw
					iceTop = sw
				end
			else
				local over = sd - shalf
				local target = if inGorge
						or stream.centreOnly
						or over >= VALLEY_REACH
					then math.huge
					else sw + 0.2 + over * VALLEY
				if over > VALLEY_REACH - VALLEY_FADE and target < h then
					target = lerp(target, h, smoothstep((over - VALLEY_REACH + VALLEY_FADE) / VALLEY_FADE))
				end
				if over < stream.bank then
					target = math.min(target, lerp(sw + 0.2, h, smoothstep(over / stream.bank)))
				end
				if rd < rhalf + ROAD_SHOULDER then
					local onRoad = if rd < rhalf + 1 then 1 else 1 - smoothstep((rd - rhalf - 1) / (ROAD_SHOULDER - 1))
					target = lerp(target, h, onRoad)
				end
				h = math.min(h, target)
			end
		end
		-- S46: lava fills its channels and pools (flat surface), low banks hold it, ground over the bank is cut
		local lavaD, lavaLevel, lavaKind, lavaBank, lavaWall, lift = math.huge, 0, "", 0, 0, 0
		if cell.rivers or #cell.pools > 0 then
			lavaD, lavaLevel, lavaKind, lavaBank, lavaWall, lift = lavaAt(x, z)
			if lavaKind ~= "" then
				if lavaD < 0 then
					h = lavaLevel + lift
				else
					h = math.min(h, lavaLevel + lavaWall + lavaD * 0.6)
					if lavaD < lavaBank then
						h = math.max(h, lavaLevel + lavaWall * (1 - smoothstep(lavaD / lavaBank)))
					end
				end
			end
		end
		local info: Info = into or ({} :: any)
		-- (a record filled again keeps the "none"s of the S46 and S47 layers from one bare cell to the next)
		if not (cell.bare and info.bare) then
			local crackGlow = lastCrackI > 0 and CRACKS[lastCrackI].glow
			local lavaAll = math.min(lavaD, if crackGlow then lastCrack else math.huge)
			if lavaKind == "island" then
				lavaAll = math.max(lavaAll, 0)
			end
			info.lava = lavaAll
			info.lavaD = lavaD
			info.lavaLevel = lavaLevel
			info.lavaKind = lavaKind
			info.lavaBank = lavaBank
			info.crack = lastCrack
			info.crackGlow = crackGlow
			info.rock = lastRock
			info.cap = lastCap
			info.dune = lastDune
			info.duneMat = lastDuneMat
			info.dry = lastDry
			info.dryE = lastDryE
			info.dryLake = lastDryI
			info.mountain = lastMountain
			info.glacier = lastGlacier
			info.moraine = lastMoraine
			info.crevasse = lastCrev
			info.frozen = lastFrozen
			info.iceBed = iceBed
			info.bedMat = if iceBed then "Ground" else nil
			info.hole = hole
			if into then
				info.bare = cell.bare
			end
		end
		info.rim = rimS
		info.ice = iceTop
		info.road = rd - rhalf
		info.roadMat = if rli > 0 then roadMats[rli] else "Ground"
		info.ramp = pd < phalf + 0.5
		info.rampD = pd - phalf
		info.stream = sIndex
		info.streamD = sd - shalf
		info.streamW = sw
		info.streamDepth = depth
		info.lake = ld
		info.marsh = mw
		info.marshWater = marshWater(mi)
		info.gorge = gd ~= nil and gd < gHalf + gWall + 2
		info.plateau = pw > 0.02
		info.basin = bw
		info.pass = nil
		info.passWater = nil
		return h, info
	end

	-- 2026-12-24: a record is 40 fields: the questions that only read it use one again and again (`spare`), `voxels` one
	-- two sets of them for all its blocks (POOLS)
	local spare: Info = {} :: any
	function T.height(x: number, z: number): number
		return (T.sample(x, z, spare))
	end

	-- Water surface over a column (nil when dry): streams (only as deep as their channel), lakes, marsh pools.
	local function waterOf(h: number, info: Info): number?
		if info.passWater then
			return info.passWater
		end
		if info.hole then
			return info.hole
		end
		if info.ice then
			return nil
		end
		if info.stream > 0 and info.streamD < STREAMS[info.stream].bank and h < info.streamW then
			if info.streamW - h <= info.streamDepth + 0.8 then
				return info.streamW
			end
		end
		if info.lake < shape.lakeShore and h < LAKE then
			return LAKE
		end
		if info.marsh > 0.02 and h < info.marshWater then
			return info.marshWater
		end
		return nil
	end

	function T.water(x: number, z: number): number?
		local h, info = T.sample(x, z, spare)
		return waterOf(h, info)
	end
	T.waterOf = waterOf -- 2026-12-08: the water over a sampled column (Logic/MapRelief reads one sample per pixel)

	function T.isWater(x: number, z: number): boolean
		return T.water(x, z) ~= nil
	end

	function T.slope(x: number, z: number, step: number?): number
		local s = step or 2
		local gx = (T.height(x + s, z) - T.height(x - s, z)) / (2 * s)
		local gz = (T.height(x, z + s) - T.height(x, z - s)) / (2 * s)
		return math.sqrt(gx * gx + gz * gz)
	end

	-- S46: distance past the edge of the nearest lava or glowing crack (math.huge on maps without them).
	function T.lavaDistance(x: number, z: number): number
		local best = math.huge
		if #RIVERS > 0 or #POOLS > 0 then
			best = (lavaAt(x, z))
		end
		if #CRACKS > 0 then
			local cd, ci = crackAt(x, z)
			if ci > 0 and CRACKS[ci].glow then
				best = math.min(best, cd)
			end
		end
		return best
	end

	-- Lava surface over a column (nil when there is no lava; crust islands are not lava).
	function T.lava(x: number, z: number): number?
		if #RIVERS == 0 and #POOLS == 0 then
			return nil
		end
		local d, level, kind = lavaAt(x, z)
		if d < 0 and kind ~= "island" then
			return level
		end
		return nil
	end

	function T.crackDistance(x: number, z: number): (number, boolean)
		if #CRACKS == 0 then
			return math.huge, false
		end
		local cd, ci = crackAt(x, z)
		return cd, ci > 0 and CRACKS[ci].glow
	end

	-- Dry, gentle ground at the point and 4 studs around it (S46: and LAVA_CLEARANCE from lava and glowing cracks).
	function T.walkable(x: number, z: number): boolean
		-- 2026-12-08: never in the cliffs of the free edge nor on their foot
		if RIM and not RIM.inside(x, z, 4) then
			return false
		end
		if T.isWater(x, z) then
			return false
		end
		if T.lavaDistance(x, z) < RegionTerrain.LAVA_CLEARANCE then
			return false
		end
		-- S47: never on a peak or a noGroups ridge, never in or by a crevasse
		if #CREVASSES > 0 and T.crevasseDistance(x, z) < RegionTerrain.CREVASSE_CLEARANCE then
			return false
		end
		if HIGH and T.mountainAt(x, z) then
			return false
		end
		for _, o in { { 0, 0 }, { 4, 0 }, { -4, 0 }, { 0, 4 }, { 0, -4 } } do
			if T.slope(x + o[1], z + o[2]) > RegionTerrain.WALKABLE_SLOPE then
				return false
			end
		end
		return true
	end

	-- No water of the terrain within `r` studs (two rings of 8 samples).
	function T.dryAround(x: number, z: number, r: number): boolean
		for _, d in { r * 0.5, r } do
			for i = 0, 7 do
				local a = i * math.pi / 4
				if T.isWater(x + math.cos(a) * d, z + math.sin(a) * d) then
					return false
				end
			end
		end
		return true
	end

	function T.marshWeight(x: number, z: number): number
		return (marshAt(x, z))
	end

	function T.themeAt(x: number, z: number): string
		local cell = cellAt(x, z)
		local only = cell.theme
		if only then
			return only
		end
		local j = shape.themeJitter
		local jx = x + j * (fbm(x, z, 37, SEED + 11, 2) - 0.5) * 2
		local jz = z + j * (fbm(x, z, 37, SEED + 12, 2) - 0.5) * 2
		if cell.marshThemes then
			local mw, mi = marshAt(jx, jz)
			if mw > 0.45 then
				local m = shape.marshes[mi]
				if m.theme then
					return m.theme
				end
			end
		end
		for _, theme in cell.themes do
			local r = theme.rect
			if jx >= r[1] and jx <= r[3] and jz >= r[2] and jz <= r[4] then
				return theme.theme
			end
		end
		return shape.defaultTheme
	end

	-- 2026-12-24 (the server's start: up to 45 rules of 22 conditions for every column): what a column's record says yes
	-- or no to (`rulesFor`) and its theme pick a short list of the rules that can still match, made once for each mix;
	-- `firstRule` asks the rest (slope, height, noise, wind) in the shape's order. The noise is worked out when a rule
	-- asks for it.
	type RuleList = {
		rules: { ShapeTypes.MaterialRule }, -- the ones the record lets through
		plain: { ShapeTypes.MaterialRule }, -- those before the first with a theme
		themed: boolean,
		byTheme: { [string]: { ShapeTypes.MaterialRule } }, -- the rest for a theme
	}
	-- the limits of a pair of range conditions, sorted; a value's place among them (even: on a limit, odd: between)
	local function limitsOf(low: string, high: string): { number }
		local out: { number } = {}
		for _, rule in shape.materialRules do
			for _, name in { low, high } do
				local v = (rule :: any)[name]
				if v and not table.find(out, v) then
					table.insert(out, v)
				end
			end
		end
		table.sort(out)
		return out
	end
	local RIM_LIMITS, LAVA_LIMITS = limitsOf("minRim", "maxRim"), limitsOf("minLava", "maxLava")
	local function placeOf(limits: { number }, v: number): number
		for i, limit in limits do
			if v < limit then
				return 2 * i - 1
			elseif v == limit then
				return 2 * i
			end
		end
		return 2 * #limits + 1
	end
	-- the place of the last value among a pair's limits and the limits round it: the next column's value mostly has the same
	type Place = { limits: { number }, low: number, high: number, place: number }
	local function placesOf(limits: { number }): Place
		return { limits = limits, low = math.huge, high = -math.huge, place = 0 }
	end
	local function placeIn(p: Place, v: number): number
		if v > p.low and v < p.high then
			return p.place
		end
		local limits = p.limits
		local place = placeOf(limits, v)
		if place % 2 == 1 then
			p.place = place
			p.low = limits[(place - 1) / 2] or -math.huge
			p.high = limits[(place + 1) / 2] or math.huge
		end
		return place
	end
	local RIM_PLACE, LAVA_PLACE = placesOf(RIM_LIMITS), placesOf(LAVA_LIMITS)
	-- (perf/teren2: most of the Duskwood's 39 rules ask for a slope): of a list of rules the ones that a column's slope and
	-- height let through, up to the first that asks for nothing more, by the places of both
	local SLOPE_LIMITS, Y_LIMITS = limitsOf("minSlope", "maxSlope"), limitsOf("minY", "maxY")
	local SLOPE_PLACE, Y_PLACE = placesOf(SLOPE_LIMITS), placesOf(Y_LIMITS)
	local sifted: { [{ ShapeTypes.MaterialRule }]: { [number]: { ShapeTypes.MaterialRule } } } = {}
	local function sift(rules: { ShapeTypes.MaterialRule }, h: number, deg: number): { ShapeTypes.MaterialRule }
		local byPlace = sifted[rules]
		if not byPlace then
			byPlace = {}
			sifted[rules] = byPlace
		end
		local k = placeIn(SLOPE_PLACE, deg) * 256 + (if #Y_LIMITS > 0 then placeIn(Y_PLACE, h) else 0)
		local known = byPlace[k]
		if known then
			return known
		end
		local out: { ShapeTypes.MaterialRule } = {}
		for _, rule in rules do
			if
				(rule.minSlope and deg < rule.minSlope)
				or (rule.maxSlope and deg > rule.maxSlope)
				or (rule.minY and h < rule.minY)
				or (rule.maxY and h > rule.maxY)
			then
				continue
			end
			table.insert(out, rule)
			if not (rule.minNoise or rule.maxNoise or rule.facing) then
				break
			end
		end
		byPlace[k] = out
		return out
	end
	local ruleLists: { [number]: RuleList } = {}
	local function rulesFor(info: Info): RuleList
		local rim = if #RIM_LIMITS > 0 then placeIn(RIM_PLACE, info.rim) else 0
		local lava = if #LAVA_LIMITS > 0 then placeIn(LAVA_PLACE, info.lava) else 0
		local k = (rim * 64 + lava) * 2048
			+ (if info.gorge then 1 else 0)
			+ (if info.plateau then 2 else 0)
			+ (if info.marsh > 0.3 then 4 else 0)
		if not info.bare then
			k += (if info.rock then 8 else 0) + (if info.dune > 0.5 then 16 else 0) + (if info.dry > 0.3 then 32 else 0) + (if info.glacier
				then 64
				else 0) + (if info.moraine then 128 else 0) + (if info.crevasse < 6 then 256 else 0) + (if info.frozen
					< 14
				then 512
				else 0) + (if info.mountain then 1024 else 0)
		end
		local known = ruleLists[k]
		if known then
			return known
		end
		local list: RuleList = { rules = {}, plain = {}, themed = false, byTheme = {} }
		for _, rule in shape.materialRules do
			if
				(rule.gorge ~= nil and rule.gorge ~= info.gorge)
				or (rule.plateau ~= nil and rule.plateau ~= info.plateau)
				or (rule.marsh ~= nil and rule.marsh ~= (info.marsh > 0.3))
				or (rule.minLava and info.lava < rule.minLava)
				or (rule.maxLava and info.lava > rule.maxLava)
				or (rule.rock ~= nil and rule.rock ~= info.rock)
				or (rule.dune ~= nil and rule.dune ~= (info.dune > 0.5))
				or (rule.drylake ~= nil and rule.drylake ~= (info.dry > 0.3))
				or (rule.glacier ~= nil and rule.glacier ~= info.glacier)
				or (rule.moraine ~= nil and rule.moraine ~= info.moraine)
				or (rule.crevasse ~= nil and rule.crevasse ~= (info.crevasse < 6))
				-- on the ice of a frozen lake or its shore band
				or (rule.ice ~= nil and rule.ice ~= (info.frozen < 14))
				or (rule.mountain ~= nil and rule.mountain ~= info.mountain)
				or (rule.minRim and info.rim < rule.minRim)
				or (rule.maxRim and info.rim > rule.maxRim)
			then
				continue
			end
			table.insert(list.rules, rule)
			if rule.theme then
				list.themed = true
			end
			if not list.themed then
				table.insert(list.plain, rule)
			end
		end
		ruleLists[k] = list
		return list
	end

	local function themeMatches(want: string | { string }, theme: string): boolean
		if type(want) == "string" then
			return want == theme
		end
		return table.find(want :: { string }, theme) ~= nil
	end

	local function themedRules(list: RuleList, theme: string): { ShapeTypes.MaterialRule }
		local known = list.byTheme[theme]
		if known then
			return known
		end
		local out: { ShapeTypes.MaterialRule } = {}
		for i = #list.plain + 1, #list.rules do
			local rule = list.rules[i]
			if not rule.theme or themeMatches(rule.theme, theme) then
				table.insert(out, rule)
			end
		end
		list.byTheme[theme] = out
		return out
	end

	-- S46: horizontal rock layers of the mesa and spire walls (rule material "@strata").
	local function strataAt(x: number, z: number, h: number): string
		local st = shape.strata
		if not st then
			return "Sandstone"
		end
		local f = (h + 1.2 * (fbm(x, z, 40, SEED + 112, 2) - 0.5)) / st.period
		f -= math.floor(f)
		for _, band in st.bands do
			if f >= band[2] and f < band[3] then
				return band[1]
			end
		end
		return st.base
	end

	-- the first of `rules` that the column's slope, height, noise and wind let through: its material
	-- the theme noise and the side to the wind of the column being painted (math.huge: not asked yet)
	local noiseX, noise = math.huge, 0
	local facingX, facing = math.huge, ""
	-- the ground rising along the wind faces it ("windward"); falling along it is the "lee"; "" on the flat and out of it
	local function facingAt(x: number, z: number): string
		local dir, strength = windAt(x, z)
		if strength < 0.15 then
			return ""
		end
		local b = math.rad(dir)
		local gx = (T.height(x + 3, z) - T.height(x - 3, z)) / 6
		local gz = (T.height(x, z + 3) - T.height(x, z - 3)) / 6
		local along = gx * math.sin(b) - gz * math.cos(b)
		return if along > 0.05 then "windward" elseif along < -0.05 then "lee" else ""
	end
	local function firstRule(
		rules: { ShapeTypes.MaterialRule },
		x: number,
		z: number,
		h: number,
		deg: number,
		info: Info
	): string?
		for _, rule in sift(rules, h, deg) do
			if rule.minNoise or rule.maxNoise then
				if noiseX ~= x then
					noiseX, noise = x, fbm(x, z, 31, SEED + 21, 3)
				end
				if rule.minNoise and noise < rule.minNoise then
					continue
				end
				if rule.maxNoise and noise > rule.maxNoise then
					continue
				end
			end
			if rule.facing then
				if facingX ~= x then
					facingX, facing = x, facingAt(x, z)
				end
				if facing ~= rule.facing then
					continue
				end
			end
			if rule.mat == "@strata" then
				return strataAt(x, z, h)
			elseif rule.mat == "@dune" then
				return if info.duneMat ~= "" then info.duneMat else "Sand"
			end
			return rule.mat
		end
		return nil
	end

	-- Surface material (first match wins): water beds, ramps, roads (their own material), stream banks and lake
	-- shores, painted patches, then the shape's material rules. S46: lava, crack bottoms and lava banks come before
	-- the roads, dry lake floors and mesa / spire caps after them.
	local function surfaceAt(x: number, z: number, h: number, slope: number, info: Info): string
		local n = fbm(x, z, 21, SEED + 20, 2)
		local water = waterOf(h, info)
		if water then
			return if n > 0.7 then "Ground" else "Mud"
		end
		-- S46: lava (cooling lakes: dark crust with glowing seams), its basalt banks, crack bottoms
		if info.lavaKind ~= "" then
			if info.lavaD < 0 then
				if info.lavaKind == "island" then
					return "Basalt"
				elseif info.lavaKind == "crust" then
					return if cellSeam(x, z, 10, SEED + 110) < 1.4 then "CrackedLava" else "Basalt"
				end
				return "CrackedLava"
			elseif info.lavaD < info.lavaBank * 0.6 then
				return "Basalt"
			end
		end
		if info.crack < 0 then
			return if info.crackGlow then "CrackedLava" else "Basalt"
		end
		-- S47: crevasse walls of glacier ice over a snowy floor, the ice of frozen lakes (cracks drawn in glacier
		-- blue) and streams
		if info.crevasse < 0 then
			return if slope < STEEP and info.crevasse < -2.5 then "Snow" else "Glacier"
		end
		if info.ice then
			if info.iceBed and cellSeam(x, z, 26, SEED + 170) < 0.5 then
				return "Glacier"
			end
			return "Ice"
		end
		if info.ramp then
			return "Ground"
		end
		if info.road < -0.6 + 1.6 * (n - 0.5) then
			return info.roadMat
		end
		-- S46: the floor of a dry lake (salt crust cracked into polygons) and its old waterline
		if info.dry > 0.55 and slope < STEEP then
			local dl = DRYLAKES[info.dryLake]
			local line = 1 - dryEdge[info.dryLake]
			if info.dryE > line - 0.05 and info.dryE < line + 0.07 then
				return dl.line or "Sand"
			end
			return if cellSeam(x, z, 15, SEED + 111) < 0.9 then dl.seam or "Ground" else dl.crust or "Concrete"
		end
		if info.cap ~= "" and slope < STEEP then
			return info.cap
		end
		if slope < STEEP then
			if info.stream > 0 and info.streamD < 2.5 then
				return if n < 0.6 then "Mud" else "Ground"
			end
			if info.lake < 4 and info.lake > -1 then
				return "Mud"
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
		end
		local deg = math.deg(math.atan(slope))
		noiseX, facingX = math.huge, math.huge
		local rules = rulesFor(info)
		local mat = firstRule(rules.plain, x, z, h, deg, info)
		if not mat and rules.themed then
			mat = firstRule(themedRules(rules, T.themeAt(x, z)), x, z, h, deg, info)
		end
		if mat then
			return mat
		end
		return FALLBACK
	end

	-- No decoration grass beside the roads and ramps (TerrainLayers.PATH_CLEAR), whatever the shape's rules paint.
	function T.materialAt(x: number, z: number, h: number, slope: number, info: Info): string
		return TerrainLayers.clearPaths(surfaceAt(x, z, h, slope, info), info.road, info.rampD)
	end

	function T.material(x: number, z: number): string
		local h, info = T.sample(x, z)
		return T.materialAt(x, z, h, T.slope(x, z, 2), info)
	end

	function T.voxels(
		x0: number,
		z0: number,
		nx: number,
		nz: number,
		yBottom: number,
		ny: number,
		palette: TerrainLayers.Palette?
	): TerrainLayers.Voxels
		return TerrainLayers.voxels(
			RegionTerrain.pooled(T.sample),
			T.materialAt :: any,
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

	local crossingCache: { Crossing }? = nil

	-- Where roads cross streams, with the bridge kind from the shape (nearest hint within 24 studs; "wood" without).
	function T.crossings(): { Crossing }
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
								local slen = math.sqrt(sx * sx + sz * sz)
								local sin = math.max(math.abs(rx * sz - rz * sx) / (len * slen), 0.4)
								local cos = math.abs(rx * sx + rz * sz) / (len * slen)
								local kind = "wood"
								for _, hint in shape.crossings do
									if (hint.x - x) ^ 2 + (hint.z - z) ^ 2 < 24 * 24 then
										kind = hint.kind
									end
								end
								local dupe = false
								for _, other in out do
									if (other.x - x) ^ 2 + (other.z - z) ^ 2 < 36 then
										dupe = true
									end
								end
								if not dupe then
									table.insert(out, {
										x = x,
										z = z,
										dirX = rx / len,
										dirZ = rz / len,
										span = (2 * (half + 1.5) + ROADS[ri].width * cos) / sin + 4,
										deck = profileAt(roadProfiles[ri], arcAt(rline, i, t)),
										water = profileAt(streamProfiles[si], arcAt(sline, k, u)),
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
		end
		-- S46: stone bridges where roads cross lava rivers (the span covers the lava and most of its banks)
		for ri, rline in roadLines do
			for li, lline in riverLines do
				local rp, lp = rline.pts, lline.pts
				for i = 1, #rp - 1 do
					local a, b = rp[i], rp[i + 1]
					for k = 1, #lp - 1 do
						local c, d = lp[k], lp[k + 1]
						local rx, rz = b[1] - a[1], b[2] - a[2]
						local sx, sz = d[1] - c[1], d[2] - c[2]
						local den = rx * sz - rz * sx
						if math.abs(den) > 1e-9 then
							local t = ((c[1] - a[1]) * sz - (c[2] - a[2]) * sx) / den
							local u = ((c[1] - a[1]) * rz - (c[2] - a[2]) * rx) / den
							if t >= -1e-6 and t <= 1 + 1e-6 and u >= -1e-6 and u <= 1 + 1e-6 then
								local x, z = a[1] + rx * t, a[2] + rz * t
								local len = math.sqrt(rx * rx + rz * rz)
								local river = RIVERS[li]
								local half = TerrainLayers.atSegment(river.widths, k, u) / 2 * 1.1 + river.bank * 0.5
								local slen = math.sqrt(sx * sx + sz * sz)
								local sin = math.max(math.abs(rx * sz - rz * sx) / (len * slen), 0.4)
								local cos = math.abs(rx * sx + rz * sz) / (len * slen)
								for _, other in out do
									if (other.x - x) ^ 2 + (other.z - z) ^ 2 < 36 then
										x = math.huge
									end
								end
								if x == math.huge then
									continue
								end
								table.insert(out, {
									x = x,
									z = z,
									dirX = rx / len,
									dirZ = rz / len,
									span = (2 * (half + 1.5) + ROADS[ri].width * cos) / sin + 4,
									deck = profileAt(roadProfiles[ri], arcAt(rline, i, t)),
									water = profileAt(riverProfiles[li], arcAt(lline, k, u)),
									kind = "stone",
									road = ri,
									stream = li,
									lava = true,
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

	function T.streamLevel(i: number, s: number): number
		return profileAt(streamProfiles[i], s)
	end

	function T.streamLine(i: number): TerrainLayers.Line
		return streamLines[i]
	end

	function T.roadLine(i: number): TerrainLayers.Line
		return roadLines[i]
	end

	function T.roadDistance(x: number, z: number): number
		local d, half = roadAt(x, z)
		return d - half
	end

	function T.streamDistance(x: number, z: number): number
		local d, li, _, half = streamAt(x, z)
		return if li == 0 then math.huge else d - half
	end

	function T.lakeDistance(x: number, z: number): number
		return lakeDist(cellAt(x, z), x, z)
	end

	function T.gorgeFloor(x: number, z: number): (boolean, number)
		local d, half, floor = gorgeAt(cellAt(x, z), x, z)
		return d ~= nil and d < half, floor
	end

	function T.plateauAt(x: number, z: number): (boolean, number)
		local w, y = plateauOf(cellAt(x, z), x, z)
		return w >= 1, y
	end

	function T.basinWeight(x: number, z: number): number
		local _, w = basins(cellAt(x, z), x, z)
		return w
	end

	function T.lavaLine(i: number): TerrainLayers.Line
		return riverLines[i]
	end

	function T.lavaLevel(i: number, s: number): number
		return profileAt(riverProfiles[i], s)
	end

	-- S47 queries -----------------------------------------------------------------------------------------------

	T.windAt = windAt

	-- Top of the ice of a frozen lake or stream (nil elsewhere and over an ice hole).
	function T.ice(x: number, z: number): number?
		if #FROZEN == 0 and #STREAMS == 0 then
			return nil
		end
		local _, info = T.sample(x, z)
		return info.ice
	end

	-- Distance past the lip of the nearest crevasse (negative inside; math.huge on maps without them).
	function T.crevasseDistance(x: number, z: number): number
		if #CREVASSES == 0 then
			return math.huge
		end
		return (crevasseAt(x, z))
	end

	function T.glacierAt(x: number, z: number): boolean
		raw(x, z)
		return lastGlacier
	end

	-- On a peak or a high (noGroups) ridge.
	function T.mountainAt(x: number, z: number): boolean
		raw(x, z)
		return lastMountain
	end

	function T.moraineAt(x: number, z: number): boolean
		raw(x, z)
		return lastMoraine
	end

	-- On a mesa or a spire (top, wall or scree).
	function T.rockAt(x: number, z: number): boolean
		raw(x, z)
		return lastRock
	end

	function T.duneWeight(x: number, z: number): number
		raw(x, z)
		return lastDune
	end

	function T.dryWeight(x: number, z: number): number
		raw(x, z)
		return lastDry
	end

	if OPEN then
		-- open world S1 prototype: the walked passes take over the ground near their corridors (world studs), with
		-- their own surface where they weigh more than half
		local OX, OZ = OFFSET.x, OFFSET.z
		local baseSample = T.sample
		local baseMaterial = T.materialAt
		function T.baseHeight(x: number, z: number): number
			return (baseSample(x, z, spare))
		end
		local function passesIn(cell: Cell): { PassTerrain.Pass }
			local x1, z1 = cell.cx * CELL + OX, cell.cz * CELL + OZ
			local passes = PassTerrain.weighing(PASSES, x1, z1, x1 + CELL, z1 + CELL)
			cell.passes = passes
			return passes
		end
		function T.sample(x: number, z: number, into: Info?): (number, Info)
			local h, info = baseSample(x, z, into)
			local cell = cellAt(x, z)
			local passes = cell.passes or passesIn(cell)
			if #passes > 0 then
				local over, w = PassTerrain.overlay(passes, x + OX, z + OZ, h)
				if w > 0 then
					info.pass = w
					h = over
					-- S2: a pass's river runs over its floor (the water the pass's own strip writes, Logic/PassGap)
					info.passWater = PassTerrain.waterOver(passes, x + OX, z + OZ, h)
				end
			end
			return h, info
		end
		function T.materialAt(x: number, z: number, h: number, slope: number, info: Info): string
			if info.pass and info.pass > 0.5 then
				local mat = PassTerrain.materialOver(PASSES, x + OX, z + OZ, h, slope)
				if mat then
					return mat
				end
			end
			return baseMaterial(x, z, h, slope, info)
		end
		-- the rim's walls in a pass's corridor, where the pass stands its own walls, go (S2: both ends alike, a pass
		-- may run out of this map's rim as well as into it)
		function T.passCut(segments: { { number } }): { { number } }
			-- a point in a pass's corridor between its walls' ends (10 studs in from both)
			local function covered(x: number, z: number): boolean
				for _, pass in PASSES do
					local walls = pass.shape.walls
					local s0, s1 = pass.at(walls.from), pass.at(walls.to)
					local d, s = pass.near(x + OX, z + OZ)
					if d < pass.halfAt(s) + walls.gap + 30 and s > s0 + 10 and s < s1 - 10 then
						return true
					end
				end
				return false
			end
			-- a segment goes only when it lies wholly in a corridor (both ends and its middle): one reaching out of
			-- it stays and meets the pass's walls where they begin (segments are up to 48 studs long)
			local out: { { number } } = {}
			for _, seg in segments do
				local gone = covered(seg[1], seg[2])
					and covered(seg[3], seg[4])
					and covered((seg[1] + seg[3]) / 2, (seg[2] + seg[4]) / 2)
				if not gone then
					table.insert(out, seg)
				end
			end
			return out
		end
	end

	return T
end

local cache: { [string]: Terrain } = {}
-- exp-bor (2026-12-17): layout forced per map by the tests (nil = the place's switch, Data/WorldLayout)
local forced: { [string]: boolean? } = {}

-- Height function of a shaped region (nil for maps without Data/Terrain/<map>), built once per map.
function RegionTerrain.get(mapId: string): Terrain?
	local cached = cache[mapId]
	if cached then
		return cached
	end
	local shape = Shapes.byMap[mapId]
	local areas = Areas.square[mapId]
	if not shape or not areas then
		return nil
	end
	local open = forced[mapId]
	if open == nil then
		open = WorldLayout.isOpen(mapId)
	end
	local terrain = RegionTerrain.new(shape, areas, { open = open })
	cache[mapId] = terrain
	return terrain
end

-- exp-bor (2026-12-17): tests build a map under the open-world layout (Lune never sees the place's switch): `on` true
-- / false forces it, nil goes back to the place's switch; the cached terrain is dropped either way (generators that
-- cache their own output, e.g. DuskwoodGen.reset, drop theirs too).
function RegionTerrain.forceLayout(mapId: string, on: boolean?)
	forced[mapId] = on
	cache[mapId] = nil
end

-- Whether a map has a shaped region terrain.
function RegionTerrain.has(mapId: string): boolean
	return Shapes.byMap[mapId] ~= nil
end

return RegionTerrain
