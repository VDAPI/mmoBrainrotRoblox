--!strict
-- The marks of the one world's map (owner 2026-12-25: "weź zrób żeby była bardziej czytelna i wiarygodna"; "w
-- zależności jak bardzo gdzieś przybliżymy widać więcej szczegółów"): every place the world map shows, at its own world
-- point out of the game's data, the closeness it appears at, and the placement of icons and names on screen so that
-- nothing covers anything. Used by the map window (UI/Screens/WorldMap) and the preview of the painted map
-- (tools/worldmap/preview.py through tools/worldmap/marks.luau).
--
-- Three steps of closeness (`tier`), by screen pixels per stud (TIERS):
--   1 far    one icon with a name for the city; the lands' names with their levels
--   2 middle the lands round the city, villages and wagon posts, hunting grounds (their ground, name, levels, monsters),
--            the bosses, the world boss, the passes
--   3 near   the city's buildings, NPCs, caves, Elite II hideouts, gathering
-- Owner 2026-12-25: lands, their names and levels show from the start; exact places (`secret`: caves, hideouts, bosses)
-- once the character has been there. Owner 2026-12-29 ("chujowo oznaczone expowiska, problem miałem coś znaleźć"): the
-- hunting grounds show from the start too, as a plate with their levels; those made for the character's level (`good`)
-- also from afar. Pure (Lune).

local AreaAdvice = require("./AreaAdvice")
local Areas = require("../Data/Areas")
local Bosses = require("../Data/Bosses")
local CityLandmarks = require("./CityLandmarks")
local Lands = require("../Data/Lands")
local Names = require("../Data/Localization/pl") :: { [string]: string }
local Npcs = require("../Data/Npcs")
local MapMarkers = require("./MapMarkers")
local Outposts = require("../Data/Outposts")
local UiArt = require("./UiArt")
local WorldBoss = require("./WorldBoss")
local WorldLayout = require("../Data/WorldLayout")
local WorldModels = require("./WorldModels")
local WorldMapView = require("./WorldMapView")
local WorldWays = require("../Data/WorldWays")

local WorldAtlas = {}

export type Kind =
	"land" -- a map's name and levels, no icon
	| "sub" -- a land of a map (Data/Lands), a name only
	| "city"
	| "village"
	| "area"
	| "boss"
	| "worldboss"
	| "pass"
	| "building"
	| "npc"
	| "cave"
	| "lair"
	| "node" -- a gathering place, from the map's own sketch (UI/Screens/WorldMap/World), never in `marks`

export type Mark = {
	key: string, -- "<kind>:<id>"
	kind: Kind,
	id: string,
	map: string, -- the map it belongs to
	x: number, -- world studs
	z: number,
	nameKey: string,
	tier: number,
	weight: number, -- the heavier one keeps its place (icon and name)
	lv: { number }?, -- { min, max }
	rect: { number }?, -- its ground in world studs { x0, z0, x1, z1 }
	kinds: { string }?, -- a hunting ground's monsters
	profile: string?,
	party: { min: number, max: number }?, -- a hunting ground for a group: a red skull and its size
	art: string?, -- Logic/UiArt key of its picture
	category: string?, -- Logic/MapMarkers category (filter, shape, colour)
	secret: boolean?, -- shows once found
	named: boolean, -- its name stands by it (else only on hover)
}

-- Screen pixels per stud from which a tier shows.
WorldAtlas.TIERS = table.freeze({ 0, 0.17, 0.62 })
WorldAtlas.ICON = table.freeze({ 40, 32, 32 }) -- icon plate per tier, screen pixels
WorldAtlas.GAP = 3 -- screen pixels kept free round every icon and name
WorldAtlas.LINE = 4 -- free pixels between a name and its level
WorldAtlas.EDGE = 8 -- and along the view's edge
WorldAtlas.ROOM = 32000 -- square screen pixels per name: a phone shows fewer places at once than a PC

local WEIGHT: { [Kind]: number } = table.freeze({
	city = 100,
	land = 90,
	worldboss = 72,
	boss = 70,
	village = 58,
	area = 60,
	sub = 55,
	pass = 50,
	building = 40,
	cave = 38,
	lair = 36,
	npc = 20,
	node = 5,
}) :: any

function WorldAtlas.tierAt(scale: number): number
	local tier = 1
	for i, from in WorldAtlas.TIERS do
		if scale >= from then
			tier = i
		end
	end
	return tier
