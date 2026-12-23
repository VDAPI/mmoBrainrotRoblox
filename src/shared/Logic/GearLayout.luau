--!strict
-- Content rectangles of the item and character windows (UI plan 2026-11-10, package D; owner 2026-11-10: "niektóre
-- rzeczy zasłaniają inne"). Every function takes the size of the area its window gives the view (the window's content
-- rect, Logic/WindowFrame.content, or the part of it under the window's own tab strip) and never the screen: the
-- audit found a 428-px backpack on an 844x390 phone because the columns came from the viewport, and services whose
-- button slid under the next line on a phone. The rects are relative to the area's top-left corner, in virtual px.
-- A view keeps its list scrolling between its header and its pinned buttons. Adoption stage (UI package D after C,
-- 2026-11-10): the services' main buttons stand in Components/Window's Footer, pinned under the content outside its
-- scroll, so a service's view gets the body above it (WindowFrame.body) and the functions give the footer's parts in
-- the footer row's own rect (the view's width, FOOTER high). The companion backpack and the skills window keep their
-- own bars (the panel is shared with the character window; the skills window has a bar per selection).
-- tests/gearlayout.spec checks every window at its PC content size and on the three phones (PhoneHud.DEVICES) under
-- Roblox's top bar of 0, 36 and 58 real px, which a window takes in virtual px (bar / PhoneHud.SCALE, as
-- Components/Window does with Scale.TopBar / Scale.Value).
--   GearLayout.area(screen, window, touch, topBar?, compact?, footer?)  a window's content (WindowFrame.rect), the
--                                         body above its Footer with `footer` (WindowFrame.body)
--   GearLayout.tabsTop(scroll?)           where a view starts under its window's own tab strip (WindowFrame.tabStrip)
--   GearLayout.character(area, touch)     the character window's columns (Logic/CharacterSections.columns)
--   GearLayout.backpack(area, slot?, hinted?, touch?, paged?)  the backpack panel: header, hint line, filters, page
--                                         tabs, slots, actions
--   GearLayout.skillPanelArea(area)       the PC skill details panel's inner size in the skills window's content
--   GearLayout.skillPanel(area, rows)     PC skill details: the lines over the buttons' rows
--   GearLayout.sheetOverhang(compact)     how far the phone details sheet reaches over the window's bottom padding
--   GearLayout.skillSheet(area)           the phone details sheet: the details over one bar of buttons
--   GearLayout.smithUpgrade(area)         the blacksmith's upgrade view ("Ulepsz" in the footer)
--   GearLayout.smithCraft(area)           the blacksmith's crafting list under its slot tabs (compact rows when low)
--   GearLayout.auctionSell(area) / GearLayout.auctionBrowse(area)  ("Wystaw", "Szukaj" and the pager in the footer)
--   GearLayout.alchemy(area)              the recipes and the brewing queue ("Odbierz wszystko" in the footer)
--   GearLayout.alchemyRow(width) / GearLayout.alchemyBless(area)  ALCH-1: a recipe row's parts, Ysolde's blessings
--   GearLayout.look(area)                 the appearance window: preview and picker side by side
--   GearLayout.wardrobe(area, touch, compact)  the wardrobe under its title band: departments, preview, sets, the row
--                                         of kinds, the shelf of tiles, the card
--   GearLayout.vendorBar(width, buttons, amount)  the bar of every NPC item shop (Components/VendorShop): name, amount,
--                                         buttons
--   GearLayout.npcShop(tab, drop)         the NPC shop: what its list gives up to the bars, where the buy bar stands

local BackpackPages = require("./BackpackPages")
local CharacterSections = require("./CharacterSections")
local WindowFrame = require("./WindowFrame")

export type Size = WindowFrame.Size
export type Rect = WindowFrame.Rect

local GearLayout = {}

-- Theme's sizes as the window frame has them (Logic is pure; tests/gearlayout.spec reads Theme.luau to keep them equal)
GearLayout.FOOTER = WindowFrame.FOOTER -- Components/Window's Footer row: the services' main buttons
GearLayout.FOOTER_GAP = WindowFrame.FOOTER_GAP -- between the body and the footer (its rule in the middle)
GearLayout.GAP = 6
GearLayout.BUTTON = WindowFrame.FOOTER -- Theme.Size.ButtonHeight: a footer's buttons are as tall as the row
GearLayout.BUTTON_SMALL = 40 -- Theme.Size.ButtonHeightSmall (PC only; a touch screen takes TOUCH)
GearLayout.TOUCH = WindowFrame.CLOSE -- Theme.Size.MinTouch
GearLayout.ROW_TALL = 64 -- Theme.Size.RowHeightTall: Components/ListRow with `Tall` (a line under the name)
GearLayout.MIN_DETAILS = 260 -- the phone sheet keeps this much for the skill details (UI plan L10)

