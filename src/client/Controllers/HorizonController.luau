--!strict
-- W12: the land beyond the edge of the map the player is on (Data/Horizons, Logic/HorizonGen): parts built on this
-- client only (no server parts, no collision, no queries, no shadows), the kit's landmark models (Data/Horizons
-- landmarks, ReplicatedStorage.Assets.Kit) among them. Rebuilt when the map, the phase or the graphics level changes;
-- the low level gets the coarse ring. Looks only. Open world S1: pieces over the neighbour map or a walked way are left
-- out, and a walk across (no loading screen) swaps the ring at once.
-- 2026-12-27: the far vistas are a set of their own (`buildFar`): a walk between two maps that see the same mountains
-- (Horizons `vistas`: the city and the Meadows) swaps the ring and leaves them standing.
-- Night perf pass: the ring is built over a few frames (BUILD_BUDGET seconds of part creation per frame; a ring is
-- ~150-450 parts and a few landmark clones), so the walk across a seam does not build it in one frame.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Horizons = require(ReplicatedStorage.Shared.Data.Horizons)
local HorizonGen = require(ReplicatedStorage.Shared.Logic.HorizonGen)
local KitAssets = require(ReplicatedStorage.Shared.Util.KitAssets)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local FrameProbe = require(script.Parent.Parent.Util.FrameProbe)
local State = require(script.Parent.Parent.UI.State)
local WorldRegions = require(ReplicatedStorage.Shared.Logic.WorldRegions)

local HorizonController = {}
HorizonController.Name = "HorizonController"
HorizonController.Deps = { "WorldController" }

local WorldController: any
local folder: Folder -- the map's ring
local farFolder: Folder -- the far vistas, those on their way out too
local shown: string? = nil -- "<map>|<low>" being shown
local farShown: string? = nil -- the map whose far vistas stand
local farModel: Folder? = nil
local farReady = false -- the far vistas stand, faded in

local CHECK_EVERY = 1
local BUILD_BUDGET = 0.002
local FADE = 2 -- seconds a far vista takes to come and go when a walk changes the map
local FADE_STEPS = 16
local PULL_STEP = 2 -- studs the camera moves before the pulled vistas follow it
local COVER_PAD = 40 -- studs between a horizon piece and the neighbour's land or a way (open world S1)

local function low(): boolean
	return State.Get({ "account", "settings", "quality" }) == "low"
end

-- The vistas pulled toward the camera (Horizons `pull`): each part with its place for a camera at the world's origin.
type Pulled = { root: Instance, def: Horizons.Horizon, parts: { BasePart }, home: { CFrame }, at: Vector3? }
local pulled: { Pulled } = {}

local function follow()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local eye = camera.CFrame.Position
	for i = #pulled, 1, -1 do
		local vista = pulled[i]
		if vista.root.Parent == nil then
			table.remove(pulled, i)
		elseif #vista.parts > 0 and (not vista.at or (vista.at - eye).Magnitude >= PULL_STEP) then
			vista.at = eye
			local shift = Vector3.new(HorizonGen.drift(vista.def, eye.X, eye.Y, eye.Z))
			local places = table.create(#vista.home)
			for k, home in vista.home do
				places[k] = home + shift
			end
			Workspace:BulkMoveTo(vista.parts, places, Enum.BulkMoveMode.FireCFrameChanged)
		end
	end
end

local function part(piece: HorizonGen.Piece, origin: Vector3): BasePart
	local p: BasePart
	if piece.shape == "wedge" then
		p = Instance.new("WedgePart")
	else
		p = Instance.new("Part")
	end
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Locked = true
	p.Material = if piece.material == "Rock"
		then Enum.Material.Rock
		elseif piece.material == "Snow" then Enum.Material.Snow
		else Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Color = Color3.fromHex(piece.color)
	p.Size = Vector3.new(piece.sx, piece.sy, piece.sz)
	p.CFrame = CFrame.new(origin + Vector3.new(piece.x, piece.y, piece.z))
		* CFrame.Angles(0, math.rad(piece.yaw), 0)
		* CFrame.Angles(math.rad(piece.tilt), 0, 0)
	if piece.shape == "ellipsoid" then
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = p
	end
	return p
end

-- W17: a slow plume of dark smoke over the top of a landmark (a volcano) and an orange glow inside its crater.
local function smoke(landmark: Model, isLow: boolean)
	local cf, size = landmark:GetBoundingBox()
	local top = Instance.new("Part")
	top.Name = "Plume"
	top.Anchored = true
	top.CanCollide = false
	top.CanQuery = false
	top.CanTouch = false
	top.Transparency = 1
	top.Size = Vector3.new(size.X * 0.2, 1, size.Z * 0.2)
	top.CFrame = CFrame.new(cf.Position + Vector3.new(0, size.Y / 2 - size.Y * 0.04, 0))
	top.Parent = landmark
	local e = Instance.new("ParticleEmitter")
	e.Texture = "rbxasset://textures/particles/smoke_main.dds"
	e.Color = ColorSequence.new(Color3.fromHex("#3A3230"), Color3.fromHex("#6A605A"))
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.4),
		NumberSequenceKeypoint.new(0.7, 0.7),
		NumberSequenceKeypoint.new(1, 1),
	})
	e.Size = NumberSequence.new(size.X * 0.12, size.X * 0.45)
	e.Lifetime = NumberRange.new(20, 28)
	e.Speed = NumberRange.new(size.Y * 0.03, size.Y * 0.05)
	e.SpreadAngle = Vector2.new(8, 8)
	e.Acceleration = Vector3.new(size.Y * 0.004, 0, 0)
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = NumberRange.new(-5, 5)
	e.LightInfluence = 1
	e.Rate = if isLow then 0.6 else 1.4
	e.Parent = top
	local glow = Instance.new("PointLight")
	glow.Color = Color3.fromHex("#FF7A30")
	glow.Range = 60
	glow.Brightness = 3
	glow.Parent = top
