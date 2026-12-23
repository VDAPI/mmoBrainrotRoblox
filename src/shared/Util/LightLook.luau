--!strict
-- The pieces of a worn light (Data/CosmeticLights) as instances: built once here for the character in the world
-- (Util/CosmeticLook.applyLight welds them to the root, Controllers/CosmeticFxController moves them) and for the
-- wardrobe's preview (Vfx/PreviewFx, anchored). A piece = an invisible part at its centre, the visible ones under it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ClassKits = require("../Data/ClassKits")
local CosmeticLights = require("../Data/CosmeticLights")
local LightMotion = require("../Logic/LightMotion")
local LookBuild = require("./LookBuild")
local MarkerFrame = require("./MarkerFrame")
local VfxTextures = require("../Data/VfxTextures")

local LightLook = {}

-- The tag of a piece's centre part, with the attributes LightId and LightPiece (its number in the data).
LightLook.TAG = "VaelthornLightPiece"
-- The weld that holds a piece on the root (its C0 is what moves) and the one of every part under it.
LightLook.SEAT = "Seat"
-- A flaring part's size at rest and the share it grows by (attributes); a halo's numbers (LightMotion.halo).
local REST = "GlowRest"
local FLARE = "GlowFlare"
local HALO = "HaloRest"
local FLASH = "HaloFlash"
local UPRIGHT = "HaloUpright"
local FLAME = "Flame" -- the attachment of LightLook.source
-- A ribbon's transparency at its best (attribute) and how much of it shows now, in steps of TAIL_STEPS.
LightLook.TAIL_ALPHA = "TailAlpha"
local TAIL_SHOWN = "TailShown"
local TAIL_STEPS = 10

export type Built = { centre: Part, parts: { { part: BasePart, offset: CFrame } } }

local function vec(v: { number }): Vector3
	return Vector3.new(v[1], v[2], v[3])
end

local function template(name: string): Instance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild(CosmeticLights.FOLDER)
	local model = folder and folder:FindFirstChild(name)
	return if model and MarkerFrame.has(model, ClassKits.MARKERS) then model else nil
end

-- Whether the light can be drawn here: known, and every model it needs is in the place with its markers.
function LightLook.ready(id: string): boolean
	local light = CosmeticLights.get(id)
	if not light then
		return false
	end
	for _, name in CosmeticLights.models(light) do
		if not template(name) then
			return false
		end
	end
	return true
end

local function plain(part: BasePart)
	part.Anchored = false
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CastShadow = false
end

local function simple(spec: CosmeticLights.Part): (BasePart, CFrame)
	local part = Instance.new("Part")
	local size = vec(spec.size)
	if spec.shape == "cylinder" then
		part.Shape = Enum.PartType.Cylinder
	elseif spec.shape == "ball" then
		if size.X == size.Y and size.Y == size.Z then
			part.Shape = Enum.PartType.Ball
		else
			local mesh = Instance.new("SpecialMesh")
			mesh.MeshType = Enum.MeshType.Sphere
			mesh.Parent = part
		end
	end
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Size = size
	part.Color = Color3.fromHex(spec.color)
	part.Material = (Enum.Material :: any)[spec.material]
	part.Transparency = spec.alpha or 0
	if spec.glow then
		part:SetAttribute(REST, size)
		part:SetAttribute(FLARE, spec.glow)
	end
	local at, turn = spec.at or { 0, 0, 0 }, spec.turn or { 0, 0, 0 }
	return part,
		CFrame.new(vec(at)) * CFrame.fromEulerAnglesYXZ(math.rad(turn[1]), math.rad(turn[2]), math.rad(turn[3]))
end

-- The pieces of `id`, not parented and not joined yet; empty when it cannot be drawn whole (LightLook.ready).
function LightLook.build(id: string): { Built }
	local out: { Built } = {}
	local light = CosmeticLights.get(id)
	if not light or not LightLook.ready(id) then
		return out
	end
	for index, piece in light.pieces do
		local centre = Instance.new("Part")
		centre.Size = Vector3.new(0.1, 0.1, 0.1)
		centre.Transparency = 1
		plain(centre)
		centre:SetAttribute("LightId", id)
		centre:SetAttribute("LightPiece", index)
		local parts: { { part: BasePart, offset: CFrame } } = {}
		local model = if piece.model then template(piece.model) else nil
		if model then
			local frame, scale = MarkerFrame.read(model, ClassKits.MARKERS)
			for _, source in model:GetDescendants() do
				if
					not frame
					or not source:IsA("BasePart")
					or source.Transparency >= 1
					or MarkerFrame.isMarker(source.Name, ClassKits.MARKERS)
				then
					continue
				end
				local copy = source:Clone()
				LookBuild.stripScripts(copy)
				for _, child in copy:GetChildren() do
					if child:IsA("JointInstance") or child:IsA("Constraint") or child:IsA("BasePart") then
						child:Destroy() -- a nested part comes on its own
					end
				end
				copy.Size *= scale
				local localCf = frame:ToObjectSpace(source.CFrame)
				if string.find(string.lower(source.Name), "glow", 1, true) then
					copy:SetAttribute(REST, copy.Size)
					copy:SetAttribute(FLARE, CosmeticLights.FLARE)
				end
				table.insert(parts, { part = copy, offset = CFrame.new(localCf.Position * scale) * localCf.Rotation })
			end
		end
		for _, spec in (piece.parts or {}) :: { CosmeticLights.Part } do
			local part, offset = simple(spec)
			table.insert(parts, { part = part, offset = offset })
		end
		for _, entry in parts do
			plain(entry.part)
			entry.part.Parent = centre
		end
		table.insert(out, { centre = centre, parts = parts })
	end
	return out
