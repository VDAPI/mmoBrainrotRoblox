--!strict
-- Owner 2026-12-08 (POPRAWKI1 #1: "the dropped items should look better than this", an orange ball with a white Neon
-- cube): the drop on the ground that Logic/LootLook picked, built here for Controllers/LootController.
--   * weapon: the item's own held model (Util/WeaponBuild: the owner's real model of its tier when present, else its
--     Part look) on the ground: a blade stuck in it, an axe bitten into it, a club / bow / shield lying on its side,
--     a wand, scepter or focus floating and turning;
--   * pouch: a full leather pouch, gathered at the neck by a cord with a knot and two beads in the rarity's colour, a
--     strap with a buckle, a stitched patch and a few coins at its foot;
--   * chest (Heroic and better, or a heap of items): an iron-bound wooden chest whose domed lid of planks stands ajar
--     (wider from Heroic) over light of the rarity's colour, a brass lock and hasp with a gem, handles and coins.
-- The pouch and the chest are the primitives of Logic/LootShapes, until the owner's Blender models are imported:
-- ReplicatedStorage.Assets.Loot.loot_pouch / loot_chest (tools/loot/build_loot.py; Util/MarkerFrame markers give their
-- frame, every mesh `<piece>-<colour key>` takes its colour and material here, "accent" the rarity's, the "lid…"
-- pieces turn on the `…__hinge` marker). Around it: a soft halo of the rarity's colour from Unique, a slowly turning
-- rune ring and rising sparks from Heroic, a light shaft for Heroic (Legendary and Mythic keep LootController's
-- pillar). Low quality: the plain shapes only (no folds, stitches, coins, ring or sparks).
-- Everything is anchored and never collides, queries or touches, except the invisible hit box (clicks and the prompt).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Items = require(ReplicatedStorage.Shared.Data.Items)
local LookBuild = require(ReplicatedStorage.Shared.Util.LookBuild)
local LootLook = require(ReplicatedStorage.Shared.Logic.LootLook)
local LootShapes = require(ReplicatedStorage.Shared.Logic.LootShapes)
local MarkerFrame = require(ReplicatedStorage.Shared.Util.MarkerFrame)
local Textures = require(script.Parent.Textures)
local WeaponBuild = require(ReplicatedStorage.Shared.Util.WeaponBuild)
local WeaponLooks = require(ReplicatedStorage.Shared.Data.WeaponLooks)

local LootModel = {}

-- How the look comes in: "drop" falls and bounces, "stab" falls tip first into the ground, "rise" floats up.
export type Entry = "drop" | "stab" | "rise"

export type Built = {
	model: Model, -- everything of the drop (LootController parents it)
	root: BasePart, -- the invisible hit box: prompt, click detector, label adornee, light
	look: Model, -- the part that falls in / floats
	rest: CFrame, -- the look's resting pivot
	entry: Entry,
	spin: boolean, -- floats and turns (a magic focus)
	ring: BasePart?, -- the rune ring (turns)
	ringRest: CFrame?,
	halo: ImageLabel?, -- the halo image (pulses)
	haloBase: number, -- its resting transparency
	top: number, -- height of the look's top above the ground
}

local ASSET_NAMES = { pouch = "loot_pouch", chest = "loot_chest" }
local MARKERS: MarkerFrame.Markers = { ref = "__ref", up = "__up", fwd = "__fwd" }
local HINGE_MARKER = "__hinge"
-- Scale of a weapon's held model on the ground, by pose (a drop, not a monument; a floating focus a little bigger).
local WEAPON_SCALE: { [string]: number } = { stuck = 0.85, planted = 0.85, lie = 0.9, float = 1.15 }
local FLOAT_HEIGHT = 1.6

local function material(name: string, fallback: Enum.Material): Enum.Material
	local ok, value = pcall(function()
		return (Enum.Material :: any)[name]
	end)
	return if ok and value then value else fallback
end

-- Materials newer than some clients' enum fall back to their nearest old one.
local FALLBACK: { [string]: Enum.Material } = {
	Leather = Enum.Material.Fabric,
	WoodPlanks = Enum.Material.Wood,
}

local function materialOf(name: string): Enum.Material
	return material(name, FALLBACK[name] or Enum.Material.SmoothPlastic)
end

