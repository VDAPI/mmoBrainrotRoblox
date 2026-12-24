--!strict
-- The straw dummy the skills window's blows land on (UI/Screens/SkillsWindow/Preview): a stuffed training post without
-- arms (a post with a bar reads as a cross). `feet`: the point it stands on.

local PreviewDummy = {}

function PreviewDummy.new(feet: Vector3): Model
	local model = Instance.new("Model")
	model.Name = "Dummy"
	model:SetAttribute("PreviewDummy", true)
	local function part(name: string, shape: Enum.PartType, size: Vector3, at: CFrame, color: string): Part
		local p = Instance.new("Part")
		p.Name = name
		p.Shape = shape
		p.Anchored = true
		p.CanCollide = false
		p.Size = size
		p.CFrame = CFrame.new(feet) * at
		p.Color = Color3.fromHex(color)
		p.Material = Enum.Material.Fabric
		p.Parent = model
		return p
	end
	local up = CFrame.Angles(0, 0, math.rad(90)) -- (a cylinder lies along X)
	-- (its root as high over the feet as Library's floor expects of a body without a humanoid)
	local root = part("HumanoidRootPart", Enum.PartType.Block, Vector3.new(2, 2, 1), CFrame.new(0, 3, 0), "#8A7350")
	root.Transparency = 1
	model.PrimaryPart = root
	part("Foot", Enum.PartType.Cylinder, Vector3.new(0.3, 2.2, 2.2), CFrame.new(0, 0.15, 0) * up, "#4A3826")
	part("Post", Enum.PartType.Cylinder, Vector3.new(1.8, 0.5, 0.5), CFrame.new(0, 1, 0) * up, "#5E4630")
	part("Sack", Enum.PartType.Cylinder, Vector3.new(2.4, 1.7, 1.7), CFrame.new(0, 2.9, 0) * up, "#A08658")
	part("Rope", Enum.PartType.Cylinder, Vector3.new(0.22, 1.85, 1.85), CFrame.new(0, 2.9, 0) * up, "#5E4630")
	part("Head", Enum.PartType.Ball, Vector3.one * 1.35, CFrame.new(0, 4.7, 0), "#B39A6A")
	return model
end

return PreviewDummy
