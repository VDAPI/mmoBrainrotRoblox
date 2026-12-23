--!strict
-- Preview export of the farmland round the city in the open world (owner 2026-12-17 "more fields round the city"),
-- for tools/maps/farmtop.py (top view) and tools/maps/regionview.py (3D):
--   lune run tools/maps/farmview.luau out.json x1 z1 x2 z2 [step] [pieces]
-- World studs (the prototype layout: city at 0, 0; the Meadows at 1608, 0; Mill Vale x -1000..600, z 600..2200).
-- Terrain: the city's open-world ground (its passes and the ways' cuttings), Mill Vale's, the Meadows', the filler's
-- mountains elsewhere. `pieces` (default "all"; "none" = terrain only, "shell" = the server's parts only): every
-- Build of the city's outside ring and walls, Mill Vale and the Meadows whose pieces fall in the box.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local FillerTerrain = require("../../src/shared/Logic/FillerTerrain")
local LandGen = require("../../src/shared/Logic/LandGen")
local LandTerrain = require("../../src/shared/Logic/LandTerrain")
local Lands = require("../../src/shared/Data/Lands")
local MeadowsTerrain = require("../../src/shared/Logic/MeadowsTerrain")
local PassTerrain = require("../../src/shared/Logic/PassTerrain")
local Town = require("../../src/shared/Data/Town")
local TownGen = require("../../src/shared/Logic/TownGen")
local TownTerrain = require("../../src/shared/Logic/TownTerrain")
local TownWays = require("../../src/shared/Logic/TownWays")
local WorldGen = require("../../src/shared/Logic/WorldGen")
local WorldLayout = require("../../src/shared/Data/WorldLayout")

local args = process.args
local out = args[1] or "farm.json"
local x1, z1 = tonumber(args[2]) or -800, tonumber(args[3]) or -800
local x2, z2 = tonumber(args[4]) or 800, tonumber(args[5]) or 1000
local step = tonumber(args[6]) or 4
local mode = args[7] or "all"

local HALF = Town.city.size / 2
local land = assert(Lands.get("millvale"))
local L = assert(LandTerrain.get("millvale"))
local meadowsAt = assert(WorldLayout.offset("meadows"))
local MHALF = 1008
local filler = FillerTerrain.get(true)
local CUTS = TownWays.cuts(true)
local PASSES = PassTerrain.forMap("city", true)

-- The city's open-world ground (city-relative studs).
local function cityGround(x: number, z: number): number
	local h = TownTerrain.openHeight(x, z)
	for _, cut in CUTS do
		h = TownWays.apply(cut, x, z, h, math.huge, 0)
	end
	return h
end

local function sample(x: number, z: number): (number, string, number?)
	if math.abs(x) <= HALF and math.abs(z) <= HALF then
		local h = cityGround(x, z)
		local s = math.max(
			math.abs(cityGround(x + 1, z) - cityGround(x - 1, z)),
			math.abs(cityGround(x, z + 1) - cityGround(x, z - 1))
		) / 2
		local mat = TownTerrain.materialAt(x, z, h, s, PASSES, true)
		if mat == "LeafyGrass" then
			mat = "Grass" -- the city tints its lawns like the grass (Data/MapLooks)
		end
		for _, cut in CUTS do
			local _, w = TownWays.apply(cut, x, z, h, math.huge, 0)
			if w > 0.5 then
				mat = if s > 0.6 then "Rock" else "Ground"
			end
		end
		return h, mat, if h < TownTerrain.WATER_LEVEL then TownTerrain.WATER_LEVEL else nil
	end
	local lx, lz = x - land.x, z - land.z
	if math.abs(lx) <= land.hx and math.abs(lz) <= land.hz then
		local h, info = L.sample(lx, lz)
		local matFn = (L :: any).materialAt or L.T.materialAt
		return h, matFn(lx, lz, h, L.slope(lx, lz, 2), info), L.water(lx, lz)
	end
	local mx, mz = x - meadowsAt.x, z - meadowsAt.z
	if math.abs(mx) <= MHALF and math.abs(mz) <= MHALF then
		local h, info = MeadowsTerrain.sample(mx, mz)
		return h,
			MeadowsTerrain.materialAt(mx, mz, h, MeadowsTerrain.slope(mx, mz, 1), info),
			MeadowsTerrain.water(mx, mz)
	end
	local h = filler.ground(x, z) or filler.height(x, z)
	return h, filler.material(x, z, h, 0), nil
end

local pieces = {}
local function addBuild(b: any, ox: number, oz: number)
	local r = math.rad(b.at.rot)
	local c, s = math.cos(r), math.sin(r)
	local R = { c, 0, s, 0, 1, 0, -s, 0, c }
	for _, p in b.bp.pieces do
		if mode == "shell" and p.lod ~= "shell" and p.lod ~= "far" then
			continue
		end
		local lx, ly, lz = p.p[1], p.p[2], p.p[3]
		local wx = ox + b.at.x + R[1] * lx + R[3] * lz
		local wy = b.at.y + ly
		local wz = oz + b.at.z + R[7] * lx + R[9] * lz
		if wx >= x1 and wx <= x2 and wz >= z1 and wz <= z2 then
			local m = p.r
			local rot = {}
			for i = 0, 2 do
				for j = 0, 2 do
					rot[i * 3 + j + 1] = R[i * 3 + 1] * m[j + 1] + R[i * 3 + 2] * m[j + 4] + R[i * 3 + 3] * m[j + 7]
				end
			end
			table.insert(pieces, {
				s = p.s,
				size = p.size,
				p = { wx, wy, wz },
				r = rot,
				c = p.c,
				m = p.m,
				lod = p.lod,
				t = p.t,
				tag = p.tag,
				b = b.tag,
			})
		end
	end
end

if mode ~= "none" then
	local CITY_TAGS = {
		field = true,
		outside = true,
		forest = true,
		farmland = true,
		hamlet = true,
		wall = true,
		tower = true,
		gate = true,
		bridge = true,
	}
	-- the ring under the prototype (its farmland, the south band open), the walls and gates as they stand
	for _, b in TownGen.Outside.all(Town.city, cityGround, true) do
		addBuild(b, 0, 0)
	end
	for _, b in TownGen.all(Town.city, cityGround) do
		if
			CITY_TAGS[b.tag]
			and b.tag ~= "field"
			and b.tag ~= "outside"
			and b.tag ~= "forest"
			and b.tag ~= "farmland"
		then
			addBuild(b, 0, 0)
		end
	end
	local gen = assert(LandGen.get("millvale"))
	for _, b in gen.builds do
		addBuild(b, land.x, land.z)
	end
	local mg = WorldGen.get("meadows")
	if mg then
		for _, b in mg.all() do
			addBuild(b, meadowsAt.x, meadowsAt.z)
		end
	end
end

local heights, mats, water = {}, {}, {}
local z = z1
while z <= z2 do
	local hr, mr, wr = {}, {}, {}
	local x = x1
	while x <= x2 do
		local h, mat, w = sample(x, z)
		table.insert(hr, h)
		table.insert(mr, mat)
		table.insert(wr, if w then w else false)
		x += step
	end
	table.insert(heights, hr)
	table.insert(mats, mr)
	table.insert(water, wr)
	z += step
end

fs.writeFile(
	out,
	serde.encode("json", {
		pieces = pieces,
		terrain = { x1 = x1, z1 = z1, step = step, heights = heights, materials = mats, water = water },
	})
)
print(`{#pieces} pieces -> {out}`)
