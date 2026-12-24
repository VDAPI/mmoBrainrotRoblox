--!strict
-- A picture right before the text of a label that already exists (2026-12-24, owner: no default emoji in the game). It
-- replaces a glyph written into the label's string ("◉ 1 200", "☠ Dead"): the label keeps its place, size, alignment
-- and wrapping, its text starts after the picture and the picture stands next to the text's first edge.
--
--   LeadIcon(scope, scope:New("TextLabel")({ ... }), { Currency = "gold" })
--   LeadIcon(scope, label, { Key = UiArt.hudIcon("st_warn"), Glyph = "!" })
--
-- Returns the label, so it can wrap the call that makes it. `Key` nil or `Show` false: no picture and the text back at
-- its usual place. A centred label or button without a text shows the picture alone in its middle. A label or button with a UIPadding of its own keeps it (the picture then stands in the side room of a
-- centred text). For a new row IconLabel is simpler; this one is for labels with a fixed box. Not for TextScaled.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local CurrencyIcon = require(script.Parent.CurrencyIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Scale = require(script.Parent.Parent.Scale)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Key: UsedAs<string?>?, -- a Logic/UiArt key; nil now = no picture
	Glyph: UsedAs<string>?, -- the plain sign drawn without the picture (never an emoji: tests/noemoji); default "◆"
	Currency: CurrencyIcon.Currency?, -- instead of Key: the currency's own picture
	Show: UsedAs<boolean>?,
	Color: UsedAs<Color3>?, -- the glyph and a silhouette (default the paper's heading colour)
	Side: number?, -- picture side (default TextSize + 4)
	Gap: number?, -- default 4
	Dim: UsedAs<number>?, -- the picture's transparency
}

local GAP = 4

local function LeadIcon(scope: Scope, target: Instance, props: Props): any
	local label = target :: TextLabel
	local side = props.Side or math.floor(label.TextSize) + 4
	local gap = props.Gap or GAP
	local padded = label:FindFirstChildOfClass("UIPadding") ~= nil
	local align = label.TextXAlignment

	local shown = scope:Computed(function(use): boolean
		if props.Show ~= nil and not use(props.Show) then
			return false
		end
		return props.Currency ~= nil or use(props.Key) ~= nil
	end)
	-- the label's padding makes the picture's room (0 while it is hidden)
	local room = scope:Computed(function(use): number
		return if use(shown) and not padded then side + gap else 0
	end)
	if not padded then
		scope:New("UIPadding")({
			Parent = label,
			PaddingLeft = scope:Computed(function(use): UDim
				return UDim.new(0, use(room))
			end),
		})
	end

	local position: UsedAs<UDim2>
	local visible: UsedAs<boolean> = shown
	if align == Enum.TextXAlignment.Left then
		position = UDim2.new(0, -(side + gap), 0.5, 0)
	else
		-- next to the text: its measured width, at most the label's own (a wrapped line)
		local text = scope:Value(label.Text)
		local size = scope:Value(label.TextSize)
		local box = scope:Value(label.AbsoluteSize.X)
		table.insert(
			scope,
			label:GetPropertyChangedSignal("Text"):Connect(function()
				text:set(label.Text)
			end)
		)
		table.insert(
			scope,
			label:GetPropertyChangedSignal("TextSize"):Connect(function()
				size:set(label.TextSize)
			end)
		)
		table.insert(
			scope,
			label:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
				box:set(label.AbsoluteSize.X)
			end)
		)
		position = scope:Computed(function(use): UDim2
			local plain = string.gsub(use(text), "<[^<>]->", "")
			if plain == "" and align == Enum.TextXAlignment.Center then
				return UDim2.new(0.5, -(side + use(room)) / 2, 0.5, 0)
			end
			local width = math.max(0, TextMeasure.width(use, plain, label.FontFace, use(size)) - TextMeasure.SLACK)
			local unit = use(Scale.Value)
			local free = if unit > 0 then use(box) / unit - use(room) else 0
			if free > 0 then
				width = math.min(width, free)
			end
			if align == Enum.TextXAlignment.Right then
				return UDim2.new(1, -width - side - gap, 0.5, 0)
			end
			return UDim2.new(0.5, -width / 2 - side - gap, 0.5, 0)
		end)
		if padded and align == Enum.TextXAlignment.Center then
			-- no room was made for it: a text that fills the button goes without the picture (it would hang outside)
			visible = scope:Computed(function(use): boolean
				local plain = string.gsub(use(text), "<[^<>]->", "")
				local unit = use(Scale.Value)
				if not use(shown) or plain == "" or unit <= 0 then
					return use(shown)
				end
				local width = TextMeasure.width(use, plain, label.FontFace, use(size)) - TextMeasure.SLACK
				return width + 2 * (side + gap) <= use(box) / unit
			end)
		end
	end

	if props.Currency then
		-- CurrencyIcon has no Visible of its own: a holder hides it
		scope:New("Frame")({
			Name = "LeadIcon",
			Parent = label,
			BackgroundTransparency = 1,
			AnchorPoint = Vector2.new(0, 0.5),
			Position = position,
			Size = UDim2.fromOffset(side, side),
			Visible = visible,
			ZIndex = label.ZIndex,
			[Fusion.Children] = CurrencyIcon(scope, {
				Currency = props.Currency,
				Size = UDim2.fromScale(1, 1),
				ZIndex = label.ZIndex,
			}),
		})
	else
		local color: UsedAs<Color3> = props.Color or Theme.Paper.Heading
		local icon = ArtIcon(scope, {
			Name = "LeadIcon",
			Key = props.Key,
			Glyph = props.Glyph or "◆",
			GlyphColor = color,
			Transparency = props.Dim,
			AnchorPoint = Vector2.new(0, 0.5),
			Position = position,
			Size = UDim2.fromOffset(side, side),
			Visible = visible,
			ZIndex = label.ZIndex,
			Label = { FontFace = Theme.Fonts.BodyBold, TextSize = math.floor(label.TextSize) },
		})
		icon.Parent = label
	end
	return target
end

return LeadIcon
