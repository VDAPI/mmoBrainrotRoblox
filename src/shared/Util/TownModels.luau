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

local KitAssets = require(ReplicatedStorage.Shared.Util.KitAssets)
local ModelFrame = require(ReplicatedStorage.Shared.Logic.ModelFrame)
local Town = require(ReplicatedStorage.Shared.Data.Town)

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

-- The city's Builds without the generator's buildings that a present model replaces (and, 2026-12-16, the props
-- whose tag a present model lists in `props`: the Champions' Square's two Hall of Fame props).
function TownModels.skip(builds: { any }): { any }
	local replaced: { [string]: boolean } = {}
	local props: { [string]: boolean } = {}
	for _, model in Town.models do
		if TownModels.present(model.model) then
			replaced[model.id] = true
			local tags: { string } = model.props or {}
			for _, tag in tags do
				props[tag] = true
			end
		end
	end
	if next(replaced) == nil then
		return builds
	end
	local out = {}
	for _, build in builds do
		if not (build.tag == "special" and replaced[build.name]) and not (build.tag and props[build.tag]) then
			table.insert(out, build)
		end
	end
	return out
end

-- A mesh's name without Import 3D's additions ("_Node", ".001").
local function clean(name: string): string
	return (string.gsub(string.gsub(name, "%.%d+$", ""), "_Node$", ""))
end

