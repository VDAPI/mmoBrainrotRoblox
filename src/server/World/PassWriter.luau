--!strict
-- Open world S1 prototype (Data/WorldLayout `VaelOpenWorld`): writes what of a walked pass between the city and a
-- region no map writes (Logic/PassGap, Logic/PassTerrain; Wolf Gorge from the north-west gate to Duskwood):
--   * the terrain of the strip between the city's written square and the region's (TerrainWriter.writeRect; the
--     maps write the rest of the gorge themselves: Logic/TownTerrain and Logic/RegionTerrain lay the pass over
--     their own ground, so the three meet exactly),
--   * the invisible walls on the gorge's rims (PassTerrain.walls) in Workspace.World.Pass_<way id>,
--   * the gap in the city's square-edge wall (World/Build.boundary) between the gorge's walls.
-- Called by WorldBuilder.buildLate after the startup build (the strip does not depend on any map's terrain: the
-- maps' writes end where it starts) with a pause whenever the time slice is used, and again after an admin rebuild of
-- a map it touches (WorldBuilder.rebuild clears the map's square grown by 200 studs, which reaches into the strip).
-- Does nothing with the prototype off.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local TerrainWriter = require(script.Parent.TerrainWriter)
local TownTerrainWriter = require(script.Parent.TownTerrainWriter)

local Shared = ReplicatedStorage.Shared
local Log = require(Shared.Util.Log)
local PassGap = require(Shared.Logic.PassGap)
local PassTerrain = require(Shared.Logic.PassTerrain)
local Town = require(Shared.Data.Town)

local log = Log.new("PassWriter")

local PassWriter = {}

PassWriter.WALL_TOP = 300 -- studs over the floor, like the maps' edge walls
local TOP = 64 -- the strip's blocks are at least this tall (World/TerrainWriter `top`), more where the rock rises

-- Splits the city's square-edge walls (Build.boundary "Boundary" parts running along x) that cross the line
-- z = `edgeZ` between x `lo` and `hi`, keeping the pieces outside. Idempotent: a wall already cut there is left.
local function cutEdge(cityFolder: Instance, edgeZ: number, lo: number, hi: number): number
	local cut = 0
	for _, child in cityFolder:GetChildren() do
		if not (child:IsA("BasePart") and child.Name == "Boundary") then
			continue
		end
		local part = child :: BasePart
		local size, pos = part.Size, part.Position
		local alongX = size.X > size.Z and math.abs(part.CFrame.LookVector.Z) > 0.999
		if not alongX or math.abs(pos.Z - edgeZ) > size.Z / 2 + 2 then
			continue
		end
		local x1, x2 = pos.X - size.X / 2, pos.X + size.X / 2
		if x2 <= lo or x1 >= hi then
			continue
		end
		for _, piece in { { x1, math.min(lo, x2) }, { math.max(hi, x1), x2 } } do
			local len = piece[2] - piece[1]
			if len > 1 then
				local copy = part:Clone()
				copy.Size = Vector3.new(len, size.Y, size.Z)
				copy.CFrame = CFrame.new((piece[1] + piece[2]) / 2, pos.Y, pos.Z)
				copy.Parent = cityFolder
			end
		end
		part:Destroy()
		cut += 1
	end
	return cut
end

local function wall(folder: Folder, seg: { number })
	local ax, az, bx, bz = seg[1], seg[2], seg[3], seg[4]
	local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	if len < 0.5 then
		return
	end
	local bottom = seg[5]
	local top = bottom + 10 + PassWriter.WALL_TOP
	local p = Instance.new("Part")
	p.Name = "Boundary" -- an intended invisible wall (WorldBuilder.auditInvisible)
	p.Anchored = true
	p.Transparency = 1
	p.CanQuery = false
	p.CanTouch = false
	p.Size = Vector3.new(4, top - bottom, len + 3)
	local mid = Vector3.new((ax + bx) / 2, (top + bottom) / 2, (az + bz) / 2)
	p.CFrame = CFrame.lookAt(mid, mid + Vector3.new(bx - ax, 0, bz - az))
	p.Parent = folder
end

-- Whether a rebuild of `mapId` must write the passes again (it clears terrain reaching into a strip).
function PassWriter.touches(mapId: string): boolean
	return #PassTerrain.forMap(mapId) > 0
end

-- Writes every pass strip, its walls and the city edge's gaps under `root` (Workspace.World). Returns the number of
-- terrain blocks written.
function PassWriter.writeAll(root: Instance, pace: (() -> ())?): number
	local gaps = PassGap.all()
	if #gaps == 0 then
		return 0
	end
	if TownTerrainWriter.MARGIN ~= PassGap.CITY_MARGIN then
		log:warn("the city's terrain margin %d is not PassGap's %d", TownTerrainWriter.MARGIN, PassGap.CITY_MARGIN)
	end
	local total = 0
	for _, gap in gaps do
		local started = os.clock()
		local r = gap.rect
		local blocks, writing = TerrainWriter.writeRect(
			Vector3.zero,
			r.x0,
			r.z0,
			r.x1,
			r.z1,
			gap.voxels,
			PassTerrain.MATERIALS,
			{ bottom = PassGap.BOTTOM, top = TOP, topOf = gap.blockTop, pace = pace }
		)
		total += blocks
		local pass = gap.pass
		local name = `Pass_{pass.id}`
		local old = root:FindFirstChild(name)
		if old then
			old:Destroy()
		end
		local folder = Instance.new("Folder")
		folder.Name = name
		folder.Parent = root
		local walls = pass.walls()
		for i, seg in walls do
			wall(folder, seg)
			if pace and i % 50 == 0 then
				pace()
			end
		end
		-- the city's square-edge wall opens between the gorge's walls (city offset 0 in the open world)
		local edgeZ = -Town.city.size / 2
		local lo, hi = pass.edgeGap(edgeZ)
		local city = root:FindFirstChild("city")
		local cut = 0
		if lo and hi and city then
			cut = cutEdge(city, edgeZ, lo, hi)
		elseif pass.way.from == "city" then
			log:warn(
				"pass %s: no gap in the city's edge (walls %s, city folder %s)",
				pass.id,
				tostring(lo),
				tostring(city)
			)
		end
		log:info(
			"pass %s: %d blocks in %.2f s (WriteVoxels %.2f s), %d walls, %d edge walls cut",
			pass.id,
			blocks,
			os.clock() - started,
			writing,
			#walls,
			cut
		)
	end
	return total
end

return PassWriter