local function rect(left: number, top: number, right: number, bottom: number): Rect
	return { left = left, top = top, right = right, bottom = bottom }
end

-- The content size of a window of `window` size (WindowFrame.rect): on touch the whole layer under the top bar.
-- `topBar` is in virtual px (Roblox's bar in real px divided by the UI scale). With `footer` (the window has
-- Components/Window's Footer) the body above it: FOOTER and FOOTER_GAP less (WindowFrame.body).
function GearLayout.area(
	screen: Size,
	window: Size,
	touch: boolean,
	topBar: number?,
	compact: boolean?,
	footer: boolean?
): Size
	local body = WindowFrame.body(WindowFrame.rect(screen, window, nil, touch, topBar, compact), footer)
	return { w = body.right - body.left, h = body.bottom - body.top }
end

-- Where a view starts under its window's own tab strip (Components/Tabs: WindowFrame.tabStrip, with the scroll bar's
-- room when the strip has `Scroll`) and GAP under it: the blacksmith's six tabs scroll, the auction's three do not.
function GearLayout.tabsTop(scroll: boolean?): number
	return WindowFrame.tabStrip(scroll).height + GearLayout.GAP
end

-- The footer row of a view `width` wide (Components/Window's Footer: its buttons are BUTTON high, the row's height).
function GearLayout.footerRow(width: number): Size
	return { w = width, h = GearLayout.FOOTER }
end

-- The character window: the left column (name, equipment, sections), the backpack and, when they fit, the statistics.
export type Character = { wide: boolean, compact: boolean, left: Rect, backpack: Rect, right: Rect? }

function GearLayout.character(area: Size, touch: boolean): Character
	local L = CharacterSections.LAYOUT
	local columns = CharacterSections.columns(touch, area.w)
	local left = rect(0, 0, columns.left, area.h)
	if columns.wide then
		local backpackLeft = columns.left + L.gutter
		local backpackRight = backpackLeft + L.middle
		return {
			wide = true,
			compact = columns.compact,
			left = left,
			backpack = rect(backpackLeft, 0, backpackRight, area.h),
			right = rect(backpackRight + L.gutter, 0, area.w, area.h),
		}
	end
	local backpackLeft = columns.left + L.narrowGutter
	return {
		wide = false,
		compact = columns.compact,
		left = left,
		backpack = rect(backpackLeft, 0, math.min(area.w, backpackLeft + L.middle), area.h),
	}
end

-- The backpack panel (UI/Screens/BackpackPanel): the gold and slots header, the hint line under it (Small 17, only while
-- `hinted`: the overflow / pockets line and the opened purse), the filter tabs, the slot grid and the action bar in the
-- footer.
-- On `touch` the sort button and the action buttons are touch targets (44, UI-ZASADY: ButtonHeightSmall only on PC):
-- the header grows to 44 and the action bar is exactly one button high (its sideways scroll bar, shown only when the
-- buttons overflow, lies over their lower edge), so a phone under Roblox's 58-px top bar keeps 2 rows of 56-px slots
-- with the hint line too.
-- Audit 2026-12-15 (przedmioty-plecak P3, owner: pages like Margonem's bags): with `paged` (more than one page of
-- Logic/BackpackPages) the stone page tabs stand in a column left of the grid (`pages`, scrolling on a phone) and the
-- grid keeps 7 columns beside them: 58-px slots on PC (the right padding only 4 there: a page of 6 rows never
-- scrolls), 56 on touch. The window's left column grew to 400 for the 3D character (CharacterSections.LAYOUT), so the
-- backpack keeps its 500.
export type Backpack = {
	header: Rect,
	hint: Rect?,
	tabs: Rect,
	pages: Rect?,
	grid: Rect,
	actions: Rect,
	columns: number,
	rows: number,
}

GearLayout.BACKPACK = table.freeze({
	header = 40,
	touchHeader = 44, -- the sort button as a touch target
	hint = 20, -- one Small (17) line
	tabs = WindowFrame.TAB_HEIGHT, -- Components/Tabs (Theme.Size.TabHeight)
	slot = 58,
	touchSlot = 56, -- the character window's backpack on touch
	gap = 6,
	padLeft = 4,
	padRight = 10, -- the grid's scroll bar (touch: a page scrolls there)
	pcPadRight = 4, -- PC: a page of 6 rows never scrolls
	pageTab = 44, -- the page tabs' column (a touch target wide)
	pageTabH = 56, -- a page tab on PC: the numeral over "18/42"
})

