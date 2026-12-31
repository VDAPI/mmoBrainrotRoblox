--!strict
-- Quest companions on the client (S101b, DESIGN-15 §3.5; the server drives them: CompanionService). Every figure in
-- Workspace.World.Companions gets a nameplate (npc.<id>.name; its owner also sees "companion" under it) and the
-- default R15 walk / idle animations, played locally by its speed (the figure from a HumanoidDescription has no
-- Animate script on the server). The comments of its phases are said by BarkController.
-- Q-zasadzki (2026-12-16): the shout of an ambush foe (AmbushCry from AmbushService) in a short bubble over its head,
-- in the player's language.
-- 2026-12-31: the arrows of a companion fighting beside its wagon (CompanionShot from AmbushService): the bow motion of
-- the characters (Logic/AttackPose) over its idle clip and an arrow at the foe.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local AttackPose = require(ReplicatedStorage.Shared.Logic.AttackPose)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local JointPose = require(script.Parent.Parent.Anim.JointPose)
local Library = require(script.Parent.Parent.Vfx.Library)
local Net = require(ReplicatedStorage.Shared.Net)
local Nameplate = require(ReplicatedStorage.Shared.Logic.Nameplate)
local PlateStyle = require(script.Parent.Parent.UI.PlateStyle)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)

local CompanionController = {
	Name = "CompanionController",
	Deps = { "UIController" },
}

-- Roblox's default R15 animations (catalogue assets, the same every avatar uses).
local WALK_ANIMATION = "rbxassetid://507777826"
local IDLE_ANIMATION = "rbxassetid://507766388"
local WAVE_ANIMATION = "rbxassetid://507770239" -- a leader waiting for the player waves them on
local WALKING_SPEED = 1 -- studs per second over which the walk plays

type Figure = {
	model: Model,
	scope: any,
	walk: AnimationTrack?,
	idle: AnimationTrack?,
	wave: AnimationTrack?,
	walking: boolean,
}

local scope = Fusion.scoped(Fusion)
local figures: { [Model]: Figure } = {}

-- The plate's language observer lives in the figure's own scope (cleaned up when the figure goes).
local function plate(figureScope: any, model: Model)
	local head = model:FindFirstChild("Head") :: BasePart?
	local npcId = model:GetAttribute("CompanionNpc")
	if not head or type(npcId) ~= "string" or model:FindFirstChild("VaelthornPlate") then
		return
	end
	local mine = model:GetAttribute("CompanionOf") == Players.LocalPlayer.UserId
	-- S136: the name on an iron plate, the tag under it only on your own companion (Logic/Nameplate.npc)
	local view = Nameplate.npc({ icon = nil, companion = true, mine = mine })
	local gui = Instance.new("BillboardGui")
	gui.Name = "VaelthornPlate"
	gui.Adornee = head
	gui.Size = UDim2.fromOffset(260, if view.showTag then 52 else 30)
	gui.StudsOffsetWorldSpace = Vector3.new(0, 2.6, 0)
	gui.MaxDistance = Nameplate.NPC_DISTANCE
	gui.AlwaysOnTop = true -- owner 2026-12-17: over buildings and props, as the placed NPCs' plates
	gui.LightInfluence = 0
	gui.Parent = model
	local name = Instance.new("TextLabel")
	name.Size = UDim2.new(1, 0, 0, 28)
	name.Text = Text.now(`npc.{npcId}.name`)
	name.TextSize = Theme.TextSize.Body
	name.FontFace = Theme.Fonts.BodyBold
	PlateStyle.name(name)
	name.Parent = gui
	local tag: TextLabel? = nil
	if view.showTag then
		local label = Instance.new("TextLabel")
		label.BackgroundTransparency = 1
		label.Position = UDim2.fromOffset(0, 30)
		label.Size = UDim2.new(1, 0, 0, 20)
		label.Text = Text.now("companion.tag")
		label.TextSize = Theme.TextSize.Small
		label.FontFace = Theme.Fonts.BodyMedium
		label.TextColor3 = Theme.Brass.Bright
		label.TextStrokeColor3 = Theme.Shade
		label.TextStrokeTransparency = 0.3
		label.Parent = gui
		tag = label
	end
	figureScope:Observer(Text.Lang):onChange(function()
		name.Text = Text.now(`npc.{npcId}.name`)
		if tag then
			tag.Text = Text.now("companion.tag")
		end
	end)
