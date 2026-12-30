--!strict
-- Placeholder visuals of cosmetics (Data/Cosmetics), built from parts and particles. Used by the server
-- (CosmeticService, on real characters) and by the wardrobe preview (on a cloned model in a ViewportFrame).
-- Every apply* call first removes what it added before, so it can be called again at any time.
-- S132 (DESIGN-17 §9a): outfits and the dye are drawn by Util/AvatarBuild from Logic/CharacterLook.resolve (the class
-- look); applyOutfit / applyAll stay with their names and signatures as a compatibility path (an outfit over
-- the model as it is). CosmeticService and the wardrobe use AvatarBuild directly.

local Anatomy = require("../Logic/Anatomy")
local AvatarBuild = require("./AvatarBuild")
local CharacterLook = require("../Logic/CharacterLook")
local CosmeticLights = require("../Data/CosmeticLights")
local CosmeticStyles = require("../Data/CosmeticStyles")
local Cosmetics = require("../Data/Cosmetics")
local LightLook = require("./LightLook")
local LookBuild = require("./LookBuild")
local LureCape = require("../Logic/LureCape")
local PetMesh = require("../Logic/PetMesh")
local PetModels = require("../Data/PetModels")
local PetRigs = require("../Data/PetRigs")
local RibbonLook = require("./RibbonLook")
local TrailWalk = require("../Logic/TrailWalk")
local VfxTextures = require("../Data/VfxTextures")
local WeaponFx = require("../Data/WeaponFx")
local WeaponFxLook = require("./WeaponFxLook")
local WeaponWork = require("../Logic/WeaponWork")
local WorkData = require("../Data/WeaponWork")
local WornLight = require("./WornLight")

local CollectionService = game:GetService("CollectionService")

local CosmeticLook = {}

local OUTFIT_FOLDER = "VaelthornOutfit"
local AURA = "VaelthornAura"
CosmeticLook.AURA_NAME = AURA -- its emitters (client/Film/Stage)
local TRAIL = "VaelthornTrail"
local WEAPON_FX = "VaelthornWeaponFx"
local LIGHT = "VaelthornLight" -- 2026-12-22: the worn light
-- whose PointLight a named effect's is (Logic/WornLights)
local LIGHT_SLOTS: { [string]: string } = { [LIGHT] = "light", [AURA] = "aura", [WEAPON_FX] = "weapon" }
-- S122: the Cloak of Luring (applyLure); the model attribute LureCape says it is on.
local LURE_FOLDER = "VaelthornLureCape"
local LURE_ATTRIBUTE = "LureCape"

local function torso(model: Model): BasePart?
	return (model:FindFirstChild("UpperTorso") or model:FindFirstChild("Torso")) :: BasePart?
end

-- The man's name of a rigid piece in the woman's cut (Util/BodyB.womanName the other way).
local function manName(name: string): string
	return (string.gsub(name, "^([lk]b)k_", "%1_", 1))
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
		sex = def.body,
		dye = dyeId,
		robloxAvatar = false,
	})
	spec.face, spec.hair = nil, nil
	AvatarBuild.applyProcedural(model, spec, true)
end

-- The cloak's smoke: dark red wisps rising from the shoulders.
local function lureSmoke(): ParticleEmitter
	local def = VfxTextures.get("smoke")
	local e = Instance.new("ParticleEmitter")
	e.Name = "LureSmoke"
	if def and def.id ~= "" then
		e.Texture = def.id
		e.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4
		e.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
	end
	e.Color = ColorSequence.new(Color3.fromHex("#6A1A20"), Color3.fromHex("#2A1418"))
	e.LightEmission = 0
	e.LightInfluence = 1
	e.Rate = 5
	e.Lifetime = NumberRange.new(1.2, 1.9)
	e.Speed = NumberRange.new(0.3, 0.7)
	e.SpreadAngle = Vector2.new(25, 25)
	e.EmissionDirection = Enum.NormalId.Top
	e.Acceleration = Vector3.new(0, 0.8, 0)
	e.Rotation = NumberRange.new(0, 360)
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.5), NumberSequenceKeypoint.new(1, 1.3) })
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.25, 0.55),
		NumberSequenceKeypoint.new(1, 1),
	})
	e:SetAttribute("VaelthornBaseRate", e.Rate)
	CollectionService:AddTag(e, VfxTextures.TAG)
	return e
end

-- S122 (DESIGN-17 §3): the Cloak of Luring, seen by everyone. Not a cosmetic slot and nothing saved: LureService calls
-- it while the cloak is on and has time, CosmeticService again after every new look. Owner 2026-12-29 (the cape was a
-- flat board from parts): a torn dark red layered cape over the outfit where one fits (Logic/LureCape), and its smoke;
-- any other look keeps its own back and only smokes.
function CosmeticLook.applyLure(model: Model, on: boolean)
	for _, child in model:GetChildren() do
		if child.Name == LURE_FOLDER then
			child:Destroy()
		end
	end
	model:SetAttribute(LURE_ATTRIBUTE, on)
	local outfit = model:GetAttribute(AvatarBuild.OUTFIT_ATTRIBUTE) :: string?
	local cape = if on and LureCape.fits(outfit) then AvatarBuild.wearOver(model, LureCape.LAYER) else nil
	if cape then
		cape.Name = LURE_FOLDER
	end
	for _, part in model:GetDescendants() do
		local name = if part:IsA("BasePart") then part:GetAttribute(AvatarBuild.PIECE_ATTRIBUTE) else nil
		if part:IsA("BasePart") and outfit and type(name) == "string" and LureCape.covers(outfit, manName(name)) then
			part.Transparency = if cape then 1 else 0
		end
	end
	local body = torso(model)
	if not on or not body then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = LURE_FOLDER
	folder.Parent = model
	local host = piece(folder, body, Vector3.new(1.5, 0.3, 0.3), CFrame.new(0, 0.5, 0.6), Color3.new())
	if host then
		host.Name = "LureHost"
		host.Transparency = 1
		lureSmoke().Parent = host
	end
