--!strict
-- Placeholder visuals of cosmetics (Data/Cosmetics), built from parts and particles. Used by the server
-- (CosmeticService, on real characters) and by the wardrobe preview (on a cloned model in a ViewportFrame).
-- Every apply* call first removes what it added before, so it can be called again at any time.
-- S132 (DESIGN-17 §9a): outfits and the dye are drawn by Util/AvatarBuild from Logic/CharacterLook.resolve (the class
-- look); applyOutfit / applyDye / applyAll stay with their names and signatures as a compatibility path (an outfit over
-- the model as it is). CosmeticService and the wardrobe use AvatarBuild directly.

local Anatomy = require("../Logic/Anatomy")
local AvatarBuild = require("./AvatarBuild")
local CharacterLook = require("../Logic/CharacterLook")
local CosmeticFx = require("../Data/CosmeticFx")
local CosmeticRules = require("../Logic/CosmeticRules")
local Cosmetics = require("../Data/Cosmetics")
local LookBuild = require("./LookBuild")
local PetMesh = require("../Logic/PetMesh")
local PetModels = require("../Data/PetModels")
local PetRigs = require("../Data/PetRigs")
local VfxTextures = require("../Data/VfxTextures")

local CosmeticLook = {}

local OUTFIT_FOLDER = "VaelthornOutfit"
local AURA = "VaelthornAura"
local TRAIL = "VaelthornTrail"
local WEAPON_FX = "VaelthornWeaponFx"
-- S122: the Cloak of Luring cape (applyLure) and the outfit cape it covers. S132 (class looks) keeps this contract:
-- the outfit cape part is named OUTFIT_CAPE and the model attribute LureCape says the lure cape is on.
local LURE_FOLDER = "VaelthornLureCape"
local OUTFIT_CAPE = "OutfitCape"
local LURE_ATTRIBUTE = "LureCape"

local BODY_MAIN = {
	UpperTorso = true,
	LowerTorso = true,
	Torso = true,
	LeftUpperArm = true,
	RightUpperArm = true,
	["Left Arm"] = true,
	["Right Arm"] = true,
}
local BODY_SECOND = {
	LeftLowerArm = true,
	RightLowerArm = true,
	LeftHand = true,
	RightHand = true,
	LeftUpperLeg = true,
	RightUpperLeg = true,
	LeftLowerLeg = true,
	RightLowerLeg = true,
	LeftFoot = true,
	RightFoot = true,
	["Left Leg"] = true,
	["Right Leg"] = true,
}

local function torso(model: Model): BasePart?
	return (model:FindFirstChild("UpperTorso") or model:FindFirstChild("Torso")) :: BasePart?
end

local function weld(part: BasePart, to: BasePart, offset: CFrame)
	part.CFrame = to.CFrame * offset
	local w = Instance.new("WeldConstraint")
	w.Part0 = to
	w.Part1 = part
	w.Parent = part
end

local function piece(
	folder: Instance,
	to: BasePart?,
	size: Vector3,
	offset: CFrame,
	color: Color3,
	shape: Enum.PartType?,
	material: Enum.Material?
): BasePart?
	if not to then
		return nil
	end
	local part = Instance.new("Part")
	part.Name = "Piece"
	part.Size = size
	part.Shape = shape or Enum.PartType.Block
	part.Color = color
	part.Material = material or Enum.Material.SmoothPlastic
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CastShadow = false
	weld(part, to, offset)
	part.Parent = folder
	return part
end

local function clear(model: Model, name: string)
	for _, child in model:GetDescendants() do
		if child.Name == name then
			child:Destroy()
		end
	end
end

