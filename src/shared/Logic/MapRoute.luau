--!strict
-- Route between maps (S25): a graph with the maps as vertices and every way out of a map (Data/Portals:
-- portals, city gates, cave mouths, cave and chamber exits, dungeon gates) as an edge. Breadth-first search,
-- deterministic (portals of a map in id order), so the guide, the map cards and the tests agree. Maps that
-- are not open (no layout yet, or `isOpen` says no: the client passes "has a sketch") are skipped.

local Maps = require("../Data/Maps")
local Portals = require("../Data/Portals")

local MapRoute = {}

export type Exit = { kind: Portals.Kind, id: string, x: number, z: number, target: string }

export type IsOpen = (mapId: string) -> boolean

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
	local previous: { [string]: string } = {}
	local seen: { [string]: boolean } = { [fromMap] = true }
	local queue = { fromMap }
	local head = 1
	while head <= #queue do
		local mapId = queue[head]
		head += 1
		for _, portal in Portals.onMap(mapId) do
			local target = portal.target
			if not seen[target] and Maps.get(target) and open(target) then
				seen[target] = true
				previous[target] = mapId
				if target == toMap then
					local route = { toMap }
					local at = toMap
					while previous[at] do
						at = previous[at]
						table.insert(route, 1, at)
					end
					return route
				end
				table.insert(queue, target)
			end
		end
	end
	return nil
end

-- First portal on `fromMap` leading to `toMap` directly (lowest id), if any.
local function direct(fromMap: string, toMap: string): Portals.Portal?
	for _, portal in Portals.onMap(fromMap) do
		if portal.target == toMap then
			return portal
		end
	end
	return nil
end

-- The way out of `fromMap` to take now on the route to `toMap` (nil when already there or no route).
function MapRoute.nextExit(fromMap: string, toMap: string, isOpen: IsOpen?): Exit?
	local route = MapRoute.path(fromMap, toMap, isOpen)
	if not route or #route < 2 then
		return nil
	end
	local portal = direct(fromMap, route[2])
	if not portal then
		return nil
	end
	return { kind = portal.kind, id = portal.id, x = portal.x, z = portal.z, target = portal.target }
end

-- Where a way out lands on its target map (map-relative): its own landing point, else the way back from there to
-- the map it came from (the lowest id), else the target's spawn. Region maps with areas land by the area picked at the
-- portal (TravelService): the way back is the closest guess the data knows.
function MapRoute.arrival(portal: Portals.Portal): (number, number)
	local arrive = portal.arrive
	if arrive then
		return arrive.x, arrive.z
	end
	local back = direct(portal.target, portal.map)
	if back then
		return back.x, back.z
	end
	local map = Maps.get(portal.target)
	return if map then map.spawn.x else 0, if map then map.spawn.z else 0
end

-- A place for `route`: a map and a map-relative point on it.
export type Place = { map: string, x: number, z: number }

-- One point of a route (map-relative to `map`); `exit` = the way out to take here (the next point is on its target).
export type Waypoint = { map: string, x: number, z: number, exit: Exit? }

-- 2026-12-15 (audit R01 nawigacja, P2): the way from a place to a place as a list of points: the start, on every map
-- the way out (with `exit`) and where it lands on the next map, then the goal. One leg inside one map is a straight
-- line here; the client's pathfinding (NavController) draws it on the ground. The one seam of the open world (audit
-- P3, stage S2): a road graph (trakt, side roads, passes, outposts, cave mouths) replaces this function, returning the
-- road's bends as more points of the same list, so the guide, the walk and `length` need no change. Nil without a way.
function MapRoute.route(from: Place, to: Place, isOpen: IsOpen?): { Waypoint }?
	local maps = MapRoute.path(from.map, to.map, isOpen)
	if not maps then
		return nil
	end
	local points: { Waypoint } = { { map = from.map, x = from.x, z = from.z } }
	for i = 1, #maps - 1 do
		local portal = direct(maps[i], maps[i + 1])
		if not portal then
			return nil
		end
		local exit: Exit = { kind = portal.kind, id = portal.id, x = portal.x, z = portal.z, target = portal.target }
		table.insert(points, { map = maps[i], x = portal.x, z = portal.z, exit = exit })
		local ax, az = MapRoute.arrival(portal)
		table.insert(points, { map = portal.target, x = ax, z = az })
	end
	table.insert(points, { map = to.map, x = to.x, z = to.z })
	return points
end

-- Studs walked along a route (`from` index on, default 1): the legs inside one map; a map change costs nothing.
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
