--!strict
-- Route between maps (S25): a graph with the maps as vertices and every way out of a map (Data/Portals: cave
-- mouths, cave and chamber exits, dungeon gates; the walked ways of the one world) as an edge. Deterministic (portals
-- of a map in id order), so the guide, the map cards and the tests agree. Maps that
-- are not open (no layout yet, or `isOpen` says no: the client passes "has a sketch") are skipped.

-- The one world (Data/WorldLayout; owner 2026-12-17 the only layout): the walked ways (Data/WorldWays,
-- Logic/WorldRegions) are links between their two maps (kind "way"): the way out is a point past the way's switch
-- point (where location.map changes, hysteresis included), the arrival the same world point on the other map, and
-- `route` adds the way's bends.
-- S3 (audit R01 nawigacja P3, 2026-12-17): `route` is the shortest walk in studs (Dijkstra over the maps, each map
-- entered at the point its best way lands), not the fewest map changes: from the start to the way's entry (its first
-- point, or the nearest point ahead when the start already stands on its corridor), along the way's bends over the
-- pass, through the way out, on along the rest of the way (its `tail`) on the next map, and so on; caves, dungeons and
-- the arena stay portal links. `path` and `nextExit` follow the same walk from the map's spawn.
-- S5: a shortcut way (`shortcut` in Data/WorldWays: the mountain shortcuts Wiszący Most and Szlak Olbrzymów, the tunnels
-- Ścieżka Przemytników and Stara Sztolnia; PLAN §12) counts SHORTCUT_COST times its walk: Go-to keeps to the main roads
-- and takes a shortcut only where it saves that much.
-- 2026-12-22 (the Mill Village's wagon): the vertices of the open world are grounds (Logic/WorldRegions.groundOf): a map,
-- or a land of it that a walked way ends on (Mill Vale). A place in such a land is reached over its own gate and road,
-- also from the rest of its map (location.map is the same, the way runs through the city); two lands with a road between
-- them (Data/Lands SEAMS) link straight. Waypoints and exits still carry map ids.

local Lands = require("../Data/Lands")
local Maps = require("../Data/Maps")
local Portals = require("../Data/Portals")
local WorldWays = require("../Data/WorldWays")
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
	ground: string, -- the ground it leads to (the target map's, or a land of it)
	portal: Portals.Portal?,
	ax: number,
	az: number,
	bends: { { number } }?,
	geo: WorldRegions.WayGeo?, -- a walked way: its geometry, the direction it is walked and the way out's distance
	forward: boolean,
	along: number,
	seam: boolean?, -- a road from one land into the next: a point of the walk, no way out
}

local WAY_PAST = 16 -- studs past the switch point's hysteresis where a way's "way out" stands
MapRoute.SHORTCUT_COST = 3 -- S5: a shortcut way weighs this many times its studs (the risk)

-- S5: the ways flagged `shortcut` (Data/WorldWays)
local SHORTCUT: { [string]: boolean } = {}
for _, way in WorldWays do
	if way.shortcut then
		SHORTCUT[way.id] = true
	end
end

-- The walked ways and the seams leaving a ground.
local function wayEdges(ground: string): { Edge }
	local list: { Edge } = {}
	local here = Maps.origin(Lands.mapOf(ground))
	for _, geo in WorldRegions.ways() do
		local onto = if geo.fromGround == ground
			then geo.toGround
			elseif geo.toGround == ground then geo.fromGround
			else nil
		local target = if onto then Lands.mapOf(onto) else nil
		local there = if target then Maps.origin(target) else nil
		if onto and target and here and there then
			local forward = geo.fromGround == ground
			local past = WorldRegions.HYSTERESIS + WAY_PAST
			local along = math.clamp(if forward then geo.switch + past else geo.back - past, 0, geo.length)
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
				ground = onto,
				portal = nil,
				ax = wx - there.x,
				az = wz - there.z,
				bends = bends,
				geo = geo,
				forward = forward,
				along = along,
			})
		end
	end
	for _, seam in Lands.SEAMS do
		local onto = if seam.a == ground then seam.b elseif seam.b == ground then seam.a else nil
		local target = if onto then Lands.mapOf(onto) else nil
		local there = if target then Maps.origin(target) else nil
		if onto and target and here and there then
			table.insert(list, {
				kind = "way",
				id = `{seam.a}_{seam.b}`,
				x = seam.x - here.x,
				z = seam.z - here.z,
				target = target,
				ground = onto,
				portal = nil,
				ax = seam.x - there.x,
				az = seam.z - there.z,
				bends = nil,
				geo = nil,
				forward = true,
				along = 0,
				seam = true,
			})
		end
	end
	return list
