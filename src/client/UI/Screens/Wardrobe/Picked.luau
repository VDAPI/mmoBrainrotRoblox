--!strict
-- The card of the picked thing under the wardrobe's shelf (mock-up R03): its name with the (i), one line of what it
-- looks like, one of where it comes from (the bag marks the Dragon Shop) and its button: Buy with the price, Put on,
-- Take off, and Play for a gesture or a level-up. Why the button is off stands in red instead of a line. A phone has
-- the name and one line; where it comes from is behind the (i) there. The same card shows the picked set.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local Model = require(script.Parent.Model)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

export type Props = {
	Model: Model.Model,
	Layout: Fusion.StateObject<GearLayout.Wardrobe>,
}

local GAP = 8
local PAD = 14
local PAD_COMPACT = 10
local TIP = 30
local BAG = 18

-- The width of an action's button: its words, the price compartment and the padding of Components/Button.
local function buttonWidth(use: Use, action: Model.Action, size: number, compact: boolean): number
	local bold = Theme.Fonts.BodyBold
	local width = TextMeasure.width(use, action.Text, bold, size) + 2 * Theme.Padding.Medium
	if action.Price then
		width += size + Theme.Padding.Tiny + TextMeasure.width(use, Format.number(action.Price), bold, size)
		width += 2 * Theme.Padding.Small
	end
	return math.max(if compact then 84 else 104, width)
end

