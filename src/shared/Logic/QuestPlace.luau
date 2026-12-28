--!strict
-- Q-otwarty-swiat (2026-12-16): resolves the named quest places of Data/QuestPlaces (pure; tests/questplace.spec).
-- `resolveIn` is the core over any lookup (tests feed a fake world); `get` / `must` / `path` use the real Data/Areas
-- and Data/Town. `point` / `route` / `fromOf` read a quest step: its `at` (a place id) first, else its own map / x / z,
-- so the old bare coordinates keep working while the open-world thread moves the places (docs/zespol/swiat/PLAN.md).

local Areas = require("../Data/Areas")
local Maps = require("../Data/Maps")
local Npcs = require("../Data/Npcs")
local Portals = require("../Data/Portals")
local QuestPlaces = require("../Data/QuestPlaces")
local Town = require("../Data/Town")

export type Place = QuestPlaces.Place
export type Point = { map: string, x: number, z: number, radius: number? }
export type Flat = { x: number, z: number }

-- What `resolveIn` needs to know about the world: each returns the base's map-relative x, z (nil: no such base).
export type World = {
	site: (map: string, name: string) -> (number?, number?),
	spot: (map: string, name: string) -> (number?, number?),
	town: (name: string) -> (number?, number?),
	anchor: (id: string) -> (number?, number?),
	cave: (map: string, cave: string) -> (number?, number?),
}

local QuestPlace = {}

-- The base of a place (site, spot, town, anchor, cave or its own x / z); nil when the base does not exist.
local function baseOf(place: Place, world: World): (number?, number?)
	if place.site then
		return world.site(place.map, place.site)
	elseif place.spot then
		return world.spot(place.map, place.spot)
	elseif place.town then
		return world.town(place.town)
	elseif place.anchor then
		return world.anchor(place.anchor)
	elseif place.cave then
		return world.cave(place.map, place.cave)
	end
	return place.x, place.z
end

-- The point of place `id` in `places` over `world`; nil for an unknown id, a route or a missing base.
function QuestPlace.resolveIn(places: { [string]: Place }, world: World, id: string): Point?
	local place = places[id]
	if not place or place.path then
		return nil
	end
	local x, z = baseOf(place, world)
	if x == nil or z == nil then
		return nil
	end
	return { map = place.map, x = x + (place.dx or 0), z = z + (place.dz or 0), radius = place.radius }
end

-- The real world of Data/Areas (region maps) and Data/Town (the city).
local WORLD: World = {
	site = function(map: string, name: string): (number?, number?)
		local data = Areas.byMap[map]
		local site = data and data.sites and data.sites[name]
		return if site then site.x else nil, if site then site.z else nil
	end,
	spot = function(map: string, name: string): (number?, number?)
		local data = Areas.byMap[map]
		local spot = data and data.npcSpots and data.npcSpots[name]
		return if spot then spot.x else nil, if spot then spot.z else nil
	end,
	town = function(name: string): (number?, number?)
		local spot = Town.npcSpot(name)
		return if spot then spot.x else nil, if spot then spot.z else nil
	end,
	anchor = function(id: string): (number?, number?)
		local anchor = Areas.anchorById(id)
		return if anchor then anchor.x else nil, if anchor then anchor.z else nil
	end,
	cave = function(map: string, cave: string): (number?, number?)
		local data = Areas.byMap[map]
		if not data then
			return nil, nil
		end
		for _, entrance in data.caves do
			if entrance.cave == cave then
				return entrance.x, entrance.z
			end
		end
		return nil, nil
	end,
}
QuestPlace.WORLD = WORLD

-- The point of a named place (nil: unknown id, a route or a missing base).
function QuestPlace.get(id: string): Point?
	return QuestPlace.resolveIn(QuestPlaces, WORLD, id)
end

-- The point of a named place for the quest data (an error names a wrong id at load, never silently a wrong spot).
function QuestPlace.must(id: string): Point
	local point = QuestPlace.get(id)
	if not point then
		error(`QuestPlace: unknown or unresolved place {id}`)
	end
	return point
end

-- The waypoints of a named route (copies; nil: unknown id or not a route).
function QuestPlace.path(id: string): { Flat }?
	local place = QuestPlaces[id]
	if not place or not place.path then
		return nil
	end
	local out: { Flat } = {}
	for _, p in place.path do
		table.insert(out, { x = p.x, z = p.z })
	end
	return out
end

-- Every place id, sorted (tools, tests).
function QuestPlace.ids(): { string }
	local out: { string } = {}
	for id in QuestPlaces do
		table.insert(out, id)
	end
	table.sort(out)
	return out
end

-- Where a quest step points: its place `at` when it resolves, else its own `map` / `x` / `z` (any may be nil).
function QuestPlace.point(step: { at: string?, map: string?, x: number?, z: number? }): (string?, number?, number?)
	local point = if step.at then QuestPlace.get(step.at) else nil
	if point then
		return point.map, point.x, point.z
	end
	return step.map, step.x, step.z
end

-- The way into a cave on its region map: its portal, deep in the passage for a walk-in cave (the landing in front of
-- the mouth is up to 80 studs before it: the guide ended there with no cave in sight).
function QuestPlace.door(caveId: string): Point?
	local cave = Areas.caves.get(caveId)
	local portal = if cave then Portals.get(`{cave.region}_{caveId}`) else nil
	if not portal then
		return nil
	end
	local at = portal.hall or portal
	return { map = portal.map, x = at.x, z = at.z }
end

-- Where a step "reach <map>" without a point of its own leads (nil: it has no map). Such a step counts on entering the
-- map, so any point there does; without one no arrow, trail or diamond showed until the player crossed over by
-- themselves (a tester 2026-12-27, the quest `portal`). The turn-in NPC when they stand on that map, a cave's mouth
-- on its region, else the map's spawn.
function QuestPlace.entry(mapId: string?, turnIn: string?): Point?
	local map = Maps.get(mapId or "")
	if not map then
		return nil
	end
	local npc = Npcs.get(turnIn or "")
	if npc and npc.map == map.id then
		return { map = map.id, x = npc.position.x, z = npc.position.z }
	end
	local door = QuestPlace.door(map.id)
	if door then
		return door
	end
	return { map = map.id, x = map.spawn.x, z = map.spawn.z }
end

-- The waypoints of an escort: its named `route` when it resolves, else its own `via` (nil: none).
function QuestPlace.route(step: { route: string?, via: { Flat }? }): { Flat }?
	local path = if step.route then QuestPlace.path(step.route) else nil
	return path or step.via
end

-- Where a companion joins: its place `fromAt` when it resolves, else its own `from`.
function QuestPlace.fromOf(def: { fromAt: string?, from: Flat? }): Flat?
	local point = if def.fromAt then QuestPlace.get(def.fromAt) else nil
	if point then
		return { x = point.x, z = point.z }
	end
	return def.from
end

return table.freeze(QuestPlace)
