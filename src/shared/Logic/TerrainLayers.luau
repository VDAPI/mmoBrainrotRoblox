--!strict
--!native
--!optimize 2
-- Shared building blocks of the height-function terrains (S26): the starting city (Logic/TownTerrain) and the
-- Whispering Meadows (Logic/MeadowsTerrain). Pure, no Roblox API.
--   * smoothstep / smootherstep, the city's sine noise (unchanged formula) and a hashed value noise (fbm) that
--     does not repeat like the sines,
--   * polyline helpers (nearest point with arc length), soft rectangles and ellipses,
--   * `voxels`: turns height / material / water functions into the material and occupancy arrays of
--     Terrain:WriteVoxels (resolution 4). The city's voxels go through it with the same result as before.

local Steps = require("./Steps")

local TerrainLayers = {}

TerrainLayers.VOXEL = 4
-- Studio 2026-10-31 (raycasts on the written terrain): Roblox draws the surface of a filled column half a voxel above
-- the top its occupancies fill (each map stood 2.00 studs over its height function, so everything placed on the
-- function was 2 studs in the ground: house doors, stalls, lamps, landmarks). `voxels` fills the cells LIFT under the
-- heights and the water levels, so the drawn ground and water are the functions' own.
TerrainLayers.LIFT = TerrainLayers.VOXEL / 2