-- Compatibility (S132): the outfit `id` over the model as it is (Util/AvatarBuild in avatar mode, the dye with
-- `dyeId`). A class outfit is drawn for any model here; the game checks the class before (Logic/Premium.canEquip).
function CosmeticLook.applyOutfit(model: Model, id: string?, dyeId: string?)
	local old = model:FindFirstChild(OUTFIT_FOLDER) -- an outfit drawn before S132
	if old then
		old:Destroy()
	end
	local def = if id then Cosmetics.get(id) else nil
	if not def or def.kind ~= "outfit" then
		AvatarBuild.clearProcedural(model)
		return
	end
	-- owner 2026-12-11: avatar mode wears nothing of the game's look, so the outfit comes from the class look without
	-- its face and hair (the model keeps its own)
	local spec = CharacterLook.resolve({
		classId = def.class or "",
		look = nil,
		outfitId = def.id,
		dye = dyeId,
		robloxAvatar = false,
	})
	spec.face, spec.hair = nil, nil
	AvatarBuild.applyProcedural(model, spec, true)
end

-- Whether `color` is the hex colour `hex` (part colours are stored with 8 bits per channel).
local function sameColor(color: Color3, hex: string?): boolean
	if hex == nil then
		return false
	end
	local want = Color3.fromHex(hex)
	return math.abs(color.R - want.R) < 0.003
		and math.abs(color.G - want.G) < 0.003
		and math.abs(color.B - want.B) < 0.003
end

-- S123: recolours the worn outfit with a dye (Logic/CosmeticRules.dyed): the body parts the outfit coloured (their
-- original colour is in the VaelthornColor attribute; BODY_MAIN gets the main colour, BODY_SECOND the second one) and
-- the outfit's accessories of the outfit's main / second colour (Neon and Metal ones too). Nothing without an outfit
-- or a dye; never the Cloak of Luring cape, the aura, the trail or the weapon effect. Taking the dye off is a new
-- applyAll (applyOutfit restores and rebuilds everything).
-- S132 (DESIGN-17 §9a): compatibility only. The game puts the dye into Logic/CharacterLook.resolve (the outfit's colours
-- before drawing); calling this after Util/AvatarBuild would paint the body a second time.
function CosmeticLook.applyDye(model: Model, dyeId: string?, outfitId: string?)
	local outfit = if outfitId then Cosmetics.get(outfitId) else nil
	local dye = if dyeId then Cosmetics.get(dyeId) else nil
	local mainHex, secondHex = CosmeticRules.dyed(outfit, dye)
	if not outfit or not mainHex then
		return
	end
	local main = Color3.fromHex(mainHex)
	local second = Color3.fromHex(secondHex or mainHex)
	for _, part in model:GetChildren() do
		if part:IsA("BasePart") and typeof(part:GetAttribute("VaelthornColor")) == "Color3" then
			if BODY_MAIN[part.Name] then
				part.Color = main
			elseif BODY_SECOND[part.Name] then
				part.Color = second
			end
		end
	end
	local folder = model:FindFirstChild(OUTFIT_FOLDER) or model:FindFirstChild("VaelthornClassLook")
	if not folder then
		return
	end
	local outfitSecond = outfit.color2 or outfit.color
	for _, part in folder:GetDescendants() do
		if part:IsA("BasePart") then
			-- the second colour first: an outfit without color2 paints everything in its main colour
			if sameColor(part.Color, outfitSecond) and outfit.color2 ~= nil then
				part.Color = second
			elseif sameColor(part.Color, outfit.color) then
				part.Color = main
			end
		end
	end
end

-- 2026-12-09: the life, fade and glow of every effect emitter come from Data/CosmeticFx (the wardrobe's preview draws
-- its stand-ins from the same numbers)
local function emitter(color: Color3, rate: number, size: number, speed: number): ParticleEmitter
	local fx = CosmeticFx.AURA
	local e = Instance.new("ParticleEmitter")
	e.Color = ColorSequence.new(color)
	e.LightEmission = fx.light
	e.Rate = rate
	e.Lifetime = NumberRange.new(fx.life[1], fx.life[2])
	e.Speed = NumberRange.new(speed * 0.5, speed)
	e.SpreadAngle = Vector2.new(180, 180)
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size), NumberSequenceKeypoint.new(1, 0) })
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, fx.alpha[1]),
		NumberSequenceKeypoint.new(1, fx.alpha[2]),
	})
	e:SetAttribute("VaelthornBaseRate", rate)
	return e
