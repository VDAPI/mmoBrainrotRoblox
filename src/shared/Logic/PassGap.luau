--!strict
--!native
--!optimize 2
-- The strip between two open maps' terrains that no map writes (open world S1 prototype, Data/WorldLayout): across the
-- seam between the two written squares (the city's square plus its margin, a region's TerrainWriter square, each cut
-- at the middle of the gap between the squares: Logic/WorldSeam.split), along it the range of the pass's `gap`
-- (Data/Terrain/Passes). World/PassWriter writes it; pure so the tests read the same numbers.
--   * S1: Wolf Gorge, from the city (south) to Duskwood (north): the strip runs along x, between z edges.
--   * S2: any two open maps: Spalony Bród (Duskwood west, Ashen east: along z, between x edges), Popielne Schody
--     (Ashen south, Frostpeak north).
--
-- The ground there is the pass (Logic/PassTerrain) over a "neighbour" ground blended across the strip from the low
-- side's own ground (its height function before the passes, at its written edge) to the high side's (likewise), with
-- the same pass weight the maps use: so at both edges the strip's ground is exactly what the map next to it wrote,
-- and the corridor runs through the strip unchanged. Everything in the strip wears the pass's materials; the pass's
-- river (where it crosses the strip) is its water.

local PassTerrain = require("./PassTerrain")
local RegionTerrain = require("./RegionTerrain")
local TerrainLayers = require("./TerrainLayers")
local TownTerrain = require("./TownTerrain")
local WorldSeam = require("./WorldSeam")
local Areas = require("../Data/Areas")
local Shapes = require("../Data/Terrain")
local Town = require("../Data/Town")
local WorldLayout = require("../Data/WorldLayout")
local WorldWays = require("../Data/WorldWays")
local Steps = require("./Steps")

local PassGap = {}

