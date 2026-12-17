--!strict
-- Top-view export of the open world round the city (Szepczące Łąki round the city, owner 2026-12-17), for
-- tools/maps/farmtop.py:
--   lune run tools/maps/worldview.luau out.json x1 z1 x2 z2 [step] [pieces]
-- World studs. The place's switch is faked on (Data/WorldLayout reads the Workspace attribute; Lune has no `game`),
-- so every module builds the open world as the server does. Terrain per column, first match: a land (Data/Lands), the
-- city (its ground with the passes and the ways' cuttings), the Meadows, a region, a pass strip, the filler.
-- `pieces` (default "none"; "all" / "shell"): the Builds of the lands, the city's outside ring and walls, the Meadows.

local fakeGame = {
	GetService = function(_self: any, _name: string)
		return {
			GetAttribute = function(_s: any, _key: string): any
				return true
			end,
		}
	end,
}
(getfenv(0) :: any).game = fakeGame

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local FillerTerrain = require("../../src/shared/Logic/FillerTerrain")
local LandGen = require("../../src/shared/Logic/LandGen")
local LandTerrain = require("../../src/shared/Logic/LandTerrain")
local Lands = require("../../src/shared/Data/Lands")
local Maps = require("../../src/shared/Data/Maps")
local MeadowsTerrain = require("../../src/shared/Logic/MeadowsTerrain")
local PassGap = require("../../src/shared/Logic/PassGap")
local PassTerrain = require("../../src/shared/Logic/PassTerrain")
local RegionTerrain = require("../../src/shared/Logic/RegionTerrain")
local Town = require("../../src/shared/Data/Town")
local TownGen = require("../../src/shared/Logic/TownGen")
local TownTerrain = require("../../src/shared/Logic/TownTerrain")
local WorldGen = require("../../src/shared/Logic/WorldGen")
local WorldLayout = require("../../src/shared/Data/WorldLayout")
local WorldWays = require("../../src/shared/Data/WorldWays")

assert(WorldLayout.proto, "the faked switch did not reach Data/WorldLayout")

local args = process.args
local out = args[1] or "world.json"
local x1, z1 = tonumber(args[2]) or -1400, tonumber(args[3]) or -1100
local x2, z2 = tonumber(args[4]) or 1400, tonumber(args[5]) or 1400
local step = tonumber(args[6]) or 8
local mode = args[7] or "none"

local HALF = Town.city.size / 2
local PASSES = PassTerrain.forMap("city")
local filler = FillerTerrain.get(true)
local strips = PassGap.all(true)

type Region = { id: string, x: number, z: number, half: number, T: any }
local regions: { Region } = {}
for _, id in WorldLayout.PROTO_OPEN do
	if id ~= "city" and id ~= "meadows" then
		local T = RegionTerrain.get(id)
		local at = Maps.origin(id, true)
		local def = Maps.get(id)
		if T and at and def then
			table.insert(regions, { id = id, x = at.x, z = at.z, half = def.size.x / 2, T = T })
		end
	end
end
local meadowsAt = assert(WorldLayout.offset("meadows", true))
local MHALF = 1008

local function slopeOf(f: (number, number) -> number, x: number, z: number): number
	local gx = (f(x + 2, z) - f(x - 2, z)) / 4
	local gz = (f(x, z + 2) - f(x, z - 2)) / 4
	return math.sqrt(gx * gx + gz * gz)
end

local function sample(x: number, z: number): (number, string, number?)
	for _, land in Lands.active(true) do
		local lx, lz = x - land.x, z - land.z
		if math.abs(lx) <= land.hx and math.abs(lz) <= land.hz then
			local L = assert(LandTerrain.get(land.id))
			local h, info = L.sample(lx, lz)
			return h, L.materialAt(lx, lz, h, L.slope(lx, lz, 2), info), L.water(lx, lz)
		end
	end
	if math.abs(x) <= HALF and math.abs(z) <= HALF then
		local h = TownTerrain.heightAt(x, z)
		local s = slopeOf(TownTerrain.heightAt, x, z)
		local mat = TownTerrain.materialAt(x, z, h, s, PASSES)
		if mat == "LeafyGrass" then
			mat = "Grass"
		end
		return h, mat, if h < TownTerrain.WATER_LEVEL then TownTerrain.WATER_LEVEL else nil
	end
	local mx, mz = x - meadowsAt.x, z - meadowsAt.z
	if math.abs(mx) <= MHALF and math.abs(mz) <= MHALF then
		local h, info = MeadowsTerrain.sample(mx, mz)
		return h,
			MeadowsTerrain.materialAt(mx, mz, h, MeadowsTerrain.slope(mx, mz, 1), info),
			MeadowsTerrain.water(mx, mz)
	end
	for _, r in regions do
		local rx, rz = x - r.x, z - r.z
		if math.abs(rx) <= r.half and math.abs(rz) <= r.half then
			local h, info = r.T.sample(rx, rz)
			return h, r.T.materialAt(rx, rz, h, r.T.slope(rx, rz, 2), info), r.T.water(rx, rz)
		end
	end
	for _, g in strips do
		local rc = g.rect
		if x >= rc.x0 and x <= rc.x1 and z >= rc.z0 and z <= rc.z1 then
			local h = g.height(x, z)
			return h, g.material(x, z, h, slopeOf(g.height, x, z), nil), g.water(x, z, h)
		end
	end
	local cls = filler.classify(x, z)
	if cls == "void" then
		return -20, "Void", nil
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
		if mode == "shell" and p.lod ~= "shell" then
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
	local function cityGround(x: number, z: number): number
		return TownTerrain.heightAt(x, z)
	end
	for _, b in TownGen.Outside.all(Town.city, cityGround, true) do
		addBuild(b, 0, 0)
	end
	for _, b in TownGen.all(Town.city, cityGround) do
		if b.tag == "wall" or b.tag == "tower" or b.tag == "gate" or b.tag == "bridge" then
			addBuild(b, 0, 0)
		end
	end
	for _, land in Lands.active(true) do
		local gen = LandGen.get(land.id)
		if gen then
			for _, b in gen.builds do
				addBuild(b, land.x, land.z)
			end
		end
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
		squares = (function()
			local list = {}
			for _, id in WorldLayout.PROTO_OPEN do
				local at, def = Maps.origin(id, true), Maps.get(id)
				if at and def then
					local h = def.size.x / 2
					table.insert(list, { id = id, x1 = at.x - h, z1 = at.z - h, x2 = at.x + h, z2 = at.z + h })
				end
			end
			for _, land in Lands.active(true) do
				local hx, hz = land.hx, land.hz
				table.insert(
					list,
					{ id = land.id, x1 = land.x - hx, z1 = land.z - hz, x2 = land.x + hx, z2 = land.z + hz }
				)
			end
			return list
		end)(),
		ways = (function()
			local list = {}
			for _, way in WorldWays do
				table.insert(list, { id = way.id, pts = way.pts, tunnel = way.tunnel == true })
			end
			return list
		end)(),
		terrain = { x1 = x1, z1 = z1, step = step, heights = heights, materials = mats, water = water },
	})
)
print(`{#pieces} pieces -> {out}`)