end

local function load(animator: Animator, id: string, priority: Enum.AnimationPriority): AnimationTrack?
	local animation = Instance.new("Animation")
	animation.AnimationId = id
	local ok, track = pcall(function()
		return animator:LoadAnimation(animation)
	end)
	if not ok or not track then
		return nil
	end
	track.Priority = priority
	track.Looped = true
	return track
end

local function add(model: Instance)
	if not model:IsA("Model") or figures[model] then
		return
	end
	local figureScope = scope:innerScope()
	local figure: Figure = { model = model, scope = figureScope, walking = false }
	figures[model] = figure
	plate(figureScope, model)
	local humanoid = model:FindFirstChildOfClass("Humanoid") or model:WaitForChild("Humanoid", 5)
	if figures[model] ~= figure then
		return -- removed while waiting
	end
	if humanoid and humanoid:IsA("Humanoid") then
		local animator = humanoid:FindFirstChildOfClass("Animator")
		if not animator then
			local created = Instance.new("Animator")
			created.Parent = humanoid
			animator = created
		end
		if animator then
			figure.walk = load(animator, WALK_ANIMATION, Enum.AnimationPriority.Movement)
			figure.idle = load(animator, IDLE_ANIMATION, Enum.AnimationPriority.Idle)
			if figure.idle then
				figure.idle:Play()
			end
			-- the server's phase (CompanionService): a leader that stops for the player turns and waves once
			local wave = load(animator, WAVE_ANIMATION, Enum.AnimationPriority.Action)
			if wave then
				wave.Looped = false
				figure.wave = wave
				table.insert(
					figureScope,
					model:GetAttributeChangedSignal("CompanionPhase"):Connect(function()
						if model:GetAttribute("CompanionPhase") == "wait" and not wave.IsPlaying then
							wave:Play(0.15)
						end
					end)
				)
			end
		end
	end
end

local function remove(model: Instance)
	local figure = figures[model :: Model]
	if figure then
		if figure.walk then
			figure.walk:Stop()
		end
		if figure.idle then
			figure.idle:Stop()
		end
		if figure.wave then
			figure.wave:Stop()
		end
		Fusion.doCleanup(figure.scope)
		figures[model :: Model] = nil
	end
end

-- Q-zasadzki: a foe's shout in a bubble over its head for CRY_SECONDS, fading out.
local CRY_SECONDS = 2.6
local function cry(model: Instance, key: string)
	if not model:IsA("Model") or not model.Parent then
		return
	end
	local head = (model:FindFirstChild("Head") or model:FindFirstChild("HumanoidRootPart")) :: BasePart?
	if not head then
		return
	end
	local old = model:FindFirstChild("AmbushCry")
	if old then
		old:Destroy()
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = "AmbushCry"
	gui.Adornee = head
	gui.Size = UDim2.fromOffset(240, 44)
	gui.StudsOffsetWorldSpace = Vector3.new(0, 3.4, 0)
	gui.MaxDistance = 110
	gui.LightInfluence = 0
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundColor3 = Theme.Shade
	label.BackgroundTransparency = 0.25
	label.TextColor3 = Theme.Brass.Bright
	label.TextStrokeTransparency = 0.5
	label.TextWrapped = true
	label.TextSize = Theme.TextSize.Body
	label.FontFace = Theme.Fonts.BodyBold
	label.Text = Text.now(key)
	label.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, 6)
	corner.Parent = label
	gui.Parent = model
	task.delay(CRY_SECONDS, function()
		if not gui.Parent then
			return
		end
		local fade =
			TweenService:Create(label, TweenInfo.new(0.4), { TextTransparency = 1, BackgroundTransparency = 1 })
		fade:Play()
		fade.Completed:Wait()
		gui:Destroy()
	end)
