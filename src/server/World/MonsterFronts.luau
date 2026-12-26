--!strict
-- 2026-12-26: turns the models of Assets.Monsters that stand backward (Data/MonsterFronts), once as the server starts and
-- before a player gets them; the place itself is not changed. A model that already faces -Z is left alone, so it does no
-- harm after the place is put right. The mesh turns about its own middle, which the swap script had put right.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fronts = require(ReplicatedStorage.Shared.Data.MonsterFronts)

local MonsterFronts = {}

-- A bone's rest place from the bones' own offsets, down to the part they hang on.
local function restOf(item: Instance): CFrame
	if item:IsA("Bone") then
		return restOf(item.Parent :: Instance) * item.CFrame
	end
	return if item:IsA("BasePart") then item.CFrame else CFrame.identity
end

local function boneOf(model: Model, name: string): Bone?
	for _, item in model:GetDescendants() do
		if item:IsA("Bone") and item.Name == name then
			return item
		end
	end
	return nil
end

local function turn(model: Model, root: BasePart, mesh: BasePart)
	local middle = root.CFrame:ToObjectSpace(mesh.CFrame).Position
	local about = CFrame.new(middle.X, 0, middle.Z)
	local half = about * CFrame.Angles(0, math.pi, 0) * about:Inverse()
	local places: { [BasePart]: CFrame } = {}
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") and item ~= root then
			places[item] = half * root.CFrame:ToObjectSpace(item.CFrame)
		end
	end
	for _, item in model:GetDescendants() do
		if item:IsA("WeldConstraint") then
			item:Destroy()
		end
	end
	for part, place in places do
		part.CFrame = root.CFrame * place
		local weld = Instance.new("Weld")
		weld.Name = "FrontWeld"
		weld.Part0 = root
		weld.Part1 = part
		weld.C0 = place
		weld.Parent = root
	end
end

-- Returns the ids of the models it turned.
function MonsterFronts.apply(): { string }
	local turned: { string } = {}
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild("Monsters")
	for id, pair in Fronts do
		local model = folder and folder:FindFirstChild(id)
		local root = if model and model:IsA("Model") then model.PrimaryPart else nil
		if not model or not model:IsA("Model") or not root then
			continue
		end
		local front, back = boneOf(model, pair.front), boneOf(model, pair.back)
		local mesh = model:FindFirstChildWhichIsA("MeshPart", true)
		if front and back and mesh and mesh ~= root then
			local a, b = root.CFrame:ToObjectSpace(restOf(front)), root.CFrame:ToObjectSpace(restOf(back))
			if a.Z > b.Z then
				turn(model, root, mesh)
				table.insert(turned, id)
			end
		end
	end
	table.sort(turned)
	return turned
end

return MonsterFronts
