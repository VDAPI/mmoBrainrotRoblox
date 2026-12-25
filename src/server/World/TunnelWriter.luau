--!strict
-- Open world S5 (Data/WorldLayout): carves the tunnel ways (Logic/TunnelWay, Data/Terrain/Tunnels) into
-- the terrain the maps and the filler mountains wrote, and dresses them:
--   * the rock: a lining of the tunnel's wall material round the passage, its halls and niches (blocks from the
--     mouth's plane, rounded on top), then the air, then the floor written cell by cell (as World/Build.tunnel: a Fill*
--     call fills whole cells and Roblox draws a filled column's surface half a cell over its fill), then the dock's
--     water;
--   * the beaten paths from the road to the first mouth and from the second mouth on: the top cells of the ground
--     turn to the path's material (no change of height);
--   * the dressing (Workspace.World.Tunnel_<way id>): mouth frames, lanterns with warm PointLights, timber, rails and
--     carts or crates, hammocks and the dock's boat, the traps' looks, the signpost at the road;
--   * 2026-12-23: a hall whose Blender set is imported (Data/Terrain/Tunnels Hall.model, placed by
--     World/WorldModelWriter) keeps no generated dressing, and its pits (Hall.shafts) are cut in the floor;
--   * the invisible walls of the two maps (their rim walls, World/Build.rimWalls, and square edges) that cross the
--     passage stand on the rock over its roof there (cut into pieces; the rest of each wall keeps its foot).
-- Called by WorldBuilder.buildLate once every map stands (the carving cuts what they wrote), and again after an admin
-- rebuild of a map a tunnel touches. Does nothing with the prototype off.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local BuildClock = require(script.Parent.BuildClock)

local Shared = ReplicatedStorage.Shared
local Log = require(Shared.Util.Log)
local Steps = require(Shared.Logic.Steps)
local TerrainLayers = require(Shared.Logic.TerrainLayers)
local TownModels = require(Shared.Util.TownModels)
local TunnelWay = require(Shared.Logic.TunnelWay)

local log = Log.new("TunnelWriter")

local TunnelWriter = {}

local VOXEL = 4
local LIFT = VOXEL / 2
local CHUNK = 64 -- studs of a floor read / write
local terrain = Workspace.Terrain

local function material(name: string, fallback: Enum.Material): Enum.Material
	local ok, m = pcall(function(): Enum.Material
		return (Enum.Material :: any)[name]
	end)
	return if ok and m then m else fallback
end

local function boxFrame(b: TunnelWay.Box): CFrame
	local at = Vector3.new(b.x, b.y, b.z)
	local dir = Vector3.new(b.dx, 0, b.dz)
	if dir.Magnitude < 1e-3 then
		return CFrame.new(at)
	end
	return CFrame.lookAt(at, at + dir)
end

local function upright(c: TunnelWay.Cylinder): CFrame
	-- Terrain:FillCylinder's axis is the frame's Y
	return CFrame.new(c.x, c.y, c.z)
end

