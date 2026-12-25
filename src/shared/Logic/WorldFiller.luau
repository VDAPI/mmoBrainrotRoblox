--!strict
-- The mountains between the squares of the open world (S2, docs/zespol/swiat/PLAN.md §4; Data/WorldLayout): the maps
-- are squares with gaps between them (332 studs between Duskwood and the Frost Peaks, the corners round the city).
-- Every map writes its square plus a MARGIN of terrain; what lies past those margins between two maps would be void
-- from the ground and on the minimap. This module says which world points are "filler": high, unclimbable mountains
-- written at startup by World/FillerWriter (heights: Logic/FillerTerrain), with invisible walls where they meet a way.
--
-- A point is classified (`classify`), in this order:
--   "map"       inside the terrain a map writes itself (an open map's square plus its margin, `written`), the square
--               of any other map (caves, dungeons, the arena: `blocked`), or an `extra` rectangle (a pass's strip,
--               Logic/PassGap: the passes write it themselves);
--   "corridor"  within CORRIDOR studs past a walked way's floor (Data/WorldWays): the passes own that ground (S5: not a
--               tunnel way's, Data/Terrain/Tunnels: the mountains stand over it);
--   "filler"    between two open maps: their written rectangles both lie within REACH and on different sides of the
--               point (directions at least BETWEEN degrees apart), so the gaps between squares and the inner corners
--               fill, and nothing grows past the world's outer edge (there each map's own rim stands, Logic/MapRim);
--   "void"      anything else (the outside of the world; the horizon is painted there, HorizonController).
-- Pure (Lune), light (no terrain modules): Logic/WorldRegions.covered asks it on the client. `on` (nil = true): tests
-- may ask for the world without its filler (false: every point is "void"). Owner 2026-12-17: the one world is the
-- only layout.

local Lands = require("../Data/Lands")
local Maps = require("../Data/Maps")
local Steps = require("./Steps")
local WorldLayout = require("../Data/WorldLayout")
local WorldWays = require("../Data/WorldWays")

local WorldFiller = {}

WorldFiller.MARGIN = 64 -- = the maps' terrain margin (World/TownTerrainWriter.MARGIN, Layouts/meadows, Data/Terrain)
WorldFiller.BLOCK = 64 -- = World/TerrainWriter.BLOCK
WorldFiller.REACH = 480 -- studs from a point to the written terrain of both maps it lies between
WorldFiller.BETWEEN = 80 -- degrees between the directions to the two maps (90 = an inner corner, 180 = a gap)
WorldFiller.CORRIDOR = 140 -- studs past a way's floor left to the passes (their walls, mountains and fade)
WorldFiller.OTHER_PAD = 200 -- studs round the square of a map outside the open world (World/WorldBuilder clears 400)
WorldFiller.WALL_STEP = 16 -- studs between the samples of the invisible walls' outline

export type Rect = { id: string, x1: number, z1: number, x2: number, z2: number }
export type Class = "map" | "corridor" | "filler" | "void"

local function use(on: boolean?): boolean
	return if on == nil then true else on
end

-- How far past its centre a TerrainWriter square of `half` + `margin` reaches on its positive side: whole blocks from
-- -half - margin (the last block may overshoot the square; Logic/PassGap.writtenMax).
function WorldFiller.writtenMax(half: number, margin: number): number
	local from = -half - margin
	local to = half + margin
	local blocks = (to - 1 - from) // WorldFiller.BLOCK + 1
	return from + blocks * WorldFiller.BLOCK
end

