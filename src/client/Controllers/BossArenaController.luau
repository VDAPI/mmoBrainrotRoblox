--!strict
-- Boss arena signs that the server's boss scripts drive by attributes (audit lochy 2026-12-15):
--   * Vaelgrath's frost storm: three chill marks over every character with the attribute Chill (1-3; the third one is
--     the freezing blow, Entities/BossScripts/vaelgrath),
--   * the Thorn of Vael: while the fallen dragon's model has FinisherUntil (server time) ahead, a prompt on it ("Drive
--     the Thorn") sends Net BossFinisher.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local BossTuning = require(ReplicatedStorage.Shared.Data.BossTuning)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Net = require(ReplicatedStorage.Shared.Net)
local Text = require(script.Parent.Parent.UI.Text)

local BossArenaController = {
	Name = "BossArenaController",
	Deps = {},
}

local PIPS = 3
local PIP_ON = Color3.fromHex("#8FD8FF")
local PIP_LAST = Color3.fromHex("#FFFFFF")
local PIP_OFF = Color3.fromHex("#2A3440")
local BAR = "VaelthornChill"
local PROMPT = "VaelthornThorn"
local POLL = 0.25

-- Chill marks ----------------------------------------------------------------------------------------------------------

local function chillBar(character: Model): BillboardGui?
	local root = character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return nil
	end
	local existing = root:FindFirstChild(BAR)
	if existing and existing:IsA("BillboardGui") then
		return existing
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = BAR
	gui.Size = UDim2.fromOffset(PIPS * 26, 22)
	gui.StudsOffset = Vector3.new(0, 4.2, 0)
	gui.AlwaysOnTop = true
	gui.MaxDistance = 120
	gui.Adornee = root
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	layout.Padding = UDim.new(0, 4)
	layout.Parent = gui
	for i = 1, PIPS do
		local pip = Instance.new("Frame")
		pip.Name = `Pip{i}`
		pip.Size = UDim2.fromOffset(20, 20)
		pip.Rotation = 45
		pip.BorderSizePixel = 0
		pip.BackgroundColor3 = PIP_OFF
		pip.LayoutOrder = i
		local stroke = Instance.new("UIStroke")
		stroke.Color = PIP_ON
		stroke.Thickness = 2
		stroke.Parent = pip
		pip.Parent = gui
	end
	gui.Parent = root
	return gui
end

local function paintChill(character: Model)
	local marks = character:GetAttribute("Chill")
	local n = if type(marks) == "number" then math.clamp(math.floor(marks), 0, PIPS) else 0
	local root = character:FindFirstChild("HumanoidRootPart")
	if n == 0 then
		local gui = root and root:FindFirstChild(BAR)
		if gui then
			gui:Destroy()
		end
		return
	end
	local gui = chillBar(character)
	if not gui then
		return
	end
	for i = 1, PIPS do
		local pip = gui:FindFirstChild(`Pip{i}`)
		if pip and pip:IsA("Frame") then
			pip.BackgroundColor3 = if i > n then PIP_OFF elseif i == PIPS then PIP_LAST else PIP_ON
		end
	end
end

local function watchCharacter(character: Model)
	paintChill(character)
	character:GetAttributeChangedSignal("Chill"):Connect(function()
		paintChill(character)
	end)
end

local function watchPlayer(player: Player)
	if player.Character then
		watchCharacter(player.Character)
	end
	player.CharacterAdded:Connect(watchCharacter)
end

-- The Thorn ------------------------------------------------------------------------------------------------------------

local function open(model: Model): boolean
	local untilAt = model:GetAttribute("FinisherUntil")
	return type(untilAt) == "number" and Workspace:GetServerTimeNow() < untilAt
end

local function thornPrompt(model: Model)
	local root = model:FindFirstChild("HumanoidRootPart") or model.PrimaryPart
	if not root or not root:IsA("BasePart") then
		return
	end
	local prompt = root:FindFirstChild(PROMPT)
	if open(model) then
		if not prompt then
			local new = Instance.new("ProximityPrompt")
			new.Name = PROMPT
			Keybinds.bindPrompt(new, "interact")
			new.HoldDuration = 0
			new.RequiresLineOfSight = false
			new.MaxActivationDistance = BossTuning.thorn.range
			new.ActionText = Text.now("boss.vaelgrath.thorn")
			new.ObjectText = Text.now("boss.vaelgrath.thornObject")
			new.Triggered:Connect(function()
				Net.Send("BossFinisher")
			end)
			new.Parent = root
		end
	elseif prompt then
		prompt:Destroy()
	end
end

local function pollThorns()
	local monsters = Workspace:FindFirstChild("Monsters")
	if not monsters then
		return
	end
	for _, model in monsters:GetChildren() do
		if model:IsA("Model") and model:GetAttribute("FinisherUntil") ~= nil then
			thornPrompt(model)
		elseif model:IsA("Model") then
			local root = model:FindFirstChild("HumanoidRootPart") or model.PrimaryPart
			local prompt = root and root:FindFirstChild(PROMPT)
			if prompt then
				prompt:Destroy()
			end
		end
	end
end

function BossArenaController.Init(_registry) end

function BossArenaController.Start()
	for _, player in Players:GetPlayers() do
		watchPlayer(player)
	end
	Players.PlayerAdded:Connect(watchPlayer)
	local acc = 0
	RunService.Heartbeat:Connect(function(dt)
		acc += dt
		if acc < POLL then
			return
		end
		acc = 0
		pollThorns()
	end)
end

return BossArenaController
