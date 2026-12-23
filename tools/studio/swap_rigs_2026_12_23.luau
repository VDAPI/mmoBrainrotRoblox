--!strict
-- Studio helper (2026-12-23): after Import 3D of the seven monsters that got a skeleton (lynx, rabbit, swampToad,
-- basilisk, salamander, bogSerpent, rotEnt .fbx; one or all), run this in Edit mode (Command Bar or the Studio MCP's
-- execute_luau). Each raw import at the Workspace top level takes the place of the mesh in ReplicatedStorage.Assets.
-- Monsters.<id>: brought to the game's size, set on the old root, with the old mesh's texture and collision. The old
-- model goes to ServerStorage.SwapRigsBackup; one undo step (Ctrl+Z) reverts it all. An id with no import, or whose
-- import has other proportions, is left alone and listed. The snow leopard uses the lynx's model. Then save the place.

local ChangeHistoryService = game:GetService("ChangeHistoryService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

-- The mesh in the root's space (front -Z), studs: its box and its box's centre.
local MONSTERS: { [string]: { size: Vector3, at: Vector3 } } = {
	lynx = { size = Vector3.new(1.818, 3.61, 4.353), at = Vector3.new(0.007, 1.805, -0.141) },
	rabbit = { size = Vector3.new(1.32, 2.96, 2.616), at = Vector3.new(0, 1.48, 0) },
	swampToad = { size = Vector3.new(2.622, 2.02, 2.947), at = Vector3.new(0, 1.01, 0) },
	basilisk = { size = Vector3.new(1.781, 2.04, 3.119), at = Vector3.new(0, 1.02, 0) },
	salamander = { size = Vector3.new(1.224, 1.71, 2.154), at = Vector3.new(0, 0.855, 0) },
	bogSerpent = { size = Vector3.new(2.128, 1.6, 2.128), at = Vector3.new(0, 0.8, 0) },
	rotEnt = { size = Vector3.new(6.292, 6.88, 6.782), at = Vector3.new(0, 3.44, 0) },
}

local function fail(id: string, why: string)
	warn(`[rigs] {id}: {why}: left alone`)
end

local assets = ReplicatedStorage:FindFirstChild("Assets")
local monsters = assets and assets:FindFirstChild("Monsters")
assert(monsters, "no ReplicatedStorage.Assets.Monsters")
local backup = ServerStorage:FindFirstChild("SwapRigsBackup")
if not backup then
	backup = Instance.new("Folder")
	backup.Name = "SwapRigsBackup"
	backup.Parent = ServerStorage
end

-- The box of `mesh` along the world's axes (an import may turn the part itself).
local function box(mesh: BasePart): Vector3
	local x, y, z = mesh.CFrame.XVector, mesh.CFrame.YVector, mesh.CFrame.ZVector
	return x:Abs() * mesh.Size.X + y:Abs() * mesh.Size.Y + z:Abs() * mesh.Size.Z
end

local function swap(id: string, want: { size: Vector3, at: Vector3 })
	local raw: Model? = nil
	for _, item in Workspace:GetChildren() do
		if item.Name == id and item:IsA("Model") and item:FindFirstChildWhichIsA("Bone", true) then
			raw = item
		end
	end
	local old = monsters:FindFirstChild(id)
	if not raw then
		return fail(id, "no import with bones in Workspace")
	elseif not old or not old:IsA("Model") or not old.PrimaryPart then
		return fail(id, "no model with a PrimaryPart in Assets.Monsters")
	end
	local oldMesh = old:FindFirstChildWhichIsA("MeshPart", true)
	local newMesh = raw:FindFirstChildWhichIsA("MeshPart", true)
	if not oldMesh or not newMesh then
		return fail(id, "no MeshPart")
	end
	local scale = want.size.Y / box(newMesh).Y
	if (box(newMesh) * scale - want.size).Magnitude > 0.03 * want.size.Magnitude then
		return fail(id, `the import's box {box(newMesh)} has other proportions than {want.size}`)
	end

	raw:ScaleTo(raw:GetScale() * scale) -- the bones with it
	local model = old:Clone()
	local root = model.PrimaryPart :: BasePart
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") and item ~= root then
			item:Destroy()
		elseif item:IsA("JointInstance") or item:IsA("WeldConstraint") then
			item:Destroy()
		end
	end
	local move = root.CFrame * CFrame.new(want.at) * CFrame.new(newMesh.Position):Inverse()
	local parts: { BasePart } = {}
	for _, item in raw:GetDescendants() do
		if item:IsA("BasePart") then
			table.insert(parts, item)
		elseif item:IsA("JointInstance") or item:IsA("WeldConstraint") then
			item:Destroy()
		end
	end
	for _, part in parts do
		part.CFrame = move * part.CFrame
		part.Anchored = false
		part.CanCollide = part == newMesh and oldMesh.CanCollide
		part.CanQuery = part == newMesh and oldMesh.CanQuery
		part.CanTouch = part == newMesh and oldMesh.CanTouch
		part.Massless = oldMesh.Massless
		if part ~= newMesh then
			part.Transparency = 1
		end
		part.Parent = model
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = root
		weld.Part1 = part
		weld.Parent = root
	end
	newMesh.TextureID = oldMesh.TextureID
	newMesh.Color = oldMesh.Color
	newMesh.Material = oldMesh.Material
	local own = newMesh:FindFirstChildWhichIsA("SurfaceAppearance")
	if own then
		own:Destroy() -- the file has no material of its own
	end
	local surface = oldMesh:FindFirstChildWhichIsA("SurfaceAppearance")
	if surface then
		surface:Clone().Parent = newMesh
	end
	raw:Destroy()
	old.Parent = backup
	model.Parent = monsters
	local bones = 0
	for _, item in model:GetDescendants() do
		bones += if item:IsA("Bone") then 1 else 0
	end
	print(`[rigs] Assets.Monsters.{id}: {bones} bones, box {box(newMesh)}, texture {newMesh.TextureID}`)
end

for id, want in MONSTERS do
	swap(id, want)
end
ChangeHistoryService:SetWaypoint("Monsters with skeletons")