end

-- A hunting ground a lone character of the level should go to.
function WorldAtlas.good(mark: Mark, level: number?): boolean
	local lv = mark.lv
	return mark.kind == "area" and mark.party == nil and lv ~= nil and level ~= nil and AreaAdvice.fits(lv, level)
end

-- The one hunting ground to send the character to first: of the good ones the one whose middle level is the nearest.
function WorldAtlas.best(level: number?): Mark?
	local best: Mark?, score = nil, math.huge
	for _, mark in WorldAtlas.marks() do
		local lv = mark.lv
		if level and lv and WorldAtlas.good(mark, level) then
			local off = math.abs((lv[1] + lv[2]) / 2 - level)
			if off < score then
				best, score = mark, off
			end
		end
	end
	return best
end

-- The ground to show for "where do I go now": every good hunting ground (world studs { x0, z0, x1, z1 }), with the
-- point (the character) when both fit a view of w x h pixels closely enough for the grounds' names; when not even the
-- grounds do, the one nearest to the point. nil: none.
function WorldAtlas.goodGround(level: number, x: number?, z: number?, w: number, h: number): { number }?
	local out: { number }?, nearest: { number }? = nil, nil
	local best = math.huge
	for _, mark in WorldAtlas.marks() do
		local r = mark.rect
		if r and WorldAtlas.good(mark, level) then
			local d = (mark.x - (x or 0)) ^ 2 + (mark.z - (z or 0)) ^ 2
			if d < best then
				nearest, best = r, d
			end
			local o: { number } = out or r
			out = { math.min(o[1], r[1]), math.min(o[2], r[2]), math.max(o[3], r[3]), math.max(o[4], r[4]) }
		end
	end
	local function fits(r: { number }): boolean
		return WorldMapView.fit(r[3] - r[1], r[4] - r[2], w, h) >= WorldAtlas.TIERS[2] * 1.1
	end
	if not out or not fits(out) then
		return nearest
	elseif x and z then
		local all = { math.min(out[1], x), math.min(out[2], z), math.max(out[3], x), math.max(out[4], z) }
		return if fits(all) then all else out
	end
	return out
end

local FAR_SEAT = 400 -- studs

local built: { Mark }? = nil

