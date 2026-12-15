--!strict
-- start-R02 (owner 2026-12-15, audit "pierwsza godzina" P5): the moment of a level gift (Data/Tutorial.GIFTS `moment`,
-- the server's LevelGift event). "skills" (level 3, the first skill): a pulsing brass outline over the HUD's skills
-- button (on a phone the drawer's button while the drawer is shut) until the skills window opens or SHOW seconds pass.
-- It never takes a click and covers nothing (only a frame around the button); no window opens by itself.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Net = require(ReplicatedStorage.Shared.Net)
local Theme = require(script.Parent.Parent.UI.Theme)

local LevelGiftController = {
	Name = "LevelGiftController",
	Deps = { "WindowManager" },
}

local WindowManager: any

local SHOW = 25 -- seconds the outline waits for the player at most
local PAD = 6 -- px around the button
local PULSE_SPEED = 4 -- rad/s
local BUTTON = "skills" -- the HUD menu button (Screens/Hud: Name = the window id)
local DRAWER = "MenuToggle" -- the phone drawer's button (Logic/Tutorial.DRAWER)

local frame: Frame? = nil
local stroke: UIStroke? = nil
local untilAt = 0
local running = false

local function visible(object: GuiObject): boolean
	local node: Instance? = object
	while node do
		if node:IsA("GuiObject") and not node.Visible then
			return false
		end
		if node:IsA("LayerCollector") then
			return node.Enabled
		end
		node = node.Parent
	end
	return false
end

-- The first shown GuiObject named `name` in the player's screens (nil: none shown).
local function find(name: string): GuiObject?
	local playerGui = Players.LocalPlayer:FindFirstChildOfClass("PlayerGui")
	if not playerGui then
		return nil
	end
	for _, object in playerGui:GetDescendants() do
		if object.Name == name and object:IsA("GuiObject") and object ~= frame and visible(object) then
			return object
		end
	end
	return nil
end

-- The outline lives in the target button's own ScreenGui (no screen of its own: tests/topband), moved there when the
-- button's screen changes.
local function build(host: LayerCollector): (Frame, UIStroke)
	if frame and stroke then
		if frame.Parent ~= host then
			frame.Parent = host
		end
		return frame, stroke
	end
	local box = Instance.new("Frame")
	box.Name = "LevelGiftOutline"
	box.BackgroundTransparency = 1
	box.Active = false
	box.Visible = false
	box.ZIndex = 50
	local corner = Instance.new("UICorner")
	corner.CornerRadius = Theme.Corner.Medium
	corner.Parent = box
	local line = Instance.new("UIStroke")
	line.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	line.Color = Theme.Brass.Bright
	line.Thickness = Theme.Stroke.Thick
	line.Parent = box
	box.Parent = host
	frame, stroke = box, line
	return box, line
end

local function stop()
	running = false
	if frame then
		frame.Visible = false
	end
end

local function step()
	if os.clock() >= untilAt or Fusion.peek(WindowManager.IsOpen("skills")) then
		stop()
		return
	end
	local target = find(BUTTON) or find(DRAWER)
	local host = if target then target:FindFirstAncestorWhichIsA("LayerCollector") else nil
	if not target or not host then
		if frame then
			frame.Visible = false
		end
		return
	end
	local box, line = build(host)
	local at = target.AbsolutePosition - host.AbsolutePosition
	box.Position = UDim2.fromOffset(at.X - PAD, at.Y - PAD)
	box.Size = UDim2.fromOffset(target.AbsoluteSize.X + 2 * PAD, target.AbsoluteSize.Y + 2 * PAD)
	line.Transparency = 0.7 * (math.sin(os.clock() * PULSE_SPEED) + 1) / 2
	box.Visible = true
end

local function showSkills()
	untilAt = os.clock() + SHOW
	if running then
		return
	end
	running = true
	task.spawn(function()
		while running do
			local ok, err = pcall(function()
				step()
			end)
			if not ok then
				warn("LevelGiftController:", err)
				stop()
			end
			RunService.Heartbeat:Wait()
		end
	end)
end

function LevelGiftController.Init(registry)
	WindowManager = registry.Get("WindowManager")
end

function LevelGiftController.Start()
	Net.On("LevelGift", function(moment: any)
		if moment == "skills" then
			showSkills()
		end
	end)
end

return LevelGiftController
