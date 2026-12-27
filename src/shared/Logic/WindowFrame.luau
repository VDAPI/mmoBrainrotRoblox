--!strict
-- Owner 2026-11-10 ("too much text, things covering each other, too detailed descriptions, nothing folds"): where a
-- window, its title bar, its ×, its content and its footer stand, as pure rectangles, so a spec can prove that every
-- registered window fits every screen and that its title bar stays clear of Roblox's top bar. The defaults are today's
-- Components/Window: centred on the full-screen virtual canvas (UI/Scale) at an offset from the centre, full screen on
-- a touch screen, a 52-px title bar with a 44-px × 6 px from its right end, the content Theme.Padding.Large inside.
-- New for the UI plan: a phone's window starts under Roblox's top bar and has a 44-px title bar with tighter padding
-- (`compact`), and a dragged PC window keeps its title bar under the top bar (`clampDrag`). Components/Window,
-- Components/Modal and WindowManager read it (UI package C); tests/uiframe.spec proves the rules on it. All numbers are
-- virtual pixels of the windows' layer, which covers the whole screen (the top bar included), from its top-left corner.

local TextCaps = require("./TextCaps")
local Pace = require("../Util/Pace")

local WindowFrame = {}

export type Size = { w: number, h: number }
export type Point = { x: number, y: number }
export type Rect = { left: number, top: number, right: number, bottom: number }
-- `content` is the padded body under the title bar; `footer` is the strip at its bottom where a window with actions
-- puts its buttons (its other content then stands above the footer).
export type Frame = { window: Rect, header: Rect, close: Rect, content: Rect, footer: Rect }

-- Theme's numbers (client code; tests/uiframe.spec reads Theme.luau to keep them equal).
WindowFrame.HEADER = 52 -- Theme.Size.WindowHeader
WindowFrame.HEADER_COMPACT = 44 -- Theme.Size.WindowHeaderCompact: a phone's title bar
WindowFrame.PADDING = 22 -- Theme.Padding.Large
WindowFrame.PADDING_COMPACT = 14 -- Theme.Padding.Medium: a phone keeps 280 px of content under a 58-px top bar
WindowFrame.CLOSE = 44 -- Theme.Size.MinTouch: the ×
-- UI package C: a phone's × is 52 wide and as tall as its 44-px title bar, an easier target for a thumb.
WindowFrame.CLOSE_WIDE = 52
WindowFrame.CLOSE_INSET = 6 -- Components/Window: the × from the title bar's right end
WindowFrame.FOOTER = 52 -- Theme.Size.ButtonHeight
-- UI package C: a window's pinned footer (Components/Window's Footer) stands this far under the rest of its content.
WindowFrame.FOOTER_GAP = 8 -- Theme.Padding.Small
-- How far the footer's buttons reach into the content's bottom padding (PC, phone). UI review 2 (2026-12-27): the frame
-- picture has a plank WOOD thick under the footer's tray; the buttons stand in the tray, clear of that plank (12 and 6
-- put them on it).
WindowFrame.FOOTER_DROP = 0
WindowFrame.FOOTER_DROP_COMPACT = 2
-- The planks of the frame picture round the title band and the footer's tray (Wood.ART.frame drawn 26 / 13 wide).
WindowFrame.WOOD = 16
WindowFrame.WOOD_COMPACT = 8
WindowFrame.MODAL_W = 520 -- Components/Modal, Theme.Size.ModalWidth
-- Components/Window: a dragged window keeps this much of its width on the screen.
WindowFrame.KEEP = 80
-- The title bar stays this far under Roblox's top bar (the UI plan's layout rule L7).
WindowFrame.TOP_GAP = 8
-- WindowManager: a service and its companion backpack stand this far apart.
WindowFrame.PAIR_GAP = 12
-- The minimap's column at the screen's right edge (Logic/HudZones.MINIMAP_W and a gap), kept free by a pair of windows
-- where the screen is wide enough; the pair's left edge stays KEEP_LEFT from the screen's.
WindowFrame.MAP_ROOM = 272
WindowFrame.KEEP_LEFT = 12