end

-- S122 (DESIGN-17 §3): the Cloak of Luring, a dark red cape with a faint smoke, seen by everyone. Not a cosmetic
-- slot and nothing saved: LureService calls it while the cloak is on and has time. While on it hides the outfit cape
-- (OutfitCape parts), so the order of CosmeticService.applyLook and LureService does not matter.
function CosmeticLook.applyLure(model: Model, on: boolean)
	local old = model:FindFirstChild(LURE_FOLDER)
	if old then
		old:Destroy()
	end
	model:SetAttribute(LURE_ATTRIBUTE, on)
	for _, part in model:GetDescendants() do
		if part.Name == OUTFIT_CAPE and part:IsA("BasePart") then
			part.Transparency = if on then 1 else 0
		end
	end
	if not on then
		return
	end
	local body = torso(model)
	if not body then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = LURE_FOLDER
	folder.Parent = model
	local offset = CFrame.new(0, -0.7, 0.66) * CFrame.Angles(0.14, 0, 0)
	local cape =
		piece(folder, body, Vector3.new(2.0, 2.9, 0.14), offset, Color3.fromHex("#5E1218"), nil, Enum.Material.Fabric)
	-- a darker hem along the bottom edge
	piece(
		folder,
		body,
		Vector3.new(2.04, 0.18, 0.16),
		offset * CFrame.new(0, -1.36, 0),
		Color3.fromHex("#3B0A0F"),
		nil,
		Enum.Material.Fabric
	)
	if cape then
		local smoke = emitter(Color3.fromHex("#3A2A2A"), 4, 0.35, 0.6)
		smoke.Name = "LureSmoke"
		smoke.LightEmission = 0
		smoke.SpreadAngle = Vector2.new(25, 25)
		smoke.EmissionDirection = Enum.NormalId.Top
		smoke.Acceleration = Vector3.new(0, 0.8, 0)
		smoke.Parent = cape
	end
end

-- An effect emitter from its CosmeticFx numbers (its texture when uploaded, else the plain default particle).
local function fxEmitter(fx: CosmeticFx.Emitter, color: Color3, texture: string?): ParticleEmitter
	local e = emitter(color, fx.rate, fx.size, fx.speed)
	e.LightEmission = fx.light
	e.Lifetime = NumberRange.new(fx.life[1], fx.life[2])
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, fx.alpha[1]),
		NumberSequenceKeypoint.new(1, fx.alpha[2]),
	})
	e.Acceleration = Vector3.new(0, fx.rise, 0)
	local key = texture or fx.texture
	local image = key and VfxTextures.idOf(key)
	if image then
		e.Texture = image
	end
	return e
end

