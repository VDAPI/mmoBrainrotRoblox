--!strict
-- Open world (Data/WorldLayout): places the landmark models of the regions and passes (Data/WorldModels,
-- Logic/WorldModels; swiat R03/R04, PLAN §9) once every terrain stands:
--   * the base height: the lowest terrain under the placement's samples (rays down, water counted only where asked),
--     less its sink, or its fixed height (a backdrop past the world's edge), measured once per server;
--   * the terrain pads: a knoll, a levelled foot, a bank under a ramp's end (voxels read and rewritten round each pad:
--     the ground set `h` over the base inside `rIn`, eased back into the old ground by `rOut`);
--   * 2026-12-23: the relief: the ground drawn along the model's own ground mesh (Geo.relief), after the pads;
--   * R09: the holes (the oasis's basin, the crypt's cut): the ground inside cleared down under the base;
--   * the model from ReplicatedStorage.Assets.Kit.world (Util/KitAssets template, scaled from its measured box to the
--     Blender size, pivot the box's bottom centre) painted by its mesh names, its import marker hidden, streamed with
--     the area round it or (a backdrop) to every player; its lights (the lanterns lit at night through the client's
--     TownFxController "lamp", the rest always on); the windmill's sails turning on the client (TownFxController
--     "sail" round a "sailAxle" along the hub);
--   * R05: a set's pieces (the outposts' gate, wagon, stable, board, signpost, campfire: Logic/WorldModels.active) each
--     a clone of the set's template keeping only its own meshes, on the ground under its own footprint; client smoke
--     and flames at the art's points (TownFxController "smoke"/"fire", FxColor);
--   * the invisible collision (Util/TownModels.collide, "Collide" parts in WorldModelCollision_<id>), and the
--     placeholder parts a model replaces (the burnt ford's grey timbers of World/PassWriter) removed.
-- A model not imported yet (or the kit switched off) is skipped without a word, and its pads are not written: the
-- world stays as it was. 2026-12-26: WorldBuilder.buildLate places each model as soon as the ground round it is done, the
-- nearest to a player first (start + run, Logic/ModelOrder), not all of them after the last map. Called again after an admin rebuild of a map (the base
-- heights are kept, so the pads land where they did).

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local BlueprintBuild = require(Shared.Util.BlueprintBuild)
local KitAssets = require(Shared.Util.KitAssets)
local Log = require(Shared.Util.Log)
local ModelOrder = require(Shared.Logic.ModelOrder)
local Steps = require(Shared.Logic.Steps)
local TownModels = require(Shared.Util.TownModels)
local TerrainLayers = require(Shared.Logic.TerrainLayers)
local WorldModels = require(Shared.Logic.WorldModels)

local log = Log.new("WorldModelWriter")

local WorldModelWriter = {}

WorldModelWriter.FOLDER = "WorldModels"
local VOXEL = 4
local RAY_TOP = 1200
local RAY_DEPTH = 2400
local BATCH = 40 -- collision pieces joining the world between two pauses

local bases: { [string]: number } = {} -- placement id -> base height (world y), measured once

local function pos(p: { number }): Vector3
	return TownModels.pos(p)
end

local function frameOf(place: WorldModels.Place, base: number): CFrame
	return CFrame.new(place.x, base, place.z) * CFrame.Angles(0, math.rad(place.rot), 0)
end

-- The terrain's top at (x, z) (water too when `water`), nil when there is no terrain under it.
local dryRay, wetRay = RaycastParams.new(), RaycastParams.new()
for _, params in { dryRay, wetRay } do
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { Workspace.Terrain }
end
dryRay.IgnoreWater = true
local function groundAt(x: number, z: number, water: boolean): number?
	local params = if water then wetRay else dryRay
	local hit = Workspace:Raycast(Vector3.new(x, RAY_TOP, z), Vector3.new(0, -RAY_DEPTH, 0), params)
	return if hit then hit.Position.Y else nil
end

local function baseOf(entry: any): number?
	local p: WorldModels.Placement = entry.placement
	-- (what a land's outpost wears lies on its piece: at that one's base, also where a pad was written since)
	local cached = bases[p.over or p.id]
	if cached then
		return cached
	end
	local ground = p.ground
	local base: number? = ground.y
	if base == nil then
		local low: number? = nil
		local samples: { { number } } = ground.samples or { { 0, 0 } }
		for _, s in samples do
			local x, z = WorldModels.point(entry.place, s[1], s[2])
			local h = groundAt(x, z, ground.water == true)
			if h and (low == nil or h < low) then
				low = h
			end
		end
		if low == nil then
			return nil
		end
		base = low - (ground.sink or 0)
	end
	bases[p.id] = base :: number
	return base
end

local function solidMaterial(m: Enum.Material): boolean
	return m ~= Enum.Material.Air and m ~= Enum.Material.Water
end

-- Redraws the ground's columns in the square `reach` round (px, pz), between the world heights `lowest` and `highest`: each
-- filled up to `fill(x, z, top)` (`top` its old ground, `surface` whether its fresh cells take `material`), nil: left.
local function fillGround(
	px: number,
	pz: number,
	reach: number,
	lowest: number,
	highest: number,
	material: Enum.Material,
	fill: (x: number, z: number, top: number) -> (number?, boolean)
)
	local region =
		Region3.new(Vector3.new(px - reach, lowest, pz - reach), Vector3.new(px + reach, highest, pz + reach))
			:ExpandToGrid(VOXEL)
	local terrain = Workspace.Terrain
	local materials, occupancies = terrain:ReadVoxels(region, VOXEL)
	local size = materials.Size
	local lo = region.CFrame.Position - region.Size / 2
	for i = 1, size.X do
		Steps.pause()
		local cx = lo.X + (i - 0.5) * VOXEL
		for k = 1, size.Z do
			local cz = lo.Z + (k - 0.5) * VOXEL
			-- the column's old top and its material
			local top, topMaterial = lo.Y, material
			for j = size.Y, 1, -1 do
				local m = materials[i][j][k]
				local occ = occupancies[i][j][k]
				if occ > 0 and solidMaterial(m) then
					top = lo.Y + (j - 1) * VOXEL + occ * VOXEL
					topMaterial = m
					break
				end
			end
			local h, surface = fill(cx, cz, top)
			if not h then
				continue
			end
			local fresh = if surface then material else topMaterial
			for j = 1, size.Y do
				local bottom = lo.Y + (j - 1) * VOXEL
				local share = math.clamp((h - bottom) / VOXEL, 0, 1)
				local m = materials[i][j][k]
				if share > 0 then
					if not solidMaterial(m) or occupancies[i][j][k] <= 0 then
						materials[i][j][k] = fresh
					end
					occupancies[i][j][k] = share
				elseif m ~= Enum.Material.Water then
					materials[i][j][k] = Enum.Material.Air
					occupancies[i][j][k] = 0
				end
			end
		end
	end
	terrain:WriteVoxels(region, VOXEL, materials, occupancies)
end

-- One pad: the ground inside `rIn` of the pad's centre drawn at base + h (WorldModels.padFill), eased into the old ground by `rOut`.
local function writePad(pad: WorldModels.Pad, frame: CFrame, base: number)
	local centre = frame * pos({ pad.x, pad.y, 0 })
	local px, pz = centre.X, centre.Z
	local target = base + pad.h
	local ok, padMaterial = pcall(function(): Enum.Material
		return (Enum.Material :: any)[pad.material]
	end)
	if not ok then
		padMaterial = Enum.Material.Ground
	end
	fillGround(px, pz, pad.rOut + VOXEL, target - 32, target + 112, padMaterial, function(x, z, top)
		local r = math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
		if r > pad.rOut then
			return nil, false
		end
		return WorldModels.padFill(pad, r, base, top), r <= pad.rIn and not pad.keep
	end)
end

-- 2026-12-23: the ground along the model's own ground mesh (Geo.relief), after the pads, before the holes.
local function writeRelief(relief: WorldModels.Relief, place: WorldModels.Place, base: number)
	local nx, ny = relief.nx, #relief.z // relief.nx
	local w, d = (nx - 1) * relief.step, (ny - 1) * relief.step
	local px, pz = WorldModels.point(place, relief.x + w / 2, relief.y + d / 2)
	local reach = math.sqrt(w * w + d * d) / 2 + VOXEL
	fillGround(px, pz, reach, base - 32, base + 112, Enum.Material.Grass, function(x, z)
		local h = WorldModels.reliefHeight(relief, WorldModels.toLocal(place, x, z))
		return if h then base + h - TerrainLayers.LIFT else nil, true
	end)
end

-- R09: one hole (Logic/WorldModels.holeFill): every column inside it cleared of ground down to base - depth there
-- (water left as it is), after the pads; 2026-12-24: one with `water` filled up to it, a voxel the ground fills half of
-- staying ground (a voxel holds one of the two).
local function writeHole(hole: WorldModels.Hole, place: WorldModels.Place, base: number)
	local frame = frameOf(place, base)
	local centre = frame * pos({ hole.x, hole.y, 0 })
	local reach = math.max(hole.rx, hole.ry) * (if hole.rect then math.sqrt(2) else 1) + VOXEL
	local region = Region3.new(
		Vector3.new(centre.X - reach, base - hole.depth - 8, centre.Z - reach),
		Vector3.new(centre.X + reach, base + (hole.top or 64), centre.Z + reach)
	):ExpandToGrid(VOXEL)
	local terrain = Workspace.Terrain
	local materials, occupancies = terrain:ReadVoxels(region, VOXEL)
	local size = materials.Size
	local lo = region.CFrame.Position - region.Size / 2
	for i = 1, size.X do
		Steps.pause()
		local cx = lo.X + (i - 0.5) * VOXEL
		for k = 1, size.Z do
			local cz = lo.Z + (k - 0.5) * VOXEL
			local bx, by = WorldModels.toLocal(place, cx, cz)
			local floor = WorldModels.holeFill(hole, bx, by, base)
			if not floor then
				continue
			end
			for j = 1, size.Y do
				local bottom = lo.Y + (j - 1) * VOXEL
				local m = materials[i][j][k]
				if m == Enum.Material.Water or not solidMaterial(m) then
					continue
				end
				local keep = math.clamp((floor - bottom) / VOXEL, 0, 1)
				local wet = if hole.water then math.clamp((base + hole.water - bottom) / VOXEL, 0, 1) else 0
				if wet > keep and keep < 0.5 then
					materials[i][j][k] = Enum.Material.Water
					occupancies[i][j][k] = wet
				elseif keep <= 0 then
					materials[i][j][k] = Enum.Material.Air
					occupancies[i][j][k] = 0
				else
					occupancies[i][j][k] = math.min(occupancies[i][j][k], keep)
				end
			end
		end
	end
	terrain:WriteVoxels(region, VOXEL, materials, occupancies)
end

local function holder(name: string, cf: CFrame, parent: Instance): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = Vector3.new(0.2, 0.2, 0.2)
	part.Transparency = 1
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Locked = true
	part.CFrame = cf
	part.Parent = parent
	return part
end

-- The name of a mesh without Import 3D's additions, or of the "<piece>_Node" Model that keeps it.
local function meshName(part: Instance): string
	local function clean(name: string): string
		return (string.gsub(string.gsub(name, "%.%d+$", ""), "_Node$", ""))
	end
	local name = clean(part.Name)
	local parent = part.Parent
	if not string.find(name, "__", 1, true) and parent and parent:IsA("Model") then
		name = clean(parent.Name)
	end
	return name
end

-- Paints the placed model, hides its marker, its shadowless meshes; tags the spinning ones.
local function dress(id: string, geo: WorldModels.Geo, frame: CFrame, model: Model)
	KitAssets.paintNamed(model, geo.colors, {}, geo.transparent)
	Steps.pause()
	local build = `WorldModel_{id}`
	local spins: { WorldModels.Spin } = geo.spin or {}
	-- each turning group is its own "sail" for the client: its parts and its axle share a Build name
	local function spinBuild(i: number): string
		return if i == 1 then build else `{build}_spin{i}`
	end
	for _, d in model:GetDescendants() do
		if not d:IsA("BasePart") then
			continue
		end
		local name = meshName(d)
		local base = string.match(name, "^(.-)__") or name
		if string.find(name, "__ref", 1, true) then
			d.Transparency = 1
			d.CastShadow = false
		elseif table.find(geo.shadowless, base) then
			d.CastShadow = false
		end
		for i, spin in spins do
			if string.sub(base, 1, #spin.prefix) == spin.prefix then
				d:SetAttribute("Fx", "sail")
				d:SetAttribute("Build", spinBuild(i))
				CollectionService:AddTag(d, BlueprintBuild.FX_TAG)
				break
			end
		end
	end
	for i, spin in spins do
		-- the axle along Blender y = the frame's Z: the part's local X turned onto it (TownFxController turns the
		-- sails about the axle's local X)
		local axle = holder("SailAxle", frame * CFrame.new(pos(spin.p)) * CFrame.Angles(0, math.pi / 2, 0), model)
		axle:SetAttribute("Fx", "sailAxle")
		axle:SetAttribute("Build", spinBuild(i))
		if spin.speed then
			axle:SetAttribute("SpinSpeed", spin.speed)
		end
		CollectionService:AddTag(axle, BlueprintBuild.FX_TAG)
	end
	for _, l in geo.lights do
		local light = holder("Light", frame * CFrame.new(pos(l.p)), model)
		local point = Instance.new("PointLight")
		point.Range = l.range
		point.Brightness = l.brightness
		point.Color = Color3.fromHex(l.color)
		point.Shadows = false
		point.Parent = light
		if l.lamp then
			light:SetAttribute("Fx", "lamp")
			light:SetAttribute("Build", build)
			CollectionService:AddTag(light, BlueprintBuild.FX_TAG)
		end
	end
	local effects: { WorldModels.Fx } = geo.fx or {}
	for _, fx in effects do
		-- R05: the client's smoke or flames (TownFxController), tinted by FxColor when the art asks
		local point = holder("Fx", frame * CFrame.new(pos(fx.p)), model)
		point:SetAttribute("Fx", fx.kind)
		point:SetAttribute("Build", build)
		if fx.color then
			point:SetAttribute("FxColor", Color3.fromHex(fx.color))
		end
		CollectionService:AddTag(point, BlueprintBuild.FX_TAG)
	end
end

-- R05: a set's piece keeps only its own meshes (named `prefix...`); the rest of the template (the other pieces, the
-- import marker) goes.
local function keepPiece(model: Model, prefix: string)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and d.Parent and string.sub(meshName(d), 1, #prefix) ~= prefix then
			d:Destroy()
		end
	end
	for _, d in model:GetDescendants() do
		if d:IsA("Model") and #d:GetDescendants() == 0 then
			d:Destroy()
		end
	end
end

-- 2026-12-25: the meshes of the placement's `leave` (their names without "__<Material>") go.
local function leaveOut(model: Model, names: { string })
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and d.Parent then
			local name = meshName(d)
			if table.find(names, string.match(name, "^(.-)__") or name) then
				d:Destroy()
			end
		end
	end
end

local function removeReplaced(root: Instance, p: WorldModels.Placement)
	local replaces = p.replaces
	if not replaces then
		return
	end
	local folder = root:FindFirstChild(replaces.folder)
	if not folder then
		return
	end
	for _, child in folder:GetChildren() do
		if table.find(replaces.names, child.Name) then
			child:Destroy()
		end
	end
end

-- Places one model (nil when it is not imported or has no ground under it).
local function placeOne(entry: any, root: Instance, parent: Instance): Model?
	local p: WorldModels.Placement = entry.placement
	local geo: WorldModels.Geo = entry.geo
	if not TownModels.present(geo.model) then
		return nil
	end
	if p.over and not parent:FindFirstChild(`WorldModel_{p.over}`) then
		return nil -- its piece does not stand
	end
	local template, height = KitAssets.model(geo.model)
	if not template or height <= 0 then
		return nil
	end
	local base = baseOf(entry)
	if not base then
		log:warn("no ground under the world model %s: left out", p.id)
		return nil
	end
	local frame = frameOf(entry.place, base)
	for _, pad in WorldModels.padsOf(p, false) do
		writePad(pad, frame, base)
	end
	if geo.relief then
		writeRelief(geo.relief, entry.place, base)
	end
	for _, pad in WorldModels.padsOf(p, true) do
		writePad(pad, frame, base)
	end
	for _, hole in (p.holes or {}) :: { any } do
		writeHole(hole, entry.place, base)
	end
	local lo, hi = geo.box.min, geo.box.max
	local pivot = CFrame.new(pos({ (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2, lo[3] }))
	local origin = geo.origin
	if geo.piece and origin then
		-- the piece's frame (its art point `origin` turned by `yaw`) onto the placement's frame
		pivot = CFrame.Angles(0, -math.rad(geo.yaw or 0), 0)
			* CFrame.new(pos({ -origin[1], -origin[2], -origin[3] }))
			* pivot
	end
	local placed = KitAssets.place({
		template = template,
		cframe = frame * pivot,
		scale = (hi[3] - lo[3]) / height,
		extent = height,
		persistent = p.persistent,
	}, nil :: any) -- 2026-12-24: into the world when it is whole
	Steps.pause()
	placed.Name = `WorldModel_{p.id}`
	if geo.piece then
		keepPiece(placed, geo.piece)
	end
	if p.leave then
		leaveOut(placed, p.leave)
	end
	placed:SetAttribute("WorldModel", p.id)
	dress(p.id, geo, frame, placed)
	Steps.pause()
	placed.Parent = parent
	Steps.pause()
	if #geo.collide > 0 then
		local walls = Instance.new("Folder")
		walls.Name = `WorldModelCollision_{p.id}`
		TownModels.collide(geo :: any, frame, walls)
		-- 2026-12-26: up to 720 pieces: into the world a batch at a time, a step between them
		local pieces = walls:GetChildren()
		for _, piece in pieces do
			piece.Parent = nil
		end
		walls.Parent = parent
		for i, piece in pieces do
			if i % BATCH == 0 then
				Steps.pause()
			end
			piece.Parent = walls
		end
		Steps.pause()
	end
	removeReplaced(root, p)
	return placed
end

-- The models still to be placed (WorldModelWriter.start) and which of them were tried.
export type Job = {
	folder: Folder,
	entries: { any },
	spots: { ModelOrder.Spot },
	after: { { number } },
	done: { [number]: boolean },
	left: number,
	count: number, -- how many stand
}

-- Clears Workspace.World.WorldModels and lists what goes into it.
function WorldModelWriter.start(root: Instance): Job
	local old = root:FindFirstChild(WorldModelWriter.FOLDER)
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = WorldModelWriter.FOLDER
	folder.Parent = root
	local entries = {}
	local spots = {}
	for _, entry in WorldModels.active() do
		if TownModels.present(entry.geo.model) then
			table.insert(entries, entry)
			table.insert(spots, ModelOrder.spot(entry))
		end
	end
	return {
		folder = folder,
		entries = entries,
		spots = spots,
		after = ModelOrder.after(spots),
		done = {},
		left = #entries,
		count = 0,
	}
end

-- Whether WorldModelWriter.run would place anything now.
function WorldModelWriter.ready(
	job: Job,
	unbuilt: { ModelOrder.Rect },
	from: { ModelOrder.Point },
	go: ((distance: number) -> boolean)?
): boolean
	local i, distance = ModelOrder.next(job.spots, job.after, job.done, unbuilt, from)
	return i ~= nil and (go == nil or go(distance))
end

-- Places the models of `job` whose ground no step of `unbuilt` will write any more (Logic/ModelOrder), the nearest to
-- `from()` first, while `go(distance)` says so. Returns how many it tried.
function WorldModelWriter.run(
	root: Instance,
	job: Job,
	unbuilt: { ModelOrder.Rect },
	from: () -> { ModelOrder.Point },
	go: ((distance: number) -> boolean)?,
	pace: (() -> ())?
): number
	local tried = 0
	while job.left > 0 do
		local i, distance = ModelOrder.next(job.spots, job.after, job.done, unbuilt, from())
		if not i or (go and not go(distance)) then
			break
		end
		job.done[i] = true
		job.left -= 1
		tried += 1
		local entry = job.entries[i]
		local ok, result = pcall(placeOne, entry, root, job.folder)
		if not ok then
			log:error("world model %s failed: %s", entry.placement.id, tostring(result))
		elseif result then
			job.count += 1
		end
		if pace then
			pace()
		end
	end
	return tried
end

-- Places every imported model of the open world into Workspace.World.WorldModels (rebuilt from scratch: idempotent).
-- Returns how many stand.
function WorldModelWriter.writeAll(root: Instance, pace: (() -> ())?): number
	local job = WorldModelWriter.start(root)
	WorldModelWriter.run(root, job, {}, function()
		return {}
	end, nil, pace)
	if job.count > 0 then
		log:info("%d world models placed", job.count)
	end
	return job.count
end

return WorldModelWriter
