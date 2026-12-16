--!strict
-- Segmented choice (R02 F0b-2, hud.kontrolki P2): 2-3 options side by side in a sunken strip, every option visible
-- (instead of a button that cycles through them). The chosen segment is a raised stone tile with heading text and an
-- amber line at its bottom; hover lightens a segment; disabled dims the strip and takes no input. Every segment has
-- the width of the widest label (measured, UI/TextMeasure), so en "Medium" fits; a Size given by the caller wins.
--
--   Segmented(scope, { Options = { { value = "low", label = Text.T(s, "...") }, ... }, Selected = quality,
--       OnChange = function(value) ... end })

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Sounds)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

export type Option = { value: string, label: UsedAs<string> }

export type Props = {
	Options: { Option },
	Selected: UsedAs<string?>, -- a Value is set on a click too
	OnChange: ((value: string) -> ())?,
	Size: UsedAs<UDim2>?,
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	LayoutOrder: UsedAs<number>?,
	Disabled: UsedAs<boolean>?,
	Surface: Theme.SurfaceName?, -- default "paper"
	Name: string?,
}

local INSET = 3 -- the strip's padding round the segments
local GAP = 2
local MIN_SEGMENT = 50 -- ~85% of the mock-up's 58 px
local DISABLED_ALPHA = 0.55

local function Segmented(scope: Scope, props: Props): Instance
	local roles = Theme.surface(props.Surface)
	local count = math.max(1, #props.Options)
	local off = scope:Computed(function(use): boolean
		return props.Disabled ~= nil and use(props.Disabled) == true
	end)
	local fade = scope:Computed(function(use): number
		return if use(off) then DISABLED_ALPHA else 0
	end)
	-- the widest label decides every segment's width
	local segment = scope:Computed(function(use): number
		local widest = MIN_SEGMENT
		for _, option in props.Options do
			local label: string = use(option.label)
			local need = TextMeasure.width(use, label, Theme.Fonts.BodyBold, Theme.TextSize.Small)
				+ 2 * Theme.Padding.Small
			widest = math.max(widest, need)
		end
		return widest
	end)

	local segments: { Instance } = {}
	for i, option in props.Options do
		local hovered = scope:Value(false)
		local chosen = scope:Computed(function(use): boolean
			return use(props.Selected) == option.value
		end)
		table.insert(
			segments,
			scope:New("TextButton")({
				Name = `Segment{i}`,
				LayoutOrder = i,
				AutoButtonColor = false,
				Size = UDim2.new(1 / count, -GAP * (count - 1) / count, 1, 0),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(chosen) then Theme.Stone.Top else roles.Hover
				end),
				BackgroundTransparency = scope:Computed(function(use): number
					if use(chosen) then
						return use(fade)
					end
					return if use(hovered) and not use(off) then 0.5 else 1
				end),
				Text = option.label,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					if use(chosen) then
						return Theme.Stone.Text
					end
					return if use(hovered) then roles.Text else roles.TextMuted
				end),
				TextTransparency = fade,
				TextWrapped = false,
				TextTruncate = Enum.TextTruncate.AtEnd,
				[OnEvent("MouseEnter")] = function()
					hovered:set(true)
				end,
				[OnEvent("MouseLeave")] = function()
					hovered:set(false)
				end,
				[OnEvent("Activated")] = function()
					if Fusion.peek(off) or Fusion.peek(props.Selected) == option.value then
						return
					end
					Sounds.play("click")
					local selected = props.Selected :: any
					if type(selected) == "table" and selected.set then
						selected:set(option.value)
					end
					if props.OnChange then
						props.OnChange(option.value)
					end
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, Theme.Padding.Tiny) }),
					scope:New("UIGradient")({
						Rotation = 90,
						Color = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.15)),
					}),
					-- the chosen segment's amber line at its bottom
					scope:New("Frame")({
						Name = "Underline",
						AnchorPoint = Vector2.new(0.5, 1),
						Position = UDim2.fromScale(0.5, 1),
						Size = UDim2.new(1, -2 * Theme.Padding.Tiny, 0, Theme.Stroke.Normal),
						BackgroundColor3 = Theme.Accent.Top,
						BackgroundTransparency = fade,
						BorderSizePixel = 0,
						Visible = chosen,
					}),
				},
			})
		)
	end

	return scope:New("Frame")({
		Name = props.Name or "Segmented",
		LayoutOrder = props.LayoutOrder,
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		Size = props.Size or scope:Computed(function(use): UDim2
			local width = use(segment) * count + GAP * (count - 1) + 2 * INSET
			return UDim2.fromOffset(width, Theme.Size.SegmentHeight + 2 * INSET)
		end),
		BackgroundColor3 = Theme.Paper.Sunken,
		BackgroundTransparency = fade,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Shade,
				Transparency = fade,
			}),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, INSET),
				PaddingRight = UDim.new(0, INSET),
				PaddingTop = UDim.new(0, INSET),
				PaddingBottom = UDim.new(0, INSET),
			}),
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				Padding = UDim.new(0, GAP),
				SortOrder = Enum.SortOrder.LayoutOrder,
			}),
			segments :: any,
		},
	})
end

return Segmented
