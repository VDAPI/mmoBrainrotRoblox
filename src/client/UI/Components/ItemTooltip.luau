--!strict
-- Item tooltip (DESIGN §23). The content comes from the pure Logic/TooltipModel (S31; S134g: name, the head line
-- "Kind · Category · Level N · Classes", the rarity in small type, the main value, the statistics in small type in
-- fixed groups with thin gaps, trait, skill effects, description, "Replaces", binding, value and the context price);
-- this module only draws the lines on a parchment panel that follows the mouse, with the S30 rarity border. On touch
-- it appears for the selected slot.
--
-- Context: `attach(..., getCtx)` may pass a function returning TooltipModel.Ctx fields (`shop`, `shopEntry`,
-- `potionDiscount`, `merchantOpen`, `hints`); language, character level/class, the equipped item and the comparison
-- are filled in here. `ItemTooltip.setMerchantOpen(true)` while a merchant window is open adds "Sells for" everywhere.
-- Owner 2026-10-31 (replaces the FIX 2026-10-09 second panel with the worn item): the hovered item's own tooltip
-- shows the change of each number against what equipping it takes off (Logic/ItemCompare: rings the weaker one, a
-- two-hander also the off-hand; only items the character can equip now, never a worn one), in every window and on
-- touch. The worn item's own tooltip shows when its equipment slot is pointed at.
-- S68 (STATY 11): holding the "item_details" key (default Alt) pins the tooltip on PC (it stops following the mouse).
-- The S68 details panel itself is gone (2026-12-09: the more view says it in place; owner 2026-12-15: its code removed).
-- 2026-10-21 (owner: descriptions too long): the tooltip opens compact (TooltipModel view "compact": name, head, rarity,
-- main value, the first stat rows, trait and effects in one line each, a price only where it matters). Holding the
-- details key shows the full tooltip (and pins it, as above); on touch the "More ›" / "Less ▼" row switches, and every
-- new item starts compact again.
-- Owner 2026-11-10 ("things covering each other"), UI package C: the tooltip stands where Logic/Popover puts it, from
-- its measured height. PC: 20 right of and 20 under the cursor (Popover.ITEM), left of it at the right edge, rising at
-- the bottom, always 8 inside the safe area (it was placed for a 200-px tooltip and ran off the bottom). Touch: on the
-- half of the screen away from the tapped slot (Popover.away; it stood at a fixed place left of the middle, over the
-- slots of a window there), off the rectangle a window registers with ItemTooltip.avoid (its Załóż / Użyj buttons).
-- Review 2026-11-10: on touch it stands at the top of its half, under the full-screen window's title bar, and keeps
-- off the window's action strip at the bottom (WindowFrame.rect's footer: the backpack's Załóż / Użyj / Podziel bar, a
-- pinned Footer) as well as what windows register; it had followed the slot's height down over that bar.
-- Review 2026-11-11: the panel is never taller than its room (Popover.awayRoom on touch: under the title bar, over the
-- action strip; the safe area on PC): its lines scroll and on touch "Więcej ›" / "Mniej ▼" stays pinned under them
-- (the full view of a mythic item ran 100-400 px off a phone's bottom with "Mniej ▼"); a new item or view starts at the
-- top.
-- Owner 2026-12-09 ("show all the stats"; "Alt shows nothing new, it even confuses"): the compact view lists every
-- statistic with its change; holding the details key (or "More ›") shows TooltipModel's "more" view, the compact lines
-- with only what they lack in place (each line's range, the DPS's make-up, what the trait and effects do). Its lines
-- carry no details references, so the S68 details panel no longer opens; an item with nothing more has no hint.
-- Owner 2026-12-15 (audit przedmioty-opisy): every number is a row in strictly fixed columns (statRow: the name on the
-- left, the value right-aligned in a measured column, the change in a measured column of its own; a lost row struck
-- through with "—"), "Compared with: …" over the statistics in every view, on PC the hovered panel by the cursor and
-- the worn ones further (a two-hander: the weapon and the off-hand, one under the other), and in the more view the
-- "After equipping" box (TooltipModel.afterRows: StatCalc, as the server computes the character).
-- HUD R02 dymki (R01 audit P2, P5, P6; PYTANIA P5, P14): at most 300 wide; the panel's frame, the header's top strip
-- and the plaques take the rarity colour (RarityFrame.panelStroke; Legendary / Mythic a light on the top edge), the
-- inside stays navy; the header stands pinned over the scrolling lines; "▲ Lepszy" / "▼ Gorszy" on the top edge is
-- TooltipModel.verdict (the "Better item" card's ItemScore call). Touch: "Pokaż założone" in the pinned bar turns the
-- panel to the worn item and back (no room for two panels).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.ArtIcon)
local CurrencyIcon = require(script.Parent.CurrencyIcon)
local Device = require(script.Parent.Parent.Device)
local DragDrop = require(script.Parent.Parent.DragDrop)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local IconState = require(script.Parent.Parent.IconState)
local ItemCompare = require(ReplicatedStorage.Shared.Logic.ItemCompare)
local ItemIcon = require(script.Parent.ItemIcon)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemScore = require(ReplicatedStorage.Shared.Logic.ItemScore)
local ItemTraits = require(ReplicatedStorage.Shared.Data.ItemTraits)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Keybinds = require(script.Parent.Parent.Keybinds)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Popover = require(ReplicatedStorage.Shared.Logic.Popover)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local RarityFrame = require(script.Parent.RarityFrame)
local Scale = require(script.Parent.Parent.Scale)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local TipText = require(ReplicatedStorage.Shared.Logic.TipText)
local Theme = require(script.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Tooltip)
local TooltipModel = require(ReplicatedStorage.Shared.Logic.TooltipModel)
local Types = require(ReplicatedStorage.Shared.Types)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UiArtState)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

type ItemInstance = Types.ItemInstance
type Scope = Fusion.Scope<typeof(Fusion)>

local ItemTooltip = {}

-- HUD R02 dymki (owner §5: smaller than the mock-ups, the screen free): at most 300 wide on PC (Theme.Size.TooltipWidth
-- stays the room Popover / uiframe plan for; WPISY-dymki proposes 300 there too).
local WIDTH = math.min(Theme.Size.TooltipWidth, 300)
local ICON_SIZE = 44 -- S35: item picture next to the name (the atlas cell is 128 px)
-- Owner 2026-12-08 (POPRAWKI1 #12, his reference tooltip): a dark navy panel with a blue frame (Theme.ItemTip,
-- Data/UiPalette.itemTip), white text, the numbers of the statistics yellow; the S135 rarity colours (made for iron)
-- read on it as they are.
local DARK = Theme.ItemTip.Text
local MUTED = Theme.ItemTip.Muted
local GOOD = Theme.ItemTip.Good
local BAD = Theme.ItemTip.Bad
local BONUS = Theme.ItemTip.Text
local VALUE_HEX = UiPalette.itemTip.value
local VALUE = Theme.ItemTip.Value
-- The model's roles whose numbers are drawn yellow (name white, value yellow), the footer under the thin rule, the
-- rows that end in a gold coin.
local VALUE_ROLES: { [string]: boolean } = {
	stat = true,
	rarityBonus = true,
	effect = true,
	duration = true,
	capacity = true,
}
local FOOTER_ROLES: { [string]: boolean } = {
	bind = true,
	stack = true,
	reqClass = true,
	reqLevel = true,
	ilvl = true,
	rerollCount = true,
	value = true,
	price = true,
	sellFor = true,
	noSell = true,
}
local COIN_ROLES: { [string]: boolean } = { value = true, price = true, sellFor = true }
local COIN = 16