end

-- Effects (aura, trail, weapon effect) ------------------------------------------------------------------------------
-- Owner 2026-12-12 ("some are the same, every one must be distinctive"; trails "like a bar behind us, only while
-- running"; weapon effects "the weapon itself must glow a lot"): every effect is built from its own layers in
-- Data/CosmeticStyles. A layer is a ParticleEmitter on an invisible massless host part welded to the root (or on the
-- root, or on the held weapon); a trail's hosts carry the RUN_TAG (Controllers/CosmeticFxController lets them emit
-- only while the character runs); a weapon effect also lays a glowing copy over every part of the weapon
-- (CosmeticLook.glowWeapon), living by its pulse (GLOW_TAG, CosmeticLook.pulseGlow).

CosmeticLook.RUN_TAG = "VaelthornRunFx"
CosmeticLook.GLOW_TAG = "VaelthornGlow"
-- 2026-12-23: the marker part of a trail with a shape of its own (Data/CosmeticStyles `walk`), with the attribute WALK_OF
-- = the cosmetic's id: every client draws what its steps leave (Controllers/TrailController, Vfx/TrailFx).
CosmeticLook.WALK_TAG = "VaelthornTrailWalk"
CosmeticLook.WALK_OF = "TrailOf"

local GRIDS = {
	["2x2"] = Enum.ParticleFlipbookLayout.Grid2x2,
	["4x4"] = Enum.ParticleFlipbookLayout.Grid4x4,
	["8x8"] = Enum.ParticleFlipbookLayout.Grid8x8,
}
local MODES = {
	loop = Enum.ParticleFlipbookMode.Loop,
	oneShot = Enum.ParticleFlipbookMode.OneShot,
	pingPong = Enum.ParticleFlipbookMode.PingPong,
	random = Enum.ParticleFlipbookMode.Random,
}
local DIRECTIONS = {
	up = Enum.NormalId.Top,
	down = Enum.NormalId.Bottom,
	back = Enum.NormalId.Back,
	right = Enum.NormalId.Right,
}

-- The texture `key` on an emitter (its uploaded stand-in while it has no id), with its flipbook. True when the picture
-- brings its own colours.
local function setTexture(e: ParticleEmitter, key: string): boolean
	local entry = VfxTextures.get(key)
	if entry and entry.id == "" and entry.stand then
		entry = VfxTextures.get(entry.stand)
	end
	if not entry or entry.id == "" then
		return false
	end
	e.Texture = entry.id
	local grid = entry.grid
	if grid and GRIDS[grid] then
		e.FlipbookLayout = GRIDS[grid]
		e.FlipbookMode = MODES[entry.mode or "loop"] or Enum.ParticleFlipbookMode.Loop
		e.FlipbookFramerate = NumberRange.new(18, 24)
	end
	return entry.painted == true
end

local function colorOf(which: number, c1: Color3, c2: Color3): ColorSequence
	if which == 1 then
		return ColorSequence.new(c1)
	elseif which == 2 then
		return ColorSequence.new(c2)
	end
	return ColorSequence.new(c1, c2)
end

-- A layer's emitter (not parented).
local function layerEmitter(l: CosmeticStyles.Layer, c1: Color3, c2: Color3, name: string): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Name = name
	e.Color = if l.tone then ColorSequence.new(Color3.fromHex(l.tone)) else colorOf(l.color, c1, c2)
	e.LightEmission = l.light
	e.LightInfluence = l.influence or 1 - l.light
	e.Rate = l.rate
	e.Lifetime = NumberRange.new(l.life[1], l.life[2])
	e.Speed = NumberRange.new(if l.even then l.speed else l.speed * 0.5, l.speed)
	e.SpreadAngle = Vector2.new(l.spread, l.spread)
	e.EmissionDirection = DIRECTIONS[l.dir] or Enum.NormalId.Top
	local vary = l.vary or 0
	e.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, l.size[1], vary),
		NumberSequenceKeypoint.new(1, l.size[2], vary),
	})
	if l.flat then
		e.Orientation = Enum.ParticleOrientation.VelocityPerpendicular
		local fade = {
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.15, l.alpha[1]),
			NumberSequenceKeypoint.new(1, l.alpha[2]),
		}
		if l.hold then
			table.insert(fade, 3, NumberSequenceKeypoint.new(l.hold, l.alpha[1]))
		end
		e.Transparency = NumberSequence.new(fade)
	else
		local fade = {
			NumberSequenceKeypoint.new(0, math.min(1, l.alpha[1] + 0.4)),
			NumberSequenceKeypoint.new(0.12, l.alpha[1]),
			NumberSequenceKeypoint.new(1, l.alpha[2]),
		}
		if l.hold then
			table.insert(fade, 3, NumberSequenceKeypoint.new(l.hold, l.alpha[1]))
		end
		e.Transparency = NumberSequence.new(fade)
	end
	e.Acceleration = Vector3.new(0, l.rise, 0)
	e.Drag = l.drag or 0
	e.LockedToPart = l.locked == true
	e.Rotation = if l.tilt then NumberRange.new(-l.tilt, l.tilt) else NumberRange.new(0, 360)
	if l.spin then
		e.RotSpeed = NumberRange.new(-l.spin, l.spin)
	end
	if l.squash then
		e.Squash = NumberSequence.new(l.squash)
	end
	local painted = setTexture(e, l.texture)
	if painted then
		e.Color = ColorSequence.new(c2) -- the picture's folds flash by themselves
	elseif l.turns then
		local flashes = {}
		for _, moment in CosmeticStyles.glints(l.turns) do
			local share = moment[2] * CosmeticStyles.PLAIN_FLASH
			table.insert(flashes, ColorSequenceKeypoint.new(moment[1], c1:Lerp(c2, share)))
		end
		e.Color = ColorSequence.new(flashes)
	end
	e:SetAttribute("VaelthornBaseRate", l.rate)
	CollectionService:AddTag(e, VfxTextures.TAG)
	if l.keep then
		e:SetAttribute("OwnRate", true) -- Controllers/SettingsController leaves it alone
	end
	return e
