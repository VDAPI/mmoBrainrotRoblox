--!strict
-- Owner 2026-11-10 ("bardzo dużo napisów, niektóre rzeczy zasłaniają inne, zbyt szczegółowe opisy, nic się nie
-- zwija"): the chrome heights and list rows of the world and social windows (UI plan, package E), so a phone keeps
-- room for its lists. Every function takes the window's content size (Logic/WindowFrame.rect(...).content, virtual
-- pixels) and the device ("phone" = a compact touch screen, UI/PhoneLayout.Compact; "tablet" = any other touch
-- screen) and returns the heights the window lays out with and the list it scrolls; the windows read the chrome
-- numbers, tests/worldlayout.spec checks the lists on every screen of tests/uiframe.spec (at least 2-3 rows on a
-- phone, 5 on PC, never a negative size). The emote wheel, the fishing panel and the character select take the
-- whole layer instead. Pure (Lune).
-- UI package C's parts (owner 2026-11-10, "too much text, things covering each other, nothing folds"): a window with a
-- pinned footer (Components/Window `Footer`) passes its content above the footer (Logic/WindowFrame.body); the tab
-- strips are WindowFrame.tabStrip high and the list rows Theme.Size.RowHeight (48) or, with a second line,
-- RowHeightTall (64), as Components/Tabs and ListRow draw them.

local PhoneHud = require("./PhoneHud")
local TextCaps = require("./TextCaps")
local WindowFrame = require("./WindowFrame")

local WorldLayout = {}

export type Device = "pc" | "tablet" | "phone"
export type Size = { w: number, h: number }
export type Rect = { left: number, top: number, right: number, bottom: number }
-- A scrolling list: where it starts in its frame, how tall it is, its row and the gap between rows.
export type List = { top: number, height: number, row: number, gap: number }

-- The content a window passes when it reads only its chrome (its list fills the rest of its frame with a scale of 1).
WorldLayout.CHROME = table.freeze({ w = 0, h = 0 }) :: Size