-- Owner 2026-12-07 ("NPC windows jump and keep changing size when the windows change; they may be fairly large, and
-- scroll when there is no room"): every window of an NPC (WindowRules.NPC: the dialogue, quests, shops, forge,
-- alchemist, vault, stables, arena, ...) has this one size, the largest NPC window's (the auction's). Its content
-- scrolls inside it. On a touch screen every window covers the screen anyway. Where it stands on PC: `npcPlace`.
-- HUD R02 (okno, audit P5; owner 2026-12-15 "smaller than the mock-ups, a free screen first"): about 25 sizes became
-- three, about 90% of the mock-up's 520 x 460 / 860 x 640 / 1080 x 700 (L keeps 1010 so the statistics book keeps
-- two card columns beside its panel, and 656 so a full party of 5 shows, as high as BACKPACK beside it; L stays under a third of a 1080p screen). A
-- window's content scrolls inside its class; the frame never grows for it. S: a choice, a short list (the loot and
-- fight logs, a profile, a dungeon); M: the journal, the settings, the friends, the shops of the menu; L: every NPC
-- window, the skills, the map, the area picker, the achievements, the rankings, the party, the wardrobe. Controllers register `size = WindowManager.Size("M")`; tests/uiframe.spec holds every
-- registered window to a class but the fixed ones below (FIXED).
export type SizeClass = string -- "S" | "M" | "L"
WindowFrame.SIZES = table.freeze({
	S = table.freeze({ w = 470, h = 420 }),
	M = table.freeze({ w = 780, h = 600 }),
	L = table.freeze({ w = 1010, h = 656 }),
}) :: { [SizeClass]: Size }
-- The companion backpack beside a service (WindowRules.INVENTORY): narrower than M, so the pair fits a 1024-px PC
-- (1707 virtual px) with an L service; WindowFrame.pair aligns its bottom with the service's (the mock-up's pair). Its
-- grid keeps seven 64-px columns. HUD R02 merge: 660 high (audit 2026-12-15, main: a whole page of 42 slots with the
-- hint line on PC, Logic/GearLayout.backpack); UI review 2: 656, as high as L, so a pair ends on one line.
WindowFrame.BACKPACK = table.freeze({ w = 560, h = 656 })
-- The trade: as wide as M, as high as the backpack beside it (UI review 2).
WindowFrame.TRADE = table.freeze({ w = 780, h = 656 })
-- A dungeon's gate (UI review 2): S with room for the banner, the odds and a party of five without a scroll.
WindowFrame.DUNGEON = table.freeze({ w = 520, h = 520 })
-- Windows outside the classes: the character window's three columns need 1240 (Logic/CharacterSections.LAYOUT:
-- 260 + 500 + the statistics' 380 and two gutters), the companion backpack (BACKPACK) and the admin overlay.
-- The pet's window stays smaller than S (owner 2026-12-15: "it never hides much of the world", PetController).
-- The wardrobe (mock-up R03, owner 100): a window to look through, not to fight beside; the figure on its dais and two
-- rows of four tiles need WARDROBE, and on a small PC screen it grows by `zoom`.
WindowFrame.WARDROBE = table.freeze({ w = 1240, h = 720 })
WindowFrame.FIXED = table.freeze({
	character = true,
	inventory = true,
	dev = true,
	pet = true,
	wardrobe = true,
	trade = true, -- TRADE
	dungeon = true, -- DUNGEON
	look = true, -- as large as the wardrobe (Logic/LookLayout.GAME)
}) :: { [string]: boolean }

-- The extra scale of a WARDROBE-sized window on PC, over the UI scale `k` of a `w` x `h` screen (real pixels): at the
-- plain scale it would be 827 x 480 on a 1280 x 720 screen. It takes up to ZOOM_H of the screen's height and ZOOM_W of
-- its width, never grows past its own size (1 virtual pixel = 1 real) and never gets smaller than the UI scale.
WindowFrame.ZOOM_H = 0.85
WindowFrame.ZOOM_W = 0.92

