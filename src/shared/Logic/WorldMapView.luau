--!strict
-- Open world map window (audit R01 mapa-okno P1, P3, P9; S3, owner 2026-12-17): the pure geometry of the one-world
-- view of the world map (UI/Screens/WorldMap). With the open world on (Data/WorldLayout.proto) the window shows one
-- world at three zoom levels:
--   "world"  every open region on one canvas at its world place (WORLD: a pseudo map id), its relief, name and
--            levels, the walked ways as roads, the passes (with their level and a lock while the character is under
--            it) and the wagon outposts;
--   "region" one region's canvas (the old map view) with the neighbour regions dimmed round its edges;
--   "local"  the same canvas at the closer zooms.
-- The wheel and the pinch go on past the farthest zoom of a region into the world and past the world's closest
-- zoom into the region under the view's middle: `pickZoom` keeps the studs per pixel close across the switch.
-- P3 fog: a region the character has not been to (character.visitedMaps, written also when walked in since S2, or the
-- map it stands on) is under fog on the world view (its outline, name, levels and roads stay). The city never is.
-- Pure (Lune): the layout is explicit (`on` nil = the running place, WorldLayout.proto: false in Lune).

local Maps = require("../Data/Maps")
local WorldLayout = require("../Data/WorldLayout")
local WorldRegions = require("./WorldRegions")
local WorldWays = require("../Data/WorldWays")

local WorldMapView = {}

WorldMapView.WORLD = "world" -- the pseudo map id of the world canvas (never a Data/Maps id)
WorldMapView.MARGIN = 220 -- studs of dark ground round the outermost region squares
WorldMapView.SWITCH = 1.12 -- a zoom switch between canvases moves the studs per pixel at least this much
WorldMapView.INSET = 140 -- studs inside a neighbour's square where its name stands on a region's canvas

export type Level = "world" | "region" | "local"

export type Region = {
	id: string,
	nameKey: string,
	cx: number, -- world centre
	cz: number,
	hx: number, -- half the playable size
	hz: number,
	side: number, -- side of the sketch / relief square (the larger size), centred on the map
	minLevel: number,
	maxLevel: number,
}

export type Bounds = { x0: number, z0: number, x1: number, z1: number, cx: number, cz: number, w: number, h: number }

export type Pass = { id: string, from: string, to: string, x: number, z: number, level: number }

export type Road = { id: string, pts: { { number } }, half: number }

local function use(on: boolean?): boolean
	return if on == nil then WorldLayout.proto else on
end

-- Regions of the one world, in Data/WorldLayout.PROTO_OPEN order (empty with the open world off).
function WorldMapView.regions(on: boolean?): { Region }
	local layout = use(on)
	local out: { Region } = {}
	if not layout then
		return out
	end
	for _, id in WorldLayout.PROTO_OPEN do
		local map = Maps.get(id)
		local at = Maps.origin(id, layout)
		if map and at then
			table.insert(out, {
				id = id,
				nameKey = map.nameKey,
				cx = at.x,
				cz = at.z,
				hx = map.size.x / 2,
				hz = map.size.z / 2,
				side = math.max(map.size.x, map.size.z),
				minLevel = map.minLevel,
				maxLevel = map.maxLevel,
			})
		end
	end
	return out
end

function WorldMapView.region(id: string, on: boolean?): Region?
	for _, region in WorldMapView.regions(on) do
		if region.id == id then
			return region
		end
	end
	return nil
end

-- World rectangle of the world canvas: every region's sketch square and MARGIN round them.
function WorldMapView.bounds(on: boolean?): Bounds
	local x0, z0, x1, z1 = math.huge, math.huge, -math.huge, -math.huge
	for _, r in WorldMapView.regions(on) do
		x0 = math.min(x0, r.cx - r.side / 2)
		z0 = math.min(z0, r.cz - r.side / 2)
		x1 = math.max(x1, r.cx + r.side / 2)
		z1 = math.max(z1, r.cz + r.side / 2)
	end
	if x0 > x1 then
		x0, z0, x1, z1 = 0, 0, 0, 0
	end
	x0, z0, x1, z1 =
		x0 - WorldMapView.MARGIN, z0 - WorldMapView.MARGIN, x1 + WorldMapView.MARGIN, z1 + WorldMapView.MARGIN
	return { x0 = x0, z0 = z0, x1 = x1, z1 = z1, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, w = x1 - x0, h = z1 - z0 }
end

-- The walked ways as roads (world studs; Data/WorldWays), empty with the open world off.
function WorldMapView.roads(on: boolean?): { Road }
	local out: { Road } = {}
	if not use(on) then
		return out
	end
	for _, way in WorldWays do
		table.insert(out, { id = way.id, pts = way.pts, half = way.half })
	end
	return out
