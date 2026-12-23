--!strict
-- bossy-R06: lights up pieces of a boss hall's Blender models (Data/CaveModels placements with `sign`, stood by
-- Util/CaveModels) in place of the plain signs of ArenaSign: Grimrok's drums, the wardens' sarcophagi of Morvane,
-- Azgor's lava and the runes of the Chains, Vaelgrath's braziers. Without the models (not imported) `near` finds
-- nothing and the boss script keeps its ArenaSign.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BlueprintBuild = require(ReplicatedStorage.Shared.Util.BlueprintBuild)
local CaveModels = require(ReplicatedStorage.Shared.Util.CaveModels)
local LogicModels = require(ReplicatedStorage.Shared.Logic.CaveModels)

local HallSign = {}

export type Look = { color: string, material: Enum.Material?, transparency: number? }
export type Sign = {
	lights: { PointLight },
	restore: () -> (), -- back to the model's own look (once; again does nothing)
}

-- The hall's models with the sign `name` standing within `radius` studs of `at` (seen from above).
function HallSign.near(name: string, at: Vector3, radius: number): { Model }
	local out = {}
	for _, model in CollectionService:GetTagged(CaveModels.SIGN_TAG) do
		local where = model:GetAttribute("At")
		if
			model:IsA("Model")
			and model:GetAttribute("Sign") == name
			and typeof(where) == "Vector3"
			and Vector3.new(where.X - at.X, 0, where.Z - at.Z).Magnitude <= radius
		then
			table.insert(out, model)
		end
	end
	return out
end

-- The models' own lamps (Data/CaveModels `lights`). Dim them by Brightness: underground `Enabled` is the clients' own
-- (Controllers/RegionLightController).
function HallSign.lamps(models: { Model }): { PointLight }
	local out = {}
	for _, model in models do
		for _, item in model:GetDescendants() do
			if item:IsA("PointLight") then
				table.insert(out, item)
			end
		end
	end
	return out
end

-- Gives the models' meshes of the named parts (material slots of the art) the look, until `restore`. The clients' own
-- play with a part (the FX tag: pulsing lava) stops meanwhile, so it cannot paint over the look; the part `Flame` = the
-- invisible points the flames' particles rise from (their fire goes out). `light`: a PointLight in the middle of every
-- model.
function HallSign.show(
	models: { Model },
	parts: { [string]: Look },
	light: { color: string, range: number, brightness: number }?
): Sign
	local before: { { part: BasePart, color: Color3, material: Enum.Material, transparency: number, fx: boolean } } = {}
	local holders: { Instance } = {}
	local lights: { PointLight } = {}
	for _, model in models do
		local targets: { [Instance]: Look } = {}
		for _, mesh in LogicModels.model(model.Name).meshes do
			local part = model:FindFirstChild(mesh.n)
			if part and parts[mesh.part] then
				targets[part] = parts[mesh.part]
			end
		end
		for _, part in model:GetChildren() do
			if parts.Flame and part.Name == "Flame" then
				targets[part] = parts.Flame
			end
		end
		for part, look in targets do
			if not part:IsA("BasePart") then
				continue
			end
			local fx = CollectionService:HasTag(part, BlueprintBuild.FX_TAG)
			table.insert(before, {
				part = part,
				color = part.Color,
				material = part.Material,
				transparency = part.Transparency,
				fx = fx,
			})
			if fx then
				CollectionService:RemoveTag(part, BlueprintBuild.FX_TAG)
			end
			part.Color = Color3.fromHex(look.color)
			part.Material = look.material or part.Material
			part.Transparency = look.transparency or part.Transparency
		end
		if light then
			local holder = Instance.new("Part")
			holder.Name = "HallSignLight"
			holder.Anchored = true
			holder.CanCollide = false
			holder.CanQuery = false
			holder.CanTouch = false
			holder.Transparency = 1
			holder.Size = Vector3.new(0.2, 0.2, 0.2)
			holder.Position = (model:GetBoundingBox()).Position
			local point = Instance.new("PointLight")
			point.Color = Color3.fromHex(light.color)
			point.Range = light.range
			point.Brightness = light.brightness
			point.Parent = holder
			holder.Parent = workspace
			table.insert(holders, holder)
			table.insert(lights, point)
		end
	end
	return {
		lights = lights,
		restore = function()
			for _, item in before do
				item.part.Color = item.color
				item.part.Material = item.material
				item.part.Transparency = item.transparency
				if item.fx and item.part.Parent then
					CollectionService:AddTag(item.part, BlueprintBuild.FX_TAG)
				end
			end
			for _, holder in holders do
				holder:Destroy()
			end
			table.clear(before)
			table.clear(holders)
			table.clear(lights)
		end,
	}
end

return HallSign
