--!strict
-- Writes a height-function terrain (S21 city, S26 Whispering Meadows, S45 the shaped regions): Terrain:WriteVoxels in 64 x 64 stud blocks of
-- 4-stud voxels from a pure `voxels(x0, z0, nx, nz, yBottom, ny)` (Logic/TownTerrain, Logic/MeadowsTerrain), with
-- water where the function says so. Returns the number of blocks and the time spent in WriteVoxels.

local BuildClock = require(script.Parent.BuildClock)

local TerrainWriter = {}

TerrainWriter.BLOCK = 64 -- studs per block side (16 voxels)
-- S1 open world measurement: work time of every terrain write since the server started (voxel generation and
-- WriteVoxels, without the pauses between blocks) and the blocks written; WorldBuilder reads it per map.
TerrainWriter.totals = { seconds = 0, write = 0, blocks = 0 }

-- One block more: when its work started, when its WriteVoxels did and when that was done (BuildClock.now).
function TerrainWriter.count(from: number, writing: number, done: number)
	local totals = TerrainWriter.totals
	totals.seconds += done - from
	totals.write += done - writing
	totals.blocks += 1
end

local VOXEL = 4

-- `palette` (material name -> Enum.Material): the function writes its values into the block's cells itself
-- (Logic/TerrainLayers.voxels, Logic/CaveTerrain), so no second copy of the block is made here.
export type VoxelsFn = (
	x0: number,
	z0: number,
	nx: number,
	nz: number,
	yBottom: number,
	ny: number,
	palette: { [string]: any }?
) -> any

export type Options = {
	bottom: number, -- map-relative y of the lowest voxel layer
	top: number, -- map-relative y of the top of the highest layer
	margin: number, -- terrain continues this far past the map edge
	yields: boolean?, -- task.wait() between blocks (rebuilds; the world build at start must not yield)
	pace: (() -> ())?, -- S45: called after every block (a background build yields when its time slice is used)
	-- 2026-12-08: map-relative y of the top of one block (x0, z0, side), at least `top` (Logic/MapRim: the mountains
	-- of the edge stand higher than the land, a tall top everywhere would write mostly air)
	topOf: ((x0: number, z0: number, side: number) -> number)?,
	-- open world S1 (Logic/WorldSeam.blockClip): the part (x1, z1, x2, z2, map-relative, on the voxel grid) of the block
	-- (x0, z0, side) to write, nil = none (a neighbour map's square holds it); nil writes every block whole
	clip: ((x0: number, z0: number, side: number) -> (number?, number, number, number))?,
}

-- Enum values of a terrain's material names; a name that is not among them is written as Air.
local function paletteOf(materials: { string }): { [string]: Enum.Material }
	local enums: { [string]: Enum.Material } = { Air = Enum.Material.Air }
	for _, name in materials do
		enums[name] = (Enum.Material :: any)[name]
	end
	return enums
end

export type RectOptions = {
	bottom: number, -- y (relative to the origin) of the lowest voxel layer
	top: number, -- y of the top of the highest layer, at least
	pace: (() -> ())?, -- called after every block
	-- y of the top of the block at (x0, z0) of `w` x `d` studs, at least `top`
	topOf: ((x0: number, z0: number, w: number, d: number) -> number)?,
}

-- Open world S1 (World/PassWriter): writes the rectangle [x0, x1] x [z0, z1] (relative to `origin`, all on the
-- 4-stud grid) in blocks of up to BLOCK studs; the last block of a row or column is cut to the rectangle, so nothing
-- past it is written (a neighbour map's terrain lies there). Returns the number of blocks and the WriteVoxels time.
function TerrainWriter.writeRect(
	origin: Vector3,
	x0: number,
	z0: number,
	x1: number,
	z1: number,
	voxels: VoxelsFn,
	materials: { string },
	options: RectOptions
): (number, number)
	assert(x0 % VOXEL == 0 and z0 % VOXEL == 0 and x1 % VOXEL == 0 and z1 % VOXEL == 0, "writeRect: off the grid")
	assert(options.bottom % VOXEL == 0, "writeRect: bottom off the grid")
	local terrain = workspace.Terrain
	local enums = paletteOf(materials)
	local B = TerrainWriter.BLOCK
	local bottom = options.bottom
	local count = 0
	local writing = 0
	for bx = x0, x1 - 1, B do
		local w = math.min(B, x1 - bx)
		for bz = z0, z1 - 1, B do
			local blockStarted = BuildClock.now()
			local d = math.min(B, z1 - bz)
			local top = options.top
			if options.topOf then
				top = math.max(top, options.topOf(bx, bz, w, d))
			end
			local nx, nz = w // VOXEL, d // VOXEL
			local ny = (top - bottom) // VOXEL
			local block = voxels(bx, bz, nx, nz, bottom, ny, enums)
			local min = origin + Vector3.new(bx, bottom, bz)
			local region = Region3.new(min, min + Vector3.new(w, ny * VOXEL, d))
			local started = BuildClock.now()
			terrain:WriteVoxels(region, VOXEL, block.materials, block.occupancy)
			local done = BuildClock.now()
			writing += done - started
			count += 1
			TerrainWriter.count(blockStarted, started, done)
			if options.pace then
				options.pace()
			end
		end
	end
	return count, writing
end

-- Writes the square [-half - margin, half + margin] of a map. `origin` is the map offset (on the 4-stud grid).
function TerrainWriter.write(
	origin: Vector3,
	half: number,
	voxels: VoxelsFn,
	materials: { string },
	options: Options
): (number, number)
	local terrain = workspace.Terrain
	local enums = paletteOf(materials)
	local B = TerrainWriter.BLOCK
	local n = B // VOXEL
	local bottom = options.bottom
	local from = -half - options.margin
	local to = half + options.margin
	local count = 0
	local writing = 0
	for bx = from, to - 1, B do
		for bz = from, to - 1, B do
			local blockStarted = BuildClock.now()
			local x0, z0, nx, nz = bx, bz, n, n
			if options.clip then
				local x1, z1, x2, z2 = options.clip(bx, bz, B)
				if x1 == nil then
					continue
				end
				x0, z0 = x1, z1
				nx, nz = (x2 - x1) // VOXEL, (z2 - z1) // VOXEL
				if nx <= 0 or nz <= 0 then
					continue
				end
			end
			local top = options.top
			if options.topOf then
				top = math.max(top, options.topOf(bx, bz, B))
			end
			local ny = (top - bottom) // VOXEL
			local block = voxels(x0, z0, nx, nz, bottom, ny, enums)
			local min = origin + Vector3.new(x0, bottom, z0)
			local region = Region3.new(min, min + Vector3.new(nx * VOXEL, ny * VOXEL, nz * VOXEL))
			local started = BuildClock.now()
			terrain:WriteVoxels(region, VOXEL, block.materials, block.occupancy)
			local done = BuildClock.now()
			writing += done - started
			count += 1
			TerrainWriter.count(blockStarted, started, done)
			if options.yields then
				task.wait()
			end
			if options.pace then
				options.pace()
			end
		end
	end
	return count, writing
end

return TerrainWriter
