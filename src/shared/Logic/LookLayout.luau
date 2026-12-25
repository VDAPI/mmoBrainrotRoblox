--!strict
-- Where the parts of the two look windows stand (2026-12-23, docs/zespol/kreator/okno/OKNO.md): the character creator
-- ("Nowy bohater", UI/Screens/CharacterSelect/Creator: with the classes, whose clothes the figure wears and the name)
-- and the appearance window of the game ("Wygląd", UI/Screens/LookWindow: the figure and the choices alone). One wooden
-- frame with two boards: the figure on the left, the choices under their tabs on the right, the main button on the wood
-- under both. A phone has the same window, only tighter (owner 2026-12-23: the first phone mock-up "looked like another
-- interface"): smaller margins, the classes without their names, the shelf scrolling with the next row half in view.
--
--   LookLayout.window(area, opts)     the boards and what stands on the left one and on the wood
--   LookLayout.page(size, tab, opts)  the choices of a tab inside window().picker
--
-- `area` is the window under its title band, the wood round the boards included (Components/Window's Scene). Virtual
-- pixels; pure, tests/looklayout.spec proves it on every phone, a tablet and PC.

local LookLayout = {}

export type Size = { w: number, h: number }
export type Rect = { left: number, top: number, right: number, bottom: number }

export type Options = {
	touch: boolean,
	compact: boolean, -- a phone
	creator: boolean, -- the classes, the clothes switch and the name row (the creator), or neither (the game)
}

export type Window = {
	band: number, -- the wood over the right board (the tabs)
	foot: number, -- the wood under both boards
	hit: number, -- a control's height and least width
	left: Rect, -- the boards
	right: Rect,
	classes: { Rect }, -- one per class, empty in the game's window
	classNames: boolean, -- the names under the class emblems (a phone shows the picked one's over the figure)
	info: Rect?, -- the (i) beside the classes
	switch: Rect?, -- "Strój gry | Mój awatar"; on a phone over the top of the preview
	preview: Rect,
	tools: Rect, -- "Losuj", "Cofnij", the attack and the half turn: over the bottom of the preview
	tabs: Rect,
	picker: Rect, -- the right board inside its padding
	row: Rect, -- the row on the wood under the boards (the name or the price, the main button)
	button: number, -- the main button's width, at the row's right end
	dice: number,
}

LookLayout.CREATOR = table.freeze({ w = 1400, h = 810 }) -- the PC windows
LookLayout.GAME = table.freeze({ w = 1240, h = 720 })

LookLayout.K = table.freeze({
	inset = 8, -- UI/Wood.INSET, INSET_COMPACT
	insetCompact = 5,
	touch = 52, -- 44 real px at the touch scale 44 / 52
	mouse = 44,
	post = 12, -- the wood between the boards
	postCompact = 8,
	lift = 4, -- the chosen tab reaches this much over the others
	left = 544,
	leftGame = 434,
	leftSmall = 434, -- the creator on a tablet too narrow for `left`
	leftCompact = 280,
	smallUnder = 1280,
	pad = 10, -- the left board
	padCompact = 6,
	padRight = 14,
	class = 70,
	info = 44,
	row = 52, -- Theme.Size.ButtonHeight, InputHeight
	button = 230,
	buttonCompact = 190,
	-- a page
	room = 4, -- a tile's frame is drawn outside it
	bar = 10, -- the scroll bar
	gap = 8,
	gapCompact = 7,
	name = 26, -- a phone's name line on the face's tab while nothing in it is pressed
	nameCompact = 124, -- on the other tabs the name (in two lines), its price and the colours share one row
	buyCompact = 112,
	label = 66, -- "Kolor", "Oczy"... left of a row (not on a phone)
	labelTouch = 56,
	heading = 24, -- the line over a second grid
	columns = 6,
	columnsFace = 4,
	columnsOutfit = 5, -- every outfit of the class in one row, never a scroll
	hint = 24, -- the line over them (not on a phone)
	tileMin = 92,
	brows = 58,
	section = 12, -- between a grid and the row under it
	sectionCompact = 6,
	slider = 54,
	sliderShort = 48,
	sliderGap = 16,
	silhouette = 76, -- a phone: the silhouettes stand in one row that scrolls sideways
	silhouettes = 0.46, -- of the page's width there
	shrink = 0.7, -- tiles this much lower rather than a scroll
	least = 72, -- and its tiles are at least this high
	peek = 0.5, -- a phone's shelf shows this much of the row under the last whole one
})

-- Height over width of a tile.
LookLayout.TALL = table.freeze({
	outfit = 2.35,
	face = 0.89,
	hair = 1.168,
	beard = 1.168,
	detail = 1.168,
	paint = 1.168,
	body = 2.67,
}) :: {
	[string]: number,
}

local function rect(left: number, top: number, right: number, bottom: number): Rect
	return { left = left, top = top, right = right, bottom = bottom }
end

function LookLayout.window(area: Size, opts: Options): Window
	local K = LookLayout.K
	local compact = opts.compact
	local hit = if opts.touch then K.touch else K.mouse
	local inset = if compact then K.insetCompact else K.inset
	local post = if compact then K.postCompact else K.post
	local band = if compact then hit else hit + K.lift
	local over = if compact then 4 else 11 -- the wood over and under the row
	local foot = K.row + (if compact then 2 * over else over + 11)
	local bottom = area.h - foot
	local leftW = if compact
		then K.leftCompact
		elseif not opts.creator then K.leftGame
		elseif area.w < K.smallUnder then K.leftSmall
		else K.left
	local left = rect(inset, 0, inset + leftW, bottom)
	local right = rect(left.right + post, band, area.w - inset, bottom)
	local pad = if compact then K.padCompact else K.pad
	local inner = rect(left.left + pad, left.top + pad, left.right - pad, left.bottom - pad)

	local classes: { Rect } = {}
	local info: Rect? = nil
	local switch: Rect? = nil
	local preview = inner
	if opts.creator then
		local gap = if compact then 2 else 6
		local h = if compact then hit else K.class
		local w = math.floor((inner.right - inner.left - K.info - 4 * gap) / 4)
		for i = 1, 4 do
			local x = inner.left + (i - 1) * (w + gap)
			classes[i] = rect(x, inner.top, x + w, inner.top + h)
		end
		info = rect(inner.right - K.info, inner.top, inner.right, inner.top + h)
		local under = inner.top + h + 4
		switch = rect(inner.left, under, inner.right, under + hit)
		preview = rect(inner.left, if compact then under else under + hit, inner.right, inner.bottom)
	end
	local edge = if compact then 0 else 4
	local tools = rect(preview.left + edge, preview.bottom - edge - hit, preview.right - edge, preview.bottom - edge)
	local padRight = if compact then K.padCompact else K.padRight
	local ends = if compact then 4 else 12
	return {
		band = band,
		foot = foot,
		hit = hit,
		left = left,
		right = right,
		classes = classes,
		classNames = not compact,
		info = info,
		switch = switch,
		preview = preview,
		tools = tools,
		tabs = rect(right.left + (if compact then 0 else 8), 0, right.right - (if compact then 0 else 8), band),
		picker = rect(right.left + padRight, right.top + padRight, right.right - padRight, right.bottom - padRight),
		row = rect(inset + ends, bottom + over, area.w - inset - ends, bottom + over + K.row),
		button = if compact and opts.creator then K.buttonCompact else K.button,
		dice = K.row,
	}
end

-- "Mężczyzna | Kobieta" (owner 2026-12-25) stands over the tabs, in the title band at its right end (left of the game
-- window's ×), so it takes no height from the choices: a phone has none to give. `pad`: beside each word, both sides
-- together. tests/looklayout.spec keeps it clear of the title.
LookLayout.SEX = table.freeze({ height = 44, pad = 44, padCompact = 14 })

-- The parts of the preview's height that the clothes switch (a phone's) and the buttons stand over, for the camera
-- (Logic/LookShots.view).
function LookLayout.cover(window: Window): { top: number, bottom: number }
	local preview = window.preview
	local h = math.max(1, preview.bottom - preview.top)
	local switch = window.switch
	return {
		top = if switch then math.clamp((switch.bottom - preview.top) / h, 0, 0.4) else 0,
		bottom = math.clamp((preview.bottom - window.tools.top) / h, 0, 0.4),
	}
end

-- The tabs: a picture and a name each. `words`: the names' widths; `art`: whose pictures are loaded. Returns each tab's
-- width and the padding at its ends, less than usual where all of them would not fit, and whether the
-- pictures have room (not on the narrowest phone with six tabs).
LookLayout.TAB =
	table.freeze({ least = 4, icon = 28, iconCompact = 22, space = 8, spaceCompact = 5, pad = 15, gap = 4 })

function LookLayout.tabWidths(
	width: number,
	words: { number },
	art: { boolean },
	compact: boolean
): ({ number }, number, boolean)
	local B = LookLayout.TAB
	local icon = if compact then B.iconCompact + B.spaceCompact else B.icon + B.space
	local total = (#words - 1) * B.gap
	local pictures = 0
	for i, w in words do
		total += math.ceil(w)
		pictures += if art[i] then icon else 0
	end
	local drawn = total + pictures + 2 * B.least * #words <= width
	total += if drawn then pictures else 0
	local pad = math.clamp(math.floor((width - total) / (2 * math.max(1, #words))), 2, B.pad)
	local out: { number } = {}
	for i, w in words do
		out[i] = math.ceil(w) + (if drawn and art[i] then icon else 0) + 2 * pad
	end
	return out, pad, drawn
end

-- The creator's row under the boards: "Imię bohatera", the field with its status inside at the right, the dice, "Utwórz
-- i graj" at the end. `label`: the width of the field's name, left out where the field needs its room.
export type NameRow = { label: Rect, field: Rect, status: number, dice: Rect, button: Rect }

LookLayout.NAME = table.freeze({ field = 430, least = 400, gap = 10, typed = 190, pad = 14 })

function LookLayout.nameRow(width: number, window: Window, label: number): NameRow
	local N = LookLayout.NAME
	local h = LookLayout.K.row
	local compact = not window.classNames
	local gap = if compact then 6 else N.gap
	local button = rect(width - window.button, 0, width, h)
	local x = if compact then 4 else 8
	local from = x + label + gap
	local room = button.left - gap - window.dice - gap
	if room - from < N.least then
		label, from = 0, 0 -- the field's own "Wpisz imię" says it
	end
	local field = math.min(N.field, room - from)
	local dice = from + field + gap
	return {
		label = rect(x, 0, x + label, h),
		field = rect(from, 0, from + field, h),
		status = field - N.typed - 2 * N.pad,
		dice = rect(dice, 0, dice + window.dice, h),
		button = button,
	}
end

-- A page of choices ------------------------------------------------------------------------------------------------

export type Section = {
	field: string, -- a field of the look, "body" = the silhouettes, "outfit" = the starting outfits
	kind: "tiles" | "strip" | "swatches",
	label: Rect?, -- the row's name
	left: number, -- the first cell
	top: number,
	columns: number,
	count: number,
	w: number, -- a cell
	h: number,
	gap: number,
}

export type Page = {
	name: Rect, -- the picked choice's name, its (i) or its price at the right end
	shelf: Rect, -- the scrolling part
	canvas: Size, -- what is in it
	sections: { Section }, -- in the shelf's own coordinates
	-- the colours under the shelf (on a phone at the right end of the name line), in the page's coordinates; they scroll
	-- sideways when their cells are wider than the page
	pinned: Section?,
	sliders: { Rect }, -- the body's three
	hint: Rect?, -- the line over the outfits
}

export type PageOptions = {
	touch: boolean,
	compact: boolean,
	buy: boolean, -- the picked choice has a price: its button stands in the name line
	counts: { [string]: number }, -- how many choices each field has ("body": the silhouettes)
}

-- What stands on a tab: the shelf's grids and rows, the row of colours pinned under it.
type Contents = { tiles: { string }, strip: string?, swatches: { string }, pinned: string? }

local PAGES: { [string]: Contents } = {
	outfit = { tiles = { "outfit" }, swatches = {} },
	face = { tiles = { "face" }, strip = "brows", swatches = { "eyes", "skin" } },
	hair = { tiles = { "hair" }, swatches = {}, pinned = "hairColor" },
	beard = { tiles = { "beard" }, swatches = {}, pinned = "hairColor" },
	extras = { tiles = { "detail", "paint" }, swatches = {}, pinned = "paintColor" },
	body = { tiles = { "body" }, swatches = {} },
}
LookLayout.PAGES = table.freeze(PAGES)

-- The widest a swatch's cell gets.
local SWATCH: { [string]: number } = { hairColor = 54, paintColor = 54 }
local SWATCH_WIDE = 42

local function heightOf(s: Section): number
	local rows = math.ceil(s.count / s.columns)
	return math.max(0, rows * s.h + (rows - 1) * s.gap)
end

-- The place of cell `i` of a section (in the section's coordinates).
function LookLayout.cell(s: Section, i: number): Rect
	local column, row = (i - 1) % s.columns, (i - 1) // s.columns
	local x, y = s.left + column * (s.w + s.gap), s.top + row * (s.h + s.gap)
	return rect(x, y, x + s.w, y + s.h)
end

function LookLayout.sectionBottom(s: Section): number
	return s.top + heightOf(s)
end

-- The tab a field of the look stands on.
function LookLayout.tabOf(field: string): string
	if field == "build" then
		return "body"
	end
	for _, tab in { "face", "hair", "beard", "extras", "body" } do
		local page = LookLayout.PAGES[tab]
		if
			table.find(page.tiles, field)
			or page.strip == field
			or table.find(page.swatches, field)
			or page.pinned == field
		then
			return tab
		end
	end
	return "face"
end

function LookLayout.page(size: Size, tab: string, opts: PageOptions): Page
	local K = LookLayout.K
	local page = LookLayout.PAGES[tab] or LookLayout.PAGES.face
	local compact = opts.compact
	local hit = if opts.touch then K.touch else K.mouse
	local gap = if compact then K.gapCompact else K.gap
	local between = if compact then K.sectionCompact else K.section
	local labelW = if compact then 0 elseif opts.touch then K.labelTouch else K.label
	local body = tab == "body"
	local nameH = if not compact then hit elseif opts.buy then hit elseif body then K.info else K.name
	-- a phone's name, price and colours stand in one row, so the shelf keeps the height
	local together = compact and page.pinned ~= nil
	if together then
		nameH = hit
	end
	if compact and tab == "outfit" then
		nameH = 0 -- the names stand on the pictures
	end
	local beside = K.nameCompact + (if opts.buy then K.buyCompact + 6 else 0) + 6
	local name = rect(0, 0, if together then beside - 6 else size.w, nameH)
	local top = nameH + (if compact then 2 else 10 - K.room)
	local bottom = size.h
	local hint: Rect? = nil
	if tab == "outfit" and not compact then
		hint = rect(0, nameH, size.w, nameH + K.hint)
		top = nameH + K.hint + 4
	end

	local function swatches(field: string, y: number, width: number, wrap: boolean): Section
		local count = opts.counts[field] or 0
		local w = if opts.touch
			then K.touch
			else math.min(SWATCH[field] or SWATCH_WIDE, math.floor((width - labelW) / math.max(count, 1)))
		local columns = if wrap then math.max(1, math.floor((width - labelW) / w)) else count
		return {
			field = field,
			kind = "swatches",
			label = if labelW > 0 then rect(0, y, labelW, y + hit) else nil,
			left = labelW,
			top = y,
			columns = math.clamp(columns, 1, math.max(1, count)),
			count = count,
			w = w,
			h = hit,
			gap = 0,
		}
	end

	local pinned: Section? = nil
	if page.pinned and together then
		local row = swatches(page.pinned, 0, size.w, false)
		row.left = beside
		pinned = row
	elseif page.pinned then
		local row = swatches(page.pinned, bottom - hit, size.w, false)
		pinned = row
		bottom -= hit + between - K.room
	end
	local sliders: { Rect } = {}
	local inner = size.w - 2 * K.room - K.bar
	if body and compact then
		-- the silhouettes on the left in one row, the sliders beside them
		local width = math.floor(size.w * K.silhouettes)
		local count = opts.counts.body or 0
		local h = bottom - top - 2 * K.room - K.bar
		local row = math.min(math.floor((bottom - top) / 3), 60)
		for i = 1, 3 do
			sliders[i] = rect(width + 12, top + (i - 1) * row, size.w, top + i * row)
		end
		return {
			name = name,
			shelf = rect(0, top, width, bottom),
			canvas = { w = 2 * K.room + count * (K.silhouette + gap) - gap, h = bottom - top },
			sections = {
				{
					field = "body",
					kind = "tiles",
					label = nil,
					left = K.room,
					top = K.room,
					columns = math.max(1, count),
					count = count,
					w = K.silhouette,
					h = h,
					gap = gap,
				},
			},
			pinned = nil,
			sliders = sliders,
		}
	elseif body then
		local row = if opts.touch then K.slider elseif size.h < 540 then K.sliderShort else K.slider
		local first = bottom - 3 * row
		for i = 1, 3 do
			sliders[i] = rect(0, first + (i - 1) * row, size.w, first + i * row)
		end
		bottom = first - K.sliderGap
	end

	local room = bottom - top
	-- everything but the tiles' rows
	local sections: { Section } = {}
	local fixed = 2 * K.room
	local rows = 0
	local natural = math.huge
	for i, field in page.tiles do
		local count = opts.counts[field] or 0
		local most = if field == "face" then K.columnsFace elseif field == "outfit" then K.columnsOutfit else K.columns
		local fits = if field == "outfit" then most else math.floor((inner + gap) / (K.tileMin + gap))
		local columns = math.clamp(fits, 1, most)
		local w = math.floor((inner - (columns - 1) * gap) / columns)
		local count2 = math.ceil(count / columns)
		rows += count2
		fixed += math.max(0, count2 - 1) * gap
		if #page.tiles > 1 then
			fixed += K.heading + (if i > 1 then between else 0)
		end
		natural = math.min(natural, math.floor(w * (LookLayout.TALL[field] or 1)))
		table.insert(sections, {
			field = field,
			kind = "tiles",
			label = nil,
			left = K.room,
			top = 0,
			columns = columns,
			count = count,
			w = w,
			h = 0,
			gap = gap,
		})
	end
	if page.strip and (opts.counts[page.strip] or 0) > 0 then
		local count = opts.counts[page.strip]
		local width = inner - labelW
		table.insert(sections, {
			field = page.strip,
			kind = "strip",
			label = if labelW > 0 then rect(0, 0, labelW, K.brows) else nil,
			left = K.room + labelW,
			top = 0,
			columns = count,
			count = count,
			w = math.floor((width - (count - 1) * gap) / count),
			h = K.brows,
			gap = gap,
		})
		fixed += between + K.brows
	end
	for _, field in page.swatches do
		local row = swatches(field, 0, size.w - K.bar, true)
		table.insert(sections, row)
		fixed += between + heightOf(row)
	end
	-- the tiles as high as they are at their best, lower when that saves a scroll, else a scroll with a part of the
	-- next row in view
	local h = math.min(natural, math.floor((room - fixed) / math.max(1, rows)))
	if h < natural * K.shrink and tab ~= "outfit" then
		h = natural
		if compact then
			local view = room - K.room - (if #page.tiles > 1 then K.heading else 0)
			local whole = math.max(1, math.ceil(view / (natural + gap) - K.peek - 0.15))
			h = math.min(natural, math.max(K.least, math.floor(view / (whole + K.peek)) - gap))
		end
	end
	local y = K.room
	if tab == "outfit" then
		y += math.max(0, math.floor((room - fixed - h) / 2)) -- their one row in the middle of the board
	end
	for i, s in sections do
		if i > 1 then
			y += between
		end
		if s.kind == "tiles" then
			s.h = h
			if #page.tiles > 1 then
				s.label = rect(K.room, y, size.w, y + K.heading)
				y += K.heading
			end
		elseif s.label then
			s.label = rect(0, y, labelW, y + s.h)
		end
		s.top = y
		y += heightOf(s)
	end
	return {
		name = name,
		shelf = rect(0, top, size.w, bottom),
		canvas = { w = size.w, h = y + K.room },
		sections = sections,
		pinned = pinned,
		sliders = sliders,
		hint = hint,
	}
end

-- How far a shelf `room` high scrolls so that the span top..bottom of its canvas stands in view with a part of what is
-- around it (it opens on the picked choice).
function LookLayout.scrollTo(top: number, bottom: number, room: number, canvas: number): number
	local most = math.max(0, canvas - room)
	if bottom <= room then
		return 0
	end
	return math.clamp((top + bottom - room) / 2, 0, most)
end

return table.freeze(LookLayout)