-- A colour from game data or TooltipModel (made for parchment) as text on the iron tooltip: a rarity's parchment name
-- colour becomes its night colour (Rarities.nightHex), anything else is lightened to 4.5:1 (Theme.readable).
local NIGHT_OF: { [string]: string } = {}
for _, r in Rarities.list do
	NIGHT_OF[string.upper(r.textHex)] = r.nightHex
	NIGHT_OF[string.upper(r.hex)] = r.nightHex
end
-- 2026-10-31: the comparison's changes (TooltipModel.DELTA_HEX, parchment roles) in the iron roles of the same name.
for _, role in { "success", "danger", "textMuted" } do
	NIGHT_OF[string.upper((UiPalette.paper :: any)[role])] = (UiPalette.iron :: any)[role]
end
-- HUD R02 dymki: the comparison roles of the navy tooltip (TooltipModel.DELTA_HEX) are drawn as they are.
for _, hex in UiPalette.itemTip.delta :: { [string]: string } do
	NIGHT_OF[string.upper(hex)] = hex
end
local function nightHex(hex: string): string
	return NIGHT_OF[string.upper(hex)] or Theme.readableHex(hex, "iron")
end
local function night(hex: string): Color3
	return Theme.readable(nightHex(hex), "iron")
end
-- RichText from TooltipModel carries parchment colours (`<font color="#…">`): the same mapping for each.
-- Owner 2026-12-08 (POPRAWKI1 #11): a lone "<" ("targets < 30% HP") printed the line's tags; TipText.safeRich.
local function nightText(text: string): string
	return TipText.safeRich((string.gsub(text, 'color="(#%x%x%x%x%x%x)"', function(hex: string): string
		return `color="{nightHex(hex)}"`
	end)))
end

local moduleScope = Fusion.scoped(Fusion)
local shown = moduleScope:Value(nil :: ItemInstance?)
-- audit przedmioty-ekwipunek P2: the item the tooltip shows now (read only; the backpack window's power bar)
ItemTooltip.Shown = shown :: Fusion.Value<ItemInstance?>
local emptyText = moduleScope:Value(nil :: string?)
-- What the tooltip stands next to (layer virtual pixels): the cursor (Popover.cursor) or, on touch, the tapped slot.
local anchorRect = moduleScope:Value(Popover.cursor(0, 0, 0))
local onTouch = moduleScope:Value(false)
-- Touch: the slot objects by slot id (the tapped one is the anchor) and the rectangles windows ask the tooltip to keep
-- off (ItemTooltip.avoid), in the order they were registered.
local slotObjects: { [string]: GuiObject } = {}
local avoided: { GuiObject } = {}
local shownCtx = moduleScope:Value(nil :: TooltipModel.Ctx?)
local merchantOpen = moduleScope:Value(false)
local GAP = 8
local GROUP_GAP = 4 -- S134g: the thin space between two stat groups (role "gap")
-- The panel's padding (10 over and under its lines) and its list's gap (3): with the pinned "More ›" / "Less ▼" row
-- (touch) what stays around the scrolling lines.
local PADDING_Y = 2 * 10
local LIST_GAP = 3
local TOGGLE_ORDER = 2
local owner: GuiObject? = nil
local getters: { [string]: () -> ItemInstance? } = {}
local ctxGetters: { [string]: () -> TooltipModel.Ctx? } = {}
-- FIX 2026-10-15: while a modal is open (e.g. "bind and equip?") no item tooltip is shown; slots under the
-- modal still get MouseEnter and the panel covered the question.
local blocked = false

-- S68: the PC pin (the details key held: the tooltip stops following the mouse).
local pinned = moduleScope:Value(false)
-- 2026-10-21: the full view: the details key held (PC) or "More ›" tapped (touch; back to compact for a new item).
local detailsHeld = moduleScope:Value(false)
local touchFull = moduleScope:Value(false)
local fullView = moduleScope:Computed(function(use): boolean
	return use(detailsHeld) or use(touchFull)
end)
local overOwner = false

type CtxGetter = () -> TooltipModel.Ctx?

-- A merchant window is open: backpack tooltips add "Sells for: X gold" (shop windows call this).
function ItemTooltip.setMerchantOpen(open: boolean)
	merchantOpen:set(open == true)
end

-- S138: the leading direction and the equipped weapon's pool (ItemScore.contextFor).
local function scoreContext(): ItemScore.Context
	return ItemScore.contextFor(State.Get({ "character" }))
end

-- Equipped item the item would replace, for "Replaces: <name>" (S68: ItemScore.replaced, rings the weaker one, the
-- same as the "Better item" card; nil while a ring slot is free).
local function equippedFor(def: Items.ItemDef): ItemInstance?
	local equipment = State.Get({ "character", "equipment" })
	if type(equipment) ~= "table" then
		return nil
	end
	return ItemScore.replaced(def, equipment, scoreContext())
end

-- 2026-10-31: what equipping the item takes off, to compare its numbers with (nil = no changes shown).
local function compareFor(item: ItemInstance): { ItemInstance }?
	local equipment = State.Get({ "character", "equipment" })
	if type(equipment) ~= "table" then
		return nil
	end
	return ItemCompare.replaced(item, equipment, scoreContext())
end

-- Content ---------------------------------------------------------------------------------------------------

local function line(s: Scope, order: number, text: string, color: Color3, size: number?, font: Font?): Instance
	return s:New("TextLabel")({
		LayoutOrder = order,
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		Text = nightText(text),
		RichText = true,
		TextWrapped = true,
		FontFace = font or Theme.Fonts.BodyMedium,
		TextSize = size or Theme.TextSize.Small,
		TextColor3 = color,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

-- Legendary bonus lines take the Legendary rarity's parchment text colour (S30: from data, not hard-coded).
local LEGENDARY_LINE = Rarities.get(Rarities.LEGENDARY).nightColor
local MYTHIC_LINE = Rarities.get(Rarities.MYTHIC).nightColor

local TONES: { [string]: Color3 } = {
	dark = DARK,
	muted = MUTED,
	good = GOOD,
	bad = BAD,
	bonus = BONUS,
	legendary = LEGENDARY_LINE,
	trait = night(ItemTraits.COLOR), -- S62 trait section
}
local SIZES: { [string]: number } = {
	large = Theme.TextSize.Large,
	body = Theme.TextSize.Body,
	small = Theme.TextSize.Small,
}
local FONTS: { [string]: Font } = {
	heading = Theme.Fonts.Display,
	bold = Theme.Fonts.BodyBold,
	medium = Theme.Fonts.BodyMedium,
}

-- "More ›" / "Less ▼" on touch: a row that switches the view (PC: the same line is a plain hint). Pinned under the
-- scrolling lines (TOGGLE_ORDER in the panel), so it stays on the screen.
local function viewToggle(s: Scope, order: number, text: string): Instance
	return s:New("TextButton")({
		Name = "ViewToggle",
		LayoutOrder = order,
		AutoButtonColor = false,
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		Text = text,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.ItemTip.Caption,
		TextXAlignment = Enum.TextXAlignment.Left,
		[OnEvent("Activated")] = function()
			touchFull:set(not Fusion.peek(touchFull))
		end,
	})
end

-- Owner 2026-12-08: the thin rule over the footer (requirements, binding, value).
local function rule(s: Scope, order: number): Instance
	return s:New("Frame")({
		Name = "Rule",
		LayoutOrder = order,
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, 7),
		[Children] = s:New("Frame")({
			AnchorPoint = Vector2.new(0, 0.5),
			Position = UDim2.fromScale(0, 0.5),
			Size = UDim2.new(1, 0, 0, 1),
			BorderSizePixel = 0,
			BackgroundColor3 = Theme.ItemTip.Rule,
		}),
	})
end

-- A label that ends in the gold coin ("Wartość: 50,1k ◉"), as wide as its text.
local function coinLabel(s: Scope, order: number, text: string, color: Color3): Instance
	return s:New("Frame")({
		Name = "Coin",
		LayoutOrder = order,
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(0, 20),
		AutomaticSize = Enum.AutomaticSize.X,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, 4),
			}),
			s:New("TextLabel")({
				LayoutOrder = 1,
				BackgroundTransparency = 1,
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				Text = nightText(text),
				RichText = true,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = color,
			}),
			CurrencyIcon(s, {
				Currency = "gold",
				Size = UDim2.fromOffset(COIN, COIN),
				LayoutOrder = 2,
				Surface = "iron",
			}),
		},
	})
