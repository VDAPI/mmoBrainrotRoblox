--!strict
-- Horizontal tab strip. The caller renders the content for Fusion.peek(Selected). S98: `Scroll` puts the strip in a
-- horizontal ScrollingFrame (many tabs on a phone, e.g. the quest journal's six categories).
-- S135: parchment cards: the selected tab is the page colour with an iron frame and an open bottom (it joins the
-- content under it), the others sunken with muted text; >= 44 px high. `Surface = "iron"` on dark backgrounds.
-- Owner 2026-11-10 ("too much text, things covering each other"), UI package C: no tab is ever out of reach (the
-- quest journal's "Tygodniowe" stood past the strip's end). When the labels do not fit the strip, the whole row first
-- takes less padding, then the smaller text (Logic/WindowFrame.tabFit, one look for the row), and past that it
-- scrolls sideways with ‹ / › at an edge that hides tabs; the selected tab is scrolled into view. The strip is
-- Theme.Size.TabHeight (44) high; a caller's Size sets its width and, until the window adopts the token, its height.
-- `Scroll` keeps the thin scroll bar under the row (and the room for it).
-- Review 2026-11-10: the tabs are as tall as the strip again (less the bar's room; Logic/WindowFrame.tabStrip): the
-- selected card's frame has its room in a band above the strip, where it took 2 px off every tab inside it, and the
-- bar no longer shrinks them while it shows. The ‹ / › are a whole touch target on a touch screen.
-- Owner 2026-12-09 (the wooden board, UI/Wood): the tabs are stone, like his reference's: a stone face with a lit top
-- edge and a dark outline, the chosen one lighter with white text, the others darker with a muted label; when the row
-- fits the strip, every tab takes the same width (at most MAX_WIDTH), so the row reads as one band of stone.
-- HUD R02 F0b-1 (art/zespol/hud/okno, P4): the chosen tab is the board's navy with an amber top edge and the heading
-- colour (it joins the board under it), the others stay stone with a muted label. A tab may carry a counter (`count`:
-- things waiting there, an amber pill right of its label; 0 or nil hides it).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Sounds)
local TextCaps = require(ReplicatedStorage.Shared.Logic.TextCaps)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)
local Wood = require(script.Parent.Parent.Wood)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

-- Audit R01 (guild window P2, P6): `icon` stands before the label (a tab may be its icon alone: label ""), `badge`
-- lights a small "!" in the tab's corner while something waits there.
export type Tab = {
	id: string,
	label: UsedAs<string>,
	count: UsedAs<number?>?, -- HUD R02: the amber counter (0 / nil: none)
	icon: string?,
	art: string?, -- 2026-12-24: the icon's picture (Logic/UiArt key); `icon` is then its plain fallback glyph
	badge: UsedAs<boolean>?,
}

export type Props = {
	Tabs: { Tab },
	Selected: Fusion.Value<string>,
	Size: UsedAs<UDim2>?, -- default: full width, Theme.Size.TabHeight high (plus the scroll bar with `Scroll`)
	Position: UsedAs<UDim2>?,
	LayoutOrder: UsedAs<number>?,
	Scroll: boolean?, -- S98: the thin scroll bar under the row
	Surface: Theme.SurfaceName?, -- S135 (default "paper")
}

-- S98: the thin scroll bar under a scrolling strip (WindowFrame.TAB_BAR keeps the room for it)
local BAR = 4
-- The selected card's frame stands outside its button: the strip keeps this much room around the row for it.
local EDGE = WindowFrame.TAB_EDGE
-- A ruler of this many virtual pixels measures the strip's scale (the layer's and an opening window's together).
local RULER = 100
-- Owner 2026-12-09: the widest a tab of an even row grows.
local MAX_WIDTH = 240
-- HUD R02: the chosen tab's amber top edge.
local EDGE_TOP = 3
-- A tab's picture: its side and the gap to the label.
local ART = 22
local ART_GAP = 5

-- The width of ‹ / › on this device.
local function chevronWidth(touch: boolean): number
	return if touch then WindowFrame.TAB_CHEVRON_TOUCH else WindowFrame.TAB_CHEVRON
end