-- The floor cells: every column whose middle lies on the floor (TunnelWay.floorOf) filled up to LIFT under it, unless
-- something solid fills the cell more. Chunks of CHUNK studs over the tunnel's box.
local function writeFloor(t: TunnelWay.Tunnel, floorMat: Enum.Material, pace: (() -> ())?)
	local box = t.line.box
	local pad = t.w + 40 -- halls and niches reach past the line's box
	local x0 = math.floor((box[1] - pad) / CHUNK) * CHUNK
	local z0 = math.floor((box[2] - pad) / CHUNK) * CHUNK
	local x1, z1 = box[3] + pad, box[4] + pad
	local lo, hi = math.huge, -math.huge
	for _, y in t.shape.floor do
		lo, hi = math.min(lo, y), math.max(hi, y)
	end
	local dock = t.dock
	if dock then
		lo = math.min(lo, dock.y - dock.depth)
	end
	for _, hall in t.halls do
		for _, pit in hall.shafts do
			lo = math.min(lo, hall.y - pit.depth)
		end
	end
	local yBottom = math.floor((lo - 3 * VOXEL) / VOXEL) * VOXEL
	local yTop = math.ceil((hi + VOXEL) / VOXEL) * VOXEL
	local cx = x0
	while cx < x1 do
		local cz = z0
		while cz < z1 do
			-- skip a chunk the floor misses (its centre and corners far from every floor)
			local any = false
			for gx = 0, CHUNK, 16 do
				Steps.pause()
				for gz = 0, CHUNK, 16 do
					if TunnelWay.floorOf(t, cx + gx, cz + gz, 12) then
						any = true
						break
					end
				end
				if any then
					break
				end
			end
			if any then
				local region = Region3.new(Vector3.new(cx, yBottom, cz), Vector3.new(cx + CHUNK, yTop, cz + CHUNK))
				local mats, occ = terrain:ReadVoxels(region, VOXEL)
				local size = mats.Size
				local changed = false
				for i = 1, size.X do
					Steps.pause()
					local x = cx + VOXEL * (i - 0.5)
					for k = 1, size.Z do
						local z = cz + VOXEL * (k - 0.5)
						local f = TunnelWay.floorOf(t, x, z)
						local inside = f ~= nil and TunnelWay.floorOf(t, x, z, 0) ~= nil
						if f then
							f -= TunnelWay.shaftDepth(t, x, z, TownModels.present)
							local top = f - LIFT
							for j = 1, size.Y do
								local cellBottom = yBottom + VOXEL * (j - 1)
								local solid = math.clamp((top - cellBottom) / VOXEL, 0, 1)
								if solid > 0 and (mats[i][j][k] == Enum.Material.Air or occ[i][j][k] < solid) then
									mats[i][j][k] = floorMat
									occ[i][j][k] = solid
									changed = true
								elseif
									inside
									and solid <= 0
									and mats[i][j][k] ~= Enum.Material.Air
									and cellBottom >= f
								then
									-- nothing solid over the floor inside the passage (a rounded cell the air missed)
									mats[i][j][k] = Enum.Material.Air
									occ[i][j][k] = 0
									changed = true
								end
							end
						end
					end
				end
				if changed then
					terrain:WriteVoxels(region, VOXEL, mats, occ)
				end
				if pace then
					pace()
				end
			end
			cz += CHUNK
		end
		cx += CHUNK
	end
end

-- The beaten path: along the polyline, the top solid cell of every column within half the width (and the one under
-- it) turns to `pathMat`; water, rock and the other path materials stay.
local KEEP: { [Enum.Material]: boolean } = {
	[Enum.Material.Water] = true,
	[Enum.Material.Rock] = true,
	[Enum.Material.Slate] = true,
	[Enum.Material.Basalt] = true,
	[Enum.Material.Cobblestone] = true,
	[Enum.Material.WoodPlanks] = true,
}

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Include
rayParams.FilterDescendantsInstances = { terrain }

local function groundY(x: number, z: number, from: number?): number?
	local hit = Workspace:Raycast(Vector3.new(x, from or 400, z), Vector3.new(0, -800, 0), rayParams)
	return if hit then hit.Position.Y else nil
end

