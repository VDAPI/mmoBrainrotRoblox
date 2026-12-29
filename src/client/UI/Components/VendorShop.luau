--!strict
-- One shop for every NPC that sells items (owner 2026-12-09: "Zrób żeby u handlarzy sprzedających itemy były te same
-- interfejsy i fajnie poukładane tematycznie itemy"): the shop's Buy tab (general and class vendors), the backpack
-- merchant, the Portal Master, the Huntmaster, the wandering merchant and the Arena Master's token shop.
-- Logic/GearLayout.VENDOR holds its numbers:
--   * the top row: the vendor's tabs or its short line on the left (an "i" with the rules), the wallet on the right
--     (the currencies this vendor takes, each with its icon);
--   * the shelf: the goods in themed groups, each a header (its "i" where the group needs a word) over a grid of cards:
--     the icon (an item's tooltip with its stats on hover, a long press on touch; a cosmetic, a chest or a random
--     piece of gear its name and line), its price under it, a corner badge (a weekly or visit limit, how many the
--     character carries, ✓ owned); a card that cannot be bought now is dimmed;
--   * the bar under the shelf: a click or a tap picks a card for it: its name, one line (the price, the limit, why not
--     in red), the amount (− n + Max) for what can be bought in numbers and the vendor's buttons.
-- Each window still decides what it sells and how a purchase goes (its remote, a question first); this module draws.
--
--   VendorShop.new(scope, { Wallet = ..., Line = ..., Groups = ..., Entries = ... })   -- a whole vendor window
--   VendorShop.shelf / VendorShop.bar / VendorShop.wallet                              -- its parts (ShopWindow)
-- R02 (hud.sloty P6): the price under a card is a dark plaque, its amount red while the
-- wallet does not cover one piece; the bar's main button (a "primary" action of a priced card) is Button's price
-- variant (the action, then the price of the amount picked, red while short) when both fit its width, and the line
-- under the name then drops its own price. The wallet comes from VendorShop.new, or `wallet` of shelf / bar.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Button)
local CurrencyIcon = require(script.Parent.CurrencyIcon)
local DragDrop = require(script.Parent.Parent.DragDrop)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local InfoTip = require(script.Parent.InfoTip)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local LeadIcon = require(script.Parent.LeadIcon)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Sounds = require(script.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Tooltip)
local TooltipModel = require(ReplicatedStorage.Shared.Logic.TooltipModel)
local Types = require(ReplicatedStorage.Shared.Types)
local ViewSize = require(script.Parent.Parent.ViewSize)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use
type UsedAs<T> = Fusion.UsedAs<T>

local V = GearLayout.VENDOR

export type Price = { currency: CurrencyIcon.Currency, amount: number }

-- A button of the bar: `Run(n)` buys n (the amount; 1 without one).
export type Action = {
	Text: string,
	Run: (n: number) -> (),
	Variant: Button.Variant?, -- default "primary"
	Disabled: boolean?,
	Width: number?, -- default GearLayout.VENDOR.button
	Cost: Price?, -- its price beside the text of a button that is not the priced one (its picture and the amount)
	TextSize: number?, -- default Body (Small on a button narrower than GearLayout.VENDOR.button)
}

