--!strict
-- "Where am I" in the one world (docs/zespol/swiat/PLAN.md §4, Data/WorldLayout): the map of a world
-- point. Shared by the server's RegionWatcherService (sets character.location.map), ZoneService (the map of a bare
-- position), the client's WorldPos (way progress for the light and music blend, the detail of nearby maps),
-- Logic/MapRoute (the walked ways as links) and the saved-position checks of CharacterService / WorldService.
--
-- Rules (`locate`), in this order:
--   1. On a way's corridor (Data/WorldWays: distance to its polyline <= half + MARGIN): the end the player is nearer by
--      progress along the way. The switch point is where the way leaves the `from` map's square and enters the `to`
--      map's square (the middle of the gap between them, or the shared edge). Hysteresis: the current map holds until
--      HYSTERESIS studs past the switch point, so walking on the switch never flickers.
--   2. Inside the current open map's square grown by HYSTERESIS: keep it (no flicker on a square's edge).
--   3. Inside another open map's square: that map.
--   4. Elsewhere (fell, flew, climbed the gorge's side): the current open map while within KEEP studs of its square,
--      else the open map with the nearest square. Never nil.
-- S4: a land of the open world (Data/Lands: Mill Vale south of the city) counts as a square of the map it belongs to
-- in rules 2-4 (`squares` itself lists the maps alone: the minimap and the client detail work per map).
-- A map off the one world (a cave, a dungeon, the arena) is never left by walking: `locate` keeps it.
-- Pure (Lune). Owner 2026-12-17: the one world is the only layout (no `on` switch any more).

local Lands = require("../Data/Lands")
local Maps = require("../Data/Maps")
local WorldFiller = require("./WorldFiller")
local WorldLayout = require("../Data/WorldLayout")
local WorldWays = require("../Data/WorldWays")

local WorldRegions = {}

WorldRegions.MARGIN = 24 -- studs past a way's half-width that still count as on the way (its walls, the verge)
WorldRegions.HYSTERESIS = 24 -- studs past a switch point (or a square's edge) before the map changes
WorldRegions.KEEP = 256 -- outside everything: the current map holds within this distance of its square
WorldRegions.NEAR = 300 -- client detail: maps whose square is this close stay built (WorldPos.near)

export type Square = { id: string, cx: number, cz: number, hx: number, hz: number }

export type WayGeo = {
	id: string,
	from: string,
	to: string,
	half: number,
	pts: { { number } },
	cum: { number }, -- distance along the way at every point
	length: number,
	switch: number, -- distance along the way where the map changes (no hysteresis)
	back: number, -- ... and where walking it back reaches `from`'s square (= switch unless it crosses a land)
	blend: { number },
	land: string?, -- S4: the land (Data/Lands) the way enters, not the `to` map's square
	fromGround: string, -- the ground its first / last point stands on (`groundOf`: a map id or a land id)
	toGround: string,
}

-- Where a point is: the map, and the way it stands on (if any) with the distance and fraction along it.
export type Place = {
	map: string,
	way: string?,
	along: number?, -- studs from the way's first point
	t: number?, -- 0..1 of the way's length
	switchT: number?, -- 0..1 where the map changes on that way
}

-- Squares of the open maps (world studs). Cached.
local squareCache: { Square }? = nil
function WorldRegions.squares(): { Square }
	if squareCache then
		return squareCache
	end
	local list: { Square } = {}
	for _, id in WorldLayout.PROTO_OPEN do
		local map = Maps.get(id)
		if map then
			local at = map.offset
			table.insert(list, { id = id, cx = at.x, cz = at.z, hx = map.size.x / 2, hz = map.size.z / 2 })
		end
	end
	squareCache = list
	return list
end

local function squareOf(id: string): Square?
	for _, sq in WorldRegions.squares() do
		if sq.id == id then
			return sq
		end
	end
	return nil
end

-- S4: the squares of the open world's lands (Data/Lands), with the map each belongs to.
export type LandSquare = Square & { map: string }
local landCache: { LandSquare }? = nil
local function landSquares(): { LandSquare }
	if landCache then
		return landCache
	end
	local list: { LandSquare } = {}
	for _, land in Lands.active() do
		table.insert(list, { id = land.id, map = land.map, cx = land.x, cz = land.z, hx = land.hx, hz = land.hz })
	end
	landCache = list
	return list
end

-- Distance from a point to a square (0 inside); negative values are not returned.
local function squareDistance(sq: Square, x: number, z: number): number
	local dx = math.max(math.abs(x - sq.cx) - sq.hx, 0)
	local dz = math.max(math.abs(z - sq.cz) - sq.hz, 0)
	return math.sqrt(dx * dx + dz * dz)
end

-- True when (x, z) lies in the square grown by `grow` studs on every side.
local function inSquare(sq: Square, x: number, z: number, grow: number?): boolean
	local g = grow or 0
	return math.abs(x - sq.cx) <= sq.hx + g and math.abs(z - sq.cz) <= sq.hz + g
end

local SAMPLE = 2 -- studs between the samples that find a way's switch point

-- The point `s` studs along a polyline.
local function pointAt(pts: { { number } }, cum: { number }, s: number): (number, number)
	for i = 2, #pts do
		if s <= cum[i] or i == #pts then
			local seg = cum[i] - cum[i - 1]
			local f = if seg > 0 then math.clamp((s - cum[i - 1]) / seg, 0, 1) else 0
			local a, b = pts[i - 1], pts[i]
			return a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f
		end
	end
	local p = pts[1]
	return p[1], p[2]
end

-- The lands a walked way ends on: grounds of their own for Go-to (`groundOf`), reached over their ways and seams.
local OWN_GROUND: { [string]: boolean } = {}
for _, way in WorldWays do
	if way.land then
		OWN_GROUND[way.land] = true
	end
end

-- The land with a ground of its own on `mapId` under a world point, or nil.
local function ownLandAt(mapId: string, x: number, z: number): string?
	for _, sq in landSquares() do
		if sq.map == mapId and OWN_GROUND[sq.id] and inSquare(sq, x, z) then
			return sq.id
		end
	end
	return nil
end

local function buildWay(way: WorldWays.Way): WayGeo
	local pts = way.pts
	local cum = { 0 }
	for i = 2, #pts do
		local dx, dz = pts[i][1] - pts[i - 1][1], pts[i][2] - pts[i - 1][2]
		cum[i] = cum[i - 1] + math.sqrt(dx * dx + dz * dz)
	end
	local length = cum[#pts]
	local fromSq, toSq = squareOf(way.from), squareOf(way.to)
	-- S4: a way into a land enters the land's square (Data/WorldWays `land`)
	if way.land then
		toSq = nil
		for _, sq in landSquares() do
			if sq.id == way.land then
				toSq = sq
			end
		end
	end
	-- owner 2026-12-17: a land the way crosses on its way (not its own `land`: Wolf Gorge over Podgórze) is the land's
	-- map's ground (wayAt skips the way there); the way leaves `from` where it leaves that land too
	local crossed: { Square } = {}
	for _, sq in landSquares() do
		if sq.id ~= way.land then
			table.insert(crossed, sq)
		end
	end
	local function inCrossed(x: number, z: number): boolean
		for _, sq in crossed do
			if inSquare(sq, x, z) then
				return true
			end
		end
		return false
	end
	-- leaves `from`: the first sample outside its square (and the lands it crosses); enters `to`: after the last
	-- sample outside its square
	local sExit, sEnter = length, 0
	local sLeave: number? = nil -- where it leaves `from`'s own square (before a crossed land)
	if fromSq then
		local s = 0
		while s <= length do
			local x, z = pointAt(pts, cum, s)
			if sLeave == nil and not inSquare(fromSq, x, z) then
				sLeave = s
			end
			if not inSquare(fromSq, x, z) and not inCrossed(x, z) then
				sExit = s
				break
			end
			s += SAMPLE
		end
	end
	if toSq then
		local s = length
		while s >= 0 do
			local x, z = pointAt(pts, cum, s)
			if not inSquare(toSq, x, z) then
				sEnter = s
				break
			end
			s -= SAMPLE
		end
	end
	local switch = math.clamp((sExit + sEnter) / 2, 0, length)
	if not fromSq or not toSq then
		switch = length * ((way.blend[1] + way.blend[2]) / 2)
	end
	-- the way back reaches `from` where it enters its square (past a crossed land: Go-to's way out, Logic/MapRoute)
	local back = switch
	if sLeave and sLeave < sExit - SAMPLE then
		back = sLeave
	end
	return {
		id = way.id,
		from = way.from,
		to = way.to,
		half = way.half,
		pts = pts,
		cum = cum,
		length = length,
		switch = switch,
		back = back,
		blend = way.blend,
		land = way.land,
		fromGround = ownLandAt(way.from, pts[1][1], pts[1][2]) or way.from,
		toGround = way.land or way.to,
	}
end

local wayCache: { WayGeo }? = nil
-- The walked ways with their lengths and switch points.
function WorldRegions.ways(): { WayGeo }
	if wayCache then
		return wayCache
	end
	local list: { WayGeo } = {}
	for _, way in WorldWays do
		if #way.pts >= 2 then
			table.insert(list, buildWay(way))
		end
	end
	wayCache = list
	return list
end

function WorldRegions.way(id: string): WayGeo?
	for _, geo in WorldRegions.ways() do
		if geo.id == id then
			return geo
		end
	end
	return nil
end

-- Distance from (x, z) to the way's polyline and the distance along the way of the nearest point.
function WorldRegions.project(geo: WayGeo, x: number, z: number): (number, number)
	local best, along = math.huge, 0
	local pts = geo.pts
	for i = 2, #pts do
		local ax, az = pts[i - 1][1], pts[i - 1][2]
		local bx, bz = pts[i][1], pts[i][2]
		local vx, vz = bx - ax, bz - az
		local len2 = vx * vx + vz * vz
		local f = if len2 > 0 then math.clamp(((x - ax) * vx + (z - az) * vz) / len2, 0, 1) else 0
		local px, pz = ax + vx * f, az + vz * f
		local d = math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
		if d < best then
			best = d
			along = geo.cum[i - 1] + (geo.cum[i] - geo.cum[i - 1]) * f
		end
	end
	return best, along
end

-- The world point `along` studs on the way.
function WorldRegions.pointOn(geo: WayGeo, along: number): (number, number)
	return pointAt(geo.pts, geo.cum, along)
end

-- The way whose corridor holds (x, z) (the nearest one), with the distance along it. Owner 2026-12-17: a way that
-- crosses a land it does not end on (Wolf Gorge over Podgórze) is that land's road there: no way holds the point.
function WorldRegions.wayAt(x: number, z: number): (WayGeo?, number)
	local found: WayGeo?, foundAlong, foundDist = nil, 0, math.huge
	local inLand: string? = nil
	for _, sq in landSquares() do
		if inSquare(sq, x, z) then
			inLand = sq.id
		end
	end
	for _, geo in WorldRegions.ways() do
		if inLand and geo.land ~= inLand then
			continue
		end
		local d, along = WorldRegions.project(geo, x, z)
		if d <= geo.half + WorldRegions.MARGIN and d < foundDist then
			found, foundAlong, foundDist = geo, along, d
		end
	end
	return found, foundAlong
end

-- 2026-12-22: the ground a map-relative point of `mapId` stands on, for Go-to (Logic/MapRoute): the map itself, or a
-- land of it that a walked way ends on (Mill Vale, Owcze Pastwiska). Their hills shut them off from the map's own
-- square: the way between the two runs through the city. On a way's corridor past its land's edge (the map there holds
-- a little longer, HYSTERESIS) the ground is the way's end on that map.
function WorldRegions.groundOf(mapId: string, x: number, z: number): string
	local at = Maps.origin(mapId)
	if not at or not WorldLayout.isOpen(mapId) then
		return mapId
	end
	local wx, wz = at.x + x, at.z + z
	local land = ownLandAt(mapId, wx, wz)
	if land then
		return land
	end
	local own = squareOf(mapId)
	if own and inSquare(own, wx, wz) then
		return mapId
	end
	local geo = WorldRegions.wayAt(wx, wz)
	if geo then
		if geo.from == mapId then
			return geo.fromGround
		elseif geo.to == mapId then
			return geo.toGround
		end
	end
	return mapId
end

-- The open map with the square nearest to (x, z) (S4: a land's square counts for its map).
function WorldRegions.nearest(x: number, z: number): string
	local best, bestD = WorldLayout.PROTO_OPEN[1], math.huge
	for _, sq in WorldRegions.squares() do
		local d = squareDistance(sq, x, z)
		if d < bestD then
			best, bestD = sq.id, d
		end
	end
	for _, sq in landSquares() do
		local d = squareDistance(sq, x, z)
		if d < bestD then
			best, bestD = sq.map, d
		end
	end
	return best
end

-- S4: the distance from (x, z) to the nearest square of `mapId` (its own or one of its lands'), math.huge without one.
local function mapDistance(mapId: string, x: number, z: number): number
	local best = math.huge
	local own = squareOf(mapId)
	if own then
		best = squareDistance(own, x, z)
	end
	for _, sq in landSquares() do
		if sq.map == mapId then
			best = math.min(best, squareDistance(sq, x, z))
		end
	end
	return best
end

-- The map of the world point (x, z) for a player now on `current` (rules at the top). Never nil.
function WorldRegions.locate(x: number, z: number, current: string): Place
	if not WorldLayout.isOpen(current) then
		return { map = current }
	end
	local geo, along = WorldRegions.wayAt(x, z)
	if geo then
		local map: string
		if current == geo.from then
			map = if along > geo.switch + WorldRegions.HYSTERESIS then geo.to else geo.from
		elseif current == geo.to then
			map = if along < geo.switch - WorldRegions.HYSTERESIS then geo.from else geo.to
		else
			map = if along > geo.switch then geo.to else geo.from
		end
		local length = math.max(geo.length, 1)
		return { map = map, way = geo.id, along = along, t = along / length, switchT = geo.switch / length }
	end
	local here = squareOf(current)
	if here and inSquare(here, x, z, WorldRegions.HYSTERESIS) then
		return { map = current }
	end
	for _, sq in landSquares() do
		if sq.map == current and inSquare(sq, x, z, WorldRegions.HYSTERESIS) then
			return { map = current }
		end
	end
	for _, sq in WorldRegions.squares() do
		if inSquare(sq, x, z) then
			return { map = sq.id }
		end
	end
	for _, sq in landSquares() do
		if inSquare(sq, x, z) then
			return { map = sq.map }
		end
	end
	if mapDistance(current, x, z) <= WorldRegions.KEEP then
		return { map = current }
	end
	return { map = WorldRegions.nearest(x, z) }
end

-- The map alone (`locate` without the way's details).
function WorldRegions.mapAt(x: number, z: number, current: string): string
	return WorldRegions.locate(x, z, current).map
end

-- True when (x, z) belongs to `mapId` in the open world: inside its square or on a way with that end. Saved positions
-- (CharacterService) and their checks on load (WorldService.ResolveLocation) use it.
function WorldRegions.belongs(mapId: string, x: number, z: number): boolean
	if not WorldLayout.isOpen(mapId) then
		return false
	end
	local sq = squareOf(mapId)
	if sq and inSquare(sq, x, z) then
		return true
	end
	for _, land in landSquares() do
		if land.map == mapId and inSquare(land, x, z) then
			return true
		end
	end
	local geo = WorldRegions.wayAt(x, z)
	return geo ~= nil and (geo.from == mapId or geo.to == mapId)
end

-- Open maps whose square lies within `radius` (default NEAR) of (x, z), `current` first (client detail: the map left
-- behind stays built while near). Only `current` off the one world.
function WorldRegions.near(x: number, z: number, current: string, radius: number?): { string }
	local list = { current }
	if not WorldLayout.isOpen(current) then
		return list
	end
	local reach = radius or WorldRegions.NEAR
	for _, sq in WorldRegions.squares() do
		if sq.id ~= current and squareDistance(sq, x, z) <= reach then
			table.insert(list, sq.id)
		end
	end
	return list
end

-- True when the world point (x, z) is land of the continuous world other than `ownMap`'s own square: inside another
-- open map's square or on a walked way, each grown by `pad` studs, or on the filler mountains between the squares
-- (S2, Logic/WorldFiller: the point or one `pad` studs off it on an axis) (HorizonController: the painted land past a
-- map's edge must not stand on the neighbour's ground, in the gorge or in the mountains). False off the one world.
function WorldRegions.covered(x: number, z: number, ownMap: string, pad: number): boolean
	if not WorldLayout.isOpen(ownMap) then
		return false
	end
	for _, sq in WorldRegions.squares() do
		if sq.id ~= ownMap and inSquare(sq, x, z, pad) then
			return true
		end
	end
	-- S4: a land is real ground for every map's horizon, its own map's too (it lies outside that map's square)
	for _, sq in landSquares() do
		if inSquare(sq, x, z, pad) then
			return true
		end
	end
	for _, geo in WorldRegions.ways() do
		local d = WorldRegions.project(geo, x, z)
		if d <= geo.half + WorldRegions.MARGIN + pad then
			return true
		end
	end
	for _, p in { { 0, 0 }, { pad, 0 }, { -pad, 0 }, { 0, pad }, { 0, -pad } } do
		if WorldFiller.isFiller(x + p[1], z + p[2]) then
			return true
		end
	end
	return false
end

-- Owner 2026-12-17 (the one world is the only layout): whether a position saved on `mapId` still lies on that map: in
-- its square, or (an open map) on one of its lands or a walked way ending on it. A position saved under the old portal
-- layout (the regions 4000 studs apart, x 4000-16000) is not: the character lands at the map's arrival point instead
-- (WorldService.ResolveLocation: the map's spawn). Caves, dungeons and the arena never moved.
function WorldRegions.savedOnMap(mapId: string, x: number, z: number): boolean
	local map = Maps.get(mapId)
	if not map then
		return false
	end
	if math.abs(x - map.offset.x) <= map.size.x / 2 and math.abs(z - map.offset.z) <= map.size.z / 2 then
		return true
	end
	return WorldRegions.belongs(mapId, x, z)
end

return table.freeze(WorldRegions)
