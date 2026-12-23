--!strict
-- Slider (owner 2026-12-07, the body editor): a track with a knob over whole numbers Min..Max. Mouse or finger: press
-- anywhere on the track and drag; the value snaps to whole steps and OnChange runs only when it changes. The hit area
-- is Theme.Size.MinTouch high, the drawn track thin. A mark shows `Mid` (the standard value) when given, and the fill runs from it. Owner
-- 2026-12-11: `Disabled` greys the track and the knob out and takes no input (the body sliders with the Roblox avatar).
-- R02 F0b-2 (hud.kontrolki P3, family A): a sunken groove (ticks every 10% with `Ticks`), an amber fill, a brass knob
-- with a lamp-hot centre that glows while hovered and grows while held; `ShowValue` puts the value in a box on the
-- right (`Format` writes it, default the number; e.g. "80%"). `OnRelease` runs once when the finger / button lets go
-- (send the setting then, not on every step: SetSetting is limited to 2/s, DECYZJE W28).
-- Audit R01 (ustawienia P2): `OnRelease` after a press on the track ends (the volume sliders save then).
--
--   Slider(scope, { Value = notch, Min = -10, Max = 10, Mid = 0, OnChange = function(n) ... end })
--   Slider(scope, { Value = volume, Min = 0, Max = 100, ShowValue = true, Ticks = true,
--       Format = function(n) return `{n}%` end, OnChange = setLocal, OnRelease = send })

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	Value: UsedAs<number>,
	Min: number,
	Max: number,
	Mid: number?,
	OnChange: (value: number) -> (),
	OnRelease: ((value: number) -> ())?, -- R02: once, when the drag ends
	ShowValue: boolean?, -- R02: the value box on the right
	Format: ((value: number) -> string)?, -- R02: the value box's text
	Ticks: boolean?, -- R02: a tick every 10% of the groove
	Size: UsedAs<UDim2>?,
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	LayoutOrder: number?,
	Name: string?,
	Disabled: UsedAs<boolean>?,
}

local TRACK = Theme.Size.SliderTrack
local KNOB = Theme.Size.SliderKnob
local KNOB_HELD = KNOB + 4
local DISABLED_ALPHA = 0.55

