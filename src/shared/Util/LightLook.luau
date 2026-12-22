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

local LightLook = {}

-- The tag of a piece's centre part, with the attributes LightId and LightPiece (its number in the data).
LightLook.TAG = "VaelthornLightPiece"
-- The weld that holds a piece on the root (its C0 is what moves) and the one of every part under it.
LightLook.SEAT = "Seat"
-- A flaring part's size at rest (attribute).
local REST = "GlowRest"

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

-- The piece's place on the root at `t` seconds, on a character moving with `vx`, `vz` in its own frame.
function LightLook.pose(motion: LightMotion.Motion, t: number, vx: number?, vz: number?): CFrame
	local x, y, z, pitch, yaw, roll = LightMotion.at(motion, t, vx, vz)
	return CFrame.new(x, y, z) * CFrame.fromEulerAnglesYXZ(pitch, yaw, roll)
end

-- The flare of a piece's glowing parts and of the light at it (LightMotion.glow; 0 = at rest).
function LightLook.glow(centre: Instance, amount: number)
	for _, child in centre:GetChildren() do
		local rest = child:GetAttribute(REST)
		if child:IsA("BasePart") and typeof(rest) == "Vector3" then
			child.Size = rest * (1 + CosmeticLights.FLARE * amount)
		elseif child:IsA("PointLight") then
			local base = child:GetAttribute("GlowBright")
			if type(base) == "number" then
				child.Brightness = base * math.max(0, 1 + 0.5 * amount)
			end
		end
	end
end

return LightLook