export type Entry = {
	Key: string,
	Group: string, -- the id of its group (Props.Groups)
	Name: string, -- the bar's first line
	NameColor: Color3?, -- a rarity's colour
	Line: string?, -- what it does: a wide card's line (default Note), and the bar's while there is no Note
	Price: Price?, -- under the icon: one piece's price
	-- builds the icon in a box GearLayout.VENDOR.icon wide (an ItemSlot with its tooltip, ItemIcon centred, ArtIcon)
	Icon: (s: Scope, size: number) -> Instance,
	BarName: string?, -- the bar's first line where the card's name alone says too little ("1 h")
	Big: boolean?, -- a wide card whose name is what tells the goods apart (a duration): larger
	Tip: string?, -- the hover line of an icon that is no item slot (its name and what it is)
	TipDetails: string?,
	Badge: string?, -- the corner badge: "1/2", "×3", "✓"; class vendors 2026-12-15: "▲" better than worn, "=" as good
	BadgeColor: Color3?, -- the badge's text colour (default Theme.Paper.Heading)
	Short: boolean?, -- 2026-12-15: not enough of the currency for one piece: the price in red
	Caption: string?, -- under the icon where a card without a price has none (the wardrobe: an owned look's name)
	Dim: boolean?, -- cannot be bought now (level, class, limit, owned)
	Note: string?, -- the bar's second line (rich text: the reason in red)
	More: string?, -- the shop's only good: how to use it, behind the "i" on its card
	Own: number?, -- how many the character carries: the bar's second line while there is no Note
	Stats: { Stat }?, -- a wide card's numbers in fixed columns, in place of its line
	Lock: string?, -- a red strip over the icon ("Lv 45") where the item slot has none of its own
	Framed: boolean?, -- a picture that is no item slot stands on a slot's tile, like the goods beside it
	Max: number?, -- the amount goes up to this (more than 1: − n + Max)
	Afford: number?, -- what Max picks at most (the wallet's share); default Max
	Actions: { Action },
}

-- One number of a wide card; `Better`: beats what the character has (green).
export type Stat = { Label: string, Value: string, Better: boolean? }

-- `Section`: groups with the same one stand under its header on a grid of equal columns (a class vendor).
export type Group = { Id: string, Title: string, Info: string?, Section: string? }

export type Props = {
	Groups: UsedAs<{ Group }>,
	Entries: UsedAs<{ Entry }>,
	Wallet: UsedAs<{ Price }>,
	Line: UsedAs<string?>?, -- the vendor's short line in the top row (rich text)
	LineColor: UsedAs<Color3?>?, -- Theme.Paper.Warning while the player is not at the vendor
	Info: UsedAs<string?>?, -- the rules behind the line's "i"
	Empty: UsedAs<string?>?, -- shown when there is nothing to buy
	Bare: boolean?, -- no top row: the window shows the line and the wallet itself (the arena)
}

local VendorShop = {}

-- A shop with up to this many goods shows them as wide cards, two in a row: icon, name, what it does, price.
VendorShop.WIDE_MAX = 6
local WIDE_H = 92
-- A wide card's two columns of numbers: the room of their labels.
local STAT_LABEL = { 84, 74 }
-- A section's column (a group of up to two cards), four in a row on a PC and on a phone.
local COLUMN = 198
local COLUMN_GAP = 16
-- A group of up to this many cards stands beside its neighbours; a larger one takes the whole width.
local GROUP_MAX = 6

-- The bar's width until it is measured: an NPC window's content on PC (WindowFrame.NPC less its padding).
VendorShop.WIDTH = 1036
-- The bar's height (the wardrobe places its own bar under its shelf).
VendorShop.BAR = V.bar
-- The least height of a bare vendor's (Props.Bare): one group's header over a row of cards, the bar.
VendorShop.MIN_HEIGHT = V.header + 4 + V.card.h + 10 + V.gap + V.bar

local RED = Theme.hex(Theme.Paper.Danger)
local AMBER = Theme.hex(Theme.Paper.Warning)
-- R02: the card's price plaque (height, how far it lies over the icon's lower edge, side padding, coin size)
local PLAQUE_H = 22
local PLAQUE_OVER = 0 -- under the icon: the slot's own strip ("Lv 45") and tier plaque stay readable
local WALLET_ROOM = 300 -- the top row's right end: two currencies
local PLAQUE_PAD = 6 -- the most; a long amount takes it down to 2 so the plaque stays inside the card
local PRICE_ICON = 15

-- R02: the plaque's width for an amount `priceWidth` px wide: icon, gap, amount and its side padding (6 px, down to
-- 2 when the card is tight), never wider than the card less 2 px a side (tests/gearlayout.spec mirrors it).
function VendorShop.plaqueWidth(priceWidth: number): number
	local content = PRICE_ICON + 3 + priceWidth
	local room = V.card.w - 4
	local pad = math.clamp(math.floor((room - content) / 2), 2, PLAQUE_PAD)
	return math.min(room, content + 2 * pad)
end

-- "<font color=red>text</font>" for a bar line's reason
function VendorShop.red(text: string): string
	return `<font color="{RED}">{text}</font>`
end

-- The same for what may wait: goods bought ahead of their level (owner 2026-12-29).
function VendorShop.later(text: string): string
	return `<font color="{AMBER}">{text}</font>`
end

-- R02: true while `wallet` (the vendor's currencies) does not cover `amount` of `currency`; false without a wallet or
-- when it does not list the currency.
local function short(wallet: { Price }?, currency: CurrencyIcon.Currency, amount: number): boolean
	if not wallet then
		return false
	end
	for _, have in wallet do
		if have.currency == currency then
			return have.amount < amount
		end
	end
	return false
end

-- A price as the shelf shows it: whole up to 99 999, then short ("120,5k").
local function amountText(use: Use, n: number): string
	if n < 100000 then
		return Format.number(n)
	end
	return Format.short(n, Text.get(use, "format.decimal"))
end

-- The wallet: a chip per currency (its icon and the amount), right-aligned in the top row.
function VendorShop.wallet(
	scope: Scope,
	prices: UsedAs<{ Price }>,
	props: { Position: UDim2?, AnchorPoint: Vector2? }?
): Instance
	return scope:New("Frame")({
		Name = "Wallet",
		AnchorPoint = if props and props.AnchorPoint then props.AnchorPoint else Vector2.new(1, 0),
		Position = if props and props.Position then props.Position else UDim2.fromScale(1, 0),
		Size = UDim2.new(0.6, 0, 0, V.top - V.gap),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 14),
			}),
			scope:Computed(function(use, s: Scope): { Instance }
				local out: { Instance } = {}
				for i, price in use(prices) do
					local text = Format.number(price.amount)
					table.insert(
						out,
						s:New("Frame")({
							Name = price.currency,
							LayoutOrder = i,
							Size = UDim2.fromOffset(
								24 + 6 + TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Body),
								V.top - V.gap
							),
							BackgroundTransparency = 1,
							[Children] = {
								s:New("UIListLayout")({
									FillDirection = Enum.FillDirection.Horizontal,
									VerticalAlignment = Enum.VerticalAlignment.Center,
									SortOrder = Enum.SortOrder.LayoutOrder,
									Padding = UDim.new(0, 6),
								}),
								CurrencyIcon(s, {
									Currency = price.currency,
									Size = UDim2.fromOffset(24, 24),
									LayoutOrder = 1,
								}),
								s:New("TextLabel")({
									LayoutOrder = 2,
									Size = UDim2.new(
										0,
										TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Body),
										1,
										0
									),
									BackgroundTransparency = 1,
									Text = text,
									FontFace = Theme.Fonts.BodyBold,
									TextSize = Theme.TextSize.Body,
									TextColor3 = Theme.Paper.Heading,
									TextXAlignment = Enum.TextXAlignment.Left,
								}),
							},
						})
					)
				end
				return out
			end) :: any,
		},
	})
