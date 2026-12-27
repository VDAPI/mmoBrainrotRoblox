--!strict
-- W02: the models of the asset kit (Data/Kit) in ReplicatedStorage.Assets.Kit.<folder> and where one stands for a
-- kit slot of a Blueprint (Logic/TownGen/Blueprint beginKit). Shared by the server (shell slots: big trees, rocks) and
-- the client (detail slots: undergrowth, filler trees; TownDetailController): both read the same Data/Kit, the same
-- replicated folder and Logic/KitPick, so they agree on every slot without sending anything.
--
-- A template is prepared once per model: anchored, no collision, no queries or touches (the slot's old shell pieces
-- keep the collision), its pivot moved to the bottom centre and its height and widest side measured. A missing model
-- warns once per name and leaves the slot to the generator's pieces.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Kit = require(ReplicatedStorage.Shared.Data.Kit)
local KitColors = require(ReplicatedStorage.Shared.Data.KitColors)
local KitPaint = require(ReplicatedStorage.Shared.Logic.KitPaint)
local KitMark = require(ReplicatedStorage.Shared.Logic.KitMark)
local KitPick = require(ReplicatedStorage.Shared.Logic.KitPick)
local KitSeat = require(ReplicatedStorage.Shared.Logic.KitSeat)
local KitShadow = require(ReplicatedStorage.Shared.Logic.KitShadow)
local MapTerrain = require(ReplicatedStorage.Shared.Logic.MapTerrain)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)

local KitAssets = {}

-- 2026-12-25 (lagi): the folder of ServerStorage with the models the players do not download (server World/ServerOnly)
KitAssets.SERVER_KIT = "ServerKit"
KitAssets.FX_TAG = "TownFx" -- the tag of every piece with a client behaviour (Util/BlueprintBuild, TownFxController)

export type Slot = {
	key: string,
	p: { number },
	s: number,
	lod: string,
	x: number?,
	skirt: number?,
	ry: number?, -- 2026-12-08: a prop's frame turn (Blueprint.beginProp)
	fx: boolean?,
	tilt: number?, -- miasto R19: degrees about the slot's local Z (a ramp's paving on its slope)
	room: number?, -- miasto R21: studs to the nearest building (a tree or a bush inside the city's walls)
	roll: number?, -- miasto R24: degrees about the slot's local X after `tilt` (a field on its slope)
	high: number?, -- miasto R24: the model's height and its width across the slot against the fit's scale
	wide: number?,
}
export type Placement = {
	template: Model,
	cframe: CFrame,
	scale: number,
	tint: Color3?,
	paint: { color: Color3, material: Enum.Material }?,
	persistent: boolean?, -- W29: a big landmark kept streamed to every player (Config.Kit.persistentSize)
	-- 2026-10-20: stretched by `stretch` along `axis` (world) after the scale: a wall piece's length, a house's front
	stretch: number?,
	axis: Vector3?,
	-- miasto R24: the model's height and its width across the slot against `scale`, and their axes (world)
	grow: { up: Vector3, high: number, across: Vector3, wide: number }?,
	colors: { [string]: string }?, -- miasto R24 (Data/Kit `colors`)
	extent: number, -- W29: the template's larger side (height or width) before scaling
	skirt: number?, -- 2026-10-31: depth of the stone skirt under the foot (a house on a slope)
	plan: { w: number, d: number, floors: number, door: number }?, -- 2026-12-11: a whole house's plan (Data/Kit)
}
-- (slot, frame of the Build) -> where the slot's model stands, or nil (keep the pieces)
export type Resolver = (slot: Slot, base: CFrame) -> Placement?

type Template = { model: Model, height: number, width: number, sizeX: number, sizeZ: number }