end

-- One footer row: `left` (the required level) on the left and, when given, the value with its coin on the right; a
-- value alone stands on the left.
local function footerRow(s: Scope, order: number, left: Instance?, coinText: string?, coinColor: Color3): Instance
	local children: { Instance } = {
		s:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			SortOrder = Enum.SortOrder.LayoutOrder,
			VerticalAlignment = Enum.VerticalAlignment.Center,
			Padding = UDim.new(0, 8),
		}),
	}
	if left then
		table.insert(children, left)
	end
	if coinText then
		local coin = coinLabel(s, 2, coinText, coinColor)
		table.insert(children, coin)
	end
	return s:New("Frame")({
		Name = "Footer",
		LayoutOrder = order,
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, 20),
		AutomaticSize = Enum.AutomaticSize.Y,
		[Children] = children :: any,
	})
end

-- Owner 2026-12-15: a statistic row in three columns, the same for every row of its column group (the statistics, the
-- "After equipping" box): the name on the left (wraps when long), the value right-aligned in its column, the change in
-- a column of its own. The columns are measured per tooltip (UI/TextMeasure), never guessed.
type Columns = { value: number, delta: number }
local COLUMN_GAP = 6
local BADGE_PAD = 6 -- the "new" badge's room left and right of its text
local INDENT = 12 -- the more view's lines under a row (range, split, what a line does)
local INDENTED: { [string]: boolean } = { range = true, split = true, lineInfo = true }

local function rowFont(entry: TooltipModel.Line): (Font, number)
	local font = if entry.font then FONTS[entry.font] else Theme.Fonts.BodyMedium
	local size = if entry.size then SIZES[entry.size] else Theme.TextSize.Small
	return font, size
end

-- The widths of the value and change columns of each column group ("stats" or a row's `column`).
local function measureColumns(use: Fusion.Use, lines: { TooltipModel.Line }): { [string]: Columns }
	local out: { [string]: Columns } = {}
	for _, entry in lines do
		if entry.kind == "row" then
			local group = entry.column or "stats"
			local cols: Columns = out[group] or { value = 0, delta = 0 }
			out[group] = cols
			local font, size = rowFont(entry)
			cols.value = math.max(cols.value, TextMeasure.width(use, TooltipModel.plain(entry.value or ""), font, size))
			local delta = entry.delta
			if delta then
				local width = if entry.deltaTone == "new"
					then TextMeasure.width(use, delta, Theme.Fonts.BodyBold, Theme.TextSize.Small - 3) + 2 * BADGE_PAD
					else TextMeasure.width(
						use,
						TooltipModel.plain(delta),
						Theme.Fonts.BodyMedium,
						Theme.TextSize.Small
					)
				cols.delta = math.max(cols.delta, width)
			end
		end
	end
	return out
end

-- "new" in the change column: a small green badge instead of the value again.
local function newBadge(s: Scope, text: string): Instance
	return s:New("Frame")({
		Name = "New",
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.fromScale(0, 0.5),
		Size = UDim2.fromOffset(0, 16),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = Theme.ItemTip.Header,
		[Children] = {
			s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
			s:New("UIStroke")({ Thickness = 1, Color = GOOD, Transparency = 0.4 }),
			s:New("UIPadding")({ PaddingLeft = UDim.new(0, BADGE_PAD), PaddingRight = UDim.new(0, BADGE_PAD) }),
			s:New("TextLabel")({
				BackgroundTransparency = 1,
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				Text = text,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small - 3,
				TextColor3 = GOOD,
			}),
		},
	})
end

local function statRow(s: Scope, order: number, entry: TooltipModel.Line, cols: Columns): Instance
	local font, size = rowFont(entry)
	local height = size + 3
	local deltaRoom = if cols.delta > 0 then cols.delta + COLUMN_GAP else 0
	local lost = entry.lost == true
	local label = entry.label or ""
	if entry.rerolled then
		label ..= ` {TooltipModel.REROLL_MARK}` -- S134j: the row holds the locked reroll line
	end
	local labelColor = if lost
		then MUTED
		elseif entry.mythic then MYTHIC_LINE
		elseif entry.legendary then LEGENDARY_LINE
		else DARK
	local children: { Instance } = {
		s:New("TextLabel")({
			Name = "Label",
			BackgroundTransparency = 1,
			Size = UDim2.new(1, -(cols.value + COLUMN_GAP + deltaRoom), 0, height),
			AutomaticSize = Enum.AutomaticSize.Y,
			Text = nightText(if lost then `<s>{label}</s>` else label),
			RichText = true,
			TextWrapped = true,
			FontFace = font,
			TextSize = size,
			TextColor3 = labelColor,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextYAlignment = Enum.TextYAlignment.Top,
		}),
		s:New("TextLabel")({
			Name = "Value",
			AnchorPoint = Vector2.new(1, 0),
			Position = UDim2.new(1, -deltaRoom, 0, 0),
			Size = UDim2.fromOffset(cols.value, height),
			BackgroundTransparency = 1,
			Text = nightText(entry.value or ""),
			RichText = true,
			FontFace = font,
			TextSize = size,
			TextColor3 = if lost then MUTED else VALUE,
			TextXAlignment = Enum.TextXAlignment.Right,
			TextYAlignment = Enum.TextYAlignment.Top,
		}),
	}
	local quality = entry.quality
	if quality and not lost then
		-- the roll's quality: a thin line under the value (it took 54 px of the row's width before)
		table.insert(
			children,
			s:New("Frame")({
				Name = "Quality",
				AnchorPoint = Vector2.new(1, 1),
				Position = UDim2.new(1, -deltaRoom, 0, height + 1),
				Size = UDim2.fromOffset(cols.value - TextMeasure.SLACK, 2),
				BorderSizePixel = 0,
				BackgroundColor3 = Theme.ItemTip.Header,
				[Children] = s:New("Frame")({
					Size = UDim2.fromScale(math.clamp(quality, 0.05, 1), 1),
					BorderSizePixel = 0,
					BackgroundColor3 = if quality >= 0.9 then LEGENDARY_LINE elseif quality >= 0.5 then GOOD else MUTED,
				}),
			})
		)
	end
	local delta = entry.delta
	if delta and cols.delta > 0 then
		table.insert(
			children,
			s:New("Frame")({
				Name = "Delta",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(cols.delta, height),
				BackgroundTransparency = 1,
				[Children] = if entry.deltaTone == "new"
					then newBadge(s, delta)
					else s:New("TextLabel")({
						BackgroundTransparency = 1,
						Size = UDim2.fromScale(1, 1),
						Text = nightText(delta),
						RichText = true,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = MUTED,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextYAlignment = Enum.TextYAlignment.Top,
					}),
			})
		)
	end
	return s:New("Frame")({
		Name = "Row",
		LayoutOrder = order,
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, height + (if quality and not lost then 2 else 0)),
		AutomaticSize = Enum.AutomaticSize.Y,
		[Children] = children :: any,
	})