-- One line that never wraps: `size`, down to `min` when the room is short.
local function line(
	s: Scope,
	use: Use,
	name: string,
	words: string,
	font: Font,
	size: number,
	min: number,
	color: Color3,
	x: number,
	y: number,
	room: number
): Instance
	return s:New("TextLabel")({
		Name = name,
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(room, size + 6),
		BackgroundTransparency = 1,
		Text = words,
		FontFace = font,
		TextSize = TextMeasure.fitSize(use, words, font, size, min, room),
		TextColor3 = color,
		TextTruncate = Enum.TextTruncate.AtEnd,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

local function Picked(scope: Scope, props: Props): Instance
	local m = props.Model
	local layout = props.Layout
	local shown = scope:Computed(function(use): Model.Picked?
		local set = use(m.set)
		if set then
			return m.setCard(use, set, use(layout).sets == nil)
		elseif use(m.setsOpen) then
			return nil
		end
		return use(m.picked)
	end)
	return scope:New("Frame")({
		Name = "PickedCard",
		Position = scope:Computed(function(use): UDim2
			local r = use(layout).card
			return UDim2.fromOffset(r.left, r.top)
		end),
		Size = scope:Computed(function(use): UDim2
			local r = use(layout).card
			return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
		end),
		BackgroundColor3 = Theme.Paper.Sunken,
		Visible = scope:Computed(function(use): boolean
			return use(m.kind) ~= Model.TRANSMOG or use(m.set) ~= nil or use(m.setsOpen)
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = Theme.Stroke.Thin }),
			scope:Computed(function(use, s: Scope): { Instance }
				local l = use(layout)
				local compact = l.sets == nil
				local width, height = l.card.right - l.card.left, l.card.bottom - l.card.top
				local pad = if compact then PAD_COMPACT else PAD
				local body, bold = Theme.Fonts.Body, Theme.Fonts.BodyBold
				local card = use(shown)
				if not card then
					local hint = Text.get(use, if use(m.setsOpen) then "wardrobe.set.pick" else "wardrobe.pick")
					return {
						line(
							s,
							use,
							"Hint",
							hint,
							body,
							Theme.TextSize.Small,
							Theme.TextSize.Caption,
							Theme.Paper.TextMuted,
							pad,
							math.floor(height / 2) - 12,
							width - 2 * pad
						),
					}
				end
				local out: { Instance } = {}
				-- the buttons at the right end, the last one outermost
				local textSize = if compact then Theme.TextSize.Small else Theme.TextSize.Body
				local tall = if compact then l.hit else Theme.Size.ButtonHeight
				local right = width - pad
				for i = #card.actions, 1, -1 do
					local action = card.actions[i]
					local w = buttonWidth(use, action, textSize, compact)
					table.insert(
						out,
						Button(s, {
							Name = `Action{i}`,
							AnchorPoint = Vector2.new(1, 0.5),
							Position = UDim2.new(0, right, 0.5, 0),
							Size = UDim2.fromOffset(w, tall),
							TextSize = textSize,
							Variant = action.Variant,
							Text = action.Text,
							Price = if action.Price then Format.number(action.Price) else nil,
							PriceCurrency = "dragon",
							Disabled = action.Disabled,
							OnClick = action.Run,
						})
					)
					right -= w + GAP
				end
				if card.old then -- the list price, struck through, left of Buy
					local words = Format.number(card.old)
					local w = TextMeasure.width(use, words, body, Theme.TextSize.Small)
					table.insert(
						out,
						s:New("TextLabel")({
							Name = "OldPrice",
							AnchorPoint = Vector2.new(1, 0.5),
							Position = UDim2.new(0, right, 0.5, 0),
							Size = UDim2.fromOffset(w, 24),
							BackgroundTransparency = 1,
							RichText = true,
							Text = `<s>{words}</s>`,
							FontFace = body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.TextMuted,
						})
					)
					right -= w + GAP
				end
				local room = right - pad
				-- the name, its (i) and, for a worn pet, the way to its window
				local nameSize = if compact then Theme.TextSize.Body else Theme.TextSize.Large
				local nameRoom = room - TIP - 6
				local nameW = math.min(nameRoom, TextMeasure.width(use, card.name, Theme.Fonts.Display, nameSize))
				local top = if compact then 5 else 10
				table.insert(
					out,
					line(
						s,
						use,
						"PickedName",
						card.name,
						Theme.Fonts.Display,
						nameSize,
						Theme.TextSize.Small,
						Theme.Paper.Heading,
						pad,
						top,
						nameRoom
					)
				)
				local info = if compact and card.source ~= "" then `{card.source}.\n{card.info}` else card.info
				table.insert(
					out,
					InfoTip.new(s, {
						Name = "PickedInfo",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromOffset(pad + nameW + 6 + TIP / 2, top + math.floor((nameSize + 6) / 2)),
						Title = card.name,
						Text = info,
					})
				)
				local small, least = Theme.TextSize.Small, Theme.TextSize.Tiny
				if compact then
					local words = card.warn or card.sign
					table.insert(
						out,
						line(
							s,
							use,
							"Sign",
							words,
							body,
							Theme.TextSize.Caption + 1,
							least,
							if card.warn then Theme.Paper.Danger else Theme.Paper.Text,
							pad,
							34,
							room
						)
					)
					return out
				end
				table.insert(out, line(s, use, "Sign", card.sign, body, small, least, Theme.Paper.Text, pad, 44, room))
				local warn = card.warn
				local source = if warn then warn else card.source
				local bag = card.bag and warn == nil
				local at = pad + (if bag then BAG + 8 else 0)
				if bag then
					table.insert(
						out,
						ArtIcon(s, {
							Key = UiArt.hudIcon("premium"),
							Glyph = "◆",
							GlyphColor = Theme.Paper.Label,
							AnchorPoint = Vector2.new(0, 0.5),
							Position = UDim2.fromOffset(pad, 82),
							Size = UDim2.fromOffset(BAG, BAG),
							Label = { FontFace = bold, TextSize = small },
						})
					)
				end
				local link = card.link
				local linkW = if link
					then TextMeasure.width(use, link.Text, bold, small) + 2 * Theme.Padding.Small
					else 0
				local sourceW = if link
					then math.min(room - linkW - 6, TextMeasure.width(use, source, bold, small))
					else pad + room - at
				table.insert(
					out,
					line(
						s,
						use,
						"Source",
						source,
						bold,
						small,
						least,
						if warn then Theme.Paper.Danger else Theme.Paper.Label,
						at,
						70,
						sourceW
					)
				)
				if link then
					table.insert(
						out,
						Button(s, {
							Name = "Link",
							Variant = "ghost",
							Position = UDim2.fromOffset(at + sourceW + 6, 62),
							Size = UDim2.fromOffset(linkW, 40),
							TextSize = small,
							Text = link.Text,
							OnClick = link.Run,
						})
					)
				end
				return out
			end) :: any,
		},
	})
end

return Picked