PassGap.CITY_MARGIN = 64 -- = World/TownTerrainWriter.MARGIN (the city's terrain runs this far past its square)
PassGap.BLOCK = 64 -- = World/TerrainWriter.BLOCK
PassGap.BOTTOM = -16 -- world y of the lowest voxel layer (the city's bottom; the passes' floors stay over 0)

local smoothstep = TerrainLayers.smoothstep

-- One map next to the strip: its id, its ground before the passes (world studs in, world y out) and the world line
-- (x or z, by the strip's axis) where its written terrain ends towards the strip.
export type Side = { map: string, base: (x: number, z: number) -> number, edge: number }

export type Gap = {
	pass: PassTerrain.Pass,
	axis: string, -- "z": the strip runs between z edges (maps north and south); "x": between x edges
	low: Side, -- the map on the strip's low side (smaller z or x)
	high: Side,
	-- world rectangle written by the strip (on the voxel grid); on its axis from the low side's edge to the high side's
	-- (S1 names kept: for Wolf Gorge z0 is Duskwood's written edge, z1 the city's)
	rect: { x0: number, z0: number, x1: number, z1: number },
	neighbour: (x: number, z: number) -> number,
	height: (x: number, z: number) -> number,
	sample: (x: number, z: number) -> (number, any),
	material: (x: number, z: number, h: number, slope: number, info: any) -> string,
	water: (x: number, z: number, h: number) -> number?,
	voxels: (
		x0: number,
		z0: number,
		nx: number,
		nz: number,
		yBottom: number,
		ny: number,
		palette: TerrainLayers.Palette?
	) -> TerrainLayers.Voxels,
	blockTop: (x0: number, z0: number, w: number, d: number) -> number,
}

-- How far past its centre a TerrainWriter square of `half` + `margin` reaches on its positive side: whole 64-stud
-- blocks from -half - margin (the last block may overshoot the square).
function PassGap.writtenMax(half: number, margin: number): number
	local from = -half - margin
	local to = half + margin
	local blocks = (to - 1 - from) // PassGap.BLOCK + 1
	return from + blocks * PassGap.BLOCK
end

-- The world range a map's terrain writer covers on one axis: centre `c`, square `half` + `margin`.
function PassGap.writtenRange(c: number, half: number, margin: number): (number, number)
	return c - half - margin, c + PassGap.writtenMax(half, margin)
end

function PassGap.new(pass: PassTerrain.Pass, axis: string, low: Side, high: Side): Gap
	local e0, e1 = low.edge, high.edge
	assert(e0 <= e1, `PassGap {pass.id}: the maps' terrains overlap (no strip between them)`)
	assert(e0 % 4 == 0 and e1 % 4 == 0, `PassGap {pass.id}: the strip is off the voxel grid`)
	local g = assert(pass.shape.gap, `PassGap {pass.id}: the pass has no strip`)
	assert(g.lo % 4 == 0 and g.hi % 4 == 0, `PassGap {pass.id}: the gap's range is off the voxel grid`)
	local rect = if axis == "z"
		then { x0 = g.lo, z0 = e0, x1 = g.hi, z1 = e1 }
		else { x0 = e0, z0 = g.lo, x1 = e1, z1 = g.hi }
	local passes = { pass }
	local width = math.max(e1 - e0, 1e-6)

	local function neighbour(x: number, z: number): number
		local u = if axis == "z" then z else x
		local t = smoothstep((u - e0) / width)
		local r = if t < 1 then low.base(x, z) else 0
		local c = if t > 0 then high.base(x, z) else 0
		return r + (c - r) * t
	end

	local function height(x: number, z: number): number
		return (PassTerrain.overlay(passes, x, z, neighbour(x, z)))
	end

	local function sample(x: number, z: number): (number, any)
		return height(x, z), nil
	end

	local function material(x: number, z: number, h: number, slope: number, _info: any): string
		return pass.material(x, z, h, slope)
	end

	local function water(x: number, z: number, h: number): number?
		return PassTerrain.waterOver(passes, x, z, h)
	end

	local function voxels(
		x0: number,
		zz0: number,
		nx: number,
		nz: number,
		yBottom: number,
		ny: number,
		palette: TerrainLayers.Palette?
	): TerrainLayers.Voxels
		return TerrainLayers.voxels(sample, material, function(x: number, z: number, h: number, _info: any): number?
			return water(x, z, h)
		end, x0, zz0, nx, nz, yBottom, ny, palette)
	end

	-- the highest ground on a 16-stud grid over a block (its edges included) and 12 studs of headroom
	local function blockTop(x0: number, zz0: number, w: number, d: number): number
		local top = -math.huge
		for i = 0, w, 16 do
			for k = 0, d, 16 do
				top = math.max(top, height(x0 + math.min(i, w), zz0 + math.min(k, d)))
			end
		end
		top = math.max(top, height(x0 + w, zz0 + d))
		return math.ceil((top + 12) / 4) * 4
	end

	return {
		pass = pass,
		axis = axis,
		low = low,
		high = high,
		rect = rect,
		neighbour = neighbour,
		height = height,
		sample = sample,
		material = material,
		water = water,
		voxels = voxels,
		blockTop = blockTop,
	}
end

-- A map next to a strip: its pre-pass ground in world studs and its written range on `axis` (nil when the map has no
-- shaped terrain built for the open world). `regions` caches the regions' terrains over one `all` call.
type Ground = { base: (x: number, z: number) -> number, lo: number, hi: number }
local function groundOf(
	mapId: string,
	axis: string,
	on: boolean?,
	regions: { [string]: RegionTerrain.Terrain }
): Ground?
	if mapId == "city" then
		local lo, hi = PassGap.writtenRange(0, Town.city.size / 2, PassGap.CITY_MARGIN)
		return { base = TownTerrain.baseHeight, lo = lo, hi = hi }
	end
	local offset = WorldLayout.offset(mapId)
	if not offset then
		return nil
	end
	local region = regions[mapId]
	if not region then
		local shape, areas = Shapes.byMap[mapId], Areas.byMap[mapId]
		local built = if on == nil
			then RegionTerrain.get(mapId)
			elseif shape and areas then RegionTerrain.new(shape, areas, { open = on })
			else nil
		if not built then
			return nil
		end
		region = built
		regions[mapId] = built
	end
	local base = region.baseHeight
	if not base then
		return nil
	end
	local ox, oz = offset.x, offset.z
	local lo, hi = PassGap.writtenRange(if axis == "z" then oz else ox, region.HALF, region.shape.writer.margin)
	return {
		base = function(x: number, z: number): number
			return base(x - ox, z - oz)
		end,
		lo = lo,
		hi = hi,
	}
end

-- The strips of the open world's passes under the given layout (on = prototype; default: the place's switch), in the
-- order of Data/WorldWays: every pass between two open maps facing each other, each with a shaped terrain (the city
-- or a region built for the open world). Empty when the prototype is off.
function PassGap.all(on: boolean?): { Gap }
	local out: { Gap } = {}
	local layout = if on == nil then true else on
	local regions: { [string]: RegionTerrain.Terrain } = {}
	for _, way in WorldWays do
		Steps.pause()
		local pass = PassTerrain.get(way.id)
		local a, b = way.from, way.to
		local split = WorldSeam.split(a, b, layout)
		local sa, sb = WorldSeam.square(a, layout), WorldSeam.square(b, layout)
		if not pass or not pass.shape.gap or not split or not sa or not sb then
			continue -- owner 2026-12-17: a pass without a strip crosses a land (Data/Terrain/Passes `gap` nil)
		end
		local axis = split.axis
		local aLow = if axis == "z" then sa.z < sb.z else sa.x < sb.x
		local lowId, highId = if aLow then a else b, if aLow then b else a
		local lowG = groundOf(lowId, axis, on, regions)
		local highG = groundOf(highId, axis, on, regions)
		if lowG and highG then
			table.insert(
				out,
				PassGap.new(
					pass,
					axis,
					{ map = lowId, base = lowG.base, edge = math.min(lowG.hi, split.at) },
					{ map = highId, base = highG.base, edge = math.max(highG.lo, split.at) }
				)
			)
		end
	end
	return out
end

return PassGap