function WindowFrame.zoom(w: number, h: number, k: number, window: Size?): number
	local size: Size = window or WindowFrame.WARDROBE
	local fit = math.min(1, WindowFrame.ZOOM_H * h / size.h, WindowFrame.ZOOM_W * w / size.w)
	return math.clamp(fit, k, math.max(1, k)) / k
end

-- The size of a class ("S", "M", "L"); an unknown class is an error (a typo in a registration).
function WindowFrame.size(class: SizeClass): Size
	return assert(WindowFrame.SIZES[class], `WindowFrame: no window size class '{class}'`)
end

WindowFrame.NPC = WindowFrame.SIZES.L

local function box(left: number, top: number, w: number, h: number): Rect
	return { left = left, top = top, right = left + w, bottom = top + h }
end

-- The rectangles of a window of `size` on a `screen` (the windows' layer): on PC centred at `offset` from the centre;
-- on a touch screen the whole layer from the bottom of Roblox's top bar (`topBar` virtual pixels tall, default 0: the
-- whole layer, as today). `compact` (a phone): the shorter title bar and padding. A modal (Components/Modal) is a
-- centred window MODAL_W wide on every device: rect(screen, { w = MODAL_W, h = height }, nil, false).window.
function WindowFrame.rect(
	screen: Size,
	size: Size,
	offset: Point?,
	touch: boolean,
	topBar: number?,
	compact: boolean?
): Frame
	local window: Rect
	if touch then
		local top = topBar or 0
		window = { left = 0, top = top, right = screen.w, bottom = screen.h }
	else
		local o = offset or { x = 0, y = 0 }
		window = box(screen.w / 2 + o.x - size.w / 2, screen.h / 2 + o.y - size.h / 2, size.w, size.h)
	end
	local headerH = if compact then WindowFrame.HEADER_COMPACT else WindowFrame.HEADER
	local pad = if compact then WindowFrame.PADDING_COMPACT else WindowFrame.PADDING
	local header = { left = window.left, top = window.top, right = window.right, bottom = window.top + headerH }
	local closeW = if compact then WindowFrame.CLOSE_WIDE else WindowFrame.CLOSE
	local close = box(
		header.right - WindowFrame.CLOSE_INSET - closeW,
		header.top + (headerH - WindowFrame.CLOSE) / 2,
		closeW,
		WindowFrame.CLOSE
	)
	local content = {
		left = window.left + pad,
		top = header.bottom + pad,
		right = window.right - pad,
		bottom = window.bottom - pad,
	}
	local drop = if compact then WindowFrame.FOOTER_DROP_COMPACT else WindowFrame.FOOTER_DROP
	local footer = {
		left = content.left,
		top = content.bottom - WindowFrame.FOOTER + drop,
		right = content.right,
		bottom = content.bottom + drop,
	}
	return { window = window, header = header, close = close, content = content, footer = footer }
end

-- The offset of a PC window of `size` dragged to `offset`: at least KEEP of its width and its whole title bar stay on
-- the `screen`, and the title bar never goes higher than TOP_GAP under Roblox's top bar (`topBar` virtual pixels;
-- today's Window lets it reach the screen's top edge, under the bar).
function WindowFrame.clampDrag(screen: Size, size: Size, offset: Point, topBar: number?): Point
	local maxX = math.max(0, screen.w / 2 + size.w / 2 - WindowFrame.KEEP)
	local maxY = math.max(0, screen.h / 2 + size.h / 2 - WindowFrame.HEADER)
	local minY = math.min((topBar or 0) + WindowFrame.TOP_GAP - (screen.h - size.h) / 2, maxY)
	return { x = math.clamp(offset.x, -maxX, maxX), y = math.clamp(offset.y, minY, maxY) }
end