local writtenCache: { [boolean]: { Rect } } = {}
-- World rectangles of the terrain each open map writes itself (its square, the margin, the last block's overshoot).
-- S4: and each land of the open world (Data/Lands; World/LandWriter writes its square and margin the same way).
function WorldFiller.written(on: boolean?): { Rect }
	local layout = use(on)
	local cached = writtenCache[layout]
	if cached then
		return cached
	end
	local list: { Rect } = {}
	if layout then
		for _, id in WorldLayout.PROTO_OPEN do
			local def = Maps.get(id)
			local at = Maps.origin(id)
			if def and at then
				local half = def.size.x / 2
				local far = WorldFiller.writtenMax(half, WorldFiller.MARGIN)
				local near = half + WorldFiller.MARGIN
				table.insert(list, { id = id, x1 = at.x - near, z1 = at.z - near, x2 = at.x + far, z2 = at.z + far })
			end
		end
		-- a land's writer clips its blocks to its rectangle plus the margin exactly (World/LandWriter: no overshoot)
		for _, land in Lands.active(layout) do
			local mx, mz = land.hx + WorldFiller.MARGIN, land.hz + WorldFiller.MARGIN
			table.insert(list, { id = land.id, x1 = land.x - mx, z1 = land.z - mz, x2 = land.x + mx, z2 = land.z + mz })
		end
	end
	writtenCache[layout] = list
	return list
end

local blockedCache: { [boolean]: { Rect } } = {}
-- Squares (grown by OTHER_PAD) of every map outside the open world: never filled.
function WorldFiller.blocked(on: boolean?): { Rect }
	local layout = use(on)
	local cached = blockedCache[layout]
	if cached then
		return cached
	end
	local list: { Rect } = {}
	if layout then
		local ids = {}
		for id in Maps.byId do
			table.insert(ids, id)
		end
		table.sort(ids)
		for _, id in ids do
			local def = Maps.byId[id]
			local at = Maps.origin(id)
			if at and not WorldLayout.isOpen(id) then
				local hx, hz = def.size.x / 2 + WorldFiller.OTHER_PAD, def.size.z / 2 + WorldFiller.OTHER_PAD
				table.insert(list, { id = id, x1 = at.x - hx, z1 = at.z - hz, x2 = at.x + hx, z2 = at.z + hz })
			end
		end
	end
	blockedCache[layout] = list
	return list
end

-- Bounding box of the open maps' written terrain (filler never lies outside it: it is always between two of them).
function WorldFiller.bounds(on: boolean?): (number, number, number, number)
	local x1, z1, x2, z2 = math.huge, math.huge, -math.huge, -math.huge
	for _, r in WorldFiller.written(on) do
		x1, z1 = math.min(x1, r.x1), math.min(z1, r.z1)
		x2, z2 = math.max(x2, r.x2), math.max(z2, r.z2)
	end
	return x1, z1, x2, z2
end

function WorldFiller.inRect(r: Rect, x: number, z: number): boolean
	return x >= r.x1 and x <= r.x2 and z >= r.z1 and z <= r.z2
end

-- The nearest point of a rectangle and the distance to it (0 inside).
function WorldFiller.nearestIn(r: Rect, x: number, z: number): (number, number, number)
	local px, pz = math.clamp(x, r.x1, r.x2), math.clamp(z, r.z1, r.z2)
	return px, pz, math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
end

-- Distance from (x, z) to a polyline of { x, z } points.
local function lineDistance(pts: { { number } }, x: number, z: number): number
	local best = math.huge
	for i = 2, #pts do
		local ax, az = pts[i - 1][1], pts[i - 1][2]
		local vx, vz = pts[i][1] - ax, pts[i][2] - az
		local len2 = vx * vx + vz * vz
		local f = if len2 > 0 then math.clamp(((x - ax) * vx + (z - az) * vz) / len2, 0, 1) else 0
		local d = math.sqrt((x - ax - vx * f) ^ 2 + (z - az - vz * f) ^ 2)
		if d < best then
			best = d
		end
	end
	return best
end

-- The bounding box { x1, z1, x2, z2 } of a way's points: a point farther from it than the corridor needs no look at the
-- way's segments (2026-12-24: the filler asks this for over a million columns when the server starts).
local wayBoxes: { [any]: { number } } = {}
local function wayBox(pts: { { number } }): { number }
	local known = wayBoxes[pts]
	if known then
		return known
	end
	local x1, z1, x2, z2 = math.huge, math.huge, -math.huge, -math.huge
	for _, p in pts do
		x1, z1 = math.min(x1, p[1]), math.min(z1, p[2])
		x2, z2 = math.max(x2, p[1]), math.max(z2, p[2])
	end
	local box = { x1, z1, x2, z2 }
	wayBoxes[pts] = box
	return box
end

-- True when (x, z) lies within CORRIDOR studs past the floor of a walked way (+ `pad`). S4: a way into a land
-- (Data/WorldWays `land`) runs inside the city's and the land's squares, with no pass to own a corridor round it.
function WorldFiller.nearWay(x: number, z: number, on: boolean?, pad: number?): boolean
	if not use(on) then
		return false
	end
	for _, way in WorldWays do
		-- S5: a tunnel way runs under the rock; the mountains grow over it (World/TunnelWriter carves it)
		if way.tunnel then
			continue
		end
		-- S4: a way into a land (Data/Lands) runs inside the city's and the land's squares only
		if way.land == nil and #way.pts >= 2 then
			local reach = way.half + WorldFiller.CORRIDOR + (pad or 0)
			local box, far = wayBox(way.pts), reach + 1 -- (a stud to spare: the box only leaves out)
			if
				x >= box[1] - far
				and x <= box[3] + far
				and z >= box[2] - far
				and z <= box[4] + far
				and lineDistance(way.pts, x, z) <= reach
			then
				return true
			end
		end
	end
	return false
end

local COS_BETWEEN = math.cos(math.rad(WorldFiller.BETWEEN))

-- True when two open maps' written terrain lies within REACH of (x, z) on different sides of it.
local function between(x: number, z: number, written: { Rect }): boolean
	local dirs: { { number } } = {}
	for _, r in written do
		local px, pz, d = WorldFiller.nearestIn(r, x, z)
		if d > 0 and d <= WorldFiller.REACH then
			table.insert(dirs, { (px - x) / d, (pz - z) / d })
		end
	end
	for i = 1, #dirs do
		for j = i + 1, #dirs do
			if dirs[i][1] * dirs[j][1] + dirs[i][2] * dirs[j][2] <= COS_BETWEEN then
				return true
			end
		end
	end
	return false
end

-- What lies at the world point (x, z) under the layout (rules at the top). `extra`: more rectangles that count as a
-- map's own terrain (the passes' strips, Logic/FillerTerrain).
function WorldFiller.classify(x: number, z: number, on: boolean?, extra: { Rect }?): Class
	local layout = use(on)
	if not layout then
		return "void"
	end
	local written = WorldFiller.written(layout)
	for _, r in written do
		if WorldFiller.inRect(r, x, z) then
			return "map"
		end
	end
	for _, r in WorldFiller.blocked(layout) do
		if WorldFiller.inRect(r, x, z) then
			return "map"
		end
	end
	local strips: { Rect } = extra or {}
	for _, r in strips do
		if WorldFiller.inRect(r, x, z) then
			return "map"
		end
	end
	if WorldFiller.nearWay(x, z, layout) then
		return "corridor"
	end
	if between(x, z, written) then
		return "filler"
	end
	return "void"
