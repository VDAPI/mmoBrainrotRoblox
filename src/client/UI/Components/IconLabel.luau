--!strict
-- A small interface picture followed by a line of text (2026-12-24, owner: no default emoji in the game). It replaces
-- a glyph written into a string ("☠ Dead", "⚠ Away"): rich text cannot hold a picture. The row is as wide as its
-- content unless `Size` says otherwise; the text truncates at a fixed width.
--
--   IconLabel(scope, { Key = UiArt.hudIcon("st_warn"), Glyph = "!", Text = Text.T(scope, "x"), Color = ... })
--
-- `Key` nil (or "" text) hides that half, so one row can show a sign in some states only. `Glyph` is the plain sign
-- drawn when the picture is not there: never a character of the colour emoji font (tests/noemoji).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Theme = require(script.Parent.Parent.Theme)

local Children = Fusion.Children

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Key: UsedAs<string?>, -- a Logic/UiArt key; nil = no picture now
	Glyph: UsedAs<string>,
	Text: UsedAs<string>,
	Color: UsedAs<Color3>?, -- text (default the paper's text colour)
	Tint: UsedAs<Color3?>?, -- silhouettes (default Color)
	Icon: number?, -- picture side (default TextSize + 4)
	Gap: number?, -- default 4
	Font: Font?, -- default Theme.Fonts.Body
	TextSize: number?, -- default Theme.TextSize.Small
	RichText: boolean?,
	Align: Enum.HorizontalAlignment?, -- default Left
	Size: UsedAs<UDim2>?, -- default: as wide as the content, as high as the picture
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	LayoutOrder: UsedAs<number>?,
	Visible: UsedAs<boolean>?,
	ZIndex: number?,
	Name: string?,
}

local GAP = 4

local function new(scope: Scope, props: Props): Frame
	local textSize = props.TextSize or Theme.TextSize.Small
	local side = props.Icon or textSize + 4
	local gap = props.Gap or GAP
	local color: UsedAs<Color3> = props.Color or Theme.Paper.Text
	local hasIcon = scope:Computed(function(use): boolean
		return use(props.Key) ~= nil
	end)
	return scope:New("Frame")({
		Name = props.Name or "IconLabel",
		BackgroundTransparency = 1,
		AutomaticSize = if props.Size then Enum.AutomaticSize.None else Enum.AutomaticSize.X,
		Size = props.Size or UDim2.fromOffset(0, side),
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		LayoutOrder = props.LayoutOrder,
		Visible = if props.Visible ~= nil then props.Visible else true,
		ZIndex = props.ZIndex,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = props.Align or Enum.HorizontalAlignment.Left,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, gap),
			}) :: any,
			ArtIcon(scope, {
				Name = "Icon",
				Key = props.Key,
				Glyph = props.Glyph,
				GlyphColor = color,
				Tint = props.Tint,
				Size = UDim2.fromOffset(side, side),
				LayoutOrder = 1,
				Visible = hasIcon,
				ZIndex = props.ZIndex,
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = textSize },
			}) :: any,
			scope:New("TextLabel")({
				Name = "Text",
				LayoutOrder = 2,
				BackgroundTransparency = 1,
				AutomaticSize = if props.Size then Enum.AutomaticSize.None else Enum.AutomaticSize.X,
				Size = if props.Size
					then scope:Computed(function(use): UDim2
						return UDim2.new(1, if use(hasIcon) then -(side + gap) else 0, 1, 0)
					end)
					else UDim2.fromScale(0, 1),
				Text = props.Text,
				RichText = props.RichText == true,
				FontFace = props.Font or Theme.Fonts.Body,
				TextSize = textSize,
				TextColor3 = color,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = if props.Size then Enum.TextTruncate.AtEnd else Enum.TextTruncate.None,
				ZIndex = props.ZIndex,
			}) :: any,
		} :: any,
	}) :: Frame
end

return new