-- The offsets of the companion backpack and of a service window opened next to it (WindowManager): side by side,
-- PAIR_GAP apart, the backpack on the left, the pair centred together. UI review 2 (2026-12-27): their title bars stand
-- on one line (the taller window is centred vertically), and on a screen `screenW` wide the pair moves left of the
-- minimap's column (MAP_ROOM) as far as KEEP_LEFT allows. `under` (a small PC screen, `screenH` high): the pair starts
-- under that line (the portrait's bars and level badge), as far as KEEP_BOTTOM lets it down.
WindowFrame.KEEP_BOTTOM = 8
function WindowFrame.pair(
	service: Size,
	backpack: Size,
	screenW: number?,
	screenH: number?,
	under: number?
): (Point, Point)
	local width = backpack.w + service.w + WindowFrame.PAIR_GAP
	local half = width / 2
	local shift = 0
	if screenW then
		local over = screenW / 2 + half - (screenW - WindowFrame.MAP_ROOM)
		shift = math.clamp(over, 0, math.max(0, screenW / 2 - half - WindowFrame.KEEP_LEFT))
	end
	local rise = math.min(0, backpack.h - service.h) / 2
	local serviceRise = math.min(0, service.h - backpack.h) / 2
	if screenH and under then
		local top = (screenH - math.max(service.h, backpack.h)) / 2
		local drop = math.clamp(under - top, 0, math.max(0, top - WindowFrame.KEEP_BOTTOM))
		rise += drop
		serviceRise += drop
	end
	return { x = -half + backpack.w / 2 - shift, y = rise }, { x = half - service.w / 2 - shift, y = serviceRise }
end

-- UI review 2 (2026-12-27): the PC offset of a window that opens alone: the centre, unless it would stand on the
-- portrait's bars there (a laptop's wide backpack): then as far right as it takes to clear them (`right`, their right
-- edge; `under`, the line under them), KEEP_LEFT from the screen's right edge at most.
function WindowFrame.solo(size: Size, screen: Size, right: number, under: number): Point
	local left = (screen.w - size.w) / 2
	if (screen.h - size.h) / 2 >= under or left >= right then
		return { x = 0, y = 0 }
	end
	return { x = math.min(right - left, math.max(0, left - WindowFrame.KEEP_LEFT)), y = 0 }
end

-- The PC offset of an NPC window (WindowFrame.NPC). Owner 2026-12-09 ("menus from NPCs don't show in the centre";
-- 12-07 every NPC window stood where a service stands beside the backpack, 286 px right of the centre even without
-- one): an NPC window without the companion backpack (the dialogue, a quest page, the vault, the Huntmaster's shop)
-- stands in the centre; a service that brings the backpack (`withBackpack`) stands on its side of the pair, which is
-- centred as a whole (WindowManager slides it there from the centre, so the frame glides aside instead of jumping).
function WindowFrame.npcPlace(backpack: Size, withBackpack: boolean?, screenW: number?): Point
	if not withBackpack then
		return { x = 0, y = 0 }
	end
	local _, service = WindowFrame.pair(WindowFrame.NPC, backpack, screenW)
	return service
end

-- UI package C: the part of a window's content above its pinned footer (Components/Window's Footer), FOOTER_GAP over
-- it; the whole content for a window without one. Layout specs of the windows (packages D and E) measure their body
-- in it.
function WindowFrame.body(frame: Frame, footer: boolean?): Rect
	local c = frame.content
	if not footer then
		return { left = c.left, top = c.top, right = c.right, bottom = c.bottom }
	end
	return { left = c.left, top = c.top, right = c.right, bottom = frame.footer.top - WindowFrame.FOOTER_GAP }
end

-- UI package C (Components/Tabs, owner 2026-11-10: the quest journal's "Tygodniowe" tab stood past the strip's end):
-- the look of a tab strip, one for the whole row. The first level whose row fits the strip; past the last one the
-- strip scrolls sideways. Side padding and text size: Theme.Padding.Large / Medium / Small, Theme.TextSize.Body / Small.
WindowFrame.TAB_GAP = 8 -- Theme.Padding.Small, between two tabs
WindowFrame.TAB_LEVELS = table.freeze({
	table.freeze({ pad = 22, size = 20 }),
	table.freeze({ pad = 14, size = 20 }),
	table.freeze({ pad = 8, size = 17 }),
})
export type TabFit = { pad: number, size: number, width: number, scroll: boolean }