end

-- Every way out of a ground: a map's portals (id order; none stands on a land), then its walked ways.
local function edges(ground: string): { Edge }
	local list: { Edge } = {}
	for _, portal in Portals.onMap(ground) do
		table.insert(list, {
			kind = portal.kind,
			id = portal.id,
			x = portal.x,
			z = portal.z,
			target = portal.target,
			ground = portal.target,
			portal = portal,
			ax = 0,
			az = 0,
			bends = nil,
			geo = nil,
			forward = true,
			along = 0,
		})
	end
	for _, edge in wayEdges(ground) do
		table.insert(list, edge)
	end
	return list
end

export type IsOpen = (mapId: string) -> boolean

-- A place for `route`: a map and a map-relative point on it.
export type Place = { map: string, x: number, z: number }

-- One point of a route (map-relative to `map`); `exit` = the way out to take here (the next point is on its target).
export type Waypoint = { map: string, x: number, z: number, exit: Exit? }

-- The open world's walk (S3), defined below.
local worldRoute: (from: Place, to: Place, open: IsOpen) -> { Waypoint }?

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
	return MapRoute.firstExit(MapRoute.route(from, to, isOpen) or {})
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

-- 2026-12-15 (audit R01 nawigacja, P2): the way from a place to a place as a list of points: the start, on every map
-- the way out (with `exit`) and where it lands on the next map, then the goal. One leg inside one map is a straight
-- line here; the client's pathfinding (NavController) draws it on the ground. The one seam of the open world (audit
-- P3, stage S2): a road graph (trakt, side roads, passes, outposts, cave mouths) replaces this function, returning the
-- road's bends as more points of the same list, so the guide, the walk and `length` need no change. Nil without a way.
-- 2026-12-22: two places of one map on different grounds (the Meadows' square and Mill Vale) take the walk between them.
function MapRoute.route(from: Place, to: Place, isOpen: IsOpen?): { Waypoint }?
	if not Maps.get(from.map) or not Maps.get(to.map) then
		return nil
	end
	if from.map == to.map then
		local across = if MapRoute.sameGround(from, to) then nil else worldRoute(from, to, isOpen or defaultOpen)
		return across or { { map = from.map, x = from.x, z = from.z }, { map = to.map, x = to.x, z = to.z } }
	end
	return worldRoute(from, to, isOpen or defaultOpen)
end

-- S3 (open world): the walk itself. Studs from `x, z` along a polyline of map-relative points.
local function walked(x: number, z: number, list: { { number } }): number
	local total, px, pz = 0, x, z
	for _, p in list do
		total += math.sqrt((p[1] - px) ^ 2 + (p[2] - pz) ^ 2)
		px, pz = p[1], p[2]
	end
	return total
end

-- A walked way's points from a start (map-relative to the map it leaves, `here` its origin) to its way out
-- (`bends`, map-relative to `here`) and on past the way out to its end (`tail`, map-relative to `there`). Off the
-- way's corridor the walk joins it at its first point (the city gate, the region's road); on the corridor, at the
-- nearest point ahead (no walking back to the gate from the middle of the gorge).
local function wayLeg(
	edge: Edge,
	here: { x: number, z: number },
	there: { x: number, z: number },
	sx: number,
	sz: number
): ({ { number } }, { { number } })
	local bends: { { number } } = {}
	local tail: { { number } } = {}
	local geo = edge.geo
	if not geo then
		return bends, tail
	end
	local distance, at = WorldRegions.project(geo, sx + here.x, sz + here.z)
	local onWay = distance <= geo.half + WorldRegions.MARGIN
	local count = #geo.pts
	for k = 1, count do
		local i = if edge.forward then k else count + 1 - k
		local c = geo.cum[i]
		local before = if edge.forward then c < edge.along else c > edge.along
		if before then
			local behind = onWay and (if edge.forward then c <= at else c >= at)
			if not behind then
				table.insert(bends, { geo.pts[i][1] - here.x, geo.pts[i][2] - here.z })
			end
		else
			table.insert(tail, { geo.pts[i][1] - there.x, geo.pts[i][2] - there.z })
		end
	end
	return bends, tail