-- Components/Section's numbers (tests/worldlayout.spec reads Section.luau and Theme.luau to keep them equal): the
-- header Theme.Size.SectionHeader (32) on PC and Theme.Size.MinTouch on touch, the folded summary line 26 / 44, the
-- gap Theme.Padding.Small.
WorldLayout.SECTION = table.freeze({ header = 32, headerTouch = 44, summary = 26, summaryTouch = 44, gap = 8 })
-- Theme.TextSize.Body and Small: the line heights the dialogue boxes count in.
WorldLayout.BODY = 20
WorldLayout.SMALL = 17
-- Theme.Size.RowHeight and RowHeightTall: Components/ListRow's one-line and two-line rows.
WorldLayout.ROW = 48
WorldLayout.ROW_TALL = 64
-- A scrolling tab strip (Components/Tabs `Scroll`, the bar's room under the row) and a plain one.
local STRIP = WindowFrame.tabStrip(true).height
local TABS = WindowFrame.tabStrip(false).height

-- The device of a screen: a touch screen is a phone while compact (UI/PhoneLayout.Compact).
function WorldLayout.device(touch: boolean, compact: boolean): Device
	if compact then
		return "phone"
	elseif touch then
		return "tablet"
	end
	return "pc"
end

-- Whole rows of `list` that show at once, after `skip` pixels at its top (a folded section header in the list).
function WorldLayout.rows(list: List, skip: number?): number
	local free = list.height - (skip or 0)
	return math.max(0, math.floor((free + list.gap) / (list.row + list.gap) + 1e-6))
end

-- The height of a Components/Section: open with a body `body` tall, or folded (its summary line when it has one).
function WorldLayout.section(device: Device, open: boolean, body: number, summary: boolean?): number
	local touch = device ~= "pc"
	local S = WorldLayout.SECTION
	local header = if touch then S.headerTouch else S.header
	if open then
		return header + S.gap + body
	end
	if summary then
		return header + S.gap + (if touch then S.summaryTouch else S.summary)
	end
	return header
end

-- Rankings ---------------------------------------------------------------------------------------------------------
-- powroty/rankingi 2026-12-15 (5 tabs): the tab strip on top on every device (`strip`, the board 8 px under it). The
-- board: the title with its (i) and the end of the week / season, the filter strip (`filter`: the classes, the arena
-- brackets; the week's "All / Guild" is the window's title bar button), the column heads (`head`, none on a phone), the
-- rows (on PC and a tablet the podium is a Section in the list, `podium` its body; a phone has none and keeps 1-3 in
-- the table), the pinned own row "You" (`pinned`, always visible), and on PC and a tablet the update time (`footer`).
-- The week shows the card "Your week" on the right (`card` wide, on a phone too: its screen is wide and short), the
-- last week's winners folded at its bottom.
-- 2026-12-15 arena_ranking_wdr: `modes` = the board has a mode switch (the arena tab, "1 na 1 | 3 na 3"), left of
-- the brackets in the filter row (WorldLayout.MODE_SWITCH); the filter row exists on every device, so no extra room.
export type Rankings = {
	strip: number,
	title: number,
	filter: number,
	card: number,
	headTop: number,
	head: number,
	pinned: number,
	footer: number,
	footerLines: number,
	podium: number,
	list: List,
}

WorldLayout.RANK_CARD = 250 -- the week's card
-- 2026-12-15 arena_ranking_wdr: the arena tab's mode switch: two buttons ("1 na 1", "3 na 3") and the gap between.
WorldLayout.MODE_SWITCH = table.freeze({ button = 72, gap = 4, width = 148 })

function WorldLayout.rankings(
	content: Size,
	device: Device,
	filter: boolean,
	_info: boolean,
	week: boolean?,
	modes: boolean?
): Rankings
	local touch = device ~= "pc"
	local phone = device == "phone"
	local strip = STRIP
	local board = content.h - (strip + 8)
	local title = if phone then 30 else 34
	local filterH = if filter or modes then STRIP else 0
	local headTop = title + 4 + (if filterH > 0 then filterH + 4 else 0)
	local head = if phone then 0 else 30
	local row = if touch then 44 else 40
	local footerLines = if phone then 0 else 1
	local footer = footerLines * 22
	local top = headTop + head + 2
	return {
		strip = strip,
		title = title,
		filter = filterH,
		card = if week then WorldLayout.RANK_CARD else 0,
		headTop = headTop,
		head = head,
		pinned = row,
		footer = footer,
		footerLines = footerLines,
		podium = if phone then 0 else (if touch then 104 else 118) + 8,
		list = { top = top, height = board - top - row - 4 - footer, row = row, gap = 2 },
	}
end

-- Season pass ------------------------------------------------------------------------------------------------------
-- powroty/przepustka 2026-12-15 ("Przepustka 2.0", the audit's sketch): the header (the season and when it ends on the
-- left, the tier in a ring with the bar of the tier and its (i) on the right; a phone: one line over a thin bar), the
-- toolbar (the tabs Rewards | Challenges n/7 | Points and "today" on the right), the body and the footer (the goal at
-- the last tier, "Unlock premium" and "Claim (n)"). PC: the reward preview on the left (`preview`) beside the strip of
-- tiers (free over premium) and the folded challenges of the week under it (`challenges`). Touch: a list of tier rows
-- under their heads (a phone's rows 50: the icon 40, the name and the state one line each); a tap opens the preview as
-- a sheet from the bottom.
export type Season = {
	header: number,
	toolbar: number,
	gap: number,
	heads: number,
	row: number,
	icon: number,
	tierCol: number,
	tabsWidth: number,
	list: List,
	columns: number,
	preview: number, -- PC: the width of the reward preview (0 on touch: a sheet)
	footer: number, -- 0 on a phone
	challenges: number, -- PC: the height of the folded challenges under the strip
}

WorldLayout.SEASON_STRIP = table.freeze({ col = 88, tierRow = 28, cell = 84, side = 96 })

function WorldLayout.season(content: Size, device: Device): Season
	local phone = device == "phone"
	local header = if phone then 40 else 72
	local toolbar, gap = TABS, 8 -- Theme.Padding.Small
	local heads = if phone then 24 else 28
	local footer = if phone then 0 else 56 -- a phone: "Claim" in the toolbar, "Unlock" in the preview sheet
	local top = header + toolbar + gap + heads + 4 + 4
	local strip = WorldLayout.SEASON_STRIP
	local row = if phone then 50 else 96
	local preview = if device == "pc" then 260 else 0
	return {
		header = header,
		toolbar = toolbar,
		gap = gap,
		heads = heads,
		row = row,
		icon = if phone then 40 else 48,
		tierCol = if phone then 52 else 64,
		tabsWidth = if phone then 330 else 420,
		list = { top = top, height = content.h - top - footer - (if footer > 0 then gap else 0), row = row, gap = gap },
		-- PC: tier columns that show in the strip beside the preview
		columns = math.floor((content.w - preview - gap - strip.side + gap) / (strip.col + gap)),
		preview = preview,
		footer = footer,
		challenges = 112,
	}
end

-- The PC strip's height: the tier row and the two tracks.
function WorldLayout.seasonStrip(): number
	local strip = WorldLayout.SEASON_STRIP
	return 4 + strip.tierRow + 6 + strip.cell + 6 + strip.cell + 12
end

-- The statistics book (the achievements window) ----------------------------------------------------------------------
-- Owner 2026-12-09 ("po lewo mamy te 5 zakładek i wybierając jedna na środku pojawia się wybrana"; the sketch: the
-- bestiary's map headings with monster tiles in the middle, the monster's look and statistics on the right): the five
-- tabs in a stone column on the left (`side`), the chosen page in the middle and, on the bestiary only, the chosen
-- entry's panel on the right (`panel`; a phone has none: a tap opens it as a sheet over the window). The middle's
-- tiles and statistic cards fill whole columns of a UIGridLayout (`columns`, `cardColumns`), the scroll bar's room
-- kept. tests/worldlayout.spec: every screen keeps 2 tile columns on a phone and 3 elsewhere, the tab labels fit the
-- column, nothing negative.
-- powroty/bestiariusz 2026-12-15: the tile carries the name in up to 2 lines, the step bar and the tier dots (112 x 132);
-- a page of numbers opens with the band of 4 large numbers (`heroColumns` 4, or 2 x 2 when a column would be narrower
-- than `heroCell`); the bestiary's panel has the preview over the details (`preview`, a phone's sheet `previewPhone`)
-- and the bestiary's middle the bar of the summary and the filters (`top`, a phone `topPhone`: two rows).
export type StatsBook = {
	side: number,
	gap: number,
	panel: number,
	middle: number,
	tile: { w: number, h: number },
	columns: number,
	card: { w: number, h: number },
	cardColumns: number,
	pageMiddle: number, -- the middle of a page of numbers (no panel on the right)
	heroColumns: number,
}

WorldLayout.STATS_BOOK = table.freeze({
	side = 180,
	sidePhone = 156,
	gap = 8,
	panel = 300,
	scroll = 14, -- the scroll bar and the gap beside it
	tile = table.freeze({ w = 112, h = 132 }),
	tilePhone = table.freeze({ w = 100, h = 124 }),
	tileGap = 8,
	card = table.freeze({ w = 210, h = 88 }),
	cardPhone = table.freeze({ w = 206, h = 84 }),
	hero = 92, -- a row of the band of large numbers
	heroPhone = 84,
	heroCell = 190, -- the narrowest column of the band (else 2 x 2)
	preview = 150, -- the bestiary panel's model preview
	previewPhone = 120, -- ... in a phone's sheet (the details keep ~170 px)
	top = 52, -- the bestiary's summary and filters bar
	topPhone = 96,
	cardPad = 10, -- a card's padding left and right (its label fits the rest in one line)
	heading = 36, -- a map's or a group's stone heading
	tabPad = 14 + 6, -- SideTabs' padding left and right
})

local function fill(room: number, cell: number, gap: number): number
	return math.max(1, math.floor((room + gap) / (cell + gap) + 1e-6))
end

-- A grid of cells at least `cell` wide in a row `width` wide (the scroll bar's room taken off): how many columns and
-- the cell width that fills the row exactly.
function WorldLayout.gridCells(width: number, cell: number): (number, number)
	local B = WorldLayout.STATS_BOOK
	local room = math.max(0, width - B.scroll)
	local columns = fill(room, cell, B.tileGap)
	return columns, math.max(1, math.floor((room - (columns - 1) * B.tileGap) / columns))
end

function WorldLayout.statsBook(content: Size, device: Device): StatsBook
	local B = WorldLayout.STATS_BOOK
	local phone = device == "phone"
	local side = if phone then B.sidePhone else B.side
	local panel = if phone then 0 else B.panel
	local middle = math.max(0, content.w - side - B.gap - (if panel > 0 then panel + B.gap else 0))
	local tile = if phone then B.tilePhone else B.tile
	local card = if phone then B.cardPhone else B.card
	local room = math.max(0, middle - B.scroll)
	local pageMiddle = middle + (if panel > 0 then panel + B.gap else 0)
	local pageRoom = math.max(0, pageMiddle - B.scroll)
	return {
		side = side,
		gap = B.gap,
		panel = panel,
		middle = middle,
		tile = { w = tile.w, h = tile.h },
		columns = fill(room, tile.w, B.tileGap),
		card = { w = card.w, h = card.h },
		cardColumns = fill(room, card.w, B.tileGap),
		pageMiddle = pageMiddle,
		heroColumns = if pageRoom >= 4 * B.heroCell then 4 else 2,
	}
end

-- Quest board -------------------------------------------------------------------------------------------------------
-- Owner 2026-12-15 (audit R01 powtarzalne, UI/Screens/QuestBoard): the tabs (Today / Week / Hunts), one status panel
-- (the set, the series, the time; two rows on a phone), then one scrolling body: the cards' grid (2 columns on PC and
-- a tablet, 1 on a phone) with the side column (the chest, today's route) beside it, or under the cards on a phone, and
-- the footer line (PC and tablet; a phone shows the marks on the Hunts tab only).
export type QuestBoard = {
	status: number, -- the status panel's height (under the tabs, 4 px gap)
	top: number, -- where the body starts
	footer: number, -- the footer's height (0 = none)
	columns: number,
	card: number, -- a card's height
	side: number, -- the side column's width beside the cards (0 = under them)
	list: List, -- the body (rows of cards)
}

WorldLayout.BOARD = table.freeze({
	status = 64,
	statusPhone = 84,
	footer = 30,
	side = 300,
	card = 156,
	cardPhone = 128,
	gap = 12,
})

function WorldLayout.questBoard(content: Size, device: Device): QuestBoard
	local B = WorldLayout.BOARD
	local phone = device == "phone"
	local status = if phone then B.statusPhone else B.status
	local top = TABS + 4 + status + B.gap
	local footer = if phone then 0 else B.footer
	local card = if phone then B.cardPhone else B.card
	return {
		status = status,
		top = top,
		footer = footer,
		columns = if phone then 1 else 2,
		card = card,
		side = if phone then 0 else B.side,
		list = { top = top, height = content.h - top - (if footer > 0 then footer + 6 else 0), row = card, gap = B.gap },
	}
end

-- Conversation (Q-dialogi, audit questy/R01 dialogi.md) -------------------------------------------------------------
-- The one "Rozmowa" window (UI/Screens/NpcDialog with the quest pane UI/Screens/QuestDialog): PC has two columns, the
-- NPC's bust (portrait, name, role) with "Inne sprawy" and the services under it at the left and the matter at the
-- right (the NPC's line in a bubble that holds the longest line, the goal and reward cards side by side, the
-- questions); a phone has one column under a low head row (a 56-px portrait beside the name). The buttons are the
-- window's pinned footer, so `content` is what is left above it (Logic/WindowFrame.body).
export type Conversation = {
	portrait: Size,
	side: number, -- the left column's width (0 = one column)
	head: number, -- a phone's head row (0 on PC: the name stands under the portrait)
	others: Rect?, -- PC: "Inne sprawy" and the services under the bust; a phone lists them at the end of the pane
	pane: Rect,
	bubble: number, -- the bubble's height: the longest line with its padding
	bubbleLines: number,
	cards: number, -- goal and reward cards in one row (2) or stacked (1)
	slot: number, -- the reward choice's slots
}

WorldLayout.BUBBLE_PAD = 12

-- The longest line a box must hold: TextCaps dialogPage characters in words of six letters, plus the quotes.
local function longestLine(): string
	local chars = TextCaps.SURFACES.dialogPage.chars
	local words: { string } = {}
	local left = chars
	while left > 7 do
		table.insert(words, "xxxxxx")
		left -= 7
	end
	table.insert(words, string.rep("x", left))
	return `“{table.concat(words, " ")}”`
end
WorldLayout.longestLine = longestLine

function WorldLayout.conversation(content: Size, device: Device): Conversation
	local phone = device == "phone"
	local portrait: Size
	if phone then
		portrait = { w = 56, h = 64 }
	elseif content.h >= 460 then
		portrait = { w = 200, h = 240 }
	else
		portrait = { w = 150, h = 180 }
	end
	local side = if phone then 0 else portrait.w
	local head = if phone then portrait.h + 8 else 0
	local left = if phone then 0 else side + 22
	local pane = { left = left, top = head, right = content.w, bottom = content.h }
	-- the bubble's text box: the pane less its scroll bar room and the bubble's padding on both sides
	local width = math.max(120, content.w - left - 14 - 2 * WorldLayout.BUBBLE_PAD)
	local lines = TextCaps.lines(longestLine(), WorldLayout.BODY, width)
	local others: Rect? = nil
	if not phone then
		-- under the bust: the portrait, the name (30) and the role (20)
		others = { left = 0, top = portrait.h + 30 + 20 + 12, right = side, bottom = content.h }
	end
	return {
		portrait = portrait,
		side = side,
		head = head,
		others = others,
		pane = pane,
		bubble = lines * (WorldLayout.BODY + 2) + 2 * WorldLayout.BUBBLE_PAD,
		bubbleLines = lines,
		cards = if content.w - left >= 520 then 2 else 1,
		slot = if phone then 52 else 64,
	}
end

-- NPC band (HUD R02) ------------------------------------------------------------------------------------------------
-- HUD R02 modal (P1, owner 2026-12-15: "rozmowa w dolnym pasie"): the talk as a band at the bottom of the screen, over
-- the action bar. HUD R02 merge: kept here (UI/NpcWindow.frame draws the band) but not wired: main's one "Rozmowa"
-- window with the quest pane (Q-dialogi, `conversation` above) is the talk until the owner picks how the two meet.
-- `npcBand` is the band's rectangle on the windows' layer and its chrome (the wood round the board, the medallion
-- standing out of the top-left corner, the name plaque, the ×); `npcDialog` lays out its board: the NPC's line, the
-- answers 1-4 (one column on PC, 2 x 2 on a phone) and the "Sprawy" column.

-- The band on PC (virtual px of the 1920 x 1080 base layer) and on touch (1280 x 720 base).
WorldLayout.NPC_BAND = table.freeze({
	pc = table.freeze({ w = 1100, h = 300, medal = 112, side = 330, inset = 18 }),
	tablet = table.freeze({ w = 1000, h = 280, medal = 96, side = 300, inset = 16 }),
	phone = table.freeze({ w = 980, h = 236, medal = 72, side = 210, inset = 12 }),
})
-- What the band keeps clear of under it: the action bar (Logic/HudZones.ACTION_BAR: bottom 28 + slot 56) and a gap;
-- a touch screen's band stands on the bottom edge (the arc and the stick hide under it while it shows).
WorldLayout.NPC_BAND_FLOOR = 28 + 56 + 12
WorldLayout.NPC_BAND_EDGE = 8
-- How far the medallion stands out of the band (left and up) and the plaque's height on the top edge.
WorldLayout.NPC_MEDAL_OUT = table.freeze({ x = 18, y = 0.55 })
WorldLayout.NPC_PLAQUE = 40
-- One answer row (PC; a phone's 2 x 2 cell is MinTouch tall), the gap between rows and the key badge.
WorldLayout.NPC_ANSWER = 40
WorldLayout.NPC_ANSWER_TOUCH = 44
WorldLayout.NPC_GAP = 6
WorldLayout.NPC_KEY = 26
-- The "Sprawy" column's caption line and its rows.
WorldLayout.NPC_SIDE_CAPTION = 22
WorldLayout.NPC_SIDE_ROW = 40

export type NpcBand = {
	rect: Rect, -- on the windows' layer
	inset: number, -- the wood round the board
	medal: number, -- the medallion's diameter
	medalAt: { x: number, y: number }, -- its top-left corner from the band's top-left (negative: outside)
	plaqueAt: { x: number, y: number }, -- the plaque's left end and its centre line, from the band's top-left
	content: Size, -- the board inside the wood (npcDialog's content)
}

function WorldLayout.npcBand(screen: Size, device: Device): NpcBand
	local spec = WorldLayout.NPC_BAND[device]
	local edge = WorldLayout.NPC_BAND_EDGE
	local w = math.max(320, math.min(spec.w, screen.w - 2 * edge))
	local h = spec.h
	local medal = spec.medal
	local bottom = if device == "pc" then screen.h - WorldLayout.NPC_BAND_FLOOR else screen.h - edge
	-- never over the screen's middle line (a phone's: 40% from the top), even on a short layer (lower, not taller)
	local top = math.max(screen.h * (if device == "phone" then 0.4 else 0.5) + edge, bottom - h)
	h = math.max(medal, bottom - top)
	local left = math.floor((screen.w - w) / 2)
	local out = WorldLayout.NPC_MEDAL_OUT
	local medalAt = { x = -math.min(out.x, left), y = -math.floor(medal * out.y) }
	return {
		rect = { left = left, top = top, right = left + w, bottom = top + h },
		inset = spec.inset,
		medal = medal,
		medalAt = medalAt,
		plaqueAt = { x = medalAt.x + medal + 8, y = 0 },
		content = { w = w - 2 * spec.inset, h = h - 2 * spec.inset },
	}
end

-- The board's layout. `portrait` is the medallion's room in the board's top-left corner (the part of the medallion
-- inside the band), `line` the NPC's line right of it, `choices` the answers under both, `side` the "Sprawy" column.
export type NpcDialog = {
	portrait: Size,
	line: Rect,
	lines: number,
	choicesTop: number,
	choices: List,
	columns: number, -- answers per row (2 x 2 on touch)
	lineText: number, -- the line's text size (Theme.TextSize.Body, a phone's Small)
	answerText: number, -- the answers' text size (Theme.TextSize.Body, touch Small: 2 lines in a cell)
	side: Rect,
	sideList: List,
}

function WorldLayout.npcDialog(content: Size, device: Device): NpcDialog
	local spec = WorldLayout.NPC_BAND[device]
	local phone = device == "phone"
	local gap = WorldLayout.NPC_GAP
	-- the medallion's part inside the board: right of its overhang, down to its lower edge
	local out = WorldLayout.NPC_MEDAL_OUT
	local inside = {
		w = math.max(0, spec.medal - out.x - spec.inset + 8),
		h = math.max(0, spec.medal - math.floor(spec.medal * out.y) - spec.inset),
	}
	local sideW = math.min(spec.side, math.floor(content.w * 0.4))
	local mainW = math.max(160, content.w - sideW - 16)
	local lineLeft = inside.w + 10
	-- a band not measured yet (0 wide) gets a narrow box for one frame, never a negative one
	local width = math.max(120, mainW - lineLeft)
	local lineText = if phone then WorldLayout.SMALL else WorldLayout.BODY
	local lines = TextCaps.lines(longestLine(), lineText, width)
	local height = lines * (lineText + 2)
	local lineTop = 2
	local choicesTop = math.max(inside.h, lineTop + height) + (if phone then 6 else 10)
	local row = if device == "pc" then WorldLayout.NPC_ANSWER else WorldLayout.NPC_ANSWER_TOUCH
	local captionH = WorldLayout.NPC_SIDE_CAPTION
	local sideLeft = content.w - sideW
	return {
		portrait = inside,
		line = { left = lineLeft, top = lineTop, right = lineLeft + width, bottom = lineTop + height },
		lines = lines,
		choicesTop = choicesTop,
		choices = { top = choicesTop, height = math.max(0, content.h - choicesTop), row = row, gap = gap },
		columns = if device == "pc" then 1 else 2,
		lineText = lineText,
		answerText = if device == "pc" then WorldLayout.BODY else WorldLayout.SMALL,
		side = { left = sideLeft, top = 0, right = content.w, bottom = content.h },
		sideList = {
			top = captionH + 4,
			height = math.max(0, content.h - captionH - 4),
			row = if device == "pc" then WorldLayout.NPC_SIDE_ROW else WorldLayout.NPC_ANSWER_TOUCH,
			gap = gap,
		},
	}
end

-- The width of the answers' column (the board less the "Sprawy" column and the gap between them).
function WorldLayout.npcMain(d: NpcDialog): number
	return d.side.left - 16
end

-- Party ---------------------------------------------------------------------------------------------------------------
-- The tabs (members, the party finder; a plain WindowFrame.tabStrip), the invite row, the members, the bonus as one line
-- with the rest behind its (i) and the chat and leave buttons. A phone puts the invite, chat and leave into one row on
-- top; its member rows are ROW (the avatar 40, the name, the two bars), PC's ROW_TALL.
export type Party = {
	tabs: number,
	invite: number,
	footer: number,
	bonus: number,
	row: number,
	avatar: number,
	list: List,
}

function WorldLayout.party(content: Size, device: Device): Party
	local phone = device == "phone"
	local tabs = TABS + (if phone then 4 else 8)
	local invite = if phone then 44 + 6 else 44 + 8
	local bonus = 22 + 4
	local footer = if phone then 0 else 46 + 4
	local members = content.h - tabs
	local row = if phone then WorldLayout.ROW else WorldLayout.ROW_TALL
	return {
		tabs = tabs,
		invite = invite,
		footer = footer,
		bonus = bonus,
		row = row,
		avatar = if phone then 40 else 48,
		list = {
			top = tabs + invite,
			height = members - invite - bonus - footer,
			row = row,
			gap = if phone then 4 else 6,
		},
	}
end

-- Friends -------------------------------------------------------------------------------------------------------------
-- The tabs (friends, ignored; a plain WindowFrame.tabStrip) with, on a phone, the online count beside them; the header
-- (the online count and the two switches; a phone: only the switches); the rows: name and state on one line, the
-- reason under it, the buttons at the right (Join and "⋯" on touch; Join, Whisper and "⋯" on PC). A row stays 56, not
-- UI package C's ROW_TALL 64: three 64-px rows do not fit a phone's list under the tabs and the switches.
export type Friends = {
	tabs: number,
	header: number,
	status: number,
	row: number,
	list: List,
}

function WorldLayout.friends(content: Size, device: Device): Friends
	local phone = device == "phone"
	local tabs = TABS + 6
	local status = if phone then 0 else 22 + 4
	local header = status + 44 + 6
	local top = tabs + header
	return {
		tabs = tabs,
		header = header,
		status = status,
		row = 56,
		list = { top = top, height = content.h - top, row = 56, gap = if phone then 4 else 6 },
	}
end

-- Party finder's form cells (a UIGridLayout of 290-px cells): the "wanted classes" row keeps its label and a button
-- per class inside one cell, the steppers keep their text between the − and + buttons.
WorldLayout.FINDER = table.freeze({ cell = 290, button = 44, gap = 6, minLabel = 60 })

function WorldLayout.finderClassLabel(classes: number): number
	local F = WorldLayout.FINDER
	return F.cell - classes * (F.button + F.gap)
end

function WorldLayout.finderStepperText(): number
	local F = WorldLayout.FINDER
	return F.cell - 2 * (F.button + 4)
end

-- Area picker --------------------------------------------------------------------------------------------------------
-- "Dokąd?" (a portal's or a city gate's region map): the header line (the map and the player's level), the portal's
-- warning when there is one, then the areas; "Ruszaj" is the window's pinned footer, so `body` is the content above it
-- (Logic/WindowFrame.body). Review 2026-11-11 (a phone under a warning showed 1.7 rows of 88, PC 4): the portal's two
-- dangers make one line there as in its modal (portal.warnBoth).
-- Owner 2026-12-09 ("żeby była sama nazwa, a to w opcji rozwijanej, wtedy będzie czytelniej, np. po kliknięciu"): an
-- area is a row of its name (Components/FoldRow); a click folds out its levels, its monsters and its hunting ground
-- (EXP, items, gold), a line each when they fit the width. The list shows the open area and the names of the others
-- under it: `open` is what the open area adds to its row with `openLines` lines (tests/worldlayout.spec measures the
-- longest area's lines at each screen's width).
export type AreaPicker = { list: List, open: number, compact: boolean }

WorldLayout.AREA_PICKER = table.freeze({
	header = 24, -- the header line
	gap = 8, -- the column's gap under the header line and under the warning
	line = WorldLayout.SMALL + 3, -- a line of Theme.TextSize.Small (the warning's, the open area's)
	pad = 4, -- the list's top and left padding: room for the selected row's frame (Theme.Stroke.Room)
	row = 48, -- an area's name (Theme.Size.RowHeight)
	compactRow = 44, -- a phone's (Theme.Size.MinTouch)
	openLines = 3, -- the open area's lines when none wraps: the levels, the monsters, the hunting ground
	openGap = 4, -- between those lines (Components/FoldRow.GAP)
	openBottom = 10, -- under the last one (Components/FoldRow.BOTTOM)
	rowGap = 6,
})

-- `warningLines`: the lines of the portal's warning at the body's width (0 without one).
function WorldLayout.areaPicker(body: Size, device: Device, warningLines: number, openLines: number?): AreaPicker
	local A = WorldLayout.AREA_PICKER
	local compact = device == "phone"
	local warning = if warningLines > 0 then warningLines * A.line + A.gap else 0
	local top = A.header + A.gap + warning + A.pad
	local lines = openLines or A.openLines
	return {
		list = {
			top = top,
			height = math.max(0, body.h - top),
			row = if compact then A.compactRow else A.row,
			gap = A.rowGap,
		},
		open = lines * A.line + (lines - 1) * A.openGap + A.openBottom,
		compact = compact,
	}
end

-- Character select ------------------------------------------------------------------------------------------------
-- The whole layer: the title and subtitle under Roblox's top bar, the slot cards, the test-mode line. A card keeps its
-- buttons in a footer pinned to its bottom, as a window's (UI package C: one WindowFrame.FOOTER row under a rule in the
-- FOOTER_GAP): "Usuń" (CHAR_CARD.delete wide) and "Graj" (the rest) side by side, or "Utwórz postać" / "Odblokuj"
-- alone; what is above them (emblem, name, class, map) shrinks on a short screen.
-- The creator (Screens/CharacterSelect/Creator) fills the same body: the classes and the look scroll, and a footer
-- pinned under a rule keeps the name field, "Wróć" and "Utwórz" in one centred row on the screen, with the field's
-- name and its status (checking, available, the error) on a line over the row (review 2026-11-11: the name and
-- "Utwórz" waited at the end of one long list, 4-5 swipes down on a phone, 300 px under the fold on PC).
-- start-R02 kreator (audit P1/P3): the creator on one screen, nothing of the page scrolls. PC and tablet: the classes
-- on the left, the large preview in the middle (its "how it plays" strip under it), the look panel on the right, the
-- footer row (name, roll, back, "Create and play") under all three. Phone (landscape): the creator takes the header's
-- room too (its language switch hides), the preview pinned on the left at full height, on the right the class icons (with "Back") over the look
-- panel and the footer row under the panel. Rects are from the creator's own frame (`left`, `top` in the layer).
export type Creator = {
	phone: boolean,
	left: number, -- the creator's frame in the layer
	top: number,
	width: number,
	height: number,
	classes: Rect, -- PC: the column of class cards; phone: the row of class icons
	preview: Rect, -- the 3D scene (PC: without its strip)
	info: number, -- PC: the "how it plays" strip under the preview (0 on a phone: it lives behind the (i))
	panel: Rect, -- the look picker (scrolls inside)
	footer: Rect, -- the status line and the row
	statusTop: number, -- the status line, from the footer's top
	status: number,
	rowTop: number, -- the row, from the footer's top
	row: number,
	input: number, -- the row's widths: the name field, the roll button, "Wróć" (0 on a phone), "Utwórz i graj"
	dice: number,
	back: number,
	submit: number,
	gap: number,
	classBack: number, -- phone: "Wróć" at the right end of the class icons' row (0 on PC)
	headingTop: number, -- PC: the heading row in the layer ("Nowy bohater", the language switch); 0 high on a phone
	heading: number,
}

export type CharacterSelect = {
	header: number,
	titleTop: number,
	title: number,
	subtitleTop: number,
	subtitle: number,
	footer: number,
	body: Rect,
	cardWidth: number,
	cardHeight: number,
	padding: number,
	emblem: number,
	info: number,
	actions: number,
	play: Rect,
	delete: Rect,
	creator: Creator,
}

-- `room`: the top padding of the card's info part, so the emblem's ring is not cut by its clipping (owner 2026-12-09).
WorldLayout.CHAR_CARD = table.freeze({ width = 300, maxHeight = 440, delete = 100, gap = 8, room = 4 })
-- The creator (start-R02 kreator): the footer row's buttons, the columns and the gaps; its rows are Theme.Size.MinTouch
-- (44) high on a phone and Theme.Size.ButtonHeight (52, the name field's InputHeight too) elsewhere.
WorldLayout.CREATOR = table.freeze({
	maxWidth = 1500,
	heading = 44, -- PC: the heading row over the creator
	margin = 12,
	marginPhone = 8,
	gap = 10,
	gapPhone = 6,
	row = 52,
	rowPhone = 44,
	classes = 250, -- PC: the class cards' column
	panel = 430, -- PC: the look panel
	panelMin = 340,
	previewMin = 380, -- PC: the preview's least width (the panel gives way first, down to panelMin)
	info = 118, -- PC: the strip under the preview (a line, three bars)
	dice = 52,
	back = 120,
	submit = 210,
	submitPhone = 190,
	classIcon = 44, -- phone: a class icon
	classBack = 96, -- phone: "Wróć" in the icons' row
	previewPhone = 0.62, -- phone: the preview's width from its height
	previewPhoneMax = 0.4, -- of the creator's width
})

function WorldLayout.characterSelect(layer: Size, compact: boolean, topBar: number): CharacterSelect
	local C = WorldLayout.CHAR_CARD
	local titleTop = if compact then topBar + 4 else math.max(24, topBar + 8)
	local title = if compact then 40 else 72
	local subtitleTop = titleTop + title + 4
	local subtitle = if compact then 24 else 30
	local header = subtitleTop + subtitle + (if compact then 6 else 20)
	local footer = if compact then 30 else 56
	local body = { left = 0, top = header, right = layer.w, bottom = layer.h - footer }
	local cardHeight = math.min(C.maxHeight, body.bottom - body.top - 8)
	local padding = if compact then 12 else 22
	local actions = WindowFrame.FOOTER
	local info = cardHeight - 2 * padding - actions - WindowFrame.FOOTER_GAP
	local cardTop = body.top + ((body.bottom - body.top) - cardHeight) / 2
	local cardBottom = cardTop + cardHeight - padding
	local width = if compact then 260 else C.width
	local left = (layer.w - width) / 2 + padding
	local right = left + width - 2 * padding
	local K = WorldLayout.CREATOR
	local creator: Creator
	if compact then
		-- the phone: the creator takes the header's room (the screen's title and subtitle hide while it is open)
		local margin, gap, row = K.marginPhone, K.gapPhone, K.rowPhone
		local top = topBar + 4
		local cw = math.max(0, layer.w - 2 * margin)
		local height = math.max(0, layer.h - 4 - top)
		local status = 18
		local footerH = status + 2 + row + 4
		local previewW = math.floor(math.min(height * K.previewPhone, cw * K.previewPhoneMax))
		local rightLeft = previewW + gap
		local rightW = math.max(0, cw - rightLeft)
		creator = {
			phone = true,
			left = margin,
			top = top,
			width = cw,
			height = height,
			classes = { left = rightLeft, top = 0, right = cw, bottom = K.classIcon },
			preview = { left = 0, top = 0, right = previewW, bottom = height },
			info = 0,
			panel = {
				left = rightLeft,
				top = K.classIcon + gap,
				right = cw,
				bottom = math.max(K.classIcon + gap, height - footerH - gap),
			},
			footer = { left = rightLeft, top = height - footerH, right = cw, bottom = height },
			statusTop = 0,
			status = status,
			rowTop = status + 2,
			row = row,
			input = math.max(0, rightW - K.rowPhone - K.submitPhone - 2 * gap),
			dice = K.rowPhone,
			back = 0,
			submit = K.submitPhone,
			gap = gap,
			classBack = K.classBack,
			headingTop = top,
			heading = 0,
		}
	else
		-- the screen's title and subtitle hide while the creator is open: its own heading row ("Nowy bohater" on the
		-- left, the language switch on the right) stands over it
		local margin, gap, row = K.margin, K.gap, K.row
		local top = math.max(12, topBar + 8) + K.heading + gap
		local cw = math.max(0, math.min(layer.w - 2 * margin, K.maxWidth))
		local height = math.max(0, layer.h - margin - top)
		local status = 20
		local footerH = 8 + status + 4 + row + 8
		local stage = math.max(0, height - footerH)
		local panelW = math.clamp(cw - K.classes - 2 * gap - K.previewMin, K.panelMin, K.panel)
		local previewLeft = K.classes + gap
		local previewRight = cw - panelW - gap
		creator = {
			phone = false,
			left = (layer.w - cw) / 2,
			top = top,
			width = cw,
			height = height,
			classes = { left = 0, top = 0, right = K.classes, bottom = stage },
			preview = { left = previewLeft, top = 0, right = previewRight, bottom = math.max(0, stage - K.info - gap) },
			info = K.info,
			panel = { left = previewRight + gap, top = 0, right = cw, bottom = stage },
			footer = { left = 0, top = stage, right = cw, bottom = height },
			statusTop = 8,
			status = status,
			rowTop = 8 + status + 4,
			row = row,
			input = math.max(0, cw - K.dice - K.back - K.submit - 3 * gap),
			dice = K.dice,
			back = K.back,
			submit = K.submit,
			gap = gap,
			classBack = 0,
			headingTop = top - gap - K.heading,
			heading = K.heading,
		}
	end
	return {
		header = header,
		titleTop = titleTop,
		title = title,
		subtitleTop = subtitleTop,
		subtitle = subtitle,
		footer = footer,
		body = body,
		cardWidth = width,
		cardHeight = cardHeight,
		padding = padding,
		-- the emblem fits the info part with the name (32 / 40), class (24 / 26) and map (20 / 22) under it
		emblem = if compact then math.clamp(info - (C.room + 32 + 24 + 20 + 3 * 4), 0, 56) else 84,
		info = info,
		actions = actions,
		-- the footer row: "Usuń" at its left, "Graj" in the rest, C.gap apart
		play = { left = left + C.delete + C.gap, top = cardBottom - actions, right = right, bottom = cardBottom },
		delete = { left = left, top = cardBottom - actions, right = left + C.delete, bottom = cardBottom },
		creator = creator,
	}
