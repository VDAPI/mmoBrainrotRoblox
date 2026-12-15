--!strict
-- Owner 2026-12-15 (audit R01 zbieranie P3): how gathering looks on every character on this client, from the
-- attributes Services/GatherService sets while a player gathers (GatherAct "ore" | "herb", GatherTime seconds,
-- GatherKind node kind, GatherAt the node's point):
--   ore   the pickaxe (Util/PickBuild, built by the server) swings Logic/GatherPose.SWINGS times; every blow throws
--         rock chips, a few sparks of the ore's colour and a puff of dust off the rock, with the stone sound;
--   herb  the character kneels, tugs at the plant and pulls it up: leaves and a few petals fly, with a rustle.
-- The motion plays through AnimationController.Gesture (like an emote: an attack or a skill replaces it); an
-- interrupted gather stops it at once. Haul: the piece of ore or the sprig flying from the node into our hands when
-- our gather succeeded (Controllers/GatherController).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local GatherNodes = require(ReplicatedStorage.Shared.Data.GatherNodes)
local GatherPose = require(ReplicatedStorage.Shared.Logic.GatherPose)
local PickBuild = require(ReplicatedStorage.Shared.Util.PickBuild)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local Textures = require(script.Parent.Parent.Vfx.Textures)

local GatherLookController = {
	Name = "GatherLookController",
	Deps = { "AnimationController", "SfxController" },
}

local AnimationController: any
local SfxController: any

local FOLDER_NAME = "Vaelthorn_GatherFx"
local EFFECT_RANGE = 120 -- studs from the camera: farther gathers play the motion only

type Play = { token: number, started: number, duration: number }
local plays: { [Model]: Play } = {}
local tokenCounter = 0
local folder: Folder? = nil

local function container(): Folder
	if folder and folder.Parent then
		return folder
	end
	local f = Instance.new("Folder")
	f.Name = FOLDER_NAME
	f.Parent = Workspace
	folder = f
	return f
end

local function near(at: Vector3): boolean
	local camera = Workspace.CurrentCamera
	return camera ~= nil and (camera.CFrame.Position - at).Magnitude <= EFFECT_RANGE
end

-- A one-shot burst of `count` particles at `at` (an invisible anchored holder that goes away after `life`).
type Burst = {
	texture: string,
	color: Color3,
	count: number,
	size: { number }, -- start, end (studs)
	life: { number },
	speed: { number },
	spread: number, -- degrees
	up: Vector3, -- the burst's direction
	gravity: number, -- studs/s² downwards
	glow: number?, -- LightEmission (nil: the texture's)
	spin: boolean?,
}
local function burst(at: Vector3, b: Burst)
	local holder = Instance.new("Part")
	holder.Name = "Burst"
	holder.Anchored = true
	holder.CanCollide = false
	holder.CanQuery = false
	holder.CanTouch = false
	holder.Transparency = 1
	holder.Size = Vector3.new(0.2, 0.2, 0.2)
	-- the emitter shoots along its +Y: turned to `up` (straight up needs no turn)
	local dir = b.up.Unit
	holder.CFrame = if math.abs(dir.Y) > 0.99
		then CFrame.new(at)
		else CFrame.lookAt(at, at + dir) * CFrame.Angles(math.rad(-90), 0, 0)
	local e = Instance.new("ParticleEmitter")
	e.Enabled = false
	e.Rate = 0
	e.Lifetime = NumberRange.new(b.life[1], b.life[2])
	e.Speed = NumberRange.new(b.speed[1], b.speed[2])
	e.SpreadAngle = Vector2.new(b.spread, b.spread)
	e.Acceleration = Vector3.new(0, -b.gravity, 0)
	e.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, b.size[1]),
		NumberSequenceKeypoint.new(1, b.size[2]),
	})
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0),
		NumberSequenceKeypoint.new(0.7, 0.1),
		NumberSequenceKeypoint.new(1, 1),
	})
	e.Color = ColorSequence.new(b.color)
	if b.spin then
		e.Rotation = NumberRange.new(0, 360)
		e.RotSpeed = NumberRange.new(-260, 260)
	end
	e.Drag = 1.5
	if not Textures.particle(e, b.texture, b.glow) then
		Textures.plainParticle(e)
	end
	e.Parent = holder
	holder.Parent = container()
	e:Emit(b.count)
	task.delay(b.life[2] + 0.2, function()
		holder:Destroy()
	end)