end

-- The emitter of a layer for the pieces a client draws itself (Vfx/TrailFx), not parented.
function CosmeticLook.emitterOf(l: CosmeticStyles.Layer, c1: Color3, c2: Color3, name: string): ParticleEmitter
	local e = layerEmitter(l, c1, c2, name)
	CollectionService:RemoveTag(e, VfxTextures.TAG) -- its bursts go out by hand: Vfx/TrailFx hides them itself
	return e
end

local function uploaded(key: string): boolean
	local entry = VfxTextures.get(key)
	return entry ~= nil and entry.id ~= ""
end

-- The shape of the trail `id`, once its textures are in the game; nil for a trail of plain layers.
function CosmeticLook.walkOf(id: string): TrailWalk.Walk?
	local style = CosmeticStyles.list[id]
	return if style then CosmeticStyles.walkOf(style, uploaded) else nil
end

-- An invisible massless part welded to `root` at `offset`, `size` big.
local function host(root: BasePart, name: string, size: Vector3, offset: CFrame): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.Transparency = 1
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CastShadow = false
	weld(part, root, offset)
	part.Parent = root.Parent
	return part
end

-- Where a layer is born (Data/CosmeticStyles `at`): its host part, made for it on `root` (or the weapon), with the
-- emitter's shape set.
local function placeLayer(
	e: ParticleEmitter,
	l: CosmeticStyles.Layer,
	root: BasePart,
	name: string,
	feet: number
): BasePart
	local S = CosmeticStyles
	local at = l.at
	local shift = if l.shift then CFrame.new(l.shift[1], l.shift[2], l.shift[3]) else CFrame.identity
	if at == "core" then
		return root
	elseif at == "shell" then
		local ring = l.ring or 1.6
		local span = l.span or { -2.8, 2.2 }
		local part = host(
			root,
			name,
			Vector3.new(ring * 2, span[2] - span[1], (l.deep or ring) * 2),
			CFrame.new(0, (span[1] + span[2]) / 2, 0) * shift
		)
		e.Shape = Enum.ParticleEmitterShape.Cylinder
		e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface
		e.ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward
		return part
	elseif at == "back" then
		return host(root, name, Vector3.new(0.2, 0.2, 0.2), CFrame.new(S.BACK[1], S.BACK[2], S.BACK[3]) * shift)
	elseif at == "above" then
		local ring = l.ring or 1.6
		return host(root, name, Vector3.new(ring * 2, 0.4, ring * 2), CFrame.new(0, S.ABOVE, 0))
	elseif at == "heels" then
		return host(root, name, Vector3.new(1.2, 0.2, 0.8), CFrame.new(0, feet + 0.2, 0.3))
	end
	-- head / feet: on (or inside) a circle, or at one point without a ring
	local y = if at == "head" then S.HEAD else feet
	local ring = l.ring
	if not ring then
		return host(root, name, Vector3.new(0.4, 0.1, 0.4), CFrame.new(0, y, 0) * shift)
	end
	local part = host(root, name, Vector3.new(ring * 2, 0.1, ring * 2), CFrame.new(0, y, 0) * shift)
	e.Shape = Enum.ParticleEmitterShape.Disc
	e.ShapeStyle = if l.edge then Enum.ParticleEmitterShapeStyle.Surface else Enum.ParticleEmitterShapeStyle.Volume
	e.ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward
	return part
end

local function colorsOf(def: any): (Color3, Color3)
	local c1 = Color3.fromHex(def.color)
	return c1, Color3.fromHex(def.color2 or def.color)
end

local function addLight(
	parent: Instance,
	style: CosmeticStyles.Style,
	c1: Color3,
	c2: Color3,
	name: string
): PointLight?
	local spec = style.light
	if not spec then
		return nil
	end
	local light = Instance.new("PointLight")
	light.Name = name
	light.Color = if spec.color == 2 then c2 else c1
	light.Brightness = spec.brightness
	light.Range = spec.range
	light.Shadows = false
	WornLight.mark(light, LIGHT_SLOTS[name] or "other")
	light.Parent = parent
	return light
