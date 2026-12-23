--!strict
-- The signature of a weapon effect (Data/WeaponFx) as instances on a held weapon: built here for the character in the world
-- (Util/CosmeticLook.applyWeapon welds the pieces, Controllers/CosmeticFxController moves them) and for the wardrobe's
-- preview (Vfx/PreviewFx, anchored). A piece = an invisible part at its root with the visible meshes under it. While a
-- model is not in ReplicatedStorage.Assets.CosmeticWeapons the effect keeps the look it had (CosmeticStyles.before).

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ClassKits = require("../Data/ClassKits")
local CosmeticStyles = require("../Data/CosmeticStyles")
local LookBuild = require("./LookBuild")
local MarkerFrame = require("./MarkerFrame")
local WeaponFx = require("../Data/WeaponFx")
local WeaponFxMotion = require("../Logic/WeaponFxMotion")
local WeaponLooks = require("../Data/WeaponLooks")
local WeaponMount = require("../Logic/WeaponMount")

local WeaponFxLook = {}

-- The tag of a piece's root part, with the attributes FxId and FxPiece (its number); its weld is named SEAT.
WeaponFxLook.TAG = "VaelthornWeaponSign"
WeaponFxLook.SEAT = "Seat"

-- Where a held weapon has its palm, its tip and its axes: `frame` = the weapon's frame (Data/WeaponFx) in the space of its
-- main part.
export type Hold = { frame: CFrame, long: number, seat: WeaponFx.Seat }
export type Piece = {
	root: Part,
	parts: { { part: BasePart, offset: CFrame, size: Vector3 } }, -- at the model's own size
	size: number, -- the size shown now
}

local function template(name: string): Instance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild(WeaponFx.FOLDER)
	local model = folder and folder:FindFirstChild(name)
	if not model or not MarkerFrame.has(model, ClassKits.MARKERS) then
		return nil
	end
	for _, mesh in WeaponFx.models[name].parts do
		if not model:FindFirstChild(`{name}_{mesh.mesh}`, true) then
			return nil
		end
	end
	return model
end

-- Whether every model of the signature of `id` is in the place.
function WeaponFxLook.ready(id: string): boolean
	local sign = WeaponFx.get(id)
	if not sign then
		return false
	end
	for _, name in WeaponFx.modelsOf(sign) do
		if not template(name) then
			return false
		end
	end
	return true
end

-- The style a weapon effect is drawn with here: its own, or the one from before its signature while a model is missing.
function WeaponFxLook.styleOf(id: string): CosmeticStyles.Style?
	local before = CosmeticStyles.before[id]
	return if before and not WeaponFxLook.ready(id) then before else CosmeticStyles.get(id, "weapon")
end

local function vec(v: WeaponFxMotion.Vec): Vector3
	return Vector3.new(v[1], v[2], v[3])
end

-- The hold of a weapon made by Util/WeaponBuild, nil for anything else.
function WeaponFxLook.hold(weapon: BasePart): Hold?
	local palm, tip = weapon:FindFirstChild("VaelthornGrip"), weapon:FindFirstChild("VaelthornTip")
	local kind = weapon:GetAttribute("WeaponType")
	if not palm or not tip or not palm:IsA("Attachment") or not tip:IsA("Attachment") or type(kind) ~= "string" then
		return nil
	end
	local x, y, z = WeaponMount.basis(WeaponLooks.MOUNTS[kind] or WeaponLooks.MOUNTS.sword1h)
	local frame = palm.CFrame * CFrame.fromMatrix(Vector3.zero, vec(x), vec(y), vec(z))
	local long = math.abs(frame:PointToObjectSpace(tip.Position).Y)
	return { frame = frame, long = math.max(0.5, long), seat = WeaponFx.seatOf(kind) }
end

-- A pose of Logic/WeaponFxMotion in the space of the weapon's main part.
function WeaponFxLook.cframe(hold: Hold, pose: WeaponFxMotion.Pose): CFrame
	local up, face = vec(pose.up), vec(pose.face)
	return hold.frame * CFrame.fromMatrix(vec(pose.at), up:Cross(face), up, face)
end

-- Where the layers marked `sign` are born, in the space of the weapon's main part.
function WeaponFxLook.heart(id: string, hold: Hold): Vector3?
	local sign = WeaponFx.get(id)
	return if sign then hold.frame * vec((WeaponFxMotion.heart(sign, hold.seat, hold.long))) else nil
end

local function plain(part: BasePart)
	part.Anchored = false
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CastShadow = false
end

