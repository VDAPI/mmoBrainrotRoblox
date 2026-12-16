--!strict
-- Owner 2026-12-10 ("niech trzeba założyć wędkę i zarzucam normalnie do wody spławik"): the fishing line of every
-- character on this client, drawn from the attributes FishingService sets on the character:
--   FishPhase  "cast": the bobber stays at the rod's tip until the snap of the cast (Logic/FishPose), flies over an
--              arc and lands on FishAt (a splash ring); "wait": it floats there, bobbing; "bite": it dips and jerks
--              (a ring now and then); "reel": it flies back to the tip, a fish of the FishCatch rarity's colour on the
--              hook (0 = an empty hook); nil: no line.
-- The line is a Beam from the rod's tip attachment (Util/RodBuild, built by the server) to the bobber. The rod and the
-- arm poses: Util/RodBuild, Controllers/AnimationController + Logic/FishPose.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Fish = require(ReplicatedStorage.Shared.Data.Fish)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local RodBuild = require(ReplicatedStorage.Shared.Util.RodBuild)
local Sounds = require(script.Parent.Parent.UI.Sounds)

local FishingLookController = {
	Name = "FishingLookController",
	Deps = {},
}

local FOLDER_NAME = "Vaelthorn_Fishing"
local RELEASE = 0.55 -- share of the cast when the bobber leaves the tip (the snap)
local REEL_FLY = 0.6 -- share of the reel the bobber takes to come back

type Line = {
	model: Model,
	bobber: BasePart,
	end0: Attachment,
	beam: Beam,
	fish: BasePart,
	phase: string,
	since: number,
	landed: boolean,
	nextRing: number,
}

local folder: Folder? = nil
local lines: { [Model]: Line } = {}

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

local function look(name: string, shape: Enum.PartType, size: Vector3, color: string): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Shape = shape
	p.Size = size
	p.Color = Color3.fromHex(color)
	p.Material = Enum.Material.SmoothPlastic
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	return p
end

-- A ring spreading on the water at `at`.
local function ring(at: Vector3, size: number)
	local p = look("Splash", Enum.PartType.Cylinder, Vector3.new(0.08, 0.6, 0.6), "#DDF2FF")
	p.Material = Enum.Material.Neon
	p.Transparency = 0.25
	p.CFrame = CFrame.new(at + Vector3.new(0, 0.05, 0)) * CFrame.Angles(0, 0, math.rad(90))
	p.Parent = container()
	local tween = TweenService:Create(p, TweenInfo.new(0.7, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Size = Vector3.new(0.08, size, size),
		Transparency = 1,
	})
	tween.Completed:Connect(function()
		p:Destroy()
	end)
	tween:Play()
end

-- The fish's colour: its rarity's (Data/Fish rarity 1..5), the common grey a little bluer.
local function rarityColor(rarity: number): Color3
	local ok, def = pcall(Rarities.get, math.clamp(math.floor(rarity), 1, 5))
	if ok and def and rarity > 1 then
		return Color3.fromHex(def.hex)
	end
	return Color3.fromHex("#9FB4C0")
end

local function newLine(model: Model, phase: string, now: number): Line
	local bobber = look("Bobber", Enum.PartType.Ball, Vector3.new(0.6, 0.6, 0.6), "#D64A3E")
	local cap = look("Cap", Enum.PartType.Cylinder, Vector3.new(0.35, 0.18, 0.18), "#F4F1E8")
	cap.Anchored = false
	cap.Massless = true
	local weld = Instance.new("Weld")
	weld.Part0 = bobber
	weld.Part1 = cap
	weld.C0 = CFrame.new(0, 0.3, 0) * CFrame.Angles(0, 0, math.rad(90))
	weld.Parent = cap
	cap.Parent = bobber
	local end0 = Instance.new("Attachment")
	end0.Name = "LineEnd"
	end0.Position = Vector3.new(0, 0.45, 0)
	end0.Parent = bobber
	local beam = Instance.new("Beam")
	beam.Name = "Line"
	beam.Attachment1 = end0
	beam.Width0 = 0.04
	beam.Width1 = 0.04
	beam.FaceCamera = true
	beam.Segments = 2
	beam.Color = ColorSequence.new(Color3.fromHex("#EDEDED"))
	beam.Transparency = NumberSequence.new(0.15)
	beam.LightInfluence = 0.3
	beam.Parent = bobber
	-- the fish on the hook while reeling: a body and a tail
	local fish = look("Fish", Enum.PartType.Ball, Vector3.new(0.5, 0.55, 1.3), "#9FB4C0")
	fish.Transparency = 1
	local tail = look("Tail", Enum.PartType.Block, Vector3.new(0.08, 0.5, 0.45), "#9FB4C0")
	tail.Anchored = false
	tail.Massless = true
	tail.Transparency = 1
	local tailWeld = Instance.new("Weld")
	tailWeld.Part0 = fish
	tailWeld.Part1 = tail
	tailWeld.C0 = CFrame.new(0, 0, 0.8)
	tailWeld.Parent = tail
	tail.Parent = fish
	local parent = container()
	bobber.Parent = parent
	fish.Parent = parent
	return {
		model = model,
		bobber = bobber,
		end0 = end0,
		beam = beam,
		fish = fish,
		phase = phase,
		since = now,
		landed = false,
		nextRing = 0,
	}
end

local function dropLine(model: Model)
	local line = lines[model]
	if line then
		lines[model] = nil
		line.bobber:Destroy()
		line.fish:Destroy()
	end