local function colorOf(key: string, accent: Color3): Color3
	if key == "accent" then
		return accent
	end
	local hex = LootShapes.PALETTE[key]
	return if hex then Color3.fromHex(hex) else Color3.fromRGB(128, 128, 128)
end

local function quiet(part: BasePart, shadow: boolean?)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = shadow == true
end

local function pointLight(parent: Instance, color: Color3, range: number, brightness: number)
	local light = Instance.new("PointLight")
	light.Color = color
	light.Range = range
	light.Brightness = brightness
	light.Parent = parent
end

-- A plain block.
local function block(
	parent: Instance,
	size: Vector3,
	cf: CFrame,
	color: Color3,
	mat: Enum.Material,
	shadow: boolean?
): Part
	local p = Instance.new("Part")
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = mat
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	quiet(p, shadow)
	p.Parent = parent
	return p
end

-- One primitive of Logic/LootShapes on the ground frame `g`.
local function primPart(parent: Instance, g: CFrame, prim: LootShapes.Prim, accent: Color3): BasePart
	local part: BasePart
	if prim.shape == "wedge" then
		part = Instance.new("WedgePart")
	else
		local plain = Instance.new("Part")
		if prim.shape == "ball" then
			plain.Shape = Enum.PartType.Ball
		elseif prim.shape == "cyl" then
			plain.Shape = Enum.PartType.Cylinder
		end
		part = plain
	end
	local pos, right, up = prim.pos, prim.right, prim.up
	part.Name = prim.name
	part.Size = Vector3.new(prim.size[1], prim.size[2], prim.size[3])
	part.CFrame = g
		* CFrame.fromMatrix(
			Vector3.new(pos[1], pos[2], pos[3]),
			Vector3.new(right[1], right[2], right[3]),
			Vector3.new(up[1], up[2], up[3])
		)
	part.Color = colorOf(prim.color, accent)
	part.Material = materialOf(prim.mat)
	part.Transparency = prim.transparency or 0
	part:SetAttribute("Key", prim.color)
	part:SetAttribute("Lid", prim.lid == true)
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	quiet(part, prim.shadow)
	if prim.shape == "blob" then
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = part
	end
	if prim.light then
		pointLight(part, accent, prim.light, prim.brightness or 1)
	end
	part.Parent = parent
	return part
end

-- Every primitive of `list` (the details left out on low quality).
local function shapes(parent: Instance, g: CFrame, list: { LootShapes.Prim }, accent: Color3, low: boolean)
	for _, prim in list do
		if not (low and prim.detail) then
			primPart(parent, g, prim, accent)
		end
	end
end

-- Lowest and highest world Y of a part's box.
local function spanY(cf: CFrame, size: Vector3): (number, number)
	local half = 0.5
		* (math.abs(cf.RightVector.Y) * size.X + math.abs(cf.UpVector.Y) * size.Y + math.abs(cf.LookVector.Y) * size.Z)
	return cf.Position.Y - half, cf.Position.Y + half
end

local function boundsY(model: Instance): (number, number)
	local low, high = math.huge, -math.huge
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			local a, b = spanY(item.CFrame, item.Size)
			low, high = math.min(low, a), math.max(high, b)
		end
	end
	if low == math.huge then
		return 0, 0
	end
	return low, high
end

-- Moves every part of `model` by `transform` (world space).
local function moveAll(model: Instance, transform: CFrame)
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			item.CFrame = transform * item.CFrame
		end
	end
end