end

local function hex(color: string): Color3
	return Color3.fromHex(color)
end

-- Where a blow lands: the pickaxe's point when it is there, else the node's side facing the character.
local function blowPoint(model: Model, at: Vector3): Vector3
	local pick = model:FindFirstChild(PickBuild.NAME)
	local tip = pick and pick:FindFirstChild(PickBuild.TIP)
	if tip and tip:IsA("Attachment") then
		return tip.WorldPosition
	end
	local root = model:FindFirstChild("HumanoidRootPart")
	local toward = if root and root:IsA("BasePart") then (root.Position - at) * Vector3.new(1, 0, 1) else Vector3.zero
	local side = if toward.Magnitude > 0.1 then toward.Unit * 1.2 else Vector3.zero
	return at + side + Vector3.new(0, 0.8, 0)
end

local function outward(model: Model, at: Vector3): Vector3
	local root = model:FindFirstChild("HumanoidRootPart")
	local toward = if root and root:IsA("BasePart") then (root.Position - at) * Vector3.new(1, 0, 1) else Vector3.zero
	return (if toward.Magnitude > 0.1 then toward.Unit else Vector3.zero) + Vector3.new(0, 1.4, 0)
end

local function blow(model: Model, kind: GatherNodes.NodeKind, at: Vector3)
	local point = blowPoint(model, at)
	SfxController.Play("gather.ore", point, SfxController.WhoOf(model))
	if not near(point) then
		return
	end
	local up = outward(model, at)
	burst(point, {
		texture = "debris",
		color = hex(kind.look.color),
		count = 7,
		size = { 0.32, 0.18 },
		life = { 0.45, 0.8 },
		speed = { 9, 15 },
		spread = 50,
		up = up,
		gravity = 55,
		spin = true,
	})
	burst(point, {
		texture = "spark",
		color = hex(kind.look.accent),
		count = 4,
		size = { 0.35, 0 },
		life = { 0.2, 0.4 },
		speed = { 7, 12 },
		spread = 60,
		up = up,
		gravity = 20,
		glow = 1,
	})
	burst(point, {
		texture = "dust",
		color = hex("#9C9488"),
		count = 2,
		size = { 0.9, 2 },
		life = { 0.6, 0.9 },
		speed = { 1, 2.5 },
		spread = 40,
		up = up,
		gravity = -1,
	})
end

local function pull(model: Model, kind: GatherNodes.NodeKind, at: Vector3)
	local point = at + Vector3.new(0, 0.9, 0)
	SfxController.Play("gather.herb", point, SfxController.WhoOf(model))
	if not near(point) then
		return
	end
	local up = Vector3.new(0, 1, 0)
	burst(point, {
		texture = "leaf",
		color = hex(kind.look.color),
		count = 6,
		size = { 0.45, 0.3 },
		life = { 0.7, 1.2 },
		speed = { 4, 8 },
		spread = 55,
		up = up,
		gravity = 9,
		spin = true,
	})
	burst(point, {
		texture = "leaf",
		color = hex(kind.look.accent),
		count = 3,
		size = { 0.35, 0.2 },
		life = { 0.6, 1 },
		speed = { 3, 6 },
		spread = 60,
		up = up,
		gravity = 8,
		spin = true,
	})
	burst(at + Vector3.new(0, 0.2, 0), {
		texture = "dust",
		color = hex("#7A6A50"),
		count = 2,
		size = { 0.6, 1.4 },
		life = { 0.5, 0.8 },
		speed = { 1, 2 },
		spread = 50,
		up = up,
		gravity = -0.5,
	})
end

