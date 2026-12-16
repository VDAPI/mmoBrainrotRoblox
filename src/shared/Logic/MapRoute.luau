--!strict
-- Route between maps (S25): a graph with the maps as vertices and every way out of a map (Data/Portals:
-- portals, city gates, cave mouths, cave and chamber exits, dungeon gates) as an edge. Breadth-first search,
-- deterministic (portals of a map in id order), so the guide, the map cards and the tests agree. Maps that
-- are not open (no layout yet, or `isOpen` says no: the client passes "has a sketch") are skipped.

-- Open world S1 (Data/WorldLayout): with the prototype on, the walked ways (Data/WorldWays, Logic/WorldRegions) are
-- links between their two maps in place of the portals they replace (kind "way"): the way out is a point past the
-- way's switch point (where location.map changes, hysteresis included), the arrival the same world point on the
-- other map, and `route` adds the way's bends. Every function takes an optional `on` (the layout; nil = the running
-- place, false in Lune).

local Maps = require("../Data/Maps")
local Portals = require("../Data/Portals")
local WorldLayout = require("../Data/WorldLayout")
local WorldRegions = require("./WorldRegions")

local MapRoute = {}

export type Kind = Portals.Kind | "way"

export type Exit = { kind: Kind, id: string, x: number, z: number, target: string }

-- One way out of a map: a portal, or a walked way of the open world (`portal` nil; `ax`, `az` its arrival on the
-- target, `bends` the way's points before the way out, map-relative to the map it leaves).
type Edge = {
	kind: Kind,
	id: string,
	x: number,
	z: number,
	target: string,
	portal: Portals.Portal?,
	ax: number,
	az: number,
	bends: { { number } }?,
}

local WAY_PAST = 16 -- studs past the switch point's hysteresis where a way's "way out" stands

local function layout(on: boolean?): boolean
	return if on == nil then WorldLayout.proto else on
end

-- The walked ways leaving `mapId` under the layout.
local function wayEdges(mapId: string, on: boolean): { Edge }
	local list: { Edge } = {}
	if not on then
		return list
	end
	local here = Maps.origin(mapId, on)
	for _, geo in WorldRegions.ways(on) do
		local target = if geo.from == mapId then geo.to elseif geo.to == mapId then geo.from else nil
		local there = if target then Maps.origin(target, on) else nil
		if target and here and there then
			local forward = geo.from == mapId
			local past = WorldRegions.HYSTERESIS + WAY_PAST
			local along = math.clamp(if forward then geo.switch + past else geo.switch - past, 0, geo.length)
			local wx, wz = WorldRegions.pointOn(geo, along)
			local bends: { { number } } = {}
			local count = #geo.pts
			for k = 1, count do
				local i = if forward then k else count + 1 - k
				local before = if forward then geo.cum[i] < along else geo.cum[i] > along
				if before then
					table.insert(bends, { geo.pts[i][1] - here.x, geo.pts[i][2] - here.z })
				end
			end
			table.insert(list, {
				kind = "way",
				id = geo.id,
				x = wx - here.x,
				z = wz - here.z,
				target = target,
				portal = nil,
				ax = wx - there.x,
				az = wz - there.z,
				bends = bends,
			})
		end
	end
	return list
end

-- Every way out of `mapId`: its portals (id order; not the ones a walked way replaces), then its walked ways.
local function edges(mapId: string, on: boolean): { Edge }
	local list: { Edge } = {}
	for _, portal in Portals.onMap(mapId) do
		if not WorldLayout.portalOff(portal.id, on) then
			table.insert(list, {
				kind = portal.kind,
				id = portal.id,
				x = portal.x,
				z = portal.z,
				target = portal.target,
				portal = portal,
				ax = 0,
				az = 0,
				bends = nil,
			})
		end
	end
	for _, edge in wayEdges(mapId, on) do
		table.insert(list, edge)
	end
	return list
end

export type IsOpen = (mapId: string) -> boolean

local function defaultOpen(mapId: string): boolean
	local map = Maps.get(mapId)
	-- S127: a map of reserved servers (arena_pit) is never on a world server's routes
	return map ~= nil and map.buildMode ~= "none" and map.serverModes == nil
end

-- Maps along the way from `fromMap` to `toMap`, both included; `{ fromMap }` when they are the same; nil when
-- there is no way (unknown or closed maps).
function MapRoute.path(fromMap: string, toMap: string, isOpen: IsOpen?, on: boolean?): { string }?
	local open = isOpen or defaultOpen
	local world = layout(on)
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
		for _, edge in edges(mapId, world) do
			local target = edge.target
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

-- First way out of `fromMap` leading to `toMap` directly (portals by lowest id, then walked ways), if any.
local function direct(fromMap: string, toMap: string, on: boolean): Edge?
	for _, edge in edges(fromMap, on) do
		if edge.target == toMap then
			return edge
		end
	end
	return nil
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

local function exitOf(edge: Edge): Exit
	return { kind = edge.kind, id = edge.id, x = edge.x, z = edge.z, target = edge.target }
end

-- Where an edge lands on its target map (map-relative).
local function landing(edge: Edge): (number, number)
	local portal = edge.portal
	if portal then
		return MapRoute.arrival(portal)
	end
	return edge.ax, edge.az
end

-- The way out of `fromMap` to take now on the route to `toMap` (nil when already there or no route).
function MapRoute.nextExit(fromMap: string, toMap: string, isOpen: IsOpen?, on: boolean?): Exit?
	local world = layout(on)
	local route = MapRoute.path(fromMap, toMap, isOpen, world)
	if not route or #route < 2 then
		return nil
	end
	local edge = direct(fromMap, route[2], world)
	if not edge then
		return nil
	end
	return exitOf(edge)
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

-- A place for `route`: a map and a map-relative point on it.
export type Place = { map: string, x: number, z: number }

-- One point of a route (map-relative to `map`); `exit` = the way out to take here (the next point is on its target).
export type Waypoint = { map: string, x: number, z: number, exit: Exit? }

-- 2026-12-15 (audit R01 nawigacja, P2): the way from a place to a place as a list of points: the start, on every map
-- the way out (with `exit`) and where it lands on the next map, then the goal. One leg inside one map is a straight
-- line here; the client's pathfinding (NavController) draws it on the ground. The one seam of the open world (audit
-- P3, stage S2): a road graph (trakt, side roads, passes, outposts, cave mouths) replaces this function, returning the
-- road's bends as more points of the same list, so the guide, the walk and `length` need no change. Nil without a way.
function MapRoute.route(from: Place, to: Place, isOpen: IsOpen?, on: boolean?): { Waypoint }?
	local world = layout(on)
	local maps = MapRoute.path(from.map, to.map, isOpen, world)
	if not maps then
		return nil
	end
	local points: { Waypoint } = { { map = from.map, x = from.x, z = from.z } }
	for i = 1, #maps - 1 do
		local edge = direct(maps[i], maps[i + 1], world)
		if not edge then
			return nil
		end
		-- a walked way: its bends first (S1)
		for _, bend in (edge.bends or {}) :: { { number } } do
			table.insert(points, { map = maps[i], x = bend[1], z = bend[2] })
		end
		table.insert(points, { map = maps[i], x = edge.x, z = edge.z, exit = exitOf(edge) })
		local ax, az = landing(edge)
		table.insert(points, { map = edge.target, x = ax, z = az })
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
function MapRoute.hops(fromMap: string, toMap: string, isOpen: IsOpen?, on: boolean?): number?
	local route = MapRoute.path(fromMap, toMap, isOpen, on)
	return if route then #route - 1 else nil
end

return MapRoute