-- 2026-12-11 (owner: the aura could not be seen): the motes rise on a shell round the body (an invisible massless
-- box welded to the root, the emitter on its cylinder's surface) and a soft glow of the colour fills the root.
function CosmeticLook.applyAura(model: Model, id: string?)
	clear(model, AURA)
	local def = id and Cosmetics.get(id)
	local root = model:FindFirstChild("HumanoidRootPart")
	if not def or def.kind ~= "aura" or not root or not root:IsA("BasePart") then
		return
	end
	local color = Color3.fromHex(def.color)
	local fx = CosmeticFx.AURA
	local ring = fx.ring or 1.6
	local span = fx.span or { -3, 2.4 }
	local shell = Instance.new("Part")
	shell.Name = AURA
	-- the emitter's cylinder stands along the part's Y
	shell.Size = Vector3.new(ring * 2, span[2] - span[1], ring * 2)
	shell.Transparency = 1
	shell.CanCollide = false
	shell.CanQuery = false
	shell.CanTouch = false
	shell.Massless = true
	shell.CastShadow = false
	weld(shell, root, CFrame.new(0, (span[1] + span[2]) / 2, 0))
	local e = fxEmitter(fx, color, CosmeticFx.auraTexture(def.id))
	if def.color2 then
		e.Color = ColorSequence.new(color, Color3.fromHex(def.color2))
	end
	e.Name = AURA
	e.Shape = Enum.ParticleEmitterShape.Cylinder
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface
	e.ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward
	e.Parent = shell
	shell.Parent = model
	local glow = fxEmitter(CosmeticFx.AURA_GLOW, color)
	glow.Name = AURA
	glow.Parent = root
	-- 2026-12-12: rings of light going out over the ground from the feet, and the ground lit in the aura's colour
	local rings = CosmeticFx.AURA_RING
	local feet = Instance.new("Attachment")
	feet.Name = AURA
	feet.Position = Vector3.new(0, -rings.lift, 0)
	feet.Parent = root
	local ring = Instance.new("ParticleEmitter")
	ring.Name = AURA
	ring.Color = ColorSequence.new(color, Color3.fromHex(def.color2 or def.color))
	ring.LightEmission = rings.light
	ring.Rate = rings.rate
	ring.Lifetime = NumberRange.new(rings.life)
	ring.Speed = NumberRange.new(0.01)
	ring.EmissionDirection = Enum.NormalId.Top
	ring.SpreadAngle = Vector2.zero
	ring.Orientation = Enum.ParticleOrientation.VelocityPerpendicular
	ring.Size = NumberSequence.new(rings.from, rings.to)
	ring.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.15, rings.alpha[1]),
		NumberSequenceKeypoint.new(1, rings.alpha[2]),
	})
	ring.LockedToPart = true
	local ringImage = VfxTextures.idOf(rings.texture)
	if ringImage then
		ring.Texture = ringImage
	end
	ring:SetAttribute("VaelthornBaseRate", rings.rate)
	ring.Parent = feet
	local light = Instance.new("PointLight")
	light.Name = AURA
	light.Color = color
	light.Brightness = CosmeticFx.AURA_LIGHT.brightness
	light.Range = CosmeticFx.AURA_LIGHT.range
	light.Shadows = false
	light.Parent = root
end

function CosmeticLook.applyTrail(model: Model, id: string?)
	clear(model, TRAIL)
	local def = id and Cosmetics.get(id)
	local root = model:FindFirstChild("HumanoidRootPart")
	if not def or def.kind ~= "trail" or not root then
		return
	end
	local fx = CosmeticFx.TRAIL
	local a0 = Instance.new("Attachment")
	a0.Position = Vector3.new(0, fx.height, 0)
	a0.Parent = root
	a0.Name = TRAIL
	local a1 = Instance.new("Attachment")
	a1.Position = Vector3.new(0, -fx.height, 0)
	a1.Parent = root
	a1.Name = TRAIL
	local trail = Instance.new("Trail")
	trail.Name = TRAIL
	trail.Attachment0 = a0
	trail.Attachment1 = a1
	trail.Lifetime = fx.life
	trail.LightEmission = fx.light
	trail.Color = ColorSequence.new(Color3.fromHex(def.color), Color3.fromHex(def.color2 or def.color))
	trail.Transparency = NumberSequence.new(fx.alpha[1], fx.alpha[2])
	trail.MinLength = 0.05
	trail.Brightness = fx.brightness or 1
	trail.Parent = root
	-- 2026-12-12: sparkles left behind at the feet as the character walks
	local sparks = fxEmitter(CosmeticFx.TRAIL_SPARKS, Color3.fromHex(def.color))
	sparks.Color = ColorSequence.new(Color3.fromHex(def.color), Color3.fromHex(def.color2 or def.color))
	sparks.Name = TRAIL
	sparks.Parent = a1
end