local function paintPath(path: TunnelWay.Path, pace: (() -> ())?)
	local pathMat = material(path.material, Enum.Material.Ground)
	local line = TerrainLayers.line(path.pts)
	local half = path.width / 2
	local s = 0
	while s <= line.length do
		local x, z = TerrainLayers.pointAt(line, s)
		local y = groundY(x, z)
		if y then
			local bx = math.floor((x - half) / VOXEL) * VOXEL
			local bz = math.floor((z - half) / VOXEL) * VOXEL
			local by = math.floor((y - 12) / VOXEL) * VOXEL
			local side = math.ceil((2 * half + VOXEL) / VOXEL) * VOXEL
			local region = Region3.new(Vector3.new(bx, by, bz), Vector3.new(bx + side, by + 24, bz + side))
			local mats, occ = terrain:ReadVoxels(region, VOXEL)
			local size = mats.Size
			for i = 1, size.X do
				local px = bx + VOXEL * (i - 0.5)
				for k = 1, size.Z do
					local pz = bz + VOXEL * (k - 0.5)
					local d = TerrainLayers.nearest(line, px, pz)
					if d <= half then
						for j = size.Y, 1, -1 do
							local m = mats[i][j][k]
							if m ~= Enum.Material.Air and occ[i][j][k] > 0.05 then
								if not KEEP[m] then
									mats[i][j][k] = pathMat
									if j > 1 and mats[i][j - 1][k] ~= Enum.Material.Air then
										mats[i][j - 1][k] = pathMat
									end
								end
								break
							end
						end
					end
				end
			end
			terrain:WriteVoxels(region, VOXEL, mats, occ)
		end
		s += half * 1.5
		if pace then
			pace()
		end
	end
end

