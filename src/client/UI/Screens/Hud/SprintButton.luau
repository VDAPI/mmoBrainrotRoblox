--!strict
-- Sprint toggle for touch devices (S18, DESIGN §24). S96: hidden while riding (no sprint in the saddle).
-- Final UI review 2026-11-10: a tablet's stands in the touch corner left of the mount button (Logic/HudStack.SPRINT);
-- at its literal offsets over the joystick it stood on party rows 3 and 4 and inside the thumbstick zone.
-- HUD R02 (package `telefon`): the HUD sheet's icon (Hud/TouchControl.face), AccentText on the amber "on" face.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local Motion = require(script.Parent.Parent.Parent.Motion)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TouchControl = require(script.Parent.TouchControl)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Sprinting: Fusion.UsedAs<boolean>,
	OnToggle: () -> (),
	Riding: Fusion.UsedAs<any>?, -- S96
}

local SIZE = HudStack.TOUCH_BUTTON

local function SprintButton(scope: Scope, props: Props): Instance
	local on = scope:Computed(function(use): boolean
		return use(props.Sprinting) == true
	end)
	local button = scope:New("TextButton")({
		Name = "SprintButton",
		-- W29: over the potions on a phone in landscape, clear of the thumbstick (Logic/PhoneHud); a tablet's in the
		-- touch corner (Logic/HudStack.SPRINT, its centre)
		AnchorPoint = PhoneLayout.Anchor(scope, "sprint", Vector2.new(0.5, 0.5)),
		Position = PhoneLayout.Position(scope, "sprint", UDim2.new(1, HudStack.SPRINT.x, 1, HudStack.SPRINT.y)),
		Size = PhoneLayout.Size(scope, "sprint", UDim2.fromOffset(SIZE, SIZE)),
		Visible = scope:Computed(function(use): boolean
			return use(Device.Touch) and not (props.Riding ~= nil and use(props.Riding) == true)
		end),
		AutoButtonColor = false,
		-- HUD R02: on = the amber accent under the dark AccentText (light text on amber was 2.5:1, report F0a)
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if use(on) then Theme.Iron.Accent else Theme.Iron.Surface
		end),
		BackgroundTransparency = 0.15,
		Text = "",
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			props.OnToggle()
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = Theme.Glow.Ready,
			}),
			-- HUD R02 (telefon): the HUD sheet's icon, the caption until it is uploaded
			TouchControl.face(scope, {
				Key = UiArt.hudIcon("sprint"),
				Caption = Text.T(scope, "hud.sprint"),
				Room = SIZE,
				Color = scope:Computed(function(use): Color3
					return if use(on) then Theme.Iron.AccentText else Theme.Iron.Text
				end),
			}) :: any,
		},
	})
	Motion.feedback(scope, button :: GuiButton, nil) -- W28: sinks while held
	TouchControl.bindPhone(scope, "sprint", button :: GuiObject)
	return button
end

return SprintButton
