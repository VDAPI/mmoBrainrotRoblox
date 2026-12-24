--!strict
-- Map markers (owner 2026-10-20 "Mapa"): the categories of the world map's symbols (shape, glyph, colour, picture),
-- the nine filters that group them (owner 2026-12-15), the player's hidden filters (account setting `mapHide`) and the declutter layout of the symbols on screen: icons
-- that would overlap are nudged apart on a small ring (up to NUDGE_MAX together, or any number at the closest zoom)
-- or folded into one cluster badge with a count that zooms in on a click. Area name plates take a free spot inside
-- their area (centre, top, bottom) or hide. Pure: points are plain { x, y } tables in canvas pixels at zoom 1, sizes
-- in screen pixels (an icon keeps its screen size at every zoom). Used by UI/Screens/WorldMap (Canvas, Panels,
-- Overlay, Search) and the server's setting validator.

local MapMarkers = {}

export type Shape = "round" | "diamond" | "square"

export type Category = {
	id: string,
	glyph: string,
	color: string, -- key in Data/UiPalette.map
	shape: Shape,
	filter: string, -- the filter (MapMarkers.FILTERS) that shows and hides it
	-- its picture: a silhouette of the map atlas (Data/UiArt "mapa/<art>") or a whole key ("hudicons/<name>"); the
	-- glyph stands only for a picture that did not load (UI/MapSymbol)
	art: string?,
	overlay: boolean?, -- a moving marker of the map's live layer (party, own marks, quest target, world event)
	uncounted: boolean?, -- not counted on its filter's chip (an area's tint: its EXP marker counts)
}

export type Filter = { id: string, members: { string } }

