--!strict
-- A transparent, larger tap area for a small button on a touch screen: at least Theme.Size.MinTouch real pixels each
-- way (the UI scale of a phone draws 44 virtual px as 37), centred under `Target`, whose drawn size stays. It stands
-- behind the target, so only taps beside it land here. PC: nothing.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Scale = require(script.Parent.Parent.Scale)
local Theme = require(script.Parent.Parent.Theme)

local OnEvent = Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local TouchPad = {}

-- The side of a full touch target in virtual pixels on this screen.
function TouchPad.side(use: Fusion.Use): number
	return math.ceil(Theme.Size.MinTouch / math.min(1, use(Scale.Value)))
end

-- Adds the pad to `target`; a tap on it calls `onTap`, the target's own action.
function TouchPad.attach(scope: Scope, target: Instance, onTap: () -> ())
	scope:New("TextButton")({
		Name = "TouchPad",
		Parent = target,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Text = "",
		AutoButtonColor = false,
		ZIndex = -1,
		Visible = Device.Touch,
		[OnEvent("Activated")] = onTap,
		[Fusion.Children] = scope:New("UISizeConstraint")({
			MinSize = scope:Computed(function(use): Vector2
				local side = TouchPad.side(use)
				return Vector2.new(side, side)
			end),
		}),
	})
end

return TouchPad
