--!strict
-- Where things are in the world (S37, docs/WIKI.md §5): the map search index of the game (mapsearch.json, built by
-- Logic/MapSearch in each language with test vectors), the place of a quest objective (`where`, through the game's
-- AreaAdvice), the route from the city to every map (MapRoute.path), the monster groups of every map (Data/Spawns),
-- the gathering placements (S45: `nodes()` of a region's Logic/WorldGen generator, the Meadows and Duskwood; the
-- other regions from the text of their server layouts) and the colours of the map sketch (src/client/UI/MapSketch.luau read as text). Pure: file texts come in
-- through ctx.readText.

local AreaAdvice = require("../../src/shared/Logic/AreaAdvice")
local Areas = require("../../src/shared/Data/Areas")
local Bosses = require("../../src/shared/Data/Bosses")
local Clean = require("./Clean")
local Locale = require("../../src/shared/Util/Locale")
local MapRoute = require("../../src/shared/Logic/MapRoute")
local MapSearch = require("../../src/shared/Logic/MapSearch")
local Maps = require("../../src/shared/Data/Maps")
local Npcs = require("../../src/shared/Data/Npcs")
local Schema = require("./Schema")
local Spawns = require("../../src/shared/Data/Spawns")
local WorldGen = require("../../src/shared/Logic/WorldGen")

local S = Schema
local arr, map, rec = S.arr, S.map, S.rec

local Places = {}

-- the first four in the order of Data/Quests objectives' `region` (1..4), then the coast (no region number)
Places.REGION_MAPS = { "meadows", "duskwood", "ashen", "frostpeak", "coast" }

-- Map search queries checked by the wiki's TypeScript copy of MapSearch (same results, same order).
Places.QUERIES = {
	{ lang = "pl", q = "laki" },
	{ lang = "pl", q = "kowal" },
	{ lang = "pl", q = "wilk" },
	{ lang = "pl", q = "grimrok" },
	{ lang = "pl", q = "jaskinia" },
	{ lang = "pl", q = "poczta" },
	{ lang = "pl", q = "gob" },
	{ lang = "pl", q = "szary wilk" },
	{ lang = "pl", q = "bór" },
	{ lang = "pl", q = "krypta" },
	{ lang = "en", q = "meadow" },
	{ lang = "en", q = "smith" },
}

local Entry = rec("MapSearchEntry", {
	kind = "string",
	id = "string",
	map = "ref:maps",
	x = "number",
	z = "number",
	texts = arr("string"),
})

S.file(
	"mapsearch",
	rec("MapSearchFile", {
		limit = "int",
		pl = arr(Entry),
		en = arr(Entry),
		vectors = arr(rec("MapSearchVector", { lang = "string", query = "string", results = arr("string") })),
	})
)

Places.Where = rec("PlaceRef", {
	map = "ref:maps",
	["area?"] = "ref:areas",
	["cave?"] = "ref:caves",
	["npc?"] = "ref:npcs",
})

Places.Group = rec("SpawnGroup", {
	id = "string",
	x = "number",
	z = "number",
	variant = "string",
	kinds = arr("ref:monsters"),
	count = "int",
	levelMin = "int",
	levelMax = "int",
	respawnMin = "number",
	respawnMax = "number",
	["area?"] = "string",
})

Places.Placement = rec("GatherPlacement", {
	kind = "string",
	n = "int",
	["rect?"] = arr("number"),
	["x?"] = "number",
	["z?"] = "number",
})

local function round1(v: number): number
	return math.floor(v * 10 + 0.5) / 10
end