-- The owner's Blender pouch / chest, prepared once: every named mesh moved into the model's own frame (the ref marker
-- at the ground centre, read by Util/MarkerFrame whatever the import did), coloured and quiet; attributes Height (its
-- top over the ground) and Hinge (the lid's hinge, a chest). False when it is missing or has no markers.
local templates: { [string]: Model | false } = {}
local function template(name: string): Model?
	local cached = templates[name]
	if cached == false then
		return nil
	elseif cached ~= nil then
		return cached :: Model
	end
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild("Loot")
	local found = folder and folder:FindFirstChild(name)
	local frame, scale = if found then MarkerFrame.read(found, MARKERS) else nil, 1
	if not found or not frame then
		templates[name] = false
		return nil
	end
	local model = Instance.new("Model")
	model.Name = name
	for _, item in found:GetDescendants() do
		if not item:IsA("BasePart") then
			continue
		end
		local base = MarkerFrame.baseName(item.Name)
		if string.find(base, "__", 1, true) then
			continue -- a marker
		end
		local piece, key = string.match(base, "^([%w_]+)%-([%w_]+)$")
		if not piece or not key then
			continue
		end
		local part = item:Clone()
		for _, child in part:GetChildren() do
			child:Destroy() -- an importer's SurfaceAppearance or texture: the colour key paints it
		end
		local localCf = frame:ToObjectSpace(item.CFrame)
		part.Size = item.Size * scale
		part.CFrame = CFrame.new(localCf.Position * scale) * localCf.Rotation
		quiet(part, key ~= "accent" and key ~= "gold")
		local accentSpec = if key == "accent" then LootShapes.ACCENT[piece] else nil
		part.Color = colorOf(key, Color3.new(1, 1, 1))
		part.Material =
			materialOf(if accentSpec then accentSpec.mat else LootShapes.MESH_MATERIAL[key] or "SmoothPlastic")
		if part:IsA("MeshPart") then
			part.TextureID = ""
		end
		part:SetAttribute("Piece", piece)
		part:SetAttribute("Key", key)
		part.Parent = model
	end
	if not model:FindFirstChildWhichIsA("BasePart") then
		model:Destroy()
		templates[name] = false
		return nil
	end
	LookBuild.stripScripts(model)
	model.WorldPivot = CFrame.identity
	local _, high = boundsY(model)
	model:SetAttribute("Height", high)
	local hinge = MarkerFrame.find(found, HINGE_MARKER)
	if hinge then
		model:SetAttribute("Hinge", frame:PointToObjectSpace(hinge.Position) * scale)
	end
	templates[name] = model
	return model
end

-- The Blender body standing on `ground`, `height` studs tall, its accent pieces in the rarity's colour and its lid
-- turned `open` on the hinge; false without one.
local function assetBody(
	name: string,
	ground: CFrame,
	height: number,
	accent: Color3,
	open: number,
	parent: Instance
): boolean
	local source = template(name)
	if not source then
		return false
	end
	local model = source:Clone()
	local measured = (model:GetAttribute("Height") :: number?) or height
	local scale = if measured > 0.01 then height / measured else 1
	model:PivotTo(ground)
	if math.abs(scale - 1) > 1e-3 then
		model:ScaleTo(scale)
	end
	local hinge = model:GetAttribute("Hinge") :: Vector3?
	local turn: CFrame? = nil
	if hinge and open ~= 0 then
		local at = ground * CFrame.new(hinge * scale)
		turn = at * CFrame.Angles(open, 0, 0) * at:Inverse()
	end
	for _, part in model:GetChildren() do
		if not part:IsA("BasePart") then
			continue
		end
		local piece = part:GetAttribute("Piece") :: string?
		local lid = piece ~= nil and string.sub(piece, 1, 3) == "lid"
		part:SetAttribute("Lid", lid)
		if turn and lid then
			part.CFrame = turn * part.CFrame
		end
		if part:GetAttribute("Key") == "accent" then
			part.Color = accent
			local spec = piece and LootShapes.ACCENT[piece]
			if spec and spec.light then
				pointLight(part, accent, spec.light, spec.brightness or 1)
			end
		end
		part.Parent = parent
	end
	model:Destroy()
	return true
end

-- Pouch and chest ----------------------------------------------------------------------------------------------------

local function pouch(parent: Model, g: CFrame, accent: Color3, low: boolean)
	if not assetBody(ASSET_NAMES.pouch, g, LootShapes.POUCH_HEIGHT, accent, 0, parent) then
		shapes(parent, g, LootShapes.pouch(), accent, low)
	end
end

local function chest(parent: Model, g: CFrame, accent: Color3, open: number, low: boolean)
	if not assetBody(ASSET_NAMES.chest, g, LootShapes.CHEST_HEIGHT, accent, open, parent) then
		shapes(parent, g, LootShapes.chest(open), accent, low)
	end
end

export type Chest = { model: Model, setOpen: (angle: number) -> () }

-- 2026-12-25 (the Dragon Shop's chests): the same chest alone for a window's viewport, closed, standing on the origin
-- with its front towards -Z. `paint` = its own colours by palette key; `trim` = what stands on its lid
-- (LootShapes.trim), and then no gold in it or round it; `setOpen` turns the lid (radians).
function LootModel.chest(accent: Color3, paint: { [string]: string }, trim: string?): Chest
	local model = Instance.new("Model")
	chest(model, CFrame.identity, accent, 0, false)
	if trim then
		for _, part in model:GetDescendants() do
			local name = part:GetAttribute("Piece") or part.Name
			if part:GetAttribute("Key") == "gold" or string.sub(name :: string, 1, 4) == "heap" then
				part:Destroy()
			end
		end
		shapes(model, CFrame.identity, LootShapes.trim(trim), accent, false)
	end
	local lids: { [BasePart]: CFrame } = {}
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			local hex = paint[part:GetAttribute("Key") :: string]
			if hex then
				part.Color = Color3.fromHex(hex)
			end
			if part:GetAttribute("Lid") == true then
				lids[part] = part.CFrame
			end
		end
	end
	local hinge = CFrame.new(LootShapes.HINGE[1], LootShapes.HINGE[2], LootShapes.HINGE[3])
	return {
		model = model,
		setOpen = function(angle: number)
			local turn = hinge * CFrame.Angles(angle, 0, 0) * hinge:Inverse()
			for part, closed in lids do
				part.CFrame = turn * closed
			end
		end,
	}
end

-- Weapon -------------------------------------------------------------------------------------------------------------

-- The held model of `def` built on a stand-in hand at the origin: (its parts' holder, grip, tip) or nil.
local function heldModel(def: any, itemType: string, accent: Color3, rarity: number): (Model?, Vector3, Vector3)
	local look = WeaponLooks.get(itemType)
	if not look then
		return nil, Vector3.zero, Vector3.zero
	end
	local holder = Instance.new("Model")
	local anchor = Instance.new("Part")
	anchor.Name = if look.hand == "back" then "UpperTorso" elseif look.hand == "left" then "LeftHand" else "RightHand"
	anchor.Size = Vector3.new(0.2, 0.2, 0.2)
	anchor.Anchored = true
	anchor.CFrame = CFrame.identity
	anchor.Parent = holder
	local held = WeaponBuild.attach(holder, itemType, accent, "LootWeapon", def, rarity)
	if not held then
		holder:Destroy()
		return nil, Vector3.zero, Vector3.zero
	end
	local grip = held:FindFirstChild("VaelthornGrip")
	local tip = held:FindFirstChild("VaelthornTip")
	local gripAt = if grip and grip:IsA("Attachment") then grip.WorldPosition else held.Position
	local tipAt = if tip and tip:IsA("Attachment") then tip.WorldPosition else held.Position + Vector3.yAxis
	anchor:Destroy()
	for _, item in holder:GetDescendants() do
		if item:IsA("JointInstance") or item:IsA("WeldConstraint") or item:IsA("Attachment") then
			item:Destroy()
		elseif item:IsA("BasePart") then
			quiet(item, true)
		end
	end
	return holder, gripAt, tipAt
end

-- Puts the built weapon on the ground at `g` in its pose. False when its type has no held look.
local function weapon(parent: Model, g: CFrame, look: LootLook.Look, accent: Color3, seed: number): boolean
	local item = look.item
	local def = item and Items.get(item.id)
	local itemType = look.itemType
	if not def or not itemType then
		return false
	end
	local holder, grip, tip = heldModel(def, itemType, accent, look.rarity)
	if not holder then
		return false
	end
	local rng = Random.new(seed)
	local length = math.max(0.3, (tip - grip).Magnitude)
	local along = (tip - grip).Unit
	local side = along:Cross(Vector3.zAxis)
	if side.Magnitude < 0.1 then
		side = along:Cross(Vector3.xAxis)
	end
	side = side.Unit
	-- the weapon's own frame: origin at the grip, +Y towards the tip
	local own = CFrame.fromMatrix(grip, side, along)
	local pose = look.pose or "lie"
	local place: CFrame
	if pose == "stuck" or pose == "planted" then
		-- tip down into the ground, leaning a little (an axe more: bitten in on its edge)
		local bury = if pose == "stuck" then 0.16 * length else 0.1 * length
		local lean = if pose == "stuck" then rng:NextNumber(0.08, 0.22) else rng:NextNumber(0.4, 0.55)
		local dir = rng:NextNumber(0, math.pi * 2)
		place = g
			* CFrame.fromAxisAngle(Vector3.new(math.cos(dir), 0, math.sin(dir)), lean)
			* CFrame.new(0, length - bury, 0)
			* CFrame.Angles(math.pi, 0, 0)
	elseif pose == "float" then
		place = g * CFrame.new(0, FLOAT_HEIGHT - length / 2, 0)
	else
		-- lying on its side: along the ground, centred, on the face that keeps it lowest
		local best: CFrame? = nil
		local bestHeight = math.huge
		for _, roll in { 0, math.pi / 2 } do
			local candidate = g
				* CFrame.Angles(0, 0, math.pi / 2)
				* CFrame.Angles(0, roll, 0)
				* CFrame.new(0, -length / 2, 0)
			local transform = candidate * own:Inverse()
			local low, high = math.huge, -math.huge
			for _, part in holder:GetDescendants() do
				if part:IsA("BasePart") then
					local a, b = spanY(transform * part.CFrame, part.Size)
					low, high = math.min(low, a), math.max(high, b)
				end
			end
			if high - low < bestHeight then
				best, bestHeight = candidate, high - low
			end
		end
		place = best or g
	end
	moveAll(holder, place * own:Inverse())
	if pose == "lie" then
		-- rest on the ground (a hair above it)
		local low = boundsY(holder)
		moveAll(holder, CFrame.new(0, g.Position.Y + 0.03 - low, 0))
	elseif pose == "float" then
		-- the middle of the item at the float height over the drop's centre
		local cf, _ = holder:GetBoundingBox()
		local centre = g:PointToWorldSpace(Vector3.new(0, FLOAT_HEIGHT, 0))
		moveAll(holder, CFrame.new(centre - cf.Position))
	end
	holder.WorldPivot = g
	holder:ScaleTo(WEAPON_SCALE[pose] or 1)
	for _, child in holder:GetChildren() do
		child.Parent = parent
	end
	holder:Destroy()
	local light = Instance.new("PointLight")
	light.Color = accent
	light.Range = 6
	light.Brightness = 0.9
	local first = parent:FindFirstChildWhichIsA("BasePart", true)
	if first then
		light.Parent = first
	end
	return true
end

-- Glow on the ground ---------------------------------------------------------------------------------------------------

-- A flat image on the ground (a texture of Data/VfxTextures, tinted, unlit): its holder and image, or nil.
local function groundImage(
	parent: Instance,
	key: string,
	size: number,
	cf: CFrame,
	color: Color3
): (BasePart?, ImageLabel?)
	local id = Textures.id(key)
	if not id then
		return nil, nil
	end
	local holder = block(parent, Vector3.new(size, 0.05, size), cf, color, Enum.Material.SmoothPlastic)
	holder.Transparency = 1
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Top
	gui.LightInfluence = 0
	gui.Brightness = 2
	gui.CanvasSize = Vector2.new(256, 256)
	gui.Parent = holder
	local image = Instance.new("ImageLabel")
	image.Name = "Image"
	image.BackgroundTransparency = 1
	image.Size = UDim2.fromScale(1, 1)
	image.Image = id
	image.ImageColor3 = color
	image.Parent = gui
	return holder, image
end

local function sparks(parent: Instance, g: CFrame, color: Color3, rate: number)
	local holder =
		block(parent, Vector3.new(2.4, 0.1, 2.4), g * CFrame.new(0, 0.1, 0), color, Enum.Material.SmoothPlastic)
	holder.Transparency = 1
	local e = Instance.new("ParticleEmitter")
	e.Shape = Enum.ParticleEmitterShape.Disc
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	e.EmissionDirection = Enum.NormalId.Top
	e.Color = ColorSequence.new(color, Color3.new(1, 1, 1):Lerp(color, 0.5))
	e.LightEmission = 1
	e.LightInfluence = 0
	e.Rate = rate
	e.Lifetime = NumberRange.new(1.2, 2.2)
	e.Speed = NumberRange.new(0.6, 1.6)
	e.Acceleration = Vector3.new(0, 0.5, 0)
	e.SpreadAngle = Vector2.new(12, 12)
	e.RotSpeed = NumberRange.new(-90, 90)
	e.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0),
		NumberSequenceKeypoint.new(0.2, 0.2),
		NumberSequenceKeypoint.new(1, 0),
	})
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.2),
		NumberSequenceKeypoint.new(1, 1),
	})
	if not Textures.particle(e, "spark") then
		Textures.plainParticle(e)
	end
	e.Parent = holder
