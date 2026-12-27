--!strict
-- Choice from a list (S23): a button with the current option; a click unfolds the list below it inside the
-- same frame (no overlay, so it works inside scrolling panels), with a search box when there are more than
-- 12 options. Choosing folds it again.
-- R02 F0b-2 (hud.kontrolki P2, family A, for 4+ options; 2-3 options use Components/Segmented): the head is a sunken
-- board strip (Theme.Size.ControlHeight) with the label and the chevron ▼ in its own compartment on the right (it
-- turns over while open); hover and open light the rim amber. The list is as tall as its options (at most
-- `ListHeight`); the chosen row has an amber stripe on the left and ✓ on the right, rows light up on hover (no Roblox
-- auto colour). `Disabled` dims it and takes no input.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Sounds)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

export type Option = { value: string, label: string, color: Color3? }

export type Props = {
	Options: Fusion.UsedAs<{ Option }>,
	Selected: Fusion.Value<string?>,
	Placeholder: Fusion.UsedAs<string>?,
	OnChange: ((value: string) -> ())?,
	Width: number?,
	LayoutOrder: number?,
	ListHeight: number?,
	Surface: Theme.SurfaceName?, -- S135 (default "paper")
	Disabled: Fusion.UsedAs<boolean>?, -- R02
}

local SEARCH_FROM = 12
local ROW = Theme.Size.ControlHeight
local CHEVRON = 32
local STRIPE = 3
local DISABLED_ALPHA = 0.55