end

-- The more view's "After equipping" box: its title and rows in a thin frame, measured as their own columns.
local function afterBox(s: Scope, order: number, rows: { Instance }): Instance
	return s:New("Frame")({
		Name = "After",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.ItemTip.Header,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({ Thickness = 1, Color = Theme.ItemTip.FrameDim }),
			s:New("UIPadding")({
				PaddingTop = UDim.new(0, 5),
				PaddingBottom = UDim.new(0, 5),
				PaddingLeft = UDim.new(0, 8),
				PaddingRight = UDim.new(0, 8),
			}),
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
			rows :: any,
		},
	})
end

-- What the header box shows: the name in the rarity colour and the "Type: …" line.
-- HUD R02 dymki: `verdict` the plaque on the panel's top edge (TooltipModel.verdict), `rarity` the frame's colour.
type Header = { name: string, nameHex: string?, head: string?, verdict: TooltipModel.Verdict?, rarity: number? }

-- Owner 2026-12-15: the character's numbers for the more view's "After equipping" (StatService's State "derived":
-- the summed modifiers and the weapon, with the level and the allocated stats); nil before the server sent them.
local function derivedNow(): TooltipModel.Derived?
	local derived = State.Get({ "derived" })
	local stats = State.Get({ "character", "stats" })
	if type(derived) ~= "table" or type(derived.mods) ~= "table" or type(stats) ~= "table" then
		return nil
	end
	return {
		level = State.Get({ "character", "level" }) or 1,
		stats = stats,
		mods = derived.mods,
		weapon = derived.weapon,
	}
end

-- The tooltip's rows, and on touch the view switch ("More ›" / "Less ▼") kept apart, pinned under the rows.
local function build(
	s: Scope,
	use: Fusion.Use,
	item: ItemInstance,
	lang: string,
	extra: TooltipModel.Ctx?,
	merchant: boolean,
	full: boolean,
	wornPanel: boolean? -- owner 2026-12-08: the worn item's own panel beside the hovered one (no comparison, no hints)
): ({ Instance }, Instance?, Header)
	local def = Items.get(item.id)
	local equipment = State.Get({ "character", "equipment" })
	local gear: { [string]: any } = if type(equipment) == "table" then equipment else {}
	local touch = Fusion.peek(Device.Touch)
	-- A worn item is not compared against anything (e.g. the other ring).
	local worn = wornPanel == true
	for _, other in gear do
		if type(other) == "table" and other.uid == item.uid then
			worn = true
		end
	end
	local ctx: TooltipModel.Ctx = {
		lang = lang,
		level = State.Get({ "character", "level" }) or 1,
		class = State.Get({ "character", "class" }),
		equipped = if def and not worn then equippedFor(def) else nil,
		compare = if worn then nil else compareFor(item),
		merchantOpen = merchant,
		pathId = scoreContext().pathId,
		nodes = State.Get({ "character", "path", "nodes" }),
		mainHand = gear.weapon,
		offhand = gear.offhand,
		input = if touch then "touch" else "mouse",
		detailsKey = Keybinds.label("item_details"),
		view = if full then "more" else "compact",
		now = Workspace:GetServerTimeNow(), -- owner 2026-11-01: an everlasting stone's rest
		derived = if worn or not full then nil else derivedNow(),
	}
	if extra and not wornPanel then
		for k, v in extra :: any do
			(ctx :: any)[k] = v
		end
	end
	if wornPanel then
		ctx.hints = false
		ctx.input = nil -- no "Alt: details" line on the worn panel (the hovered one says it)
	end
	local out: { Instance } = {}
	local toggle: Instance? = nil
	local built = TooltipModel.build(item, def, ctx)
	local header: Header = { name = "", verdict = built.verdict, rarity = item.rarity }
	local model = built.lines
	local columns = measureColumns(use, model)
	local skip: { [number]: boolean } = {}
	local ruled = false
	for index, entry in model do
		-- owner 2026-12-08: LayoutOrder 2 * index, so the rule over the footer can stand between two rows
		local order = 2 * index
		if skip[index] then
			continue
		elseif entry.role == "name" then
			header.name = entry.text
			header.nameHex = entry.hex
			continue
		elseif entry.role == "head" then
			header.head = entry.text
			continue
		end
		if FOOTER_ROLES[entry.role] and not ruled then
			ruled = true
			table.insert(out, rule(s, order - 1))
		end
		if entry.role == "reqLevel" or COIN_ROLES[entry.role] then
			-- "Wymagany poziom: N" on the left, the one price with its coin on the right (his reference: the value; at a
			-- merchant the offer, in a shop the price)
			local left: Instance? = nil
			local coinText: string? = nil
			local coinColor = DARK
			if entry.role == "reqLevel" then
				left = line(s, 1, entry.text, DARK)
				local label = left :: TextLabel
				label.Size = UDim2.fromScale(0, 0)
				label.AutomaticSize = Enum.AutomaticSize.XY
				for later = index + 1, #model do
					if COIN_ROLES[model[later].role] then
						coinText = model[later].text
						coinColor = if model[later].role == "sellFor" then GOOD else DARK
						skip[later] = true
						break
					end
				end
			else
				coinText = entry.text
				coinColor = if entry.role == "sellFor" then GOOD else DARK
			end
			table.insert(out, footerRow(s, order, left, coinText, coinColor))
			continue
		end
		if entry.role == "gap" then
			-- S134g: a thin space between two stat groups
			table.insert(
				out,
				s:New("Frame")({
					Name = "Gap",
					LayoutOrder = order,
					BackgroundTransparency = 1,
					Size = UDim2.new(1, 0, 0, GROUP_GAP),
				})
			)
			continue
		elseif entry.role == "moreHint" or entry.role == "lessHint" then
			-- touch gets the switch (pinned under the rows), PC the plain hint
			if touch then
				toggle = viewToggle(s, TOGGLE_ORDER, entry.text)
			else
				table.insert(out, line(s, order, entry.text, MUTED))
			end
			continue
		elseif entry.role == "afterTitle" then
			-- the more view's "After equipping": the title and its rows in one box
			local rows: { Instance } =
				{ line(s, 0, entry.text, Theme.ItemTip.Caption, Theme.TextSize.Small, Theme.Fonts.BodyBold) }
			for later = index + 1, #model do
				local row = model[later]
				if row.role ~= "after" then
					break
				end
				skip[later] = true
				table.insert(rows, statRow(s, later, row, columns[row.column or "stats"]))
			end
			table.insert(out, afterBox(s, order, rows))
			continue
		end
		if entry.kind == "row" then
			table.insert(out, statRow(s, order, entry, columns[entry.column or "stats"]))
			continue
		end
		local color = if entry.hex then night(entry.hex) else TONES[entry.tone] or DARK
		local size = if entry.size then SIZES[entry.size] else nil
		local font = if entry.font then FONTS[entry.font] else nil
		local label = line(s, order, entry.text, color, size, font) :: TextLabel
		if VALUE_ROLES[entry.role] and entry.tone ~= "bad" then
			label.Text = TipText.colorValues(label.Text, VALUE_HEX)
		end
		if INDENTED[entry.role] then
			local padding = Instance.new("UIPadding")
			padding.PaddingLeft = UDim.new(0, INDENT)
			padding.Parent = label
		end
		-- S119: the element's tile in front of the "Element:" line once loaded.
		local element = if entry.role == "element" and item then ItemRoll.elementOf(item) else nil
		if element and UiArtState.lookNow(UiArt.element(element)) then
			local padding = Instance.new("UIPadding")
			padding.PaddingLeft = UDim.new(0, 22)
			padding.Parent = label
			local art = ArtIcon.Image(s, {
				Key = UiArt.element(element),
				Size = UDim2.fromOffset(16, 16),
				Position = UDim2.new(0, -21, 0.5, 0),
				AnchorPoint = Vector2.new(0, 0.5),
				Corner = UDim.new(0, 3),
			})
			art.Parent = label
		end
		table.insert(out, label)
	end
	return out, toggle, header