local function collect(): { Mark }
	local out: { Mark } = {}
	-- the monsters' seats: the first open plaza of the camp model that is a hunting ground's home
	local seats: { [string]: { x: number, z: number } } = {}
	for _, entry in WorldModels.active() do
		local camp = entry.placement.camp
		if camp and not seats[camp.area] then
			local x, z = entry.place.x, entry.place.z
			if camp.plaza[1] then
				x, z = WorldModels.point(entry.place, camp.plaza[1][1], camp.plaza[1][2])
			end
			seats[camp.area] = { x = x, z = z }
		end
	end
	local function add(
		kind: Kind,
		id: string,
		map: string,
		x: number?,
		z: number?,
		nameKey: string,
		tier: number
	): Mark?
		if not x or not z then
			return nil
		end
		local mark: Mark = {
			key = `{kind}:{id}`,
			kind = kind,
			id = id,
			map = map,
			x = x,
			z = z,
			nameKey = nameKey,
			tier = tier,
			weight = WEIGHT[kind],
			named = kind ~= "npc",
		}
		table.insert(out, mark)
		return mark
	end
	for _, region in WorldMapView.regions() do
		local id = region.id
		local function world(x: number, z: number): (number?, number?)
			return WorldMapView.toWorld(id, x, z)
		end
		if id == "city" then
			local mark = add("city", id, id, region.cx, region.cz, region.nameKey, 1) :: Mark
			mark.art, mark.category = "hudicons/crown", "building"
		else
			local mark = add("land", id, id, region.cx, region.cz, region.nameKey, 1) :: Mark
			mark.lv = { region.minLevel, region.maxLevel }
			mark.rect = { region.cx - region.hx, region.cz - region.hz, region.cx + region.hx, region.cz + region.hz }
			-- a land with more ground round the city (Data/Lands) is named over all of it
			for _, land in Lands.list do
				local r = mark.rect
				if land.map == id and r then
					mark.rect = {
						math.min(r[1], land.x - land.hx),
						math.min(r[2], land.z - land.hz),
						math.max(r[3], land.x + land.hx),
						math.max(r[4], land.z + land.hz),
					}
				end
			end
		end
		local data = Areas.byMap[id]
		if data then
			for _, area in data.areas do
				-- at the place the ground is known by (its monsters' seat), else in its middle; a seat in the far corner of
				-- a long ground would leave the rest of it without a name
				local x: number?, z: number?
				local seat = seats[area.id]
				local cx, cz = world(AreaAdvice.centre(area))
				if seat and cx and cz and (seat.x - cx) ^ 2 + (seat.z - cz) ^ 2 < FAR_SEAT ^ 2 then
					x, z = seat.x, seat.z
				elseif area.landmark then
					x, z = world(area.landmark.x, area.landmark.z)
				else
					x, z = cx, cz
				end
				local a, b = world(area.rect[1], area.rect[2])
				local c, d = world(area.rect[3], area.rect[4])
				local mark = add("area", area.id, id, x, z, area.nameKey, 2)
				if mark and a and b and c and d then
					mark.lv, mark.kinds, mark.profile = area.lv, area.kinds, area.profile
					mark.rect = { a, b, c, d }
					mark.art, mark.category = "mapa/map_area", "exp"
					if area.party then
						mark.party, mark.art, mark.category = area.party, "mapa/mark_skull", "dungeon"
						mark.weight += 6
					end
				end
			end
			for _, lair in (data.lairs or {}) :: { Areas.Lair } do
				local x, z = world(lair.x, lair.z)
				local mark = add("lair", lair.id, id, x, z, lair.nameKey, 3)
				if mark then
					mark.lv, mark.art, mark.category, mark.secret = lair.lv, "mapa/map_lair", "lair", true
				end
			end
			for _, entrance in data.caves do
				local cave = Areas.caves.get(entrance.cave)
				local x, z = world(entrance.x, entrance.z)
				if not cave then
					continue
				end
				-- the region's boss waits in its last cave: the way in is the boss's mark
				local boss = if cave.boss then Bosses.forRegion(id) else nil
				local mark = if boss
					then add("boss", boss.id, id, x, z, boss.nameKey, 2)
					else add("cave", cave.id, id, x, z, cave.nameKey, 3)
				if mark then
					mark.lv = if boss then { boss.level, boss.level } else cave.levels
					mark.art = if boss then "mapa/map_boss" else "mapa/map_cave"
					mark.category, mark.secret = if boss then "dungeon" else "cave", true
				end
			end
		end
		for _, npc in Npcs.list do
			if npc.map == id and not npc.decoration then
				local x, z = world(npc.position.x, npc.position.z)
				local mark = add("npc", npc.id, id, x, z, npc.nameKey, 3)
				if mark then
					mark.art = UiArt.serviceOfNpc(npc)
					mark.category = MapMarkers.npcCategory(npc.services :: any)
					if mark.category ~= "npc" then
						mark.weight += 6
					end
				end
			end
		end
	end
	-- a land called like one of its hunting grounds has no name of its own: the ground's mark carries it, at its place
	local grounds: { [string]: boolean } = {}
	for _, mark in out do
		if mark.kind == "area" then
			grounds[Names[mark.nameKey] or ""] = true
		end
	end
	for _, land in Lands.list do
		if grounds[Names[land.nameKey] or ""] then
			continue
		end
		local mark = add("sub", land.id, land.map, land.x, land.z, land.nameKey, 2) :: Mark
		mark.rect = { land.x - land.hx, land.z - land.hz, land.x + land.hx, land.z + land.hz }
	end
	for _, post in Outposts.list do
		if post.map ~= "city" then
			local x, z = WorldMapView.toWorld(post.map, post.spot.x, post.spot.z)
			local mark = add("village", post.id, post.map, x, z, post.nameKey, 2)
			if mark then
				mark.art, mark.category = "hudicons/wagon", "outpost"
			end
		end
	end
	for _, building in CityLandmarks.onMap("city") do
		local mark = add("building", building.id, "city", building.x, building.z, building.nameKey, 3)
		if mark then
			mark.art, mark.category = building.art, "building"
			mark.weight += if building.major then 6 else 0
		end
	end
	do
		local spot = WorldBoss.spot()
		local x, z = WorldMapView.toWorld(WorldBoss.Data.map, spot.x, spot.z)
		local boss = Bosses.world[1]
		local mark = add("worldboss", spot.id, WorldBoss.Data.map, x, z, if boss then boss.nameKey else spot.nameKey, 2)
		if mark then
			mark.art, mark.category = "mapa/map_worldboss", "worldboss"
			mark.lv = if boss then { boss.level, boss.level } else nil
		end
	end
	local tunnels: { [string]: boolean } = {}
	for _, way in WorldWays do
		tunnels[way.id] = way.tunnel == true
	end
	for _, pass in WorldMapView.passes() do
		local mark = add("pass", pass.id, pass.from, pass.x, pass.z, `worldmap.pass.{pass.id}`, 2)
		if mark then
			mark.lv, mark.category = { pass.level, pass.level }, "pass"
			mark.art = if tunnels[pass.id] then "mapa/map_cave" else "hudicons/guide"
			mark.named = false
		end
	end
	return out
end

-- Every mark of the one world.
function WorldAtlas.marks(): { Mark }
	local list = built or collect()
	built = list
	return list
end

-- Discovery (owner 2026-12-25): lands, hunting grounds and their levels show from the start; a `secret` place (boss,
-- cave, hideout) once the character has been there. `found` = character.foundPlaces: mark keys, and
-- `map:<id>` for a land visited before places were remembered (all of its places stay known).
WorldAtlas.NEAR = 110 -- studs from a place's mark at which it is found (or anywhere on a hunting ground)

function WorldAtlas.mapKey(mapId: string): string
	return `map:{mapId}`
end

function WorldAtlas.known(mark: Mark, found: { [string]: boolean }): boolean
	return not mark.secret or found[mark.key] == true or found[WorldAtlas.mapKey(mark.map)] == true
end

-- Whether a found thing of the search (Logic/MapSearch: `kind`, `id`, map-relative point) may show where it is: not
-- while its place is still to be found. Monsters and gathering nodes follow the hunting grounds they stand on.
function WorldAtlas.shows(
	kind: string,
	id: string,
	mapId: string,
	x: number,
	z: number,
	found: { [string]: boolean }
): boolean
	if not WorldLayout.isOpen(mapId) or found[WorldAtlas.mapKey(mapId)] then
		return true
	elseif kind == "cave" then
		return WorldAtlas.caveFind(id, found) == nil
	elseif kind ~= "monster" and kind ~= "node" then
		local key = `{kind}:{id}`
		for _, mark in WorldAtlas.marks() do
			if mark.key == key then
				return WorldAtlas.known(mark, found)
			end
		end
		return true
	end
	local wx, wz = WorldMapView.toWorld(mapId, x, z)
	if not wx or not wz then
		return true
	end
	local on = false
	for _, mark in WorldAtlas.marks() do
		local r = if mark.kind == "area" then mark.rect else nil
		if r and wx >= r[1] and wx <= r[3] and wz >= r[2] and wz <= r[4] then
			if WorldAtlas.known(mark, found) then
				return true
			end
			on = true
		end
	end
	return not on
end

-- The marks the character has still to find: the server keeps this short list per player and looks through it only.
function WorldAtlas.unfound(found: { [string]: boolean }): { Mark }
	local out: { Mark } = {}
	for _, mark in WorldAtlas.marks() do
		if not WorldAtlas.known(mark, found) then
			table.insert(out, mark)
		end
	end
	return out
end

-- The keys of the places a character standing at the world point finds there for the first time. `among`: a list of
-- `unfound` to look through instead of every mark.
function WorldAtlas.finds(x: number, z: number, found: { [string]: boolean }, among: { Mark }?): { string }
	local out: { string } = {}
	for _, mark in among or WorldAtlas.marks() do
		local r = if mark.kind == "area" then mark.rect else nil
		local on = r ~= nil and x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4]
		if on or (mark.x - x) ^ 2 + (mark.z - z) ^ 2 <= WorldAtlas.NEAR ^ 2 then
			if not WorldAtlas.known(mark, found) then
				table.insert(out, mark.key)
			end
		end
	end
	return out