end

-- The piece's place on the root at `t` seconds, on a character moving with `vx`, `vz` in its own frame, seen
-- from `eye` in that frame.
function LightLook.pose(motion: LightMotion.Motion, t: number, vx: number?, vz: number?, eye: Vector3?): CFrame
	local x, y, z, pitch, yaw, roll = LightMotion.at(
		motion,
		t,
		vx,
		vz,
		if eye then eye.X else nil,
		if eye then eye.Y else nil,
		if eye then eye.Z else nil
	)
	return CFrame.new(x, y, z) * CFrame.fromEulerAnglesYXZ(pitch, yaw, roll)
end

-- A halo in the world: an unlit image that always faces the camera (a viewport draws none: Vfx/PreviewFx has its own).
function LightLook.halo(centre: BasePart, spec: CosmeticLights.Halo)
	local gui = Instance.new("BillboardGui")
	gui.Name = "Halo"
	gui.Active = false
	gui.AlwaysOnTop = false
	gui.LightInfluence = 0
	gui.MaxDistance = CosmeticLights.HALO_DISTANCE
	gui.StudsOffset = Vector3.new(0, spec.up or 0, spec.toward)
	gui.Size = UDim2.fromScale(spec.size, spec.size)
	gui.Enabled = spec.alpha < 1
	gui:SetAttribute(FLASH, spec.flash)
	gui:SetAttribute(UPRIGHT, spec.upright)
	gui:SetAttribute(HALO, Vector3.new(spec.size, spec.alpha, spec.flare))
	local image = Instance.new("ImageLabel")
	image.Name = "Glow"
	image.BackgroundTransparency = 1
	image.Size = UDim2.fromScale(1, 1)
	image.Image = VfxTextures.idOf(spec.texture) or ""
	image.ImageColor3 = Color3.fromHex(spec.color)
	image.ImageTransparency = spec.alpha
	image.Parent = gui
	gui.Adornee = centre
	gui.Parent = centre
end

-- Where the piece's light and sparks sit (Data/CosmeticLights.Piece.flame): an attachment there, made once, that swings
-- with the piece; without the field the piece's centre.
function LightLook.source(centre: BasePart, flame: { number }?): BasePart | Attachment
	if not flame then
		return centre
	end
	local there = centre:FindFirstChild(FLAME)
	if there and there:IsA("Attachment") then
		return there
	end
	local made = Instance.new("Attachment")
	made.Name = FLAME
	made.Position = vec(flame)
	made.Parent = centre
	return made
end

-- Shows the share `shown` (0..1) of a ribbon (Data/CosmeticLights.Tail), in few steps: a new sequence only when it changes.
function LightLook.fadeTail(trail: Trail, shown: number)
	local step = math.round(math.clamp(shown, 0, 1) * TAIL_STEPS)
	if trail:GetAttribute(TAIL_SHOWN) == step then
		return
	end
	trail:SetAttribute(TAIL_SHOWN, step)
	local alpha = trail:GetAttribute(LightLook.TAIL_ALPHA) :: number? or 0
	trail.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(CosmeticLights.TAIL_IN, 1 - (1 - alpha) * step / TAIL_STEPS),
		NumberSequenceKeypoint.new(1, 1),
	})
end

-- The flare of a piece's glowing parts, of its halos and of the light at it or in its flame (LightMotion.glow; 0 = at
-- rest). `up` = how upright the piece stands (LightMotion.upright, whole unless given), for the halos that need it.
function LightLook.glow(centre: Instance, amount: number, up: number?)
	for _, child in centre:GetChildren() do
		local rest = child:GetAttribute(REST)
		if child:IsA("BasePart") and typeof(rest) == "Vector3" then
			child.Size = rest * (1 + (child:GetAttribute(FLARE) :: number) * amount)
		elseif child:IsA("BillboardGui") then
			local halo = child:GetAttribute(HALO)
			local image = child:FindFirstChildOfClass("ImageLabel")
			if typeof(halo) == "Vector3" and image then
				local flash = child:GetAttribute(FLASH) :: number?
				local size, alpha = LightMotion.halo(
					halo.X,
					halo.Y,
					halo.Z,
					flash,
					if child:GetAttribute(UPRIGHT) then amount * (up or 1) else amount
				)
				child.Enabled = alpha < 1
				child.Size = UDim2.fromScale(size, size)
				image.ImageTransparency = alpha
			end
		elseif child:IsA("PointLight") then
			local base = child:GetAttribute("GlowBright")
			if type(base) == "number" then
				child.Brightness = base * math.max(0, 1 + 0.5 * amount)
			end
		elseif child:IsA("Attachment") and child.Name == FLAME then
			LightLook.glow(child, amount)
		end
	end
end

return LightLook
