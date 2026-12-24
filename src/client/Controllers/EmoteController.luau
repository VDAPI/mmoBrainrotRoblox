--!strict
-- Emotes (S123, DESIGN-17 §4), client side. Every client watches the attribute Emote = "<emoteId>:<n>" on the models
-- of all players (EmoteService sets it) and plays the motion (AnimationController.Emote); a cleared attribute stops it.
-- A looping emote ends when its character moves or jumps (the root's speed, Logic/EmoteClip.moving, the same on every
-- client); so does an emote playing a clip (2026-11-01: Roblox's R15 wave, point, cheer), whose tracks every
-- character loads ahead (AnimationController.WarmEmotes);
-- a new value of the attribute plays again even for the same emote (the counter n); a value present when a model is
-- first seen plays nothing (it may be long over). The emote wheel
-- (UI/Screens/EmoteWheel) opens with the key of Data/Keybinds "emote_wheel" (T) and the HUD button (Toggle); a
-- choice asks the server (PlayEmote) and closes the wheel. The wheel dims everything while the character is dead,
-- riding or casting (combat and the cooldown only the server knows: its answer is a toast).
-- 2026-12-12: an emote with `fx` (Data/Emotes) floats its glyph up over the head while it plays (near the camera only).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local EmoteClip = require(ReplicatedStorage.Shared.Logic.EmoteClip)
local Emotes = require(ReplicatedStorage.Shared.Data.Emotes)
local EmoteWheel = require(script.Parent.Parent.UI.Screens.EmoteWheel)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UI.UiArtState)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local State = require(script.Parent.Parent.UI.State)

local EmoteController = {
	Name = "EmoteController",
	Deps = { "UIController", "AnimationController" },
}

local ATTRIBUTE = "Emote"
local CHECK_EVERY = 0.1

local UIController: any
local AnimationController: any

local scope = Fusion.scoped(Fusion)
local wheelScope: Fusion.Scope<typeof(Fusion)>? = nil
local playing: { [Model]: boolean } = {}
local watched: { [Model]: RBXScriptConnection } = {}

local hp = State.Value({ "character", "hp" })
local channel = State.Value({ "skills", "channel" })
local mountTick = scope:Value(0) -- bumped when the own model's Mount attribute changes

-- Why an emote cannot start now on this client (nil = it may; the server decides the rest).
local blocked = scope:Computed(function(use): string?
	use(mountTick)
	local value = use(hp)
	if type(value) == "number" and value <= 0 then
		return "emote.error.dead"
	end
	local model = Players.LocalPlayer.Character
	if model and model:GetAttribute("Mount") ~= nil then
		return "emote.error.riding"
	end
	if use(channel) ~= nil then
		return "emote.error.casting"
	end
	return nil
end)

local FX_RANGE = 90 -- studs from the camera: farther emotes float no glyphs
local FX_RISE = 2.4 -- studs a glyph floats up
local FX_SECONDS = 1.6
local fxTokens: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any
local fxRandom = Random.new()

-- One glyph rising over the head and fading out.
local function floatGlyph(model: Model, fx: Emotes.Fx)
	local head = model:FindFirstChild("Head")
	local camera = workspace.CurrentCamera
	if not (head and head:IsA("BasePart")) or not camera then
		return
	end
	if (camera.CFrame.Position - head.Position).Magnitude > FX_RANGE then
		return
	end
	local size = fx.size or 1.2
	local start = Vector3.new(fxRandom:NextNumber(-0.7, 0.7), 1.3, fxRandom:NextNumber(-0.3, 0.3))
	local gui = Instance.new("BillboardGui")
	gui.Name = "EmoteFx"
	gui.Size = UDim2.fromScale(size, size)
	gui.StudsOffsetWorldSpace = start
	gui.LightInfluence = 0
	gui.MaxDistance = FX_RANGE
	gui.ResetOnSpawn = false
	gui.Adornee = head
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Text = fx.glyph
	label.TextScaled = true
	label.TextColor3 = Color3.fromHex(fx.color)
	label.TextStrokeTransparency = 0.7
	label.Parent = gui
	local picture = UiArtState.decorate(label, UiArt.hudIcon(`fx_{fx.art}`))
	local pop = Instance.new("UIScale")
	pop.Scale = 0.3
	pop.Parent = label
	gui.Parent = head
	local drift = Vector3.new(fxRandom:NextNumber(-0.4, 0.4), FX_RISE, 0)
	TweenService:Create(pop, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	TweenService:Create(gui, TweenInfo.new(FX_SECONDS, Enum.EasingStyle.Sine, Enum.EasingDirection.Out), {
		StudsOffsetWorldSpace = start + drift,
	}):Play()
	TweenService:Create(
		label,
		TweenInfo.new(FX_SECONDS * 0.5, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, FX_SECONDS * 0.5),
		{ TextTransparency = 1, TextStrokeTransparency = 1 }
	):Play()
	TweenService:Create(
		picture,
		TweenInfo.new(FX_SECONDS * 0.5, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, FX_SECONDS * 0.5),
		{ ImageTransparency = 1 }
	):Play()
	task.delay(FX_SECONDS + 0.1, function()
		gui:Destroy()
	end)
end

-- Floats an emote's glyphs while it plays on `model` (a new emote of the model ends the old one's glyphs).
local function playFx(model: Model, emoteId: string)
	local token = (fxTokens[model] or 0) + 1
	fxTokens[model] = token
	local emote = Emotes.get(emoteId)
	local fx = emote and emote.fx
	if not fx then
		return
	end
	task.spawn(function()
		task.wait(fx.from)
		local n = 0
		while fxTokens[model] == token and model.Parent and AnimationController.IsEmoting(model) do
			floatGlyph(model, fx)
			n += 1
			if fx.count and n >= fx.count then
				break
			end
			task.wait(fx.every)
		end
	end)
