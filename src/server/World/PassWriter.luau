--!strict
-- Open world S1 prototype (Data/WorldLayout): writes what of a walked pass between two open maps no
-- map writes (Logic/PassGap, Logic/PassTerrain; S1 Wolf Gorge from the city's north-west gate to Duskwood, S2
-- Spalony Bród from Duskwood to Ashen and Popielne Schody from Ashen to Frostpeak):
--   * the terrain of the strip between the two maps' written squares (TerrainWriter.writeRect; the maps write the
--     rest of the pass themselves: Logic/TownTerrain and Logic/RegionTerrain lay the pass over their own ground, so
--     the three meet exactly), with the pass's river where it crosses the strip,
--   * the invisible walls on the pass's rims (PassTerrain.walls) and the burnt bridge's timbers by a ford
--     (PassTerrain.props, grey placeholder parts) in Workspace.World.Pass_<way id>; S5: the rope bridge (planks,
--     posts, ropes, piers, invisible rails), the giant cairns and the mountain hut of the mountain shortcuts,
--   * the gaps in both maps' square-edge walls (World/Build.boundary: the city's) between the pass's walls (a region
--     with a free edge has no square wall; its rim walls across the pass's corridor are left out by RegionLayout).
-- Called by WorldBuilder.buildLate after the startup build (the strip does not depend on any map's terrain: the
-- maps' writes end where it starts) with a pause whenever the time slice is used, and again after an admin rebuild of
-- a map it touches (WorldBuilder.rebuild clears the map's square grown by 200 studs, which reaches into the strip).
-- Does nothing with the prototype off.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BuildClock = require(script.Parent.BuildClock)
local TerrainWriter = require(script.Parent.TerrainWriter)
local TownTerrainWriter = require(script.Parent.TownTerrainWriter)

local Shared = ReplicatedStorage.Shared
local Log = require(Shared.Util.Log)
local PassGap = require(Shared.Logic.PassGap)
local PassTerrain = require(Shared.Logic.PassTerrain)
local Steps = require(Shared.Logic.Steps)
local WorldLayout = require(Shared.Data.WorldLayout)
local WorldSeam = require(Shared.Logic.WorldSeam)
local WorldWays = require(Shared.Data.WorldWays)

local log = Log.new("PassWriter")

local PassWriter = {}

PassWriter.WALL_TOP = 300 -- studs over the floor, like the maps' edge walls
local TOP = 64 -- the strip's blocks are at least this tall (World/TerrainWriter `top`), more where the rock rises

-- Splits a map's square-edge walls (Build.boundary "Boundary" parts, axis-aligned) on the line `axis` = `value`
-- (axis "z": a north or south edge, the walls run along x; "x": an east or west edge, along z) between `lo` and `hi`
-- along the edge, keeping the pieces outside. Idempotent: a wall already cut there is left.
local function cutEdge(folder: Instance, axis: string, value: number, lo: number, hi: number): number
	local cut = 0
	local alongX = axis == "z"
	for _, child in folder:GetChildren() do
		if not (child:IsA("BasePart") and child.Name == "Boundary") then
			continue
		end
		local part = child :: BasePart
		local size, pos = part.Size, part.Position
		local square = math.abs(part.CFrame.LookVector.Z) > 0.999
		local long = if alongX then size.X else size.Z
		local thick = if alongX then size.Z else size.X
		local across = if alongX then pos.Z else pos.X
		local along = if alongX then pos.X else pos.Z
		if not square or long <= thick or math.abs(across - value) > thick / 2 + 2 then
			continue
		end
		local a1, a2 = along - long / 2, along + long / 2
		if a2 <= lo or a1 >= hi then
			continue
		end
		for _, piece in { { a1, math.min(lo, a2) }, { math.max(hi, a1), a2 } } do
			local len = piece[2] - piece[1]
			if len > 1 then
				local mid = (piece[1] + piece[2]) / 2
				local copy = part:Clone()
				copy.Size = if alongX then Vector3.new(len, size.Y, size.Z) else Vector3.new(size.X, size.Y, len)
				copy.CFrame = if alongX then CFrame.new(mid, pos.Y, pos.Z) else CFrame.new(pos.X, pos.Y, mid)
				copy.Parent = folder
			end
		end
		part:Destroy()
		cut += 1
	end
	return cut
end

-- Looks of the pass's parts (PassTerrain.props): the burnt bridge's charred timbers (S2), the rope bridge, the giant
-- cairns and the mountain hut (S5). `hidden` = an invisible rail (a "Boundary", WorldBuilder.auditInvisible).
type PropLook = { name: string, material: Enum.Material, color: Color3, hidden: boolean? }
local LOOKS: { [string]: PropLook } = {
	post = { name = "BurntPost", material = Enum.Material.Wood, color = Color3.fromRGB(38, 31, 27) },
	beam = { name = "BurntBeam", material = Enum.Material.Wood, color = Color3.fromRGB(38, 31, 27) },
	plank = { name = "BridgePlank", material = Enum.Material.WoodPlanks, color = Color3.fromRGB(128, 96, 64) },
	timber = { name = "BridgeTimber", material = Enum.Material.Wood, color = Color3.fromRGB(92, 68, 46) },
	rope = { name = "BridgeRope", material = Enum.Material.Fabric, color = Color3.fromRGB(150, 124, 86) },
	pier = { name = "BridgePier", material = Enum.Material.Slate, color = Color3.fromRGB(92, 88, 84) },
	barrier = { name = "Boundary", material = Enum.Material.SmoothPlastic, color = Color3.new(1, 1, 1), hidden = true },
	-- the bridge's own rails: hidden too, by their own name so a Blender bridge can take them (Data/WorldModels)
	rail = { name = "BridgeRail", material = Enum.Material.SmoothPlastic, color = Color3.new(1, 1, 1), hidden = true },
	stone = { name = "CairnStone", material = Enum.Material.Rock, color = Color3.fromRGB(118, 116, 110) },
	log = { name = "HutWall", material = Enum.Material.WoodPlanks, color = Color3.fromRGB(104, 76, 50) },
	roof = { name = "HutRoof", material = Enum.Material.WoodPlanks, color = Color3.fromRGB(66, 50, 40) },
	chimney = { name = "HutChimney", material = Enum.Material.Cobblestone, color = Color3.fromRGB(108, 104, 98) },
}

-- One part of the pass (PassTerrain.props): a block from a to b, `w` wide and `h` (default `w`) high across.
local function timber(folder: Folder, prop: PassTerrain.Prop)
	local a = Vector3.new(prop.a[1], prop.a[2], prop.a[3])
	local b = Vector3.new(prop.b[1], prop.b[2], prop.b[3])
	local dir = b - a
	if dir.Magnitude < 0.5 then
		return
	end
	local look = LOOKS[prop.kind] or LOOKS.beam
	local up = if math.abs(dir.Unit.Y) > 0.9 then Vector3.xAxis else Vector3.yAxis
	local p = Instance.new("Part")
	p.Name = look.name
	p.Anchored = true
	p.Material = look.material
	p.Color = look.color
	p.Size = Vector3.new(prop.w, prop.h or prop.w, dir.Magnitude)
	p.CFrame = CFrame.lookAt((a + b) / 2, b, up)
	if look.hidden then
		p.Transparency = 1
		p.CanQuery = false
		p.CanTouch = false
	elseif prop.kind == "rope" then
		p.CanCollide = false -- the invisible rails hold the walker; the ropes only show
	end
	p.Parent = folder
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
-- terrain blocks written. Owner 2026-12-17: a pass without a strip (the Wolf Gorge over Podgórze, Data/Lands) still
-- gets its walls and props; its walls stop where a land's rectangle starts (WorldSeam.clipOffLands).
function PassWriter.writeAll(root: Instance, pace: (() -> ())?): number
	if TownTerrainWriter.MARGIN ~= PassGap.CITY_MARGIN then
		log:warn("the city's terrain margin %d is not PassGap's %d", TownTerrainWriter.MARGIN, PassGap.CITY_MARGIN)
	end
	local strips: { [string]: PassGap.Gap } = {}
	for _, gap in PassGap.all() do
		strips[gap.pass.id] = gap
	end
	local total = 0
	for _, way in WorldWays do
		local pass = PassTerrain.get(way.id)
		if not pass or not WorldLayout.isOpen(way.from) or not WorldLayout.isOpen(way.to) then
			continue
		end
		local started = BuildClock.now()
		local blocks, writing = 0, 0
		local gap = strips[pass.id]
		if gap then
			local r = gap.rect
			blocks, writing = TerrainWriter.writeRect(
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
		end
		local name = `Pass_{pass.id}`
		local old = root:FindFirstChild(name)
		if old then
			old:Destroy()
		end
		local folder = Instance.new("Folder")
		folder.Name = name
		folder.Parent = root
		local walls = WorldSeam.clipOffLands(pass.walls())
		for i, seg in walls do
			wall(folder, seg)
			if pace and i % 50 == 0 then
				pace()
			end
		end
		for _, prop in pass.props() do
			Steps.pause()
			timber(folder, prop)
		end
		-- both maps' square-edge walls open between the pass's walls where they cross the squares' edges
		local cut = 0
		for _, mapId in { pass.way.from, pass.way.to } do
			local sq = WorldSeam.square(mapId)
			local mapFolder = root:FindFirstChild(mapId)
			if not sq or not mapFolder then
				continue
			end
			local axes = { "z", "z", "x", "x" }
			local lines = { sq.z - sq.hz, sq.z + sq.hz, sq.x - sq.hx, sq.x + sq.hx }
			for i, axis in axes do
				local lo, hi = pass.edgeGapAt(axis, lines[i])
				if lo and hi then
					cut += cutEdge(mapFolder, axis, lines[i], lo, hi)
				end
			end
		end
		log:info(
			"pass %s: %d blocks in %.2f s (WriteVoxels %.2f s), %d walls, %d edge walls cut",
			pass.id,
			blocks,
			BuildClock.now() - started,
			writing,
			#walls,
			cut
		)
	end
	return total
end

return PassWriter