end

-- The key a character inside the cave finds there for the first time: the cave's way in, which is the boss's mark for
-- the last cave of a region (as in `collect`). nil: known already, or not a cave.
function WorldAtlas.caveFind(mapId: string, found: { [string]: boolean }): string?
	local cave = Areas.caves.get(mapId)
	if not cave or found[WorldAtlas.mapKey(cave.region)] then
		return nil
	end
	local boss = if cave.boss then Bosses.forRegion(cave.region) else nil
	local key = if boss then `boss:{boss.id}` else `cave:{cave.id}`
	return if found[key] then nil else key
end

-- foundPlaces of a character saved before places were remembered, from its visitedMaps: every place of the lands it
-- has been to, and the way in of a cave it has been in without its land.
function WorldAtlas.fromVisited(visited: { [string]: boolean }): { [string]: boolean }
	local found: { [string]: boolean } = {}
	for mapId, been in visited do
		if been == true and WorldLayout.isOpen(mapId) then
			found[WorldAtlas.mapKey(mapId)] = true
		end
	end
	for mapId, been in visited do
		local key = if been == true then WorldAtlas.caveFind(mapId, found) else nil
		if key then
			found[key] = true
		end
	end
	return found
end

-- Placement ---------------------------------------------------------------------------------------------------------