end

function WorldFiller.isFiller(x: number, z: number, on: boolean?): boolean
	return WorldFiller.classify(x, z, on) == "filler"
end

-- The filler of one block (World/FillerWriter): a function saying what `classify(x, z, on, extra) == "filler"` says for
-- the points of the rectangle [x1, x2] x [z1, z2], or nil when no point of it is filler. Only what is near the block is
-- asked, the rule most points fail (`between`) before the ways.
function WorldFiller.fillsIn(
	x1: number,
	z1: number,
	x2: number,
	z2: number,
	on: boolean?,
	extra: { Rect }?
): ((x: number, z: number) -> boolean)?
	local layout = use(on)
	local none: { Rect } = {}
	local near: { Rect } = {} -- the maps' terrain in REACH of the block
	local over: { Rect } = {} -- the rectangles that own points of the block
	for _, r in WorldFiller.written(layout) do
		local dx, dz = math.max(r.x1 - x2, 0, x1 - r.x2), math.max(r.z1 - z2, 0, z1 - r.z2)
		if math.max(dx, dz) <= WorldFiller.REACH then
			table.insert(near, r)
		end
	end
	if #near < 2 then
		return nil
	end
	for _, list in { near, WorldFiller.blocked(layout), extra or none } do
		for _, r in list do
			if r.x1 <= x2 and r.x2 >= x1 and r.z1 <= z2 and r.z2 >= z1 then
				if r.x1 <= x1 and r.x2 >= x2 and r.z1 <= z1 and r.z2 >= z2 then
					return nil
				end
				table.insert(over, r)
			end
		end
	end
	return function(x: number, z: number): boolean
		for _, r in over do
			if x >= r.x1 and x <= r.x2 and z >= r.z1 and z <= r.z2 then
				return false
			end
		end
		return between(x, z, near) and not WorldFiller.nearWay(x, z, layout)
	end