end

MapRoute.JOIN_REACH = 12 -- studs: a road bend this close to the start counts as reached (the walk heads for the next)

type Hop = { from: string, edge: Edge, bends: { { number } }, tail: { { number } } }

-- (over grounds: `cost`, `at`, `via` and `done` are keyed by them, a hop's `from` is one)
worldRoute = function(from: Place, to: Place, open: IsOpen): { Waypoint }?
	local first = WorldRegions.groundOf(from.map, from.x, from.z)
	local last = WorldRegions.groundOf(to.map, to.x, to.z)
	local cost: { [string]: number } = { [first] = 0 }
	local at: { [string]: { number } } = { [first] = { from.x, from.z } }
	local via: { [string]: Hop } = {}
	local order = { first }
	local done: { [string]: boolean } = {}
	while true do
		-- the cheapest ground not settled yet (first in discovery order on a tie: deterministic)
		local best: string? = nil
		for _, ground in order do
			if not done[ground] and (best == nil or cost[ground] < cost[best]) then
				best = ground
			end
		end
		if best == nil then
			return nil
		end
		local current: string = best
		done[current] = true
		if current == last then
			break
		end
		local start = at[current]
		local here = Maps.origin(Lands.mapOf(current))
		for _, edge in edges(current) do
			local target = edge.ground
			if not done[target] and Maps.get(edge.target) and open(edge.target) then
				local bends: { { number } }, tail: { { number } } = {}, {}
				local there = Maps.origin(edge.target)
				if edge.geo and here and there then
					bends, tail = wayLeg(edge, here, there, start[1], start[2])
				end
				local leg = walked(start[1], start[2], bends)
				local lx, lz = start[1], start[2]
				if #bends > 0 then
					lx, lz = bends[#bends][1], bends[#bends][2]
				end
				leg += math.sqrt((edge.x - lx) ^ 2 + (edge.z - lz) ^ 2)
				local ax, az = landing(edge)
				leg += walked(ax, az, tail)
				if edge.geo and SHORTCUT[edge.id] then
					leg *= MapRoute.SHORTCUT_COST
				end
				local total = cost[current] + leg
				if cost[target] == nil or total < cost[target] then
					if cost[target] == nil then
						table.insert(order, target)
					end
					cost[target] = total
					at[target] = if #tail > 0 then tail[#tail] else { ax, az }
					via[target] = { from = current, edge = edge, bends = bends, tail = tail }
				end
			end
		end
	end
	local hops: { Hop } = {}
	local ground = last
	while via[ground] do
		table.insert(hops, 1, via[ground])
		ground = via[ground].from
	end
	local points: { Waypoint } = { { map = from.map, x = from.x, z = from.z } }
	for _, hop in hops do
		local edge = hop.edge
		local map = Lands.mapOf(hop.from)
		for _, bend in hop.bends do
			table.insert(points, { map = map, x = bend[1], z = bend[2] })
		end
		if edge.seam then
			table.insert(points, { map = map, x = edge.x, z = edge.z })
			continue
		end
		table.insert(points, { map = map, x = edge.x, z = edge.z, exit = exitOf(edge) })
		local ax, az = landing(edge)
		table.insert(points, { map = edge.target, x = ax, z = az })
		for _, p in hop.tail do
			table.insert(points, { map = edge.target, x = p[1], z = p[2] })
		end
	end
	table.insert(points, { map = to.map, x = to.x, z = to.z })
	-- bends right at the start are reached already
	while #points > 2 and points[2].exit == nil and points[2].map == from.map do
		local p = points[2]
		if math.sqrt((p.x - from.x) ^ 2 + (p.z - from.z) ^ 2) > MapRoute.JOIN_REACH then
			break
		end
		table.remove(points, 2)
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