end

-- The far vistas (Horizons `far`) come and go over FADE seconds: they stand in plain sight while the player crosses a
-- border of the open world. `out` = away and destroyed.
local function fade(vista: Instance, out: boolean, done: (() -> ())?)
	task.spawn(function()
		for i = 1, FADE_STEPS do
			if vista.Parent == nil then
				return
			end
			local t = i / FADE_STEPS
			for _, p in vista:GetDescendants() do
				if p:IsA("BasePart") then
					p.Transparency = if out then t else 1 - t
				end
			end
			task.wait(FADE / FADE_STEPS)
		end
		if out then
			vista:Destroy()
		end
		if done then
			done()
		end
	end)
end

local function clear()
	folder:ClearAllChildren()
	shown = nil
end

local function clearFar()
	if farModel then
		fade(farModel, true)
	end
	farModel, farShown = nil, nil
	farReady = false
end

-- True when every `far` landmark's model is in the kit (else the far arcs' plain massifs stand in for them).
local function farModels(def: Horizons.Horizon): boolean
	local any = false
	for _, mark in def.landmarks do
		if mark.far then
			local template, height = KitAssets.model(mark.model)
			if not template or height <= 0 then
				return false
			end
			any = true
		end
	end
	return any
end

-- A part already at `share` of its size joins the set `set`: its place moves with the camera from now on.
local function pullPart(set: Pulled, p: BasePart)
	if (set.def.pull or 1) < 1 then
		table.insert(set.parts, p)
		table.insert(set.home, p.CFrame)
		set.at = nil
	end
end

local function pulledSet(root: Instance, def: Horizons.Horizon): Pulled
	local set: Pulled = { root = root, def = def, parts = {}, home = {} }
	if (def.pull or 1) < 1 then
		table.insert(pulled, set)
	end
	return set
end

-- A pace for a build: call it after every piece; it yields a frame whenever BUILD_BUDGET is spent and answers whether
-- the build should go on (`alive`). `done` ends it.
local function pacer(alive: () -> boolean): (() -> boolean, () -> ())
	local started = os.clock()
	local probe = FrameProbe.start()
	local function pace(): boolean
		if os.clock() - started < BUILD_BUDGET then
			return true
		end
		FrameProbe.stop("Horizon.build", probe)
		task.wait()
		started = os.clock()
		probe = FrameProbe.start()
		return alive()
	end
	return pace, function()
		FrameProbe.stop("Horizon.build", probe)
	end
end

-- Builds the far vistas of `mapId` (the kit's massifs, or the far arcs' plain ones) and fades them in.
local function buildFar(mapId: string)
	local map = Maps.get(mapId)
	local def = Horizons.get(mapId)
	if not map or not def then
		return
	end
	local origin = Vector3.new(map.offset.x, map.offset.y, map.offset.z)
	local far = Instance.new("Folder")
	far.Name = "Far"
	far.Parent = farFolder
	farModel = far
	local pace, done = pacer(function()
		return farModel == far
	end)
	local share = def.pull or 1
	local set = pulledSet(far, def)
	if farModels(def) then
		for _, mark in def.landmarks do
			if not mark.far then
				continue
			end
			local template, height = KitAssets.model(mark.model)
			local copy = (template :: Model):Clone()
			copy:ScaleTo(mark.height / height * share)
			local x, z = HorizonGen.at(mark.deg, mark.dist)
			-- the model's front (+Z) toward the map's centre
			copy:PivotTo(
				CFrame.new((origin + Vector3.new(x, def.groundY - mark.height * 0.04, z)) * share)
					* CFrame.Angles(0, math.rad((mark.turn or 0) - mark.deg), 0)
			)
			for _, p in copy:GetDescendants() do
				if p:IsA("BasePart") then
					p.Anchored = true
					p.CanCollide = false
					p.CanQuery = false
					p.CanTouch = false
					p.CastShadow = false
					p.Transparency = 1
					pullPart(set, p)
				end
			end
			copy.Parent = far
			if not pace() then
				return
			end
		end
	else
		for _, piece in HorizonGen.pieces(mapId) do
			if not piece.far then
				continue
			end
			local p = part(piece, origin)
			p.Transparency = 1
			p.Size *= share
			p.CFrame = p.CFrame.Rotation + p.Position * share
			p.Parent = far
			pullPart(set, p)
			if not pace() then
				return
			end
		end
	end
	fade(far, false, function()
		farReady = farReady or farModel == far
	end)
	done()
