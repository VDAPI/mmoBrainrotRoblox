--!strict
-- 2026-12-16: whole Blender buildings in the city (Data/Town/models.luau, Data/Town/Models/*, Logic/TownModels).
-- The server places each model from ReplicatedStorage.Assets.Kit.city (Util/KitAssets template: scaled from its
-- measured box to the Blender size, pivot from the box's bottom centre) in the building's frame (Logic/ModelFrame),
-- paints its meshes (material from the name's "__<Material>" ending, colour from the data), drops its own ground
-- meshes (the city terrain takes them), and adds the invisible collision pieces and the lights. Without the model
-- (or with the kit switched off) nothing is placed and the generator's building stays: `skip` keeps the list of
-- Builds whole, on the server and on the client (TownDetailController), so both agree.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BlueprintBuild = require(ReplicatedStorage.Shared.Util.BlueprintBuild)
local BodyGroups = require(ReplicatedStorage.Shared.Data.BodyGroups)
local Config = require(ReplicatedStorage.Shared.Config)
local KitAssets = require(ReplicatedStorage.Shared.Util.KitAssets)
local KitColors = require(ReplicatedStorage.Shared.Data.KitColors)
local ModelFrame = require(ReplicatedStorage.Shared.Logic.ModelFrame)
local Steps = require(ReplicatedStorage.Shared.Logic.Steps)
local TownModelLogic = require(ReplicatedStorage.Shared.Logic.TownModels)
local Town = require(ReplicatedStorage.Shared.Data.Town)
local WalkRamp = require(ReplicatedStorage.Shared.Logic.WalkRamp)
local WorldModels = require(ReplicatedStorage.Shared.Logic.WorldModels)

local TownModels = {}

TownModels.TAG = "TownModel"

-- Is the model of a whole building in the place (and the kit on)?
function TownModels.present(name: string): boolean
	if not KitAssets.enabled() then
		return false
	end
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local kit = assets and assets:FindFirstChild("Kit")
	local sub = kit and kit:FindFirstChild((string.split(name, "_"))[1])
	return sub ~= nil and sub:FindFirstChild(name) ~= nil
end

-- 2026-12-23 (miasto-lzejsze): which model stands for `geo`: the lighter one once it is imported, else the first one
-- (nil: neither is in the place).
local function standing(geo: Town.TownModelGeo): string?
	local lighter = geo.lighter
	if lighter and TownModels.present(lighter) then
		return lighter
	end
	return if TownModels.present(geo.model) then geo.model else nil
end

-- The city's Builds without the generator's buildings that a present model replaces (and, 2026-12-16, the props
-- whose tag a present model lists in `props`: the Champions' Square's two Hall of Fame props).
function TownModels.skip(builds: { any }): { any }
	local replaced: { [string]: boolean } = {}
	local props: { [string]: boolean } = {}
	-- R06 (2026-12-16): the generator's bridge under a present Blender bridge (TownModels.placeBridges)
	local bridges: { [string]: boolean } = {}
	for _, bridge in Town.city.bridges do
		local data = Town.bridgeModels[bridge.id]
		if data and TownModels.present(data.model) then
			bridges[`Bridge_{bridge.id}`] = true
		end
	end
	for _, model in Town.models do
		if standing(model.geo) then
			replaced[model.id] = true
			local tags: { string } = model.props or {}
			for _, tag in tags do
				props[tag] = true
			end
		end
	end
	if next(replaced) == nil and next(bridges) == nil then
		return builds
	end
	local out = {}
	for _, build in builds do
		if
			not (build.tag == "special" and replaced[build.name])
			and not (build.tag and props[build.tag])
			and not (build.tag == "bridge" and bridges[build.name])
		then
			table.insert(out, build)
		end
	end
	return out
end

-- R05: a region's Builds without the generator's ones a present open-world model stands for (Data/WorldModels
-- `replacesBuilds`: the witch's hut, the Meadows stone circle, the Ice Watch's walls and keep), on the server's shell
-- (World/RegionLayout, Layouts/meadows) and the client's detail (TownDetailController) alike; 2026-12-23: with
-- `landId` a land's Builds (World/LandWriter).
function TownModels.skipWorld(mapId: string, builds: { any }, landId: string?): { any }
	local replaced = WorldModels.replacedBuilds(mapId, TownModels.present, landId)
	if next(replaced) == nil then
		return builds
	end
	local out = {}
	for _, build in builds do
		if not replaced[build.name] then
			table.insert(out, build)
		end
	end
	return out
end

-- The building's frame in the world: the map point of the Blender origin, its local -Z the front.
local function frameOf(model: Town.TownModel, origin: Vector3): CFrame
	return CFrame.new(origin + Vector3.new(model.x, model.y, model.z)) * CFrame.Angles(0, math.rad(model.rot), 0)
end

-- A Blender point in the building's frame.
local function pos(p: { number }): Vector3
	return Vector3.new(-p[1], p[3], p[2])
end

local function solid(name: string, size: Vector3, cf: CFrame, parent: Instance, class: string?): BasePart
	local part: BasePart = Instance.new((class or "Part") :: any) :: any
	part.Name = name
	part.Size = size
	part.CFrame = cf
	part.Anchored = true
	part.CanCollide = true
	part.CanQuery = true
	part.CanTouch = false
	part.Transparency = 1
	part.CastShadow = false
	part.Locked = true
	part.Parent = parent
	return part
end

-- The invisible collision of a model (Data/Town/Models `collide`, Blender units) in the building's frame.
local function collision(geo: Town.TownModelGeo, frame: CFrame, parent: Instance)
	for _, c in geo.collide do
		Steps.pause()
		if c.kind == "box" then
			local x0, x1, y0, y1, z0, z1 = c.x[1], c.x[2], c.y[1], c.y[2], c.z[1], c.z[2]
			local centre = pos({ (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 })
			-- Blender yaw (counter-clockwise from above, about +Z) is the same turn about the frame's +Y
			local yaw = math.rad(c.yaw or 0)
			local part = solid(
				"Collide",
				Vector3.new(x1 - x0, z1 - z0, y1 - y0),
				frame * CFrame.new(centre) * CFrame.Angles(0, yaw, 0),
				parent
			)
			-- 2026-12-23: a wall for player characters only (still found by rays: a dash stops at it)
			if c.players then
				part.CollisionGroup = BodyGroups.PLAYER_WALLS
			end
		elseif c.kind == "ramp" then
			local x0, x1 = c.x[1], c.x[2]
			local yLow, yHigh = c.y[1], c.y[2]
			local zLow, zHigh = c.z[1], c.z[2]
			local len = math.abs(yHigh - yLow)
			local midY = (yLow + yHigh) / 2
			-- WedgePart: high at its +Z face; the frame's +Z is Blender +Y. `yaw` turns it about its centre (as a box)
			local turn = if yHigh > yLow then 0 else math.pi
			local spin = CFrame.Angles(0, math.rad(c.yaw or 0), 0)
			local midX = (x0 + x1) / 2
			if zHigh - zLow > 0.05 then
				solid(
					"Collide",
					Vector3.new(x1 - x0, zHigh - zLow, len),
					frame * CFrame.new(pos({ midX, midY, (zLow + zHigh) / 2 })) * spin * CFrame.Angles(0, turn, 0),
					parent,
					"WedgePart"
				)
				-- 2026-12-28: a wedge other pieces overlap (the low walls beside a stair) drops out of the navmesh, so the
				-- walks went round or over the wall; a thin slab flush with the slope keeps the stair walkable for them
				if WalkRamp.needsSlab(x1 - x0, zHigh - zLow, len) then
					local tilt, along = WalkRamp.slope(zHigh - zLow, len)
					solid(
						"Collide",
						Vector3.new(x1 - x0, WalkRamp.THICK, along),
						frame
							* CFrame.new(pos({ midX, midY, (zLow + zHigh) / 2 }))
							* spin
							* CFrame.Angles(0, turn, 0)
							* CFrame.Angles(-tilt, 0, 0)
							* CFrame.new(0, -WalkRamp.THICK / 2, 0),
						parent
					)
				end
			end
			if zLow - c.base > 0.05 then
				solid(
					"Collide",
					Vector3.new(x1 - x0, zLow - c.base, len),
					frame * CFrame.new(pos({ midX, midY, (c.base + zLow) / 2 })) * spin,
					parent
				)
			end
		elseif c.kind == "slab" then
			-- R06 (the bridges): a deck slab along Blender x, its top from a = { x, top } to b, over y = { y0, y1 }
			local a, b = pos({ c.a[1], 0, c.a[2] }), pos({ c.b[1], 0, c.b[2] })
			local along = b - a
			local len = along.Magnitude
			if len > 0.01 then
				local u = along / len
				local up = Vector3.new(-u.Y, u.X, 0)
				if up.Y < 0 then
					up = -up
				end
				local mid = (a + b) / 2 + Vector3.new(0, 0, (c.y[1] + c.y[2]) / 2) - up * (c.t / 2)
				-- 0.3 longer each way: the slabs of a bent deck overlap at the bend, no gap to catch a foot
				solid(
					"Collide",
					Vector3.new(len + 0.6, c.t, c.y[2] - c.y[1]),
					frame * CFrame.fromMatrix(mid, u, up),
					parent
				)
			end
		elseif c.kind == "truss" then
			-- R13: a climbable ladder or scaffold post (the old quarry's): an invisible TrussPart over the box (a truss
			-- is square across, 2 studs a side; its height a whole number of 2-stud segments)
			local x0, x1, y0, y1, z0, z1 = c.x[1], c.x[2], c.y[1], c.y[2], c.z[1], c.z[2]
			local centre = pos({ (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 })
			solid(
				"Climb",
				Vector3.new(2, math.max(2, z1 - z0), 2),
				frame * CFrame.new(centre) * CFrame.Angles(0, math.rad(c.yaw or 0), 0),
				parent,
				"TrussPart"
			)
		elseif c.kind == "cyl" then
			local part: Part = solid(
				"Collide",
				Vector3.new(c.z[2] - c.z[1], c.r * 2, c.r * 2),
				frame * CFrame.new(pos({ c.c[1], c.c[2], (c.z[1] + c.z[2]) / 2 })) * CFrame.Angles(0, 0, math.pi / 2),
				parent
			) :: any
			part.Shape = Enum.PartType.Cylinder
			-- 2026-12-23: an unseen floor's colour as the drawn slabs' (Vfx/Library.groundColor picks the ground marks by it)
			if c.color then
				part.Color = Color3.fromHex(c.color)
			end
		end
	end
end

-- 2026-12-22 (R15 audit): every holder is a "Light" with its Fx (Logic/TownModels.lightTag) and Build, so the light
-- budget (RegionLightController) and the night switch (TownFxController "lamp") take it like the generator's lamps
local function lights(geo: Town.TownModelGeo, frame: CFrame, parent: Instance, build: string)
	for _, l in geo.lights do
		local at = frame * CFrame.new(pos(l.p))
		local holder = Instance.new("Part")
		holder.Name = "Light"
		holder.Size = Vector3.new(0.2, 0.2, 0.2)
		holder.Transparency = 1
		holder.Anchored = true
		holder.CanCollide = false
		holder.CanQuery = false
		holder.CanTouch = false
		holder.CastShadow = false
		holder.Locked = true
		local color = Color3.fromHex(l.color)
		local from = l.to
		if l.kind == "spot" and from then
			-- shines from `to` (the shaft's outer end) through `p` into the hall
			local source = frame * pos(from)
			holder.CFrame = CFrame.lookAt(at.Position, at.Position + (at.Position - source).Unit)
			local spot = Instance.new("SpotLight")
			spot.Face = Enum.NormalId.Front
			spot.Angle = l.angle or 30
			spot.Range = l.range
			spot.Brightness = l.brightness
			spot.Color = color
			spot.Shadows = false
			spot.Parent = holder
			local width = l.beam
			if width then
				local a0 = Instance.new("Attachment")
				a0.Parent = holder
				a0.WorldPosition = source
				local a1 = Instance.new("Attachment")
				a1.Parent = holder
				local beam = Instance.new("Beam")
				beam.Attachment0 = a0
				beam.Attachment1 = a1
				beam.Width0 = width
				beam.Width1 = width
				beam.Color = ColorSequence.new(color)
				beam.Transparency = NumberSequence.new(0.9)
				beam.LightEmission = 1
				beam.FaceCamera = true
				beam.Segments = 1
				beam.Parent = holder
			end
		else
			holder.CFrame = at
			local point = Instance.new("PointLight")
			point.Range = l.range
			point.Brightness = l.brightness
			point.Color = color
			point.Shadows = false
			point.Parent = holder
		end
		local tag = (l :: any).tag -- (a bridge's lights are all lamps, placeBridges)
		holder:SetAttribute("Fx", tag or if l.kind == "spot" then "light" else TownModelLogic.lightTag(l.color))
		holder:SetAttribute("Build", build)
		CollectionService:AddTag(holder, BlueprintBuild.FX_TAG)
		holder.Parent = parent
	end
end

-- Paints the meshes (material from "__<Material>", colour from `colors`, else the data's) and drops the hidden ones.
local function paint(
	geo: { hide: { string }, colors: { [string]: string }, transparent: { [string]: number } },
	model: Model,
	colors: { [string]: string }?
)
	KitAssets.paintNamed(model, colors or geo.colors, geo.hide, geo.transparent, true)
end

-- 2026-12-16 (the arena): the statues of a model, cloned from one Blender model per class (Assets.Kit.city), each
-- scaled to its spot's figure height and turned about its feet. A class whose model is missing is left out.
local function statue(geo: Town.TownModelGeo, i: number, frame: CFrame, parent: Instance): Model?
	local kinds, spots = geo.statueModels, geo.statues
	local spot = spots and spots[i]
	local kind = kinds and spot and kinds[spot.class]
	if not spot or not kind then
		return nil
	end
	-- 2026-12-16 Studio check: `if kind then KitAssets.model(..) else nil, 0` kept only the first value, so the
	-- height was always 0 and no statue stood
	local figure: { height: number, centre: { number } } = kind
	local small = TownModelLogic.smallStatue(kind, spot.height)
	local template, height = nil :: Model?, 0
	if small and TownModels.present(small.model) then
		figure = small
		template, height = KitAssets.model(small.model)
	else
		template, height = KitAssets.model(kind.model)
	end
	if not template or height <= 0 then
		return nil
	end
	local s = spot.height / kind.built
	-- the template's pivot is its box's bottom centre: from the feet by `centre` (scaled, turned with the statue)
	local r = math.rad(spot.rot)
	local cx, cy = figure.centre[1] * s, figure.centre[2] * s
	local at = {
		spot.p[1] + cx * math.cos(r) - cy * math.sin(r),
		spot.p[2] + cx * math.sin(r) + cy * math.cos(r),
		spot.p[3] + figure.centre[3] * s,
	}
	local placed = KitAssets.place({
		template = template,
		-- no half turn: Import 3D keeps the GLB's facing (as for the buildings, placeGeo)
		cframe = frame * CFrame.new(pos(at)) * CFrame.Angles(0, r, 0),
		scale = s * figure.height / height,
		extent = height,
		persistent = true,
	}, parent)
	placed.Name = `Statue{i}_{spot.class}`
	paint(geo, placed, geo.statueColors)
	return placed
end

-- 2026-12-23 (miasto-plynnosc): the statues of the city's whole models (the arena's 56 figures of 4 studs, some 2500
-- triangles each, were streamed to every player at any distance): each with its map point and `make`, for the client
-- to stand near the camera (TownDetailController). None while the building's model is not imported.
function TownModels.statueSpots(origin: Vector3): { { x: number, z: number, make: (parent: Instance) -> Model? } }
	local out = {}
	for _, model in Town.models do
		local geo = model.geo
		if not geo.statues or not standing(geo) then
			continue
		end
		local frame = frameOf(model, origin)
		for i, spot in geo.statues do
			local x, z = ModelFrame.point(model, spot.p[1], spot.p[2])
			table.insert(out, {
				x = x,
				z = z,
				make = function(parent: Instance): Model?
					return statue(geo, i, frame, parent)
				end,
			})
		end
	end
	return out
end

-- The name of a mesh without Import 3D's additions, or of the "<piece>_Node" Model that keeps it.
local function meshName(part: Instance): string
	local function clean(name: string): string
		return (string.gsub(string.gsub(name, "%.%d+$", ""), "_Node$", ""))
	end
	local name = clean(part.Name)
	local holder = part.Parent
	if not string.find(name, "__", 1, true) and holder and holder:IsA("Model") then
		name = clean(holder.Name)
	end
	return name
end

-- 2026-12-17 (miasto R08, the watermill): a model's water wheel (`geo.wheel`, meshes `kolo_`) turned by the client
-- like the bridge's (TownFxController "wheel" round the "wheelAxle" part's local X). Its axle runs along Blender x;
-- the axle part's local X points along Blender +x (the frame's -X), so the top of the overshot wheel goes to Blender
-- -y, the way the water falls on it from the flume behind (art miasto.mlyn WPISY).
local function dressWheel(id: string, geo: Town.TownModelGeo, frame: CFrame, placed: Model)
	local wheel = geo.wheel
	if not wheel then
		return
	end
	local build = `TownModel_{id}`
	for _, d in placed:GetDescendants() do
		if d:IsA("BasePart") and string.sub(meshName(d), 1, 5) == "kolo_" then
			d:SetAttribute("Fx", "wheel")
			d:SetAttribute("Build", build)
			CollectionService:AddTag(d, BlueprintBuild.FX_TAG)
		end
	end
	local axle = Instance.new("Part")
	axle.Name = "WheelAxle"
	axle.Size = Vector3.new(0.2, 0.2, 0.2)
	axle.Transparency = 1
	axle.Anchored = true
	axle.CanCollide = false
	axle.CanQuery = false
	axle.CanTouch = false
	axle.CastShadow = false
	axle.Locked = true
	axle.CFrame = frame * CFrame.new(pos(wheel.p)) * CFrame.Angles(0, math.pi, 0)
	axle:SetAttribute("Fx", "wheelAxle")
	axle:SetAttribute("Build", build)
	CollectionService:AddTag(axle, BlueprintBuild.FX_TAG)
	axle.Parent = placed
end

-- 2026-12-16: one model of `geo` in `frame` (the map point of its Blender origin, its local -Z the front) into
-- `parent`, with its lights, statues, interior zone and collision (a folder beside it). Nil when it is not imported.
-- `inCity` (2026-12-23, miasto-plynnosc): the statues are left to the clients (statueSpots), and a building lower than
-- Config.Kit.persistentSize streams with its surroundings (512 studs) instead of standing on every client always.
function TownModels.placeGeo(
	id: string,
	geo: Town.TownModelGeo,
	frame: CFrame,
	parent: Instance,
	inCity: boolean?
): Model?
	local name = standing(geo)
	if not name then
		return nil
	end
	local template, height = KitAssets.model(name)
	if not template or height <= 0 then
		return nil
	end
	local lo, hi = geo.box.min, geo.box.max
	local scale = (hi[3] - lo[3]) / height
	-- the template's pivot is its box's bottom centre (Util/KitAssets). 2026-12-16 Studio check: Import 3D keeps the
	-- GLB's facing, so the model needs no half turn in the frame (with it the forge and barracks stood back to front)
	local pivot = frame * CFrame.new(pos({ (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2, lo[3] }))
	local placedModel = KitAssets.place({
		template = template,
		cframe = pivot,
		scale = scale,
		extent = height,
		persistent = not inCity or hi[3] - lo[3] >= Config.Kit.persistentSize,
	}, nil :: any) -- 2026-12-24: into the world when it is whole (fewer changes to send, never seen half painted)
	placedModel.Name = `TownModel_{id}`
	Steps.pause()
	paint(geo, placedModel)
	Steps.pause()
	lights(geo, frame, placedModel, `TownModel_{id}`)
	if not inCity then
		local spots = geo.statues
		if spots then
			for i in spots do
				statue(geo, i, frame, placedModel)
			end
		end
	end
	dressWheel(id, geo, frame, placedModel)
	local interior = geo.interior
	if interior then
		local b = interior.box
		local zone = solid(
			"Interior",
			Vector3.new(b[4] - b[1], b[6] - b[3], b[5] - b[2]),
			frame * CFrame.new(pos({ (b[1] + b[4]) / 2, (b[2] + b[5]) / 2, (b[3] + b[6]) / 2 })),
			placedModel
		)
		zone.CanCollide = false
		zone.CanQuery = false
	end
	placedModel:SetAttribute("TownModel", id)
	CollectionService:AddTag(placedModel, TownModels.TAG)
	local walls = Instance.new("Folder")
	walls.Name = `TownModelCollision_{id}`
	collision(geo, frame, walls)
	placedModel.Parent = parent
	walls.Parent = parent
	return placedModel
end

-- The frame of a model placed at a map point other than the city's (the arena server's fields): `at` the world point
-- of its Blender origin, `rot` the city convention (degrees).
function TownModels.frameAt(at: Vector3, rot: number): CFrame
	return CFrame.new(at) * CFrame.Angles(0, math.rad(rot), 0)
end

-- Places every present model of Town.models into `parent` (the city's map folder); `origin` is the map's origin.
-- Returns the ids of the buildings whose model stands.
-- `pace` (World/WorldBuilder): called after each model, so the server's build pauses between them.
function TownModels.place(origin: Vector3, parent: Instance, pace: (() -> ())?): { [string]: boolean }
	local placed: { [string]: boolean } = {}
	for _, model in Town.models do
		if TownModels.placeGeo(model.id, model.geo, frameOf(model, origin), parent, true) then
			placed[model.id] = true
		end
		if pace then
			pace()
		end
	end
	return placed
end

-- R06 (2026-12-16): what the bridge model adds to a placed town model: the import marker hidden, the lanterns dim by
-- day like the generator's lamps (TownFxController "lamp"; the lights are lamps since R15, lights()), the water
-- wheel turned by the client like the mill's ("wheel" round the "wheelAxle" part's local X).
local function dressBridge(id: string, data: Town.TownBridgeModel, frame: CFrame, placed: Model)
	local build = `Bridge_{id}`
	for _, d in placed:GetDescendants() do
		if not d:IsA("BasePart") then
			continue
		end
		local name = meshName(d)
		if string.find(name, "__ref", 1, true) then
			d.Transparency = 1
			d.CastShadow = false
		elseif string.find(name, "_lantern__", 1, true) then
			d:SetAttribute("Fx", "lamp")
			d:SetAttribute("Build", build)
			CollectionService:AddTag(d, BlueprintBuild.FX_TAG)
		elseif string.find(name, "_anim_wheel", 1, true) then
			d:SetAttribute("Fx", "wheel")
			d:SetAttribute("Build", build)
			CollectionService:AddTag(d, BlueprintBuild.FX_TAG)
		end
	end
	local wheel = data.wheel
	if wheel then
		-- the axle along Blender y = the frame's Z: the part's local X turned onto it
		local axle = Instance.new("Part")
		axle.Name = "WheelAxle"
		axle.Size = Vector3.new(0.2, 0.2, 0.2)
		axle.Transparency = 1
		axle.Anchored = true
		axle.CanCollide = false
		axle.CanQuery = false
		axle.CanTouch = false
		axle.CastShadow = false
		axle.Locked = true
		axle.CFrame = frame * CFrame.new(pos(wheel.p)) * CFrame.Angles(0, math.pi / 2, 0)
		axle:SetAttribute("Fx", "wheelAxle")
		axle:SetAttribute("Build", build)
		CollectionService:AddTag(axle, BlueprintBuild.FX_TAG)
		axle.Parent = placed
	end
end

-- R06 (2026-12-16): the Blender bridges (Data/Town/BridgeModels) in place of the generator's (TownModels.skip leaves
-- those out): each present model at its plan bridge, the pivot on the water, with its deck collision and lights.
-- Returns the ids of the bridges whose model stands.
function TownModels.placeBridges(origin: Vector3, parent: Instance, pace: (() -> ())?): { [string]: boolean }
	local placed: { [string]: boolean } = {}
	for _, bridge in Town.city.bridges do
		local data = Town.bridgeModels[bridge.id]
		if not data then
			continue
		end
		local lights: { any } = {}
		for _, l in data.lights do
			table.insert(
				lights,
				{ kind = "point", p = l.p, range = l.range, brightness = l.brightness, color = l.color, tag = "lamp" }
			)
		end
		local geo: any = {
			model = data.model,
			box = data.box,
			hide = {},
			colors = KitColors[data.model] or {},
			transparent = {},
			collide = data.collide,
			lights = lights,
		}
		local place = ModelFrame.bridge(bridge)
		local frame = CFrame.new(origin + Vector3.new(place.x, place.y, place.z))
			* CFrame.Angles(0, math.rad(place.rot), 0)
		local model = TownModels.placeGeo(bridge.id, geo, frame, parent, true)
		if model then
			model.Name = `TownBridge_{bridge.id}`
			dressBridge(bridge.id, data, frame, model)
			placed[bridge.id] = true
		end
		if pace then
			pace()
		end
	end
	return placed
end

-- 2026-12-16 (World/ChampionSquare): the frame of the building `id` in the world (nil for an unknown id), a Blender
-- point in such a frame, and the painter for meshes cloned from the kit (statues: `colors` by mesh name).
function TownModels.frame(id: string, origin: Vector3): CFrame?
	local model = Town.model(id)
	return if model then frameOf(model, origin) else nil
end
TownModels.pos = pos
-- 2026-12-17 (World/WorldModelWriter): the invisible collision pieces of a model's `collide` list in `frame`
TownModels.collide = collision
-- 2026-12-23 (Util/CaveModels): the light holders of `geo.lights` in `frame`; a mesh's name without the import's additions
TownModels.lights = lights
TownModels.meshName = meshName
function TownModels.paint(colors: { [string]: string }, model: Model)
	paint({ hide = {}, colors = colors, transparent = {} }, model)
end

-- The Blender point of a world position inside a placed model's frame (for tools), or nil for an unknown id.
function TownModels.localPoint(id: string, origin: Vector3, world: Vector3): (number?, number?)
	local model = Town.model(id)
	if not model then
		return nil, nil
	end
	local bx, by = ModelFrame.toLocal(model, world.X - origin.X, world.Z - origin.Z)
	return bx, by
end

return TownModels