local function color(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function buildProp(folder: Folder, p: TunnelWay.Prop, y: number)
	local part = Instance.new("Part")
	part.Name = if p.hidden then "Boundary" else p.kind -- "Boundary": an intended invisible wall (auditInvisible)
	part.Anchored = true
	part.CanCollide = p.collide
	part.CanTouch = false
	part.CanQuery = p.collide and not p.hidden
	part.Transparency = if p.hidden then 1 else 0
	part.CastShadow = false
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Material = material(p.material, Enum.Material.Wood)
	part.Color = color(p.color)
	if p.shape == "Cylinder" then
		part.Shape = Enum.PartType.Cylinder
	end
	part.Size = Vector3.new(p.sx, p.sy, p.sz)
	local at = Vector3.new(p.x, y, p.z)
	local dir = Vector3.new(p.dx, 0, p.dz)
	local frame = if dir.Magnitude > 1e-3 then CFrame.lookAt(at, at + dir) else CFrame.new(at)
	frame *= CFrame.Angles(math.rad(p.pitch or 0), 0, math.rad(p.roll or 0))
	part.CFrame = frame
	local light = p.light
	if light then
		local pl = Instance.new("PointLight")
		pl.Color = color(light.color)
		pl.Range = light.range
		pl.Brightness = light.brightness
		pl.Shadows = false
		pl.Parent = part
	end
	part.Parent = folder
end

-- A map's invisible walls ("Boundary" parts) that cross the tunnel between its mouths: the piece over the passage
-- rises to stand on the rock over the roof, the rest keeps its foot. Returns the number of walls cut.
local function liftWalls(t: TunnelWay.Tunnel, folder: Instance): number
	local cut = 0
	for _, child in folder:GetChildren() do
		Steps.pause()
		if not (child:IsA("BasePart") and child.Name == "Boundary") then
			continue
		end
		local part = child :: BasePart
		local size, frame = part.Size, part.CFrame
		local look = frame.LookVector
		if math.abs(look.Y) > 0.1 or size.Z < size.X then
			continue
		end
		local bottom, top = frame.Position.Y - size.Y / 2, frame.Position.Y + size.Y / 2
		local half = size.Z / 2
		local a = frame.Position - look * half
		-- the stretch [u0, u1] (studs from `a`) that lies over the passage
		local u0, u1, roof = math.huge, -math.huge, -math.huge
		local u = 0
		while u <= size.Z do
			local p = a + look * u
			local r = TunnelWay.roofOf(t, p.X, p.Z, TunnelWay.WALL_PAD)
			if r then
				u0, u1 = math.min(u0, u), math.max(u1, u)
				roof = math.max(roof, r)
			end
			u += 1
		end
		local raise = roof + TunnelWay.ROOF / 2
		if u0 > u1 or bottom >= raise then
			continue
		end
		local pieces = {
			{ 0, math.max(0, u0 - 0.5), bottom },
			{ math.max(0, u0 - 0.5), math.min(size.Z, u1 + 0.5), raise },
			{ math.min(size.Z, u1 + 0.5), size.Z, bottom },
		}
		for _, piece in pieces do
			local len = piece[2] - piece[1]
			local foot = piece[3]
			if len > 0.5 and top - foot > 1 then
				local copy = part:Clone()
				local mid = a + look * ((piece[1] + piece[2]) / 2)
				copy.Size = Vector3.new(size.X, top - foot, len)
				copy.CFrame = CFrame.lookAt(
					Vector3.new(mid.X, (top + foot) / 2, mid.Z),
					Vector3.new(mid.X, (top + foot) / 2, mid.Z) + look
				)
				copy.Parent = folder
			end
		end
		part:Destroy()
		cut += 1
	end
	return cut
end

-- Carves, paints and dresses one tunnel under `root` (Workspace.World).
function TunnelWriter.write(root: Instance, t: TunnelWay.Tunnel, pace: (() -> ())?)
	local started = BuildClock.now()
	local wall = material(t.shape.wall, Enum.Material.Rock)
	local floorMat = material(t.shape.floorMaterial, Enum.Material.Ground)
	local carve = TunnelWay.carve(t, TownModels.present)
	for i, b in carve.shell do
		terrain:FillBlock(boxFrame(b), Vector3.new(b.sx, b.sy, b.sz), wall)
		if pace and i % 40 == 0 then
			pace()
		end
	end
	for _, c in carve.shellCylinders do
		Steps.pause()
		terrain:FillCylinder(upright(c), c.h, c.r, wall)
	end
	for _, b in carve.shellBalls do
		Steps.pause()
		terrain:FillBall(Vector3.new(b.x, b.y, b.z), b.r, wall)
	end
	if pace then
		pace()
	end
	for _, c in carve.airCylinders do
		Steps.pause()
		terrain:FillCylinder(upright(c), c.h, c.r, Enum.Material.Air)
	end
	for i, b in carve.air do
		terrain:FillBlock(boxFrame(b), Vector3.new(b.sx, b.sy, b.sz), Enum.Material.Air)
		if pace and i % 40 == 0 then
			pace()
		end
	end
	writeFloor(t, floorMat, pace)
	for _, c in carve.water do
		terrain:FillCylinder(upright(c), c.h, c.r, Enum.Material.Water)
	end
	for _, path in TunnelWay.paths(t) do
		paintPath(path, pace)
	end
	-- the dressing
	local name = `Tunnel_{t.id}`
	local old = root:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = name
	folder:SetAttribute("Way", t.id)
	folder.Parent = root
	local props = TunnelWay.props(t, TownModels.present)
	for i, p in props do
		local y = p.y
		if p.ground then
			y += groundY(p.x, p.z) or 0
		end
		buildProp(folder, p, y)
		if pace and i % 60 == 0 then
			pace()
		end
	end
	local cut = 0
	for _, mapId in { t.way.from, t.way.to } do
		local mapFolder = root:FindFirstChild(mapId)
		if mapFolder then
			cut += liftWalls(t, mapFolder)
		end
	end
	log:info(
		"tunnel %s: %d studs, %d props, %d walls lifted in %.2f s",
		t.id,
		math.floor(t.length),
		#props,
		cut,
		BuildClock.now() - started
	)
end

-- Every tunnel of the running layout (none with the prototype off).
function TunnelWriter.writeAll(root: Instance, pace: (() -> ())?): number
	local list = TunnelWay.all()
	for _, t in list do
		TunnelWriter.write(root, t, pace)
	end
	return #list
end

-- Whether a rebuild of `mapId` must carve the tunnels again (its terrain and walls came back whole).
function TunnelWriter.touches(mapId: string): boolean
	return #TunnelWay.forMap(mapId) > 0
end

return TunnelWriter
