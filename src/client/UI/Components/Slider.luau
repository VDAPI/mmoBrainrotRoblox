--!strict
-- Slider (owner 2026-12-07, the body editor): a track with a knob over whole numbers Min..Max. Mouse or finger: press
-- anywhere on the track and drag; the value snaps to whole steps and OnChange runs only when it changes. The hit area
-- is Theme.Size.MinTouch high, the drawn track thin. A mark shows `Mid` (the standard value) when given. Owner
-- 2026-12-11: `Disabled` greys the track and the knob out and takes no input (the body sliders with the Roblox avatar).
-- Audit R01 (ustawienia P2): `OnRelease` after a press on the track ends (the volume sliders save then).
--
--   Slider(scope, { Value = notch, Min = -10, Max = 10, Mid = 0, OnChange = function(n) ... end })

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
	-- audit R01 (ustawienia P2): runs once when the press that moved the knob ends (the settings send one message then)
	OnRelease: (() -> ())?,
	Size: UsedAs<UDim2>?,
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	LayoutOrder: number?,
	Name: string?,
	Disabled: UsedAs<boolean>?,
}

local TRACK = 6
local KNOB = 22

local function Slider(scope: Scope, props: Props): Instance
	local span = math.max(1, props.Max - props.Min)
	local function fraction(use: Fusion.Use): number
		return math.clamp(((use(props.Value) :: number) - props.Min) / span, 0, 1)
	end
	local dragging: InputObject? = nil
	local hit: GuiObject
	local off = scope:Computed(function(use): boolean
		return if props.Disabled ~= nil then use(props.Disabled) == true else false
	end)
	local tone = scope:Computed(function(use): Color3
		return if use(off) then Theme.Paper.Rule else Theme.Brass.Frame
	end)

	local function setFrom(x: number)
		local width = hit.AbsoluteSize.X
		if width <= 0 then
			return
		end
		local t = math.clamp((x - hit.AbsolutePosition.X) / width, 0, 1)
		local value = math.clamp(math.round(props.Min + t * span), props.Min, props.Max)
		if value ~= Fusion.peek(props.Value) then
			props.OnChange(value)
		end
	end

	local marks: { any } = {}
	if props.Mid then
		table.insert(
			marks,
			scope:New("Frame")({
				Name = "Mid",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale((props.Mid - props.Min) / span, 0.5),
				Size = UDim2.fromOffset(2, TRACK + 8),
				BackgroundColor3 = Theme.Paper.Rule,
				BorderSizePixel = 0,
			})
		)
	end

	hit = scope:New("TextButton")({
		Name = props.Name or "Slider",
		LayoutOrder = props.LayoutOrder,
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		Size = props.Size or UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		BackgroundTransparency = 1,
		AutoButtonColor = false,
		Text = "",
		[OnEvent("InputBegan")] = function(input: InputObject)
			local t = input.UserInputType
			if (t == Enum.UserInputType.MouseButton1 or t == Enum.UserInputType.Touch) and not Fusion.peek(off) then
				dragging = input
				setFrom(input.Position.X)
			end
		end,
		[Children] = {
			scope:New("Frame")({
				Name = "Track",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.fromScale(0, 0.5),
				Size = UDim2.new(1, 0, 0, TRACK),
				BackgroundColor3 = Theme.Paper.Rule,
				BorderSizePixel = 0,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("Frame")({
						Name = "Fill",
						Size = scope:Computed(function(use): UDim2
							return UDim2.fromScale(fraction(use), 1)
						end),
						BackgroundColor3 = tone,
						BorderSizePixel = 0,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
						},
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
				Size = UDim2.fromOffset(KNOB, KNOB),
				BackgroundColor3 = tone,
				BorderSizePixel = 0,
				ZIndex = 2,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIStroke")({ Color = Theme.Paper.Heading, Thickness = Theme.Stroke.Thin }),
				},
			}),
		},
	}) :: GuiObject

	table.insert(
		scope,
		UserInputService.InputChanged:Connect(function(input: InputObject)
			local d = dragging
			if not d then
				return
			elseif Fusion.peek(off) then
				dragging = nil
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
				dragging = nil
				if props.OnRelease then
					props.OnRelease()
				end
			end
		end)
	)
	return hit
end

return Slider