end

-- A click picks the card; a touch picks it only when it ends near where it began (a swipe that scrolls the shelf keeps
-- the pick) and not on something that blocks taps (DragDrop: the tooltip of the tapped slot).
local function pickOn(s: Scope, gui: GuiObject, pick: () -> ())
	local touchFrom: Vector2? = nil
	table.insert(
		s,
		gui.InputBegan:Connect(function(input: InputObject)
			local kind = input.UserInputType
			if kind == Enum.UserInputType.MouseButton1 then
				pick()
			elseif kind == Enum.UserInputType.Touch then
				local at = Vector2.new(input.Position.X, input.Position.Y)
				touchFrom = if DragDrop.IsBlocked(at) then nil else at
			end
		end)
	)
	table.insert(
		s,
		gui.InputEnded:Connect(function(input: InputObject)
			if input.UserInputType ~= Enum.UserInputType.Touch then
				return
			end
			local from = touchFrom
			touchFrom = nil
			local at = Vector2.new(input.Position.X, input.Position.Y)
			if from and (at - from).Magnitude <= DragDrop.TAP_SLOP and not DragDrop.IsBlocked(at) then
				pick()
			end
		end)
	)
end

-- A wide card's texts: the name, then what it does on up to two lines. The shop's only good (`one`) has how many the
-- character carries there: the bar says what it does.
local function wideText(s: Scope, use: Use, entry: Entry, one: boolean): Instance
	local left = 12 + V.icon + 12
	local line = entry.Line or entry.Note or ""
	if one and entry.Own then
		line = Text.get(use, "shop.have", { n = entry.Own })
	end
	local nameH = if entry.Big then 30 else 22
	local stats: { Instance } = {}
	local numbers: { Stat } = entry.Stats or {}
	for i, stat in numbers do
		-- two columns, the values under one another
		local column, row = (i - 1) % 2, (i - 1) // 2
		table.insert(
			stats,
			s:New("TextLabel")({
				Name = "StatLabel",
				Position = UDim2.new(column * 0.5, -column * 36, 0, 26 + row * 22),
				Size = UDim2.fromOffset(STAT_LABEL[column + 1], 20),
				BackgroundTransparency = 1,
				Text = stat.Label,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				ZIndex = 2,
			})
		)
		table.insert(
			stats,
			s:New("TextLabel")({
				Name = "StatValue",
				Position = UDim2.new(column * 0.5, STAT_LABEL[column + 1] - column * 36, 0, 26 + row * 22),
				Size = UDim2.fromOffset(48, 20),
				BackgroundTransparency = 1,
				Text = stat.Value,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = if stat.Better then Theme.Paper.Success else Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				ZIndex = 2,
			})
		)
	end
	return s:New("Frame")({
		Name = "Text",
		Position = UDim2.fromOffset(left, 8),
		Size = UDim2.new(1, -left - 10, 1, -14),
		BackgroundTransparency = 1,
		ZIndex = 2,
		[Children] = {
			s:New("TextLabel")({
				Name = "CardName",
				-- the badge stands at the right end of this line
				Size = UDim2.new(1, if entry.Badge then -86 elseif one then -30 else 0, 0, nameH),
				BackgroundTransparency = 1,
				Text = entry.Name,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = if entry.Big then Theme.TextSize.Large else Theme.TextSize.Small,
				TextColor3 = entry.NameColor or Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				ZIndex = 2,
			}),
			stats :: any,
			s:New("TextLabel")({
				Name = "CardLine",
				Visible = #stats == 0,
				Position = UDim2.fromOffset(0, nameH + 2),
				Size = UDim2.new(1, -96, 1, -(nameH + 2)), -- the price stands at the right
				BackgroundTransparency = 1,
				RichText = true,
				TextWrapped = true,
				Text = line,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextYAlignment = Enum.TextYAlignment.Top,
				TextTruncate = Enum.TextTruncate.AtEnd,
				ZIndex = 2,
			}),
		},
	})
end

