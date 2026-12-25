--!strict
-- What stands on the one world, for the painted world map (tools/worldmap/paint.py), in world studs:
--   lune run tools/worldmap/things.luau <out.json>
-- trees (every generator's), roads (the areas', the lands', the city's streets, the walked ways), roofs (the outlines of
-- buildings, walls and camps with their top's height over their base and a colour: the generators' Builds and the
-- placed Blender models' collision).

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local Areas = require("../../src/shared/Data/Areas")
local LandGen = require("../../src/shared/Logic/LandGen")
local LandTerrain = require("../../src/shared/Logic/LandTerrain")
local Lands = require("../../src/shared/Data/Lands")
local Maps = require("../../src/shared/Data/Maps")
local Town = require("../../src/shared/Data/Town")
local TownGen = require("../../src/shared/Logic/TownGen")
local TownTerrain = require("../../src/shared/Logic/TownTerrain")
local WorldGen = require("../../src/shared/Logic/WorldGen")
local WorldLayout = require("../../src/shared/Data/WorldLayout")
local WorldModels = require("../../src/shared/Logic/WorldModels")
local WorldWays = require("../../src/shared/Data/WorldWays")

local out = process.args[1] or "things.json"
local trees: { any }, roads: { any }, roofs: { any } = {}, {}, {}

local function round(v: number): number
	return math.floor(v * 10 + 0.5) / 10
end

local function addTrees(list: { any }, ox: number, oz: number, map: string)
	for _, tree in list do
		table.insert(trees, { round(ox + tree.x), round(oz + tree.z), tree.kind or "", map })
	end
end

local function addRoads(list: { any }?, ox: number, oz: number)
	for _, road in (list or {}) :: { any } do
		local pts = {}
		for i = 1, #road.points, 2 do
			table.insert(pts, { round(ox + road.points[i]), round(oz + road.points[i + 1]) })
		end
		table.insert(roads, { w = road.width, pts = pts, kind = "road" })
	end
end

-- The outlines of a Build's bigger shell pieces: the corners of each box seen from above.
local SKIP: { [string]: boolean } = { trees = true, grass = true, rocks = true, flowers = true }
local function addBuild(b: any, ox: number, oz: number)
	if SKIP[b.tag] then
		return
	end
	local a = math.rad(b.at.rot)
	local c, s = math.cos(a), math.sin(a)
	for _, p in b.bp.pieces do
		local size = p.size
		if p.lod ~= "shell" or (p.t and p.t > 0.5) or size[1] * size[3] + size[2] * math.max(size[1], size[3]) < 14 then
			continue
		end
		local r = p.r
		-- half extents of the turned box and its two longest flat axes
		local pts = {}
		local top = p.p[2] + (math.abs(r[4]) * size[1] + math.abs(r[5]) * size[2] + math.abs(r[6]) * size[3]) / 2
		-- the box's shadow on the ground: the hull of its eight corners (paint.py takes the hull)
		for _, sx in { -0.5, 0.5 } do
			for _, sy in { -0.5, 0.5 } do
				for _, sz in { -0.5, 0.5 } do
					local x = p.p[1] + r[1] * size[1] * sx + r[2] * size[2] * sy + r[3] * size[3] * sz
					local z = p.p[3] + r[7] * size[1] * sx + r[8] * size[2] * sy + r[9] * size[3] * sz
					table.insert(pts, { round(ox + b.at.x + c * x + s * z), round(oz + b.at.z - s * x + c * z) })
				end
			end
		end
		table.insert(roofs, { h = round(top), y = round(b.at.y + top), c = p.c, m = p.m, pts = pts, tag = b.tag })
	end
end

for _, id in WorldLayout.PROTO_OPEN do
	local at = assert(Maps.origin(id))
	local gen = WorldGen.get(id)
	if gen then
		for _, b in gen.all() do
			addBuild(b, at.x, at.z)
		end
		addTrees(gen.trees(), at.x, at.z, id)
	end
	local areas = Areas.byMap[id]
	if areas then
		addRoads(areas.roads, at.x, at.z)
	end
end
for _, land in Lands.active(true) do
	local gen = LandGen.get(land.id)
	if gen then
		for _, b in gen.builds do
			addBuild(b, land.x, land.z)
		end
		addTrees(gen.trees, land.x, land.z, land.id)
	end
	addRoads(LandTerrain.data(land.id).areas.roads, land.x, land.z)
end

local function ground(x: number, z: number): number
	return TownTerrain.heightAt(x, z)
end
for _, b in TownGen.Outside.all(Town.city, ground, true) do
	addBuild(b, 0, 0)
end
for _, b in TownGen.all(Town.city, ground) do
	addBuild(b, 0, 0)
end
for _, street in (Town.city :: any).streets do
	table.insert(roads, { w = street.w or street.width or 8, pts = street.pts, kind = "street" })
end
for _, way in WorldWays do
	table.insert(roads, { w = way.half, pts = way.pts, kind = if way.tunnel then "tunnel" else "way" })
end

-- the placed Blender models: their art's place, for paint.py to draw them from above, and their collision (what it
-- falls back on without the art's file)
local models = {}
local function pieceOf(p: any): any
	local art = if p.piece then (require("../../src/shared/Data/WorldModels") :: any).geo[p.model] else nil
	local piece = if art and art.pieces then art.pieces[p.piece] else nil
	return if piece then { mesh = piece.mesh, origin = piece.origin, yaw = piece.yaw } else nil
end
local function addModel(id: string, model: string, place: any, scale: number, hide: any, piece: any)
	table.insert(models, {
		id = id,
		model = model,
		x = place.x,
		z = place.z,
		y = place.y,
		rot = place.rot,
		scale = scale,
		hide = hide or {},
		piece = piece, -- one piece of a set: its meshes' name, its own origin and turn
	})
end
for _, entry in WorldModels.active(true) do
	if entry.placement.role ~= "hall" then
		addModel(
			entry.placement.id,
			entry.placement.model,
			entry.place,
			entry.geo.scale or 1,
			(entry.geo :: any).hide,
			pieceOf(entry.placement)
		)
		for _, f in WorldModels.footprint(entry.geo, entry.place) do
			table.insert(roofs, { h = round(f.z[2]), pts = f.pts, tag = "model", id = entry.placement.id })
		end
	end
end
for _, model in require("../../src/shared/Data/Town/models") :: any do
	local geo = Town.geo(model.model)
	if geo then
		addModel(model.id, model.model, model, 1, (geo :: any).hide)
		for _, f in WorldModels.footprint(geo :: any, model) do
			table.insert(roofs, { h = round(f.z[2]), pts = f.pts, tag = "townmodel", id = model.id })
		end
	end
end

-- every land's rectangle and the map it belongs to: which climate paints it (each map's own square comes first)
local lands = {}
for _, id in WorldLayout.PROTO_OPEN do
	local at, size = assert(Maps.origin(id)), assert(Maps.byId[id]).size
	table.insert(lands, { map = id, x = at.x, z = at.z, hx = size.x / 2, hz = size.z / 2 })
end
for _, land in Lands.active(true) do
	table.insert(lands, { map = land.map, x = land.x, z = land.z, hx = land.hx, hz = land.hz })
end

fs.writeFile(out, serde.encode("json", { trees = trees, roads = roads, roofs = roofs, models = models, lands = lands }))
print(`{#trees} trees, {#roads} roads, {#roofs} roofs -> {out}`)