-- 2026-10-31: the part of a rock's / a tree's widest side (a rock's whole base, a trunk) that must stand in the ground:
-- on a slope the model sinks to the lowest drawn ground there (the terrain is drawn at the height function since the
-- half-voxel lift, Logic/TerrainLayers, so a downhill edge no longer hides 2 studs in the ground)
local BASE = KitSeat.BASE -- (Logic/KitSeat prunes what this would sink deeper than KitSeat.DEEP)
local UNDERGROUND: { [string]: boolean } = { cave = true, crypt = true, dungeon = true }

local templates: { [string]: Template | false } = {}
local warned: { [string]: boolean } = {}

-- Runtime switch of the admin command /kit: the Workspace attribute "Kit" (true / false; replicated, so the clients
-- follow the server); unset = Config.Kit.enabled.
function KitAssets.enabled(): boolean
	local value = workspace:GetAttribute("Kit")
	if type(value) == "boolean" then
		return value
	end
	return Config.Kit.enabled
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

-- 2026-12-16 (miasto R03): paints a Blender model's meshes by their names "<part>__<Material>" (the material from
-- the ending, the colour from `colors[part]`, `transparent[part]`), drops the parts named by `hide`; whole city
-- buildings (Util/TownModels) and the kit models of Data/KitColors share it.
function KitAssets.paintNamed(
	model: Instance,
	colors: { [string]: string },
	hide: { string }?,
	transparent: { [string]: number }?,
	city: boolean? -- the city's own models: Logic/KitPaint's tone, the window panes marked for TownFxController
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
		if hide and startsWith(base, hide) then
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
		local hex = KitPaint.color(colors, base)
		if hex then
			for _, sa in d:GetChildren() do
				if sa:IsA("SurfaceAppearance") then
					sa:Destroy()
				end
			end
			d.TextureID = ""
			local color = Color3.fromHex(hex)
			if city then
				color = Color3.new(KitPaint.tone(color.R, color.G, color.B, material))
			end
			d.Color = color
		end
		local glass = if KitPaint.pane(base) then "pane" elseif KitPaint.stained(base) then "stained" else nil
		if city and material == "Neon" and glass then
			d:SetAttribute("Fx", glass)
			CollectionService:AddTag(d, KitAssets.FX_TAG)
		end
		local t = transparent and transparent[base]
		if t then
			d.Transparency = t
		end
		-- 2026-12-22 (miasto R14): the Well of Mist's ground mist (`mgla`, see-through) casts no shadow and is never
		-- hit; the barber sign's mirror (`lustro`) shines a little (art WPISY: Reflectance 0.25)
		if string.find(base, "fuga", 1, true) or material == "Neon" or string.find(base, "mgla", 1, true) then
			d.CastShadow = false
		end
		if string.find(base, "lustro", 1, true) then
			d.Reflectance = 0.25
		end
	end
end

-- The mesh's own name in an import: the part's, or that of the "<piece>_Node" Model round it.
function KitAssets.meshName(part: Instance): string
	local name = clean(part.Name)
	local holder = part.Parent
	if not string.find(name, "__", 1, true) and holder and holder:IsA("Model") then
		return clean(holder.Name)
	end
	return name
end

local function folder(): Instance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	return assets and assets:FindFirstChild("Kit")
end

-- 2026-12-18: the 1-stud `<name>__ref` marker of a Blender kit model's import (its own name or its node's)
function KitAssets.isMarker(part: Instance): boolean
	if string.find(part.Name, "__ref", 1, true) then
		return true
	end
	local holder = part.Parent
	return holder ~= nil and holder:IsA("Model") and string.find(holder.Name, "__ref", 1, true) ~= nil
end