local function Slider(scope: Scope, props: Props): Instance
	local span = math.max(1, props.Max - props.Min)
	local function fraction(use: Fusion.Use): number
		return math.clamp(((use(props.Value) :: number) - props.Min) / span, 0, 1)
	end
	local middle = if props.Mid then (props.Mid - props.Min) / span else 0
	local dragging: InputObject? = nil
	local last: number? = nil
	local track: GuiObject
	local hovered = scope:Value(false)
	local held = scope:Value(false)
	local off = scope:Computed(function(use): boolean
		return if props.Disabled ~= nil then use(props.Disabled) == true else false
	end)
	local fade = scope:Computed(function(use): number
		return if use(off) then DISABLED_ALPHA else 0
	end)
	local valueRoom = if props.ShowValue then Theme.Size.ValueWidth + Theme.Padding.Small else 0

	local function setFrom(x: number)
		local width = track.AbsoluteSize.X
		if width <= 0 then
			return
		end
		local t = math.clamp((x - track.AbsolutePosition.X) / width, 0, 1)
		local value = math.clamp(math.round(props.Min + t * span), props.Min, props.Max)
		last = value
		if value ~= Fusion.peek(props.Value) then
			props.OnChange(value)
		end
	end

	local function release()
		if not dragging then
			return
		end
		dragging = nil
		held:set(false)
		local value = last
		last = nil
		if props.OnRelease and value ~= nil then
			props.OnRelease(value)
		end
	end

	local marks: { any } = {}
	if props.Ticks then
		for i = 1, 9 do
			table.insert(
				marks,
				scope:New("Frame")({
					Name = "Tick",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(i / 10, 0.5),
					Size = UDim2.new(0, 1, 1, 0),
					BackgroundColor3 = Theme.Plain,
					BackgroundTransparency = 0.88,
					BorderSizePixel = 0,
					ZIndex = 2,
				})
			)
		end
	end
	if props.Mid then
		table.insert(
			marks,
			scope:New("Frame")({
				Name = "Mid",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(middle, 0.5),
				Size = UDim2.fromOffset(2, TRACK + 8),
				BackgroundColor3 = Theme.Paper.Label,
				BackgroundTransparency = 0.3,
				BorderSizePixel = 0,
				ZIndex = 2,
			})
		)
	end

	track = scope:New("Frame")({
		Name = "Track",
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.fromScale(0, 0.5),
		Size = UDim2.new(1, -valueRoom, 0, TRACK),
		BackgroundColor3 = Theme.Paper.Sunken,
		BackgroundTransparency = fade,
		BorderSizePixel = 0,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			scope:New("UIStroke")({ Color = Theme.Shade, Thickness = Theme.Stroke.Thin, Transparency = fade }),
			scope:New("Frame")({
				Name = "Fill",
				-- from the left end, with a standard value from there to the knob
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromScale(math.min(fraction(use), middle), 0)
				end),
				Size = scope:Computed(function(use): UDim2
					local share = fraction(use)
					return UDim2.fromScale(math.max(share, middle) - math.min(share, middle), 1)
				end),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(off) then Theme.Paper.Rule else Theme.Accent.Top
				end),
				BorderSizePixel = 0,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIGradient")({
						Rotation = 90,
						Color = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.2)),
					}),
				},
			}),
			marks :: any,
			scope:New("Frame")({
				Name = "Knob",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromScale(fraction(use), 0.5)
				end),
				Size = scope:Computed(function(use): UDim2
					local side = if use(held) then KNOB_HELD else KNOB
					return UDim2.fromOffset(side, side)
				end),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(off) then Theme.Paper.Rule else Theme.Brass.Light
				end),
				BorderSizePixel = 0,
				ZIndex = 3,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIGradient")({
						Rotation = 45,
						Color = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.6)),
					}),
					scope:New("UIStroke")({
						Color = scope:Computed(function(use): Color3
							return if (use(hovered) or use(held)) and not use(off) then Theme.Glow.Lamp else Theme.Shade
						end),
						Thickness = scope:Computed(function(use): number
							return if (use(hovered) or use(held)) and not use(off)
								then Theme.Stroke.Normal
								else Theme.Stroke.Thin
						end),
					}),
					-- the lamp-hot centre
					scope:New("Frame")({
						Name = "Core",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromScale(0.3, 0.3),
						BackgroundColor3 = Theme.Accent.Hot,
						BackgroundTransparency = fade,
						BorderSizePixel = 0,
						ZIndex = 3,
						[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					}),
				},
			}),
		},
	}) :: GuiObject

	local valueBox: Instance? = nil
	if props.ShowValue then
		local format = props.Format
		valueBox = scope:New("TextLabel")({
			Name = "Value",
			AnchorPoint = Vector2.new(1, 0.5),
			Position = UDim2.fromScale(1, 0.5),
			Size = UDim2.fromOffset(Theme.Size.ValueWidth, Theme.Size.ValueHeight),
			BackgroundColor3 = Theme.Paper.Sunken,
			BackgroundTransparency = fade,
			Text = scope:Computed(function(use): string
				local value: number = use(props.Value)
				return if format then format(value) else tostring(value)
			end),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Tiny,
			TextColor3 = Theme.Paper.Heading,
			TextTransparency = fade,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = UDim.new(0, Theme.Padding.Tiny) }),
				scope:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = Theme.Stroke.Thin }),
			},
		})
	end

	local hit = scope:New("TextButton")({
		Name = props.Name or "Slider",
		LayoutOrder = props.LayoutOrder,
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		Size = props.Size or UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		BackgroundTransparency = 1,
		AutoButtonColor = false,
		Text = "",
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("InputBegan")] = function(input: InputObject)
			local t = input.UserInputType
			if (t == Enum.UserInputType.MouseButton1 or t == Enum.UserInputType.Touch) and not Fusion.peek(off) then
				dragging = input
				held:set(true)
				setFrom(input.Position.X)
			end
		end,
		[Children] = { track, valueBox :: any },
	}) :: GuiObject

	table.insert(
		scope,
		UserInputService.InputChanged:Connect(function(input: InputObject)
			local d = dragging
			if not d then
				return
			elseif Fusion.peek(off) then
				release()
				return
			end
			if
				input.UserInputType == Enum.UserInputType.MouseMovement
				or (input.UserInputType == Enum.UserInputType.Touch and input == d)
			then
				setFrom(input.Position.X)
			end
		end)
	)
	table.insert(
		scope,
		UserInputService.InputEnded:Connect(function(input: InputObject)
			if dragging and (input == dragging or input.UserInputType == Enum.UserInputType.MouseButton1) then
				release()
			end
		end)
	)
	return hit
end

return Slider