end

-- The layers of `style` on a character's root, in the colours c1 / c2, every instance named `name`.
local function buildStyle(model: Model, style: CosmeticStyles.Style, c1: Color3, c2: Color3, name: string): ()
	local root = model:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return
	end
	-- 2026-12-27: over this body's own ground (a slim one stands 0.22 lower than a blocky one)
	local feet = RibbonLook.ground(root, model:FindFirstChildOfClass("Humanoid")) + CosmeticStyles.OVER_GROUND
	local walk = CosmeticStyles.walkOf(style, uploaded)
	local layers: { CosmeticStyles.Layer } = if walk then walk.layers else style.layers
	for _, l in layers do
		local e = layerEmitter(l, c1, c2, name)
		if name == AURA then
			e:SetAttribute("LeastRate", CosmeticStyles.LEAST) -- Controllers/SettingsController
		end
		local part = placeLayer(e, l, root, name, feet)
		if style.run then
			-- 2026-12-12: a trail shows only while running (Controllers/CosmeticFxController switches it on)
			e.Enabled = false
			if part ~= root then
				CollectionService:AddTag(part, CosmeticLook.RUN_TAG)
			end
		end
		e.Parent = part
	end
	local lamp = style.light
	local at = if lamp and lamp.feet then host(root, name, Vector3.one * 0.2, CFrame.new(0, feet + 0.5, 0)) else root
	addLight(at, style, c1, c2, name)
end

-- The layers of a style on a character (aura and trail: on its root).
local function buildLayers(model: Model, def: any, kind: string, name: string): ()
	local style = CosmeticStyles.get(def.id, kind)
	if not style then
		return
	end
	local c1, c2 = colorsOf(def)
	buildStyle(model, style, c1, c2, name)
end

-- alchemia: kociol (2026-12-15): a Strange Potion's layers (Data/Experiments look.style) on a character, added under
-- `name` next to what is there (CosmeticLook.clearNamed removes them).
function CosmeticLook.addStyle(model: Model, style: CosmeticStyles.Style, color: string, color2: string, name: string)
	buildStyle(model, style, Color3.fromHex(color), Color3.fromHex(color2), name)
end

-- Removes every descendant of `model` named `name`.
function CosmeticLook.clearNamed(model: Model, name: string)
	clear(model, name)
end

function CosmeticLook.applyAura(model: Model, id: string?)
	clear(model, AURA)
	local def = id and Cosmetics.get(id)
	if not def or def.kind ~= "aura" then
		return
	end
	buildLayers(model, def, "aura", AURA)
	local root = model:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		local c1, c2 = colorsOf(def)
		RibbonLook.build(root, model:FindFirstChildOfClass("Humanoid"), def.id, c1, c2, AURA)
	end
end

-- Whether `def` may be shown for sale here: not hidden (Data/Cosmetics) and, for a worn light, its models are in the
-- place. The server asks before a purchase, the wardrobe before listing it.
function CosmeticLook.offered(def: Cosmetics.Def): boolean
	return def.hidden ~= true and (def.kind ~= "light" or LightLook.ready(def.id))
end

-- The ribbon behind a piece: FaceCamera, so its two ends only give the width.
local function addTail(centre: BasePart, tail: CosmeticLights.Tail)
	local ends: { Attachment } = {}
	for i, side in { 1, -1 } do
		local a = Instance.new("Attachment")
		a.Name = "Tail"
		a.Position = Vector3.new(0, (tail.up or 0) + side * tail.width / 2, 0)
		a.Parent = centre
		ends[i] = a
	end
	local trail = Instance.new("Trail")
	trail.Name = "Tail"
	trail.Attachment0, trail.Attachment1 = ends[1], ends[2]
	trail.FaceCamera = true
	trail.Lifetime = tail.life
	trail.MaxLength = tail.most
	trail.MinLength = 0.05
	trail.LightEmission = CosmeticLights.TAIL_EMISSION
	trail.LightInfluence = 0
	trail.Color = ColorSequence.new(Color3.fromHex(tail.color))
	local fade = CosmeticLights.TAIL_IN
	trail:SetAttribute(LightLook.TAIL_ALPHA, tail.alpha)
	LightLook.fadeTail(trail, 1)
	trail.WidthScale = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.3),
		NumberSequenceKeypoint.new(fade, 1),
		NumberSequenceKeypoint.new(1, tail.taper),
	})
	trail.Texture = VfxTextures.idOf(tail.texture) or ""
	CollectionService:AddTag(trail, VfxTextures.TAG)
	trail.Parent = centre
end

