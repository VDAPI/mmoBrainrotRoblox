--!strict
-- Route between maps (S25): a graph with the maps as vertices and every way out of a map (Data/Portals: cave
-- mouths, cave and chamber exits, dungeon gates; the walked ways of the one world) as an edge. Deterministic (portals
-- of a map in id order), so the guide, the map cards and the tests agree. Maps that
-- are not open (no layout yet, or `isOpen` says no: the client passes "has a sketch") are skipped.

-- The one world (Data/WorldLayout; owner 2026-12-17 the only layout): the walked ways (Data/WorldWays,
-- Logic/WorldRegions) are links between their two maps (kind "way"): the way out is a point past the way's switch
-- point (where location.map changes, hysteresis included), the arrival the same world point on the other map, and
-- `route` adds the way's bends.
-- 2026-12-25 (owner: "Go to should walk along the paths, not take shortcuts"): inside the one world the walk is
-- Logic/RoadNet's, over the streets, roads, bridges and walked ways, from any place to any other; this module cuts it
-- into waypoints (map-relative, with the way out where a walked way changes the map) and joins the caves, dungeons and
-- the arena to it over their portals. `path` and `nextExit` follow the walk from the map's spawn.
-- S5: a shortcut way (`shortcut` in Data/WorldWays: the mountain shortcut Wiszący Most, the tunnels
-- Ścieżka Przemytników and Stara Sztolnia; PLAN §12) counts SHORTCUT_COST times its walk: Go-to keeps to the main roads
-- and takes a shortcut only where it saves that much.

local Maps = require("../Data/Maps")
local Portals = require("../Data/Portals")
local RoadNet = require("./RoadNet")
local WorldLayout = require("../Data/WorldLayout")
local WorldWays = require("../Data/WorldWays")
local WorldRegions = require("./WorldRegions")

local MapRoute = {}

export type Kind = Portals.Kind | "way"

export type Exit = { kind: Kind, id: string, x: number, z: number, target: string }

local WAY_PAST = 16 -- studs past the switch point's hysteresis where a way's "way out" stands
MapRoute.SHORTCUT_COST = 4 -- S5: a shortcut way weighs this many times its studs (the risk; 3 before 2026-12-25, when the
-- roads to the passes were counted as straight lines)

-- S5: the ways flagged `shortcut` (Data/WorldWays)
local SHORTCUT: { [string]: boolean } = {}
for _, way in WorldWays do
	if way.shortcut then
		SHORTCUT[way.id] = true
	end
end

export type IsOpen = (mapId: string) -> boolean

-- A place for `route`: a map and a map-relative point on it.
export type Place = { map: string, x: number, z: number }

-- One point of a route (map-relative to `map`); `exit` = the way out to take here (the next point is on its target).
export type Waypoint = { map: string, x: number, z: number, exit: Exit? }

-- The walk itself, defined below.
local worldRoute: (from: Place, to: Place, open: IsOpen, level: number?, pause: (() -> ())?) -> { Waypoint }?

-- A map's spawn as a place (the start of `path` and `nextExit` in the open world).
local function spawnOf(mapId: string): Place?
	local map = Maps.get(mapId)
	return if map then { map = mapId, x = map.spawn.x, z = map.spawn.z } else nil
end

local function defaultOpen(mapId: string): boolean
	local map = Maps.get(mapId)
	-- S127: a map of reserved servers (arena_pit) is never on a world server's routes
	return map ~= nil and map.buildMode ~= "none" and map.serverModes == nil
end

