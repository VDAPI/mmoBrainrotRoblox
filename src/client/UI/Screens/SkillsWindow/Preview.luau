--!strict
-- 3D preview of a skill (S28, moved in S59): a still copy of the local character in a viewport plays the skill's
-- animation and effect (VfxController.Preview), always without choices or nodes (ROZWOJ 2.7). Preview.new returns the
-- viewport and `play`; the copy and the Pool override are cleaned with the scope.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Parent.Components.Button)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local MountLook = require(ReplicatedStorage.Shared.Util.MountLook)
local Pool = require(script.Parent.Parent.Parent.Parent.Vfx.Pool)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local Preview = {}

local EYE, AT = Vector3.new(9.5, 11, -14), Vector3.new(-0.6, 2.9, 2.2)
local FAR_EYE, FAR_AT = Vector3.new(14, 19, -19), Vector3.new(-0.6, 1.5, 3.5)
-- 2026-12-24: who the blow lands on: without a body in front the skills that strike somebody showed half their pieces
-- (no stream, no chain, marks on nothing). A stuffed training post, no arms (a post with a bar reads as a cross).
local DUMMIES = { Vector3.new(0, 0, 6.5), Vector3.new(4, 0, 9.5), Vector3.new(-3, 0, 11.5) }
local STRIKES: { [string]: boolean } = {
	beam = true,
	chain = true,
	charge = true,
	circleSelf = true,
	circleTarget = true,
	cone = true,
	debuff = true,
	line = true,
	projectile = true,
	target = true,
}

local function dummy(feet: Vector3): Model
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

-- The skills whose picture is wider than the near frame (tools/vfx/film `--window` shows it)
local FAR: { [string]: boolean } = {
	advanceOrder = true,
	battleCry = true,
	divineIntervention = true,
	duel = true,
	guardianAngel = true,
	hammerOfHeaven = true,
	lastBastion = true,
	meteor = true,
	meteorStorm = true,
	snarefield = true,
	warBanner = true,
	wheelOfFortune = true,
}
local FLOOR_WIDE, FLOOR_THICK = 34, 0.4
local PLAY_SECONDS = 3.5 -- how long new pieces go into the window

-- A still copy of the local character for the preview viewport (scripts and plates removed, root anchored).
local function mannequin(): Model?
	local character = Players.LocalPlayer.Character
	if not character then
		return nil
	end
	local was = character.Archivable
	character.Archivable = true
	local copy = character:Clone()
	character.Archivable = was
	if not copy then
		return nil
	end
	MountLook.strip(copy)
	for _, item in copy:GetDescendants() do
		if
			item:IsA("LuaSourceContainer")
			or item:IsA("BillboardGui")
			or item:IsA("ProximityPrompt")
			or item:IsA("Sound")
			or item:IsA("ForceField")
		then
			item:Destroy()
		elseif item:IsA("BasePart") then
			item.Anchored = item.Name == "HumanoidRootPart"
			item.CanCollide = false
		end
	end
	copy:SetAttribute("VaelthornPreview", true)
	copy:SetAttribute("EntityId", nil)
	copy:PivotTo(CFrame.new(0, 3, 0) * CFrame.Angles(0, math.rad(180), 0))
	return copy
end

-- `skillId`: the active skill to play (nil = nothing). `height` nil = fill the parent. `withButton`: the "Preview"
-- button in the corner (PC; the phone sheet has its own).
function Preview.new(
	scope: Scope,
	preview: ((model: Model, skillId: string, target: Model?) -> ())?,
	skillId: Fusion.UsedAs<string?>,
	height: number?,
	withButton: boolean
): (Instance, () -> ())
	local world = scope:New("WorldModel")({}) :: WorldModel
	-- (2026-12-24) Over the copy's right shoulder like the game's camera, at the point between the copy and a landing 6
	-- studs ahead (looking behind the copy, as before, cut every landing off at the top and left the lower half empty).
	local camera = scope:New("Camera")({
		FieldOfView = 42,
		CFrame = CFrame.lookAt(EYE, AT),
	}) :: Camera
	local copy: Model? = nil
	local floor: Part? = nil
	local plays = 0
	local posts: { Model } = {}
	local function play()
		local id = Fusion.peek(skillId)
		if not id or not preview then
			return
		end
		if copy then
			copy:Destroy()
		end
		copy = mannequin()
		local model = copy
		if not model then
			return
		end
		model.Parent = world
		-- 2026-12-24: a floor under the copy (what comes out of the ground showed its whole length under his feet)
		local root = model:FindFirstChild("HumanoidRootPart")
		local humanoid = model:FindFirstChildOfClass("Humanoid")
		if not floor and root and root:IsA("BasePart") and humanoid then
			local disc = Instance.new("Part")
			disc.Name = "Floor"
			disc.Shape = Enum.PartType.Cylinder
			disc.Anchored = true
			disc.Size = Vector3.new(FLOOR_THICK, FLOOR_WIDE, FLOOR_WIDE)
			disc.Color = Theme.Iron.Surface:Lerp(Color3.new(1, 1, 1), 0.06)
			disc.Material = Enum.Material.SmoothPlastic
			local feet = root.Position.Y - root.Size.Y / 2 - humanoid.HipHeight
			disc.CFrame = CFrame.new(0, feet - FLOOR_THICK / 2 - 0.02, 2) * CFrame.Angles(0, 0, math.rad(90))
			disc.Parent = world
			floor = disc
		end
		local far = FAR[id] == true
		for _, post in posts do
			post:Destroy()
		end
		table.clear(posts)
		local def = SkillData.get(id)
		if def and STRIKES[def.type] and floor then
			local feet = floor.Position.Y + FLOOR_THICK / 2 + 0.02
			for i = 1, if def.type == "chain" then #DUMMIES else 1 do
				local post = dummy(DUMMIES[i] + Vector3.new(0, feet, 0))
				post.Parent = world
				posts[i] = post
			end
		end
		camera.CFrame = CFrame.lookAt(if far then FAR_EYE else EYE, if far then FAR_AT else AT)
		plays += 1
		local mine = plays
		Pool.setOverride(world)
		preview(model, id, posts[1])
		task.delay(PLAY_SECONDS, function()
			if plays == mine then
				Pool.setOverride(nil)
			end
		end)
	end
	table.insert(scope, function()
		Pool.setOverride(nil)
		if copy then
			copy:Destroy()
		end
	end)
	local frame = scope:New("ViewportFrame")({
		Name = "Preview",
		Size = if height then UDim2.new(1, 0, 0, height) else UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Iron.Surface, -- S135: effects read better on iron than on parchment
		Ambient = Color3.fromRGB(150, 145, 140),
		LightColor = Color3.fromRGB(255, 240, 220),
		LightDirection = Vector3.new(-1, -1.2, -0.8),
		CurrentCamera = camera,
		[Children] = {
			world :: any,
			camera :: any,
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) :: any,
			if withButton
				then Button(scope, {
					AnchorPoint = Vector2.new(1, 1),
					Position = UDim2.new(1, -6, 1, -6),
					Size = UDim2.fromOffset(120, 36),
					Variant = "secondary",
					TextSize = Theme.TextSize.Small,
					Text = Text.T(scope, "skills.preview"),
					Disabled = scope:Computed(function(use): boolean
						return use(skillId) == nil
					end),
					OnClick = play,
				}) :: any
				else nil,
		},
	})
	return frame, play
end

return Preview