-- Terrain grass: Roblox grows its decoration grass (Terrain.Decoration, waist high, scripts cannot turn it off) on
-- Enum.Material.Grass only. Every height-function map keeps PATH_CLEAR studs beside its roads and ramps free of it,
-- so the blades never hide a path; the city uses no Grass at all (Logic/TownTerrain).
TerrainLayers.PATH_CLEAR = 6
TerrainLayers.NO_DECOR_GRASS = "LeafyGrass" -- the grass material without decoration that replaces Grass there
-- Audit 2026-10-21: the strip has to look like the Grass beside it. Its material is tinted like that map's Grass
-- (Data/MapLooks `terrainColors`, tests/meadowsterrain.spec), so a map that paints LeafyGrass on purpose in its own
-- darker colour (the Meadows' forest floor and patches) gives its painter another material here (`verge`).

-- W31 (Studio: the waist-high decoration grass grew over the painted arch's base step at the Smugglers' Hideout): no
-- Grass within PORTAL_CLEAR studs of a portal either (the arch's real footprint reaches 13.3 from its middle,
-- Data/Portals.ARCH.model).
TerrainLayers.PORTAL_CLEAR = 18

-- `material` with Grass swapped for `verge` (default NO_DECOR_GRASS) when the column lies within PORTAL_CLEAR studs of
-- one of `spots` ({x, z}).
function TerrainLayers.clearPortals(
	material: string,
	x: number,
	z: number,
	spots: { { number } },
	verge: string?
): string
	if material ~= "Grass" then
		return material
	end
	local r2 = TerrainLayers.PORTAL_CLEAR * TerrainLayers.PORTAL_CLEAR
	for _, s in spots do
		if (x - s[1]) ^ 2 + (z - s[2]) ^ 2 < r2 then
			return verge or TerrainLayers.NO_DECOR_GRASS
		end
	end
	return material
end

-- `material` with Grass swapped for `verge` (default NO_DECOR_GRASS) when the column lies within PATH_CLEAR studs
-- past the edge of a road (`roadD`) or ramp (`rampD`), both measured from the edge (negative on the road).
function TerrainLayers.clearPaths(material: string, roadD: number, rampD: number?, verge: string?): string
	if material ~= "Grass" then
		return material
	end
	local clear = TerrainLayers.PATH_CLEAR
	if roadD < clear or (rampD or math.huge) < clear then
		return verge or TerrainLayers.NO_DECOR_GRASS
	end
	return material
end

function TerrainLayers.smoothstep(t: number): number
	t = math.clamp(t, 0, 1)
	return t * t * (3 - 2 * t)
end

function TerrainLayers.smootherstep(t: number): number
	t = math.clamp(t, 0, 1)
	return t * t * t * (t * (t * 6 - 15) + 10)
end

function TerrainLayers.lerp(a: number, b: number, t: number): number
	return a + (b - a) * t
end

-- Smooth deterministic noise from sines, about 0..1 (the city's formula since S21; do not change it).
function TerrainLayers.sineNoise(x: number, z: number, seed: number): number
	return 0.5
		+ 0.22 * math.sin(0.9 * x + seed * 1.3) * math.cos(0.8 * z - seed * 0.7)
		+ 0.18 * math.sin(0.53 * (x + z) + seed * 2.1)
		+ 0.1 * math.cos(1.7 * x - 1.1 * z + seed)
end

-- Stable pseudo-random 0..1 for a lattice point.
local function hash(ix: number, iz: number, seed: number): number
	local n = math.sin(ix * 127.1 + iz * 311.7 + seed * 74.7) * 43758.5453
	return n - math.floor(n)
end
TerrainLayers.hash = hash

-- Value noise 0..1 with smooth (quintic) interpolation between lattice points one unit apart.
function TerrainLayers.valueNoise(x: number, z: number, seed: number): number
	local ix, iz = math.floor(x), math.floor(z)
	local fx, fz = x - ix, z - iz
	local ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
	local uz = fz * fz * fz * (fz * (fz * 6 - 15) + 10)
	local a = hash(ix, iz, seed)
	local b = hash(ix + 1, iz, seed)
	local c = hash(ix, iz + 1, seed)
	local d = hash(ix + 1, iz + 1, seed)
	return a + (b - a) * ux + (c - a) * uz + (a - b - c + d) * ux * uz
end

-- 2026-12-24 (the server's start: noise was most of a column's cost): what `fbm` remembers of a layer (a scale and a
-- seed), per octave: the lattice cells it read last and the x it was asked for last (a writer walks along z, 4 studs at a
-- time), so most columns work out no sine. The values are `valueNoise`'s to the last bit (tests/terrainprint.spec).
type Octave = {
	px: number, -- the last x in lattice units, its cell and its weight
	ix: number,
	ux: number,
	-- the last cell: { ix, iz, a, b - a, c - a, a - b - c + d, b, c, d } (`valueNoise`'s corners)
	cell: { number },
	cells: { [number]: { number } }, -- by its place in 4 x 16
	-- the z of a block's columns in lattice units (`rowOf`; every row of a block asks for the same ones): the first
	-- z, how many, their cells and weights
	z0: number,
	zn: number,
	izs: { number },
	uzs: { number },
	runs: { number }, -- the last of the columns from this one on that lie in the same cell
}
type Layer = {
	scale: number,
	seed: number,
	octaves: { Octave },
	x: number, -- the last point worked out on its own
	z: number,
	-- the row worked out ahead (`rowOf`): its x, the z of its first value, how many values, how many octaves
	rowX: number,
	rowZ: number,
	rowN: number,
	rowOctaves: number,
	row: { number },
}
local MAX_LAYERS = 256 -- (caves have many seeds: past this the layers start over)
local layers: { [number]: Layer } = {}
local layerCount = 0

local function layerOf(key: number, scale: number, seed: number): Layer
	if layerCount >= MAX_LAYERS then
		table.clear(layers)
		layerCount = 0
	end
	layerCount += 1
	local layer: Layer = {
		scale = scale,
		seed = seed,
		octaves = {},
		x = math.huge,
		z = 0,
		rowX = math.huge,
		rowZ = 0,
		rowN = 0,
		rowOctaves = 0,
		row = {},
	}
	layers[key] = layer
	return layer
end

local function octaveOf(layer: Layer, i: number): Octave
	local octave: Octave = {
		px = math.huge,
		ix = 0,
		ux = 0,
		cell = { math.huge, 0, 0, 0, 0, 0 },
		cells = {},
		z0 = 0,
		zn = 0,
		izs = {},
		uzs = {},
		runs = {},
	}
	layer.octaves[i] = octave
	return octave
end

local function cellOf(octave: Octave, ix: number, iz: number, seed: number): { number }
	local slot = ix % 4 * 16 + iz % 16 + 1
	local cell = octave.cells[slot]
	if not cell or cell[1] ~= ix or cell[2] ~= iz then
		-- (perf/teren2: a writer comes from the cells north and west of it: only one corner is new)
		local a, b, c
		local cells = octave.cells
		local north = cells[ix % 4 * 16 + (iz - 1) % 16 + 1]
		if north and north[1] == ix and north[2] == iz - 1 then
			a, b = north[8], north[9]
		end
		local west = cells[(ix - 1) % 4 * 16 + iz % 16 + 1]
		if west and west[1] == ix - 1 and west[2] == iz then
			a, c = west[7], west[9]
		end
		a = a or hash(ix, iz, seed)
		b = b or hash(ix + 1, iz, seed)
		c = c or hash(ix, iz + 1, seed)
		local d = hash(ix + 1, iz + 1, seed)
		cell = { ix, iz, a, b - a, c - a, a - b - c + d, b, c, d }
		if slot == slot then -- (not for a point at infinity)
			octave.cells[slot] = cell :: { number }
		end
	end
	octave.cell = cell :: { number }
	return cell :: { number }
end

-- 2026-12-24 (perf/teren2): how many columns, VOXEL studs apart along z, `voxels` still walks from the one it asks about
-- now (itself included; 0: nobody walks a row), and whether it asks for their materials (else their heights).
local ahead = 0
local painting = false

-- The noise of a layer at `n` points 4 studs apart along z from (x, z), into `row`: `fbm`'s own sum in the same order,
-- without its call, its look-ups and the cell's weights for every point.
local function rowOf(layer: Layer, row: { number }, x: number, z: number, n: number, octaves: number)
	local list = layer.octaves
	local seed = layer.seed
	local amp, norm, f = 1, 0, 1 / layer.scale
	for i = 1, octaves do
		local octave = list[i] or octaveOf(layer, i)
		local px = x * f + i * 17.3
		local ix = math.floor(px)
		local fx = px - ix
		local ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
		local izs, uzs, runs = octave.izs, octave.uzs, octave.runs
		local skip = (z - octave.z0) * 0.25 -- (whole: both on the row's 4-stud steps, or made anew)
		if skip < 0 or skip + n > octave.zn or skip % 1 ~= 0 or octave.z0 + skip * 4 ~= z then
			local shift = i * 9.1
			for k = 1, n do
				local pz = (z + 4 * (k - 1)) * f - shift
				local iz = math.floor(pz)
				local fz = pz - iz
				izs[k], uzs[k] = iz, fz * fz * fz * (fz * (fz * 6 - 15) + 10)
			end
			local last = n
			for k = n, 1, -1 do
				if izs[k] ~= izs[last] then
					last = k
				end
				runs[k] = last
			end
			octave.z0, octave.zn = z, n
			skip = 0
		end
		norm += amp
		local k = skip + 1
		local to = skip + n
		while k <= to do
			local iz = izs[k]
			local cell = octave.cell
			if cell[2] ~= iz or cell[1] ~= ix then
				cell = cellOf(octave, ix, iz, seed + i * 13)
			end
			local a, b, c = cell[3] + cell[4] * ux, cell[5], cell[6] * ux
			local stop = runs[k]
			if stop > to then
				stop = to
			end
			if i == 1 then
				for m = k, stop do
					local uz = uzs[m]
					row[m - skip] = a + b * uz + c * uz
				end
			else
				for m = k, stop do
					local uz = uzs[m]
					row[m - skip] += amp * (a + b * uz + c * uz)
				end
			end
			k = stop + 1
		end
		amp *= 0.5
		f *= 2
	end
	if octaves > 1 then
		for k = 1, n do
			row[k] /= norm
		end
	end
end

-- How many columns 4 studs apart along z a height function will be asked for from this one on (0: not known; a painter
-- asks for single heights beside its column), and the noise of that many at once (Logic/RegionTerrain's base height).
function TerrainLayers.walked(): number
	return if painting then 0 else ahead
end
function TerrainLayers.fbmRow(
	row: { number },
	x: number,
	z: number,
	n: number,
	scale: number,
	seed: number,
	octaves: number
)
	local key = scale * 4096 + seed
	local layer = layers[key]
	if not layer or layer.scale ~= scale or layer.seed ~= seed then
		layer = layerOf(key, scale, seed)
	end
	rowOf(layer, row, x, z, n, octaves)
end

-- Fractal value noise 0..1: `octaves` layers, each twice as fine and half as strong. `scale` = studs per lattice
-- cell of the first octave.
function TerrainLayers.fbm(x: number, z: number, scale: number, seed: number, octaves: number?): number
	local key = scale * 4096 + seed
	local layer = layers[key]
	if not layer or layer.scale ~= scale or layer.seed ~= seed then
		layer = layerOf(key, scale, seed)
	end
	local count = octaves or 3
	if layer.rowX == x and layer.rowOctaves == count then
		local k = (z - layer.rowZ) * 0.25
		local value = if k < layer.rowN then layer.row[k + 1] else nil
		if value and layer.rowZ + k * 4 == z then
			return value
		end
	end
	if ahead > 1 and layer.x == x and layer.z == z - 4 then
		-- the second column in a row that asks: the rest of the row will too
		rowOf(layer, layer.row, x, z, ahead, count)
		layer.rowX, layer.rowZ, layer.rowN, layer.rowOctaves = x, z, ahead, count
		return layer.row[1]
	end
	layer.x, layer.z = x, z
	local list = layer.octaves
	local total, amp, norm = 0, 1, 0
	local f = 1 / scale
	for i = 1, count do
		-- valueNoise(x * f + i * 17.3, z * f - i * 9.1, seed + i * 13)
		local octave = list[i] or octaveOf(layer, i)
		local px, pz = x * f + i * 17.3, z * f - i * 9.1
		local ix, ux
		if octave.px == px then
			ix, ux = octave.ix, octave.ux
		else
			ix = math.floor(px)
			local fx = px - ix
			ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
			octave.px, octave.ix, octave.ux = px, ix, ux
		end
		local iz = math.floor(pz)
		local fz = pz - iz
		local cell = octave.cell
		if cell[2] ~= iz or cell[1] ~= ix then
			cell = cellOf(octave, ix, iz, seed + i * 13)
		end
		local uz = fz * fz * fz * (fz * (fz * 6 - 15) + 10)
		total += amp * (cell[3] + cell[4] * ux + cell[5] * uz + cell[6] * ux * uz)
		norm += amp
		amp *= 0.5
		f *= 2
	end
	return total / norm
end

-- Distance from (x, z) to segment a-b and the segment parameter t (0..1) of the nearest point.
function TerrainLayers.segDist(ax: number, az: number, bx: number, bz: number, x: number, z: number): (number, number)
	local vx, vz = bx - ax, bz - az
	local len2 = vx * vx + vz * vz
	local t = 0
	if len2 > 0 then
		t = math.clamp(((x - ax) * vx + (z - az) * vz) / len2, 0, 1)
	end
	local nx, nz = ax + vx * t, az + vz * t
	return math.sqrt((x - nx) ^ 2 + (z - nz) ^ 2), t
end

-- Distance outside an axis-aligned rectangle { x1, z1, x2, z2 } (0 inside).
function TerrainLayers.rectDist(rect: { number }, x: number, z: number): number
	local dx = math.max(rect[1] - x, 0, x - rect[3])
	local dz = math.max(rect[2] - z, 0, z - rect[4])
	return math.sqrt(dx * dx + dz * dz)
end

-- 1 inside the rectangle, falling smoothly to 0 at `blend` studs outside.
function TerrainLayers.softRect(rect: { number }, blend: number, x: number, z: number): number
	local d = TerrainLayers.rectDist(rect, x, z)
	if d <= 0 then
		return 1
	end
	return 1 - TerrainLayers.smoothstep(d / blend)
end

-- Normalised distance from an ellipse centre (1 on its outline), rotated by `rot` degrees.
function TerrainLayers.ellipse(
	cx: number,
	cz: number,
	rx: number,
	rz: number,
	rot: number,
	x: number,
	z: number
): number
	local r = math.rad(rot)
	local c, s = math.cos(r), math.sin(r)
	local dx, dz = x - cx, z - cz
	local u = (dx * c + dz * s) / rx
	local v = (-dx * s + dz * c) / rz
	return math.sqrt(u * u + v * v)
end

-- Polyline sampled for fast nearest-point queries: points { {x, z} }, cumulative arc length, bounding box.
export type Line = {
	pts: { { number } },
	along: { number }, -- arc length at every point
	length: number,
	box: { number }, -- x1, z1, x2, z2
}

function TerrainLayers.line(pts: { { number } }): Line
	local along = { 0 }
	local box = { math.huge, math.huge, -math.huge, -math.huge }
	for i, p in pts do
		if i > 1 then
			local q = pts[i - 1]
			along[i] = along[i - 1] + math.sqrt((p[1] - q[1]) ^ 2 + (p[2] - q[2]) ^ 2)
		end
		box[1], box[2] = math.min(box[1], p[1]), math.min(box[2], p[2])
		box[3], box[4] = math.max(box[3], p[1]), math.max(box[4], p[2])
	end
	return { pts = pts, along = along, length = along[#along], box = box }
end

-- Flat {x1, z1, x2, z2, ...} -> { {x, z} }.
function TerrainLayers.pairs(flat: { number }): { { number } }
	local out = {}
	for i = 1, #flat - 1, 2 do
		table.insert(out, { flat[i], flat[i + 1] })
	end
	return out
end

-- Nearest point of a polyline: distance, arc length there, segment index and parameter.
function TerrainLayers.nearest(line: Line, x: number, z: number): (number, number, number, number)
	local best, bestI, bestT = math.huge, 0, 0
	local pts = line.pts
	local b = pts[1]
	-- (`segDist` of every segment, written out: 2026-12-24)
	for i = 1, #pts - 1 do
		local a = b
		b = pts[i + 1]
		local ax, az = a[1], a[2]
		local vx, vz = b[1] - ax, b[2] - az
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
	end
	if bestI == 0 then
		return best, 0, 1, 0
	end
	local along = line.along
	return best, along[bestI] + (along[bestI + 1] - along[bestI]) * bestT, bestI, bestT
end

-- Point at arc length `s` of a polyline, with the unit direction there.
function TerrainLayers.pointAt(line: Line, s: number): (number, number, number, number)
	local pts = line.pts
	local along = line.along
	s = math.clamp(s, 0, line.length)
	for i = 1, #pts - 1 do
		if s <= along[i + 1] or i == #pts - 1 then
			local a, b = pts[i], pts[i + 1]
			local seg = along[i + 1] - along[i]
			local t = if seg > 0 then (s - along[i]) / seg else 0
			local dx, dz = b[1] - a[1], b[2] - a[2]
			local len = math.max(1e-6, math.sqrt(dx * dx + dz * dz))
			return a[1] + dx * t, a[2] + dz * t, dx / len, dz / len
		end
	end
	local p = pts[#pts]
	return p[1], p[2], 1, 0
end

-- Value of a per-point list at a segment index and parameter (widths, heights along a polyline).
function TerrainLayers.atSegment(values: { number }, i: number, t: number): number
	local a = values[i]
	local b = values[i + 1] or a
	return a + (b - a) * t
end

-- Whether the cells of a column with ground `h` and water `level` show the water when filled `lift` under them: the
-- cell the surface cuts is water when the ground fills less than half of it (and the water at least an eighth), else
-- the full cell under it, when that one is water.
local function shows(h: number, level: number, lift: number): boolean
	local V = TerrainLayers.VOXEL
	local top, wet = h - lift, level - lift
	local bottom = V * math.floor(wet / V)
	return (top < bottom + V / 2 and wet - bottom >= V / 8) or top < bottom - V / 2
end

-- 2026-10-31: the ground fill of a wet column (drawn heights `h`, `level`), LIFT under the ground or lower. The lift
-- moved every water surface half a cell against the grid; a column whose water the cells showed before the lift (a
-- pond's shallow rim) keeps it: its ground stops at the cell that carries the water.
local function wetTop(h: number, level: number): number
	local V, LIFT = TerrainLayers.VOXEL, TerrainLayers.LIFT
	local top = h - LIFT
	if shows(h, level, LIFT) or not shows(h, level, 0) then
		return top
	end
	local wet = level - LIFT
	local bottom = V * math.floor(wet / V)
	return math.min(top, if wet - bottom >= V / 8 then bottom else bottom - V)
end

-- 2026-12-08 (owner: the pond under the Bear Ravine waterfall "pobugowane"): the voxel water never flows, so the
-- water at the edge of a drop (a waterfall's lip) stood over it as a sheer wall of water. A column whose neighbour
-- (its ground and its water, whichever is higher) lies more than a cell under the column's water surface is the
-- lip of a drop: its water cells over that neighbour's fill are written as the drop's ground, a sill the stream
-- stops at (a falling curtain of parts carries the water on, MeadowsGen/Water). Returns that neighbour's top or nil.
local LIP_SIDES = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }
local function lipLow(level: number, top: (side: number) -> number): (number?, number)
	local low, side = math.huge, 0
	for s = 1, #LIP_SIDES do
		local t = top(s)
		if t < low then
			low, side = t, s
		end
	end
	if low < level - TerrainLayers.VOXEL then
		return low, side
	end
	return nil, 0
end

-- Studio review 2026-10-21: the water surface that the voxels of `voxels` below show at a point, or nil. A 4-stud cell
-- is water only where the ground fills less than half of it, so the shallow rim of a pond or a pool (ground less than
-- about 2 studs under the surface, depending on where the surface cuts the cell) is written as ground: things that
-- must stand in water (a waterfall's foot and foam, fishing buoys) ask this rather than the height function's water.
-- 2026-10-31: with the lift, a rim the cells showed before still shows (`wetTop`).
-- Every writer starts its blocks and its bottom layer on multiples of VOXEL (map-relative), as World/TerrainWriter does
-- for the Meadows and the shaped regions; the cell takes the height and water of its centre column.
function TerrainLayers.voxelWater(
	height: (x: number, z: number) -> number,
	water: (x: number, z: number) -> number?,
	x: number,
	z: number
): number?
	local V = TerrainLayers.VOXEL
	local cx, cz = V * math.floor(x / V) + V / 2, V * math.floor(z / V) + V / 2
	local level = water(cx, cz)
	if level == nil then
		return nil
	end
	local h = height(cx, cz)
	if not (shows(h, level, TerrainLayers.LIFT) or shows(h, level, 0)) then
		return nil
	end
	-- 2026-12-08: the lip of a drop is written as ground (lipLow)
	local low = lipLow(level, function(s: number): number
		local ax, az = cx + V * LIP_SIDES[s][1], cz + V * LIP_SIDES[s][2]
		return math.max(height(ax, az), water(ax, az) or -math.huge)
	end)
	if low then
		return nil
	end
	return level
end

-- What `voxels` writes for a material's name (World/TerrainWriter: Enum.Material); it always has Air.
export type Palette = { [string]: any }
export type Voxels = { materials: { { { string } } }, occupancy: { { { number } } } }
-- Ground height at a column and an optional per-column record the material and water functions read (the Meadows
-- keep their road / stream / lake lookups there so every column is probed once).
export type SampleFn = (x: number, z: number) -> (number, any)
export type MaterialFn = (x: number, z: number, h: number, slope: number, info: any) -> string
-- Water surface over a column with ground height `h`, or nil when the column is dry.
export type WaterFn = (x: number, z: number, h: number, info: any) -> number?

-- The columns of the last block `voxels` made.
type Edge = {
	material: MaterialFn, -- the terrain they belong to: its own material function
	x0: number,
	z1: number, -- where the block ended
	nx: number,
	nz: number,
	heights: { { number } },
	infos: { { any } },
	levels: { { number } },
}
local edge: Edge? = nil

-- 2026-12-24 (perf/teren2): and the two last rows of every block of a strip (a writer goes along z, then on to the next x):
-- the first two of the block east of it. The ring row's records are not kept, the other's are copies (a writer fills its
-- records again).
type Kept = {
	nz: number,
	ring: { number }, -- heights and water of the row that is the next block's ring
	ringLevels: { number },
	heights: { number },
	infos: { any },
	levels: { number },
}
type Strip = {
	material: MaterialFn?,
	x: number, -- where its blocks end
	blocks: { [number]: Kept }, -- by z0
}
local function newStrip(material: MaterialFn?, x: number): Strip
	return { material = material, x = x, blocks = {} }
end
local west, strip = newStrip(nil, 0), newStrip(nil, 0) -- the strip before the one being written, and that one

-- Voxel block for Terrain:WriteVoxels (resolution 4): nx * ny * nz cells, cell [i][j][k] covers
-- x0 + 4(i-1) .. x0 + 4i, yBottom + 4(j-1) .. yBottom + 4j, z0 + 4(k-1) .. z0 + 4k (map-relative studs).
-- Ground fills each cell up to LIFT under the height at its centre column (drawn at the height); cells between the
-- ground and the water surface are water, filled the same way. Material names are strings; with `palette` (World/
-- TerrainWriter) the cells hold its values instead (Enum.Material), a name it lacks is its Air.
-- 2026-12-24: the layers a whole row of columns fills are one row copied, the air over a column is not walked, and a
-- block north to south after another, or east of a strip of blocks, takes the columns they share from it: `sample` and
-- `water` have to give the same answers for the same `material` function, and a record has to last until the block after
-- the next. A paced build stops between its rows (Logic/Steps); no second block may be made meanwhile.
function TerrainLayers.voxels(
	sample: SampleFn,
	material: MaterialFn,
	water: WaterFn,
	x0: number,
	z0: number,
	nx: number,
	nz: number,
	yBottom: number,
	ny: number,
	palette: Palette?
): Voxels
	local V = TerrainLayers.VOXEL
	local LIFT = TerrainLayers.LIFT
	local HALF = V / 2
	local air: any = "Air"
	local waterMat: any = "Water"
	if palette then
		air = palette.Air
		waterMat = palette.Water or air
	end
	-- heights, records and water (-inf: dry) at cell centres, with a one-cell ring for the slope and the lips of drops:
	-- column (i, k) at [i + 1][k + 1] (the ring's corners are never read)
	local heights: { { number } } = table.create(nx + 2)
	local infos: { { any } } = table.create(nx + 2)
	local levels: { { number } } = table.create(nx + 2)
	-- a writer goes on where the last block of the same terrain ended: that block's two last columns of every row are this
	-- one's two first
	local before = edge
	if before and not (before.material == material and before.x0 == x0 and before.z1 == z0 and before.nx == nx) then
		before = nil
	end
	local xEnd = x0 + V * nx
	if strip.material ~= material or strip.x ~= xEnd then
		west = if strip.material == material and strip.x == x0 then strip else newStrip(nil, 0)
		strip = newStrip(material, xEnd)
	end
	local kept: Kept? = if west.material == material and west.x == x0 then west.blocks[z0] else nil
	if kept and kept.nz ~= nz then
		kept = nil
	end
	local first = 0
	if kept then
		first = 2
		heights[1], levels[1], infos[1] = kept.ring, kept.ringLevels, table.create(nz + 2, false)
		local row, info, wet = kept.heights, kept.infos, kept.levels
		local x = x0 + V / 2
		ahead = 0
		for _, k in { 0, nz + 1 } do -- (it was the ring of its own block: without its corners)
			if k == 0 and before then
				local n = before.nz + 1
				row[1], info[1], wet[1] = before.heights[2][n], before.infos[2][n], before.levels[2][n]
			else
				local z = z0 + V * (k - 0.5)
				local h, rec = sample(x, z)
				row[k + 1], info[k + 1] = h, rec
				wet[k + 1] = water(x, z, h, rec) or -math.huge
			end
		end
		heights[2], infos[2], levels[2] = row, info, wet
	end
	for i = first, nx + 1 do
		local row: { number } = table.create(nz + 2, 0)
		local info: { any } = table.create(nz + 2, false)
		local wet: { number } = table.create(nz + 2, -math.huge)
		local x = x0 + V * (i - 0.5)
		local from, to = 0, nz + 1
		if i == 0 or i == nx + 1 then
			from, to = 1, nz -- (that block has no corners to give either)
		elseif before then
			local n = before.nz
			local h0, i0, l0 = before.heights[i + 1], before.infos[i + 1], before.levels[i + 1]
			for k = 0, 1 do
				row[k + 1], info[k + 1], wet[k + 1] = h0[n + k + 1], i0[n + k + 1], l0[n + k + 1]
			end
			from = 2
		end
		for k = from, to do
			local z = z0 + V * (k - 0.5)
			ahead = to - k + 1
			local h, rec = sample(x, z)
			row[k + 1], info[k + 1] = h, rec
			wet[k + 1] = water(x, z, h, rec) or -math.huge
		end
		heights[i + 1], infos[i + 1], levels[i + 1] = row, info, wet
		ahead = 0
		Steps.pause()
	end
	local materials: { { { string } } } = table.create(nx)
	local occupancy: { { { number } } } = table.create(nx)
	for i = 1, nx do
		local x = x0 + V * (i - 0.5)
		local hw, hh, he = heights[i], heights[i + 1], heights[i + 2]
		local lw, ll, le = levels[i], levels[i + 1], levels[i + 2]
		local row = infos[i + 1]
		-- this row's columns: material, filled top, water top (or -inf), ice bed (or nil), what fills their full layers
		local mats: { any } = table.create(nz)
		local tops: { number } = table.create(nz)
		local base: { any } = table.create(nz)
		local wholes: { number } = table.create(nz) -- its full layers
		local full = ny -- layers every column of the row fills whole
		for k = 1, nz do
			local h = hh[k + 1]
			local info = row[k + 1]
			ahead, painting = nz - k + 1, true
			local gx = (he[k + 1] - hw[k + 1]) / (2 * V)
			local gz = (hh[k + 2] - hh[k]) / (2 * V)
			local mat: any = material(x, z0 + V * (k - 0.5), h, math.sqrt(gx * gx + gz * gz), info)
			if palette then
				mat = palette[mat] or air
			end
			mats[k] = mat
			-- 2026-10-31: the filled tops, LIFT under the drawn ground, water and ice bed
			local top = h - LIFT
			local under, fill = top, mat
			-- S47: ice over water (frozen lakes and streams): the bed, water up to the ice, at least one full voxel
			-- of ice under the top
			local iceBed = if type(info) == "table" then info.iceBed else nil
			if iceBed then
				local bed = iceBed - LIFT
				if bed < top - V * 1.5 then
					under, fill = bed, info.bedMat or "Ground"
					if palette then
						fill = palette[fill] or air
					end
				end
			elseif ll[k + 1] > -math.huge then
				top = wetTop(h, ll[k + 1])
				under = top
			end
			tops[k], base[k] = top, fill
			local n = math.clamp(math.floor((under - yBottom) / V), 0, ny)
			if n > 0 and (under - (yBottom + V * (n - 1))) / V < 1 then
				n -= 1
			end
			wholes[k] = n
			if n < full then
				full = n
			end
		end
		ahead, painting = 0, false
		local mi: { { any } }, oi: { { number } } = table.create(ny), table.create(ny)
		for j = 1, full do
			mi[j], oi[j] = table.clone(base), table.create(nz, 1)
		end
		for j = full + 1, ny do
			mi[j], oi[j] = table.create(nz, air), table.create(nz, 0)
		end
		for k = 1, nz do
			local mat, top = mats[k], tops[k]
			local fill, whole = base[k], wholes[k]
			for j = full + 1, whole do
				mi[j][k], oi[j][k] = fill, 1
			end
			local info = row[k + 1]
			local level = ll[k + 1]
			local wet: number? = if level > -math.huge then level - LIFT else nil
			local bed = if type(info) == "table" and info.iceBed then info.iceBed - LIFT else nil
			if bed and bed < top - V * 1.5 then
				for j = whole + 1, ny do
					local y = yBottom + V * (j - 1)
					local solid = math.clamp((top - y) / V, 0, 1)
					if solid <= 0 then
						break
					elseif y >= top - V * 1.5 then
						mi[j][k], oi[j][k] = mat, solid
					elseif bed - y >= V * 0.5 then
						mi[j][k], oi[j][k] = fill, math.clamp((bed - y) / V, 0, 1)
					else
						mi[j][k], oi[j][k] = waterMat, 1
					end
				end
				continue
			end
			-- 2026-12-08: the lip of a drop (lipLow): water cells over the low side's fill take its ground
			local sill, sillMat = math.huge, mat
			if wet and not bed then
				local low, side = math.huge, 0
				for s = 1, 4 do
					local t: number
					if s == 1 then
						t = math.max(he[k + 1], le[k + 1])
					elseif s == 2 then
						t = math.max(hw[k + 1], lw[k + 1])
					elseif s == 3 then
						t = math.max(hh[k + 2], ll[k + 2])
					else
						t = math.max(hh[k], ll[k])
					end
					if t < low then
						low, side = t, s
					end
				end
				if low < level - V then
					local a, c = i + LIP_SIDES[side][1], k + LIP_SIDES[side][2]
					local ground = heights[a + 1][c + 1]
					local rec = infos[a + 1][c + 1]
					if a == 0 and kept then
						ground, rec = sample(x0 - V / 2, z0 + V * (c - 0.5))
					end
					sill = low - LIFT
					sillMat = material(x0 + V * (a - 0.5), z0 + V * (c - 0.5), ground, (level - ground) / V, rec)
					if palette then
						sillMat = palette[sillMat] or air
					end
				end
			end
			for j = whole + 1, ny do
				local y = yBottom + V * (j - 1)
				local solid = math.clamp((top - y) / V, 0, 1)
				if solid >= 0.5 or (solid > 0 and wet == nil) then
					mi[j][k], oi[j][k] = mat, solid
				elseif wet and y < wet then
					mi[j][k], oi[j][k] = if y + HALF > sill then sillMat else waterMat, math.clamp((wet - y) / V, 0, 1)
				elseif solid <= 0 then
					break
				end
			end
		end
		materials[i], occupancy[i] = mi, oi
		Steps.pause()
	end
	local copies: { any } = table.create(nz + 2, false)
	local records = infos[nx + 2]
	for k = 2, nz + 1 do
		local info = records[k]
		copies[k] = if type(info) == "table" then table.clone(info) else info
	end
	strip.blocks[z0] = {
		nz = nz,
		ring = heights[nx + 1],
		ringLevels = levels[nx + 1],
		heights = heights[nx + 2],
		infos = copies,
		levels = levels[nx + 2],
	}
	edge = {
		material = material,
		x0 = x0,
		z1 = z0 + V * nz,
		nx = nx,
		nz = nz,
		heights = heights,
		infos = infos,
		levels = levels,
	}
	return { materials = materials, occupancy = occupancy }
end

return TerrainLayers