local function Tabs(scope: Scope, props: Props): Instance
	local roles = Theme.surface(props.Surface)
	local heights = WindowFrame.tabStrip(props.Scroll)
	local barSpace = heights.bar

	-- Measured on screen (screen pixels): the strip, a ruler, the row's first and last tab.
	local stripPos = scope:Value(Vector2.zero)
	local stripSize = scope:Value(Vector2.zero)
	local ruler = scope:Value(Vector2.zero)
	local firstPos = scope:Value(Vector2.zero)
	local lastPos = scope:Value(Vector2.zero)
	local lastSize = scope:Value(Vector2.zero)

	-- Each tab's text as measured: its icon (a picture takes a glyph's room), then its label.
	local labelOf: { UsedAs<string> } = {}
	for index, tab in props.Tabs do
		local icon = tab.icon
		labelOf[index] = if icon
			then scope:Computed(function(use): string
				local label = use(tab.label)
				return if label == "" then icon else `{icon} {label}`
			end)
			else tab.label
	end

	-- The look of the row for the strip's width (virtual pixels of the strip).
	local fit = scope:Computed(function(use): WindowFrame.TabFit
		local labels = {}
		for index in props.Tabs do
			table.insert(labels, use(labelOf[index]))
		end
		local unit = use(ruler).X / RULER
		local room = if unit > 0 then use(stripSize).X / unit - 2 * EDGE else math.huge
		return WindowFrame.tabFit(labels, room)
	end)
	local padding = scope:Computed(function(use): UDim
		return UDim.new(0, use(fit).pad)
	end)
	local textSize = scope:Computed(function(use): number
		return use(fit).size
	end)
	-- the drawn width of a tab (without its counter): a picture's room is its own, not the glyph's
	local function drawnWidth(use: Fusion.Use, index: number, tab: Tab, size: number): number
		if not tab.art then
			return TextMeasure.width(use, use(labelOf[index]), Theme.Fonts.BodyBold, size)
		end
		local text = TextMeasure.width(use, use(tab.label), Theme.Fonts.BodyBold, size)
		return ART + (if text > 0 then ART_GAP + text else 0)
	end
	-- HUD R02: each tab's counter text and the room it takes right of the label (0 without one).
	local countText: { [string]: Fusion.Computed<string> } = {}
	local badgeRoom: { [string]: Fusion.Computed<number> } = {}
	for _, tab in props.Tabs do
		local count = tab.count
		local text = scope:Computed(function(use): string
			return Wood.countText(if count ~= nil then use(count) else nil)
		end)
		countText[tab.id] = text
		badgeRoom[tab.id] = scope:Computed(function(use): number
			local w = Wood.badgeWidth(use, use(text))
			return if w > 0 then w + Wood.BADGE_GAP else 0
		end)
	end
	-- Owner 2026-12-09: one width for every tab when the row fits (nil: each as wide as its label, the strip scrolls).
	local even = scope:Computed(function(use): number?
		local f = use(fit)
		local unit = use(ruler).X / RULER
		if f.scroll or unit <= 0 then
			return nil
		end
		local room = use(stripSize).X / unit - 2 * EDGE
		local count = #props.Tabs
		local each = math.floor((room - (count - 1) * WindowFrame.TAB_GAP) / count)
		for index, tab in props.Tabs do
			if
				(
						if tab.art
							then drawnWidth(use, index, tab, f.size)
							else TextCaps.width(TextCaps.plain(use(labelOf[index])), f.size)
					)
					+ 2 * f.pad
					+ use(badgeRoom[tab.id])
				> each
			then
				return nil
			end
		end
		return math.min(each, MAX_WIDTH)
	end)

	local buttons: { GuiObject } = {}
	for index, tab in props.Tabs do
		local isSelected = scope:Computed(function(use): boolean
			return use(props.Selected) == tab.id
		end)
		local hovered = scope:Value(false)
		local art = tab.art
		-- the picture's room left of the label (none for a tab that is its picture alone)
		local artRoom = scope:Computed(function(use): number
			return if art and use(tab.label) ~= "" then ART + ART_GAP else 0
		end)
		local properties: { [any]: any } = {
			Name = tab.id,
			LayoutOrder = index,
			AutoButtonColor = false,
			-- owner 2026-12-09 ("..."): a tab as wide as its label is measured (UI/TextMeasure), not AutomaticSize,
			-- which rounded it a pixel short under the UI scale and cut its label to "…"
			Size = scope:Computed(function(use): UDim2
				local width = use(even)
				if not width then
					local f = use(fit)
					width = drawnWidth(use, index, tab, f.size) + 2 * f.pad + use(badgeRoom[tab.id])
				end
				return UDim2.new(0, width, 1, -barSpace)
			end),
			-- stone: the chosen tab lighter (white text), a hovered one a step lighter, the others the dark face
			-- HUD R02: the chosen tab is the board's navy, the others stone (a hovered one a step lighter)
			BackgroundColor3 = scope:Computed(function(use): Color3
				return if use(isSelected) then Wood.Tokens.Raised else Wood.stoneFace(false, use(hovered))
			end),
			Text = if art then tab.label else labelOf[index],
			FontFace = Theme.Fonts.BodyBold,
			TextSize = textSize,
			TextColor3 = scope:Computed(function(use): Color3
				return if use(isSelected) then Wood.Tokens.Heading else Theme.Stone.TextMuted
			end),
			TextWrapped = false,
			TextTruncate = Enum.TextTruncate.AtEnd,
			[OnEvent("MouseEnter")] = function()
				hovered:set(true)
			end,
			[OnEvent("MouseLeave")] = function()
				hovered:set(false)
			end,
			[OnEvent("Activated")] = function()
				Sounds.play("click")
				props.Selected:set(tab.id)
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIPadding")({
					PaddingLeft = if art
						then scope:Computed(function(use): UDim
							return UDim.new(0, use(fit).pad + use(artRoom))
						end)
						else padding,
					-- the counter stands in the right padding, past the label
					PaddingRight = scope:Computed(function(use): UDim
						return UDim.new(0, use(fit).pad + use(badgeRoom[tab.id]))
					end),
				}),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Thin,
					Color = Theme.Stone.Edge,
				}),
				Wood.stoneLight(scope),
				Wood.bevel(
					scope,
					scope:Computed(function(use): boolean
						return not use(isSelected)
					end)
				),
				-- HUD R02: the chosen tab's amber top edge (inside its padding: the frame spans the padding back)
				scope:New("Frame")({
					Name = "Mark",
					Position = scope:Computed(function(use): UDim2
						return UDim2.fromOffset(-use(fit).pad - use(artRoom), 0)
					end),
					Size = scope:Computed(function(use): UDim2
						return UDim2.new(1, use(fit).pad * 2 + use(artRoom) + use(badgeRoom[tab.id]), 0, EDGE_TOP)
					end),
					BackgroundColor3 = Wood.Tokens.Amber,
					BorderSizePixel = 0,
					Visible = isSelected,
					[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 2) }),
				}),
				-- the tab's picture right before its label (in the middle when it stands alone)
				if art
					then ArtIcon(scope, {
						Name = "TabArt",
						Key = art,
						Glyph = tab.icon or "◆",
						GlyphColor = Wood.Tokens.Heading,
						AnchorPoint = Vector2.new(0, 0.5),
						Position = scope:Computed(function(use): UDim2
							local text = TextMeasure.width(use, use(tab.label), Theme.Fonts.BodyBold, use(fit).size)
							if text <= 0 then
								return UDim2.new(0.5, -ART / 2, 0.5, 0)
							end
							return UDim2.new(0.5, -(text - TextMeasure.SLACK) / 2 - ART - ART_GAP, 0.5, 0)
						end),
						Size = UDim2.fromOffset(ART, ART),
						Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
					}) :: any
					else nil,
				Wood.badge(scope, {
					Text = countText[tab.id],
					AnchorPoint = Vector2.new(1, 0.5),
					Position = scope:Computed(function(use): UDim2
						return UDim2.new(1, use(badgeRoom[tab.id]), 0.5, 0)
					end),
				}),
				-- audit R01: the "!" while something waits in the tab (inside its corner: the strip clips past it)
				if tab.badge
					then scope:New("TextLabel")({
							Name = "Badge",
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.new(1, -2, 0, 3),
							Size = UDim2.fromOffset(18, 18),
							BackgroundColor3 = Theme.Iron.Danger,
							Visible = tab.badge,
							Text = "!",
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Caption,
							TextColor3 = Theme.Iron.DangerText,
							ZIndex = 2,
							[Children] = {
								scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
								-- the tab's padding would push it in: it stands against the tab's own edge
								scope:New("UIStroke")({ Color = Theme.Stone.Edge, Thickness = 1 }),
							},
						}) :: any
					else nil,
			},
		}
		-- the row's ends tell whether tabs stand past an edge of the strip
		if index == 1 then
			properties[Out("AbsolutePosition")] = firstPos
		end
		if index == #props.Tabs then
			properties[Out("AbsolutePosition")] = lastPos
			properties[Out("AbsoluteSize")] = lastSize
		end
		table.insert(buttons, scope:New("TextButton")(properties) :: GuiObject)
	end

	local strip: ScrollingFrame
	strip = scope:New("ScrollingFrame")({
		Name = "Strip",
		-- the band above the strip for the selected card's frame (WindowFrame.tabStrip): the row keeps the strip's height
		Position = UDim2.fromOffset(0, -EDGE),
		Size = UDim2.new(1, 0, 1, EDGE),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.X,
		ScrollingDirection = Enum.ScrollingDirection.X,
		ScrollBarThickness = if props.Scroll then BAR else 0,
		ScrollBarImageColor3 = roles.TextMuted,
		VerticalScrollBarInset = Enum.ScrollBarInset.None,
		-- the bar draws in the room kept under the row, never taking it from the tabs
		HorizontalScrollBarInset = Enum.ScrollBarInset.None,
		[Out("AbsolutePosition")] = stripPos,
		[Out("AbsoluteSize")] = stripSize,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, WindowFrame.TAB_GAP),
			}),
			-- room for the selected card's frame, which a scrolling strip would cut off (the band above the strip)
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, EDGE),
				PaddingLeft = UDim.new(0, EDGE),
				PaddingRight = UDim.new(0, EDGE),
			}),
			buttons :: any,
		},
	}) :: ScrollingFrame

	-- Screen pixels per virtual pixel of the strip.
	local function unit(): number
		local measuredRuler = Fusion.peek(ruler).X
		return if measuredRuler > 0 then measuredRuler / RULER else 1
	end

	-- Scrolls by `pages` widths of the strip (negative: back), within the row.
	local function scrollBy(pages: number)
		local width = strip.AbsoluteWindowSize.X / unit()
		local most = math.max(0, (strip.AbsoluteCanvasSize.X - strip.AbsoluteWindowSize.X) / unit())
		local x = math.clamp(strip.CanvasPosition.X + pages * width * 0.7, 0, most)
		strip.CanvasPosition = Vector2.new(x, 0)
	end

	-- The selected tab in view (it may stand past an edge after a choice from the code or a narrower window).
	local function reveal()
		local index = 0
		for i, tab in props.Tabs do
			if tab.id == Fusion.peek(props.Selected) then
				index = i
			end
		end
		local button = buttons[index]
		if not button or strip.AbsoluteWindowSize.X <= 0 then
			return
		end
		local u = unit()
		local left = (button.AbsolutePosition.X - strip.AbsolutePosition.X) / u
		local right = left + button.AbsoluteSize.X / u
		local width = strip.AbsoluteWindowSize.X / u
		-- clear of this device's ‹ / › (a touch one is wider)
		local now = strip.CanvasPosition.X
		local x = WindowFrame.tabReveal(left, right, width, now, chevronWidth(Fusion.peek(Device.Touch)))
		if x ~= now then
			strip.CanvasPosition = Vector2.new(x, 0)
		end
	end
	scope:Observer(props.Selected):onChange(function()
		task.defer(reveal)
	end)
	task.delay(0.1, function()
		if strip.Parent then
			reveal()
		end
	end)

	-- ‹ / › while tabs stand past that edge of the strip.
	local function chevron(right: boolean): Instance
		local shown = scope:Computed(function(use): boolean
			if #props.Tabs < 2 then
				return false
			end
			local from = use(stripPos).X
			local to = from + use(stripSize).X
			if right then
				return use(lastPos).X + use(lastSize).X > to + 1
			end
			return use(firstPos).X < from - 1
		end)
		return scope:New("TextButton")({
			Name = if right then "More" else "Back",
			AnchorPoint = Vector2.new(if right then 1 else 0, 0),
			Position = UDim2.fromScale(if right then 1 else 0, 0),
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(0, chevronWidth(use(Device.Touch)), 1, -barSpace)
			end),
			Visible = shown,
			AutoButtonColor = false,
			BackgroundColor3 = Theme.Stone.Selected,
			BackgroundTransparency = 0.05,
			Text = if right then "›" else "‹",
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Body,
			TextColor3 = Theme.Stone.Text,
			ZIndex = 4,
			[OnEvent("Activated")] = function()
				Sounds.play("click")
				scrollBy(if right then 1 else -1)
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			},
		})
	end

	return scope:New("Frame")({
		Name = "Tabs",
		Size = props.Size or UDim2.new(1, 0, 0, heights.height),
		Position = props.Position,
		LayoutOrder = props.LayoutOrder,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Ruler",
				BackgroundTransparency = 1,
				Size = UDim2.fromOffset(RULER, 0),
				[Out("AbsoluteSize")] = ruler,
			}),
			strip,
			chevron(false),
			chevron(true),
		},
	})
end

return Tabs