local function prepare(name: string): Template?
	local cached = templates[name]
	if cached == false then
		return nil
	elseif cached then
		return cached :: Template
	end
	local prefix = (string.split(name, "_"))[1]
	local kept = if RunService:IsServer() then ServerStorage:FindFirstChild(KitAssets.SERVER_KIT) else nil
	local keptSub = kept and kept:FindFirstChild(prefix)
	local source = keptSub and keptSub:FindFirstChild(name)
	if not source then
		local root = folder()
		local sub = root and root:FindFirstChild(prefix)
		source = sub and sub:FindFirstChild(name)
	end
	if not source or not (source:IsA("Model") or source:IsA("BasePart")) then
		templates[name] = false
		if not warned[name] then
			warned[name] = true
			warn(`[Kit] no model {name} in ReplicatedStorage.Assets.Kit; the generator's pieces stay`)
		end
		return nil
	end
	local model: Model
	if source:IsA("Model") then
		model = source:Clone()
	else
		model = Instance.new("Model")
		local copy = (source :: Instance):Clone()
		copy.Parent = model
	end
	model.Name = name
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			d.Locked = true
			-- 2026-12-18: the import's `<name>__ref` marker cube (tools/kit/town_models.py) stays in the box, unseen
			if KitAssets.isMarker(d) then
				d.Transparency = 1
				d.CastShadow = false
			end
		elseif
			d:IsA("LuaSourceContainer")
			or d:IsA("ProximityPrompt")
			or d:IsA("ClickDetector")
			or d:IsA("DragDetector")
			or d:IsA("Sound")
		then
			-- never run code or take input from a kit model (a free model's prompt would steal the interact key)
			d:Destroy()
		end
	end
	-- 2026-12-16: a Blender kit model coloured by its mesh names (tools/kit/town_models.py --kit)
	local look = KitColors[name]
	if look then
		KitAssets.paintNamed(model, look, nil, Kit.TRANSPARENT, string.sub(name, 1, 5) == "city_")
	end
	-- 2026-12-25: the marker cube the data's sizes count with, back where the sorted import lost it (Logic/KitMark)
	local mark = source:GetAttribute(KitMark.ATTRIBUTE)
	local at = KitMark.of(name)
	local offset = if typeof(mark) == "Vector3" then mark elseif at then Vector3.new(at[1], at[2], at[3]) else nil
	if offset then
		local has = false
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") and KitAssets.isMarker(d) then
				has = true
				break
			end
		end
		if not has then
			local own = model:GetBoundingBox()
			local cube = Instance.new("Part")
			cube.Name = `{name}__ref`
			cube.Size = Vector3.one * KitMark.SIZE
			cube.CFrame = own * CFrame.new(offset)
			cube.Transparency = 1
			cube.CastShadow = false
			cube.Anchored = true
			cube.CanCollide = false
			cube.CanQuery = false
			cube.CanTouch = false
			cube.Locked = true
			cube.Parent = model
		end
	end
	local box, size = model:GetBoundingBox()
	model.WorldPivot = CFrame.new(box.Position - Vector3.new(0, size.Y / 2, 0))
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	-- 2026-12-23 (miasto-plynnosc), the city's Blender models only: the skins over other meshes cast no shadow
	-- (Logic/KitShadow), and the unseen marker cube goes once the box is measured (a part less in every placed model),
	-- unless it reaches past the model (a flat paving: Util/BlueprintBuild.fitCollision reads the box again)
	if string.sub(name, 1, 5) == "city_" then
		for _, d in model:GetDescendants() do
			if not d:IsA("BasePart") then
				continue
			elseif KitAssets.isMarker(d) then
				local holder = d.Parent
				if model.PrimaryPart ~= d then
					d.Parent = nil
					local _, without = model:GetBoundingBox()
					if (without - size).Magnitude > 0.01 then
						d.Parent = holder
					else
						d:Destroy()
					end
				end
			elseif not KitShadow.casts(KitAssets.meshName(d)) then
				d.CastShadow = false
			end
		end
	end
	local t: Template =
		{ model = model, height = size.Y, width = math.max(size.X, size.Z), sizeX = size.X, sizeZ = size.Z }
	templates[name] = t
	return t
end

-- Resolver for a map (nil when the kit is off for it or has no folder: every slot keeps its pieces). S4: `worldGround`
-- (world studs in, world y out) is the drawn ground of a land of the open world (Data/Lands), which stands outside its
-- map's square and so outside the map's own height function.
function KitAssets.resolver(mapId: string, worldGround: ((x: number, z: number) -> number)?): Resolver?
	if not KitAssets.enabled() or Config.Kit.skipMaps[mapId] or not folder() then
		return nil
	end
	local map = Maps.get(mapId)
	if not map then
		return nil
	end
	local biome = map.biome :: string
	local offset = map.offset
	-- the drawn ground (world y) of a map with a height function above ground, else nil
	local ground: ((x: number, z: number) -> number?)? = worldGround
	if ground == nil and MapTerrain.has(mapId) and not UNDERGROUND[biome] then
		ground = function(x: number, z: number): number?
			local h = MapTerrain.height(mapId, x - offset.x, z - offset.z)
			return if h then offset.y + h else nil
		end
	end
	return function(slot: Slot, base: CFrame): Placement?
		local foot = base * Vector3.new(slot.p[1], slot.p[2], slot.p[3])
		local picked = KitPick.pick(slot.key, biome, foot.X, foot.Z, slot.s, slot.x, slot.room)
		if not picked then
			return nil
		end
		local choice: KitPick.Choice = picked
		local t = prepare(choice.variant.model)
		while not t and choice.variant.fallback do
			-- 2026-12-18 (miasto R10): the model this variant replaced, while the new one is not imported; 2026-12-22
			-- (miasto R12, the gate tower): at its own scale against the variant's (1 for the houses); 2026-12-23: a
			-- replaced one may have replaced another (the lighter houses)
			local fallback = choice.variant.fallback :: Kit.Variant
			t = prepare(fallback.model)
			choice = {
				variant = fallback,
				fit = choice.fit,
				size = choice.size * fallback.scale[1] / choice.variant.scale[1],
				yaw = if fallback.yaw then choice.yaw else fallback.turn or 0,
				sink = fallback.sink or 0,
				colors = KitPick.paint(fallback, foot.X, foot.Z),
			}
		end
		if not t then
			return nil
		end
		local native = if choice.fit == "width" then t.width else t.height
		if native <= 0 then
			return nil
		end
		local scale = choice.size / native
		-- 2026-12-18 (miasto R10): a whole Blender house fits its footprint into the slot's front x depth
		-- (Logic/KitSeat.houseFit; the box height measures the template's unit), its front on the slot's front
		local footprint = choice.variant.foot
		local houseStretch: number? = nil
		local back = 0 -- along the slot's local Z, its front (the street) at -Z
		if footprint and footprint[3] and footprint[3] > 0 then
			local quarter = math.floor((choice.yaw % 180) / 90 + 0.5) % 2 == 1
			local fitScale, fitStretch, fitBack =
				KitSeat.houseFit(footprint, slot.x or slot.s, slot.s, quarter, choice.variant.stretch)
			scale = fitScale * footprint[3] / t.height
			houseStretch = fitStretch
			back = fitBack
		end
		local drop = choice.sink * t.height * scale * (slot.high or 1)
		local reach = BASE[(string.split(slot.key, ":"))[1]]
		if reach and ground then
			local r = t.width * scale * reach
			local low = foot.Y - drop
			for i = 0, 6 do
				local a = i * math.pi / 3
				local h = ground(foot.X + math.cos(a) * r * math.min(i, 1), foot.Z + math.sin(a) * r * math.min(i, 1))
				if h then
					low = math.min(low, h - 0.1)
				end
			end
			drop = foot.Y - low
		end
		local tint = choice.variant.tint
		local paint = choice.variant.paint
		local material: Enum.Material? = nil
		if paint then
			local ok, value = pcall(function()
				return (Enum.Material :: any)[paint.material]
			end)
			material = if ok then value else Enum.Material.Rock
		end
		-- a slot with a length (`x`): a fixed-turn model stretched along the slot's local X to that length (a wall piece,
		-- a house front), at most 0.6x..1.6x so the painted texture keeps its look; 2026-12-16: the model's unbroken body
		-- (Data/Kit `span`) reaches the slot's ends, not its box (the wall's footing rocks left a gap at every seam)
		local stretch: number? = houseStretch
		if houseStretch == nil and slot.x and not choice.variant.yaw then
			local quarter = math.floor((choice.yaw % 180) / 90 + 0.5) % 2 == 1
			local length = (if quarter then t.sizeZ else t.sizeX) * scale
			if length > 0 then
				stretch = KitSeat.stretch(slot.x, length, choice.variant.span)
			end
		end
		-- a model with a fixed turn (a landmark: its front matters) turns with its building, a random one only by its
		-- own yaw
		local cframe = if choice.variant.yaw
			then CFrame.new(foot - Vector3.new(0, drop, 0)) * CFrame.Angles(0, math.rad(choice.yaw), 0)
			else CFrame.new(foot - Vector3.new(0, drop, 0)) * base.Rotation * CFrame.new(0, 0, back) * CFrame.Angles(
				0,
				math.rad(choice.yaw + (slot.ry or 0)),
				0
			)
		-- miasto R19: a slot lying on a slope: the model sinks and is stretched along the tilted frame
		local frame = base.Rotation * CFrame.Angles(0, math.rad(slot.ry or 0), 0)
		local tilt = slot.tilt
		if tilt then
			frame *= CFrame.Angles(0, 0, math.rad(tilt)) * CFrame.Angles(math.rad(slot.roll or 0), 0, 0)
			cframe = CFrame.new(foot) * frame * CFrame.new(0, -drop, 0) * CFrame.Angles(0, math.rad(choice.yaw), 0)
		end
		local anchor = choice.variant.anchor
		if anchor then
			-- 2026-12-16: the model's anchor point (not its box centre) on the slot's foot
			cframe = cframe * CFrame.new(-anchor[1] * scale, 0, -anchor[2] * scale)
		end
		if Kit.importTurned(t.model.Name) then
			cframe *= CFrame.Angles(0, math.pi, 0)
		end
		return {
			template = t.model,
			cframe = cframe,
			scale = scale,
			tint = if tint then Color3.fromHex(tint) else nil,
			paint = if paint and material then { color = Color3.fromHex(paint.color), material = material } else nil,
			persistent = string.sub(slot.key, 1, 9) == "landmark:" and choice.size >= Config.Kit.persistentSize,
			stretch = stretch,
			-- along the slot's own X: the build's, turned by a prop's frame (a bridge runs along the build's Z)
			axis = if stretch then frame.XVector else nil,
			grow = if slot.high or slot.wide
				then { up = frame.YVector, high = slot.high or 1, across = frame.ZVector, wide = slot.wide or 1 }
				else nil,
			colors = choice.colors,
			extent = math.max(t.height, t.width),
			skirt = slot.skirt,
			plan = choice.variant.plan,
		}
	end