-- One card of the shelf: the icon, the price under it, the corner badge; lit while picked, dimmed when it cannot be
-- bought now.
local function card(
	s: Scope,
	use: Use,
	entry: Entry,
	order: number,
	picked: Fusion.Value<string?>,
	wallet: { Price }?,
	wide: boolean?,
	one: boolean? -- the shop's only good: its price only on the button, how to use it behind an "i"
): Instance
	local side = V.icon
	local isPicked = s:Computed(function(use2): boolean
		return use2(picked) == entry.Key
	end)
	local function pick()
		if Fusion.peek(picked) ~= entry.Key then
			Sounds.play("click")
		end
		picked:set(entry.Key)
	end
	local icon = entry.Icon(s, side)
	if icon:IsA("GuiObject") then
		pickOn(s, icon, pick)
	end
	local hit = s:New("TextButton")({
		Name = "Hit",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Text = "",
		ZIndex = 1,
	}) :: GuiObject
	pickOn(s, hit, pick)
	local price = if one then nil else entry.Price
	local priceText = if price then amountText(use, price.amount) else ""
	local priceWidth = if price
		then TextMeasure.width(use, priceText, Theme.Fonts.BodyBold, Theme.TextSize.Small)
		else 0
	-- 2026-12-15 (shops): the caller's Short; R02 sloty: else the wallet against one piece
	local priceShort = entry.Short == true or (price ~= nil and short(wallet, price.currency, price.amount))
	local priceColor = if priceShort
		then Theme.Iron.Danger
		elseif entry.Dim then Theme.Iron.TextMuted
		else Theme.Iron.Text
	local badge = entry.Badge
	local root = s:New("Frame")({
		Name = entry.Key,
		LayoutOrder = order,
		Size = if wide then UDim2.new(0.5, 0, 0, WIDE_H) else UDim2.fromOffset(V.card.w, V.card.h),
		BackgroundColor3 = s:Computed(function(use2): Color3
			return if use2(isPicked) then Theme.Paper.Selected else Theme.Paper.Sunken
		end),
		BackgroundTransparency = s:Computed(function(use2): number
			return if use2(isPicked) then 0.1 else 0.4
		end),
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Brass.Frame,
				Thickness = 2,
				Enabled = isPicked,
			}),
			hit,
			s:New("Frame")({
				Name = "IconBox",
				Position = if wide
					then UDim2.fromOffset(12, (WIDE_H - side) / 2)
					else UDim2.fromOffset((V.card.w - V.icon) / 2, 6),
				Size = UDim2.fromOffset(side, side),
				BackgroundColor3 = Theme.Paper.Raised,
				BackgroundTransparency = if entry.Framed then 0 else 1,
				ZIndex = 2,
				[Children] = {
					if entry.Framed
						then {
							s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
							s:New("UIStroke")({
								Color = Theme.Paper.Border,
								Thickness = Theme.Stroke.Thick,
								Transparency = 0.2,
							}),
						}
						else nil :: any,
					icon,
					-- dimmed: a shade over the icon (it lets the pointer through, so the tooltip still shows)
					if entry.Dim
						then s:New("Frame")({
							Name = "Dim",
							Size = UDim2.fromScale(1, 1),
							BackgroundColor3 = Theme.Shade,
							BackgroundTransparency = 0.72,
							Active = false,
							ZIndex = 8,
							[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						})
						else nil :: any,
					if entry.Lock
						then s:New("TextLabel")({
							Name = "Lock",
							AnchorPoint = Vector2.new(0, 1),
							Position = UDim2.fromScale(0, 1),
							Size = UDim2.new(1, 0, 0, 16),
							BackgroundColor3 = Theme.Badge.Req,
							BackgroundTransparency = 0.1,
							Text = entry.Lock,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Tiny,
							TextColor3 = Theme.Badge.ReqText,
							ZIndex = 9,
							[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						})
						else nil :: any,
				} :: any,
			}),
			if wide then wideText(s, use, entry, one == true) else nil :: any,
			if one and entry.More
				then InfoTip.new(s, {
					Text = entry.More,
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -10, 0, 10),
					ZIndex = 4,
				})
				else nil :: any,
			-- the price under the icon: a dark plaque (R02), red while short
			if price
				then s:New("Frame")({
					Name = "Price",
					AnchorPoint = if wide then Vector2.new(1, 1) else Vector2.new(0.5, 0),
					Position = if wide then UDim2.new(1, -8, 1, -7) else UDim2.new(0.5, 0, 0, 6 + V.icon - PLAQUE_OVER),
					Size = UDim2.fromOffset(VendorShop.plaqueWidth(priceWidth), PLAQUE_H),
					BackgroundColor3 = Theme.Iron.Sunken,
					BackgroundTransparency = 0.08,
					ZIndex = 3,
					[Children] = {
						s:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
						s:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Color = Theme.Brass.Dark, -- a price out of reach is red by its number alone
							Thickness = 1,
						}),
						s:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							HorizontalAlignment = Enum.HorizontalAlignment.Center,
							VerticalAlignment = Enum.VerticalAlignment.Center,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 3),
						}),
						CurrencyIcon(s, {
							Currency = price.currency,
							Size = UDim2.fromOffset(PRICE_ICON, PRICE_ICON),
							LayoutOrder = 1,
						}),
						s:New("TextLabel")({
							LayoutOrder = 2,
							Size = UDim2.new(0, priceWidth, 1, 0),
							BackgroundTransparency = 1,
							Text = priceText,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Small,
							TextColor3 = priceColor,
							ZIndex = 3,
						}),
					},
				})
				elseif entry.Caption and not wide then s:New("TextLabel")({
					Name = "Caption",
					Position = UDim2.fromOffset(3, 6 + V.icon + 4),
					Size = UDim2.new(1, -6, 0, 22),
					BackgroundTransparency = 1,
					Text = entry.Caption,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = TextMeasure.fitSize(
						use,
						entry.Caption,
						Theme.Fonts.BodyMedium,
						Theme.TextSize.Caption,
						Theme.TextSize.Caption - 2,
						V.card.w - 6
					),
					TextColor3 = if entry.Dim then Theme.Paper.TextMuted else Theme.Paper.Text,
					TextTruncate = Enum.TextTruncate.AtEnd,
					ZIndex = 2,
				})
				else nil :: any,
			-- the corner badge
			if badge
				then s:New("TextLabel")({
					Name = "Badge",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -3, 0, 3),
					Size = UDim2.fromOffset(
						TextMeasure.width(use, badge, Theme.Fonts.BodyBold, Theme.TextSize.Caption) + 6,
						18
					),
					BackgroundColor3 = Theme.Paper.Raised,
					BackgroundTransparency = 0.1,
					Text = badge,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = entry.BadgeColor or Theme.Paper.Heading,
					ZIndex = 9,
					[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				})
				else nil :: any,
		} :: any,
	}) :: GuiObject
	-- an icon that is no item slot: its name and line on hover (an item slot shows the item's own tooltip)
	if entry.Tip then
		Tooltip.attach(s, root, entry.Tip, entry.TipDetails)
	end
	return root
end

-- The shelf: the groups in their order, each with cards (a group without any is left out); `Empty` when none has any.
function VendorShop.shelf(
	s: Scope,
	use: Use,
	groups: { Group },
	entries: { Entry },
	picked: Fusion.Value<string?>,
	empty: string?,
	wallet: { Price }? -- R02: the price plaques turn red where it does not cover one piece
): { Instance }
	local byGroup: { [string]: { Entry } } = {}
	for _, entry in entries do
		local list = byGroup[entry.Group]
		if not list then
			list = {}
			byGroup[entry.Group] = list
		end
		table.insert(list, entry)
	end
	local out: { Instance } = {}
	local wide = #entries <= VendorShop.WIDE_MAX
	local one = #entries == 1
	local section: string? = nil
	local shownGroups = 0
	for _, group in groups do
		shownGroups += if byGroup[group.Id] and #byGroup[group.Id] > 0 then 1 else 0
	end
	for order, group in groups do
		local list = byGroup[group.Id]
		if not list or #list == 0 then
			continue
		end
		local cards: { Instance } = {}
		for i, entry in list do
			table.insert(cards, card(s, use, entry, i, picked, wallet, wide, one))
		end
		local title = group.Title
		local inSection = group.Section ~= nil
		local titleFont = if inSection then Theme.Fonts.BodyMedium else Theme.Fonts.Display
		local titleSize = if inSection then Theme.TextSize.Small else Theme.TextSize.Body
		if group.Section and group.Section ~= section then
			table.insert(
				out,
				-- half its height: the grid's wide gap under it holds the rest, so a phone shows a whole row of cards
				s:New("Frame")({
					Name = "Section",
					LayoutOrder = order * 2 - 1,
					Size = UDim2.new(1, 0, 0, 8),
					BackgroundTransparency = 1,
					[Children] = s:New("TextLabel")({
						Size = UDim2.new(1, 0, 0, 24),
						BackgroundTransparency = 1,
						Text = group.Section,
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
				})
			)
		end
		section = group.Section
		local titleWidth = TextMeasure.width(use, title, titleFont, titleSize)
		local cardsWidth = #list * V.card.w + (#list - 1) * V.gap
		local least = math.max(cardsWidth, titleWidth + (if group.Info then 44 else 0))
		if inSection then
			local columns = math.ceil((least + COLUMN_GAP) / (COLUMN + COLUMN_GAP))
			least = columns * (COLUMN + COLUMN_GAP) - COLUMN_GAP
		end
		local width = if wide or #list > GROUP_MAX then UDim2.fromScale(1, 0) else UDim2.fromOffset(least, 0)
		-- the only group of a few goods needs no header: the window's title or its tab says the same
		local headed = shownGroups > 1 or group.Info ~= nil
		table.insert(
			out,
			s:New("Frame")({
				Name = `Group_{group.Id}`,
				LayoutOrder = order * 2,
				Size = width,
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, if inSection then 2 else 4),
					}),
					s:New("Frame")({
						Name = "Header",
						LayoutOrder = 1,
						Size = UDim2.new(1, 0, 0, if inSection then 20 else V.header),
						BackgroundTransparency = 1,
						Visible = headed,
						[Children] = {
							s:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								VerticalAlignment = Enum.VerticalAlignment.Center,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 6),
							}),
							s:New("TextLabel")({
								Name = "Title",
								LayoutOrder = 1,
								Size = UDim2.new(0, titleWidth, 1, 0),
								BackgroundTransparency = 1,
								Text = title,
								FontFace = titleFont,
								TextSize = titleSize,
								TextColor3 = if inSection then Theme.Paper.Text else Theme.Paper.Heading,
								TextXAlignment = Enum.TextXAlignment.Left,
							}),
							if group.Info then InfoTip.new(s, { Text = group.Info, LayoutOrder = 2 }) else nil :: any,
						} :: any,
					}),
					s:New("Frame")({
						Name = "Cards",
						LayoutOrder = 2,
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						[Children] = {
							s:New("UIGridLayout")({
								CellSize = if wide
									then UDim2.new(0.5, -V.gap / 2, 0, WIDE_H)
									else UDim2.fromOffset(V.card.w, V.card.h),
								CellPadding = UDim2.fromOffset(V.gap, V.gap),
								SortOrder = Enum.SortOrder.LayoutOrder,
							}),
							cards :: any,
						},
					}),
				},
			})
		)
	end
	if #out > 0 then
		-- small groups side by side, so a vendor of many kinds is not a long column of headers
		return {
			s:New("Frame")({
				Name = "Groups",
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Top,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Wraps = true,
						Padding = UDim.new(0, if section then COLUMN_GAP else 20),
					}),
					out :: any,
				},
			}),
		}
	elseif empty then
		table.insert(
			out,
			s:New("TextLabel")({
				Name = "Empty",
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				TextWrapped = true,
				Text = empty,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
			})
		)
	end
	return out