-- 2026-12-22: the worn light (Data/CosmeticLights), next to the aura: its pieces welded to the root, where every client
-- moves them (Controllers/CosmeticFxController), its layers and its one PointLight. A light whose model is not in the
-- place draws nothing.
function CosmeticLook.applyLight(model: Model, id: string?)
	clear(model, LIGHT)
	local def = id and Cosmetics.get(id)
	local light = if def and def.kind == "light" then CosmeticLights.get(def.id) else nil
	local root = model:FindFirstChild("HumanoidRootPart")
	if not def or not light or not root or not root:IsA("BasePart") then
		return
	end
	local function hold(name: string, to: BasePart, part: BasePart, offset: CFrame)
		part.CFrame = to.CFrame * offset
		local w = Instance.new("Weld")
		w.Name = name
		w.Part0, w.Part1 = to, part
		w.C0 = offset
		w.Parent = part
	end
	local built = LightLook.build(def.id)
	if #built == 0 then
		return
	end
	for i, piece in built do
		local spec = light.pieces[i]
		hold(LightLook.SEAT, root, piece.centre, LightLook.pose(spec.motion, 0))
		for _, entry in piece.parts do
			hold("Hold", piece.centre, entry.part, entry.offset)
		end
		for _, halo in (spec.halos or {}) :: { CosmeticLights.Halo } do
			LightLook.halo(piece.centre, halo)
		end
		for _, tail in (spec.tails or {}) :: { CosmeticLights.Tail } do
			addTail(piece.centre, tail)
		end
		piece.centre.Name = LIGHT
		piece.centre.Parent = model
		CollectionService:AddTag(piece.centre, LightLook.TAG)
	end
	local c1, c2 = colorsOf(def)
	-- the piece `on` and the place in it where its light burns
	local function source(on: number?): (BasePart, Instance)
		local at = if on then built[on] else nil
		if not on or not at then
			return root, root
		end
		return at.centre, LightLook.source(at.centre, light.pieces[on].flame)
	end
	local layerPart, layerFlame = source(light.layersOn)
	for _, l in (light.layers or {}) :: { CosmeticStyles.Layer } do
		local e = layerEmitter(l, c1, c2, LIGHT)
		local part = placeLayer(e, l, layerPart, LIGHT, CosmeticStyles.FEET)
		e.Parent = if part == layerPart then layerFlame else part
	end
	local spec = light.light
	if spec then
		local _, flame = source(spec.on)
		local shine = { brightness = spec.brightness, range = spec.range, color = spec.color }
		local lamp = addLight(flame, { layers = {}, light = shine }, c1, c2, LIGHT)
		if lamp then
			lamp:SetAttribute("GlowBright", lamp.Brightness)
		end
	end
end

function CosmeticLook.applyTrail(model: Model, id: string?)
	clear(model, TRAIL)
	local def = id and Cosmetics.get(id)
	if not def or def.kind ~= "trail" then
		return
	end
	buildLayers(model, def, "trail", TRAIL)
	local root = model:FindFirstChild("HumanoidRootPart")
	if CosmeticLook.walkOf(def.id) and root and root:IsA("BasePart") then
		local marker = host(root, TRAIL, Vector3.one * 0.2, CFrame.identity)
		marker:SetAttribute(CosmeticLook.WALK_OF, def.id)
		CollectionService:AddTag(marker, CosmeticLook.WALK_TAG)
	end
end

-- The parts of a held weapon (its main part and the pieces under it), never the effect's own nor its ornament.
local function weaponParts(weapon: BasePart): { BasePart }
	local out = { weapon }
	for _, item in weapon:GetDescendants() do
		if item:IsA("BasePart") and item.Name ~= WEAPON_FX and WeaponWork.counts(item.Name) then
			table.insert(out, item)
		end
	end
	return out
end

-- A bare copy of a weapon's part: its shape only.
local function plainCopy(source: BasePart): BasePart
	local copy = source:Clone()
	for _, child in copy:GetChildren() do
		if not child:IsA("SpecialMesh") then
			child:Destroy()
		end
	end
	copy.Name = WEAPON_FX
	copy.Anchored = false
	copy.CanCollide = false
	copy.CanQuery = false
	copy.CanTouch = false
	copy.Massless = true
	copy.CastShadow = false
	if copy:IsA("MeshPart") then
		copy.TextureID = ""
	end
	local mesh = copy:FindFirstChildOfClass("SpecialMesh")
	if mesh then
		mesh.TextureId = ""
	end
	return copy
end

-- Where a glowing copy stands: on its part, moved along it when it is shorter (glowWeapon `tucked`).
function CosmeticLook.copyAt(copy: BasePart, source: BasePart): CFrame
	local shift = copy:GetAttribute("GlowShift")
	return if typeof(shift) == "Vector3" then source.CFrame * CFrame.new(shift) else source.CFrame
end

local function weldCopy(copy: BasePart, source: BasePart)
	copy.CFrame = CosmeticLook.copyAt(copy, source)
	local w = Instance.new("WeldConstraint")
	w.Part0 = source
	w.Part1 = copy
	w.Parent = copy
	copy.Parent = source
end