end

-- 2026-12-09 (Logic/KitCollision): can the model collide by itself? Not with a Box or Hull collision on any mesh part
-- (the pack trees, the colossus, the elder tree: a box round them would hold a player in the air).
local solid: { [Model]: boolean } = {}
function KitAssets.solidOk(template: Model): boolean
	local cached = solid[template]
	if cached ~= nil then
		return cached
	end
	local ok = true
	for _, d in template:GetDescendants() do
		if
			d:IsA("MeshPart")
			and (
				d.CollisionFidelity == Enum.CollisionFidelity.Box
				or d.CollisionFidelity == Enum.CollisionFidelity.Hull
			)
		then
			ok = false
			break
		end
	end
	solid[template] = ok
	return ok
end

-- W12: the prepared model `name` of the kit (pivot at its bottom centre) and its height, or nil when the place has none
-- (one warning); for horizons and other placements outside the Blueprint slots.
function KitAssets.model(name: string): (Model?, number)
	local t = prepare(name)
	if not t then
		return nil, 0
	end
	return t.model, t.height
end

-- Box of a part in the frame `pivot` (yaw only): centre and half sizes.
local function boxIn(pivot: CFrame, part: BasePart): (Vector3, Vector3)
	local rel = pivot:ToObjectSpace(part.CFrame)
	local h = part.Size / 2
	local x, y, z = rel.RightVector, rel.UpVector, rel.LookVector
	return rel.Position,
		Vector3.new(
			math.abs(x.X) * h.X + math.abs(y.X) * h.Y + math.abs(z.X) * h.Z,
			math.abs(x.Y) * h.X + math.abs(y.Y) * h.Y + math.abs(z.Y) * h.Z,
			math.abs(x.Z) * h.X + math.abs(y.Z) * h.Y + math.abs(z.Z) * h.Z
		)