end

-- The running shots: when each began and the figure's joints ({ joint = JointPose.NAMES key }).
type Shot = { start: number, joints: { { joint: string, motor: any, rot: CFrame } } }
local shots: { [Model]: Shot } = {}
local ARROW = Color3.fromHex("#E8D9A8")

local function jointsOf(model: Model): { { joint: string, motor: any, rot: CFrame } }
	local out = {}
	for joint, names in JointPose.NAMES do
		for _, name in names do
			local motor = model:FindFirstChild(name, true) :: any
			if motor and motor:IsA("Motor6D") then
				table.insert(out, { joint = joint, motor = motor, rot = motor.C0.Rotation })
			elseif motor and motor:IsA("AnimationConstraint") and motor.Attachment0 then
				table.insert(out, { joint = joint, motor = motor, rot = motor.Attachment0.CFrame.Rotation })
			end
		end
	end
	return out
end

local function shoot(model: Model, foe: Model)
	local old = shots[model]
	local shot: Shot = { start = os.clock(), joints = if old then old.joints else jointsOf(model) }
	shots[model] = shot
	task.delay(AttackPose.timing("bow").hitAt, function()
		local hand = (model:FindFirstChild("LeftHand") or model:FindFirstChild("Head")) :: BasePart?
		if shots[model] == shot and hand and foe.Parent then
			Library.projectile(hand.Position, foe, "arrow", ARROW, { speed = 120 })
		end
	end)
end

-- After the Animator (PreSimulation, as Controllers/AnimationController poses the characters).
local function stepShots()
	local now = os.clock()
	for model, shot in shots do
		local t = now - shot.start
		if not model.Parent or t >= AttackPose.timing("bow").total then
			shots[model] = nil
			continue
		end
		local pose, _, weight = AttackPose.sample("bow", t)
		for _, j in shot.joints do
			local angles = (pose :: any)[j.joint]
			if angles then
				local to = JointPose.transform(j.joint, angles, j.rot, false)
				j.motor.Transform = j.motor.Transform:Lerp(to, weight)
			end
		end
	end
end

function CompanionController.Init(_registry) end

function CompanionController.Start()
	Net.On("AmbushCry", function(model: any, key: any)
		if typeof(model) == "Instance" and type(key) == "string" then
			cry(model, key)
		end
	end)
	Net.On("CompanionShot", function(model: any, foe: any)
		if typeof(model) == "Instance" and typeof(foe) == "Instance" and model:IsA("Model") and foe:IsA("Model") then
			shoot(model, foe)
		end
	end)
	RunService.PreSimulation:Connect(stepShots)
	local world = Workspace:WaitForChild("World")
	local folder = world:WaitForChild("Companions", 120)
	if not folder then
		return
	end
	for _, child in folder:GetChildren() do
		task.spawn(add, child)
	end
	folder.ChildAdded:Connect(function(child)
		task.spawn(add, child)
	end)
	folder.ChildRemoved:Connect(remove)
	RunService.Heartbeat:Connect(function()
		for model, figure in figures do
			local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
			if not root then
				continue
			end
			local velocity = root.AssemblyLinearVelocity
			local walking = Vector3.new(velocity.X, 0, velocity.Z).Magnitude > WALKING_SPEED
			if walking ~= figure.walking then
				figure.walking = walking
				local walk = figure.walk
				if walk then
					if walking then
						walk:Play(0.2)
					else
						walk:Stop(0.2)
					end
				end
			end
		end
	end)
end

return CompanionController
