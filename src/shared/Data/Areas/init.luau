--!strict
-- Named monster areas, roads and cave entrances per region map, and the caves (S19). See Areas/Types.
--
-- 2026-12-25, hunting grounds on the lands round the city (Data/Lands/<land>.areas, land-relative): this module is the one
-- place that turns them into the coordinates of the map they belong to (the Meadows' lands: meadows-relative = world -
-- (1608, 0)). So for a map with lands:
--   * `byMap[map]`: the map as its players know it: `areas`, `lairs`, `questAnchors`, `npcSpots` and `sites` of its square
--     AND of its lands (the square's first; a name both have is the square's). A point of it may lie outside the map's
--     square: Logic/MapTerrain answers for the lands' ground too. Its roads, lakes, streams, avoid, caves are the square's;
--   * `square[map]`: the square alone, as Data/Areas/<map> writes it: the terrain, the generators, the layout;
--   * `lands[land]`: a land's whole record (roads, lakes, streams, avoid, areas...) in map coordinates;
--   * `groundOf(def, area)` / `groundAt(def, x, z)`: the record whose roads and waters lie round a ground / a point.

local Absorbed = require("@self/Absorbed")
local CavePlan = require("../Logic/CavePlan")
local Caves = require("@self/Caves")
local LandDefs = require("./LandDefs")
local Lands = require("./Lands")
local Types = require("@self/Types")
local WorldLayout = require("./WorldLayout")

export type Area = Types.Area
export type MapAreas = Types.MapAreas
export type Cave = Types.Cave
export type Road = Types.Road
export type CaveEntrance = Types.CaveEntrance
export type Stream = Types.Stream
export type NpcSpot = Types.NpcSpot
export type QuestAnchor = Types.QuestAnchor
export type Site = Types.Site
export type Lair = Types.Lair

local square: { [string]: Types.MapAreas } = {
	meadows = require("@self/meadows"),
	duskwood = require("@self/duskwood"),
	ashen = require("@self/ashen"),
	frostpeak = require("@self/frostpeak"),
	coast = require("@self/coast"), -- Wybrzeże Mgieł (PLAN §2 v3)
}

-- The lands' grounds in map coordinates --------------------------------------------------------------------------

type Point = { x: number, z: number }

