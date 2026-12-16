--!strict
-- The strip between the city's terrain and a region's terrain that no map writes (open world S1 prototype,
-- Data/WorldLayout): north of the city's written square and south of the region's, between the x range of the pass's
-- `gap` (Data/Terrain/Passes). World/PassWriter writes it; pure so the tests read the same numbers.
--
-- The ground there is the pass (Logic/PassTerrain) over a "neighbour" ground blended in z from the region's own
-- ground (its height function before the passes, at its written edge) to the city's (likewise, at its written
-- edge), with the same pass weight the maps use: so at both edges the strip's ground is exactly what the map next to
-- it wrote, and the corridor runs through the strip unchanged. Everything in the strip wears the pass's materials.

local PassTerrain = require("./PassTerrain")
local RegionTerrain = require("./RegionTerrain")
local TerrainLayers = require("./TerrainLayers")
local TownTerrain = require("./TownTerrain")
local Areas = require("../Data/Areas")
local Shapes = require("../Data/Terrain")
local Town = require("../Data/Town")
local WorldLayout = require("../Data/WorldLayout")

local PassGap = {}

PassGap.CITY_MARGIN = 64 -- = World/TownTerrainWriter.MARGIN (the city's terrain runs this far past its square)
PassGap.BLOCK = 64 -- = World/TerrainWriter.BLOCK
PassGap.BOTTOM = -16 -- world y of the lowest voxel layer (the city's bottom; the gorge's floor stays over 4)

local smoothstep = TerrainLayers.smoothstep

export type Gap = {
	pass: PassTerrain.Pass,
	-- world rectangle written by the strip: x0..x1, z0 (the region's written edge) .. z1 (the city's)
	rect: { x0: number, z0: number, x1: number, z1: number },
	neighbour: (x: number, z: number) -> number,
	height: (x: number, z: number) -> number,
	sample: (x: number, z: number) -> (number, any),
	material: (x: number, z: number, h: number, slope: number, info: any) -> string,
	voxels: (x0: number, z0: number, nx: number, nz: number, yBottom: number, ny: number) -> TerrainLayers.Voxels,
	blockTop: (x0: number, z0: number, w: number, d: number) -> number,
}

export type Options = {
	cityBase: (x: number, z: number) -> number, -- the city's ground before the passes (world = city studs)
	cityHalf: number,
	region: RegionTerrain.Terrain, -- the region's terrain (built for the open world: `baseHeight`)
	regionOffset: { x: number, z: number },
}

-- How far past its centre a TerrainWriter square of `half` + `margin` reaches on its positive side: whole 64-stud
-- blocks from -half - margin (the last block may overshoot the square).
function PassGap.writtenMax(half: number, margin: number): number
	local from = -half - margin
	local to = half + margin
	local blocks = (to - 1 - from) // PassGap.BLOCK + 1
	return from + blocks * PassGap.BLOCK
end

function PassGap.new(pass: PassTerrain.Pass, options: Options): Gap
	local T = options.region
	local base = T.baseHeight or T.height
	local ox, oz = options.regionOffset.x, options.regionOffset.z
	-- the region's written square ends here (its south side), the city's starts here (its north side)
	local z0 = oz + PassGap.writtenMax(T.HALF, T.shape.writer.margin)
	local z1 = -(options.cityHalf + PassGap.CITY_MARGIN)
	assert(z0 < z1, `PassGap {pass.id}: the maps' terrains meet (no strip between them)`)
	assert(z0 % 4 == 0 and z1 % 4 == 0, `PassGap {pass.id}: the strip is off the voxel grid`)
	local rect = { x0 = pass.shape.gap.x0, z0 = z0, x1 = pass.shape.gap.x1, z1 = z1 }
	local passes = { pass }

	local function neighbour(x: number, z: number): number
		local t = smoothstep((z - z0) / (z1 - z0))
		local r = if t < 1 then base(x - ox, z - oz) else 0
		local c = if t > 0 then options.cityBase(x, z) else 0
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

	local function voxels(
		x0: number,
		zz0: number,
		nx: number,
		nz: number,
		yBottom: number,
		ny: number
	): TerrainLayers.Voxels
		return TerrainLayers.voxels(sample, material, function(_x: number, _z: number, _h: number, _info: any): number?
			return nil -- no water in a pass
		end, x0, zz0, nx, nz, yBottom, ny)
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
		rect = rect,
		neighbour = neighbour,
		height = height,
		sample = sample,
		material = material,
		voxels = voxels,
		blockTop = blockTop,
	}
end

-- The strips of the open world's passes under the given layout (on = prototype; default: the place's switch):
-- every pass from the city to a region with a shaped terrain. Empty when the prototype is off.
function PassGap.all(on: boolean?): { Gap }
	local out: { Gap } = {}
	for _, pass in PassTerrain.forMap("city", on) do
		local to = pass.way.to
		local offset = WorldLayout.offset(to, true)
		if pass.way.from == "city" and offset and pass.shape.canyons[to] then
			local shape, areas = Shapes.byMap[to], Areas.byMap[to]
			local region = if on == nil
				then RegionTerrain.get(to)
				elseif shape and areas then RegionTerrain.new(shape, areas, { open = on })
				else nil
			if region then
				table.insert(
					out,
					PassGap.new(pass, {
						cityBase = TownTerrain.baseHeight,
						cityHalf = Town.city.size / 2,
						region = region,
						regionOffset = offset,
					})
				)
			end
		end
	end
	return out
end

return PassGap