end

-- Builds the ring of `mapId` for the key `key` (= `shown`), without its far vistas; stops when `shown` changes meanwhile
-- (a clear).
local function build(mapId: string, isLow: boolean, key: string)
	local map = Maps.get(mapId)
	local def = Horizons.get(mapId)
	if not map or not def then
		return
	end
	local origin = Vector3.new(map.offset.x, map.offset.y, map.offset.z)
	local model = Instance.new("Model")
	model.Name = `Horizon_{mapId}`
	model.Parent = folder
	local pace, done = pacer(function()
		return shown == key and model.Parent == folder
	end)
	local share = def.pull or 1
	local near = pulledSet(model, def)
	for _, piece in HorizonGen.pieces(mapId, isLow) do
		if piece.far then
			continue
		end
		-- open world S1: no painted land over the neighbour map or a walked way (Logic/WorldRegions.covered)
		local pad = math.max(piece.sx, piece.sz) / 2 + COVER_PAD
		if not WorldRegions.covered(origin.X + piece.x, origin.Z + piece.z, mapId, pad) then
			part(piece, origin).Parent = model
		end
		if not pace() then
			return
		end
	end
	for _, mark in def.landmarks do
		if mark.far then
			continue
		end
		local template, height = KitAssets.model(mark.model)
		local x, z = HorizonGen.at(mark.deg, mark.dist)
		if template and height > 0 and WorldRegions.covered(origin.X + x, origin.Z + z, mapId, COVER_PAD) then
			template = nil
		end
		if template and height > 0 then
			local copy = template:Clone()
			local scale = if mark.vista then share else 1
			copy:ScaleTo(mark.height / height * scale)
			copy:PivotTo(
				CFrame.new((origin + Vector3.new(x, def.groundY - mark.height * 0.04, z)) * scale)
					* CFrame.Angles(0, math.rad(mark.turn or 0), 0)
			)
			if mark.vista then
				for _, p in copy:GetDescendants() do
					if p:IsA("BasePart") then
						p.Anchored = true
						pullPart(near, p)
					end
				end
			end
			copy.Parent = model
			if mark.smoke then
				smoke(copy, isLow)
			end
		end
		if not pace() then
			return
		end
	end
	done()
end

local function check()
	local mapId = State.Get({ "character", "location", "map" })
	local playing = State.Get({ "session", "phase" }) == "playing"
	if type(mapId) ~= "string" or not playing or WorldController.IsLoading() or not Horizons.get(mapId) then
		if shown then
			clear()
			clearFar()
		end
		return
	end
	local vistas = HorizonGen.vistasOf(mapId)
	if vistas ~= farShown then
		clearFar()
		farShown = vistas
		task.spawn(buildFar, vistas)
	end
	local isLow = low()
	local key = `{mapId}|{isLow}`
	if key == shown then
		return
	end
	clear()
	shown = key
	build(mapId, isLow, key)
end

-- True when the map's far vistas stand, faded in (the welcome flight waits for them behind the black).
function HorizonController.FarReady(): boolean
	return farReady
end

function HorizonController.Init(registry)
	WorldController = registry.Get("WorldController")
	folder = Instance.new("Folder")
	folder.Name = "Vaelthorn_Horizon"
	folder.Parent = Workspace
	farFolder = Instance.new("Folder")
	farFolder.Name = "Vaelthorn_HorizonFar"
	farFolder.Parent = Workspace
end

function HorizonController.Start()
	RunService.PreRender:Connect(follow)
	task.spawn(function()
		while true do
			local ok, err = pcall(function()
				check()
			end)
			if not ok then
				warn(`[Horizon] {err}`)
			end
			task.wait(CHECK_EVERY)
		end
	end)
end

return HorizonController
