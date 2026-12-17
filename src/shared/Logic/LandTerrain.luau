--!strict
-- Ground of a land of the open world (Data/Lands): its own Logic/RegionTerrain shape (Data/Lands/<id>, land-relative
-- studs) and, along every edge it shares with an open map's square (the city's south edge for Mill Vale, the Meadows'
-- south-west corner), a seam: within SEAM studs of the edge the ground blends from the neighbour's own ground at the
-- edge (its last written column, carried straight in) into the land's, so the two writes meet without a step, the
-- city's cuttings of the walked ways run on into the land's roads and the city's river channel into the land's river.
-- The city's cuttings (Logic/TownWays) are in TownTerrain.heightAt only in a place with the open world on; elsewhere
-- (Lune: tests, tools) they are applied here, so both read the same numbers.
--
-- Pure (Lune). World/LandWriter writes it, Logic/LandGen stands its Builds on it, Logic/FillerTerrain blends the
-- mountains into its edge.

local Farmland = require("./Farmland")
local Lands = require("../Data/Lands")
local Maps = require("../Data/Maps")
local MeadowsTerrain = require("./MeadowsTerrain")
local RegionTerrain = require("./RegionTerrain")
local TerrainLayers = require("./TerrainLayers")
local TownTerrain = require("./TownTerrain")
local TownWays = require("./TownWays")
local WorldLayout = require("../Data/WorldLayout")

local DATA: { [string]: any } = {
	millvale = require("../Data/Lands/millvale"),
}

local LandTerrain = {}

LandTerrain.SEAM = 96 -- studs over which the land's ground takes over from the neighbour's at a shared edge
LandTerrain.BOTTOM = -24 -- the writer's lowest voxel layer (the shape's writer.bottom)

local smoothstep = TerrainLayers.smoothstep

-- One shared edge: the neighbour's ground at a point of its edge (world studs), the edge line and the span along it.
export type Seam = {
	map: string,
	axis: string, -- "z": the edge runs along x at z = `at` (north or south side); "x": along z at x = `at`
	at: number, -- world line of the edge
	inward: number, -- +1 when the land lies on the side of larger coordinates, -1 else
	lo: number, -- span along the edge (world)
	hi: number,
	edge: (u: number) -> number, -- the neighbour's ground on its edge at u (x for axis "z", z for axis "x")
}

export type Land = {
	land: Lands.Land,
	T: RegionTerrain.Terrain,
	seams: { Seam },
	half: number,
	MATERIALS: { string },
	-- land-relative
	sample: (x: number, z: number) -> (number, any),
	height: (x: number, z: number) -> number,
	water: (x: number, z: number) -> number?,
	isWater: (x: number, z: number) -> boolean,
	slope: (x: number, z: number, step: number?) -> number,
	materialAt: (x: number, z: number, h: number, slope: number, info: any) -> string,
	voxels: (x0: number, z0: number, nx: number, nz: number, yBottom: number, ny: number) -> TerrainLayers.Voxels,
	blockTop: (x0: number, z0: number, side: number) -> number,
	-- world studs in, world y out
	worldHeight: (x: number, z: number) -> number,
}

-- The city's ground in world studs with the walked ways' cuttings (baked into TownTerrain only with the open world on).
local function cityHeight(): (x: number, z: number) -> number
	local cuts: { TownWays.Cut } = if WorldLayout.proto then {} else TownWays.cuts(true)
	-- owner 2026-12-17: the open world's city ground (its south edge open onto the land's fields) whatever the place
	local ground: (x: number, z: number) -> number = if WorldLayout.proto
		then function(x: number, z: number): number
			return TownTerrain.heightAt(x, z)
		end
		else TownTerrain.openHeight
	return function(x: number, z: number): number
		local h = ground(x, z)
		for _, cut in cuts do
			h = TownWays.apply(cut, x, z, h, math.huge, 0)
		end
		return h
	end
end

-- The ground (world studs) of an open map the land may border.
local function neighbourHeight(mapId: string): ((x: number, z: number) -> number)?
	local at = Maps.origin(mapId, true)
	if not at then
		return nil
	end
	local ox, oz = at.x, at.z
	if mapId == "city" then
		local city = cityHeight()
		return function(x, z)
			return city(x - ox, z - oz)
		end
	elseif mapId == "meadows" then
		return function(x, z)
			return MeadowsTerrain.height(x - ox, z - oz)
		end
	end
	local region = RegionTerrain.get(mapId)
	if not region then
		return nil
	end
	local height = region.height
	return function(x, z)
		return height(x - ox, z - oz)
	end
end