-- 2026-12-12 (owner: "the weapon itself must glow a lot"): a copy of every part of `weapon` in the effect's glow
-- (Data/CosmeticStyles Glow: material, colour, transparency, a little bigger), welded over it. The copies are named
-- like the effect and parented to their part; with a pulse they carry GLOW_TAG and the attributes pulseGlow reads.
-- With an `edge` a second one shows its rim (Data/WeaponFx.EDGE). Returns {copy, its part} pairs (the wardrobe's preview places them itself: a viewport solves no welds).
-- `kind` = what an off-hand is (Logic/WeaponWork.offhand): a thinner glow, on a shield and a book its rim only, and no edge;
-- `soft` = a ForceField in place of Neon.
function CosmeticLook.glowWeapon(weapon: BasePart, def: any, kind: string?, soft: boolean?): { { BasePart } }
	local out = {}
	local style = WeaponFxLook.styleOf(def.id)
	local glow = style and style.glow
	if not glow then
		return out
	end
	local c1, c2 = colorsOf(def)
	local hold = if kind ~= "orb" then WeaponFxLook.hold(weapon) else nil
	local O = WorkData.OFFHAND
	local veil = if kind
		then (if style and style.marks then O.marked else O.veil)[kind] or 1
		elseif hold then WeaponWork.veil(hold.seat, glow.haft, glow.bare)
		else 1
	local alpha, dim = 1 - (1 - glow.alpha) * veil, 1 - (1 - glow.dim) * veil
	-- the same margin on every side: a long weapon does not outgrow its tip, a thin one is still covered
	local function grown(source: BasePart): Vector3
		local size = source.Size
		local R = WorkData.OFFHAND.rim
		local thin = if kind and hold then R.thin[kind] else nil
		if hold and thin then
			-- (a book is thinnest from cover to cover, a relic is a book held the other way)
			local frame = weapon.CFrame * hold.frame
			local through = if kind == "book" and hold.seat.deep < hold.seat.wide then frame.ZVector else frame.XVector
			local face = source.CFrame:VectorToObjectSpace(through):Abs()
			local out = Vector3.one + Vector3.new(2 * R.out / size.X, 2 * R.out / size.Y, 2 * R.out / size.Z)
			return out * (Vector3.one - face) + face * thin
		end
		return Vector3.new(
			WeaponWork.cover(size.X, glow.grow),
			WeaponWork.cover(size.Y, glow.grow),
			WeaponWork.cover(size.Z, glow.grow)
		)
	end
	local tone = if glow.blade and hold and hold.seat.form == "blade" then glow.blade else glow.tone
	if tone then
		c1 = Color3.fromHex(tone)
	end
	local color = if glow.color == 2 then c2 else c1
	local material = if soft and glow.material == "Neon"
		then Enum.Material.ForceField
		else (Enum.Material :: any)[glow.material] or Enum.Material.Neon
	-- the glow of a spear ends before its butt: the copy is that much shorter and nearer to the tip
	local tuck = if hold and not kind then WeaponWork.butt(hold.seat) else 0
	local function tucked(copy: BasePart, source: BasePart)
		if hold and tuck > 0 and source == weapon and not copy:FindFirstChildOfClass("SpecialMesh") then
			local up = hold.frame.YVector
			local long = up:Abs()
			copy.Size -= long * long * tuck
			copy:SetAttribute("GlowShift", up * (tuck / 2))
		end
	end
	local function edged(source: BasePart)
		if not hold or not glow.edge or kind then
			return
		end
		local copy = plainCopy(source)
		copy.Material = Enum.Material.Neon
		copy.Color = Color3.fromHex(glow.edge)
		copy.Transparency = 0 -- opaque: it never fights with the glow's copy over it
		-- the weapon's axes in the part's own space
		local frame = weapon.CFrame * hold.frame
		local wide = source.CFrame:VectorToObjectSpace(frame.XVector):Abs()
		local long = source.CFrame:VectorToObjectSpace(frame.YVector):Abs()
		local deep = source.CFrame:VectorToObjectSpace(frame.ZVector):Abs()
		local E = WeaponFx.EDGE
		local more = wide * wide * (1 + math.min(E.most, E.out / math.max(0.05, wide:Dot(source.Size))))
			+ long * long * (1 + E.tip / math.max(0.05, long:Dot(source.Size)))
			+ deep * deep * E.thin
		local mesh = copy:FindFirstChildOfClass("SpecialMesh")
		if mesh then
			mesh.Scale *= more
		else
			copy.Size = source.Size * more
		end
		tucked(copy, source)
		weldCopy(copy, source)
		table.insert(out, { copy, source })
	end
	for _, source in weaponParts(weapon) do
		if source.Transparency >= 1 then
			continue
		end
		edged(source)
		local copy = plainCopy(source)
		copy.Material = material
		copy.Color = color
		copy.Transparency = alpha
		local mesh = copy:FindFirstChildOfClass("SpecialMesh")
		if mesh then
			mesh.Scale *= grown(source)
		else
			copy.Size = source.Size * grown(source)
		end
		tucked(copy, source)
		weldCopy(copy, source)
		if glow.pulse ~= "steady" then
			copy:SetAttribute("GlowPulse", glow.pulse)
			copy:SetAttribute("GlowAlpha", alpha)
			copy:SetAttribute("GlowDim", dim)
			copy:SetAttribute("GlowColor", c1)
			copy:SetAttribute("GlowColor2", c2)
			CollectionService:AddTag(copy, CosmeticLook.GLOW_TAG)
		end
		table.insert(out, { copy, source })
	end
	return out
end

-- A glowing copy (or the weapon's light) at `t` seconds of its pulse (Data/CosmeticStyles.pulse).
function CosmeticLook.pulseGlow(item: Instance, t: number)
	local kind = item:GetAttribute("GlowPulse")
	if type(kind) ~= "string" then
		return
	end
	local f, mix = CosmeticStyles.pulse(kind, t)
	local c1 = item:GetAttribute("GlowColor")
	local c2 = item:GetAttribute("GlowColor2")
	local shifted = if typeof(c1) == "Color3" and typeof(c2) == "Color3" and mix > 0 then c1:Lerp(c2, mix) else nil
	if item:IsA("BasePart") then
		local alpha = item:GetAttribute("GlowAlpha")
		local dim = item:GetAttribute("GlowDim")
		if type(alpha) == "number" and type(dim) == "number" then
			item.Transparency = dim + (alpha - dim) * f
		end
		if shifted then
			item.Color = shifted
		end
	elseif item:IsA("PointLight") then
		local base = item:GetAttribute("GlowBright")
		if type(base) == "number" then
			item.Brightness = base * (0.4 + 0.6 * f)
		end
		if shifted then
			item.Color = shifted
		end
	end
end

-- The layers of a weapon effect on the working part of `weapon` (Logic/WeaponWork.places): each place has an invisible
-- part of its own there, and `share` of the particles of a layer are divided between those it is born on. Returns the
-- first place's part.
local function dressWork(
	weapon: BasePart,
	hold: WeaponFxLook.Hold,
	layers: { CosmeticStyles.Layer },
	c1: Color3,
	c2: Color3,
	share: number
): BasePart
	local places = WeaponWork.places(hold.seat)
	local _, rate = WeaponWork.motes(hold.seat)
	local parts: { [number]: BasePart } = {}
	local first: BasePart? = nil
	local function partAt(i: number): BasePart
		local known = parts[i]
		if known then
			return known
		end
		local place = places[i]
		local part = Instance.new("Part")
		part.Name = WEAPON_FX
		part.Size = Vector3.new(place.size[1], place.size[2], place.size[3])
		part.Transparency = 1
		part.CanCollide = false
		part.CanQuery = false
		part.CanTouch = false
		part.Massless = true
		part.CastShadow = false
		local at = WeaponFxLook.placed(hold, place)
		part.CFrame = weapon.CFrame * at
		local w = Instance.new("Weld")
		w.Part0, w.Part1, w.C0 = weapon, part, at
		w.Parent = part
		part.Parent = weapon
		parts[i] = part
		first = first or part
		return part
	end
	for _, l in layers do
		local own = WeaponWork.fitted(hold.seat, l) :: any
		local on = WeaponWork.placesOf(places, l)
		own.rate = l.rate * share * (if l.keep then 1 else rate) / math.max(1, #on)
		for _, i in on do
			local part = partAt(i)
			local e = layerEmitter(own, c1, c2, WEAPON_FX)
			if places[i].shape == "rim" then
				e.Shape = Enum.ParticleEmitterShape.Disc
				e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface
			elseif places[i].shape == "ball" then
				e.Shape = Enum.ParticleEmitterShape.Sphere
				e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface
			end
			e.Parent = part
		end
	end
	return first or partAt(1)
end

-- The marks of an effect on the edge of an off-hand (Data/CosmeticStyles `marks`, Logic/WeaponWork.spots).
local function markOffhand(
	item: BasePart,
	hold: WeaponFxLook.Hold,
	marks: { CosmeticStyles.Layer },
	count: number?,
	c1: Color3,
	c2: Color3
)
	for _, spot in WeaponWork.spots(hold.seat, count) do
		local a = Instance.new("Attachment")
		a.Name = WEAPON_FX
		a.Position = hold.frame * Vector3.new(spot.at[1], spot.at[2], spot.at[3])
		a.Parent = item
		for _, l in marks do
			local own = table.clone(l) :: any
			own.rate = l.rate * spot.beat
			layerEmitter(own, c1, c2, WEAPON_FX).Parent = a
		end
	end
end

-- The weapon effect on the held weapon, fitted to its working part (2026-12-25, Logic/WeaponWork). An off-hand other than a
-- quiver joins in with a glow and its share of the same particles.
function CosmeticLook.applyWeapon(model: Model, id: string?)
	clear(model, WEAPON_FX)
	local def = id and Cosmetics.get(id)
	local weapon = model:FindFirstChild("VaelthornWeapon", true) :: BasePart?
	if not def or def.kind ~= "weapon" or not weapon or not weapon:IsA("BasePart") then
		return
	end
	local style = WeaponFxLook.styleOf(def.id)
	local hold = WeaponFxLook.hold(weapon)
	if not style or not hold then
		return
	end
	local c1, c2 = colorsOf(def)
	-- the layers born at the heart of a signature and the ones all over the working part
	local heart = WeaponFxLook.heart(def.id, hold)
	local signed: { CosmeticStyles.Layer }, spread: { CosmeticStyles.Layer } = {}, {}
	for _, l in style.layers do
		table.insert(if l.sign and heart then signed else spread, l)
	end

	CosmeticLook.glowWeapon(weapon, def)
	-- 2026-12-23: the solid signature (Data/WeaponFx), and the layers born at its heart
	WeaponFxLook.attach(weapon, def.id, WEAPON_FX)

	local share = 1
	local second = model:FindFirstChild("VaelthornOffhand")
	if second and second:IsA("BasePart") then
		local kind = WeaponWork.offhand(tostring(second:GetAttribute("WeaponType")))
		local held = if kind then WeaponFxLook.hold(second) else nil
		if kind and held then
			share -= WorkData.OFFHAND.share
			-- (a signature that takes all the glowing parts of the budget leaves the off-hand a shimmer)
			local neon = #weaponParts(second)
			for _, item in weapon:GetDescendants() do
				neon += if item:IsA("BasePart") and item.Material == Enum.Material.Neon then 1 else 0
			end
			CosmeticLook.glowWeapon(second, def, kind, neon > WeaponFx.MAX_NEON)
			if style.marks then
				markOffhand(second, held, style.marks, style.spots, c1, c2)
			else
				dressWork(second, held, spread, c1, c2, WorkData.OFFHAND.share)
			end
		end
	end

	local work = dressWork(weapon, hold, spread, c1, c2, share)
	if heart and #signed > 0 then
		local made = Instance.new("Attachment")
		made.Name = WEAPON_FX
		made.CFrame = CFrame.new(heart) * hold.frame.Rotation
		made.Parent = weapon
		for _, l in signed do
			layerEmitter(WeaponWork.fitted(hold.seat, l), c1, c2, WEAPON_FX).Parent = made
		end
	end
	local light = addLight(work, style, c1, c2, WEAPON_FX)
	local glow = style.glow
	if light and glow and glow.pulse ~= "steady" then
		light:SetAttribute("GlowPulse", glow.pulse)
		light:SetAttribute("GlowBright", light.Brightness)
		light:SetAttribute("GlowColor", c1)
		light:SetAttribute("GlowColor2", c2)
		CollectionService:AddTag(light, CosmeticLook.GLOW_TAG)
	end
	-- 2026-12-12: a swing leaves curved ribbons (Controllers/CosmeticFxController): a signature's own, or one of the weapon
	if not WeaponFxLook.ready(def.id) then
		WeaponFxLook.markRibbon(weapon, def.id, WEAPON_FX)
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
		WornLight.mark(light, "pet")
		light.Parent = first
	end
	clone.PrimaryPart = first
	first.PivotOffset = first.CFrame:Inverse()
	return clone
end

-- Owner 2026-12-11 (pets remade in Blender, tools/pets): a skinned pet: one textured MeshPart on bones and the same
-- three markers. The markers give the frame and scale; the mesh keeps its texture; an invisible "PetRoot" part at the
-- pet's lowest point (the feet), front -Z, is the PrimaryPart the client moves and reads the bones from
-- (client/Anim/PetRig, Data/PetRigs by the attribute PetModel). D1 (2026-12-22): it stands `scale` of its rig times
-- the model's size (attribute PetScale); PetSize and PetMiddle are its box at rest in the root's space (studs), for the
-- previews' camera and the room it keeps from its owner. Nil without bones, markers or a rig for `name`.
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
	local scale = rig.scale / math.max(1e-3, ref.Size.X)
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
	local low, high = Vector3.one * math.huge, -Vector3.one * math.huge
	for _, part in meshes do
		local cf = frame:ToObjectSpace(part.CFrame)
		local s = part.Size / 2
		local x, y, z = cf.XVector * s.X, cf.YVector * s.Y, cf.ZVector * s.Z
		local half = Vector3.new(
			math.abs(x.X) + math.abs(y.X) + math.abs(z.X),
			math.abs(x.Y) + math.abs(y.Y) + math.abs(z.Y),
			math.abs(x.Z) + math.abs(y.Z) + math.abs(z.Z)
		)
		low, high = low:Min(cf.Position - half), high:Max(cf.Position + half)
	end
	local bottom, top = low.Y, high.Y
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
		local spot = rig.glowAt
		at.Position = if spot
			then Vector3.new(spot[1], spot[2], spot[3]) * rig.scale
			else Vector3.new(0, (top - bottom) * scale * g.at, 0)
		at.Parent = root
		local light = Instance.new("PointLight")
		light.Color = Color3.fromHex(glow)
		light.Range = rig.glowRange or g.range
		light.Brightness = g.brightness
		light.Shadows = false
		WornLight.mark(light, "pet")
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
	-- a puff of breath: one emitter, silent until client/Vfx/PetBreath puts it at the pet's nose and bursts it
	local breath = rig.breath
	if breath then
		local at = Instance.new("Attachment")
		at.Name = "PetBreath"
		at.Parent = root
		local e = Instance.new("ParticleEmitter")
		e.Name = "Puff"
		e.Enabled = false
		e.Rate = 0
		e.Color = ColorSequence.new(Color3.fromHex(breath.color))
		e.LightEmission = 0
		e.LightInfluence = 1
		e.Lifetime = NumberRange.new(breath.life[1], breath.life[2])
		e.Speed = NumberRange.new(breath.speed[1], breath.speed[2])
		e.SpreadAngle = Vector2.new(14, 14)
		e.EmissionDirection = Enum.NormalId.Front
		e.Acceleration = Vector3.new(0, breath.rise, 0)
		e.Drag = 1
		e.Rotation = NumberRange.new(0, 360)
		e.Size = NumberSequence.new(breath.size[1], breath.size[2])
		e.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.12, breath.alpha),
			NumberSequenceKeypoint.new(1, 1),
		})
		setTexture(e, breath.texture)
		e.Parent = at
	end
	clone:SetAttribute("PetModel", name)
	clone:SetAttribute("PetScale", rig.scale)
	clone:SetAttribute("PetRoom", rig.room or rig.scale)
	clone:SetAttribute("PetSize", (high - low) * scale)
	clone:SetAttribute("PetMiddle", ((low + high) / 2 - Vector3.new(0, bottom, 0)) * scale)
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

-- S132: everything but the outfit and the dye (aura, worn light, trail, weapon effect), after the class look.
function CosmeticLook.applyEffects(model: Model, equipped: { [string]: string })
	CosmeticLook.applyAura(model, equipped.aura)
	CosmeticLook.applyLight(model, equipped.light)
	CosmeticLook.applyTrail(model, equipped.trail)
	CosmeticLook.applyWeapon(model, equipped.weapon)
end

return CosmeticLook