function CosmeticLook.applyWeapon(model: Model, id: string?)
	clear(model, WEAPON_FX)
	local def = id and Cosmetics.get(id)
	local weapon = model:FindFirstChild("VaelthornWeapon", true) :: BasePart?
	if not def or def.kind ~= "weapon" or not weapon or not weapon:IsA("BasePart") then
		return
	end
	local fx = CosmeticFx.WEAPON
	local main = Color3.fromHex(def.color)
	local e = fxEmitter(fx, main)
	e.Name = WEAPON_FX
	e.Parent = weapon
	-- 2026-12-11: every weapon effect glows with its main colour (it was only the two-colour ones)
	local light = Instance.new("PointLight")
	light.Name = WEAPON_FX
	light.Color = main
	light.Brightness = CosmeticFx.WEAPON_LIGHT.brightness
	light.Range = CosmeticFx.WEAPON_LIGHT.range
	light.Shadows = false
	light.Parent = weapon
	-- 2026-12-12: a swing trail along the blade (its longest side), in the effect's colours
	local size = weapon.Size
	local axis = if size.Y >= size.X and size.Y >= size.Z
		then Vector3.yAxis
		elseif size.X >= size.Z then Vector3.xAxis
		else Vector3.zAxis
	local length = math.max(size.X, size.Y, size.Z)
	if length >= 1.2 then
		local tip = Instance.new("Attachment")
		tip.Name = WEAPON_FX
		tip.Position = axis * (length * 0.45)
		tip.Parent = weapon
		local base = Instance.new("Attachment")
		base.Name = WEAPON_FX
		base.Position = axis * (-length * 0.1)
		base.Parent = weapon
		local swing = CosmeticFx.WEAPON_TRAIL
		local trail = Instance.new("Trail")
		trail.Name = WEAPON_FX
		trail.Attachment0 = tip
		trail.Attachment1 = base
		trail.Lifetime = swing.life
		trail.LightEmission = swing.light
		trail.Color = ColorSequence.new(main, Color3.fromHex(def.color2 or def.color))
		trail.Transparency = NumberSequence.new(swing.alpha[1], swing.alpha[2])
		trail.MinLength = 0.1
		trail.Parent = weapon
	end
	-- 2026-12-09: a second colour (the arena looks, the VIP and season weapons) fades the particles into it and adds
	-- sparks of it
	if def.color2 then
		local second = Color3.fromHex(def.color2)
		e.Color = ColorSequence.new(main, second)
		local sparks = fxEmitter(CosmeticFx.WEAPON_SPARKS, second)
		sparks.Name = WEAPON_FX
		sparks.Parent = weapon
	end
end

-- Pets ---------------------------------------------------------------------------------------------

-- Builds an anchored, non-colliding pet model (clients move it) from the pet's look (S24, Logic/Anatomy at
-- Cosmetics.PET_SCALE). PrimaryPart "LookRoot"; attribute PetLift = height of the LookRoot centre above the
-- ground, Flies = whether the pet flies. A model in ReplicatedStorage.Assets.Pets.<id> replaces the
-- generated look (anchored, scripts removed).
local function petMarker(model: Instance, suffix: string): BasePart?
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") and string.sub(PetMesh.clean(item.Name), -#suffix) == suffix then
			return item
		end
	end
	return nil
end

-- The lowest world Y of a part's box.
local function lowestY(cf: CFrame, size: Vector3): number
	local half = 0.5
		* (math.abs(cf.RightVector.Y) * size.X + math.abs(cf.UpVector.Y) * size.Y + math.abs(cf.LookVector.Y) * size.Z)
	return cf.Position.Y - half
end