end

-- The card of `key` among `entries`, or nil.
function VendorShop.find(entries: { Entry }, key: string?): Entry?
	if not key then
		return nil
	end
	for _, entry in entries do
		if entry.Key == key then
			return entry
		end
	end
	return nil
end

-- What an item does in one short line for a wide card (TooltipModel.statLine, else its use or its description).
function VendorShop.itemLine(use: Use, item: Types.ItemInstance): string?
	local def = Items.get(item.id)
	local lang = use(Text.Lang)
	local stat = TooltipModel.statLine(item, def, lang)
	if stat or not def then
		return stat
	end
	-- a line on a card, not a sentence of a text: no full stop at its end
	local function line(key: string): string
		return (string.gsub(Text.get(use, key), "%.$", ""))
	end
	local target = if def.use then def.use.target else nil
	local keys = { `item.{item.id}.short` }
	if target then
		local at = if def.use and def.use.kind == "teleport" then `teleport.{target}` else target
		table.insert(keys, `tooltip.effect.{at}.short`)
		table.insert(keys, `tooltip.effect.{at}`)
	end
	table.insert(keys, def.descKey or `item.{item.id}.desc`)
	for _, key in keys do
		if Locale.has(key, lang) then
			return line(key)
		end
	end
	return nil
end

-- The card a shop opens with (UI review 2026-12-27: the bar never starts as an empty instruction): the first that can be
-- bought now, else the first one (the bar says why not); `any`: the first one whatever it is.
function VendorShop.first(groups: { Group }, entries: { Entry }, wallet: { Price }?, any: boolean?): string?
	local fallback: string? = nil
	for _, group in groups do
		for _, entry in entries do
			if entry.Group ~= group.Id then
				continue
			end
			fallback = fallback or entry.Key
			if any then
				return fallback
			end
			local main = entry.Actions[#entry.Actions]
			local price = entry.Price
			local poor = price ~= nil and short(wallet, price.currency, price.amount)
			if main and not main.Disabled and price and not entry.Short and not poor then
				return entry.Key
			end
		end
	end
	return fallback
end

-- Keeps a card picked: the first one (VendorShop.first) while none is, or once the picked one left the shelf.
function VendorShop.preselect(scope: Scope, picked: Fusion.Value<string?>, choose: (use: Use) -> (string?, boolean))
	local want = scope:Computed(function(use): string?
		local first, kept = choose(use)
		return if kept then nil else first
	end)
	local function apply()
		local key = Fusion.peek(want)
		if key and Fusion.peek(picked) ~= key then
			picked:set(key)
		end
	end
	apply()
	scope:Observer(want):onChange(apply)
end

-- The bar's content for the picked card (`entry`; nil: the hint "pick an item"). `amount` is the shop's own value, so
-- it stays when the card is drawn again (a purchase changes the wallet); `width` is the bar's (virtual px).
function VendorShop.bar(
	s: Scope,
	use: Use,
	entry: Entry?,
	amount: Fusion.Value<number>,
	width: number,
	wallet: { Price }?, -- R02: the buy button's price turns red where it does not cover the amount
	goods: number? -- how many goods stand on the shelf (a wide card says itself what the item does)
): { Instance }
	if not entry then
		return {
			s:New("TextLabel")({
				Name = "Hint",
				Position = UDim2.fromOffset(V.pad, 0),
				Size = UDim2.new(1, -2 * V.pad, 1, 0),
				BackgroundTransparency = 1,
				Text = Text.get(use, "shop.pick"),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextWrapped = true,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
		}
	end
	-- why not, else what it does (unless the card says it) and how many the character has (unless the card says it)
	local count = goods or math.huge
	local note = entry.Note
	if not note then
		local parts: { string } = {}
		if entry.Line and (count > VendorShop.WIDE_MAX or count == 1) then
			table.insert(parts, entry.Line)
		end
		if entry.Own and count > 1 then
			table.insert(parts, Text.get(use, "shop.have", { n = entry.Own }))
		end
		note = table.concat(parts, " · ")
	end
	local barName = entry.BarName or entry.Name
	local max = math.max(1, entry.Max or 1)
	local counted = max > 1
	local price = entry.Price
	local widths: { number } = {}
	for _, action in entry.Actions do
		table.insert(widths, action.Width or V.button)
	end
	local layout = GearLayout.vendorBar(width, widths, counted)
	local nameWidth = math.max(0, layout.name.right - layout.name.left)
	local function n(): number
		return if counted then math.clamp(Fusion.peek(amount), 1, max) else 1
	end
	-- R02: the action that carries the price (Button's price variant): the first "primary" one, when its label and
	-- the largest total fit the button in Small; the line under the name then leaves the price out
	local pricedIndex: number? = nil
	if price then
		local largest = Format.number(price.amount * max)
		local textSize = Theme.TextSize.Small
		local priceBox = textSize
			+ Theme.Padding.Tiny
			+ TextMeasure.width(use, largest, Theme.Fonts.BodyBold, textSize)
			+ 2 * Theme.Padding.Small
		for i, action in entry.Actions do
			local at = layout.buttons[i]
			if (action.Variant or "primary") == "primary" and at then
				local label = TextMeasure.width(use, action.Text, Theme.Fonts.BodyBold, textSize)
				if label + 2 * Theme.Padding.Tiny + priceBox <= at.right - at.left then
					pricedIndex = i
				end
				break
			end
		end
	end
	local unit = if price then price.amount else 0
	local currency: CurrencyIcon.Currency = if price then price.currency else "gold"
	local total = s:Computed(function(use2): number
		return unit * math.clamp(use2(amount), 1, max)
	end)
	local out: { Instance } = {
		s:New("TextLabel")({
			Name = "ItemName",
			-- alone in the middle when there is no line under it
			Position = UDim2.fromOffset(layout.name.left, if note == "" and pricedIndex then (V.bar - 26) / 2 else 6),
			Size = UDim2.fromOffset(nameWidth, 26),
			BackgroundTransparency = 1,
			Text = barName,
			FontFace = Theme.Fonts.BodyBold,
			-- the name shrinks a step rather than end in "…" (owner 2026-12-09)
			TextSize = TextMeasure.fitSize(
				use,
				barName,
				Theme.Fonts.BodyBold,
				Theme.TextSize.Body,
				Theme.TextSize.Small,
				nameWidth
			),
			TextColor3 = entry.NameColor or Theme.Paper.Text,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
		}),
		-- the price (of the amount picked) with its currency's icon, then the line: the limit, why not in red
		s:New("Frame")({
			Name = "Line",
			Position = UDim2.fromOffset(layout.name.left, 34),
			Size = UDim2.fromOffset(nameWidth, 24),
			BackgroundTransparency = 1,
			[Children] = {
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 4),
				}),
				if price and not pricedIndex
					then CurrencyIcon(
						s,
						{ Currency = price.currency, Size = UDim2.fromOffset(18, 18), LayoutOrder = 1 }
					)
					else nil :: any,
				if price and not pricedIndex
					then s:New("TextLabel")({
						Name = "Price",
						LayoutOrder = 2,
						Size = s:Computed(function(use2): UDim2
							local total = Format.number(price.amount * math.clamp(use2(amount), 1, max))
							local width = TextMeasure.width(use2, total, Theme.Fonts.BodyBold, Theme.TextSize.Small)
							return UDim2.new(0, width + 8, 1, 0)
						end),
						BackgroundTransparency = 1,
						Text = s:Computed(function(use2): string
							return Format.number(price.amount * math.clamp(use2(amount), 1, max))
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = if entry.Short then Theme.Paper.Danger else Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
					})
					else nil :: any,
				s:New("TextLabel")({
					Name = "Note",
					LayoutOrder = 3,
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					RichText = true,
					Text = note,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
					[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Shrink }),
				}),
			} :: any,
		}),
	}
	local span = layout.amount
	if counted and span then
		local text = s:Value(tostring(math.clamp(Fusion.peek(amount), 1, max)))
		local function set(value: number)
			local v = math.clamp(math.floor(value), 1, max)
			amount:set(v)
			text:set(tostring(v))
		end
		table.insert(
			out,
			s:New("Frame")({
				Name = "Amount",
				Position = UDim2.new(0, span.left, 0.5, 0),
				AnchorPoint = Vector2.new(0, 0.5),
				Size = UDim2.fromOffset(span.right - span.left, Theme.Size.MinTouch),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Right,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 6),
					}),
					Button(s, {
						LayoutOrder = 1,
						Text = "−",
						Size = UDim2.fromOffset(44, 44),
						OnClick = function()
							set(n() - 1)
						end,
					}),
					s:New("TextBox")({
						LayoutOrder = 2,
						Size = UDim2.fromOffset(52, 40),
						BackgroundColor3 = Theme.Paper.Sunken,
						Text = text,
						[Out("Text")] = text,
						[OnEvent("FocusLost")] = function()
							set(tonumber(Fusion.peek(text)) or 1)
						end,
						ClearTextOnFocus = false,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Text,
						[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					}),
					Button(s, {
						LayoutOrder = 3,
						Text = "+",
						Size = UDim2.fromOffset(44, 44),
						OnClick = function()
							set(n() + 1)
						end,
					}),
					Button(s, {
						LayoutOrder = 4,
						Text = Text.get(use, "shop.max"),
						TextSize = Theme.TextSize.Small,
						Size = UDim2.fromOffset(48, 44),
						OnClick = function()
							set(math.min(max, math.max(1, entry.Afford or max)))
						end,
					}),
				},
			})
		)
	end
	for i, action in entry.Actions do
		local at = layout.buttons[i]
		local priced = i == pricedIndex
		local cost = action.Cost
		local button = Button(s, {
			Name = `Action{i}`,
			AnchorPoint = Vector2.new(0, 0.5),
			Position = UDim2.new(0, at.left, 0.5, 0),
			Size = UDim2.fromOffset(at.right - at.left, 48),
			Variant = if priced then "price" else action.Variant or "primary",
			Text = if cost then `{Format.number(cost.amount)} · {action.Text}` else action.Text,
			TextSize = if priced
				then Theme.TextSize.Small
				else action.TextSize or if (action.Width or V.button) < V.button then Theme.TextSize.Small else nil,
			Price = if priced
				then s:Computed(function(use2): string?
					return Format.number(use2(total))
				end)
				else nil,
			PriceCurrency = if priced then currency else nil,
			PriceShort = if priced
				then s:Computed(function(use2): boolean
					return short(wallet, currency, use2(total))
				end)
				else nil,
			Disabled = action.Disabled == true,
			OnClick = function()
				if action.Disabled then
					return
				end
				action.Run(n())
			end,
		})
		table.insert(out, if cost then LeadIcon(s, button, { Currency = cost.currency, Side = 18 }) else button)
	end
	return out
