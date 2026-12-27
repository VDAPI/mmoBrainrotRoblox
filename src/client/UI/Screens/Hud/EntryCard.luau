--!strict
-- The look of an entry card on PC (powroty/logowanie 2026-12-15): the day's reward of the Wanderer's Calendar and the
-- returning player's welcome, shown one after the other once the world is on the screen (EntryController). It fills the
-- place UI/Notify gives a card (HudZones.cardSlot, iron like every HUD card): a title in brass with × in the corner, one
-- short line, an optional row (the reward's icons with their tooltips) and at most two buttons in the bottom row, the
-- main one green on the right (UI-ZASADY §2: a card has a line of 40 and at most 2 buttons).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Parent.Components.Button)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local IconLabel = require(script.Parent.Parent.Parent.Components.IconLabel)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

export type CardButton = {
	Text: UsedAs<string>,
	Primary: boolean?,
	Visible: UsedAs<boolean>?,
	Disabled: UsedAs<boolean>?,
	OnClick: () -> (),
}

export type Props = {
	Title: UsedAs<string>,
	Art: string?, -- 2026-12-24: the picture before the title (a Logic/UiArt key)
	Line: UsedAs<string>?,
	LineArt: UsedAs<string?>?, -- a small picture before the line
	Row: Instance?, -- the middle row (as tall as ROW), e.g. Components/QuestRewards
	Buttons: { CardButton }, -- at most 2, left to right (the primary one last)
	Close: () -> (),
}

local ROW = 36 -- the middle row: the reward's slots (title 24 + line 20 + row 36 + gaps fit over the 44-px buttons in 152)
local TITLE = 24
local LINE = 20
local CLOSE_PC = 28

local function EntryCard(scope: Scope, props: Props): Instance
	local touch = Fusion.peek(Device.Touch) == true
	local buttons: { Instance } = {}
	for i, b in props.Buttons do
		table.insert(
			buttons,
			Button(scope, {
				Name = if b.Primary then "Main" else `Button{i}`,
				Surface = "iron",
				LayoutOrder = i,
				Text = b.Text,
				Variant = if b.Primary then "primary" else "secondary",
				Size = UDim2.fromOffset(if b.Primary then 120 else 112, Theme.Size.MinTouch),
				TextSize = Theme.TextSize.Small,
				Visible = b.Visible,
				Disabled = b.Disabled,
				OnClick = b.OnClick,
			})
		)
	end
	local texts: { Instance } = {
		scope:New("UIListLayout")({
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 4),
		}),
		IconLabel(scope, {
			Name = "Title",
			LayoutOrder = 1,
			Size = UDim2.new(1, -Theme.Size.MinTouch, 0, TITLE),
			Key = props.Art,
			Glyph = "◆",
			Icon = TITLE,
			Gap = 6,
			Text = props.Title,
			Font = Theme.Fonts.Display,
			TextSize = Theme.TextSize.Body,
			Color = Theme.Brass.Bright,
		}),
	}
	if props.Line ~= nil then
		table.insert(
			texts,
			IconLabel(scope, {
				Name = "Line",
				LayoutOrder = 2,
				Size = UDim2.new(1, if touch then -Theme.Size.MinTouch else 0, 0, LINE), -- a mouse's × ends over it
				Key = props.LineArt,
				Glyph = "◆",
				Icon = LINE,
				Text = props.Line,
				Font = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				Color = Theme.Iron.Text,
			})
		)
	end
	if props.Row then
		table.insert(
			texts,
			scope:New("Frame")({
				Name = "Row",
				LayoutOrder = 3,
				Size = UDim2.new(1, 0, 0, ROW),
				BackgroundTransparency = 1,
				ClipsDescendants = true,
				[Children] = props.Row,
			})
		)
	end
	return scope:New("Frame")({
		Name = "EntryCard",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		Active = true,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Brass.Bright,
				Thickness = Theme.Stroke.Normal,
			}),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, Theme.Padding.Small),
				PaddingBottom = UDim.new(0, Theme.Padding.Small),
				PaddingLeft = UDim.new(0, Theme.Padding.Medium),
				PaddingRight = UDim.new(0, Theme.Padding.Small),
			}),
			scope:New("Frame")({
				Name = "Texts",
				Size = UDim2.new(1, 0, 1, -(Theme.Size.MinTouch + 4)),
				BackgroundTransparency = 1,
				[Children] = texts,
			}),
			scope:New("Frame")({
				Name = "Buttons",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Right,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, Theme.Padding.Small),
					}),
					buttons :: any,
				},
			}),
			Button(scope, {
				Name = "Close",
				Surface = "iron",
				AnchorPoint = Vector2.new(1, 0),
				-- UI review 2: as UI/Notify's cards: in the top corner under a mouse, a finger's size on touch
				Position = if touch
					then UDim2.new(1, 0, 0, -4)
					else UDim2.new(1, Theme.Padding.Small - 2, 0, 2 - Theme.Padding.Small),
				Size = if touch
					then UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch)
					else UDim2.fromOffset(CLOSE_PC, CLOSE_PC),
				Variant = "ghost",
				Text = "×",
				TextSize = Theme.TextSize.Large,
				OnClick = props.Close,
			}),
		},
	})
end

return EntryCard
