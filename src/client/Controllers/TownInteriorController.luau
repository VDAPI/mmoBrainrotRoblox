--!strict
-- 2026-12-16: inside a whole Blender building with a hall (the Forge under the Mountain, Util/TownModels) the meshes
-- named in its data's `interior.hide` (the crag and everything outside the hall: `kuznia_dach_*`) turn invisible for
-- this player, so the top-down camera, which hangs over the mountain, sees into the hall. The zone is the model's
-- invisible "Interior" part (the server sizes it from Data/Town/Models `interior.box`). Looks only.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Town = require(ReplicatedStorage.Shared.Data.Town)
local TownModels = require(ReplicatedStorage.Shared.Util.TownModels)

local TownInteriorController = {
	Name = "TownInteriorController",
}

local TICK = 0.2

type Watched = { model: Model, zone: BasePart, hide: { string }, inside: boolean }

local watched: { [Model]: Watched } = {}

local function clean(name: string): string
	return (string.gsub(string.gsub(name, "%.%d+$", ""), "_Node$", ""))
end

local function setHidden(entry: Watched, hidden: boolean)
	for _, d in entry.model:GetDescendants() do
		if d:IsA("MeshPart") then
			-- the mesh's own name or, after Import 3D, its "<piece>_Node" holder's
			local holder = d.Parent
			local names = { clean(d.Name), if holder then clean(holder.Name) else "" }
			local match = false
			for _, prefix in entry.hide do
				for _, name in names do
					if string.sub(name, 1, #prefix) == prefix then
						match = true
					end
				end
			end
			if match then
				d.LocalTransparencyModifier = if hidden then 1 else 0
			end
		end
	end
end

local function add(instance: Instance)
	if not instance:IsA("Model") then
		return
	end
	local model = Town.model(tostring(instance:GetAttribute("TownModel")))
	local interior = model and model.geo.interior
	local zone = instance:FindFirstChild("Interior")
	if interior and zone and zone:IsA("BasePart") then
		watched[instance] = { model = instance, zone = zone, hide = interior.hide, inside = false }
	end
end

local function inside(zone: BasePart, at: Vector3): boolean
	local p = zone.CFrame:PointToObjectSpace(at)
	local h = zone.Size / 2
	return math.abs(p.X) <= h.X and math.abs(p.Y) <= h.Y and math.abs(p.Z) <= h.Z
end

function TownInteriorController.Start()
	for _, instance in CollectionService:GetTagged(TownModels.TAG) do
		add(instance)
	end
	CollectionService:GetInstanceAddedSignal(TownModels.TAG):Connect(add)
	CollectionService:GetInstanceRemovedSignal(TownModels.TAG):Connect(function(instance: Instance)
		watched[instance :: Model] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(TICK)
			local character = Players.LocalPlayer.Character
			local root = character and character:FindFirstChild("HumanoidRootPart")
			local at = if root and root:IsA("BasePart") then root.Position else nil
			for model, entry in watched do
				if not model.Parent then
					watched[model] = nil
					continue
				end
				local now = at ~= nil and inside(entry.zone, at)
				if now ~= entry.inside then
					entry.inside = now
					setHidden(entry, now)
				end
			end
		end
	end)
end

return TownInteriorController