export type View = {
	scale: number, -- screen pixels per stud
	x: number, -- world point in the view's middle
	z: number,
	w: number, -- the view, screen pixels
	h: number,
	width: ((text: string, size: number) -> number)?, -- width of a line of text
	level: number?, -- the character's: hunting grounds made for it come first
	panels: { Box }?, -- the window's buttons and panels over the view: no name under them
}
-- centre, screen pixels
export type Label = {
	x: number,
	y: number,
	w: number,
	h: number,
	size: number,
	name: string,
	sub: string?,
}
export type Shown = {
	mark: Mark,
	x: number, -- the icon's centre on screen (the true place)
	y: number,
	icon: number?, -- the plate's size, nil: a name alone
	pill: { w: number, text: string }?, -- a hunting ground's plate: its levels, this wide (`icon` is its height)
	best: boolean?, -- the hunting ground to go to first (`best`)
	label: Label?,
	more: { Mark }?, -- marks folded into this one (a badge with their number)
}

export type Box = { x0: number, y0: number, x1: number, y1: number }

local function free(boxes: { Box }, box: Box, from: number?): boolean
	for i = from or 1, #boxes do
		local b = boxes[i]
		if box.x0 < b.x1 and box.x1 > b.x0 and box.y0 < b.y1 and box.y1 > b.y0 then
			return false
		end
	end
	return true
end

local function boxAt(x: number, y: number, w: number, h: number): Box
	local gap = WorldAtlas.GAP
	return { x0 = x - w / 2 - gap, y0 = y - h / 2 - gap, x1 = x + w / 2 + gap, y1 = y + h / 2 + gap }
end

-- Text size of a name by kind and closeness.
local function textSize(mark: Mark, tier: number): number
	if mark.kind == "land" then
		return if tier == 1 then 24 elseif tier == 2 then 26 else 0
	elseif mark.kind == "city" then
		return if tier == 2 then 26 else 22
	elseif mark.kind == "sub" then
		return if tier == 2 then 18 else 0
	end
	return 15
end

-- Where a land's name reads best (studs from its middle): open ground, off its mountains and its places.
local TITLES: { [string]: { { number } } } = table.freeze({
	meadows = { { -1000, 640 }, { 80, -700 } },
	ashen = { { 900, 520 }, { 883, 700 } },
	frostpeak = { { -780, -560 }, { -330, -640 } },
	coast = { { 60, 620 } },
	oldwood = { { 0, 200 } },
	emberlands = { { 259, 197 } },
	rimewilds = { { 119, 298 } },
	city = { { 0, -640 }, { 0, -380 } },
}) :: any