-- Owner 2026-12-07: a Blender pet (Data/PetModels): the markers give the frame and scale, every mesh is coloured from
-- the look and the moving pieces get PetController's Role / Pivot / Side. The pet stands on its pivot (lift 0), at its
-- paws. Nil when the markers are missing.
local function blenderPet(template: Model, look: any): Model?
	local ref = petMarker(template, PetModels.MARKERS.ref)
	local up = petMarker(template, PetModels.MARKERS.up)
	local fwd = petMarker(template, PetModels.MARKERS.fwd)
	if not ref or not up or not fwd then
		return nil
	end
	local scale = 1 / math.max(1e-3, ref.Size.X)
	local yAxis = (up.Position - ref.Position).Unit
	local zAxis = -(fwd.Position - ref.Position).Unit
	local frame = CFrame.fromMatrix(ref.Position, yAxis:Cross(zAxis), yAxis, zAxis)
	local colors = if type(look) == "table" then look.colors else nil
	local materials = if type(look) == "table" then look.materials else nil
	local clone = template:Clone()
	LookBuild.stripScripts(clone)
	local pivots: { [string]: Vector3 } = {}
	local pieces: { { part: BasePart, motion: string?, piece: string } } = {}
	for _, item in clone:GetDescendants() do
		if not item:IsA("BasePart") then
			continue
		end
		local localCf = frame:ToObjectSpace(item.CFrame)
		local at = localCf.Position * scale
		local pivotOf = PetMesh.pivotOf(item.Name)
		if pivotOf then
			pivots[pivotOf] = at
			item:Destroy()
			continue
		end
		local parsed = PetMesh.parse(item.Name)
		if not parsed then
			item:Destroy() -- a marker or an unnamed mesh
			continue
		end
		item.Size *= scale
		item.CFrame = CFrame.new(at) * localCf.Rotation
		item.Anchored = true
		item.CanCollide = false
		item.CanTouch = false
		item.CanQuery = false
		item.CastShadow = false
		item.Color = Color3.fromHex(PetMesh.color(parsed.color, colors))
		local ok, material = pcall(function()
			return (Enum.Material :: any)[PetMesh.material(parsed.color, materials)]
		end)
		item.Material = if ok and material then material else Enum.Material.SmoothPlastic
		if item:IsA("MeshPart") then
			item.TextureID = ""
		end
		for _, child in item:GetChildren() do
			if child:IsA("SurfaceAppearance") or child:IsA("Decal") or child:IsA("Texture") then
				child:Destroy()
			end
		end
		table.insert(pieces, { part = item, motion = parsed.motion, piece = parsed.piece })
	end
	if #pieces == 0 then
		clone:Destroy()
		return nil
	end
	-- Owner 2026-12-08 (POPRAWKI1 #13, pets half in the ground): the pet stands on its lowest point (the paws), not on
	-- the ref marker, and the model's pivot is that point: with a PrimaryPart the pivot is the PrimaryPart's own, so it
	-- gets a PivotOffset down to the paws (before, the first mesh's centre was the pivot and sat on the ground).
	local bottom = math.huge
	for _, entry in pieces do
		if entry.motion ~= "orbit" then
			bottom = math.min(bottom, lowestY(entry.part.CFrame, entry.part.Size))
		end
	end
	if bottom == math.huge then
		bottom = 0
	end
	local drop = CFrame.new(0, -bottom, 0)
	for _, entry in pieces do
		entry.part.CFrame = drop * entry.part.CFrame
	end
	for piece, at in pivots do
		pivots[piece] = at - Vector3.new(0, bottom, 0)
	end
	local first = pieces[1].part
	for _, entry in pieces do
		local motion = entry.motion and PetModels.MOTION[entry.motion]
		if motion then
			entry.part:SetAttribute("Role", motion.role)
			entry.part:SetAttribute("Side", motion.side)
			entry.part:SetAttribute("Pivot", pivots[entry.piece] or entry.part.Position)
		end
	end
	local glow = if type(look) == "table" then look.glow else nil
	if type(glow) == "string" then
		local light = Instance.new("PointLight")
		light.Color = Color3.fromHex(glow)
		light.Range = 8
		light.Brightness = 1.2
		light.Parent = first
	end
	clone.PrimaryPart = first
	first.PivotOffset = first.CFrame:Inverse()
	return clone
end

-- Owner 2026-12-11 (pets remade in Blender, tools/pets): a skinned pet: one textured MeshPart on bones and the same
-- three markers. The markers give the frame and scale; the mesh keeps its texture; an invisible "PetRoot" part at the
-- pet's lowest point (the feet), front -Z, is the PrimaryPart the client moves and reads the bones from
-- (client/Anim/PetRig, Data/PetRigs by the attribute PetModel). Nil without bones, markers or a rig for `name`.
local function skinnedPet(template: Model, look: any, name: string): Model?
	local rig = PetRigs.get(name)
	if not rig then
		return nil
	end
	local boned = false
	for _, item in template:GetDescendants() do
		if item:IsA("Bone") then
			boned = true
			break
		end
	end
	local ref = petMarker(template, PetModels.MARKERS.ref)
	local up = petMarker(template, PetModels.MARKERS.up)
	local fwd = petMarker(template, PetModels.MARKERS.fwd)
	if not boned or not ref or not up or not fwd then
		return nil
	end
	local scale = 1 / math.max(1e-3, ref.Size.X)
	local yAxis = (up.Position - ref.Position).Unit
	local zAxis = -(fwd.Position - ref.Position).Unit
	local frame = CFrame.fromMatrix(ref.Position, yAxis:Cross(zAxis), yAxis, zAxis)
	local clone = template:Clone()
	LookBuild.stripScripts(clone)
	local meshes: { BasePart } = {}
	for _, item in clone:GetDescendants() do
		if item:IsA("BasePart") then
			if string.find(PetMesh.clean(item.Name), "__", 1, true) then
				item:Destroy() -- a marker
				continue
			end
			item.Anchored = true
			item.CanCollide = false
			item.CanTouch = false
			item.CanQuery = false
			-- Import 3D's own "RootPart" (a 2 x 2 x 1 box that holds the bones) and any other helper: kept for the bones,
			-- never seen and never the pet's feet or size (counted, it lifted every pet a stud off the ground)
			local helper = not item:IsA("MeshPart") or item.Transparency >= 1
			if helper then
				item.Transparency = 1
				item.CastShadow = false
				continue
			end
			if rig.transparency then
				item.Transparency = rig.transparency
			end
			table.insert(meshes, item)
		elseif item:IsA("Humanoid") or item:IsA("AnimationController") then
			item:Destroy() -- the bones are driven by hand (an importer's rig would fight them)
		end
	end
	if #meshes == 0 then
		clone:Destroy()
		return nil
	end
	local bottom, top = math.huge, -math.huge
	for _, part in meshes do
		local cf = frame:ToObjectSpace(part.CFrame)
		bottom = math.min(bottom, lowestY(cf, part.Size))
		top = math.max(top, 2 * cf.Position.Y - lowestY(cf, part.Size))
	end
	local root = Instance.new("Part")
	root.Name = "PetRoot"
	root.Size = Vector3.new(0.2, 0.2, 0.2)
	root.Transparency = 1
	root.Anchored = true
	root.CanCollide = false
	root.CanTouch = false
	root.CanQuery = false
	root.CastShadow = false
	root.CFrame = frame * CFrame.new(0, bottom, 0)
	root.Parent = clone
	clone.PrimaryPart = root
	if math.abs(scale - 1) > 1e-3 then
		clone:ScaleTo(clone:GetScale() * scale)
	end
	-- a glowing pet: a light and (a spirit) sparkles round its body
	local glow = if type(look) == "table" then look.glow else nil
	if type(glow) == "string" then
		local g = PetRigs.GLOW
		local at = Instance.new("Attachment")
		at.Name = "PetGlow"
		at.Position = Vector3.new(0, (top - bottom) * scale * g.at, 0)
		at.Parent = root
		local light = Instance.new("PointLight")
		light.Color = Color3.fromHex(glow)
		light.Range = g.range
		light.Brightness = g.brightness
		light.Shadows = false
		light.Parent = at
		if rig.sparkle then
			local e = Instance.new("ParticleEmitter")
			e.Color = ColorSequence.new(Color3.fromHex(glow))
			e.LightEmission = 1
			e.Rate = g.rate
			e.Lifetime = NumberRange.new(g.life[1], g.life[2])
			e.Speed = NumberRange.new(g.speed[1], g.speed[2])
			e.SpreadAngle = Vector2.new(180, 180)
			e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, g.size), NumberSequenceKeypoint.new(1, 0) })
			e.Transparency =
				NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.2), NumberSequenceKeypoint.new(1, 1) })
			e.Parent = at
		end
	end
	clone:SetAttribute("PetModel", name)
	return clone