-- 2026-12-22: a person in a land behind the city (Data/Lands: the Mill Village's wagoner) stands off the picture of their
-- map: the pin goes to the picture's edge on that side. Everyone else keeps their place.
local EDGE = 24
function Places.onPicture(mapId: string, x: number, z: number): (number, number)
	local map = Maps.get(mapId)
	if not map or (math.abs(x) <= map.size.x / 2 and math.abs(z) <= map.size.z / 2) then
		return x, z
	end
	local hx, hz = map.size.x / 2 - EDGE, map.size.z / 2 - EDGE
	return math.clamp(x, -hx, hx), math.clamp(z, -hz, hz)
end

-- Map search ------------------------------------------------------------------------------------------------------

local function translator(lang: string): MapSearch.Translate
	return function(key: string): string
		return Locale.T(key, nil, lang)
	end
end

function Places.mapsearch(_ctx: any): any
	local out: any = { limit = MapSearch.LIMIT, vectors = {} }
	local indexes = {}
	for _, lang in { "pl", "en" } do
		local index = MapSearch.build(translator(lang))
		-- S103: NPCs hidden from the wiki (wiki = false; none since S109) stay out of the search, the vectors
		-- below run on the same filtered index
		local kept = {}
		for _, item in index.entries do
			local npc = if item.entry.kind == "npc" then Npcs.get(item.entry.id) else nil
			if not (npc and npc.wiki == false) then
				table.insert(kept, item)
			end
		end
		index.entries = kept
		indexes[lang] = index
		local list = {}
		for _, item in index.entries do
			local e = item.entry
			local px, pz = Places.onPicture(e.map, e.x, e.z)
			table.insert(list, {
				kind = e.kind,
				id = e.id,
				map = e.map,
				x = round1(px),
				z = round1(pz),
				texts = table.clone(e.texts),
			})
		end
		out[lang] = list
	end
	for _, v in Places.QUERIES do
		local results = {}
		for _, r in MapSearch.search(indexes[v.lang], v.q) do
			table.insert(results, `{r.kind}:{r.id}`)
		end
		table.insert(out.vectors, { lang = v.lang, query = v.q, results = results })
	end
	return out
end

-- Quest objectives ------------------------------------------------------------------------------------------------

local function caveRef(kind: string): any?
	local cave = AreaAdvice.caveFor(kind)
	return if cave then { map = cave.id, cave = cave.id } else nil
end

-- Where an objective is done ({ map, area?, cave?, npc? }), or nil when it is not tied to a place (equip, learn...).
function Places.objectiveWhere(o: any, level: number, turnIn: string?): any?
	local t = o.type
	if t == "kill" or t == "collect" then
		if o.area then
			local area, mapId = Areas.areaById(o.area)
			if area and mapId then
				return { map = mapId, area = area.id }
			end
		end
		if o.monster then
			if o.variant == "elite" or o.variant == "elite2" then
				local ref = caveRef(o.monster)
				if ref then
					return ref
				end
			end
			local area, mapId = AreaAdvice.forKind(o.monster, level)
			if area and mapId then
				return { map = mapId, area = area.id }
			end
			return caveRef(o.monster)
		end
		if o.region and Places.REGION_MAPS[o.region] then
			return { map = Places.REGION_MAPS[o.region] }
		end
	elseif t == "reach" and o.map then
		return { map = o.map }
	elseif t == "boss" then
		local boss = Bosses.get(o.boss or "")
		if boss then
			return { map = `dungeon_{boss.region}` }
		end
	elseif t == "talk" or t == "deliver" then
		local npc = Npcs.get(o.npc or turnIn or "")
		if npc then
			return { map = npc.map, npc = npc.id }
		end
	elseif t == "use" then
		local id = o.anchor or (o.anchors and o.anchors[1])
		local _, mapId = Areas.anchorById(id or "")
		if mapId then
			return { map = mapId }
		end
	end
	return nil
end

-- Maps -------------------------------------------------------------------------------------------------------------

function Places.route(mapId: string): { string }?
	return MapRoute.path("city", mapId)
end

-- Monster groups of every map (regions and caves), as Data/Spawns builds them.
function Places.groups(): { [string]: { any } }
	local out = {}
	for _, mapId in Clean.keys(Spawns.byMap) do
		local list = {}
		local size = (Maps.get(mapId) :: any).size
		for _, s in Spawns.byMap[mapId] do
			-- 2026-12-17 (one world): the groups inside the tunnel ways stand under the rims, and the passes' guards
			-- beyond the map's square: both off the map's picture
			local outside = math.abs(s.position.x) > size.x / 2 or math.abs(s.position.z) > size.z / 2
			if (s :: any).tunnel ~= nil or outside then
				continue
			end
			local kinds, seen = {}, {}
			for _, k in (s.choices or s.members or { s.monster }) :: { string } do
				if not seen[k] then
					seen[k] = true
					table.insert(kinds, k)
				end
			end
			table.insert(list, {
				id = s.id,
				x = round1(s.position.x),
				z = round1(s.position.z),
				variant = s.variant,
				kinds = kinds,
				count = s.count,
				levelMin = s.level.min,
				levelMax = s.level.max,
				respawnMin = s.respawn.min,
				respawnMax = s.respawn.max,
				area = s.areaId,
			})
		end
		out[mapId] = list
	end
	return out
end

-- Gathering --------------------------------------------------------------------------------------------------------

Places.LAYOUT_DIR = "src/server/World/Layouts"

-- Placements from the text of a region layout: Build.scatterNodes(ctx, "<kind>", n, { x1, z1, x2, z2 } ...) is a
-- rectangle where n nodes grow, Build.node(ctx, "<kind>", x, z) one point (a fishing spot).
function Places.parseLayout(text: string): { any }
	local out = {}
	local num = "(%-?[%d%.]+)"
	local scatter = 'Build%.scatterNodes%(ctx,%s*"([%w_]+)",%s*(%d+),%s*{%s*'
		.. num
		.. ",%s*"
		.. num
		.. ",%s*"
		.. num
		.. ",%s*"
		.. num
		.. "%s*}"
	for kind, n, x1, z1, x2, z2 in string.gmatch(text, scatter) do
		table.insert(out, {
			kind = kind,
			n = tonumber(n),
			rect = { tonumber(x1), tonumber(z1), tonumber(x2), tonumber(z2) },
		})
	end
	for kind, x, z in string.gmatch(text, 'Build%.node%(ctx,%s*"([%w_]+)",%s*' .. num .. ",%s*" .. num .. "%s*%)") do
		table.insert(out, { kind = kind, n = 1, x = tonumber(x), z = tonumber(z) })
	end
	return out
end

-- Placements per region map; `readText(path)` gives a layout's text (nil = unknown, the map gets no placements).
function Places.gather(readText: ((path: string) -> string?)?, warnings: { string }): { [string]: { any } }
	local out = {}
	for _, mapId in Places.REGION_MAPS do
		local list = {}
		local gen = WorldGen.get(mapId)
		if gen then
			for _, node in gen.nodes() do
				-- (2026-12-25: a node on one of the map's lands is off the picture, like the lands' people)
				local x, z = Places.onPicture(mapId, node.x, node.z)
				table.insert(list, { kind = node.kind, n = 1, x = round1(x), z = round1(z) })
			end
		else
			local text = readText and readText(`{Places.LAYOUT_DIR}/{mapId}.luau`)
			if text then
				list = Places.parseLayout(text)
			end
		end
		if #list == 0 then
			table.insert(warnings, `gather: no placements found for {mapId}`)
		end
		out[mapId] = list
	end
	return out
end

-- Map sketch colours ----------------------------------------------------------------------------------------------

-- `--vw-map-bg-<biome>` from BACKGROUND and `--vw-map-<kind>` from COLORS of UI/MapSketch.luau ("ground:Sand" ->
-- ground-sand), sorted. Empty without the text (map.css has fallbacks).
function Places.sketchColors(text: string?, warnings: { string }): { { name: string, hex: string } }
	local out = {}
	if not text then
		table.insert(warnings, "MapSketch.luau not read: map colours fall back to map.css")
		return out
	end
	local bg = string.match(text, "local BACKGROUND[^=]*=%s*(%b{})")
	local colors = string.match(text, "local COLORS[^=]*=%s*(%b{})")
	if not bg or not colors then
		table.insert(warnings, "MapSketch.luau: BACKGROUND / COLORS not found, map colours fall back to map.css")
		return out
	end
	for name, hex in string.gmatch(bg, '([%w_]+)%s*=%s*"(#%x%x%x%x%x%x)"') do
		table.insert(out, { name = `bg-{string.lower(name)}`, hex = string.upper(hex) })
	end
	for line in string.gmatch(colors, "[^\n]+") do
		local name, hex = string.match(line, '^%s*%[?"?([%w_:]+)"?%]?%s*=%s*{%s*color%s*=%s*"(#%x%x%x%x%x%x)"')
		if name and hex then
			local token = string.gsub(string.gsub(name, "[:_]", "-"), "(%l)(%u)", "%1-%2")
			table.insert(out, { name = string.lower(token), hex = string.upper(hex) })
		end
	end
	table.sort(out, function(a, b)
		return a.name < b.name
	end)
	return out
end

-- 2026-12-09: the sketch kinds that are shapes of the land itself (LAND of UI/MapSketch.luau, plus every
-- "ground:<Material>"): over a relief picture the game's map draws only the rest (MapSketch.overRelief), and so do the
-- wiki's region maps. Nil without the text or the table (the maps then draw every shape, as before the reliefs).
function Places.sketchLand(text: string?, warnings: { string }): { [string]: boolean }?
	local land = if text then string.match(text, "local LAND[^=]*=%s*(%b{})") else nil
	if not land then
		table.insert(warnings, "MapSketch.luau: LAND not found, region maps draw every sketch shape over the relief")
		return nil
	end
	local out: { [string]: boolean } = {}
	for name in string.gmatch(land, '%[?"?([%w_:]+)"?%]?%s*=%s*true') do
		out[name] = true
	end
	return out
end

-- Whether a sketch shape of kind `kind` is a shape of the land (see sketchLand).
function Places.isLand(land: { [string]: boolean }, kind: string): boolean
	return land[kind] == true or string.sub(kind, 1, 7) == "ground:"
end

return Places