-- The symbols. Shapes: round = people and places, diamond = ways (portals, caves, passes), square = fights (dungeons,
-- lairs, hunting grounds, the world boss and events). Owner
-- 2026-12-09: glyphs only from Roblox's fonts (Builder Sans, the CJK subset, Twemoji colour emoji); Roblox draws its
-- logo in place of any other symbol (tests/glyphs.spec). Owner 2026-12-15 (audit R01 mapa-okno P5): every symbol its
-- own glyph (☠ stood for dungeons and lairs, ⚔ for hunting grounds and events, ● for gathering and the party), one-
-- colour glyphs that take the category colour (Builder Sans / CJK). Owner 2026-12-24: no colour emoji at all, every
-- symbol has its picture (a building its own, Data/MapLandmarks); the glyph shows only when the picture failed.
-- `outpost` (a waggon post) and `pass` (a mountain pass) wait for the open world (docs/PLAN §5): defined, no data yet.
MapMarkers.CATEGORIES = {
	{ id = "quest", glyph = "!", color = "catQuest", shape = "round", filter = "quest", art = "map_quest" },
	{
		id = "objective",
		glyph = "★",
		color = "quest",
		shape = "round",
		filter = "quest",
		art = "map_quest",
		overlay = true,
	},
	{ id = "shop", glyph = "$", color = "catShop", shape = "round", filter = "services", art = "service_shop" },
	{
		id = "smith",
		glyph = "┳",
		color = "catSmith",
		shape = "round",
		filter = "services",
		art = "service_blacksmith",
	},
	{ id = "bank", glyph = "¤", color = "catBank", shape = "round", filter = "services", art = "service_deposit" },
	-- owner 2026-12-17: the city's important buildings (Logic/CityLandmarks), a symbol with the building's name
	{ id = "building", glyph = "■", color = "catBuilding", shape = "round", filter = "services" },
	{ id = "npc", glyph = "○", color = "catNpc", shape = "round", filter = "npc", art = "map_npc" },
	{ id = "travel", glyph = "◎", color = "catTravel", shape = "diamond", filter = "travel", art = "map_portal" },
	{ id = "cave", glyph = "∩", color = "catCave", shape = "diamond", filter = "travel", art = "map_cave" },
	{
		id = "outpost",
		glyph = "⊕",
		color = "catTravel",
		shape = "diamond",
		filter = "travel",
		art = "hudicons/wagon",
	},
	{ id = "pass", glyph = "∧", color = "catCave", shape = "diamond", filter = "travel", art = "hudicons/guide" },
	{ id = "dungeon", glyph = "∅", color = "catDungeon", shape = "square", filter = "danger", art = "map_dungeon" },
	{ id = "lair", glyph = "❖", color = "catLair", shape = "square", filter = "danger", art = "map_lair" },
	-- audit 2026-12-15 (caves): the rooms of a cave (names; ★★ = an Elite II's fixed room)
	{ id = "room", glyph = "★★", color = "catRoom", shape = "square", filter = "danger", art = "map_elite" },
	-- owner 2026-12-07 ("oznaczenie expowisk"): one marker per monster area with its level range (Data/Areas); owner
	-- 2026-12-15: the area's tint and its marker are one filter
	{ id = "exp", glyph = "◆", color = "catExp", shape = "square", filter = "area", art = "map_area" },
	{
		id = "area",
		glyph = "◆",
		color = "catArea",
		shape = "square",
		filter = "area",
		art = "map_area",
		uncounted = true,
	},
	{ id = "node", glyph = "✽", color = "node", shape = "round", filter = "node", art = "map_herb" },
	{
		id = "worldboss",
		glyph = "◈", -- R02b: no colour emoji; ❖ is the Elite II lair's
		color = "worldBoss",
		shape = "square",
		filter = "event",
		art = "map_worldboss",
	},
	{
		id = "event",
		glyph = "⇔",
		color = "event",
		shape = "square",
		filter = "event",
		art = "hudicons/md_event",
		overlay = true,
	},
	{
		id = "party",
		glyph = "●",
		color = "party",
		shape = "round",
		filter = "party",
		art = "map_party",
		overlay = true,
	},
	{
		id = "mark",
		glyph = "▲",
		color = "flag",
		shape = "round",
		filter = "party",
		art = "mark_flag",
		overlay = true,
	},
} :: { Category }

MapMarkers.byId = {} :: { [string]: Category }
for _, category in MapMarkers.CATEGORIES do
	MapMarkers.byId[category.id] = category
end

-- Owner 2026-12-15 (audit P5): nine filters instead of seventeen, in chip order; each the symbols that share it (the
-- first is the filter's face on its chip and in the legend). The saved setting `mapHide` lists filter ids.
local FILTER_ORDER = { "quest", "services", "npc", "travel", "danger", "area", "node", "event", "party" }
MapMarkers.FILTERS = {} :: { Filter }
MapMarkers.filterById = {} :: { [string]: Filter }
for _, id in FILTER_ORDER do
	local filter: Filter = { id = id, members = {} }
	table.insert(MapMarkers.FILTERS, filter)
	MapMarkers.filterById[id] = filter
end
for _, category in MapMarkers.CATEGORIES do
	local filter = MapMarkers.filterById[category.filter]
	assert(filter, `MapMarkers: {category.id} has no filter {category.filter}`)
	table.insert(filter.members, category.id)
end
-- the face of each filter: its first counted member with a picture
local FACE: { [string]: string } = { quest = "quest", services = "shop", travel = "travel", danger = "dungeon" }

-- The symbol a filter shows on its chip and in the legend.
function MapMarkers.face(filterId: string): Category
	local filter = MapMarkers.filterById[filterId]
	local id = FACE[filterId] or (if filter then filter.members[1] else "npc")
	return MapMarkers.byId[id] or MapMarkers.CATEGORIES[1]
end

-- The filter of a symbol or a filter id (a saved setting from before 2026-12-15 lists symbol ids: "smith" is now
-- "services", "lair" "danger", "exp" "area", "worldboss" "event", "mark" "party", "objective" "quest").
function MapMarkers.filterOf(id: string): string?
	if MapMarkers.filterById[id] then
		return id
	end
	local category = MapMarkers.byId[id]
	return if category then category.filter else nil
end

-- NPC services -> category (the first service that has one wins). R01 znaczniki (owner 2026-12-15): a story teller
-- or a quest board is "quest" (the gold "!") only while it has a quest mark (npcCategory's `marked`); without one it is
-- an ordinary NPC, so the map never shows a quest to take where there is none.
local SERVICE_CATEGORY: { [string]: string } = {
	shop = "shop",
	alchemy = "shop",
	vendors = "shop",
	backpacks = "shop",
	mounts = "shop",
	arenashop = "shop",
	huntshop = "shop",
	portalshop = "shop", -- S160k: the Portal Master
	look = "shop",
	expreset = "shop", -- owner 2026-12-08: the Monk of Oblivion (a paid service)
	expfreeze = "shop", -- owner 2026-12-10: the Monk of Oblivion
	blacksmith = "smith",
	weaponsmith = "smith", -- owner 2026-12-15: the Great Forge's crafters
	armorer = "smith",
	jeweler = "smith",
	deposit = "bank",
	mail = "bank",
	auction = "bank",
}
MapMarkers.SERVICE_CATEGORY = SERVICE_CATEGORY

-- Category of an NPC: "quest" while it has a quest mark (! or ?), else by its services, else "npc".
function MapMarkers.npcCategory(services: { string }, marked: boolean?): string
	if marked then
		return "quest"
	end
	for _, service in services do
		local category = SERVICE_CATEGORY[service]
		if category then
			return category
		end
	end
	return "npc"
end

-- Category of a map icon or a search result kind (NPCs go through npcCategory).
local KIND_CATEGORY: { [string]: string } = {
	portal = "travel",
	outpost = "outpost",
	pass = "pass",
	map = "travel",
	cave = "cave",
	dungeon = "dungeon",
	boss = "dungeon",
	lair = "lair",
	worldboss = "worldboss",
	node = "node",
	area = "area",
	monster = "area",
	npc = "npc",
	room = "room",
	building = "building",
}
function MapMarkers.kindCategory(kind: string): string
	return KIND_CATEGORY[kind] or "npc"
end

-- Hidden symbols: the saved list of filter ids (account.settings.mapHide) <-> a set of symbol ids (every member of a
-- hidden filter), so the map and the minimap ask `set[symbolId]`. Old symbol ids hide their whole filter, unknown ids
-- are dropped.
function MapMarkers.hiddenSet(list: any): { [string]: boolean }
	local set: { [string]: boolean } = {}
	if type(list) == "table" then
		for _, id in list do
			local filterId = if type(id) == "string" then MapMarkers.filterOf(id) else nil
			if filterId then
				for _, member in MapMarkers.filterById[filterId].members do
					set[member] = true
				end
			end
		end
	end
	return set
end

-- Whether a filter is hidden in a set (all its symbols hidden).
function MapMarkers.filterHidden(set: { [string]: boolean }, filterId: string): boolean
	local filter = MapMarkers.filterById[filterId]
	if not filter then
		return false
	end
	for _, member in filter.members do
		if not set[member] then
			return false
		end
	end
	return true
end

-- The saved list: the hidden filters' ids, in chip order.
function MapMarkers.hiddenList(set: { [string]: boolean }): { string }
	local out: { string } = {}
	for _, filter in MapMarkers.FILTERS do
		if MapMarkers.filterHidden(set, filter.id) then
			table.insert(out, filter.id)
		end
	end
	return out
end

-- Server validator of the setting: an array of distinct filter ids.
function MapMarkers.validHidden(value: any): boolean
	if type(value) ~= "table" or #value > #MapMarkers.FILTERS then
		return false
	end
	local seen: { [string]: boolean } = {}
	local n = 0
	for key, id in value do
		n += 1
		if type(key) ~= "number" or type(id) ~= "string" or not MapMarkers.filterById[id] or seen[id] then
			return false
		end
		seen[id] = true
	end
	return n == #value
end

-- Flips one filter (or the filter of a symbol id); returns a new set.
function MapMarkers.toggle(set: { [string]: boolean }, id: string): { [string]: boolean }
	local out = table.clone(set)
	local filterId = MapMarkers.filterOf(id)
	if not filterId then
		return out
	end
	local hide = not MapMarkers.filterHidden(set, filterId)
	for _, member in MapMarkers.filterById[filterId].members do
		if hide then
			out[member] = true
		else
			out[member] = nil
		end
	end
	return out
end

-- Every symbol hidden (`none`) or none hidden (`all`); returns a new set.
function MapMarkers.setAll(show: boolean): { [string]: boolean }
	local out: { [string]: boolean } = {}
	if not show then
		for _, category in MapMarkers.CATEGORIES do
			out[category.id] = true
		end
	end
	return out
end

-- Symbols per filter from symbols per category (an area's tint is not counted: its EXP marker is).
function MapMarkers.filterCounts(counts: { [string]: number }): { [string]: number }
	local out: { [string]: number } = {}
	for _, filter in MapMarkers.FILTERS do
		local n = 0
		for _, member in filter.members do
			if not MapMarkers.byId[member].uncounted then
				n += counts[member] or 0
			end
		end
		out[filter.id] = n
	end
	return out
end

-- Layout --------------------------------------------------------------------------------------------------------

MapMarkers.NUDGE_MAX = 3 -- up to this many overlapping icons are spread on a ring, more become a cluster

export type Point = { key: string, x: number, y: number, priority: number }
export type Placed = { x: number, y: number }
export type Cluster = { x: number, y: number, members: { string } }
export type Layout = { placed: { [string]: Placed }, clusters: { Cluster } }
export type LayoutOptions = {
	size: number, -- screen pixels one icon needs (centre to centre)
	spread: boolean?, -- never cluster (the closest zoom): every group goes on a ring
}

local function byPriority(a: Point, b: Point): boolean
	if a.priority ~= b.priority then
		return a.priority > b.priority
	end
	return a.key < b.key
end

-- Places the points for one zoom. Groups: each point joins the first group (by priority) whose anchor is closer than
-- `size` on screen, else starts its own. A group of one stays; a small group (or any group with `spread`) is spread on
-- a ring around its centre (members keep their order around it, neighbours exactly `size` apart); a bigger group
-- becomes a cluster at its centre. Returns positions in canvas pixels (zoom 1).
function MapMarkers.layout(points: { Point }, zoom: number, options: LayoutOptions): Layout
	local order = table.clone(points)
	table.sort(order, byPriority)
	local reach = options.size / math.max(zoom, 1e-3) -- canvas pixels
	local groups: { { Point } } = {}
	for _, point in order do
		local joined = false
		for _, group in groups do
			local anchor = group[1]
			local dx, dy = point.x - anchor.x, point.y - anchor.y
			if dx * dx + dy * dy < reach * reach then
				table.insert(group, point)
				joined = true
				break
			end
		end
		if not joined then
			table.insert(groups, { point })
		end
	end
	local placed: { [string]: Placed } = {}
	local clusters: { Cluster } = {}
	for _, group in groups do
		local n = #group
		if n == 1 then
			placed[group[1].key] = { x = group[1].x, y = group[1].y }
			continue
		end
		local cx, cy = 0, 0
		for _, point in group do
			cx += point.x
			cy += point.y
		end
		cx /= n
		cy /= n
		if n > MapMarkers.NUDGE_MAX and not options.spread then
			local members: { string } = {}
			for _, point in group do
				table.insert(members, point.key)
			end
			table.insert(clusters, { x = cx, y = cy, members = members })
			continue
		end
		-- Ring: neighbours one icon apart (chord = size), members in their own order around the centre.
		local radius = reach / (2 * math.sin(math.pi / n))
		local around = table.clone(group)
		local angles: { [string]: number } = {}
		for i, point in around do
			local dx, dy = point.x - cx, point.y - cy
			-- coincident points: their priority order, starting at the top
			angles[point.key] = if dx * dx + dy * dy < 1e-6
				then -math.pi / 2 + (i - 1) * 2 * math.pi / n
				else math.atan2(dy, dx)
		end
		table.sort(around, function(a, b)
			if angles[a.key] ~= angles[b.key] then
				return angles[a.key] < angles[b.key]
			end
			return a.key < b.key
		end)
		local start = angles[around[1].key]
		for i, point in around do
			local angle = start + (i - 1) * 2 * math.pi / n
			placed[point.key] = { x = cx + math.cos(angle) * radius, y = cy + math.sin(angle) * radius }
		end
	end
	return { placed = placed, clusters = clusters }
end

-- Zoom index a click on a cluster goes to: the first closer zoom at which its members form no cluster any more (the
-- closest zoom otherwise, where everything is spread).
function MapMarkers.splitZoom(points: { Point }, zooms: { number }, index: number, size: number): number
	for i = index + 1, #zooms do
		if #MapMarkers.layout(points, zooms[i], { size = size }).clusters == 0 then
			return i
		end
	end
	return #zooms
end

-- Rough width in pixels of a one-line text (UTF-8 aware; good enough to decide whether a plate fits).
function MapMarkers.textWidth(text: string, size: number): number
	local length = utf8.len(text) or #text
	return length * size * 0.56
end

export type Rect = { x0: number, y0: number, x1: number, y1: number }
export type Spot = "centre" | "top" | "bottom"

local SPOTS: { Spot } = { "centre" :: Spot, "top" :: Spot, "bottom" :: Spot }
local MARGIN = 4 -- screen pixels between a plate and its area's edge

-- Where a plate of w x h screen pixels goes inside `rect` (canvas pixels) at `zoom` without touching an obstacle
-- (icon centres in canvas pixels, `obstacle` screen pixels wide): the first free spot of centre, top, bottom, or nil
-- (the plate hides). Returns the spot and the plate's centre in canvas pixels.
function MapMarkers.placeLabel(
	rect: Rect,
	w: number,
	h: number,
	zoom: number,
	obstacles: { { x: number, y: number } },
	obstacle: number
): (Spot?, number?, number?)
	local z = math.max(zoom, 1e-3)
	local width = (rect.x1 - rect.x0) * z
	local height = (rect.y1 - rect.y0) * z
	if w + 2 * MARGIN > width or h + 2 * MARGIN > height then
		return nil, nil, nil
	end
	local cx = (rect.x0 + rect.x1) / 2
	local half = obstacle / 2
	for _, spot in SPOTS do
		local cy = if spot == "centre"
			then (rect.y0 + rect.y1) / 2
			elseif spot == "top" then rect.y0 + (MARGIN + h / 2) / z
			else rect.y1 - (MARGIN + h / 2) / z
		local free = true
		for _, o in obstacles do
			-- screen-space overlap of the plate and the obstacle's square
			local dx = math.abs(o.x - cx) * z
			local dy = math.abs(o.y - cy) * z
			if dx < w / 2 + half and dy < h / 2 + half then
				free = false
				break
			end
		end
		if free then
			return spot :: Spot, cx, cy
		end
	end
	return nil, nil, nil
end

return MapMarkers
