--!strict
-- What an empty list shows (UI review 2, 2026-12-27: every window wrote its own grey line at another height): a quiet
-- icon, one line and, where there is one, the next step under it, centred in the room it gets.
--
--   EmptyState(s, { Key = UiArt.hudIcon("inventory"), Text = Text.get(use, "lootlog.empty"), Hint = ... })

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Theme = require(script.Parent.Parent.Theme)

local Children = Fusion.Children

type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	Key: string, -- a Logic/UiArt key
	Text: UsedAs<string>,
	Hint: UsedAs<string>?, -- the next step
	Size: UsedAs<UDim2>?, -- default: the whole parent
	Position: UsedAs<UDim2>?,
	LayoutOrder: UsedAs<number>?,
	Visible: UsedAs<boolean>?,
	Small: boolean?, -- a short room (a section of a list): a smaller icon
}

local function EmptyState(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local side = if props.Small then 32 else 48
	local function line(order: number, text: UsedAs<string>, size: number, color: Color3): Instance
		return scope:New("TextLabel")({
			Name = if order == 2 then "Text" else "Hint",
			LayoutOrder = order,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			Text = text,
			TextWrapped = true,
			FontFace = Theme.Fonts.Body,
			TextSize = size,
			TextColor3 = color,
		})
	end
	return scope:New("Frame")({
		Name = "Empty",
		Size = props.Size or UDim2.fromScale(1, 1),
		Position = props.Position,
		LayoutOrder = props.LayoutOrder,
		Visible = props.Visible,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			ArtIcon(scope, {
				Name = "Icon",
				Key = props.Key,
				Glyph = "◆",
				GlyphColor = Theme.Paper.TextMuted,
				Transparency = 0.25,
				LayoutOrder = 1,
				Size = UDim2.fromOffset(side, side),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Large },
			}),
			line(2, props.Text, Theme.TextSize.Body, Theme.Paper.Text),
			(if props.Hint then line(3, props.Hint, Theme.TextSize.Small, Theme.Paper.TextMuted) else nil) :: any,
		},
	})
end

return EmptyState
