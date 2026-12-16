--!strict
-- Action sheet (S29): a titled list of buttons over a dimmed backdrop, e.g. the item menu opened by holding a
-- slot on touch ("Equip / Unequip / Sell ..."). Tapping the backdrop or "Cancel" closes it; an option closes
-- it and then runs.
-- Audit 2026-12-15 (przedmioty-plecak P1): the same menu opens on a right click on PC, next to the pointer (`At`, in
-- the parent layer's virtual px, `Below`: it hangs up from there) and narrower; an option `separated` stands after a
-- thin rule (the destructive "Zniszcz" at the bottom).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Button)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

export type Option = {
	label: string,
	variant: ("primary" | "secondary" | "danger")?,
	run: () -> (),
	separated: boolean?,
}

export type Props = {
	Title: string,
	Options: { Option },
	CancelText: string,
	Close: () -> (),
	At: Vector2?, -- PC: the sheet's corner at the pointer (no Cancel button: a click outside closes it)
	Above: boolean?, -- with At: the sheet's bottom corner at the pointer (low on the screen)
}

local WIDTH = 340
local POINTER_WIDTH = 240
local ROW = Theme.Size.ButtonHeight
local POINTER_ROW = Theme.Size.ButtonHeightSmall

local function ActionMenu(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local pointer = props.At ~= nil
	local row = if pointer then POINTER_ROW else ROW
	local buttons = {}
	for index, option in props.Options do
		if option.separated then
			table.insert(
				buttons,
				scope:New("Frame")({
					Name = "Rule",
					LayoutOrder = 2 * index - 1,
					Size = UDim2.new(1, 0, 0, 1),
					BackgroundColor3 = Theme.Paper.Rule,
					BorderSizePixel = 0,
				})
			)
		end
		table.insert(
			buttons,
			Button(scope, {
				LayoutOrder = 2 * index,
				Text = option.label,
				Variant = (option.variant or "secondary") :: any,
				Size = UDim2.new(1, 0, 0, row),
				TextSize = if pointer then Theme.TextSize.Small else nil,
				OnClick = function()
					props.Close()
					option.run()
				end,
			})
		)
	end
	if not pointer then
		table.insert(
			buttons,
			Button(scope, {
				LayoutOrder = 2 * #props.Options + 1,
				Text = props.CancelText,
				Variant = "ghost",
				Size = UDim2.new(1, 0, 0, ROW),
				OnClick = props.Close,
			})
		)
	end

	return scope:New("TextButton")({
		Name = "ActionMenu",
		Size = UDim2.fromScale(1, 1),
		AutoButtonColor = false,
		BackgroundColor3 = Theme.Shade,
		BackgroundTransparency = if pointer then 1 else 0.45,
		Text = "",
		ZIndex = 50,
		[OnEvent("Activated")] = props.Close,
		[Children] = {
			scope:New("Frame")({
				Name = "Sheet",
				AnchorPoint = if pointer then Vector2.new(0, if props.Above then 1 else 0) else Vector2.new(0.5, 0.5),
				Position = if props.At then UDim2.fromOffset(props.At.X, props.At.Y) else UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromOffset(if pointer then POINTER_WIDTH else WIDTH, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				-- S135: parchment with the iron frame of a window
				BackgroundColor3 = Theme.Paper.Surface,
				Active = true,
				ZIndex = 51,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Size.FrameOuter,
						Color = Theme.Brass.Frame,
					}),
					scope:New("UIPadding")({
						PaddingTop = UDim.new(0, Theme.Padding.Medium),
						PaddingBottom = UDim.new(0, Theme.Padding.Medium),
						PaddingLeft = UDim.new(0, Theme.Padding.Medium),
						PaddingRight = UDim.new(0, Theme.Padding.Medium),
					}),
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, Theme.Padding.Small),
					}),
					scope:New("TextLabel")({
						Name = "Title",
						LayoutOrder = 0,
						Size = UDim2.new(1, 0, 0, if pointer then 26 else 32),
						BackgroundTransparency = 1,
						Text = props.Title,
						FontFace = Theme.Fonts.Display,
						TextSize = if pointer then Theme.TextSize.Body else Theme.TextSize.Large,
						TextColor3 = Theme.Paper.Heading,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					buttons :: any,
				},
			}),
		},
	})
end

return ActionMenu
