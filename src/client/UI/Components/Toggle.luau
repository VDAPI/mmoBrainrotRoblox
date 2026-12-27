--!strict
-- On/off switch with a label (S23). R02 F0b-2 (hud.kontrolki P1, family A): a switch, not a check box: the label on
-- the left, a groove on the right (Theme.Size.ToggleWidth x ToggleHeight, ~85% of the mock-up's 64x28): off = a dark
-- sunken groove in a light rim with a grey knob on the left (dark on dark vanished), on = an amber groove with a glowing lamp knob on the
-- right. The whole row (default 44 px, a touch target) clicks; hover lights the groove's rim; disabled dims the row
-- and takes no input. Click flips the Value and calls OnChange.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Sounds)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

export type Props = {
	Value: Fusion.Value<boolean>,
	Label: Fusion.UsedAs<string>,
	OnChange: ((value: boolean) -> ())?,
	Size: Fusion.UsedAs<UDim2>?,
	LayoutOrder: number?,
	Disabled: Fusion.UsedAs<boolean>?,
	Surface: Theme.SurfaceName?, -- S135 (default "paper")
}

local WIDTH = Theme.Size.ToggleWidth
local HEIGHT = Theme.Size.ToggleHeight
local KNOB = HEIGHT - 4
local DISABLED_ALPHA = 0.55

local function Toggle(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local roles = Theme.surface(props.Surface)
	local hovered = scope:Value(false)
	local off = scope:Computed(function(use): boolean
		return props.Disabled ~= nil and use(props.Disabled) == true
	end)
	local on = scope:Computed(function(use): boolean
		return use(props.Value) == true
	end)
	local fade = scope:Computed(function(use): number
		return if use(off) then DISABLED_ALPHA else 0
	end)
	local knobAt = scope:Spring(
		scope:Computed(function(use): number
			return if use(on) then 1 else 0
		end),
		Theme.Anim.PressSpeed,
		1
	)

	return scope:New("TextButton")({
		Name = "Toggle",
		LayoutOrder = props.LayoutOrder,
		Size = props.Size or UDim2.fromOffset(220, Theme.Size.MinTouch),
		AutoButtonColor = false,
		BackgroundColor3 = roles.Hover,
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(hovered) and not use(off) then 0.6 else 1
		end),
		Text = "",
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			if Fusion.peek(off) then
				return
			end
			Sounds.play("click")
			local value = not Fusion.peek(props.Value)
			props.Value:set(value)
			if props.OnChange then
				props.OnChange(value)
			end
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, Theme.Padding.Small),
				PaddingRight = UDim.new(0, Theme.Padding.Small),
			}),
			scope:New("TextLabel")({
				Name = "Label",
				BackgroundTransparency = 1,
				Size = UDim2.new(1, -(WIDTH + Theme.Padding.Small), 1, 0),
				Text = props.Label,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(on) then roles.Heading else roles.Text
				end),
				TextTransparency = fade,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("Frame")({
				Name = "Groove",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.fromScale(1, 0.5),
				Size = UDim2.fromOffset(WIDTH, HEIGHT),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(on) then Theme.Accent.Base else Theme.Paper.Sunken
				end),
				BackgroundTransparency = fade,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = scope:Computed(function(use): Color3
							if use(hovered) and not use(off) then
								return Theme.Accent.Top
							end
							return if use(on) then Theme.Brass.Frame else Theme.Paper.Border
						end),
						Transparency = fade,
					}),
					-- the groove's inner shadow from above
					scope:New("UIGradient")({
						Rotation = 90,
						Color = ColorSequence.new(Theme.mix(Theme.Plain, Theme.Shade, 0.35), Theme.Plain),
					}),
					scope:New("Frame")({
						Name = "Knob",
						AnchorPoint = Vector2.new(0, 0.5),
						Position = scope:Computed(function(use): UDim2
							local t = use(knobAt)
							return UDim2.new(0, 2 + t * (WIDTH - KNOB - 4), 0.5, 0)
						end),
						Size = UDim2.fromOffset(KNOB, KNOB),
						BackgroundColor3 = scope:Computed(function(use): Color3
							return if use(on) then Theme.Accent.Hot else Theme.Paper.TextMuted
						end),
						BackgroundTransparency = fade,
						ZIndex = 2,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
							scope:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Thickness = Theme.Stroke.Normal,
								-- off: a dark ring round a grey knob; on: the lamp's glow
								Color = scope:Computed(function(use): Color3
									return if use(on) then Theme.Glow.Lamp else Theme.Paper.Sunken
								end),
								Transparency = fade,
							}),
							scope:New("UIGradient")({
								Rotation = 45,
								Color = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.45)),
							}),
						},
					}),
				},
			}),
		},
	})
end

return Toggle