end

local function emoteOf(value: any): string?
	if type(value) ~= "string" then
		return nil
	end
	local id = string.match(value, "^([%w_]+):%d+$")
	return if id and Emotes.get(id) then id else nil
end

local function onAttribute(model: Model)
	local id = emoteOf(model:GetAttribute(ATTRIBUTE))
	if id then
		if AnimationController.Emote(model, id) then
			playing[model] = true
			playFx(model, id)
		end
	elseif playing[model] then
		playing[model] = nil
		AnimationController.StopEmote(model)
	end
end

local function watch(model: Model)
	if watched[model] then
		return
	end
	watched[model] = model:GetAttributeChangedSignal(ATTRIBUTE):Connect(function()
		onAttribute(model)
	end)
	AnimationController.WarmEmotes(model)
	model.Destroying:Connect(function()
		local connection = watched[model]
		watched[model] = nil
		playing[model] = nil
		if connection then
			connection:Disconnect()
		end
	end)
	if Players.LocalPlayer.Character == model then
		model:GetAttributeChangedSignal("Mount"):Connect(function()
			mountTick:set(Fusion.peek(mountTick) + 1)
		end)
	end
	-- A value already there on first sight is not played: the server leaves it set after the emote ends (a finished
	-- gesture, a loop its player walked out of), so a newcomer or a model streamed in would replay a stale one.
end

local function onPlayer(player: Player)
	if player.Character then
		watch(player.Character)
	end
	player.CharacterAdded:Connect(watch)
end

-- A looping emote (and an emote clip) ends when its character walks away; a finished one is forgotten.
local function checkMoving()
	for model in playing do
		if not AnimationController.IsEmoting(model) then
			playing[model] = nil
			continue
		end
		local root = model:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") then
			local v = root.AssemblyLinearVelocity
			if EmoteClip.moving(v.X, v.Y, v.Z) then
				playing[model] = nil
				AnimationController.EndEmote(model)
			end
		end
	end
end

function EmoteController.Close()
	if wheelScope then
		Fusion.doCleanup(wheelScope)
		wheelScope = nil
	end
end

-- Asks the server to play an emote cosmetic (the wheel and anything else).
function EmoteController.Play(cosmeticId: string)
	EmoteController.Close()
	task.spawn(function()
		local ok, err = Net.Invoke("PlayEmote", cosmeticId)
		if not ok then
			NetCall.fail(err)
		end
	end)
end

-- Opens the emote wheel, or closes it when open.
function EmoteController.Toggle()
	if wheelScope then
		EmoteController.Close()
		return
	end
	if State.Get({ "session", "phase" }) ~= "playing" then
		return
	end
	local s = UIController.Scope:innerScope()
	wheelScope = s
	EmoteWheel(s, {
		Play = EmoteController.Play,
		Close = EmoteController.Close,
		Blocked = blocked,
	}).Parent =
		UIController.GetLayer("Windows")
end

function EmoteController.Init(registry: any)
	UIController = registry.Get("UIController")
	AnimationController = registry.Get("AnimationController")
end

function EmoteController.Start()
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
	Players.PlayerAdded:Connect(onPlayer)
	local elapsed = 0
	RunService.Heartbeat:Connect(function(dt: number)
		elapsed += dt
		if elapsed >= CHECK_EVERY then
			elapsed = 0
			checkMoving()
		end
	end)
	UserInputService.InputBegan:Connect(function(input, processed)
		if processed or input.UserInputType ~= Enum.UserInputType.Keyboard then
			return
		end
		if Keybinds.is(input.KeyCode, "emote_wheel") then
			EmoteController.Toggle()
		elseif input.KeyCode == Enum.KeyCode.Escape and wheelScope then
			EmoteController.Close()
		end
	end)
	-- the wheel never outlives the game screen (character select)
	scope:Observer(State.Value({ "session", "phase" })):onChange(function()
		EmoteController.Close()
	end)
end

return EmoteController