-- The open maps whose squares share an edge with the land's square (touching, overlapping along it).
local function seamsOf(land: Lands.Land): { Seam }
	local out: { Seam } = {}
	local lx1, lx2, lz1, lz2 = land.x - land.half, land.x + land.half, land.z - land.half, land.z + land.half
	for _, id in WorldLayout.PROTO_OPEN do
		local def = Maps.get(id)
		local at = Maps.origin(id, true)
		if not def or not at then
			continue
		end
		local h = def.size.x / 2
		local x1, x2, z1, z2 = at.x - h, at.x + h, at.z - h, at.z + h
		local function add(axis: string, line: number, inward: number, lo: number, hi: number)
			if hi - lo <= 0 then
				return
			end
			local fn = neighbourHeight(id)
			if not fn then
				return
			end
			local height = fn :: (x: number, z: number) -> number
			-- the neighbour's last column, half a voxel inside its square
			local inside = line - inward * 2
			table.insert(out, {
				map = id,
				axis = axis,
				at = line,
				inward = inward,
				lo = lo,
				hi = hi,
				edge = if axis == "z"
					then function(u: number): number
						return height(u, inside)
					end
					else function(u: number): number
						return height(inside, u)
					end,
			})
		end
		if z2 == lz1 then
			add("z", lz1, 1, math.max(x1, lx1), math.min(x2, lx2))
		elseif z1 == lz2 then
			add("z", lz2, -1, math.max(x1, lx1), math.min(x2, lx2))
		elseif x2 == lx1 then
			add("x", lx1, 1, math.max(z1, lz1), math.min(z2, lz2))
		elseif x1 == lx2 then
			add("x", lx2, -1, math.max(z1, lz1), math.min(z2, lz2))
		end
	end
	-- the city's seam last: it wins in the corner it shares with another neighbour (the city's ground is walked)
	table.sort(out, function(a, b)
		return (if a.map == "city" then 1 else 0) < (if b.map == "city" then 1 else 0)
	end)
	return out
end

local cache: { [string]: Land } = {}

-- The ground of a land (nil for an id that is not a land with a shape). Built once per land.
function LandTerrain.get(id: string): Land?
	local cached = cache[id]
	if cached then
		return cached
	end
	local land = Lands.get(id)
	local data = DATA[id]
	if not land or not data then
		return nil
	end
	local T = RegionTerrain.new(data.shape, data.areas, { open = false })
	local seams = seamsOf(land)
	local cx, cz = land.x, land.z
	local SEAM = LandTerrain.SEAM
	local baseSample = T.sample

	local function sample(x: number, z: number): (number, any)
		local h, info = baseSample(x, z)
		local wx, wz = x + cx, z + cz
		for _, s in seams do
			local u = if s.axis == "z" then wx else wz
			local v = if s.axis == "z" then wz else wx
			local d = (v - s.at) * s.inward
			if d < SEAM and u >= s.lo - SEAM and u <= s.hi + SEAM then
				-- along the edge the seam fades out past the shared span (a corner of the neighbour's square)
				local along = math.max(s.lo - u, u - s.hi, 0)
				local w = smoothstep(math.max(d, 0) / SEAM)
				w = 1 - (1 - w) * (1 - smoothstep(along / SEAM))
				if w < 1 then
					local e = s.edge(math.clamp(u, s.lo, s.hi))
					h = e + (h - e) * w
				end
			end
		end
		return h, info
	end

	local function height(x: number, z: number): number
		return (sample(x, z))
	end

	-- the land's water, and a stream's water over a bed the seam lowered past the stream's own depth (the city's
	-- river channel runs on into the land's river: its bed is deeper than the land's)
	local streams = data.areas.streams or {}
	local function levelOf(h: number, info: any): number?
		local level = T.waterOf(h, info)
		if level then
			return level
		end
		local stream = streams[info.stream]
		if stream and info.streamD < (stream.bank or 0) and h < info.streamW then
			return info.streamW
		end
		return nil
	end

	local function water(x: number, z: number): number?
		local h, info = sample(x, z)
		return levelOf(h, info)
	end

	local function slope(x: number, z: number, step: number?): number
		local st = step or 2
		local gx = (height(x + st, z) - height(x - st, z)) / (2 * st)
		local gz = (height(x, z + st) - height(x, z - st)) / (2 * st)
		return math.sqrt(gx * gx + gz * gz)
	end

	-- owner 2026-12-17: the farmland's paint (Data/Farmland: stubble, ploughed earth) over the shape's materials, off
	-- the roads, the water and steep ground (a land exists only with the open world, so its farmland always paints)
	local paint = Farmland.paint(id, true)
	local function materialAt(x: number, z: number, h: number, sl: number, info: any): string
		local mat = T.materialAt(x, z, h, sl, info)
		local field = paint(x, z)
		if field and sl < 0.45 and levelOf(h, info) == nil and T.roadDistance(x, z) > 1 then
			return field
		end
		return mat
	end

	local L: Land = {
		land = land,
		T = T,
		seams = seams,
		half = land.half,
		MATERIALS = RegionTerrain.MATERIALS,
		sample = sample,
		height = height,
		water = water,
		isWater = function(x: number, z: number): boolean
			return water(x, z) ~= nil
		end,
		slope = slope,
		materialAt = materialAt,
		voxels = function(x0: number, z0: number, nx: number, nz: number, yBottom: number, ny: number)
			return TerrainLayers.voxels(sample, materialAt :: any, function(_x, _z, h, info): number?
				return levelOf(h, info)
			end, x0, z0, nx, nz, yBottom, ny)
		end,
		blockTop = function(x0: number, z0: number, side: number): number
			local top = -math.huge
			for i = 0, side, 16 do
				for k = 0, side, 16 do
					top = math.max(top, height(x0 + i, z0 + k))
				end
			end
			return math.ceil((top + 12) / 4) * 4
		end,
		worldHeight = function(x: number, z: number): number
			return height(x - cx, z - cz)
		end,
	}
	cache[id] = L
	return L
end

-- The land's data module (shape, areas, sites).
function LandTerrain.data(id: string): any
	return DATA[id]
end

return LandTerrain
