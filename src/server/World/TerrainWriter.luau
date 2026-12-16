--!strict
-- Writes a height-function terrain (S21 city, S26 Whispering Meadows, S45 the shaped regions): Terrain:WriteVoxels in 64 x 64 stud blocks of
-- 4-stud voxels from a pure `voxels(x0, z0, nx, nz, yBottom, ny)` (Logic/TownTerrain, Logic/MeadowsTerrain), with
-- water where the function says so. Returns the number of blocks and the time spent in WriteVoxels.

local TerrainWriter = {}

TerrainWriter.BLOCK = 64 -- studs per block side (16 voxels)
local VOXEL = 4

export type VoxelsFn = (x0: number, z0: number, nx: number, nz: number, yBottom: number, ny: number) -> any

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

-- Writes the square [-half - margin, half + margin] of a map. `origin` is the map offset (on the 4-stud grid).
function TerrainWriter.write(
	origin: Vector3,
	half: number,
	voxels: VoxelsFn,
	materials: { string },
	options: Options
): (number, number)
	local terrain = workspace.Terrain
	local enums: { [string]: Enum.Material } = {}
	for _, name in materials do
		enums[name] = (Enum.Material :: any)[name]
	end
	local B = TerrainWriter.BLOCK
	local n = B // VOXEL
	local bottom = options.bottom
	local from = -half - options.margin
	local to = half + options.margin
	local count = 0
	local writing = 0
	for bx = from, to - 1, B do
		for bz = from, to - 1, B do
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
			local block = voxels(x0, z0, nx, nz, bottom, ny)
			local mats: { { { Enum.Material } } } = table.create(nx)
			for i = 1, nx do
				local plane = table.create(ny)
				for j = 1, ny do
					local row = table.create(nz)
					local names = block.materials[i][j]
					for k = 1, nz do
						row[k] = enums[names[k]] or Enum.Material.Air
					end
					plane[j] = row
				end
				mats[i] = plane
			end
			local min = origin + Vector3.new(x0, bottom, z0)
			local region = Region3.new(min, min + Vector3.new(nx * VOXEL, ny * VOXEL, nz * VOXEL))
			local started = os.clock()
			terrain:WriteVoxels(region, VOXEL, mats, block.occupancy)
			writing += os.clock() - started
			count += 1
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
