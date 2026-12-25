--!strict
-- The wardrobe's shelf (UI/Screens/Wardrobe; mock-up R03, docs/zespol/postac/OKNO.md), pure: the state of a tile, the
-- order of the tiles, their names, where each stands and which are worth drawing. tests/wardrobeshelf.spec.

local WardrobeShelf = {}

-- "on" worn now, "owned", "offer" in the offer of the week, "shop" for sale, "earned" only won in the game.
export type State = "on" | "owned" | "offer" | "shop" | "earned"

export type Entry = {
	id: string,
	state: State,
	new: boolean?, -- an outfit made on body B: before every older one
	shared: boolean?, -- for every class: after the class's own
	other: boolean?, -- for another class or the other sex: after the shared ones
}

local RANK: { [string]: number } = { on = 1, owned = 2, offer = 3, shop = 4, earned = 5 }

function WardrobeShelf.state(owned: boolean, worn: boolean, earned: boolean, offered: boolean): State
	if worn then
		return "on"
	elseif owned then
		return "owned"
	elseif earned then
		return "earned"
	end
	return if offered then "offer" else "shop"
end

-- Whether an outfit (a Data/Cosmetics def) is one of the new ones: made on body B, the older skins remade on it (R11) too.
function WardrobeShelf.isNew(def: { outfit: { bodyB: string? }? }): boolean
	return def.outfit ~= nil and def.outfit.bodyB ~= nil
end

-- Whether an outfit of class `class` (nil: shared) shows under the filter "mine" ("all" shows every one).
function WardrobeShelf.fits(class: string?, mine: string?, filter: string): boolean
	return filter ~= "mine" or class == nil or class == mine
end

-- How an outfit cut for `body` stands on the shelf of a character of `sex` (Logic/CharacterLook.fitOf, nil: no sexes in
-- the game): "fits", "other" (grey: owned, but for the other sex) or "hidden" (not owned; or its pair stands there).
function WardrobeShelf.body(body: string?, sex: string?, owned: boolean, pair: string?): "fits" | "other" | "hidden"
	if body == nil or sex == nil or body == sex then
		return "fits"
	end
	return if owned and pair == nil then "other" else "hidden"
end

-- The order on the shelf: the worn one first, then the new outfits before the older ones, and in each of the two by
-- state (owned, offer of the week, for sale, to earn), then the class's own, the shared, the other classes'. Equal ones
-- keep the order of the list. Returns how many stand before the older ones (the shelf puts their title there; the count
-- of all when there are none).
function WardrobeShelf.sort<T>(entries: { T & Entry }): ({ T & Entry }, number)
	local function key(e: Entry): number
		if e.state == "on" then
			return 0
		end
		local age = if e.new then 0 else 1
		local class = if e.other then 2 elseif e.shared then 1 else 0
		return 100 + age * 100 + RANK[e.state] * 10 + class
	end
	local order: { { key: number, index: number, entry: T & Entry } } = {}
	local anyNew = false
	for index, entry in entries do
		anyNew = anyNew or (entry.new == true and entry.state ~= "on")
		table.insert(order, { key = key(entry), index = index, entry = entry })
	end
	table.sort(order, function(a, b)
		return if a.key ~= b.key then a.key < b.key else a.index < b.index
	end)
	local out: { T & Entry } = {}
	local before = #order
	for i, item in order do
		table.insert(out, item.entry)
		if anyNew and item.key >= 200 and before == #order then
			before = i - 1
		end
	end
	return out, before
end

-- "−30%" of the offer of the week; nil without a discount.
function WardrobeShelf.percent(full: number, price: number): number?
	if full <= 0 or price >= full then
		return nil
	end
	return math.round((full - price) / full * 100)
end

-- A name as a tile says it: without the kind before it ("Tytuł: Skryba", "Zarost: wąsy"), its first letter large.
function WardrobeShelf.tileName(name: string): string
	local rest = string.match(name, "^[^:]+:%s*(.+)$") or name
	local first = utf8.offset(rest, 2)
	local letter = if first then string.sub(rest, 1, first - 1) else rest
	return (WardrobeShelf.UPPER[letter] or string.upper(letter)) .. (if first then string.sub(rest, first) else "")
end

-- string.upper leaves the Polish letters alone
WardrobeShelf.UPPER = table.freeze({
	["ą"] = "Ą",
	["ć"] = "Ć",
	["ę"] = "Ę",
	["ł"] = "Ł",
	["ń"] = "Ń",
	["ó"] = "Ó",
	["ś"] = "Ś",
	["ź"] = "Ź",
	["ż"] = "Ż",
}) :: { [string]: string }

-- One word under a tile for where a thing is won (`wardrobe.from.<word>`), from Data/Cosmetics `obtain`.
function WardrobeShelf.from(obtain: { [string]: any }): string
	local quest = obtain.quest
	if type(quest) == "string" then
		return if string.sub(quest, 1, 9) == "contract_" then "contracts" else "quest"
	elseif obtain.boss or obtain.bossWin then
		return "boss"
	elseif obtain.hunt then
		return "hunt"
	end
	for _, field in
		{ "pack", "vipMonth", "arena", "achievement", "merchant", "region", "login", "tutorial", "season", "event" }
	do
		if obtain[field] then
			return field
		end
	end
	return "game"
end

export type Grid = {
	columns: number,
	w: number,
	h: number,
	gapX: number,
	gapY: number,
	room: number, -- before the first tile on both axes and after the last row
	title: number, -- the height of the older outfits' title line, its gap included
}

export type Spot = { x: number, y: number }

-- Where `count` tiles stand, row by row; the first `before` of them, then (when more follow) a title line and the rest
-- from a new row. Returns the spots, the title's top (nil without one) and the height of it all.
function WardrobeShelf.place(count: number, before: number, grid: Grid): ({ Spot }, number?, number)
	local spots: { Spot } = {}
	local y = grid.room
	local function rows(from: number, to: number)
		for i = from, to do
			local column = (i - from) % grid.columns
			local row = math.floor((i - from) / grid.columns)
			spots[i] = { x = grid.room + column * (grid.w + grid.gapX), y = y + row * (grid.h + grid.gapY) }
		end
		if to >= from then
			y += math.ceil((to - from + 1) / grid.columns) * (grid.h + grid.gapY)
		end
	end
	local titled = before > 0 and before < count
	rows(1, if titled then before else count)
	local title: number? = nil
	if titled then
		title = y
		y += grid.title
		rows(before + 1, count)
	end
	return spots, title, math.max(0, y - grid.gapY) + grid.room
end

-- Whether a tile `h` tall at `y` is near enough the view (`top` to `top + height`) to be built: a row's margin.
function WardrobeShelf.near(y: number, h: number, top: number, height: number): boolean
	return y + h >= top - h and y <= top + height + h
end

return WardrobeShelf