function GearLayout.backpack(area: Size, slot: number?, hinted: boolean?, touch: boolean?, paged: boolean?): Backpack
	local B = GearLayout.BACKPACK
	local size = slot or B.slot
	local header = rect(0, 0, area.w, if touch then B.touchHeader else B.header)
	local y = header.bottom
	local hint: Rect? = nil
	if hinted then
		hint = rect(0, y, area.w, y + B.hint)
		y += B.hint
	end
	local tabs = rect(0, y + GearLayout.GAP, area.w, y + GearLayout.GAP + B.tabs)
	local actionsH = if touch then GearLayout.TOUCH else GearLayout.BUTTON_SMALL + GearLayout.GAP
	local actions = rect(0, area.h - actionsH, area.w, area.h)
	local top = tabs.bottom + GearLayout.GAP
	local bottom = actions.top - GearLayout.GAP
	local pages: Rect? = nil
	local left = 0
	if paged then
		pages = rect(0, top, B.pageTab, bottom)
		left = B.pageTab + GearLayout.GAP
	end
	local grid = rect(left, top, area.w, bottom)
	local step = size + B.gap
	local padRight = if touch then B.padRight else B.pcPadRight
	return {
		header = header,
		hint = hint,
		tabs = tabs,
		pages = pages,
		grid = grid,
		actions = actions,
		-- a row is never longer than a page's row (the grid draws 7 a row; a wider area leaves room on the right)
		columns = math.clamp(
			math.floor((grid.right - grid.left - B.padLeft - padRight + B.gap) / step),
			0,
			BackpackPages.COLUMNS
		),
		rows = math.max(0, math.floor((grid.bottom - grid.top - 4 + B.gap) / step)),
	}
end

-- PC skill details (the right panel of the skills window): the preview on demand, the scrolling lines, the reasons of
-- the disabled buttons and `rows` rows of buttons pinned to the bottom.
export type SkillPanel = { preview: Rect?, lines: Rect, reason: Rect, buttons: Rect }

-- `tree` and `gutter`: the tree's column left of the panel (SkillsWindow/PathTab.LIST_WIDTH) and the gap after it;
-- `top`: the header and the tabs over both (SkillsWindow/Header.HEIGHT, TabBar.HEIGHT and a 6-px gap after each);
-- `pad`: the panel's padding (Theme.Padding.Medium). tests/gearlayout.spec checks them against the window's source.
GearLayout.SKILL = table.freeze({ preview = 150, reason = 20, tree = 510, gutter = 12, top = 102, pad = 14 })

-- The PC details panel's inner size (inside its padding) in a skills window whose content is `area`: the window lays
-- the panel out from this until the panel is measured, and the spec checks the panel at this size.
function GearLayout.skillPanelArea(area: Size): Size
	local S = GearLayout.SKILL
	return { w = area.w - S.tree - S.gutter - 2 * S.pad, h = area.h - S.top - 2 * S.pad }
end

function GearLayout.skillPanel(area: Size, rows: number, preview: boolean?): SkillPanel
	local n = math.max(1, rows)
	local buttonsH = n * GearLayout.BUTTON_SMALL + (n - 1) * GearLayout.GAP
	local buttons = rect(0, area.h - buttonsH, area.w, area.h)
	local reason = rect(0, buttons.top - 4 - GearLayout.SKILL.reason, area.w, buttons.top - 4)
	local top = if preview then GearLayout.SKILL.preview + 8 else 0
	return {
		preview = if preview then rect(0, 0, area.w, GearLayout.SKILL.preview) else nil,
		lines = rect(0, top, area.w, reason.top - 4),
		reason = reason,
		buttons = buttons,
	}
end

