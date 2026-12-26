--!strict
-- The one world's ground as a raster, the source of the painted world map (tools/worldmap/paint.py). Run from the
-- repository root, one horizontal band per process (build.sh runs four side by side):
--   lune run tools/worldmap/raster.luau <out.bin> <x0> <z0> <columns> <rows> <step> <firstRow> <rowCount>
-- Row 0 is the north edge; a point is the middle of its cell. Per point, little endian: height f32, water surface f32
-- (NaN = dry), distance past the playable edge f32 (Logic/MapRim, NaN = none), material u8, place u8.
-- <out.bin>.txt lists the material names (line k = number k - 1). Places: 0 a land, 1 the city, 2 a map, 3 a pass
-- strip, 4 the filler mountains, 5 nothing (outside the world).
-- The ground of a point is the one the server writes there: a land of the Meadows (Logic/LandTerrain), the city
-- (TownTerrain), the Meadows, a region (RegionTerrain), a pass strip (PassGap), the filler (FillerTerrain).

local fs = require("@lune/fs")
local process = require("@lune/process")

local FillerTerrain = require("../../src/shared/Logic/FillerTerrain")
local LandTerrain = require("../../src/shared/Logic/LandTerrain")
local Lands = require("../../src/shared/Data/Lands")
local Maps = require("../../src/shared/Data/Maps")
local MeadowsTerrain = require("../../src/shared/Logic/MeadowsTerrain")
local PassGap = require("../../src/shared/Logic/PassGap")
local PassTerrain = require("../../src/shared/Logic/PassTerrain")
local RegionTerrain = require("../../src/shared/Logic/RegionTerrain")
local Town = require("../../src/shared/Data/Town")
local TownTerrain = require("../../src/shared/Logic/TownTerrain")
local WorldLayout = require("../../src/shared/Data/WorldLayout")

local args = process.args
local out = args[1]
local function arg(i: number): number
	return assert(tonumber(args[i]), `argument {i}`)
end
local x0, z0, columns, rows, step, first, count = arg(2), arg(3), arg(4), arg(5), arg(6), arg(7), arg(8)
count = math.min(count, rows - first)

local HALF = Town.city.size / 2
local PASSES = PassTerrain.forMap("city")
local filler = FillerTerrain.get(true)
local strips = PassGap.all(true)
local NAN = 0 / 0

local regions: { { x: number, z: number, half: number, T: any } } = {}
for _, id in WorldLayout.PROTO_OPEN do
	local T = if id ~= "city" and id ~= "meadows" then RegionTerrain.get(id) else nil
	local at, def = Maps.origin(id), Maps.get(id)
	if T and at and def then
		table.insert(regions, { x = at.x, z = at.z, half = def.size.x / 2, T = T })
	end
end
local meadowsAt = assert(WorldLayout.offset("meadows"))
local meadowsHalf = (assert(Maps.get("meadows"))).size.x / 2

local function slopeOf(f: (number, number) -> number, x: number, z: number): number
	local gx, gz = (f(x + 2, z) - f(x - 2, z)) / 4, (f(x, z + 2) - f(x, z - 2)) / 4
	return math.sqrt(gx * gx + gz * gz)
end

local function rimOf(info: any): number
	return if type(info) == "table" and type(info.rim) == "number" then info.rim else NAN
end

-- height, material, water surface, distance past the edge, place
local function sample(x: number, z: number): (number, string, number?, number, number)
	for _, land in Lands.active(true) do
		local lx, lz = x - land.x, z - land.z
		if math.abs(lx) <= land.hx and math.abs(lz) <= land.hz then
			local L = assert(LandTerrain.get(land.id))
			local h, info = L.sample(lx, lz)
			local rim = rimOf(info)
			return h, L.materialAt(lx, lz, h, L.slope(lx, lz, 2), info), L.water(lx, lz), rim, 0
		end
	end
	if math.abs(x) <= HALF and math.abs(z) <= HALF then
		local h = TownTerrain.heightAt(x, z)
		local material = TownTerrain.materialAt(x, z, h, slopeOf(TownTerrain.heightAt, x, z), PASSES)
		return h, material, if h < TownTerrain.WATER_LEVEL then TownTerrain.WATER_LEVEL else nil, NAN, 1
	end
	local mx, mz = x - meadowsAt.x, z - meadowsAt.z
	if math.abs(mx) <= meadowsHalf and math.abs(mz) <= meadowsHalf then
		local h, info = MeadowsTerrain.sample(mx, mz)
		local rim = rimOf(info)
		local material = MeadowsTerrain.materialAt(mx, mz, h, MeadowsTerrain.slope(mx, mz, 1), info)
		return h, material, MeadowsTerrain.water(mx, mz), rim, 2
	end
	for _, r in regions do
		local rx, rz = x - r.x, z - r.z
		if math.abs(rx) <= r.half and math.abs(rz) <= r.half then
			local h, info = r.T.sample(rx, rz)
			local rim = rimOf(info)
			return h, r.T.materialAt(rx, rz, h, r.T.slope(rx, rz, 2), info), r.T.water(rx, rz), rim, 2
		end
	end
	for _, g in strips do
		local rc = g.rect
		if x >= rc.x0 and x <= rc.x1 and z >= rc.z0 and z <= rc.z1 then
			local h = g.height(x, z)
			return h, g.material(x, z, h, slopeOf(g.height, x, z), nil), g.water(x, z, h), NAN, 3
		end
	end
	if filler.classify(x, z) == "void" then
		return 0, "Void", nil, NAN, 5
	end
	local h = filler.ground(x, z) or filler.height(x, z)
	return h, filler.material(x, z, h, 0), nil, NAN, 4
end

local names: { string } = {}
local numbers: { [string]: number } = {}
local SIZE = 14
local data = buffer.create(columns * count * SIZE)
local o = 0
for row = first, first + count - 1 do
	local z = z0 + (row + 0.5) * step
	for column = 0, columns - 1 do
		local h, material, water, rim, place = sample(x0 + (column + 0.5) * step, z)
		local number = numbers[material]
		if not number then
			number = #names
			numbers[material] = number
			table.insert(names, material)
		end
		buffer.writef32(data, o, h)
		buffer.writef32(data, o + 4, water or NAN)
		buffer.writef32(data, o + 8, rim)
		buffer.writeu8(data, o + 12, number)
		buffer.writeu8(data, o + 13, place)
		o += SIZE
	end
end
fs.writeFile(out, buffer.tostring(data))
fs.writeFile(out .. ".txt", table.concat(names, "\n"))