end

-- Emote wheel ------------------------------------------------------------------------------------------------------
-- The buttons on a circle round the centre of the layer under Roblox's top bar. A tall screen: the title above and
-- the page arrows under the circle (today's wheel, radius 150); a short one: the radius from the free height and the
-- arrows at the circle's sides, no title, so nothing reaches the top bar or the screen's bottom. The circle is at
-- least `radiusX` wide (an ellipse when the height is short): 8 buttons 112 px wide never overlap (today's circle of
-- 150 overlapped its neighbours by 6 px).
export type EmoteWheel = {
	centerY: number, -- the circle's centre, from the layer's centre (positive = down)
	radius: number, -- vertical
	radiusX: number, -- horizontal
	button: Size,
	title: boolean,
	titleY: number,
	arrowX: number,
	arrowY: number,
	page: number, -- emotes on one page (2026-12-12: 10 when they fit round the circle, else 8)
}

WorldLayout.EMOTE = table.freeze({
	radius = 166,
	minRadius = 104,
	radiusX = 176,
	-- owner 2026-12-12 (a nicer wheel): round glyph buttons, the name of the emote under the pointer in the centre disc
	button = { w = 74, h = 74 },
	close = 116, -- the centre disc (name of the emote under the pointer; a click closes)
	arrow = 56,
	margin = 8,
	page = 10, -- emotes on one page when they fit round the circle (else `fallbackPage`)
	fallbackPage = 8,
	gap = 6, -- px at least between two neighbouring buttons
})

-- The wheel's button centres for `count` buttons round an ellipse of radii (rx, ry), from the circle's centre.
local function emoteSpots(count: number, rx: number, ry: number): { { x: number, y: number } }
	local out = {}
	for i = 1, count do
		local angle = math.rad(-90 + (i - 1) * 360 / math.max(count, 1))
		table.insert(out, { x = math.cos(angle) * rx, y = math.sin(angle) * ry })
	end
	return out
end

-- Whether `count` buttons round the ellipse keep the gap to their neighbours.
local function emoteFits(count: number, rx: number, ry: number): boolean
	local E = WorldLayout.EMOTE
	local spots = emoteSpots(count, rx, ry)
	for i = 1, count do
		local a, b = spots[i], spots[i % count + 1]
		if count > 1 and math.abs(a.x - b.x) < E.button.w + E.gap and math.abs(a.y - b.y) < E.button.h + E.gap then
			return false
		end
	end
	return true
end

function WorldLayout.emoteWheel(layer: Size, topBar: number): EmoteWheel
	local E = WorldLayout.EMOTE
	local free = layer.h - topBar - 2 * E.margin
	local centerY = topBar / 2
	-- a tall screen: the title over the circle, the arrows under it
	local tall = 2 * (E.radius + E.button.h + 10 + 18)
	local out: EmoteWheel
	if free >= tall then
		out = {
			centerY = centerY,
			radius = E.radius,
			radiusX = math.max(E.radius, E.radiusX),
			button = E.button,
			title = true,
			titleY = -(E.radius + E.button.h + 10),
			arrowX = 70,
			arrowY = E.radius + E.button.h,
			page = E.page,
		}
	else
		local radius = math.clamp((free - E.button.h) / 2, E.minRadius, E.radius)
		local radiusX = math.max(radius, E.radiusX)
		out = {
			centerY = centerY,
			radius = radius,
			radiusX = radiusX,
			button = E.button,
			title = false,
			titleY = 0,
			arrowX = radiusX + E.button.w / 2 + E.arrow / 2 + 12,
			arrowY = 0,
			page = E.page,
		}
	end
	if not emoteFits(out.page, out.radiusX, out.radius) then
		out.page = E.fallbackPage
	end
	return out
end

-- The rectangles of the wheel's buttons (count of a page), arrows, the centre disc and the title in the layer.
function WorldLayout.emoteRects(layer: Size, wheel: EmoteWheel, count: number): { Rect }
	local cx, cy = layer.w / 2, layer.h / 2 + wheel.centerY
	local out: { Rect } = {}
	local function box(x: number, y: number, w: number, h: number)
		table.insert(out, { left = x - w / 2, top = y - h / 2, right = x + w / 2, bottom = y + h / 2 })
	end
	for _, spot in emoteSpots(count, wheel.radiusX, wheel.radius) do
		box(cx + spot.x, cy + spot.y, wheel.button.w, wheel.button.h)
	end
	local arrow = WorldLayout.EMOTE.arrow
	box(cx, cy, WorldLayout.EMOTE.close, WorldLayout.EMOTE.close)
	box(cx - wheel.arrowX, cy + wheel.arrowY, arrow, arrow)
	box(cx + wheel.arrowX, cy + wheel.arrowY, arrow, arrow)
	if wheel.title then
		box(cx, cy + wheel.titleY, 300, 36)
	end
	return out
end

-- The centre of button `i` of `count` on the wheel, from the circle's centre (px).
function WorldLayout.emoteSpot(wheel: EmoteWheel, i: number, count: number): (number, number)
	local spot = emoteSpots(count, wheel.radiusX, wheel.radius)[i]
	return spot.x, spot.y
end

-- Fishing --------------------------------------------------------------------------------------------------------------
-- The minigame's panel in the windows' layer: PC and tablet 680 x 190, 230 px over the bottom (the action bar and the
-- cast bar stay free), never under Roblox's top bar; a phone: between the HUD's left column and its right one
-- (Logic/PhoneHud), under the top bar, over the bottom buttons, 170 tall (the title and "Anuluj" in one row, the bar,
-- the touch hint in two lines under it). The target frame's band in the middle is
-- free while fishing (nothing is targeted), so the panel may stand there.
export type Fishing = { panel: Rect, bar: number, compact: boolean }

WorldLayout.FISHING = table.freeze({ width = 680, height = 190, bottom = 230, compactHeight = 170, margin = 8 })
-- PhoneHud's places of the middle band (the target frame and what hangs under it). Package A's phone grid (owner
-- 2026-11-10, "things covering each other"): the player menu is the target's "⋯" (`targetActions`, was the Actions
-- row), and the weapon pool's name shares the cast line (`castBar`, was `pool`).
WorldLayout.FISHING_FREE = table.freeze({ target = true, targetActions = true, targetEffects = true, castBar = true })
-- PhoneHud's places under the middle band: package A's guide bar stands in the M zone under the cast line (`navBar`,
-- it was in the right column) where the zone is tall enough (PhoneHud.guideInM) and may show while fishing, so there
-- the panel ends over it (166 of its 170 px; the touch hint ends at 160) instead of covering the guide's top.
WorldLayout.FISHING_UNDER = table.freeze({ navBar = true })