-- The phone details sheet of the skills window: the details (scrolling; the name is their first line, the breakpoint
-- cards choose in their own section) over one bar: back, the selection's buttons and, while ranks are reserved,
-- "Cancel" and "Confirm (+N)" (the window's own reservation bar steps aside while the sheet is open). One bar instead of
-- a top bar, a pinned A / B row and an action bar. The sheet covers the window's content and reaches over its bottom
-- padding (sheetOverhang), so on an 844x390 phone under Roblox's 58-px top bar (68.5 virtual px: 295.5 px of content)
-- the details keep 261.5 px, at least MIN_DETAILS.
export type SkillSheet = { body: Rect, bar: Rect }

GearLayout.SHEET_EDGE = 4 -- the sheet stops this far above the window's bottom edge, clear of its frame lines

-- How far below the window's content the phone sheet reaches: the window's bottom padding (WindowFrame.PADDING, or
-- PADDING_COMPACT on a phone's compact window) down to SHEET_EDGE. `area` of skillSheet is the content's size plus this.
function GearLayout.sheetOverhang(compact: boolean): number
	return (if compact then WindowFrame.PADDING_COMPACT else WindowFrame.PADDING) - GearLayout.SHEET_EDGE
end

function GearLayout.skillSheet(area: Size): SkillSheet
	local bar = rect(0, area.h - GearLayout.TOUCH, area.w, area.h)
	return { body = rect(0, 0, area.w, bar.top), bar = bar }
end

-- The blacksmith's upgrade view (under the window's tabs, above its footer): the items to pick on the left; on the
-- right the anvil (a panel that flashes with the result) holding the picked item, a scrolling middle (name,
-- comparison, chance and cost, the Scroll of Protection) and the result line. "Ulepsz" stands in the window's footer
-- under the anvil (`button`, in the footer row), so it never covers the scroll's line on a phone. A short area (a
-- phone) puts the item next to the middle instead of above it.
export type SmithUpgrade = {
	list: Rect,
	anvil: Rect,
	slot: Rect,
	middle: Rect,
	result: Rect,
	button: Rect, -- in the footer row (footerRow(area.w))
	row: boolean, -- the item stands left of the middle
}

GearLayout.SMITH = table.freeze({ list = 262, gutter = 18, slot = 84, result = 28, pad = 10, minMiddle = 120 })

function GearLayout.smithUpgrade(area: Size): SmithUpgrade
	local S = GearLayout.SMITH
	local x = S.list + S.gutter
	local width = area.w - x
	local button = rect(x, 0, area.w, GearLayout.BUTTON)
	local anvil = rect(x, 0, area.w, area.h)
	local left, right = anvil.left + S.pad, anvil.right - S.pad
	local result = rect(left, anvil.bottom - S.pad - S.result, right, anvil.bottom - S.pad)
	local slot = rect(x + width / 2 - S.slot / 2, S.pad, x + width / 2 + S.slot / 2, S.pad + S.slot)
	local middle = rect(left, slot.bottom + 8, right, result.top - 4)
	local row = middle.bottom - middle.top < S.minMiddle
	if row then
		slot = rect(left, S.pad, left + S.slot, S.pad + S.slot)
		middle = rect(slot.right + 12, S.pad, right, result.top - 4)
	end
	return {
		list = rect(0, 0, S.list, area.h),
		anvil = anvil,
		slot = slot,
		middle = middle,
		result = result,
		button = button,
		row = row,
	}
end

-- The blacksmith's crafting view (under the window's tabs, above its footer, where its class and level filters
-- stand): its own slot tabs (Components/Tabs) over the recipes, one row each: the item, its name with the gold left of
-- "Wykuj" at the row's right end, under them the materials. Review 2026-11-11 (UI plan L10: at least two rows of a
-- list on a phone): a list lower than two rows of `row` takes compact rows (a smaller item, the button a touch target
-- still), so a phone under Roblox's 58-px top bar shows two recipes, where the 70-px rows showed 1.8; the gold moved
-- up to the name's line, so the longest materials (three, with counts in the hundreds) keep one line on a 667-px phone.
-- `x` is where the name and the materials start in a row, `text` the materials' width, `name` the name's.
export type SmithCraft = {
	list: Rect,
	compact: boolean,
	row: number,
	icon: number,
	rows: number,
	x: number,
	text: number,
	name: number,
	strip: number, -- 2026-12-11: the rarity pills' strip above the list (0: the footer's rarity button instead)
}

GearLayout.CRAFT = table.freeze({
	row = 70,
	icon = 56,
	button = 48,
	compactRow = 58,
	compactIcon = 44,
	gap = 6, -- between the rows
	inset = 10, -- the list's right padding, clear of its scroll bar
	forge = 130, -- "Wykuj", `edge` in from the row's right end
	edge = 8,
	gold = 104, -- the gold, left of "Wykuj" on the name's line (2026-12-11: six digits, Mythic recipes)
	-- 2026-12-10: a material chip under the name: its small slot, 3 px, "have/need" (Small 17), `chipGap` apart
	chipIcon = 22,
	chipText = 64, -- 2026-12-11: the widest "have/need" a chip takes (chips size to their text)
	chipGap = 8,
	-- owner 2026-12-11: the rarity pills' strip between the slot tabs and the list
	strip = 36,
})