-- The pieces of `id`, every part named `name`, not parented and not joined; empty while a model is missing.
function WeaponFxLook.build(id: string, name: string): { Piece }
	local out: { Piece } = {}
	local sign = WeaponFx.get(id)
	if not sign or not WeaponFxLook.ready(id) then
		return out
	end
	for i, key in WeaponFx.modelsOf(sign) do
		local model = template(key) :: Instance
		local frame, scale = MarkerFrame.read(model, ClassKits.MARKERS)
		local root = Instance.new("Part")
		root.Name = name
		root.Size = Vector3.one * 0.1
		root.Transparency = 1
		plain(root)
		root:SetAttribute("FxId", id)
		root:SetAttribute("FxPiece", i)
		local piece: Piece = { root = root, parts = {}, size = 1 }
		for _, mesh in WeaponFx.models[key].parts do
			local source = model:FindFirstChild(`{key}_{mesh.mesh}`, true)
			if source and not source:IsA("BasePart") then
				source = source:FindFirstChildWhichIsA("BasePart", true) -- a node the importer wrapped in a Model
			end
			if not frame or not source or not source:IsA("BasePart") then
				continue
			end
			local copy = source:Clone()
			LookBuild.stripScripts(copy)
			for _, child in copy:GetChildren() do
				if not child:IsA("SurfaceAppearance") then
					child:Destroy()
				end
			end
			copy.Name = name
			copy.Material = (Enum.Material :: any)[mesh.material]
			copy.Color = Color3.fromHex(mesh.color or "#FFFFFF")
			copy.Transparency = mesh.alpha or 0
			copy.Size = source.Size * scale
			plain(copy)
			copy.Parent = root
			local at = frame:ToObjectSpace(source.CFrame)
			table.insert(
				piece.parts,
				{ part = copy, offset = CFrame.new(at.Position * scale) * at.Rotation, size = copy.Size }
			)
		end
		out[i] = piece
	end
	return out
end

-- The size of a piece: its meshes and their places on it (their welds too, when they have them).
function WeaponFxLook.resize(piece: Piece, size: number)
	if math.abs(size - piece.size) < 0.004 then
		return
	end
	piece.size = size
	for _, entry in piece.parts do
		entry.part.Size = entry.size * size
		local weld = entry.part:FindFirstChildOfClass("Weld")
		if weld then
			weld.C0 = CFrame.new(entry.offset.Position * size) * entry.offset.Rotation
		end
	end
end

-- The ribbon a piece leaves in a swing; the game switches it on (Controllers/CosmeticFxController).
local function addTail(root: BasePart, name: string, spec: { color: string, width: number, at: number }, size: number)
	local ends: { Attachment } = {}
	for i, side in { 1, -1 } do
		local a = Instance.new("Attachment")
		a.Name = name
		a.Position = Vector3.new(side * spec.width / 2, spec.at * size, 0)
		a.Parent = root
		ends[i] = a
	end
	local trail = Instance.new("Trail")
	trail.Name = name
	trail.Attachment0, trail.Attachment1 = ends[1], ends[2]
	trail.FaceCamera = true
	trail.Enabled = false
	trail.Lifetime = WeaponFx.TAIL.life
	trail.MinLength = 0.05
	trail.LightEmission = WeaponFx.TAIL.emission
	trail.LightInfluence = 0
	trail.Color = ColorSequence.new(Color3.fromHex(spec.color))
	trail.Transparency = NumberSequence.new(WeaponFx.TAIL.alpha, 1)
	trail.WidthScale = NumberSequence.new(1, 0.2)
	trail.Parent = root
end

-- The signature of `id` on the held `weapon`, welded to it where it stands at rest and tagged for the clients.
function WeaponFxLook.attach(weapon: BasePart, id: string, name: string)
	local sign, hold = WeaponFx.get(id), WeaponFxLook.hold(weapon)
	if not sign or not hold then
		return
	end
	for i, piece in WeaponFxLook.build(id, name) do
		local pose = WeaponFxMotion.pose(sign, hold.seat, hold.long, i, sign.still)
		local at = WeaponFxLook.cframe(hold, pose)
		piece.root.CFrame = weapon.CFrame * at
		local seat = Instance.new("Weld")
		seat.Name = WeaponFxLook.SEAT
		seat.Part0, seat.Part1, seat.C0 = weapon, piece.root, at
		seat.Parent = piece.root
		for _, entry in piece.parts do
			-- its place at size 1, for the clients (WeaponFxLook.read)
			entry.part:SetAttribute("FxAt", entry.offset)
			entry.part:SetAttribute("FxSize", entry.size)
			entry.part.CFrame = piece.root.CFrame * entry.offset
			local weld = Instance.new("Weld")
			weld.Part0, weld.Part1, weld.C0 = piece.root, entry.part, entry.offset
			weld.Parent = entry.part
		end
		WeaponFxLook.resize(piece, pose.size)
		if table.find(sign.tails, i) then
			addTail(piece.root, name, sign.tail, pose.size)
		end
		CollectionService:AddTag(piece.root, WeaponFxLook.TAG)
		piece.root.Parent = weapon
	end
end

-- The piece of a tagged root part that came from the server.
function WeaponFxLook.read(root: Part): Piece
	local piece: Piece = { root = root, parts = {}, size = -1 }
	for _, child in root:GetChildren() do
		local offset, size = child:GetAttribute("FxAt"), child:GetAttribute("FxSize")
		if child:IsA("BasePart") and typeof(offset) == "CFrame" and typeof(size) == "Vector3" then
			table.insert(piece.parts, { part = child, offset = offset, size = size })
		end
	end
	return piece
end

return WeaponFxLook
