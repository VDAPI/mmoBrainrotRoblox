--!strict
-- Studio helper (2026-12-25): the spectral stag's first model. After Import 3D of spectralStag.fbx (the project's
-- files, potwory/spectralStag/, never the repo; Rig Type Custom, "Upload to Roblox" on) run this whole file in Edit
-- mode (Command Bar or the Studio MCP's execute_luau). The raw import at the Workspace top level (a Model named spectralStag with a MeshPart and its 29
-- bones) becomes ReplicatedStorage.Assets.Monsters.spectralStag, built like the other monsters with a static rig:
-- * a 1x1x1 invisible HumanoidRootPart at the origin on the ground between the feet (it neither collides nor is
--   touched: the server's own root and blocker do that, server/Entities/RigBuilder), front -Z, the PrimaryPart and the
--   pivot;
-- * the mesh at the game's size, unanchored, not colliding, welded to the root by a WeldConstraint;
-- * no Hover attribute: a bone model of Data/QuadRigs is moved through its bones (Logic/QuadMotion);
-- * no AnimationController, no InitialPoses, no scripts (the view makes its own Animator).
-- The import may come in any scale and turned about the vertical: the bones tell both. A model of the id already there
-- goes to ServerStorage.ImportSpectralStagBackup. When anything does not fit, nothing is changed and the reason is
-- printed. One undo step (Ctrl+Z). Then save the place and let the kind in (art/zespol/potwory/spectralStag/WPISY.md).

local ChangeHistoryService = game:GetService("ChangeHistoryService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local ID = "spectralStag"
-- The mesh in the root's space (tools/anim/rigs/spectralStag.json `size`, `centre`), studs.
local SIZE = Vector3.new(4.947, 9.530, 6.356)
local CENTRE = Vector3.new(-0.079, 4.767, -0.426)
-- Four joints there: they give the import's turn and prove its bones came whole.
local JOINTS: { [string]: Vector3 } = {
	Root = Vector3.new(0.000, 4.300, 0.350),
	Head = Vector3.new(0.000, 6.620, -2.420),
	FL_Elbow = Vector3.new(-0.500, 3.120, -0.980),
	HR_Hock = Vector3.new(0.470, 1.900, 1.920),
}
local BONES = 29
-- How far a joint and the box may be off (studs).
local NEAR = 0.12

local function fail(why: string)
	error(`[spectralStag] {why}: nothing changed`, 0)
end

local raw: Model? = nil
for _, item in Workspace:GetChildren() do
	if item:IsA("Model") and item:FindFirstChildWhichIsA("MeshPart", true) then
		local bone = item:FindFirstChild("Mane2", true)
		if bone and bone:IsA("Bone") and not item:FindFirstChild("HumanoidRootPart") then
			raw = item
		end
	end
end
if not raw then
	fail("no raw import with the stag's bones at the Workspace top level")
	return
end

local mesh: MeshPart? = nil
local bones: { [string]: Bone } = {}
local count = 0
for _, item in raw:GetDescendants() do
	if item:IsA("MeshPart") then
		if mesh then
			fail("the import has more than one mesh")
		end
		mesh = item
	elseif item:IsA("Bone") then
		bones[item.Name] = item
		count += 1
	end
end
if not mesh then
	fail("the import has no mesh")
	return
end
for name in JOINTS do
	if not bones[name] then
		fail(`the bone {name} is missing`)
	end
end
if count < BONES then
	fail(`{count} bones instead of {BONES}`)
end

-- A bone's rest place from the bones' own offsets (never a pose an Animator shows).
local function restOf(item: Instance): CFrame
	if item:IsA("Bone") then
		return restOf(item.Parent :: Instance) * item.CFrame
	end
	return (item :: BasePart).CFrame
end

-- The scale from a distance between two joints, the turn about the vertical from its direction.
local a, b = restOf(bones.Root).Position, restOf(bones.Head).Position
local wantA, wantB = JOINTS.Root, JOINTS.Head
local got, want = b - a, wantB - wantA
if got.Magnitude < 1e-4 then
	fail("the bones lie on one point")
end
local scale = want.Magnitude / got.Magnitude
local turn = math.atan2(-want.X, -want.Z) - math.atan2(-got.X, -got.Z)
local move = CFrame.new(wantA) * CFrame.Angles(0, turn, 0) * CFrame.new(-a * scale)

-- Everything is checked before anything moves.
for name, place in JOINTS do
	local at = move * (restOf(bones[name]).Position * scale)
	if (at - place).Magnitude > NEAR then
		fail(`the bone {name} would stand at {at}, not {place} (another model, or the import lies on its side)`)
	end
end
-- The parts of the import (the bones may hang on a part of their own) and where each goes.
local parts: { [BasePart]: CFrame } = {}
for _, item in raw:GetDescendants() do
	if item:IsA("BasePart") then
		parts[item] = move * CFrame.new(item.Position * scale) * item.CFrame.Rotation
	end
end
local turned = parts[mesh]
local x, y, z = turned.XVector, turned.YVector, turned.ZVector
local size = mesh.Size * scale
local box = x:Abs() * size.X + y:Abs() * size.Y + z:Abs() * size.Z
if (box - SIZE).Magnitude > NEAR or (turned.Position - CENTRE).Magnitude > NEAR then
	fail(`the mesh would be {box} about {turned.Position}, not {SIZE} about {CENTRE}`)
end

local function folder(parent: Instance, name: string): Instance
	local found = parent:FindFirstChild(name)
	if found then
		return found
	end
	local made = Instance.new("Folder")
	made.Name = name
	made.Parent = parent
	return made
end

local recording = ChangeHistoryService:TryBeginRecording("Vaelthorn: spectral stag")
raw:ScaleTo(raw:GetScale() * scale) -- the bones with it

local model = Instance.new("Model")
model.Name = ID
local root = Instance.new("Part")
root.Name = "HumanoidRootPart"
root.Size = Vector3.one
root.Transparency = 1
root.Anchored = false
root.CanCollide = false
root.CanQuery = false
root.CanTouch = false
root.CastShadow = false
root.CFrame = CFrame.identity
root.Parent = model
model.PrimaryPart = root

for _, item in raw:GetDescendants() do
	if item:IsA("JointInstance") or item:IsA("WeldConstraint") or item:IsA("LuaSourceContainer") then
		item:Destroy()
	end
end
mesh.Name = ID
mesh.DoubleSided = false -- closed solids
for part, place in parts do
	part.CFrame = place
	part.Anchored = false
	part.CanCollide = false
	part.CanQuery = part == mesh
	part.CanTouch = false
	part.Massless = true
	if part ~= mesh then
		part.Transparency = 1
	end
	part.Parent = model
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = root
	weld.Part1 = part
	weld.Parent = root
end

local monsters = folder(folder(ReplicatedStorage, "Assets"), "Monsters")
local old = monsters:FindFirstChild(ID)
if old then
	old.Parent = folder(ServerStorage, "ImportSpectralStagBackup")
end
raw:Destroy()
model.Parent = monsters
if recording then
	ChangeHistoryService:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
end

local surface = mesh:FindFirstChildWhichIsA("SurfaceAppearance")
if not surface and mesh.TextureID == "" then
	warn(
		"[spectralStag] the mesh came without its texture: set spectralStag.png on it (TextureID or a SurfaceAppearance)"
	)
end
print(
	`[spectralStag] Assets.Monsters.{ID}: {count} bones, box {mesh.Size}, scaled x{string.format("%.4f", scale)},`
		.. ` turned {math.round(math.deg(turn))} degrees, `
		.. (if surface then "SurfaceAppearance" else `texture {mesh.TextureID}`)
)