-- The width of a row of tabs with these labels (Logic/TextCaps.width), `pad` on each side of a label.
function WindowFrame.tabRow(labels: { string }, pad: number, size: number): number
	local width = 0
	for i, label in labels do
		width += TextCaps.width(TextCaps.plain(label), size) + 2 * pad + (if i > 1 then WindowFrame.TAB_GAP else 0)
	end
	return width
end

-- The level of a tab row with `labels` in a strip `room` virtual pixels wide, the row's width at it, and whether the
-- strip has to scroll (the row does not fit even at the last level).
function WindowFrame.tabFit(labels: { string }, room: number): TabFit
	local levels = WindowFrame.TAB_LEVELS
	for i, level in levels do
		local width = WindowFrame.tabRow(labels, level.pad, level.size)
		if width <= room or i == #levels then
			return { pad = level.pad, size = level.size, width = width, scroll = width > room }
		end
	end
	error("WindowFrame.TAB_LEVELS is empty")
end

-- UI package C (Components/Tabs, review 2026-11-10: its tabs had come out 42 px, under the 44 touch minimum): the
-- strip's heights. A strip is TAB_HEIGHT tall, a scrolling one (`Scroll`: a thin bar under the row) TAB_BAR more, and
-- its tab buttons are the strip less the bar's room. The selected card's frame stands TAB_EDGE outside its button, so
-- the ScrollingFrame that holds the row reaches that far above the strip (its top padding): the frame shows and takes
-- nothing off the buttons.
WindowFrame.TAB_HEIGHT = 44 -- Theme.Size.TabHeight
WindowFrame.TAB_BAR = 6 -- the 4-px scroll bar and 2 px over it
WindowFrame.TAB_EDGE = 2 -- Theme.Stroke.Normal: the selected card's frame
-- ‹ / › at an edge that hides tabs: narrower on PC, a whole touch target on a touch screen
WindowFrame.TAB_CHEVRON = 28
WindowFrame.TAB_CHEVRON_TOUCH = 44 -- Theme.Size.MinTouch
export type TabStrip = { height: number, bar: number, edge: number, button: number }

-- A strip by default (`Scroll` when `scroll`): its height, the bar's room under the row, the band above it for the
-- selected card's frame, and the height of its tab buttons.
function WindowFrame.tabStrip(scroll: boolean?): TabStrip
	local bar = if scroll then WindowFrame.TAB_BAR else 0
	local height = WindowFrame.TAB_HEIGHT + bar
	return { height = height, bar = bar, edge = WindowFrame.TAB_EDGE, button = height - bar }
end

-- The scroll (canvas x) of a strip `width` wide, now at `x`, that brings the tab from `left` to `right` (measured from
-- the strip's left edge) clear of the ‹ / › (`chevron` wide) and of the selected card's frame; `x` when it is clear.
-- Never below 0; Roblox stops a scroll past the row's end at the end, where no › shows.
function WindowFrame.tabReveal(left: number, right: number, width: number, x: number, chevron: number): number
	local edge = chevron + WindowFrame.TAB_EDGE
	if left < edge then
		return math.max(0, x + left - edge)
	elseif right > width - edge then
		return x + right - width + edge
	end
	return x
end

-- UI package C: a modal (Components/Modal) on a `screen` with Roblox's top bar `topBar` virtual pixels tall, its
-- dialog `height` tall as laid out: MODAL_W wide (less on a narrow screen), at most the screen less the top bar less
-- 2 x TOP_GAP tall (its body scrolls), centred in the room under the top bar.
function WindowFrame.modal(screen: Size, height: number, topBar: number?): Rect
	local bar = topBar or 0
	local w = math.min(WindowFrame.MODAL_W, screen.w - 2 * WindowFrame.TOP_GAP)
	local h = math.min(height, screen.h - bar - 2 * WindowFrame.TOP_GAP)
	return box((screen.w - w) / 2, bar + (screen.h - bar - h) / 2, w, h)
end

Pace.tick()

return WindowFrame