-- PhoneHud's places as rectangles in a layer `layer` whose HUD starts `topBar` down (the stack to the bottom gap).
-- Review 2026-11-11: the device's own places (PhoneHud.places of its HUD), not the reference phone's: the minimap,
-- the M zone and whether the guide bar stands in it follow the real size.
function WorldLayout.phonePlaces(layer: Size, topBar: number): { [string]: Rect }
	local out: { [string]: Rect } = {}
	local hudH = layer.h - topBar
	for name, place in PhoneHud.places(layer.w, hudH) do
		local r = PhoneHud.rect(place, layer.w, hudH)
		out[name] = { left = r.left, top = r.top + topBar, right = r.right, bottom = r.bottom + topBar }
	end
	return out
end

function WorldLayout.fishing(layer: Size, topBar: number, compact: boolean): Fishing
	local F = WorldLayout.FISHING
	if not compact then
		local width = math.min(F.width, layer.w - 2 * F.margin)
		local bottom = layer.h - F.bottom
		local top = math.max(topBar + F.margin, bottom - F.height)
		local left = (layer.w - width) / 2
		return {
			panel = { left = left, top = top, right = left + width, bottom = top + F.height },
			bar = width - 40,
			compact = false,
		}
	end
	local places = WorldLayout.phonePlaces(layer, topBar)
	local left, right = 0, layer.w
	local top = topBar + F.margin
	local bottom = top + F.compactHeight
	for name, r in places do
		if WorldLayout.FISHING_UNDER[name] then
			bottom = math.min(bottom, r.top)
			continue
		end
		if WorldLayout.FISHING_FREE[name] or r.top >= layer.h / 2 then
			continue
		end
		-- the upper left and right columns: whatever starts in the left or the right half
		if (r.left + r.right) / 2 < layer.w / 2 then
			left = math.max(left, r.right)
		else
			right = math.min(right, r.left)
		end
	end
	-- walka-G: the wider skill arc of a short phone reaches up into the panel's band: a bottom place that meets the band
	-- ends the panel on its left
	for name, r in places do
		if
			not WorldLayout.FISHING_FREE[name]
			and not WorldLayout.FISHING_UNDER[name]
			and r.top >= layer.h / 2
			and r.top < bottom
			and r.left < right
			and r.right > left
		then
			right = math.min(right, r.left)
		end
	end
	left += F.margin
	right -= F.margin
	local width = math.min(F.width, right - left)
	local x = left + ((right - left) - width) / 2
	return {
		panel = { left = x, top = top, right = x + width, bottom = bottom },
		bar = width - 24,
		compact = true,
	}