function GearLayout.smithCraft(area: Size): SmithCraft
	local C = GearLayout.CRAFT
	-- owner 2026-12-11: the rarity pills' strip when two compact rows still fit under it (else the footer's button)
	local below = area.h - GearLayout.tabsTop()
	local strip = if below - C.strip >= 2 * C.compactRow + C.gap then C.strip else 0
	local list = rect(0, GearLayout.tabsTop() + strip, area.w, area.h)
	local h = list.bottom - list.top
	local compact = h < 2 * C.row + C.gap
	local row = if compact then C.compactRow else C.row
	local icon = if compact then C.compactIcon else C.icon
	-- the item as far in from the row's left as from its top, the text 11 px after it
	local x = (row - icon) / 2 + icon + 11
	local text = list.right - list.left - C.inset - x - (C.forge + 2 * C.edge)
	return {
		list = list,
		compact = compact,
		row = row,
		icon = icon,
		rows = math.max(0, math.floor((h + C.gap) / (row + C.gap))),
		x = x,
		text = text,
		name = text - C.gold - C.edge,
		strip = strip,
	}
end

-- The auction's "Sell" view: the backpack's items (left half), the form (right half, scrolling); "Wystaw przedmiot"
-- in the window's footer under the form (`button`, in the footer row).
export type AuctionSell = { items: Rect, form: Rect, button: Rect }

function GearLayout.auctionSell(area: Size): AuctionSell
	local half = area.w / 2
	return {
		items = rect(0, 0, half - 8, area.h),
		form = rect(half + 8, 0, area.w, area.h),
		button = rect(half + 8, 0, area.w, GearLayout.BUTTON),
	}
end

-- The auction's "Browse" view. Auction v2 (2026-12-15, audit P4: on a 667-px phone the 250-px filter column left the
-- names ~45 px): one chip strip over the results ("Filtry ▼", "Dla mnie", the categories; touch high, scrolling
-- sideways), the opened filters scroll with the results under it, so every row has the view's whole width. The
-- window's footer holds "Szukaj" at its left and the pager beside it (`search` and `pager`, in the footer row).
export type AuctionBrowse = { bar: Rect, results: Rect, search: Rect, pager: Rect }

GearLayout.BROWSE = table.freeze({ bar = 50, gap = 6, search = 150, gutter = 10, pageButton = 110 })

function GearLayout.auctionBrowse(area: Size): AuctionBrowse
	local B = GearLayout.BROWSE
	return {
		bar = rect(0, 0, area.w, B.bar),
		results = rect(0, B.bar + B.gap, area.w, area.h),
		search = rect(0, 0, B.search, GearLayout.BUTTON),
		pager = rect(B.search + B.gutter, 0, area.w, GearLayout.BUTTON),
	}
end

