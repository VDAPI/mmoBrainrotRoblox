--!strict
-- Open world S2 (Data/WorldLayout): writes the filler mountains between the maps' squares
-- (Logic/WorldFiller: which points; Logic/FillerTerrain: the ground) and their invisible walls, so the world reads as
-- one from the ground and on the minimap: no void in the gaps between squares or in the corners round the city.
--   * terrain: 64-stud blocks over the open maps' bounding box on the world grid; a block with no filler column is
--     skipped (most: the maps' own squares), a block of filler only is written whole, a block on the filler's edge
--     keeps every other column as it stands (Terrain:ReadVoxels, merged), so it never writes over a map's square, its
--     margin, a pass's strip or a way's corridor, whichever wrote first;
--   * walls: Workspace.World.Filler, "Boundary" parts (WorldBuilder.auditInvisible) on the outline between the
--     filler and a way's corridor or a pass's strip (WorldFiller.walls); the maps' own walls hold their land.
-- Called by WorldBuilder.buildLate before the passes and the late maps, with a pause whenever the time slice is used.
-- An admin rebuild of an open map clears only its own square (WorldBuilder.clearTerrain): the filler stays.
-- Does nothing with the prototype off.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local BuildClock = require(script.Parent.BuildClock)
local TerrainWriter = require(script.Parent.TerrainWriter)

local Shared = ReplicatedStorage.Shared
local FillerTerrain = require(Shared.Logic.FillerTerrain)
local Log = require(Shared.Util.Log)
local Steps = require(Shared.Logic.Steps)
local WorldFiller = require(Shared.Logic.WorldFiller)

local log = Log.new("FillerWriter")

local FillerWriter = {}

FillerWriter.WALL_TOP = 420 -- studs over the filler's bottom (over the highest peaks)
local VOXEL = 4

local function wall(folder: Folder, seg: { number })
	local ax, az, bx, bz = seg[1], seg[2], seg[3], seg[4]
	local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	if len < 0.5 then
		return
	end
	local bottom = FillerTerrain.BOTTOM
	local top = bottom + FillerWriter.WALL_TOP
	local p = Instance.new("Part")
	p.Name = "Boundary" -- an intended invisible wall (WorldBuilder.auditInvisible)
	p.Anchored = true
	p.Transparency = 1
	p.CanQuery = false
	p.CanTouch = false
	p.Size = Vector3.new(4, top - bottom, len + 4)
	local mid = Vector3.new((ax + bx) / 2, (top + bottom) / 2, (az + bz) / 2)
	p.CFrame = CFrame.lookAt(mid, mid + Vector3.new(bx - ax, 0, bz - az))
	p.Parent = folder
end

-- True when the block [x0, x0 + B] x [z0, z0 + B] lies wholly inside one rectangle (nothing of the filler there).
local function insideOne(rects: { WorldFiller.Rect }, x0: number, z0: number, B: number): boolean
	for _, r in rects do
		if x0 >= r.x1 and x0 + B <= r.x2 and z0 >= r.z1 and z0 + B <= r.z2 then
			return true
		end
	end
	return false
end

-- Writes the filler and its walls under `root` (Workspace.World). Returns the number of terrain blocks written.
function FillerWriter.writeAll(root: Instance, pace: (() -> ())?): number
	local started = BuildClock.now()
	local filler = FillerTerrain.get()
	local terrain = Workspace.Terrain
	local enums: { [string]: Enum.Material } = { Air = Enum.Material.Air }
	for _, name in FillerTerrain.MATERIALS do
		enums[name] = (Enum.Material :: any)[name]
	end
	local rects: { WorldFiller.Rect } = table.clone(WorldFiller.written())
	for _, r in WorldFiller.blocked() do
		table.insert(rects, r)
	end
	for _, r in filler.strips do
		table.insert(rects, r)
	end
	local B = TerrainWriter.BLOCK
	local n = B // VOXEL
	local x1, z1, x2, z2 = WorldFiller.bounds()
	x1, z1 = math.floor(x1 / B) * B, math.floor(z1 / B) * B
	local bottom = FillerTerrain.BOTTOM
	local blocks, merged, writing = 0, 0, 0
	for bx = x1, x2 - 1, B do
		for bz = z1, z2 - 1, B do
			local blockStarted = BuildClock.now()
			if pace then
				pace()
			end
			if insideOne(rects, bx, bz, B) then
				continue
			end
			local fills = filler.fillsIn(bx, bz, bx + B, bz + B)
			if not fills then
				continue
			end
			-- which columns are filler (cell centres)
			local mask: { { boolean } } = table.create(n)
			local count = 0
			for i = 1, n do
				Steps.pause()
				local row = table.create(n, false)
				for k = 1, n do
					if fills(bx + VOXEL * (i - 0.5), bz + VOXEL * (k - 0.5)) then
						row[k] = true
						count += 1
					end
				end
				mask[i] = row
			end
			if count == 0 then
				continue
			end
			local top = filler.blockTop(bx, bz, B, B)
			local ny = (top - bottom) // VOXEL
			local block = filler.voxels(bx, bz, n, n, bottom, ny, enums)
			local min = Vector3.new(bx, bottom, bz)
			local region = Region3.new(min, min + Vector3.new(B, ny * VOXEL, B))
			local oldMats: any, oldOcc: any = nil, nil
			if count < n * n then
				oldMats, oldOcc = terrain:ReadVoxels(region, VOXEL)
				merged += 1
			end
			-- the filler's block with the columns that are not its own as they stand
			local mats: { { { any } } }, occ = block.materials, block.occupancy
			if oldMats then
				for i = 1, n do
					local row = mask[i]
					local mi, oi, was, wasOcc = mats[i], occ[i], oldMats[i], oldOcc[i]
					for j = 1, ny do
						local m, o, wm, wo = mi[j], oi[j], was[j], wasOcc[j]
						for k = 1, n do
							if not row[k] then
								m[k], o[k] = wm[k], wo[k]
							end
						end
					end
				end
			end
			local t = BuildClock.now()
			terrain:WriteVoxels(region, VOXEL, mats, occ)
			local done = BuildClock.now()
			writing += done - t
			TerrainWriter.count(blockStarted, t, done)
			blocks += 1
			if pace then
				pace()
			end
		end
	end
	local old = root:FindFirstChild("Filler")
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = "Filler"
	local walls = filler.walls()
	for i, seg in walls do
		wall(folder, seg)
		if pace and i % 50 == 0 then
			pace()
		end
	end
	folder.Parent = root
	log:info(
		"filler: %d blocks (%d merged at the edges) in %.2f s (WriteVoxels %.2f s), %d walls",
		blocks,
		merged,
		BuildClock.now() - started,
		writing,
		#walls
	)
	return blocks
end

return FillerWriter