local function Select(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local open = scope:Value(false)
	local query = scope:Value("")
	local hovered = scope:Value(false)
	local width = props.Width or 220
	local roles = Theme.surface(props.Surface)
	local off = scope:Computed(function(use): boolean
		return props.Disabled ~= nil and use(props.Disabled) == true
	end)
	local fade = scope:Computed(function(use): number
		return if use(off) then DISABLED_ALPHA else 0
	end)
	scope:Observer(off):onChange(function()
		if Fusion.peek(off) then
			open:set(false)
		end
	end)

	local current = scope:Computed(function(use): Option?
		local selected = use(props.Selected)
		for _, option in use(props.Options) do
			if option.value == selected then
				return option
			end
		end
		return nil
	end)

	local filtered = scope:Computed(function(use): { Option }
		local q = string.lower(use(query))
		local out = {}
		for _, option in use(props.Options) do
			if
				q == ""
				or string.find(string.lower(option.label), q, 1, true)
				or string.find(string.lower(option.value), q, 1, true)
			then
				table.insert(out, option)
			end
		end
		return out
	end)

	local rows = scope:Computed(function(use, s: Fusion.Scope<typeof(Fusion)>): { Instance }
		if not use(open) then
			return {}
		end
		local out = {}
		local chosenValue = Fusion.peek(props.Selected)
		for i, option in use(filtered) do
			if i > 200 then
				break
			end
			local chosen = option.value == chosenValue
			local rowHover = s:Value(false)
			table.insert(
				out,
				s:New("TextButton")({
					LayoutOrder = i,
					Size = UDim2.new(1, 0, 0, ROW),
					AutoButtonColor = false,
					BackgroundColor3 = roles.Hover,
					BackgroundTransparency = s:Computed(function(use2): number
						if use2(rowHover) then
							return 0
						end
						return if chosen then 0.5 else 1
					end),
					Text = option.label,
					FontFace = if chosen then Theme.Fonts.BodyBold else Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					-- S135: an option colour from game data is corrected for the surface
					TextColor3 = if option.color
						then Theme.readable(Theme.hex(option.color), props.Surface)
						elseif chosen then roles.Heading
						else roles.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
					[OnEvent("MouseEnter")] = function()
						rowHover:set(true)
					end,
					[OnEvent("MouseLeave")] = function()
						rowHover:set(false)
					end,
					[OnEvent("Activated")] = function()
						Sounds.play("click")
						props.Selected:set(option.value)
						open:set(false)
						query:set("")
						if props.OnChange then
							props.OnChange(option.value)
						end
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = UDim.new(0, Theme.Padding.Tiny) }),
						s:New("UIPadding")({
							PaddingLeft = UDim.new(0, Theme.Padding.Small + STRIPE),
							PaddingRight = UDim.new(0, CHEVRON),
						}),
						-- the chosen row: an amber stripe on the left and ✓ on the right
						if chosen
							then s:New("Frame")({
								Name = "Stripe",
								AnchorPoint = Vector2.new(0, 0.5),
								Position = UDim2.new(0, -(Theme.Padding.Small + STRIPE), 0.5, 0),
								Size = UDim2.new(0, STRIPE, 1, -8),
								BackgroundColor3 = Theme.Accent.Top,
								BorderSizePixel = 0,
							}) :: any
							else nil,
						if chosen
							then s:New("TextLabel")({
								Name = "Check",
								AnchorPoint = Vector2.new(0, 0.5),
								Position = UDim2.fromScale(1, 0.5),
								Size = UDim2.new(0, CHEVRON, 1, 0),
								BackgroundTransparency = 1,
								Text = "✓",
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Small,
								TextColor3 = Theme.Accent.Top,
							}) :: any
							else nil,
					},
				})
			)
		end
		return out
	end)

	local listHeight = scope:Computed(function(use): number
		local n = math.min(#use(filtered), 200)
		local full = n * (ROW + 1) + 6
		return math.max(ROW, math.min(props.ListHeight or 220, full))
	end)

	return scope:New("Frame")({
		Name = "Select",
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.fromOffset(width, ROW),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 0) }),
			scope:New("TextButton")({
				Name = "Head",
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, ROW),
				AutoButtonColor = false,
				BackgroundColor3 = roles.Sunken,
				BackgroundTransparency = fade,
				Text = scope:Computed(function(use): string
					local option = use(current)
					return if option then option.label else (use(props.Placeholder) or "—")
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					local option = use(current)
					if option and option.color then
						return Theme.readable(Theme.hex(option.color), props.Surface)
					end
					return if option then roles.Text else roles.TextMuted
				end),
				TextTransparency = fade,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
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
					open:set(not Fusion.peek(open))
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = scope:Computed(function(use): Color3
							if (use(hovered) or use(open)) and not use(off) then
								return Theme.Accent.Top
							end
							return roles.Rule
						end),
						Transparency = fade,
					}),
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, Theme.Padding.Small + Theme.Padding.Tiny),
						PaddingRight = UDim.new(0, CHEVRON + Theme.Padding.Tiny),
					}),
					-- the chevron in its own compartment
					scope:New("TextLabel")({
						Name = "Chevron",
						AnchorPoint = Vector2.new(0, 0.5),
						Position = UDim2.new(1, Theme.Padding.Tiny, 0.5, 0),
						Size = UDim2.new(0, CHEVRON, 1, 0),
						BackgroundTransparency = 1,
						Text = "▼",
						Rotation = scope:Computed(function(use): number
							return if use(open) then 180 else 0
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Tiny,
						TextColor3 = roles.Label,
						TextTransparency = fade,
					}),
					scope:New("Frame")({
						Name = "Seam",
						AnchorPoint = Vector2.new(0, 0.5),
						Position = UDim2.new(1, Theme.Padding.Tiny, 0.5, 0),
						Size = UDim2.new(0, 1, 1, -8),
						BackgroundColor3 = roles.Rule,
						BorderSizePixel = 0,
					}),
				},
			}),
			scope:New("TextBox")({
				LayoutOrder = 2,
				Visible = scope:Computed(function(use): boolean
					return use(open) and #use(props.Options) > SEARCH_FROM
				end),
				Size = UDim2.new(1, 0, 0, ROW),
				BackgroundColor3 = roles.Sunken,
				ClearTextOnFocus = false,
				PlaceholderText = "⊙",
				Text = query,
				[Out("Text")] = query,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = roles.Text,
				PlaceholderColor3 = roles.TextMuted,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			}),
			scope:New("ScrollingFrame")({
				Name = "List",
				LayoutOrder = 3,
				Visible = open,
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, use(listHeight))
				end),
				BackgroundColor3 = Theme.Iron.Surface,
				BorderSizePixel = 0,
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				ScrollBarThickness = 5,
				ScrollBarImageColor3 = Theme.Paper.Label,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = Theme.Accent.Top,
					}),
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, 3),
						PaddingRight = UDim.new(0, 3),
						PaddingTop = UDim.new(0, 3),
						PaddingBottom = UDim.new(0, 3),
					}),
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 1) }),
					rows :: any,
				},
			}),
		},
	})
end

return Select
