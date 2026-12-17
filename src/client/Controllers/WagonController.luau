--!strict
-- Open world S2 (Data/Outposts, WagonService): the wagon ride's fade. While the server's travel channel carries the
-- wagon's label (`travel` = { endsAt, duration, label = "wagon.channel" }, TravelService.Ride) the screen darkens to
-- black by its end (Data/Outposts.FADE_SECONDS, 3 s; the cast bar shows the same channel); then the teleport's loading
-- screen (MapTransition) takes over and the black lifts; a cancelled ride (moving, a hit) lifts it the same way. Nothing runs
-- outside the prototype: no wagon service exists there. The map thread may replace this with its own travel window.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local State = require(script.Parent.Parent.UI.State)

local WagonController = {
	Name = "WagonController",
	Deps = {},
}

local LABEL = "wagon.channel"
local HOLD = 0.5 -- the black stays this long after the channel ends (the loading screen comes up under it)
local LIFT = 0.4 -- then fades out over this
local DISPLAY_ORDER = 40

local scope = Fusion.scoped(Fusion)
local frame: Frame? = nil
local tween: Tween? = nil
local riding = false
local token = 0

local function overlay(): Frame
	if frame and frame.Parent then
		return frame
	end
	local gui = Instance.new("ScreenGui")
	gui.Name = "WagonFade"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = DISPLAY_ORDER
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	local black = Instance.new("Frame")
	black.Size = UDim2.fromScale(1, 1)
	black.BackgroundColor3 = Color3.new(0, 0, 0)
	black.BackgroundTransparency = 1
	black.BorderSizePixel = 0
	black.Active = false
	black.Parent = gui
	frame = black
	return black
end

local function fadeTo(transparency: number, seconds: number)
	local black = overlay()
	if tween then
		tween:Cancel()
	end
	local t = TweenService:Create(
		black,
		TweenInfo.new(math.max(seconds, 0), Enum.EasingStyle.Sine, Enum.EasingDirection.In),
		{ BackgroundTransparency = transparency }
	)
	tween = t
	t:Play()
end

local function onTravel(value: any)
	local wagon = type(value) == "table" and value.label == LABEL and type(value.endsAt) == "number"
	token += 1
	if wagon then
		riding = true
		fadeTo(0, value.endsAt - Workspace:GetServerTimeNow())
		return
	end
	if not riding then
		return
	end
	riding = false
	local mine = token
	task.delay(HOLD, function()
		if mine == token then
			fadeTo(1, LIFT)
		end
	end)
end

function WagonController.Init(_registry: any) end

function WagonController.Start()
	local travel = State.Value({ "travel" })
	scope:Observer(travel):onChange(function()
		onTravel(Fusion.peek(travel))
	end)
end

return WagonController