end

-- 2026-10-31: the stone skirt of a house on a slope, from its foot `depth` studs down (Logic/TownGen/Houses). The
-- model's plinth (the lowest part as wide and deep as everything that stands on the ground, at most a third of the
-- model's height) is copied downward, so the skirt is the same stone; a model without one gets a stone block
-- (Data/Kit.skirt) under the parts on the ground. Every skirt part is named "Skirt" (the model's attribute KitSkirt is
-- its depth, KitFoot the model's own foot: a measure of the model against the ground skips them).
local function addSkirt(model: Model, pivot: CFrame, depth: number)
	local ground: { { part: BasePart, lo: Vector3, hi: Vector3 } } = {}
	local lo, hi = Vector3.new(math.huge, 0, math.huge), Vector3.new(-math.huge, 0, -math.huge)
	local top = 0
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local c, h = boxIn(pivot, d)
			top = math.max(top, c.Y + h.Y)
			if c.Y - h.Y < 0.25 then
				table.insert(ground, { part = d, lo = c - h, hi = c + h })
				lo = Vector3.new(math.min(lo.X, c.X - h.X), 0, math.min(lo.Z, c.Z - h.Z))
				hi = Vector3.new(math.max(hi.X, c.X + h.X), 0, math.max(hi.Z, c.Z + h.Z))
			end
		end
	end
	if #ground == 0 then
		return
	end
	local span = hi - lo
	local band: { part: BasePart, lo: Vector3, hi: Vector3 }? = nil
	for _, g in ground do
		local size = g.hi - g.lo
		if
			size.X >= span.X * 0.85
			and size.Z >= span.Z * 0.85
			and size.Y <= top / 3
			and (band == nil or size.Y < (band.hi - band.lo).Y)
		then
			band = g
		end
	end
	if band then
		local step = (band.hi - band.lo).Y - 0.02
		for k = 1, math.min(math.ceil(depth / step), 12) do
			local copy = band.part:Clone()
			copy.Name = "Skirt"
			copy.CFrame = band.part.CFrame - Vector3.new(0, k * step, 0)
			copy.Parent = model
		end
		return
	end
	local look = Kit.skirt
	local block = Instance.new("Part")
	block.Name = "Skirt"
	block.Anchored = true
	block.CanCollide = false
	block.CanQuery = false
	block.CanTouch = false
	block.Locked = true
	block.TopSurface = Enum.SurfaceType.Smooth
	block.BottomSurface = Enum.SurfaceType.Smooth
	block.Color = Color3.fromHex(look.color)
	block.Material = (Enum.Material :: any)[look.material]
	block.Size = Vector3.new(span.X - 0.1, depth + 0.1, span.Z - 0.1)
	block.CFrame = pivot * CFrame.new((lo.X + hi.X) / 2, 0.05 - depth / 2, (lo.Z + hi.Z) / 2)
	block.Parent = model
end

local function plank(model: Model, name: string, size: Vector3, cf: CFrame, color: string, material: string)
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Locked = true
	part.CastShadow = false
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Color = Color3.fromHex(color)
	local ok, value = pcall(function()
		return (Enum.Material :: any)[material]
	end)
	part.Material = if ok and value then value else Enum.Material.WoodPlanks
	part.Size = size
	part.CFrame = cf
	part.Parent = model
	return part
end

-- 2026-12-11 (owner: "NADAL są drzwi pootwierane w budynkach i widać pustkę w środku"): closes a whole house's model
-- (a fresh clone of its template: pivot at the bottom centre, front to -Z, not scaled yet) with a dark plank core
-- inside, so the doorway and every window look onto planks, never onto the void; with collision it also keeps
-- players out of the empty house. 2026-12-12: sized only as fractions of the model's own box (Data/Kit.houseCore), so
-- it never pokes out through a wall or the roof, whatever size the FBX importer gave the template.
function KitAssets.closeHouse(model: Model, plan: { w: number, d: number, floors: number, door: number })
	local box, size = model:GetBoundingBox()
	local pivot = model:GetPivot()
	if size.X <= 0 or size.Y <= 0 or size.Z <= 0 or plan.w <= 0 then
		return
	end
	local core = Kit.houseCore
	local storeys = math.max(1, plan.floors) * 3
	local share = storeys / (storeys + core.roof * plan.w)
	local centre = pivot:PointToObjectSpace(box.Position)
	local bottom = centre.Y - size.Y / 2
	local ch = size.Y * share * core.height
	plank(
		model,
		"HouseCore",
		Vector3.new(size.X * core.width, ch, size.Z * core.depth),
		pivot * CFrame.new(centre.X, bottom + 0.02 * size.Y + ch / 2, centre.Z),
		core.color,
		core.material
	)
end

-- Every part of `model` moves away from `origin` along `axis` and grows along its own side closest to the axis (the
-- models are square to their slot).
local function stretchAlong(model: Model, origin: Vector3, axis: Vector3, stretch: number)
	if math.abs(stretch - 1) <= 1e-3 then
		return
	end
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local part = d :: BasePart
			local along = axis:Dot(part.Position - origin)
			local cf = part.CFrame
			local x = math.abs(cf.RightVector:Dot(axis))
			local y = math.abs(cf.UpVector:Dot(axis))
			local z = math.abs(cf.LookVector:Dot(axis))
			local size = part.Size
			if x >= y and x >= z then
				size = Vector3.new(size.X * stretch, size.Y, size.Z)
			elseif y >= z then
				size = Vector3.new(size.X, size.Y * stretch, size.Z)
			else
				size = Vector3.new(size.X, size.Y, size.Z * stretch)
			end
			part.Size = size
			part.CFrame = cf + axis * along * (stretch - 1)
		end
	end
end

-- miasto R24: the meshes `<...>_<word>__<Material>` in the variant's colours (one grain model, four crops)
local function recolour(model: Model, colors: { [string]: string })
	for _, d in model:GetDescendants() do
		if d:IsA("MeshPart") then
			local word = string.match(KitAssets.meshName(d), "([^_]+)__%a+$")
			local hex = word and colors[word]
			if hex then
				d.Color = Color3.fromHex(hex)
			end
		end
	end
end

-- A placed copy of a placement's model.
function KitAssets.place(placement: Placement, parent: Instance): Model
	local model = placement.template:Clone()
	local plan = placement.plan
	if plan then
		-- added before the scale and the stretch, so they follow the house's front like its own parts
		KitAssets.closeHouse(model, plan)
	end
	if math.abs(placement.scale - 1) > 1e-3 then
		model:ScaleTo(placement.scale)
	end
	model:PivotTo(placement.cframe)
	local stretch, axis = placement.stretch, placement.axis
	local origin = placement.cframe.Position
	if stretch and axis then
		stretchAlong(model, origin, axis, stretch)
	end
	local grow = placement.grow
	if grow then
		stretchAlong(model, origin, grow.up, grow.high)
		stretchAlong(model, origin, grow.across, grow.wide)
	end
	local colors = placement.colors
	if colors then
		recolour(model, colors)
	end
	local tint = placement.tint
	if tint then
		-- the leaves: colourless leaf textures take the variant's colour (Data/Kit `tint`)
		for _, d in model:GetDescendants() do
			if
				d:IsA("SurfaceAppearance")
				and d.Parent
				and (d.Parent.Name:find("Canopy") or d.Parent.Name:find("Leaves"))
			then
				d.Color = tint
				-- W28: the leaf mesh itself in the tint too, so a canopy whose texture has not loaded yet is a
				-- tinted crown, never a pale or bright green blob
				local leaves = d.Parent
				if leaves and leaves:IsA("BasePart") then
					(leaves :: BasePart).Color = tint
				end
			end
		end
	end
	local paint = placement.paint
	if paint then
		for _, d in model:GetDescendants() do
			if d:IsA("MeshPart") then
				d.TextureID = ""
				d.Color = paint.color
				d.Material = paint.material
			elseif d:IsA("SurfaceAppearance") then
				d:Destroy()
			end
		end
	end
	local skirt = placement.skirt
	if skirt and skirt > 0.05 then
		addSkirt(model, placement.cframe, skirt)
		model:SetAttribute("KitSkirt", skirt)
	end
	-- 2026-11-01: the model's own foot (world y, the stone skirt not counted) for measuring it against the ground
	model:SetAttribute("KitFoot", placement.cframe.Position.Y)
	if placement.persistent then
		model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	end
	-- W29: small props (bushes, undergrowth, pebbles) cast no shadow
	if placement.extent * placement.scale < Config.Kit.shadowMin then
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") then
				d.CastShadow = false
			end
		end
	end
	-- miasto-plynnosc: nor do the meshes of a city model smaller than the generator's own parts that cast none
	if string.sub(placement.template.Name, 1, 5) == "city_" then
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") and math.max(d.Size.X, d.Size.Y, d.Size.Z) < KitShadow.MIN_SIDE then
				d.CastShadow = false
			end
		end
	end
	model.Parent = parent
	return model
end

-- Drops the prepared templates (after Assets.Kit changed in Studio).
function KitAssets.Reset()
	table.clear(templates)
	table.clear(warned)
end

return KitAssets