local function points(list: { number }, dx: number, dz: number): { number }
	local out = table.create(#list)
	for i, v in list do
		out[i] = v + (if i % 2 == 1 then dx else dz)
	end
	return out
end

-- A copy of a record with x and z, moved.
local function moved<T>(record: T, dx: number, dz: number): T
	local copy: any = table.clone(record :: any)
	copy.x += dx
	copy.z += dz
	return copy
end

local function movedAll<T>(list: { T }?, dx: number, dz: number): { T }
	local out = {}
	for _, record in (list or {}) :: { T } do
		table.insert(out, moved(record, dx, dz))
	end
	return out
end

local function movedNamed<T>(list: { [string]: T }?, dx: number, dz: number): { [string]: T }
	local out: { [string]: T } = {}
	for name, record in (list or {}) :: { [string]: T } do
		out[name] = moved(record, dx, dz)
	end
	return out
end

local function movedArea(area: Types.Area, land: string, dx: number, dz: number): Types.Area
	local copy = table.clone(area)
	copy.land = land
	copy.rect = points(area.rect, dx, dz)
	copy.landmark = if area.landmark then moved(area.landmark, dx, dz) else nil
	copy.foe = if area.foe then moved(area.foe, dx, dz) else nil
	copy.arrive = if area.arrive then moved(area.arrive, dx, dz) else nil
	if area.party then
		local party = table.clone(area.party)
		party.courtyards = movedAll(party.courtyards, dx, dz)
		party.elite = moved(party.elite, dx, dz)
		copy.party = party
	end
	return copy
end

-- The record of a land moved into its map's coordinates.
local function movedLand(land: Lands.Land, def: Types.MapAreas, dx: number, dz: number): Types.MapAreas
	local areas: { Types.Area } = {}
	for _, area in def.areas do
		table.insert(areas, movedArea(area, land.id, dx, dz))
	end
	local function lines<T>(list: { T }?): { T }
		local out = {}
		for _, line in (list or {}) :: { T } do
			local copy: any = table.clone(line :: any)
			copy.points = points(copy.points, dx, dz)
			if copy.shallows then
				copy.shallows = movedAll(copy.shallows, dx, dz)
			end
			table.insert(out, copy)
		end
		return out
	end
	return {
		map = land.map,
		roads = lines(def.roads),
		lakes = movedAll(def.lakes, dx, dz),
		avoid = movedAll(def.avoid, dx, dz),
		peace = if def.peace then movedAll(def.peace, dx, dz) else nil,
		caves = {}, -- (a cave's mouth stands on a map's own square: Data/Portals, Logic/CaveTunnel)
		areas = areas,
		streams = lines(def.streams),
		npcSpots = movedNamed(def.npcSpots, dx, dz),
		questAnchors = movedAll(def.questAnchors, dx, dz),
		sites = movedNamed(def.sites, dx, dz),
		lairs = movedAll(def.lairs, dx, dz),
	}
end

local lands: { [string]: Types.MapAreas } = {}
local byMap: { [string]: Types.MapAreas } = table.clone(square)

local function append<T>(own: { T }?, more: { T }?): { T }
	local out = table.clone((own or {}) :: { T })
	for _, item in (more or {}) :: { T } do
		table.insert(out, item)
	end
	return out
end

local function named<T>(own: { [string]: T }?, more: { [string]: T }?): { [string]: T }
	local out = table.clone((more or {}) :: { [string]: T })
	for name, item in (own or {}) :: { [string]: T } do
		out[name] = item
	end
	return out
end

for _, land in Lands.list do
	local data, origin, own = LandDefs[land.id], WorldLayout.offset(land.map), byMap[land.map]
	if not data or not origin or not own then
		continue
	end
	local def = movedLand(land, data.areas, land.x - origin.x, land.z - origin.z)
	lands[land.id] = def
	local whole = table.clone(own)
	whole.areas = append(own.areas, def.areas)
	whole.lairs = append(own.lairs, def.lairs)
	whole.questAnchors = append(own.questAnchors, def.questAnchors)
	whole.npcSpots = named(own.npcSpots, def.npcSpots)
	whole.sites = named(own.sites, def.sites)
	byMap[land.map] = whole
end

-- The record whose roads, waters and kept-off places lie round `area` of the map record `def` (the area's land, else `def`).
local function groundOf(def: Types.MapAreas, area: Types.Area): Types.MapAreas
	local own = if area.land then lands[area.land] else nil
	return own or def
end

-- The same for a map-relative point of `def`: the land of its map under the point, else `def`.
local function groundAt(def: Types.MapAreas, x: number, z: number): Types.MapAreas
	local origin = WorldLayout.offset(def.map)
	if not origin then
		return def
	end
	for _, land in Lands.list do
		if
			land.map == def.map
			and math.abs(origin.x + x - land.x) <= land.hx
			and math.abs(origin.z + z - land.z) <= land.hz
		then
			return lands[land.id] or def
		end
	end
	return def
end

-- Entrance of a cave on its region map.
local function entranceOf(caveId: string): Types.CaveEntrance?
	local cave = Caves.get(caveId)
	local region = cave and byMap[cave.region]
	if not region then
		return nil
	end
	for _, entrance in region.caves do
		if entrance.cave == caveId then
			return entrance
		end
	end
	return nil
end

-- Point on the region map in front of a cave mouth (where players leaving the cave arrive).
local function arrivalOf(caveId: string): { x: number, z: number }?
	local entrance = entranceOf(caveId)
	if not entrance then
		return nil
	end
	local angle = math.rad(entrance.rot)
	-- The mouth opens towards -Z rotated by `rot` degrees around Y.
	local lookX, lookZ = -math.sin(angle), -math.cos(angle)
	return { x = entrance.x + lookX * 26, z = entrance.z + lookZ * 26 }
end

-- Area at a map-relative point (first match), for banners and the map.
local function areaAt(mapId: string, x: number, z: number): Types.Area?
	local data = byMap[mapId]
	if not data then
		return nil
	end
	for _, area in data.areas do
		local r = area.rect
		if x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4] then
			return area
		end
	end
	return nil
end

-- S27: a named area by id and its map. 2026-12-25: the id of an absorbed ground gives the ground it belongs to now.
local function areaById(wanted: string): (Types.Area?, string?)
	local id = Absorbed.idOf(wanted)
	for mapId, data in byMap do
		for _, area in data.areas do
			if area.id == id then
				return area, mapId
			end
		end
	end
	return nil, nil
end

-- S27: a quest anchor by id and its map. S102: then the anchors inside the caves (the map is the cave id).
local function anchorById(id: string): (Types.QuestAnchor?, string?)
	for mapId, data in byMap do
		local list: { Types.QuestAnchor } = data.questAnchors or {}
		for _, anchor in list do
			if anchor.id == id then
				return anchor, mapId
			end
		end
	end
	for _, cave in Caves.list do
		-- S134h: as they stand in the drawn (scaled) cave
		local list: { Types.QuestAnchor } = CavePlan.anchors(cave)
		for _, anchor in list do
			if anchor.id == id then
				return anchor, cave.id
			end
		end
	end
	return nil, nil
end

-- S134i: an Elite II hideout by id and its map.
local function lairById(id: string): (Types.Lair?, string?)
	for mapId, data in byMap do
		for _, lair in (data.lairs or {}) :: { Types.Lair } do
			if lair.id == id then
				return lair, mapId
			end
		end
	end
	return nil, nil
end

return table.freeze({
	byMap = byMap,
	square = square,
	lands = lands,
	groundOf = groundOf,
	groundAt = groundAt,
	lairById = lairById,
	areaById = areaById,
	idOf = Absorbed.idOf,
	seatAt = Absorbed.at,
	absorbed = Absorbed.seats,
	anchorById = anchorById,
	caves = Caves,
	entranceOf = entranceOf,
	arrivalOf = arrivalOf,
	areaAt = areaAt,
})