local CITY_TITLE = table.freeze({ -560, -760, 560, -240 }) -- studs: the strip the city's name stands in from the middle on
local CITY_WALLS = 1000 -- studs: the square a name keeps out of (its walls' ring is 1120 across, with free corners)
local CITY_RECTS = table.freeze({ CITY_TITLE, table.freeze({ -500, -500, 500, 500 }) }) -- where the city's name may stand

-- The ground the painted places stand on (the world's Blender models), world studs: a land's name keeps off them where
-- it has room elsewhere.
local drawn: { Box }? = nil
local function drawings(): { Box }
	local known = drawn
	if known then
		return known
	end
	local out: { Box } = {}
	for _, entry in WorldModels.active() do
		local box: Box = { x0 = math.huge, y0 = math.huge, x1 = -math.huge, y1 = -math.huge }
		for _, part in WorldModels.footprint(entry.geo, entry.place) do
			for _, p in part.pts do
				box.x0, box.y0 = math.min(box.x0, p[1]), math.min(box.y0, p[2])
				box.x1, box.y1 = math.max(box.x1, p[1]), math.max(box.y1, p[2])
			end
		end
		if box.x0 < box.x1 then
			table.insert(out, box)
		end
	end
	drawn = out
	return out
end

-- Spots of a land's name inside its ground, the middle first (shares of its half sides).
local GROUND_SPOTS = table.freeze({
	{ 0, 0 },
	{ 0, -0.35 },
	{ 0, 0.35 },
	{ 0, -0.62 },
	{ 0, 0.62 },
	{ -0.35, -0.2 },
	{ 0.35, -0.2 },
	{ -0.35, 0.3 },
	{ 0.35, 0.3 },
	{ 0, -0.82 },
	{ 0, 0.82 },
	{ -0.45, -0.6 },
	{ 0.45, -0.6 },
	{ -0.45, 0.6 },
	{ 0.45, 0.6 },
})

local PILL, PILL_FAR, PILL_TEXT = 26, 20, 0.62 -- the height of a hunting ground's plate, and its text's share of it
WorldAtlas.PILL_TEXT = PILL_TEXT
local PILL_BEST = 1.3 -- and how much larger the one to go to first is

-- The icon's size of a mark at a tier.
local function iconSize(mark: Mark, tier: number): number?
	if mark.kind == "land" or mark.kind == "sub" then
		return nil
	elseif mark.kind == "city" then
		-- from the middle on the walls and streets say it: only the name stays, over the north wall
		return if tier == 1 then 40 else nil
	elseif mark.kind == "npc" then
		return 24
	elseif mark.kind == "node" then
		return 20
	elseif mark.kind == "area" and not mark.party then
		return if tier == 1 then PILL_FAR else PILL
	end
	return WorldAtlas.ICON[tier]
end

-- Where a place's icon may stand when its true point is taken: one step round it, then two (icon sizes).
local STEPS = table.freeze({ 0, 0.5, 0.9 })
local AROUND = 8

-- The marks a view shows, with their names placed: the heavier first, no icon or name over another. A place keeps its
-- icon and its name together: when its point is taken it steps aside by up to STEPS[3] icons, and one that finds no
-- room for both waits for a closer zoom. An NPC (its name on hover) folds into the nearest NPC. `nameOf` gives the
-- name (and an optional second line) in the player's language.
function WorldAtlas.layout(
	marks: { Mark },
	view: View,
	nameOf: (mark: Mark) -> (string, string?),
	taken: { Box }?
): { Shown }
	local tier = WorldAtlas.tierAt(view.scale)
	local best = WorldAtlas.best(view.level)
	local widthOf = view.width or MapMarkers.textWidth
	-- from the middle on a land's own name comes after the places in it
	local function rank(mark: Mark): number
		if tier >= 2 and mark.kind == "land" then
			return WEIGHT["pass" :: Kind] - 1
		elseif mark.kind == "boss" or mark.kind == "worldboss" then
			return mark.weight -- first of a land's places: its level shows nowhere else
		elseif mark == best then
			return WEIGHT["city" :: Kind] - 1
		elseif WorldAtlas.good(mark, view.level) then
			-- before a group's ground; from afar before the lands' names, which have more places to go
			return if tier == 1 then WEIGHT["land" :: Kind] + 5 else mark.weight + 7
		elseif mark.kind == "area" and view.level and mark.lv and view.level > mark.lv[2] + 5 then
			return WEIGHT["pass" :: Kind] -- long outgrown: named only where nothing else wants the room
		end
		return mark.weight
	end
	local order: { Mark } = {}
	for _, mark in marks do
		if (mark.tier <= tier or WorldAtlas.good(mark, view.level)) and textSize(mark, tier) > 0 then
			table.insert(order, mark)
		end
	end
	table.sort(order, function(a, b): boolean
		if rank(a) ~= rank(b) then
			return rank(a) > rank(b)
		end
		return a.key < b.key
	end)
	local boxes: { Box } = if taken then table.clone(taken) else {}
	local out: { Shown } = {}
	local function screen(x: number, z: number): (number, number)
		return (x - view.x) * view.scale + view.w / 2, (z - view.z) * view.scale + view.h / 2
	end
	local function inside(box: Box): boolean
		local m = WorldAtlas.EDGE
		return box.x0 >= m
			and box.y0 >= m
			and box.x1 <= view.w - m
			and box.y1 <= view.h - m
			and free(view.panels or {}, box)
	end
	local art: { Box } = {} -- the painted places in the view, on screen
	if tier > 1 then
		for _, place in drawings() do
			local ax, ay = screen(place.x0, place.y0)
			local bx, by = screen(place.x1, place.y1)
			if bx > 0 and by > 0 and ax < view.w and ay < view.h then
				table.insert(art, { x0 = ax, y0 = ay, x1 = bx, y1 = by })
			end
		end
	end
	-- no land's name lies over the city: under MIASTO it would read as the city's own second line
	local cx, cy = screen(0, 0)
	local city = boxAt(cx, cy, CITY_WALLS * view.scale, CITY_WALLS * view.scale)
	local points: { { mark: Mark, box: Box } } = {}
	for _, mark in order do
		if mark.named and iconSize(mark, tier) then
			local x, y = screen(mark.x, mark.z)
			table.insert(points, { mark = mark, box = boxAt(x, y, 22, 22) })
		end
	end
	local names, most = 0, math.max(5, math.floor(view.w * view.h / WorldAtlas.ROOM))
	for _, mark in order do
		local x, y = screen(mark.x, mark.z)
		local size = iconSize(mark, tier)
		local label: Label? = nil
		local w, h = 0, 0
		local pill: { w: number, text: string }? = nil
		if size and mark.kind == "area" and not mark.party and mark.lv then
			if mark == best then
				size = math.floor(size * PILL_BEST)
			end
			local text = `{mark.lv[1]}–{mark.lv[2]}`
			pill = { w = math.ceil(widthOf(text, math.floor(size * PILL_TEXT)) + size * 0.62), text = text }
		end
		if mark.named and (not size or names < most) and (mark.tier <= tier or mark == best) then
			local name, sub = nameOf(mark)
			if pill then
				sub = nil -- its levels stand on the plate
			end
			local text = textSize(mark, tier)
			if mark.kind == "land" and tier == 1 and (view.scale < 0.09 or view.h < 400) then
				text = math.floor(text * (if view.scale < 0.05 then 0.62 else 0.74)) -- the whole world in view: the lands are small, so are their names
			end
			local subSize = math.max(13, math.floor(text * 0.66))
			w, h = widthOf(name, text), text * 1.1
			if sub then
				w, h = math.max(w, widthOf(sub, subSize)), h + subSize * 1.15 + WorldAtlas.LINE
			end
			label = { x = 0, y = 0, w = w, h = h, size = text, name = name, sub = sub }
		end
		if not size then
			if not label then
				continue
			end
			-- the name of a ground stands in the part of it the view shows; the city's over its north wall, and when the
			-- view has no room there, anywhere inside the walls (closer by the streets say it)
			local best: { number }? = nil
			local rects: { any } = { mark.rect }
			if mark.kind == "city" then
				rects = if tier == 2 then CITY_RECTS else { CITY_TITLE }
			end
			for _, rect in rects do
				local x0, y0 = screen(rect[1], rect[2])
				local x1, y1 = screen(rect[3], rect[4])
				x0, y0, x1, y1 = math.max(x0, 0), math.max(y0, 0), math.min(x1, view.w), math.min(y1, view.h)
				if best or x1 - x0 < w * 0.6 or y1 - y0 < h * 1.4 then
					continue
				end
				-- a land's own spot first (its open ground), then the shares of what the view shows of it
				local spots: { { number } } = {}
				for _, title in (TITLES[mark.id] or {}) :: { { number } } do
					local tx, ty = screen(mark.x + title[1], mark.z + title[2])
					table.insert(spots, { tx, ty })
				end
				if mark.kind == "sub" and #spots == 0 then
					spots = { { x, y } } -- a small land's name has one place only
				end
				for _, spot in (if mark.kind == "sub" then {} else GROUND_SPOTS) :: { { number } } do
					local lx, ly = (x0 + x1) / 2 + spot[1] * (x1 - x0) / 2, (y0 + y1) / 2 + spot[2] * (y1 - y0 - h) / 2
					table.insert(spots, { lx, ly })
				end
				-- and at last anywhere in it: a land that fills the view is never without its name
				for row = if mark.kind == "sub" then 5 else -4, 4 do
					for column = -4, 4 do
						table.insert(spots, {
							(x0 + x1) / 2 + column / 4 * math.max(x1 - x0 - w, 0) / 2,
							(y0 + y1) / 2 + row / 4 * math.max(y1 - y0 - h, 0) / 2,
						})
					end
				end
				for _, spot in spots do
					local box = boxAt(spot[1], spot[2], w, h)
					if inside(box) and free(boxes, box) and (mark.kind == "city" or free({ city }, box)) then
						best = best or spot
						if free(art, box) then
							best = spot
							break
						end
					end
				end
			end
			if best then
				label.x, label.y = best[1], best[2]
				table.insert(boxes, boxAt(best[1], best[2], w, h))
				table.insert(out, { mark = mark, x = x, y = y, label = label })
				names += 1
			end
			continue
		end
		local cut = (size or 0) / 2 -- an icon the edge would cut waits until it is whole
		if x < cut or y < cut or x > view.w - cut or y > view.h - cut then
			continue
		end
		-- a name keeps off the other places' own spots: over one of them it would name the wrong place
		local function astray(box: Box): boolean
			for _, spot in points do
				if spot.mark ~= mark and not free({ spot.box }, box) then
					return true
				end
			end
			return false
		end
		local placed: Shown? = nil
		local function place(label: Label?, from: number?)
			for ring, step in STEPS do
				for turn = 0, if ring == 1 then 0 else AROUND - 1 do
					if placed or ((mark.kind == "npc" or mark.kind == "node") and ring > 1) then
						break
					end
					local a = turn * 2 * math.pi / AROUND
					local ix, iy = x + math.cos(a) * size * step, y + math.sin(a) * size * step
					local wide = if pill then pill.w else size
					local icon = boxAt(ix, iy, wide, size)
					if not free(boxes, icon) then
						continue
					elseif not label then
						if pill and not inside(icon) then
							continue -- half a number says nothing
						end
						placed = { mark = mark, x = ix, y = iy, icon = size, pill = pill, best = mark == best }
						table.insert(boxes, icon)
						break
					elseif not inside(icon) then
						continue -- cut by the view's edge: a name beside it would hang in the air
					end
					local r = size / 2 + WorldAtlas.GAP
					local side = wide / 2 + WorldAtlas.GAP + 10
					-- a hunting ground reads from the top: its name, then its levels
					local first = if pill then -1 else 1
					for _, spot in
						{
							{ ix, iy + first * (r + h / 2) },
							{ ix, iy - first * (r + h / 2) },
							{ ix + side + w / 2, iy },
							{ ix - side - w / 2, iy },
						}
					do
						-- by the view's side a name over or under its icon moves in from the edge, still touching the icon
						local nx = spot[1]
						if nx == ix then
							local room = WorldAtlas.EDGE + WorldAtlas.GAP + w / 2
							local moved =
								math.clamp(nx, math.min(room, view.w / 2), math.max(view.w - room, view.w / 2))
							nx = if math.abs(moved - nx) <= w / 2 then moved else nx
						end
						local box = boxAt(nx, spot[2], w, h)
						if inside(box) and free(boxes, box, from) and not astray(box) then
							label.x, label.y = nx, spot[2]
							placed = {
								mark = mark,
								x = ix,
								y = iy,
								icon = size,
								pill = pill,
								best = mark == best,
								label = label,
							}
							table.insert(boxes, icon)
							table.insert(boxes, box)
							break
						end
					end
				end
			end
		end
		place(label)
		if
			not placed
			and label
			and (mark.kind == "boss" or mark.kind == "worldboss" or mark.kind == "area" and rank(mark) > mark.weight)
		then
			place(label, #(taken or {}) + 1) -- a boss or a ground of the character's level is named even over the way's dots
		end
		if not placed and label then
			place(nil) -- no room for the name: the icon alone still says that something is here
		end
		if placed then
			table.insert(out, placed)
			names += if (placed :: Shown).label then 1 else 0
		elseif mark.kind == "npc" then
			local near: Shown? = nil
			local best = (size * 3) ^ 2
			for _, other in out do
				local d = (other.x - x) ^ 2 + (other.y - y) ^ 2
				if other.mark.kind == "npc" and d < best then
					near, best = other, d
				end
			end
			if near then
				local more = near.more or {}
				table.insert(more, mark)
				near.more = more
			end
		end
	end
	return out
end

return WorldAtlas