end

-- Story cutscene -------------------------------------------------------------------------------------------------------
-- The cinema bars of UI/Screens/Cutscene (on the Modals layer): 12% of the layer's height on PC with the line at
-- Large 24; on touch 9%, but at least two lines of the line's Small 17 with Padding.Medium over and under them and the
-- label's inset (review 2026-11-11: a phone's 39-px bar held two lines of Body 20 in a 31-px label, edge to edge).
-- The line's label is the bar less `inset` high and the layer less `cut` wide (clear of "Dalej ›"), at most 1100.
export type Cutscene = { bar: number, line: Size, text: number }

WorldLayout.CUTSCENE = table.freeze({
	pc = 0.12,
	touch = 0.09,
	minTouch = 2 * 17 + 2 * 14 + 8,
	inset = 8,
	cut = 320,
	cutTouch = 220,
	maxLine = 1100,
	text = 24,
	textTouch = 17,
})

function WorldLayout.cutscene(layer: Size, touch: boolean): Cutscene
	local C = WorldLayout.CUTSCENE
	local bar = if touch then math.max(layer.h * C.touch, C.minTouch) else layer.h * C.pc
	local width = math.min(C.maxLine, layer.w - (if touch then C.cutTouch else C.cut))
	return { bar = bar, line = { w = width, h = bar - C.inset }, text = if touch then C.textTouch else C.text }
end

return WorldLayout