end

-- Show / hide -----------------------------------------------------------------------------------------------

-- The cursor at screen point (x, y) as the tooltip's anchor.
local function cursor(x: number, y: number): Popover.Rect
	local at = Scale.toVirtual(Vector2.new(x, y))
	return Popover.cursor(at.X, at.Y, Popover.ITEM.drop)
end

local function show(object: GuiObject, item: ItemInstance?, text: string?, at: Popover.Rect, ctx: TooltipModel.Ctx?)
	owner = object
	shownCtx:set(ctx)
	shown:set(item)
	emptyText:set(if item then nil else text)
	anchorRect:set(at)
	onTouch:set(false)
end

-- The registered rectangles to keep off that are on the screen now (layer virtual pixels).
local function avoidRects(): { Popover.Rect }
	local out: { Popover.Rect } = {}
	for _, object in avoided do
		if object.Visible and object:IsDescendantOf(game) and object.AbsoluteSize.X > 0 then
			table.insert(out, Tooltip.rectOf(object))
		end
	end
	return out
end

-- UI package C: while `object` is on the screen, the touch tooltip keeps off it when there is room (a window's action
-- buttons for the selected item: Załóż, Użyj, ...). Until `scope` is cleaned up.
function ItemTooltip.avoid(scope: Scope, object: GuiObject)
	table.insert(avoided, object)
	table.insert(scope, function()
		local index = table.find(avoided, object)
		if index then
			table.remove(avoided, index)
		end
	end)
end

local function hide(object: GuiObject?)
	if object == nil or owner == object then
		owner = nil
		overOwner = false
		pinned:set(false)
		shown:set(nil)
		emptyText:set(nil)
	end
end

function ItemTooltip.hide()
	hide(nil)
end

-- WindowManager: true while a modal is visible (hides the tooltip and keeps it hidden).
local modalBlocked = false
local holds = 0 -- owner 2026-12-08: panels over a window's slots (ItemTooltip.blockWhile) that are open now
local function refreshBlocked()
	blocked = modalBlocked or holds > 0
	if blocked then
		hide(nil)
	end
end
function ItemTooltip.setBlocked(value: boolean)
	modalBlocked = value
	refreshBlocked()
end