-- The alchemist's window: the recipes (tabs and a scrolling list) and the brewing queue on the right: its title and
-- the orders as list rows (Components/ListRow `Tall`: the name over the time left, a progress line under them),
-- scrolling; "Odbierz wszystko" in the window's footer under the queue (`collect`, in the footer row).
-- Review 2026-11-11: the orders' names are Small 17 (ListRow `Dense`; at Body 20 every blessing read
-- "Błogosławieństw…"), and the queue is `wide` where the recipes keep `recipes` px beside it (their group tabs whole
-- and every ingredients line in two lines: PC and the 932-px phone), so every name reads apart there ("Eliksir
-- Odporności na Truciznę" and "... na Błyskawice" need 224 px of text); the narrower phones keep `queue` and leave
-- the recipes their width, and there the blessings still read apart ("Błogosławieństwo W…", "Błogosławieństwo S…").
-- ALCH-1 (alchemia wariant B, owner 2026-12-15): the footer also holds the order size (x1 / x3 / x5, `sizes`, from its
-- left end) and "Tylko gotowe" (`filter`, beside them; hidden at Ysolde, whose blessings are one recipe at a time),
-- both left of "Odbierz wszystko".
export type Alchemy = {
	recipes: Rect,
	title: Rect,
	queue: Rect,
	collect: Rect,
	rows: number,
	sizes: Rect,
	filter: Rect,
}

GearLayout.ALCHEMY = table.freeze({
	queue = 270,
	wide = 300,
	recipes = 570,
	gutter = 16,
	title = 36,
	gap = 6,
	-- ALCH-1: a recipe row (audit P8: the ingredients as chips with their icon, like the forge's GearLayout.CRAFT): the
	-- item, then the name and the time on its first line and the chips on the second; the gold over "Zleć" on the right
	row = 78,
	icon = 56,
	order = 112, -- "Zleć" and the gold over it, `edge` in from the row's right end
	orderButton = 44, -- "Zleć": a touch target on every screen
	edge = 8,
	inset = 10, -- the list's right padding, clear of its scroll bar
	time = 92, -- the brewing time at the end of the name's line (Small: "⌛ 6:00:00")
	chipIcon = 22,
	chipGap = 8,
	-- ALCH-1 (audit P1): Ysolde's blessings: the five lines' tiles, the tier pills (I..V), the effect line and the row
	tile = 56,
	pill = 36,
	effect = 28,
	-- the footer's order size pills and the "Tylko gotowe" switch
	sizePill = 52,
	filter = 170,
})

function GearLayout.alchemy(area: Size): Alchemy
	local A = GearLayout.ALCHEMY
	local x = area.w - (if area.w - A.wide - A.gutter >= A.recipes then A.wide else A.queue)
	local queue = rect(x, A.title + 4, area.w, area.h)
	local sizes = 3 * A.sizePill + 2 * GearLayout.GAP
	return {
		recipes = rect(0, 0, x - A.gutter, area.h),
		title = rect(x, 0, area.w, A.title),
		queue = queue,
		collect = rect(x, 0, area.w, GearLayout.BUTTON),
		rows = math.max(0, math.floor((queue.bottom - queue.top + A.gap) / (GearLayout.ROW_TALL + A.gap))),
		sizes = rect(0, 0, sizes, GearLayout.BUTTON),
		filter = rect(sizes + 2 * GearLayout.GAP, 0, sizes + 2 * GearLayout.GAP + A.filter, GearLayout.BUTTON),
	}
end

-- ALCH-1: a recipe row `width` wide (the list's width less its `inset`): where the name and the chips start (`x`), the
-- chips' room (`chips`) and the name's (`name`, the time after it on the same line).
export type AlchemyRow = { x: number, chips: number, name: number }

function GearLayout.alchemyRow(width: number): AlchemyRow
	local A = GearLayout.ALCHEMY
	local x = (A.row - A.icon) / 2 + A.icon + 10
	local chips = width - x - (A.order + 2 * A.edge)
	return { x = x, chips = chips, name = chips - A.time }
end

-- ALCH-1 (audit P1): Ysolde's view in the recipes' rect `area` (its own coordinates): the lines' tiles, the tier pills,
-- the effect line with its (i) and the chosen blessing's row, one under the other.
export type AlchemyBless = { tiles: Rect, pills: Rect, effect: Rect, row: Rect }

function GearLayout.alchemyBless(area: Size): AlchemyBless
	local A = GearLayout.ALCHEMY
	local gap = GearLayout.GAP
	local tiles = rect(0, 0, area.w, A.tile)
	local pills = rect(0, tiles.bottom + gap, area.w, tiles.bottom + gap + A.pill)
	local effect = rect(0, pills.bottom + gap, area.w, pills.bottom + gap + A.effect)
	local row = rect(0, effect.bottom + gap, area.w, effect.bottom + gap + A.row)
	return { tiles = tiles, pills = pills, effect = effect, row = row }
end

-- The appearance window: the preview (its 330 x 420 shape, smaller when the area is) next to the 440-wide picker; one
-- column only when the two do not fit side by side. The cost and "Zmień wygląd" stand in the window's footer
-- (`cost` and `button`, in the footer row: the button at its right end, the cost line left of it), so the preview
-- takes the body's whole height: the footer's gap and rule keep it off the button (it kept 16 px above the window's
-- edge before).
export type Look = { row: boolean, preview: Rect, picker: Rect, cost: Rect, button: Rect }

GearLayout.LOOK = table.freeze({ picker = 440, gap = 22, previewW = 330, previewH = 420, minW = 180, button = 220 })

-- The footer's cost line and button of a view `width` wide.
local function lookFooter(width: number): (Rect, Rect)
	local L = GearLayout.LOOK
	local button = rect(width - L.button, 0, width, GearLayout.BUTTON)
	return rect(0, 0, button.left - GearLayout.GAP, GearLayout.BUTTON), button
end

function GearLayout.look(area: Size): Look
	local L = GearLayout.LOOK
	local room = area.w - L.picker - L.gap
	if room >= L.minW then
		local h = math.min(L.previewH, area.h, room * L.previewH / L.previewW)
		local w = math.floor(h * L.previewW / L.previewH)
		h = math.floor(h)
		local left = math.floor((area.w - (w + L.gap + L.picker)) / 2)
		local cost, button = lookFooter(area.w)
		return {
			row = true,
			preview = rect(left, 0, left + w, h),
			picker = rect(left + w + L.gap, 0, left + w + L.gap + L.picker, area.h),
			cost = cost,
			button = button,
		}
	end
	local w = math.min(area.w, L.previewW)
	local h = math.floor(w * L.previewH / L.previewW)
	local x = math.floor((area.w - w) / 2)
	local pickerW = math.min(area.w, L.picker)
	local px = math.floor((area.w - pickerW) / 2)
	local cost, button = lookFooter(area.w)
	return {
		row = false,
		preview = rect(x, 0, x + w, h),
		picker = rect(px, h + L.gap, px + pickerW, math.max(area.h, h + L.gap + 1)),
		cost = cost,
		button = button,
	}
end

-- The wardrobe (UI/Screens/Wardrobe; mock-up R03, docs/zespol/postac/OKNO.md). `area` is the window under its title
-- band, the wood round the board included: the departments are tabs in a wooden band over the board on PC and a rail of
-- icons beside it on a phone, so the window (Components/Window's Scene) takes `band` and `rail` from here. On the board:
-- the preview with the sets under it, right of it the row of kinds, the shelf of tiles and the card of the picked thing.
-- A phone has no room for the row of sets: a button in the preview turns the shelf into the five sets.
export type Wardrobe = {
	band: number, -- the wood over the board (the tabs)
	rail: number, -- the wood left of the board (the icons)
	hit: number, -- a control's height (and least width)
	pad: number, -- the board's padding
	depts: Rect, -- the tabs, or the rail's icons one under another
	preview: Rect, -- the 3D view and what is drawn over it: from the board's edge to the shelf's column
	turn: Rect, -- the half-turn button
	swatches: Rect, -- the dyes of the shown outfit, one under another, below the line of what is tried on
	sets: Rect?, -- the row of sets (nil on a phone)
	setsButton: Rect?, -- the button that opens them (a phone only)
	control: Rect, -- the kinds, the filter or the mount picker
	shelf: Rect,
	card: Rect,
	columns: number,
	tile: { w: number, h: number, picture: number, gapX: number, gapY: number },
}

GearLayout.WARDROBE = table.freeze({
	inset = 8, -- UI/Wood.INSET, INSET_COMPACT
	insetCompact = 5,
	band = 4, -- the chosen tab reaches this much over the others
	rail = 60,
	railIcon = 58,
	touch = 52, -- 44 real px at the touch scale
	left = 440,
	leftTablet = 380,
	leftShare = 0.2625, -- of a phone's width (262 of 998)
	turnLift = 12, -- the half-turn button over the row of sets
	setsButton = 98,
	card = 112,
	cardCompact = 64,
	room = 4, -- a tile's frame is drawn outside it
	bar = 10, -- the scroll bar
	columns = 4,
	tileMin = 132,
	setMin = 88, -- the five sets of a phone stand in one row
})

-- The tiles of a shelf `width` wide: at most `columns` in a row, each at least `min` wide.
function GearLayout.wardrobeColumns(width: number, columns: number, min: number, gap: number): (number, number)
	local W = GearLayout.WARDROBE
	local inner = width - 2 * W.room - W.bar
	local count = math.clamp(math.floor((inner + gap) / (min + gap)), 1, columns)
	return count, math.floor((inner - (count - 1) * gap) / count)
end

function GearLayout.wardrobe(area: Size, touch: boolean, compact: boolean): Wardrobe
	local W = GearLayout.WARDROBE
	local hit = if touch then W.touch else GearLayout.TOUCH
	local inset = if compact then W.insetCompact else W.inset
	local pad = if compact then 8 else 14
	local band = if compact then 0 else hit + W.band
	local rail = if compact then W.rail else 0
	local board = rect(inset + rail, band, area.w - inset, area.h - inset)
	local leftW = if compact then math.floor(area.w * W.leftShare) elseif touch then W.leftTablet else W.left
	local column = rect(board.left + pad, board.top + pad, board.left + pad + leftW, board.bottom - pad)
	local gutter = if compact then 10 else 14
	local sets = if compact then nil else rect(column.left, column.bottom - hit, column.right, column.bottom)
	local turn = if sets
		then rect(column.right - hit, sets.top - W.turnLift - hit, column.right, sets.top - W.turnLift)
		else rect(column.left, column.bottom - hit, column.left + hit, column.bottom)
	local right = rect(column.right + gutter, column.top, board.right - pad, column.bottom)
	local gap = if compact then 6 else 10
	local control = rect(right.left, right.top, right.right, right.top + hit)
	local card = rect(right.left, right.bottom - (if compact then W.cardCompact else W.card), right.right, right.bottom)
	local shelf = rect(right.left, control.bottom + gap, right.right, card.top - gap)
	local columns, tileW = GearLayout.wardrobeColumns(shelf.right - shelf.left, W.columns, W.tileMin, gap)
	return {
		band = band,
		rail = rail,
		hit = hit,
		pad = pad,
		depts = if compact
			then rect(2, 4, inset + rail, board.bottom)
			else rect(inset + 10, 0, area.w - inset - 10, band),
		preview = rect(
			board.left,
			board.top,
			column.right + math.floor(gutter / 2),
			if sets then sets.top - 4 else board.bottom
		),
		turn = turn,
		swatches = rect(column.left, column.top + hit + gap, column.left + hit, turn.top - gap),
		sets = sets,
		setsButton = if compact
			then rect(column.right - W.setsButton, column.bottom - hit, column.right, column.bottom)
			else nil,
		control = control,
		shelf = shelf,
		card = card,
		columns = columns,
		tile = {
			w = tileW,
			h = if compact then 136 else 191,
			picture = if compact then 96 else 139,
			gapX = gap,
			gapY = if compact then 8 else gap,
		},
	}
end

-- Owner 2026-12-09 ("Zrób żeby u handlarzy sprzedających itemy były te same interfejsy i fajnie poukładane
-- tematycznie itemy"): every NPC that sells items (the shop's Buy tab, the backpack merchant, the Portal Master, the
-- Huntmaster, the wandering merchant, the Arena Master's tokens) shows Components/VendorShop: a top row (the tabs or
-- the vendor's line on the left, the wallet on the right), the shelf of themed groups (a header over a grid of cards:
-- the icon, its price under it, a corner badge) and the bar of the picked card (its name and line on the left, the
-- amount and the vendor's buttons on the right). `top` and `bar` are NPC_SHOP's `tabs` and `buyBar`.
GearLayout.VENDOR = table.freeze({
	top = 50,
	card = table.freeze({ w = 84, h = 98 }),
	icon = 60,
	gap = 6,
	header = 30,
	bar = 64,
	amount = 190, -- − n + Max
	button = 150, -- a button's default width
	pad = 8, -- the bar's padding on both sides
	name = 180, -- the least the picked card's name and line keep on its left
})

export type Span = { left: number, right: number }
export type VendorBar = { name: Span, amount: Span?, buttons: { Span } }

-- The bar of a VendorShop `width` wide: the buttons of these widths at its right end (in order, the last at the end),
-- the amount (− n + Max) left of them when `amount`, the name and line on the left in what remains.
function GearLayout.vendorBar(width: number, buttons: { number }, amount: boolean): VendorBar
	local V = GearLayout.VENDOR
	local right = width - V.pad
	local spans: { Span } = {}
	for i = #buttons, 1, -1 do
		spans[i] = { left = right - buttons[i], right = right }
		right -= buttons[i] + V.gap
	end
	local amountSpan: Span? = nil
	if amount then
		amountSpan = { left = right - V.amount, right = right }
		right -= V.amount + V.gap
	end
	return { name = { left = V.pad, right = right }, amount = amountSpan, buttons = spans }
end

-- The NPC shop (UI/Screens/ShopWindow): the tab row over the list; under the list the buy bar (Buy tab, 6 px over
-- the list's end) or the sell bar (Sell tab), and the strip a backpack item is dropped on to sell it (Buy and Buy
-- back). Review 2026-11-11: on touch the shop and the backpack swap places (WindowManager's "Plecak" / "‹ Sklep"), so
-- the strip is of use only after a backpack item was picked there; `drop` is whether it shows, and without it the
-- list and the buy bar take its room (a phone's Buy list showed about one row of icons). Returns how much of the
-- content's height the list gives up (the tab row and the bars) and how far the buy bar stands over the bottom.
GearLayout.NPC_SHOP = table.freeze({ tabs = 50, buyBar = 64, sellBar = 60, drop = 44, gap = 6 })

function GearLayout.npcShop(tab: string, drop: boolean): (number, number)
	local S = GearLayout.NPC_SHOP
	if tab == "sell" then
		return S.tabs + S.sellBar, 0
	end
	local lift = if drop then S.drop + S.gap else 0
	if tab == "buy" then
		return S.tabs + lift + S.buyBar + S.gap, lift
	end
	return S.tabs + lift, lift
end

return GearLayout
