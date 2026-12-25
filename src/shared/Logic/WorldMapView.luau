--!strict
-- World map window (audit R01 mapa-okno; owner 2026-12-25: one map of the whole world, "po przyblizeniu widac co raz
-- wiecej"): the pure geometry of the one-world view (UI/Screens/WorldMap). The world is one canvas in world studs at
-- every zoom, from the whole world in the window (`farthest`) down to CLOSEST screen pixels a stud; its marks come from
-- Logic/WorldAtlas, its picture from Data/WorldPicture (`tiles`: the pieces a view needs).
-- Pure (Lune).

local Maps = require("../Data/Maps")
local WorldLayout = require("../Data/WorldLayout")
local WorldPicture = require("../Data/WorldPicture")
local WorldRegions = require("./WorldRegions")
local WorldWays = require("../Data/WorldWays")

local WorldMapView = {}

WorldMapView.WORLD = "world" -- the pseudo map id of the world canvas (never a Data/Maps id)
WorldMapView.CLOSEST = 1.3 -- screen pixels per stud at the closest zoom
WorldMapView.PHONE_FARTHEST = 0.09 -- a phone never zooms out past this: the names would not fit any more
WorldMapView.OPEN = 0.34 -- where the window opens, on the player
WorldMapView.TILES_FROM = 0.17 -- the sharper tiles from this zoom on (Logic/WorldAtlas.TIERS: the middle one)
WorldMapView.CITY_FROM = 0.5 -- and the city's own tile
WorldMapView.SLACK = 0.3 -- share of the view that may lie past the world's edge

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

-- Regions of the one world, in Data/WorldLayout.PROTO_OPEN order.
function WorldMapView.regions(): { Region }
	local out: { Region } = {}
	for _, id in WorldLayout.PROTO_OPEN do
		local map = Maps.get(id)
		local at = Maps.origin(id)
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

function WorldMapView.region(id: string): Region?
	for _, region in WorldMapView.regions() do
		if region.id == id then
			return region
		end
	end
	return nil
end

-- World rectangle of the world's canvas: the picture's frame (Data/WorldPicture).
function WorldMapView.bounds(): Bounds
	local f = WorldPicture.FRAME
	return {
		x0 = f.x,
		z0 = f.z,
		x1 = f.x + f.w,
		z1 = f.z + f.h,
		cx = f.x + f.w / 2,
		cz = f.z + f.h / 2,
		w = f.w,
		h = f.h,
	}
end

-- The walked ways as roads (world studs; Data/WorldWays).
function WorldMapView.roads(): { Road }
	local out: { Road } = {}
	for _, way in WorldWays do
		table.insert(out, { id = way.id, pts = way.pts, half = way.half })
	end
	return out
end

-- The passes (P9): every walked way into a region of higher levels than the one it leaves, its symbol where the map
-- changes on it (WorldRegions' switch point) and its level (Data/WorldWays minLevel, 2026-12-17; else the higher
-- region's first level).
function WorldMapView.passes(): { Pass }
	local out: { Pass } = {}
	local wayLevel: { [string]: number } = {}
	for _, way in WorldWays do
		wayLevel[way.id] = way.minLevel
	end
	for _, geo in WorldRegions.ways() do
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

-- Map-relative point of an open map -> world studs (nil for a map without a place).
function WorldMapView.toWorld(mapId: string, x: number, z: number): (number?, number?)
	local at = Maps.origin(mapId)
	if not at then
		return nil, nil
	end
	return x + at.x, z + at.z
end

-- The region whose square holds (or lies nearest to) the world point.
function WorldMapView.regionAt(x: number, z: number): string
	return WorldRegions.nearest(x, z)
end

-- Zoom ----------------------------------------------------------------------------------------------------------------
-- A view: `x`, `z` the canvas point in its middle, `scale` screen pixels per stud, `w` x `h` screen pixels.

-- The farthest zoom of a view: the whole world in it (a phone: not past PHONE_FARTHEST).
function WorldMapView.farthest(w: number, h: number, phone: boolean): number
	local b = WorldMapView.bounds()
	local fit = WorldMapView.fit(b.w, b.h, w, h)
	return if phone then math.max(fit, WorldMapView.PHONE_FARTHEST) else fit
end

-- The zoom at which `studsW` x `studsH` fill a view.
function WorldMapView.fit(studsW: number, studsH: number, w: number, h: number): number
	return math.clamp(math.min(w / math.max(studsW, 1), h / math.max(studsH, 1)), 0.01, WorldMapView.CLOSEST)
end

-- The new middle of a view after a zoom from `scale` to `next` that keeps the point under the pointer where it is
-- (`dx`, `dy`: the pointer's screen pixels from the view's middle).
function WorldMapView.zoomAt(
	x: number,
	z: number,
	scale: number,
	next: number,
	dx: number,
	dy: number
): (number, number)
	return x + dx / scale - dx / next, z + dy / scale - dy / next
end

-- One axis of `clampMiddle`: a close view may pass the edge by SLACK of itself, less and less as it grows to the size
-- of the world; one wider than the world stays on its middle.
local function clampAxis(at: number, from: number, size: number, viewStuds: number): number
	if viewStuds >= size then
		return from + size / 2
	end
	local reach = viewStuds * (0.5 - WorldMapView.SLACK * math.min(1, 2 * (1 - viewStuds / size)))
	return math.clamp(at, from + reach, from + size - reach)
end

-- Keeps a view's middle where the view still shows the world `box` (studs).
function WorldMapView.clampMiddle(
	x: number,
	z: number,
	scale: number,
	w: number,
	h: number,
	box: Bounds?
): (number, number)
	local b = box or WorldMapView.bounds()
	return clampAxis(x, b.x0, b.w, w / scale), clampAxis(z, b.z0, b.h, h / scale)
end

-- The picture's tiles a view needs: indices into WorldPicture.tiles, and whether the city's own tile too.
function WorldMapView.tiles(x: number, z: number, scale: number, w: number, h: number): ({ [number]: boolean }, boolean)
	local out: { [number]: boolean } = {}
	local hw, hh = w / 2 / scale, h / 2 / scale
	local function seen(tile: WorldPicture.Tile): boolean
		return tile.x < x + hw and tile.x + tile.w > x - hw and tile.z < z + hh and tile.z + tile.h > z - hh
	end
	if scale >= WorldMapView.TILES_FROM then
		for i, tile in WorldPicture.tiles do
			if seen(tile) then
				out[i] = true
			end
		end
	end
	return out, scale >= WorldMapView.CITY_FROM and seen(WorldPicture.city)
end

-- Points every `step` studs along a line of world points, those inside the rectangle only (the dots of a route on
-- the map), at most `most`. The ends stay free: a dot starts one step after the first point.
function WorldMapView.dots(
	pts: { { number } },
	step: number,
	x0: number,
	z0: number,
	x1: number,
	z1: number,
	most: number
): { { number } }
	local out: { { number } } = {}
	local left = step -- studs to the next dot
	for i = 2, #pts do
		local a, b = pts[i - 1], pts[i]
		local dx, dz = b[1] - a[1], b[2] - a[2]
		local length = math.sqrt(dx * dx + dz * dz)
		local at = left
		while at < length do
			local x, z = a[1] + dx * at / length, a[2] + dz * at / length
			if x >= x0 and x <= x1 and z >= z0 and z <= z1 then
				if #out >= most then
					return out
				end
				table.insert(out, { x, z })
			end
			at += step
		end
		left = at - length
	end
	return out
end

return table.freeze(WorldMapView)