end

function CosmeticLook.buildPet(id: string): Model?
	local def = Cosmetics.get(id)
	if not def or def.kind ~= "pet" then
		return nil
	end
	local model: Model? = nil
	local lift = 0.5
	local assets = game:GetService("ReplicatedStorage"):FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild("Pets")
	local template: Instance? = nil
	if folder then
		for _, name in PetMesh.candidates(id) do
			template = folder:FindFirstChild(name)
			if template then
				break
			end
		end
	end
	local skinned: Model? = nil
	if template and template:IsA("Model") then
		-- a broken import never costs the player the pet: the rigid model or the generated look stands in
		local ok, err = pcall(function()
			skinned = skinnedPet(template, def.look, template.Name)
		end)
		if not ok then
			warn(`[CosmeticLook] pet {template.Name}: {err}`)
		end
	end
	local blender = if skinned
		then nil
		elseif template and template:IsA("Model") then blenderPet(template, def.look)
		else nil
	if skinned then
		model = skinned
		lift = 0
	elseif blender then
		model = blender
		lift = 0
	elseif template and template:IsA("Model") then
		local clone = template:Clone()
		if LookBuild.stripScripts(clone) > 0 then
			warn(`[CosmeticLook] removed scripts from Assets.Pets.{id}`)
		end
		for _, item in clone:GetDescendants() do
			if item:IsA("BasePart") then
				item.Anchored = true
				item.CanCollide = false
				item.CanTouch = false
				item.CanQuery = false
			end
		end
		local cf, size = clone:GetBoundingBox()
		if not clone.PrimaryPart then
			local first = clone:FindFirstChildWhichIsA("BasePart", true)
			clone.PrimaryPart = first
		end
		local pivot = clone:GetPivot()
		lift = size.Y / 2 + (pivot.Position.Y - cf.Position.Y)
		model = clone
	end
	if not model then
		if not def.look then
			return nil
		end
		local rig = Anatomy.build(def.look, { id = id, variant = "pet", scale = Cosmetics.PET_SCALE })
		model = LookBuild.build(rig :: any, { anchored = true, name = id, shadows = false })
		lift = rig.root.size[2] / 2 + rig.hipHeight
	end
	local out = model :: Model
	out.Name = id
	out:SetAttribute("PetLift", lift)
	out:SetAttribute("Flies", def.flies == true)
	return out
end

-- Ids of everything this module draws (used to apply all equipped cosmetics at once). S132: compatibility; the dye goes
-- into the outfit's colours (applyOutfit), the game applies the class look through Util/AvatarBuild and applyEffects.
function CosmeticLook.applyAll(model: Model, equipped: { [string]: string })
	CosmeticLook.applyOutfit(model, equipped.outfit, equipped.dye)
	CosmeticLook.applyEffects(model, equipped)
end

-- S132: everything but the outfit and the dye (aura, trail, weapon effect), after the class look.
function CosmeticLook.applyEffects(model: Model, equipped: { [string]: string })
	CosmeticLook.applyAura(model, equipped.aura)
	CosmeticLook.applyTrail(model, equipped.trail)
	CosmeticLook.applyWeapon(model, equipped.weapon)
end

return CosmeticLook