local function onAct(model: Model)
	local act = model:GetAttribute("GatherAct")
	local current = plays[model]
	if type(act) ~= "string" then
		plays[model] = nil
		if current and os.clock() - current.started < current.duration - 0.15 then
			AnimationController.StopEmote(model) -- interrupted: the swing stops with it
		end
		return
	end
	local duration = model:GetAttribute("GatherTime")
	local kindId = model:GetAttribute("GatherKind")
	local at = model:GetAttribute("GatherAt")
	local kind = if type(kindId) == "string" then GatherNodes.get(kindId) else nil
	if type(duration) ~= "number" or not kind or typeof(at) ~= "Vector3" then
		return
	end
	local motion = GatherPose.motion(act, duration)
	if not motion then
		return
	end
	tokenCounter += 1
	local token = tokenCounter
	plays[model] = { token = token, started = os.clock(), duration = duration }
	AnimationController.Gesture(model, motion)
	local function still(): boolean
		local p = plays[model]
		return p ~= nil and p.token == token and model.Parent ~= nil
	end
	local point: Vector3 = at
	if act == "ore" then
		for _, t in GatherPose.strikes(duration) do
			task.delay(t, function()
				if still() then
					blow(model, kind, point)
					if model == Players.LocalPlayer.Character then
						Sounds.play("mine") -- audit R01 dzwieki P2: the pickaxe on rock (gather.mine)
					end
				end
			end)
		end
	else
		task.delay(GatherPose.pull(duration), function()
			if still() then
				pull(model, kind, point)
				if model == Players.LocalPlayer.Character then
					Sounds.play("herb") -- audit R01 dzwieki P2: plucking (gather.herb)
				end
			end
		end)
	end
end

local function watch(model: Model)
	model:GetAttributeChangedSignal("GatherAct"):Connect(function()
		onAct(model)
	end)
	if model:GetAttribute("GatherAct") ~= nil then
		task.defer(onAct, model)
	end
	model.AncestryChanged:Connect(function()
		if not model.Parent then
			plays[model] = nil
		end
	end)
end

local function onPlayer(player: Player)
	if player.Character then
		watch(player.Character)
	end
	player.CharacterAdded:Connect(watch)
end

-- Our gather succeeded at `model` (a node): a piece of ore (or a sprig) flies from it into our hands.
function GatherLookController.Haul(model: Model, kind: GatherNodes.NodeKind)
	local character = Players.LocalPlayer.Character
	local found = character and character:FindFirstChild("HumanoidRootPart")
	local anchor = model.PrimaryPart
	if not found or not found:IsA("BasePart") or not anchor then
		return
	end
	local root: BasePart = found
	local from = anchor.Position + Vector3.new(0, 1, 0)
	local p = Instance.new("Part")
	p.Name = "Haul"
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	if kind.category == "ore" then
		p.Shape = Enum.PartType.Block
		p.Size = Vector3.new(0.55, 0.45, 0.5)
		p.Color = hex(kind.look.accent)
		p.Material = Enum.Material.Metal
	else
		p.Shape = Enum.PartType.Ball
		p.Size = Vector3.new(0.5, 0.5, 0.5)
		p.Color = hex(kind.look.accent)
		p.Material = Enum.Material.SmoothPlastic
	end
	p.CFrame = CFrame.new(from)
	p.Parent = container()
	local glow = Instance.new("PointLight")
	glow.Color = p.Color
	glow.Brightness = 0.8
	glow.Range = 5
	glow.Shadows = false
	glow.Parent = p
	-- an arc: up from the node, then into the chest, spinning and shrinking
	local seconds = 0.55
	local started = os.clock()
	task.spawn(function()
		while p.Parent do
			local u = math.clamp((os.clock() - started) / seconds, 0, 1)
			local to = root.Position + Vector3.new(0, 0.6, 0)
			local mid = (from + to) / 2 + Vector3.new(0, 3, 0)
			local a = from:Lerp(mid, u)
			local b = mid:Lerp(to, u)
			local spin = CFrame.Angles(u * 9, u * 6, 0)
			p.CFrame = CFrame.new(a:Lerp(b, u)) * spin
			if u >= 1 then
				break
			end
			task.wait()
		end
		local fade = TweenService:Create(p, TweenInfo.new(0.12), { Size = Vector3.new(0.05, 0.05, 0.05) })
		fade:Play()
		fade.Completed:Wait()
		p:Destroy()
	end)
end

function GatherLookController.Init(registry: any)
	AnimationController = registry.Get("AnimationController")
	SfxController = registry.Get("SfxController")
end

function GatherLookController.Start()
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
	Players.PlayerAdded:Connect(onPlayer)
end

return GatherLookController