-- Owner 2026-12-08 (POPRAWKI1 #7: changing the title showed the stats of the item under the title list): a panel that
-- stands over a window's item slots (the title list over the backpack) keeps item tooltips away while `open` is true.
-- The slots under it still get MouseEnter (Roblox sends it through other frames). Until `scope` is cleaned up.
function ItemTooltip.blockWhile(scope: Scope, open: Fusion.UsedAs<boolean>)
	local holding = false
	local function sync()
		local now = Fusion.peek(open) == true
		if now ~= holding then
			holding = now
			holds += if now then 1 else -1
			refreshBlocked()
		end
	end
	if type(open) == "table" then
		table.insert(scope, scope:Observer(open :: any):onBind(sync))
	else
		sync()
	end
	table.insert(scope, function()
		if holding then
			holding = false
			holds -= 1
			refreshBlocked()
		end
	end)
end

function ItemTooltip.attach(
	scope: Scope,
	object: GuiObject,
	getItem: () -> ItemInstance?,
	empty: Fusion.UsedAs<string>?,
	slotId: string,
	getCtx: CtxGetter?
)
	table.insert(
		scope,
		object.MouseEnter:Connect(function(x, y)
			if owner == object then
				overOwner = true
			end
			-- S68: a pinned tooltip stays on its item while the mouse travels to its lines.
			if UserInputService.MouseEnabled and not Fusion.peek(pinned) and not blocked then
				local text = if empty then Fusion.peek(empty) else nil
				local item = getItem()
				if item or text then
					show(object, item, text, cursor(x, y), if getCtx then getCtx() else nil)
					overOwner = true
					-- 2026-12-28: a double click wears the item under a still mouse: the slot's new item shows, not the old one
					task.spawn(function()
						while owner == object and not Fusion.peek(pinned) and Fusion.peek(shown) == item do
							task.wait(0.2)
							if owner == object and not Fusion.peek(pinned) and Fusion.peek(shown) == item then
								local fresh = getItem()
								if not Tooltip.onScreen(object) then
									hide(object)
								elseif fresh ~= item then
									hide(object)
									if fresh then
										show(object, fresh, nil, cursor(x, y), if getCtx then getCtx() else nil)
										overOwner = true
									end
								end
							end
						end
					end)
				end
			end
		end)
	)
	table.insert(
		scope,
		object.MouseMoved:Connect(function(x, y)
			if owner == object and not Fusion.peek(pinned) then
				anchorRect:set(cursor(x, y))
			end
		end)
	)
	table.insert(
		scope,
		object.MouseLeave:Connect(function()
			if owner == object then
				overOwner = false
			end
			if not Fusion.peek(pinned) then
				hide(object)
			end
		end)
	)
	table.insert(scope, function()
		hide(object)
	end)
	-- Touch: the selected slot shows its tooltip (DragDrop.Selected).
	getters[slotId] = getItem
	slotObjects[slotId] = object
	if getCtx then
		ctxGetters[slotId] = getCtx
	end
	table.insert(scope, function()
		if getters[slotId] == getItem then
			getters[slotId] = nil
			ctxGetters[slotId] = nil
		end
		if slotObjects[slotId] == object then
			slotObjects[slotId] = nil
		end
	end)
	-- Touch: the tooltip follows its slot while the list under it scrolls.
	table.insert(
		scope,
		object:GetPropertyChangedSignal("AbsolutePosition"):Connect(function()
			if Fusion.peek(onTouch) and slotObjects[Fusion.peek(DragDrop.Selected) or ""] == object then
				anchorRect:set(Tooltip.rectOf(object))
			end
		end)
	)
end

-- Builds the floating panel inside `parent` (Tooltip layer root).
function ItemTooltip.mount(scope: Scope, parent: Instance)
	scope:Observer(DragDrop.Selected):onChange(function()
		if not Fusion.peek(Device.Touch) then
			return
		end
		local selected = Fusion.peek(DragDrop.Selected)
		local getter = selected and getters[selected]
		local item = getter and getter()
		if item and not blocked then
			owner = nil
			local ctxGetter = selected and ctxGetters[selected]
			shownCtx:set(if ctxGetter then ctxGetter() else nil)
			shown:set(item)
			emptyText:set(nil)
			-- the tapped slot (unknown: the top of the screen's left half, so the tooltip takes the right one)
			local slot = selected and slotObjects[selected]
			local safe = Fusion.peek(Tooltip.SafeArea)
			anchorRect:set(
				if slot
					then Tooltip.rectOf(slot)
					else { left = safe.left, top = safe.top, right = safe.left, bottom = safe.top }
			)
			onTouch:set(true)
		else
			hide(nil)
		end
	end)

	-- Owner 2026-12-08 (POPRAWKI1 #12, his reference): on PC the worn item's own tooltip stands beside the hovered one
	-- ("Założone" over it) whenever equipping the hovered item would take it off (Logic/ItemCompare); the hovered
	-- tooltip keeps its changes after each number. Owner 2026-12-15: the hovered one stands by the cursor, the worn one
	-- further; a two-hander shows both items it takes off (the weapon and the off-hand), one under the other. Touch has
	-- no room for two: the changes alone, under "Compared with: …".
	-- HUD R02 dymki (R01 audit P6): on touch "Pokaż założone" in the pinned bar under the lines turns the same panel to
	-- the (first) worn item ("Założone" on its top edge) and back; every new item starts on itself.
	local wornAll = scope:Computed(function(use): { ItemInstance }
		local item = use(shown)
		if not item then
			return {}
		end
		use(State.Value({ "character", "equipment" }))
		use(State.Value({ "character", "level" }))
		local out: { ItemInstance } = {}
		local list: { ItemInstance } = compareFor(item) or {}
		for _, other in list do
			if other.uid ~= item.uid then
				table.insert(out, other)
			end
		end
		return out
	end)
	local wornList = scope:Computed(function(use): { ItemInstance }
		return if use(Device.Touch) then {} else use(wornAll)
	end)
	local wornOf = scope:Computed(function(use): ItemInstance?
		return use(wornAll)[1]
	end)
	local touchSwap = scope:Value(false)
	local swapped = scope:Computed(function(use): boolean
		return use(touchSwap) and use(onTouch) and use(wornOf) ~= nil
	end)
	local mainItem = scope:Computed(function(use): ItemInstance?
		return if use(swapped) then use(wornOf) else use(shown)
	end)
	local function wornAt(index: number): Fusion.Computed<ItemInstance?>
		return scope:Computed(function(use): ItemInstance?
			return use(wornList)[index]
		end)
	end
	-- Review 2026-11-11: the room the panel has (Popover.awayRoom on touch, under the full-screen window's title bar
	-- and over its action strip, where Popover.away puts it; the safe area less its margins on PC) and the height its
	-- scrolling rows show in it (Popover.capped: whole while they fit).
	local room = scope:Computed(function(use): number
		local safe = use(Tooltip.SafeArea)
		if use(onTouch) then
			local layer = { w = safe.right, h = safe.bottom }
			local window = WindowFrame.rect(layer, layer, nil, true, safe.top, use(PhoneLayout.Compact))
			return Popover.awayRoom(safe, { top = window.header.bottom, avoid = window.footer })
		end
		return Popover.awayRoom(safe)
	end)
	type Built = { lines: { Instance }, toggle: Instance?, header: Header? }

	-- A plaque on a panel's top edge ("▲ Lepszy", "Założone"): `fill` its face, `edge` its 1-px border, `align` 0 at the
	-- left (12 in), 1 at the right (12 in).
	local function edgePlaque(
		s: Scope,
		text: Fusion.UsedAs<string>,
		color: Fusion.UsedAs<Color3>,
		fill: Fusion.UsedAs<Color3>,
		edge: Fusion.UsedAs<Color3>,
		align: number
	): Instance
		return s:New("TextLabel")({
			Name = "Plaque",
			AnchorPoint = Vector2.new(align, 0.5),
			Position = UDim2.new(align, if align > 0 then -12 else 12, 0, 0),
			Size = UDim2.fromOffset(0, 20),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundColor3 = fill,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = color,
			ZIndex = 205,
			[Children] = {
				s:New("UIPadding")({
					PaddingLeft = UDim.new(0, 8),
					PaddingRight = UDim.new(0, 8),
				}),
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = 1,
					Color = edge,
				}),
			},
		})
	end

	-- One tooltip panel ("Item"): the header box (picture, name in the rarity colour, "Type: …") pinned over the
	-- scrolling rows (HUD R02 dymki, audit P5: the name never scrolls away), on the navy panel framed in the rarity
	-- colour (P5: RarityFrame.panelStroke; Legendary / Mythic add a light on the top edge). `wornPanel`: the worn item's
	-- panel beside the hovered one.
	local function makePanel(
		itemState: Fusion.UsedAs<ItemInstance?>,
		order: number,
		wornPanel: boolean
	): (Instance, ScrollingFrame)
		-- two worn panels stand one under the other: each gets half the room (less the caption's)
		local share = scope:Computed(function(use): number
			return if wornPanel and #use(wornList) > 1 then 0.5 else 1
		end)
		local def = scope:Computed(function(use): Items.ItemDef?
			local item = use(itemState)
			return if item then Items.get(item.id) else nil
		end)
		local element = scope:Computed(function(use): string?
			local item = use(itemState)
			return if item then ItemRoll.elementOf(item) else nil
		end)
		local rarity = scope:Computed(function(use): number?
			local item = use(itemState)
			return if item then Rarities.get(item.rarity).id else nil
		end)
		local showIcon = scope:Computed(function(use): boolean
			return IconState.picture(use, use(def), use(element)) ~= nil
		end)
		-- the main panel on touch turned to the worn item (it is drawn as the worn panel: no comparison, no shop)
		local asWorn = scope:Computed(function(use): boolean
			return wornPanel or use(swapped)
		end)
		local built = scope:Computed(function(use, s: Scope): Built
			local item = use(itemState)
			local lang = use(Text.Lang)
			local worn = use(asWorn)
			if item then
				local rows, toggle, header = build(
					s,
					use,
					item,
					lang,
					if worn then nil else use(shownCtx),
					use(merchantOpen),
					use(fullView),
					worn
				)
				return { lines = rows, toggle = if wornPanel then nil else toggle, header = header }
			end
			local text = if wornPanel then nil else use(emptyText)
			return { lines = if text then { line(s, 1, text, DARK) } else {}, toggle = nil }
		end)
		local headerBox = scope:Computed(function(use, s: Scope): Instance?
			local header = use(built).header
			if not header or header.name == "" then
				return nil
			end
			local icon = use(showIcon)
			local textLeft = if icon then ICON_SIZE + 10 else 0
			local id = use(rarity)
			return s:New("Frame")({
				Name = "Header",
				Size = UDim2.new(1, 0, 0, ICON_SIZE + 12),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundColor3 = Theme.ItemTip.Header,
				ZIndex = 200,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 1,
						Color = Theme.ItemTip.Rule,
					}),
					-- HUD R02 dymki (P5): the rarity strip along the header's top edge
					s:New("Frame")({
						Name = "RarityStrip",
						Position = UDim2.fromOffset(-6, -6),
						Size = UDim2.new(1, 14, 0, 3),
						BorderSizePixel = 0,
						BackgroundColor3 = if id then RarityFrame.color(id) else Theme.ItemTip.FrameDim,
						ZIndex = 201,
					}),
					s:New("UIPadding")({
						PaddingTop = UDim.new(0, 6),
						PaddingBottom = UDim.new(0, 6),
						PaddingLeft = UDim.new(0, 6),
						PaddingRight = UDim.new(0, 8),
					}),
					-- the picture's corner at the top-left (ItemIcon anchors at its centre by default)
					if icon
						then ItemIcon(s, {
							Def = def,
							Element = element,
							AnchorPoint = Vector2.zero,
							Position = UDim2.fromOffset(0, 0),
							Size = UDim2.fromOffset(ICON_SIZE, ICON_SIZE),
						}) :: any
						else nil,
					s:New("Frame")({
						Name = "Titles",
						Position = UDim2.fromOffset(textLeft, 0),
						Size = UDim2.new(1, -textLeft, 0, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						[Children] = {
							s:New("UIListLayout")({
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 1),
							}),
							line(
								s,
								1,
								header.name,
								if header.nameHex then night(header.nameHex) else DARK,
								Theme.TextSize.Body + 2,
								Theme.Fonts.Display
							),
							if header.head
								then line(s, 2, header.head, MUTED, Theme.TextSize.Small, Theme.Fonts.BodyMedium) :: any
								else nil,
						},
					}),
				},
			})
		end)
		local headerSize = scope:Value(Vector2.zero)
		local headerSlot = scope:New("Frame")({
			Name = "HeaderSlot",
			LayoutOrder = 0,
			BackgroundTransparency = 1,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			ZIndex = 200,
			[Out("AbsoluteSize")] = headerSize,
			[Children] = { headerBox :: any },
		})
		-- Touch: the bar pinned under the lines: "Więcej ›" / "Mniej ▼" on the left, "Pokaż założone" / "Pokaż nowy" on
		-- the right while equipping the item takes something off (a 44-px target each).
		local bar = scope:Computed(function(use, s: Scope): Instance?
			local toggle = use(built).toggle
			local canSwap = not wornPanel and use(onTouch) and use(wornOf) ~= nil
			if not canSwap then
				return toggle
			end
			local swap = s:New("TextButton")({
				Name = "WornToggle",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch),
				AutomaticSize = Enum.AutomaticSize.X,
				AutoButtonColor = false,
				BackgroundTransparency = 1,
				Text = Text.get(use, if use(swapped) then "tooltip.worn.back" else "tooltip.worn.show"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.ItemTip.Caption,
				TextXAlignment = Enum.TextXAlignment.Right,
				ZIndex = 202,
				[OnEvent("Activated")] = function()
					touchSwap:set(not Fusion.peek(touchSwap))
				end,
			})
			return s:New("Frame")({
				Name = "TouchBar",
				LayoutOrder = TOGGLE_ORDER,
				BackgroundTransparency = 1,
				Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
				ZIndex = 201,
				-- a copy of the view switch: the built one belongs to the lines' scope (destroying this bar must not take it)
				[Children] = {
					if toggle then viewToggle(s, 1, (toggle :: TextButton).Text) :: any else nil,
					swap,
				},
			})
		end)
		local contentSize = scope:Value(Vector2.zero)
		local linesHeight = scope:Computed(function(use): number
			local scale = use(Scale.Value)
			local header = use(headerSize).Y / scale
			local fixed = PADDING_Y
				+ (if use(bar) then LIST_GAP + Theme.Size.MinTouch else 0)
				+ (if header > 0 then LIST_GAP + header else 0)
			local part = use(share)
			local _, shownHeight =
				Popover.capped(use(contentSize).Y / scale, fixed, use(room) * part - (if part < 1 then 14 else 0))
			return shownHeight
		end)
		local rows = scope:New("ScrollingFrame")({
			Name = "Lines",
			LayoutOrder = 1,
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(1, 0, 0, use(linesHeight))
			end),
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			ScrollingDirection = Enum.ScrollingDirection.Y,
			ScrollBarThickness = 4,
			ScrollBarImageColor3 = MUTED,
			ZIndex = 200,
			[Children] = {
				scope:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, LIST_GAP),
					[Out("AbsoluteContentSize")] = contentSize,
				}),
				scope:Computed(function(use): { Instance }
					return use(built).lines
				end) :: any,
			},
		}) :: ScrollingFrame
		-- Legendary / Mythic (P5): a ~12-px light of the rarity colour on the panel's top edge, fading downwards
		local glow = scope:Computed(function(use, s: Scope): Instance?
			local id = use(rarity)
			if not id or id < Rarities.LEGENDARY then
				return nil
			end
			return s:New("Frame")({
				Name = "RarityGlow",
				Position = UDim2.fromOffset(-10, -PADDING_Y / 2),
				Size = UDim2.new(1, 20, 0, 12),
				BorderSizePixel = 0,
				BackgroundColor3 = RarityFrame.color(id),
				ZIndex = 199,
				[Children] = s:New("UIGradient")({
					Rotation = 90,
					Transparency = NumberSequence.new(0.55, 1),
				}),
			})
		end)
		local body = scope:New("Frame")({
			Name = "Item",
			LayoutOrder = 2,
			Size = UDim2.fromOffset(WIDTH, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundColor3 = Theme.ItemTip.Surface,
			ZIndex = 200,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				RarityFrame.panelStroke(scope, rarity, Theme.ItemTip.Frame),
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0, PADDING_Y / 2),
					PaddingBottom = UDim.new(0, PADDING_Y / 2),
					PaddingLeft = UDim.new(0, 10),
					PaddingRight = UDim.new(0, 10),
				}),
				scope:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, LIST_GAP),
				}),
				glow :: any,
				headerSlot,
				rows,
				bar :: any,
			},
		})
		-- the plaque on the top edge: "Założone" on the worn panel (or the main one turned to it on touch), else the
		-- verdict "▲ Lepszy" / "▼ Gorszy" (TooltipModel.verdict, the "Better item" card's call; "same" says nothing)
		local plaque = scope:Computed(function(use, s: Scope): Instance?
			if use(itemState) == nil then
				return nil
			end
			local id = use(rarity)
			local frame = if id then RarityFrame.color(id) else Theme.ItemTip.FrameDim
			if use(asWorn) then
				local caption = edgePlaque(
					s,
					Text.get(use, "tooltip.worn.caption"),
					Theme.ItemTip.Caption,
					Theme.ItemTip.Surface,
					frame,
					0.5
				)
				caption.Name = "Caption"
				return caption
			end
			local header = use(built).header
			local verdict = if header then header.verdict else nil
			if verdict == "better" then
				return edgePlaque(
					s,
					Text.get(use, "tooltip.verdict.better"),
					Theme.Badge.BetterText,
					Theme.Badge.Better,
					Theme.Badge.Better,
					1
				)
			elseif verdict == "worse" then
				return edgePlaque(
					s,
					Text.get(use, "tooltip.verdict.worse"),
					Theme.ItemTipDelta.Worse,
					Theme.ItemTip.Surface,
					Theme.ItemTipDelta.Worse,
					1
				)
			end
			return nil
		end)
		return scope:New("Frame")({
			Name = if wornPanel then "Worn" else "Panel",
			LayoutOrder = order,
			BackgroundTransparency = 1,
			Size = UDim2.fromOffset(WIDTH, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			Visible = scope:Computed(function(use): boolean
				return not wornPanel or use(itemState) ~= nil
			end),
			[Children] = { body, plaque :: any },
		}),
			rows
	end

	local mainPanel, lines = makePanel(mainItem, 1, false)
	local wornPanel1, wornLines1 = makePanel(wornAt(1), 1, true)
	local wornPanel2, wornLines2 = makePanel(wornAt(2), 2, true)
	local rootSize = scope:Value(Vector2.zero)
	-- Logic/Popover from the measured size: beside the cursor on PC, the half away from the slot on touch
	local placed = scope:Computed(function(use): Popover.Rect
		local own = use(rootSize) / use(Scale.Value)
		local size = { w = math.max(own.X, WIDTH), h = own.Y }
		local safe = use(Tooltip.SafeArea)
		if use(onTouch) then
			-- every touch window is full screen in this layer, under the top bar (Components/Window): its title bar
			-- at the top, its actions in the footer strip at the bottom, others where the window registers them
			local layer = { w = safe.right, h = safe.bottom }
			local window = WindowFrame.rect(layer, layer, nil, true, safe.top, use(PhoneLayout.Compact))
			return Popover.away(use(anchorRect), size, safe, {
				top = window.header.bottom,
				avoid = window.footer,
				keepOff = avoidRects(),
			})
		end
		return Popover.place(use(anchorRect), size, safe, { prefer = "right" :: Popover.Side, gap = Popover.ITEM.gap })
	end)
	-- owner 2026-12-15: the hovered panel stands on the cursor's side of the group (first when the group is right of
	-- the cursor, last when Popover put it left of the cursor at the screen's right edge)
	local hoveredFirst = scope:Computed(function(use): boolean
		return use(placed).left >= use(anchorRect).left
	end)
	local root = scope:New("Frame")({
		Name = "ItemTooltip",
		Parent = parent,
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(0, 0),
		AutomaticSize = Enum.AutomaticSize.XY,
		Visible = scope:Computed(function(use): boolean
			return (use(shown) ~= nil or use(emptyText) ~= nil) and use(DragDrop.Dragging) == nil
		end),
		ZIndex = 200,
		Position = scope:Computed(function(use): UDim2
			local rect = use(placed)
			return UDim2.fromOffset(rect.left, rect.top)
		end),
		[Out("AbsoluteSize")] = rootSize,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				VerticalAlignment = Enum.VerticalAlignment.Top,
				Padding = UDim.new(0, GAP),
			}),
			scope:New("Frame")({
				Name = "Hovered",
				BackgroundTransparency = 1,
				Size = UDim2.fromOffset(WIDTH, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				LayoutOrder = scope:Computed(function(use): number
					return if use(hoveredFirst) then 1 else 3
				end),
				[Children] = {
					-- HUD R02 dymki: room for the verdict plaque standing on the panel's top edge
					scope:New("UIPadding")({ PaddingTop = UDim.new(0, 10) }),
					mainPanel,
				},
			}),
			-- the worn panels, one under the other, with room for the caption standing on each one's top edge
			scope:New("Frame")({
				Name = "WornColumn",
				BackgroundTransparency = 1,
				Size = UDim2.fromOffset(0, 0),
				AutomaticSize = Enum.AutomaticSize.XY,
				LayoutOrder = 2,
				Visible = scope:Computed(function(use): boolean
					return #use(wornList) > 0
				end),
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 14),
					}),
					scope:New("UIPadding")({ PaddingTop = UDim.new(0, 10) }),
					wornPanel1,
					wornPanel2,
				},
			}),
		},
	})

	scope:Observer(shown):onChange(function()
		touchFull:set(false) -- 2026-10-21: every new item opens compact
		touchSwap:set(false) -- HUD R02 dymki: and on itself, not the worn item
		for _, frame in { lines, wornLines1, wornLines2 } do
			frame.CanvasPosition = Vector2.zero
		end
	end)
	-- review 2026-11-11: the other view starts at its top too
	scope:Observer(fullView):onChange(function()
		for _, frame in { lines, wornLines1, wornLines2 } do
			frame.CanvasPosition = Vector2.zero
		end
	end)

	-- PC: holding the details key shows the full view (2026-10-21) and pins the tooltip (it stops following the mouse);
	-- releasing it goes back to compact and unpins.
	table.insert(
		scope,
		UserInputService.InputBegan:Connect(function(input: InputObject)
			if input.UserInputType == Enum.UserInputType.Keyboard then
				local key = Keybinds.is(input.KeyCode, "item_details")
					and UserInputService:GetFocusedTextBox() == nil
					and not Fusion.peek(Device.Touch)
				if key then
					detailsHeld:set(true)
				end
				if key and Fusion.peek(shown) ~= nil then
					pinned:set(true)
				end
			end
		end)
	)
	table.insert(
		scope,
		UserInputService.InputEnded:Connect(function(input: InputObject)
			if input.UserInputType == Enum.UserInputType.Keyboard and Keybinds.is(input.KeyCode, "item_details") then
				detailsHeld:set(false)
			end
			if input.UserInputType == Enum.UserInputType.Keyboard and Fusion.peek(pinned) then
				if Keybinds.is(input.KeyCode, "item_details") then
					pinned:set(false)
					if not overOwner then
						hide(nil)
					end
				end
			end
		end)
	)

	-- Touch: taps on the open tooltip panels never reach the slots below them.
	DragDrop.SetBlocker(function(point: Vector2): boolean
		if Fusion.peek(shown) == nil then
			return false
		end
		local playerGui = Players.LocalPlayer:FindFirstChildOfClass("PlayerGui")
		if not playerGui then
			return false
		end
		for _, object in playerGui:GetGuiObjectsAtPosition(point.X, point.Y) do
			if object:IsDescendantOf(root) then
				return true
			end
		end
		return false
	end)
	table.insert(scope, function()
		DragDrop.SetBlocker(nil)
	end)
end

return ItemTooltip
