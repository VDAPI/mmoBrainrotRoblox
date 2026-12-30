--!strict
-- A place of a map as the game builds it, with its Blender models (Data/WorldModels), for tools/maps/placeview.py:
--   lune run tools/maps/placeview.luau <map> out.json x1 z1 x2 z2 [plain]
-- The ground every 4 studs with its material (the models' holes cut), the Builds' pieces (shell and detail) without
-- those the models stand for, and the models of the map with their place. `plain`: as if no model were imported.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local RegionTerrain = require("../../src/shared/Logic/RegionTerrain")
local WorldGen = require("../../src/shared/Logic/WorldGen")
local WorldLayout = require("../../src/shared/Data/WorldLayout")
local WorldModels = require("../../src/shared/Logic/WorldModels")

local args = process.args
local mapId, out = args[1] or "frostpeak", args[2] or "place.json"
local x1, z1 = tonumber(args[3]) or -100, tonumber(args[4]) or -100
local x2, z2 = tonumber(args[5]) or 100, tonumber(args[6]) or 100
local plain = args[7] == "plain"
local STEP = 4

local terrain: any = if mapId == "meadows"
	then require("../../src/shared/Logic/MeadowsTerrain")
	else assert(RegionTerrain.get(mapId), mapId)
local gen = assert(WorldGen.get(mapId), mapId)
local offset = assert(WorldLayout.offset(mapId), mapId)

local models, holes, lights = {}, {}, {}
for _, e in if plain then {} else WorldModels.active(true) do
	local p = e.placement
	if p.map ~= mapId or p.role == "hall" then
		continue
	end
	local x, z = e.place.x - offset.x, e.place.z - offset.z
	local base = p.ground.y or terrain.height(x, z)
	table.insert(
		models,
		{ id = p.id, model = p.model, x = x, y = base, z = z, rot = e.place.rot, scale = e.place.scale or 1 }
	)
	for _, l in e.geo.lights do
		local lx, lz = WorldModels.point(e.place, l.p[1], l.p[2])
		local at = { lx - offset.x, base + l.p[3], lz - offset.z }
		table.insert(lights, { p = at, color = l.color, range = l.range, brightness = l.brightness })
	end
	for _, hole in (p.holes or {}) :: { any } do
		table.insert(holes, { hole = hole, place = e.place, base = base })
	end
end
local replaced = if plain
	then {}
	else WorldModels.replacedBuilds(mapId, function(): boolean
		return true
	end)

local pieces = {}
for _, b in gen.all() do
	if replaced[b.name] or b.under then
		continue
	end
	local r = math.rad(b.at.rot)
	local c, s = math.cos(r), math.sin(r)
	local R = { c, 0, s, 0, 1, 0, -s, 0, c }
	for _, p in b.bp.pieces do
		local l = p.p
		local wx = b.at.x + c * l[1] + s * l[3]
		local wz = b.at.z - s * l[1] + c * l[3]
		if p.lod == "fine" or wx < x1 or wx > x2 or wz < z1 or wz > z2 then
			continue
		end
		local rot = {}
		for i = 0, 2 do
			for j = 0, 2 do
				rot[i * 3 + j + 1] = R[i * 3 + 1] * p.r[j + 1] + R[i * 3 + 2] * p.r[j + 4] + R[i * 3 + 3] * p.r[j + 7]
			end
		end
		table.insert(pieces, { s = p.s, size = p.size, p = { wx, b.at.y + l[2], wz }, r = rot, c = p.c, m = p.m })
	end
end

local heights, mats = {}, {}
for z = z1, z2, STEP do
	local hr, mr = {}, {}
	for x = x1, x2, STEP do
		local h, info = terrain.sample(x, z)
		table.insert(mr, terrain.materialAt(x, z, h, terrain.slope(x, z, 1), info))
		for _, k in holes do
			local bx, by = WorldModels.toLocal(k.place, x + offset.x, z + offset.z)
			local floor = WorldModels.holeFill(k.hole, bx, by, k.base)
			if floor and h > floor then
				h = floor
			end
		end
		table.insert(hr, h)
	end
	table.insert(heights, hr)
	table.insert(mats, mr)
end

fs.writeFile(
	out,
	serde.encode("json", {
		x1 = x1,
		z1 = z1,
		step = STEP,
		heights = heights,
		materials = mats,
		pieces = pieces,
		models = models,
		lights = lights,
	})
)
print(`{#pieces} pieces, {#models} models -> {out}`)