local function startsWith(name: string, prefixes: { string }): boolean
	for _, prefix in prefixes do
		if string.sub(name, 1, #prefix) == prefix then
			return true
		end
	end
	return false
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
		if c.kind == "box" then
			local x0, x1, y0, y1, z0, z1 = c.x[1], c.x[2], c.y[1], c.y[2], c.z[1], c.z[2]
			local centre = pos({ (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 })
			-- Blender yaw (counter-clockwise from above, about +Z) is the same turn about the frame's +Y
			local yaw = math.rad(c.yaw or 0)
			solid(
				"Collide",
				Vector3.new(x1 - x0, z1 - z0, y1 - y0),
				frame * CFrame.new(centre) * CFrame.Angles(0, yaw, 0),
				parent
			)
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
			end
			if zLow - c.base > 0.05 then
				solid(
					"Collide",
					Vector3.new(x1 - x0, zLow - c.base, len),
					frame * CFrame.new(pos({ midX, midY, (c.base + zLow) / 2 })) * spin,
					parent
				)
			end
		elseif c.kind == "cyl" then
			local part: Part = solid(
				"Collide",
				Vector3.new(c.z[2] - c.z[1], c.r * 2, c.r * 2),
				frame * CFrame.new(pos({ c.c[1], c.c[2], (c.z[1] + c.z[2]) / 2 })) * CFrame.Angles(0, 0, math.pi / 2),
				parent
			) :: any
			part.Shape = Enum.PartType.Cylinder
		end
	end
end

local function lights(geo: Town.TownModelGeo, frame: CFrame, parent: Instance)
	for i, l in geo.lights do
		local at = frame * CFrame.new(pos(l.p))
		local holder = Instance.new("Part")
		holder.Name = `Light{i}`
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
		holder.Parent = parent
	end
end

-- Paints the meshes (material from "__<Material>", colour from `colors`, else the data's) and drops the hidden ones.
local function paint(
	geo: { hide: { string }, colors: { [string]: string }, transparent: { [string]: number } },
	model: Model,
	colors: { [string]: string }?
)
	for _, d in model:GetDescendants() do
		if not d:IsA("MeshPart") then
			continue
		end
		local name = clean(d.Name)
		-- Import 3D may keep the object's name only on the "<piece>_Node" Model around its mesh
		local holder = d.Parent
		if not string.find(name, "__", 1, true) and holder and holder:IsA("Model") then
			local node = clean(holder.Name)
			if string.find(node, "__", 1, true) then
				name = node
			end
		end
		local found, material = string.match(name, "^(.-)__(%a+)$")
		local base: string = found or name
		if startsWith(base, geo.hide) then
			d:Destroy()
			continue
		end
		if material then
			local ok, enum = pcall(function()
				return (Enum.Material :: any)[material]
			end)
			if ok and enum then
				d.Material = enum
			end
		end
		local hex = (colors or geo.colors)[base]
		if hex then
			for _, s in d:GetChildren() do
				if s:IsA("SurfaceAppearance") then
					s:Destroy()
				end
			end
			d.TextureID = ""
			d.Color = Color3.fromHex(hex)
		end
		local t = geo.transparent[base]
		if t then
			d.Transparency = t
		end
		if string.find(base, "fuga", 1, true) or material == "Neon" then
			d.CastShadow = false
		end
	end
end

-- 2026-12-16 (the arena): the statues of a model, cloned from one Blender model per class (Assets.Kit.city), each
-- scaled to its spot's figure height and turned about its feet. A class whose model is missing is left out.
local function statues(geo: Town.TownModelGeo, frame: CFrame, parent: Instance): number
	local kinds, spots = geo.statueModels, geo.statues
	if not kinds or not spots then
		return 0
	end
	local placed = 0
	for i, spot in spots do
		local kind = kinds[spot.class]
		local template, height = if kind then KitAssets.model(kind.model) else nil, 0
		if not kind or not template or height <= 0 then
			continue
		end
		local s = spot.height / kind.built
		-- the template's pivot is its box's bottom centre: from the feet by `centre` (scaled, turned with the statue)
		local r = math.rad(spot.rot)
		local cx, cy = kind.centre[1] * s, kind.centre[2] * s
		local at = {
			spot.p[1] + cx * math.cos(r) - cy * math.sin(r),
			spot.p[2] + cx * math.sin(r) + cy * math.cos(r),
			spot.p[3] + kind.centre[3] * s,
		}
		local statue = KitAssets.place({
			template = template,
			cframe = frame * CFrame.new(pos(at)) * CFrame.Angles(0, math.pi + r, 0),
			scale = s * kind.height / height,
			extent = height,
			persistent = true,
		}, parent)
		statue.Name = `Statue{i}_{spot.class}`
		paint(geo, statue, geo.statueColors)
		placed += 1
	end
	return placed
end

-- 2026-12-16: one model of `geo` in `frame` (the map point of its Blender origin, its local -Z the front) into
-- `parent`, with its lights, statues, interior zone and collision (a folder beside it). Nil when it is not imported.
function TownModels.placeGeo(id: string, geo: Town.TownModelGeo, frame: CFrame, parent: Instance): Model?
	if not TownModels.present(geo.model) then
		return nil
	end
	local template, height = KitAssets.model(geo.model)
	if not template or height <= 0 then
		return nil
	end
	local lo, hi = geo.box.min, geo.box.max
	local scale = (hi[3] - lo[3]) / height
	-- the template's pivot is its box's bottom centre (Util/KitAssets); the model stands half turned in the frame
	local pivot = frame
		* CFrame.new(pos({ (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2, lo[3] }))
		* CFrame.Angles(0, math.pi, 0)
	local placedModel = KitAssets.place({
		template = template,
		cframe = pivot,
		scale = scale,
		extent = height,
		persistent = true,
	}, parent)
	placedModel.Name = `TownModel_{id}`
	paint(geo, placedModel)
	lights(geo, frame, placedModel)
	statues(geo, frame, placedModel)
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
	walls.Parent = parent
	collision(geo, frame, walls)
	return placedModel
end

-- The frame of a model placed at a map point other than the city's (the arena server's fields): `at` the world point
-- of its Blender origin, `rot` the city convention (degrees).
function TownModels.frameAt(at: Vector3, rot: number): CFrame
	return CFrame.new(at) * CFrame.Angles(0, math.rad(rot), 0)
end

-- Places every present model of Town.models into `parent` (the city's map folder); `origin` is the map's origin.
-- Returns the ids of the buildings whose model stands.
function TownModels.place(origin: Vector3, parent: Instance): { [string]: boolean }
	local placed: { [string]: boolean } = {}
	for _, model in Town.models do
		if TownModels.placeGeo(model.id, model.geo, frameOf(model, origin), parent) then
			placed[model.id] = true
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