end

local function shaft(parent: Instance, g: CFrame, color: Color3, height: number)
	local holder = block(parent, Vector3.new(0.2, 0.2, 0.2), g, color, Enum.Material.SmoothPlastic)
	holder.Transparency = 1
	local a0 = Instance.new("Attachment")
	a0.Parent = holder
	local a1 = Instance.new("Attachment")
	a1.Position = Vector3.new(0, height, 0)
	a1.Parent = holder
	local beam = Instance.new("Beam")
	beam.Attachment0 = a0
	beam.Attachment1 = a1
	beam.FaceCamera = true
	beam.Width0 = 1.6
	beam.Width1 = 0.4
	beam.LightEmission = 1
	beam.LightInfluence = 0
	beam.Color = ColorSequence.new(color)
	beam.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.55),
		NumberSequenceKeypoint.new(0.6, 0.85),
		NumberSequenceKeypoint.new(1, 1),
	})
	beam.Segments = 2
	beam.Parent = holder
end

-- Build ------------------------------------------------------------------------------------------------------------------

-- The whole drop of `look` standing on `ground` (the ground point, turned by the drop's yaw). `seed` varies a weapon's
-- lean; `low` = the low graphics quality.
function LootModel.build(look: LootLook.Look, ground: CFrame, accent: Color3, seed: number, low: boolean): Built
	local model = Instance.new("Model")
	local body = Instance.new("Model")
	body.Name = "Look"
	body.Parent = model
	local entry: Entry = "drop"
	local spin = false
	local built = false
	if look.kind == "weapon" then
		built = weapon(body, ground, look, accent, seed)
		if built then
			entry = if look.pose == "stuck" or look.pose == "planted"
				then "stab"
				elseif look.pose == "float" then "rise"
				else "drop"
			spin = look.pose == "float"
		end
	end
	if not built then
		if look.kind == "chest" then
			chest(body, ground, accent, look.lid, low)
		else
			pouch(body, ground, accent, low)
		end
	end
	body.WorldPivot = ground
	local _, high = boundsY(body)
	local top = math.max(1, high - ground.Position.Y)

	-- the hit box over the look (clicks, the prompt, the label)
	local root = Instance.new("Part")
	root.Name = "Hit"
	root.Size = Vector3.new(2.4, math.max(1.8, top), 2.4)
	root.CFrame = ground * CFrame.new(0, root.Size.Y / 2, 0)
	root.Transparency = 1
	root.Anchored = true
	root.CanCollide = false
	root.CanTouch = false
	root.CanQuery = true
	root.CastShadow = false
	root.Parent = model
	model.PrimaryPart = root

	local result: Built = {
		model = model,
		root = root,
		look = body,
		rest = body:GetPivot(),
		entry = entry,
		spin = spin,
		ring = nil,
		ringRest = nil,
		halo = nil,
		haloBase = 1,
		top = top,
	}
	local flat = ground * CFrame.new(0, 0.04, 0)
	if look.halo > 0 then
		local size = 3.4 + look.halo * 1.6
		local _, image = groundImage(model, "glow", size, flat, accent)
		if image then
			result.haloBase = 0.85 - look.halo * 0.45
			image.ImageTransparency = result.haloBase
			result.halo = image
		end
	end
	if not low and look.ring then
		local holder, image = groundImage(model, "ring", 3.2, flat * CFrame.new(0, 0.02, 0), accent)
		if holder and image then
			image.ImageTransparency = 0.35
			result.ring = holder
			result.ringRest = holder.CFrame
		end
	end
	if not low and look.sparks > 0 then
		sparks(model, ground, accent, look.sparks)
	end
	if look.shaft then
		shaft(model, ground, accent, 9)
	end
	return result
end

-- For a test of the asset hook: forget the prepared Blender bodies (a new import in Studio).
function LootModel.Reset()
	table.clear(templates)
end

return LootModel
