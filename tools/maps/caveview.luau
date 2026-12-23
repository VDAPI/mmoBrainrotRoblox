--!strict
-- 3D export of a cave on the engine for tools/maps/caveview.py (Blender preview of what the player sees inside):
--   lune run tools/maps/caveview.luau <mapId> out.json [step] [models]
-- `models`: the cave as with its Blender packs imported (Data/CaveModels): the Builds they stand for left out, their
-- placements, lights, light preset and ground colours in; give caveview.py the packs with --pack.
-- Columns (floor, ceiling, liquid, floor material, wall material) every `step` studs (default 2), every piece, light
-- and kit slot of the dressing in world studs, the rooms and the map's light preset and terrain colours.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local CaveKit = require("../../src/shared/Logic/CaveDress/Kit")
local CaveModels = require("../../src/shared/Logic/CaveModels")
local CaveTerrain = require("../../src/shared/Logic/CaveTerrain")
local CavePlan = require("../../src/shared/Logic/CavePlan")
local Caves = require("../../src/shared/Data/Areas/Caves")
local MapLooks = require("../../src/shared/Data/MapLooks")
local Maps = require("../../src/shared/Data/Maps")
local WorldGen = require("../../src/shared/Logic/WorldGen")

local args = process.args
local mapId = args[1] or "meadows_hideout"
local out = args[2] or `{mapId}.json`
local step = tonumber(args[3]) or 2
local models = if args[4] == "models" then CaveModels.get(mapId) else nil

local T = assert(CaveTerrain.get(mapId), `no cave shape for {mapId}`)
-- the rock written past the map's edge too (World/CaveTerrainWriter): a hall's apse may reach into it
local half = T.HALF + 34 - (T.HALF + 34) % step

local function round(v: number): number
	return math.floor(v * 100 + 0.5) / 100
end

local floors, ceilings, liquids, mats, walls = {}, {}, {}, {}, {}
local z = -half
while z <= half do
	local fr, cr, lr, mr, wr = {}, {}, {}, {}, {}
	local x = -half
	while x <= half do
		local c = T.column(x, z)
		table.insert(fr, if c.open then round(c.floor) else false)
		table.insert(cr, if c.open then round(math.min(c.ceiling, 999)) else false)
		table.insert(lr, if c.liquid then { c.liquid.kind, round(c.liquid.level) } else false :: any)
		table.insert(mr, c.floorMat)
		table.insert(wr, if c.open then T.material(x, math.min(c.ceiling, 200) + 2, z) else T.material(x, 8, z))
		x += step
	end
	table.insert(floors, fr)
	table.insert(ceilings, cr)
	table.insert(liquids, lr)
	table.insert(mats, mr)
	table.insert(walls, wr)
	z += step
end

local pieces, lights, kits = {}, {}, {}
local gen = WorldGen.get(mapId)
for _, b in if not gen then {} elseif models then CaveModels.skip(mapId, gen.all()) else gen.all() do
	local a = math.rad(b.at.rot)
	local c, s = math.cos(a), math.sin(a)
	local function world(p: { number }): { number }
		return {
			round(b.at.x + c * p[1] + s * p[3]),
			round(b.at.y + p[2]),
			round(b.at.z - s * p[1] + c * p[3]),
		}
	end
	local R = { c, 0, s, 0, 1, 0, -s, 0, c }
	for _, p in b.bp.pieces do
		local m, rot = p.r, {}
		for i = 0, 2 do
			for j = 0, 2 do
				rot[i * 3 + j + 1] = R[i * 3 + 1] * m[j + 1] + R[i * 3 + 2] * m[j + 4] + R[i * 3 + 3] * m[j + 7]
			end
		end
		table.insert(
			pieces,
			{
				s = p.s,
				size = p.size,
				p = world(p.p),
				r = rot,
				c = p.c,
				m = p.m,
				lod = p.lod,
				t = p.t,
				tag = p.tag,
				k = if p.k then #kits + p.k else nil,
				b = b.name,
			} :: any
		)
	end
	for _, l in b.bp.lights do
		table.insert(
			lights,
			{ p = world(l.p), c = l.color, range = l.range, b = l.brightness, tag = l.tag, build = b.name }
		)
	end
	for _, k in b.bp.kits do
		table.insert(
			kits,
			{ key = k.key, p = world(k.p), s = k.s, rot = b.at.rot + (k.ry or 0), lod = k.lod, build = b.name }
		)
	end
end

local rooms = {}
for i, r in T.rooms do
	table.insert(rooms, { i = i, x = r.x, z = r.z, r = r.r, h = r.h, core = r.core, role = r.role })
end
local tunnels = {}
for _, t in T.shape.tunnels or {} do
	table.insert(tunnels, { ax = t.ax, az = t.az, bx = t.bx, bz = t.bz, w = t.w })
end
local cave = Caves.get(mapId)
if cave then
	for _, c in CavePlan.plan(cave).corridors do
		table.insert(tunnels, { ax = c.ax, az = c.az, bx = c.bx, bz = c.bz, w = c.w })
	end
end
local env = CaveKit.env(mapId)
local map = assert(Maps.get(mapId))
local lighting: any = map.lighting
local solids, places = {}, {}
if models then
	lighting = CaveModels.lighting(mapId, map.lighting)
	lighting.colors = models.terrainColors
	for _, place in models.place do
		local list = {}
		for _, mesh in CaveModels.model(place.model).meshes do
			local look = CaveModels.look(models, place, mesh)
			table.insert(list, { n = mesh.n, c = look.color, m = look.m, t = mesh.t })
		end
		table.insert(places, { p = place.p, rot = place.rot, s = place.s, meshes = list, lights = place.lights })
	end
	for _, box in CaveModels.solids(mapId) do
		table.insert(solids, box)
	end
end
fs.writeFile(
	out,
	serde.encode("json", {
		map = mapId,
		half = half,
		step = step,
		floor = floors,
		ceiling = ceilings,
		liquid = liquids,
		floorMat = mats,
		wallMat = walls,
		pieces = pieces,
		lights = lights,
		kits = kits,
		rooms = rooms,
		tunnels = tunnels,
		spawners = env.spawners,
		keep = env.keep,
		nodes = if gen then gen.nodes() else {},
		lighting = lighting,
		models = places,
		solids = solids,
		colors = (MapLooks :: any).terrain,
	})
)
print(`{mapId}: {#pieces} pieces, {#lights} lights, {#kits} kit slots -> {out}`)