end

-- A whole vendor window's content: the top row (the line and its "i", the wallet), the shelf and the bar.
function VendorShop.new(scope: Scope, props: Props): { Instance }
	local picked = scope:Value(nil :: string?)
	local amount = scope:Value(1)
	scope:Observer(picked):onChange(function()
		amount:set(1)
	end)
	-- the bar's own width (UI/ViewSize: without the window's opening motion), for GearLayout.vendorBar
	local view = ViewSize.new(scope)
	local topH = if props.Bare then 0 else V.top
	local top: { Instance } = if props.Bare
		then {}
		else {
			scope:New("Frame")({
				Name = "Line",
				Size = UDim2.new(1, -WALLET_ROOM, 0, V.top - V.gap),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 6),
					}),
					scope:New("TextLabel")({
						LayoutOrder = 1,
						-- as wide as its text, so the "i" stands right after it
						Size = scope:Computed(function(use): UDim2
							local text = string.gsub(if props.Line then use(props.Line) or "" else "", "<[^>]+>", "")
							local width = TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Small)
							return UDim2.new(0, width + 2, 1, 0)
						end),
						BackgroundTransparency = 1,
						RichText = true,
						TextWrapped = true,
						Text = scope:Computed(function(use): string
							return if props.Line then use(props.Line) or "" else ""
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = scope:Computed(function(use): Color3
							return (if props.LineColor then use(props.LineColor) else nil) or Theme.Paper.Heading
						end),
						TextXAlignment = Enum.TextXAlignment.Left,
						[Children] = scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Shrink }),
					}),
					scope:Computed(function(use, s: Scope): Instance?
						local info = if props.Info then use(props.Info) else nil
						return if info then InfoTip.new(s, { Text = info, LayoutOrder = 2 }) else nil
					end) :: any,
				},
			}),
			VendorShop.wallet(scope, props.Wallet),
		}
	local entries = scope:Computed(function(use): { Entry }
		return use(props.Entries)
	end)
	VendorShop.preselect(scope, picked, function(use): (string?, boolean)
		local list = use(entries)
		return VendorShop.first(use(props.Groups), list, use(props.Wallet)), VendorShop.find(list, use(picked)) ~= nil
	end)
	local shelf = scope:New("ScrollingFrame")({
		Name = "Shelf",
		Position = UDim2.fromOffset(0, topH),
		Size = UDim2.new(1, 0, 1, -(topH + V.bar + V.gap)),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollingDirection = Enum.ScrollingDirection.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 10) }),
			scope:New("UIPadding")({
				PaddingRight = UDim.new(0, 10),
				PaddingBottom = UDim.new(0, 8),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
				PaddingTop = UDim.new(0, Theme.Stroke.Room),
			}),
			scope:Computed(function(use, s: Scope): { Instance }
				local empty = if props.Empty then use(props.Empty) else nil
				return VendorShop.shelf(s, use, use(props.Groups), use(entries), picked, empty, use(props.Wallet))
			end) :: any,
		},
	})
	local bar = scope:New("Frame")({
		Name = "BuyBar",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.new(1, 0, 0, V.bar),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.4,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			view.ruler,
			scope:Computed(function(use, s: Scope): { Instance }
				local size = use(view.size)
				local width = if size then size.w else VendorShop.WIDTH
				return VendorShop.bar(
					s,
					use,
					VendorShop.find(use(entries), use(picked)),
					amount,
					width,
					use(props.Wallet),
					#use(entries)
				)
			end) :: any,
		},
	})
	view.watch(bar)
	return if props.Bare then { shelf, bar } else { top[1], top[2], shelf, bar }
end

return VendorShop