end

-- The passes (P9): every walked way into a region of higher levels than the one it leaves, its symbol where the map
-- changes on it (WorldRegions' switch point) and its level (Data/WorldWays minLevel, 2026-12-17; else the higher
-- region's first level).
function WorldMapView.passes(on: boolean?): { Pass }
	local out: { Pass } = {}
	if not use(on) then
		return out
	end
	local wayLevel: { [string]: number } = {}
	for _, way in WorldWays do
		wayLevel[way.id] = way.minLevel
	end
	for _, geo in WorldRegions.ways(on) do
		local a, b = Maps.get(geo.from), Maps.get(geo.to)
		local low = math.min(a and a.minLevel or 1, b and b.minLevel or 1)
		local level = wayLevel[geo.id] or math.max(a and a.minLevel or 1, b and b.minLevel or 1)
		if level > low then
			local x, z = WorldRegions.pointOn(geo, geo.switch)
			table.insert(out, { id = geo.id, from = geo.from, to = geo.to, x = x, z = z, level = level })
		end
	end
	return out
end

-- Whether the character stands under the pass's level (its lock shows).
function WorldMapView.locked(pass: Pass, level: number): boolean
	return level < pass.level
end

-- P3: whether a region lies under fog for a character on `here` at `level` that visited `visited`.
function WorldMapView.fogged(regionId: string, visited: { [string]: boolean }?, here: string?, _level: number): boolean
	if regionId == "city" or regionId == here or (visited ~= nil and visited[regionId] == true) then
		return false
	end
	return Maps.get(regionId) ~= nil
end

-- Map-relative point of an open map -> world studs (nil for a map without a place).
function WorldMapView.toWorld(mapId: string, x: number, z: number, on: boolean?): (number?, number?)
	local at = Maps.origin(mapId, use(on))
	if not at then
		return nil, nil
	end
	return x + at.x, z + at.z
end

-- The region whose square holds (or lies nearest to) the world point.
function WorldMapView.regionAt(x: number, z: number, on: boolean?): string
	return WorldRegions.nearest(x, z, use(on))
end

-- Whether a point on `mapId` can be drawn on the canvas of `canvasId` (the world, or another open region's canvas).
function WorldMapView.shares(canvasId: string, mapId: string, on: boolean?): boolean
	if canvasId == mapId then
		return true
	end
	local layout = use(on)
	if not WorldLayout.isOpen(mapId, layout) then
		return false
	end
	return canvasId == WorldMapView.WORLD or WorldLayout.isOpen(canvasId, layout)
end

-- Where a neighbour's name stands on a region's canvas: the point of its square nearest to the region's centre,
-- INSET studs inside it (world studs).
function WorldMapView.labelSpot(regionId: string, neighbourId: string, on: boolean?): (number, number)
	local here = WorldMapView.region(regionId, on)
	local other = WorldMapView.region(neighbourId, on)
	if not here or not other then
		return 0, 0
	end
	local inset = math.min(WorldMapView.INSET, other.hx, other.hz)
	local x = math.clamp(here.cx, other.cx - other.hx + inset, other.cx + other.hx - inset)
	local z = math.clamp(here.cz, other.cz - other.hz + inset, other.cz + other.hz - inset)
	return x, z
end

-- The zoom level the window shows.
function WorldMapView.levelOf(selected: string, zoomIndex: number, base: number): Level
	if selected == WorldMapView.WORLD then
		return "world"
	end
	return if zoomIndex <= base then "region" else "local"
end

-- Zoom index on a canvas of `scale` pixels per stud (at zoom 1) for a switch from `current` pixels per stud:
-- `dir` > 0 (zooming in) the first index in lo..hi at least SWITCH times closer, else hi; `dir` < 0 the last index
-- at least SWITCH times farther, else lo.
function WorldMapView.pickZoom(
	zooms: { number },
	scale: number,
	current: number,
	dir: number,
	lo: number?,
	hi: number?
): number
	local first, last = lo or 1, hi or #zooms
	if dir > 0 then
		for i = first, last do
			if zooms[i] * scale >= current * WorldMapView.SWITCH then
				return i
			end
		end
		return last
	end
	for i = last, first, -1 do
		if zooms[i] * scale <= current / WorldMapView.SWITCH then
			return i
		end
	end
	return first
end

-- The closest zoom index (up to `hi`) at which content of w x h pixels (zoom 1) fits a view of vw x vh pixels.
function WorldMapView.fitZoom(zooms: { number }, w: number, h: number, vw: number, vh: number, hi: number?): number
	local best = 1
	for i = 1, hi or #zooms do
		if w * zooms[i] <= vw and h * zooms[i] <= vh then
			best = i
		end
	end
	return best
end

return table.freeze(WorldMapView)