-- Maps along the way from `fromMap` to `toMap`, both included; `{ fromMap }` when they are the same; nil when
-- there is no way (unknown or closed maps).
function MapRoute.path(fromMap: string, toMap: string, isOpen: IsOpen?): { string }?
	local open = isOpen or defaultOpen
	if not Maps.get(fromMap) or not Maps.get(toMap) then
		return nil
	end
	if fromMap == toMap then
		return { fromMap }
	end
	if not open(toMap) then
		return nil
	end
	-- S3: the maps of the shortest walk from spawn to spawn
	local a, b = spawnOf(fromMap), spawnOf(toMap)
	local points = if a and b then worldRoute(a, b, open) else nil
	if not points then
		return nil
	end
	local maps = { fromMap }
	for _, point in points do
		if point.map ~= maps[#maps] then
			table.insert(maps, point.map)
		end
	end
	return maps
end

-- First portal on `fromMap` leading to `toMap` directly (lowest id), if any.
local function directPortal(fromMap: string, toMap: string): Portals.Portal?
	for _, portal in Portals.onMap(fromMap) do
		if portal.target == toMap then
			return portal
		end
	end
	return nil
end

-- The way out of `fromMap` to take now on the route to `toMap` (nil when already there or no route).
function MapRoute.nextExit(fromMap: string, toMap: string, isOpen: IsOpen?): Exit?
	local a, b = spawnOf(fromMap), spawnOf(toMap)
	if not a or not b or fromMap == toMap then
		return nil
	end
	return MapRoute.firstExit(MapRoute.route(a, b, isOpen) or {})
end

-- 2026-12-22: whether two places stand on one ground: the walk between them is the character's own (no gate, no pass).
function MapRoute.sameGround(a: Place, b: Place): boolean
	return a.map == b.map and WorldRegions.groundOf(a.map, a.x, a.z) == WorldRegions.groundOf(b.map, b.x, b.z)
end

local NONE: Exit = { kind = "way", id = "", x = 0, z = 0, target = "" } -- (remembered: no way out)
local outs: { [string]: Exit } = {}
local outsFor: IsOpen? = nil
local outCount = 0

-- The way out to take now from a place on the way to another (the arrows and the quest's diamond), nil on one ground.
-- A target without a point: its map's spawn.
function MapRoute.wayOut(from: Place, toMap: string, x: number?, z: number?, isOpen: IsOpen?): Exit?
	local spawn = spawnOf(toMap)
	if not spawn then
		return nil
	end
	local to: Place = if x and z then { map = toMap, x = x, z = z } else spawn
	if MapRoute.sameGround(from, to) then
		return nil
	end
	-- (asked several times a second by the arrows and the companion: remembered per 16 studs)
	local open = isOpen or defaultOpen
	if open ~= outsFor or outCount > 64 then
		table.clear(outs)
		outsFor, outCount = open, 0
	end
	local key = `{from.map}:{from.x // 16}:{from.z // 16}:{to.map}:{to.x // 1}:{to.z // 1}:{WorldRegions.groundOf(
		from.map,
		from.x,
		from.z
	)}`
	local known = outs[key]
	if known == nil then
		local route = MapRoute.route(from, to, open)
		if not route then
			return nil
		end
		local exit = MapRoute.firstExit(route)
		outs[key] = exit or NONE
		outCount += 1
		return exit
	end
	return if known ~= NONE then known else nil
end

-- Where a way out lands on its target map (map-relative): its own landing point, else the way back from there to
-- the map it came from (the lowest id), else the target's spawn. Region maps with areas land by the area picked at the
-- portal (TravelService): the way back is the closest guess the data knows.
function MapRoute.arrival(portal: Portals.Portal): (number, number)
	local arrive = portal.arrive
	if arrive then
		return arrive.x, arrive.z
	end
	local back = directPortal(portal.target, portal.map)
	if back then
		return back.x, back.z
	end
	local map = Maps.get(portal.target)
	return if map then map.spawn.x else 0, if map then map.spawn.z else 0
end

-- The way from a place to a place as a list of points: the start, the road's bends, on every map the way out (with
-- `exit`) and where it lands on the next map, then the goal. Nil without a way (or while Logic/RoadNet is prepared).
-- Two points alone: straight there. `level`: the character's (a shortcut through monsters above it is no shortcut).
-- `pause`: shortcuts that bend round obstacles are looked for too, with this called in between (it may yield).
function MapRoute.route(from: Place, to: Place, isOpen: IsOpen?, level: number?, pause: (() -> ())?): { Waypoint }?
	if not Maps.get(from.map) or not Maps.get(to.map) then
		return nil
	end
	return worldRoute(from, to, isOpen or defaultOpen, level, pause)
end

-- 2026-12-31: the way along a given line (`via`, map-relative to `map`: the way a leading companion walks) from where
-- `from` stands: onto the line at its nearest point and on along it to its end. Nil on another map, or farther than
-- `reach` from the line (the usual route leads then).
function MapRoute.along(from: Place, map: string, via: { { x: number, z: number } }, reach: number): { Waypoint }?
	if from.map ~= map or #via < 2 then
		return nil
	end
	local best, at, px, pz = math.huge, 1, 0, 0
	for i = 1, #via - 1 do
		local a, b = via[i], via[i + 1]
		local dx, dz = b.x - a.x, b.z - a.z
		local t = math.clamp(((from.x - a.x) * dx + (from.z - a.z) * dz) / math.max(dx * dx + dz * dz, 1e-6), 0, 1)
		local x, z = a.x + dx * t, a.z + dz * t
		local d = math.sqrt((from.x - x) ^ 2 + (from.z - z) ^ 2)
		if d < best then
			best, at, px, pz = d, i, x, z
		end
	end
	if best > reach then
		return nil
	end
	local out: { Waypoint } = { { map = map, x = from.x, z = from.z } }
	if best > MapRoute.JOIN_REACH then
		table.insert(out, { map = map, x = px, z = pz })
	end
	for i = at + 1, #via do
		table.insert(out, { map = map, x = via[i].x, z = via[i].z })
	end
	return out
end

MapRoute.JOIN_REACH = 12 -- studs: a road bend this close to the start counts as reached (the walk heads for the next)

-- How many times each walked way counts for `open`, and a name for these answers (Logic/RoadNet's cache).
-- 2026-12-29: a way above the character's level counts SHORTCUT_COST times too (a level 70 going from the Ashen Wastes to
-- the Frost Peaks keeps to Szlak Olbrzymów, not the Popielne Schody of 85); where every way is above it nothing changes.
local function waysFor(open: IsOpen, level: number?): ((id: string) -> number?, string)
	local weights: { [string]: number } = {}
	local shut = {}
	local above = {}
	for _, way in WorldWays do
		if not open(way.from) or not open(way.to) then
			weights[way.id] = math.huge
			table.insert(shut, way.id)
		else
			local weight = if SHORTCUT[way.id] then MapRoute.SHORTCUT_COST else 1
			if level and way.minLevel and way.minLevel > level then
				weight *= MapRoute.SHORTCUT_COST
				table.insert(above, way.id)
			end
			weights[way.id] = weight
		end
	end
	return function(id)
		return weights[id]
	end,
		`{MapRoute.SHORTCUT_COST}|{table.concat(shut, ",")}|{table.concat(above, ",")}`
end

-- The walk inside the one world, onto `points` (whose last one is the start); false when it is closed.
local function walkWorld(points: { Waypoint }, to: Place, open: IsOpen, level: number?, pause: (() -> ())?): boolean
	local from = points[#points]
	local a, b = Maps.origin(from.map), Maps.origin(to.map)
	if not a or not b or RoadNet.busy() then
		return false
	end
	local skip, key = waysFor(open, level)
	local walk = RoadNet.route(
		from.x + a.x,
		from.z + a.z,
		to.x + b.x,
		to.z + b.z,
		{ skip = skip, key = key, level = level, pause = pause }
	)
	if not walk then
		return false
	end
	local map, origin = from.map, a
	local lastX, lastZ = from.x + a.x, from.z + a.z
	local function add(x: number, z: number, reach: number)
		if (x - lastX) ^ 2 + (z - lastZ) ^ 2 > reach * reach then
			table.insert(points, { map = map, x = x - origin.x, z = z - origin.z })
			lastX, lastZ = x, z
		end
	end
	local function leave(id: string, x: number, z: number, target: string)
		table.insert(points, {
			map = map,
			x = x - origin.x,
			z = z - origin.z,
			exit = { kind = "way" :: Kind, id = id, x = x - origin.x, z = z - origin.z, target = target },
		})
		map, origin = target, Maps.origin(target) or origin
		table.insert(points, { map = map, x = x - origin.x, z = z - origin.z })
		lastX, lastZ = x, z
	end
	local before: RoadNet.Point? = nil
	for i, point in walk do
		-- along a walked way past the place where its map changes: the way out stands there
		local way = point.way
		local geo = if way and before and before.way == way then WorldRegions.way(way) else nil
		if geo and before and before.s and point.s then
			local past = WorldRegions.HYSTERESIS + WAY_PAST
			local forward = point.s > before.s
			local along = math.clamp(if forward then geo.switch + past else geo.back - past, 0, geo.length)
			local target = if forward then geo.to else geo.from
			local crossed = if forward
				then before.s < along and point.s >= along
				else before.s > along and point.s <= along
			if crossed and map ~= target then
				local x, z = WorldRegions.pointOn(geo, along)
				leave(geo.id, x, z, target)
			end
		end
		if i < #walk then
			-- bends right at the start are reached already
			add(point.x, point.z, if #points == 1 then MapRoute.JOIN_REACH else 1)
		end
		before = point
	end
	if map ~= to.map then
		-- a land of the target's map beside a way (Podgórze by the Wolf Gorge's road): the map changes on the way there
		leave("land", to.x + b.x, to.z + b.z, to.map)
	else
		table.insert(points, { map = to.map, x = to.x, z = to.z })
	end
	return true
end

-- (bug 218) The walk-in cave whose hall holds `goal`, for somebody still outside it; nil otherwise. The hall lies under a
-- mountain: a way straight to it was smoothed round the slopes above instead of through the mouth.
local HALL_REACH = 4
local function hallOf(from: Place, goal: Place): Portals.Portal?
	for _, portal in Portals.list do
		local hall = portal.hall
		if hall and portal.map == goal.map and (hall.x - goal.x) ^ 2 + (hall.z - goal.z) ^ 2 <= HALL_REACH ^ 2 then
			local a, b = Maps.origin(from.map), Maps.origin(goal.map)
			if not a or not b then
				return nil
			end
			local away = (from.x + a.x - hall.x - b.x) ^ 2 + (from.z + a.z - hall.z - b.z) ^ 2
			return if away > (portal.x - hall.x) ^ 2 + (portal.z - hall.z) ^ 2 then portal else nil
		end
	end
	return nil
end

-- The one world is one place here, every other map a place of its own; portals join them (fewest first, id order).
local WORLD = "world"
local function placeOf(mapId: string): string
	return if WorldLayout.isOpen(mapId) then WORLD else mapId
end

local function portalsTo(from: string, to: string, open: IsOpen): { Portals.Portal }?
	local via: { [string]: Portals.Portal } = {}
	local queue = { from }
	local seen = { [from] = true }
	local index = 1
	while queue[index] and not seen[to] do
		local place = queue[index]
		index += 1
		for _, portal in Portals.list do
			local onto = placeOf(portal.target)
			if placeOf(portal.map) == place and not seen[onto] and open(portal.target) then
				if place ~= WORLD or open(portal.map) then
					seen[onto] = true
					via[onto] = portal
					table.insert(queue, onto)
				end
			end
		end
	end
	if not seen[to] then
		return nil
	end
	local list = {}
	while to ~= from do
		table.insert(list, 1, via[to])
		to = placeOf(via[to].map)
	end
	return list
end

worldRoute = function(from: Place, to: Place, open: IsOpen, level: number?, pause: (() -> ())?): { Waypoint }?
	local portals = portalsTo(placeOf(from.map), placeOf(to.map), open)
	if not portals or (from.map ~= to.map and not open(to.map)) then
		return nil
	end
	local points: { Waypoint } = { { map = from.map, x = from.x, z = from.z } }
	local function walk(goal: Place): boolean
		if WorldLayout.isOpen(goal.map) then
			local cave = hallOf(points[#points], goal)
			if cave then
				if not walkWorld(points, { map = cave.map, x = cave.x, z = cave.z }, open, level, pause) then
					return false
				end
				table.insert(points, { map = goal.map, x = goal.x, z = goal.z })
				return true
			end
			return walkWorld(points, goal, open, level, pause)
		end
		table.insert(points, { map = goal.map, x = goal.x, z = goal.z })
		return true
	end
	for _, first in portals do
		-- of several ways between the same two places the nearest
		local portal = first
		local here = points[#points]
		local at = Maps.origin(here.map)
		local best = math.huge
		for _, other in Portals.list do
			local origin = Maps.origin(other.map)
			if
				placeOf(other.map) == placeOf(first.map)
				and placeOf(other.target) == placeOf(first.target)
				and open(other.map)
				and at
				and origin
			then
				local d = (other.x + origin.x - here.x - at.x) ^ 2 + (other.z + origin.z - here.z - at.z) ^ 2
				if d < best then
					portal, best = other, d
				end
			end
		end
		if not walk({ map = portal.map, x = portal.x, z = portal.z }) then
			return nil
		end
		-- (bug 213: a walk-in cave's arch stands in the hall behind its mouth; the walk goes on to it)
		local standX, standZ = Portals.stand(portal)
		if portal.hall then
			table.insert(points, { map = portal.map, x = standX, z = standZ })
		end
		points[#points].exit = { kind = portal.kind, id = portal.id, x = standX, z = standZ, target = portal.target }
		local x, z = MapRoute.arrival(portal)
		table.insert(points, { map = portal.target, x = x, z = z })
	end
	if not walk(to) then
		return nil
	end
	return points
end

-- The first way out on a route (nil on one map).
function MapRoute.firstExit(points: { Waypoint }): Exit?
	for _, point in points do
		if point.exit then
			return point.exit
		end
	end
	return nil
end

-- S3 (owner: a pass above the character's level still leads, with a warning): the highest entry level (Data/Maps
-- minLevel, or the pass's own WorldWays minLevel) of a map the route walks into over a walked way, and that map; 0 and
-- nil without a walked way.
local function wayMinLevel(id: string?): number?
	for _, way in WorldWays do
		if way.id == id then
			return way.minLevel
		end
	end
	return nil
end

function MapRoute.wayLevel(points: { Waypoint }): (number, string?)
	local level, mapId = 0, nil
	for _, point in points do
		local exit = point.exit
		local map = if exit and exit.kind == "way" then Maps.get(exit.target) else nil
		-- 2026-12-17: a pass carries its own level (Data/WorldWays minLevel); else the land behind it
		local need = if map and exit then (wayMinLevel(exit.id) or map.minLevel) else 0
		if map and need > level then
			level, mapId = need, map.id
		end
	end
	return level, mapId
end

-- Studs walked along a route (`from` index on, default 1): the legs inside one map; a map change costs nothing.
-- (the maps of the one world stand side by side: a way out and its landing are the same point)
function MapRoute.length(points: { Waypoint }, from: number?): number
	local total = 0
	for i = (from or 1) + 1, #points do
		local a, b = points[i - 1], points[i]
		if a.map == b.map then
			local dx, dz = b.x - a.x, b.z - a.z
			total += math.sqrt(dx * dx + dz * dz)
		end
	end
	return total
end

-- Number of map changes on the route (0 on the same map, nil without a route).
function MapRoute.hops(fromMap: string, toMap: string, isOpen: IsOpen?): number?
	local route = MapRoute.path(fromMap, toMap, isOpen)
	return if route then #route - 1 else nil
end

return MapRoute