end

-- Weights of the open maps at (x, z) (by the distance to their written terrain, summing to 1): the filler's height
-- and its rock take after the maps round it (snow by the Frost Peaks, basalt by the Ashen Wastes).
function WorldFiller.weights(x: number, z: number, on: boolean?): { [string]: number }
	local out: { [string]: number } = {}
	local total = 0
	for _, r in WorldFiller.written(on) do
		local _, _, d = WorldFiller.nearestIn(r, x, z)
		local w = 1 / (d + 60) ^ 2
		out[r.id] = w
		total += w
	end
	if total > 0 then
		for id, w in out do
			out[id] = w / total
		end
	end
	return out
end

-- The open map whose written terrain is nearest to (x, z) (ties: the order of WorldLayout.PROTO_OPEN).
function WorldFiller.nearestMap(x: number, z: number, on: boolean?): string
	local best, bestD = WorldLayout.PROTO_OPEN[1], math.huge
	for _, r in WorldFiller.written(on) do
		local _, _, d = WorldFiller.nearestIn(r, x, z)
		if d < bestD then
			best, bestD = r.id, d
		end
	end
	return best
end

-- Invisible walls of the filler (World/FillerWriter): world segments { ax, az, bx, bz } on the outline between filler
-- and a way's corridor or an `extra` rectangle, sampled on a WALL_STEP grid and merged into straight runs. The maps'
-- own walls (World/Build.boundary, Logic/MapRim) stand between their land and the filler everywhere else.
function WorldFiller.walls(on: boolean?, extra: { Rect }?): { { number } }
	local out: { { number } } = {}
	local layout = use(on)
	if not layout then
		return out
	end
	local S = WorldFiller.WALL_STEP
	local x1, z1, x2, z2 = WorldFiller.bounds(layout)
	x1, z1 = math.floor(x1 / S) * S, math.floor(z1 / S) * S
	local nx, nz = math.ceil((x2 - x1) / S), math.ceil((z2 - z1) / S)
	-- 1 filler, 2 corridor or an extra strip (a wall faces it), 0 anything else
	local grid: { { number } } = {}
	for i = 0, nx - 1 do
		local row: { number } = {}
		for k = 0, nz - 1 do
			Steps.pause()
			local cx, cz = x1 + (i + 0.5) * S, z1 + (k + 0.5) * S
			local c = WorldFiller.classify(cx, cz, layout, extra)
			local v = 0
			if c == "filler" then
				v = 1
			elseif c == "corridor" then
				v = 2
			elseif c == "map" and extra then
				for _, r in extra do
					if WorldFiller.inRect(r, cx, cz) then
						v = 2
					end
				end
			end
			row[k] = v
		end
		grid[i] = row
	end
	local function at(i: number, k: number): number
		local row = grid[i]
		return if row then row[k] or 0 else 0
	end
	local function walled(a: number, b: number): boolean
		return (a == 1 and b == 2) or (a == 2 and b == 1)
	end
	-- edges along z (between columns i-1 and i, at x = x1 + i S), merged over k
	for i = 1, nx - 1 do
		Steps.pause()
		local start: number? = nil
		for k = 0, nz do
			local on_ = k < nz and walled(at(i - 1, k), at(i, k))
			if on_ and not start then
				start = k
			elseif not on_ and start then
				local x = x1 + i * S
				table.insert(out, { x, z1 + start * S, x, z1 + k * S })
				start = nil
			end
		end
	end
	-- edges along x (between rows k-1 and k, at z = z1 + k S), merged over i
	for k = 1, nz - 1 do
		Steps.pause()
		local start: number? = nil
		for i = 0, nx do
			local on_ = i < nx and walled(at(i, k - 1), at(i, k))
			if on_ and not start then
				start = i
			elseif not on_ and start then
				local z = z1 + k * S
				table.insert(out, { x1 + start * S, z, x1 + i * S, z })
				start = nil
			end
		end
	end
	return out
end

return table.freeze(WorldFiller)