end

local function smooth(x: number): number
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

-- The rod's tip in the world (the right hand without the rod yet), or nil.
local function tipOf(model: Model): (Vector3?, Attachment?)
	local rod = model:FindFirstChild(RodBuild.NAME)
	local tip = rod and rod:FindFirstChild(RodBuild.TIP)
	if tip and tip:IsA("Attachment") then
		return tip.WorldPosition, tip
	end
	local hand = model:FindFirstChild("RightHand") or model:FindFirstChild("Right Arm")
	return if hand and hand:IsA("BasePart") then hand.Position else nil, nil
end

local function setFish(line: Line, visible: boolean, color: Color3?)
	local t = if visible then 0 else 1
	line.fish.Transparency = t
	local tail = line.fish:FindFirstChild("Tail")
	if tail and tail:IsA("BasePart") then
		tail.Transparency = t
		if color then
			tail.Color = color
		end
	end
	if color then
		line.fish.Color = color
	end
end

local function stepLine(model: Model, now: number)
	local phase = model:GetAttribute("FishPhase")
	local at = model:GetAttribute("FishAt")
	if type(phase) ~= "string" or typeof(at) ~= "Vector3" or not model.Parent then
		dropLine(model)
		return
	end
	local line = lines[model]
	if not line then
		line = newLine(model, phase, now)
		lines[model] = line
	elseif line.phase ~= phase then
		line.phase = phase
		line.since = now
		if phase == "bite" then
			ring(at, 3.5)
			line.nextRing = now + 0.9
		end
	end
	local tipPos, tip = tipOf(model)
	if not tipPos then
		return
	end
	line.beam.Attachment0 = tip
	line.beam.Enabled = tip ~= nil
	local t = now - line.since
	local pos: Vector3
	local fishOn = false
	if phase == "cast" then
		local release, land = Fish.CAST_SECONDS * RELEASE, Fish.CAST_SECONDS * Fish.CAST_LAND
		if t < release then
			pos = tipPos - Vector3.new(0, 0.4, 0)
		elseif t < land then
			local u = (t - release) / (land - release)
			pos = tipPos:Lerp(at, u) + Vector3.new(0, 5 * math.sin(math.pi * u), 0)
		else
			pos = at
			if not line.landed then
				line.landed = true
				ring(at, 4)
			end
		end
	elseif phase == "wait" then
		line.landed = true
		pos = at + Vector3.new(0, 0.12 * math.sin(t * 2.4), 0)
	elseif phase == "bite" then
		pos = at + Vector3.new(0.15 * math.sin(t * 11), -0.45 * math.abs(math.sin(t * 8)), 0.15 * math.cos(t * 9))
		if now >= line.nextRing then
			line.nextRing = now + 0.8
			ring(at, 2.5)
		end
	else -- reel
		local u = smooth(t / (Fish.REEL_SECONDS * REEL_FLY))
		local home = tipPos - Vector3.new(0, 1.6, 0)
		pos = at:Lerp(home, u) + Vector3.new(0, 3 * math.sin(math.pi * u), 0)
		local rarity = model:GetAttribute("FishCatch")
		fishOn = type(rarity) == "number" and rarity > 0
		if fishOn and not line.fish:GetAttribute("Set") then
			line.fish:SetAttribute("Set", true)
			setFish(line, true, rarityColor(rarity :: number))
			ring(at, 3)
		end
	end
	if not fishOn and line.fish.Transparency < 1 then
		line.fish:SetAttribute("Set", nil)
		setFish(line, false, nil)
	end
	line.bobber.CFrame = CFrame.new(pos)
	if fishOn then
		-- hangs under the bobber, nose up, wriggling
		local wriggle = math.sin(now * 14) * 0.5
		line.fish.CFrame = CFrame.new(pos - Vector3.new(0, 1, 0)) * CFrame.Angles(math.rad(-80), wriggle, 0)
	end
end

local function step()
	local now = os.clock()
	local seen: { [Model]: boolean } = {}
	for _, player in Players:GetPlayers() do
		local model = player.Character
		if model and model:GetAttribute("FishPhase") ~= nil then
			seen[model] = true
			stepLine(model, now)
		end
	end
	for model in lines do
		if not seen[model] then
			dropLine(model)
		end
	end
end

-- The local player's cast: a swish of the line at the snap; audit R01 P2: the bobber's splash when it settles and the
-- reel when the catch comes in (fish.*; the bite and the catch are GatherController's ui.fish.*).
local function watchOwn(model: Model)
	local last: any = nil
	model:GetAttributeChangedSignal("FishPhase"):Connect(function()
		local phase = model:GetAttribute("FishPhase")
		if phase == "cast" then
			task.delay(Fish.CAST_SECONDS * RELEASE - 0.05, function()
				if model:GetAttribute("FishPhase") == "cast" then
					Sounds.key("fish.cast", 0.7)
				end
			end)
		elseif phase == "wait" and last == "cast" then
			Sounds.key("fish.splash")
		elseif phase == "reel" then
			Sounds.key("fish.reel")
		end
		last = phase
	end)
end

function FishingLookController.Init() end

function FishingLookController.Start()
	RunService.RenderStepped:Connect(function()
		local ok, err = pcall(step :: any)
		if not ok then
			warn("[FishingLook] " .. tostring(err))
		end
	end)
	local own = Players.LocalPlayer
	if own.Character then
		watchOwn(own.Character)
	end
	own.CharacterAdded:Connect(watchOwn)
end

return FishingLookController
