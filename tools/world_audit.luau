--!strict
-- 2026-12-23: the walk audit of the open world's landmark models (Data/WorldModels), offline:
--   lune run tools/world_audit.luau <map> [only=<placement id part>] [at=<world x>,<world z>] [deep] [grid] [dump=<folder> [margin=<studs>]]
-- For every placed model of a map (its lands too) it builds the ground the server writes (Logic/MapTerrain at the
-- 4-stud cells, the models' pads and holes as World/WorldModelWriter writes them) and every solid thing (the models'
-- collision, the generators' Builds they do not replace), lays a 1-stud grid of standing floors over the model and its
-- nearest road and walks it from the road with a body 2 wide and 5 tall:
--   walk = steps up to 2.2 studs; jump = steps up to 6.5 (Roblox jumps 7.2), any fall, swimming, ladders (truss).
-- Printed per model: POINT (NPCs, quest places, respawns, arrivals, camp places, fishing spots, gathering nodes,
-- monster groups: inside something solid, or reached only by a jump or not at all), STUCK (floors a player can get
-- onto and not leave), CLOSED (floors nobody reaches), BURIED (a floor of the model under the terrain), FLOATS
-- (a piece whose foot hangs over 1 stud), HIT (a Build's piece inside the model's solids) and, for the whole map,
-- ROAD (a road narrower than 4 studs between solid things).
-- `tunnel=<way id>` audits the inside of a tunnel way's halls instead (role "hall"): the ground is the tunnel's floor
-- with the halls' pits and the hidden dock's pool, rock everywhere else, the tunnel's own dressing beside the model.
-- `trace=<blender x>,<y>,<h>` prints how a jumping player gets to the floor nearest that point of the model.
-- `at=` prints the column of the ground and the solids at a world point: the second, direct measurement.
-- `pit=<world x>,<world z>` measures one place again without the grid of a stud: a body every eighth of a stud, its jump up and
-- over in the air, for 7 studs round: is there a hollow it gets into and not out of, how large. Every STUCK is measured
-- so: "gets away" is the coarse grid's mistake (terraces narrower than a body), TRAP a real one.
-- `shift=0.5,0.5` lays the walk's grid between its usual points (a slot narrower than a stud shows on one of them).
-- `deep` lists every cluster instead of the largest; `grid` draws the model in its own frame every 3 studs: the ground
-- over the base, then the lowest floor a player walks to (`j`: jumps to, `.`: none). `dump` writes the ground and the
-- walked floors of each model in its own frame every stud (json) for tools/world_audit_mesh.py, which compares them
-- with the art's own meshes (a visible floor without collision, an invisible one, things in the air). The findings are suspicions: heights are read between the
-- 2026-12-23: every length printed or dumped is in world studs in the model's frame ("blender"): of an enlarged placement
-- (Data/WorldModels `scale`) divide by the scale for the art's. STEP: a step of it that was walked in the art's size and
-- is over 2.2 now. tools/world_room.py reads a dump's free circles.
-- cells' middles, a kit model may be a little smaller than its stand-in pieces.
-- `terrain=<folder>` (2026-12-24) writes only the ground under each model (the dump without `walked`) in seconds and ends:
-- for tools/swiat/styk_z_terenem.py. `wide=<studs>` with it: so much more ground round each model
-- (tools/swiat/podglad_posterunku.py).
-- `quests` (2026-12-23): only the quest anchors: BARE = the player is told to use or read something at the anchor, but
-- nothing is built within 10 studs of it and Logic/QuestThings has no thing for it (run it after a place is rebuilt).
-- `rooms=<file>` (2026-12-24): the free circle round each world point { x, z } of the json file and the way to it from the
-- nearest road; the answers are written over the file. Called by tools/quest_room.luau, which explains the numbers.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local Areas = require("../src/shared/Data/Areas")
local AreaTypes = require("../src/shared/Data/Areas/Types")
local LandGen = require("../src/shared/Logic/LandGen")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Npcs = require("../src/shared/Data/Npcs")
local Outposts = require("../src/shared/Data/Outposts")
local PassTerrain = require("../src/shared/Logic/PassTerrain")
local SignSpots = require("../src/shared/Logic/SignSpots")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local Terrain = require("../src/shared/Data/Terrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local TunnelWay = require("../src/shared/Logic/TunnelWay")
local WanderingMerchant = require("../src/shared/Data/WanderingMerchant")
local WorldGen = require("../src/shared/Logic/WorldGen")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")
local WorldModelsData = require("../src/shared/Data/WorldModels")
local WorldWays = require("../src/shared/Data/WorldWays")

local STEP, JUMP, CLIMB_OUT = 2.2, 6.5, 2.5
local HEAD, RADIUS = 4.8, 0.9
local BODIES = { RADIUS, 1 } -- a hollow is measured with both: the wider one wedges where the other squeezes out
local MARGIN = 20
local BUCKET = 8

local mapId = process.args[1] or "meadows"
local only: string? = nil
local at: { number }? = nil
local pit: { number }? = nil
local shift = { 0, 0 }
local deep, grid, questsOnly = false, false, false
local dump: string? = nil
local margin = 0 -- `margin=<studs>`: that much more of the ground round a dumped place (a pond beside it whole in the pictures)
local terrainDump: string? = nil
local wide = 0 -- `wide=<studs>`: so much more ground round each model in that dump
local rooms: string? = nil
local tunnelId: string? = nil
local trace: { number }? = nil
for _, arg in process.args do
	only = string.match(arg, "^only=(.+)$") or only
	local x, z = string.match(arg, "^at=([%-%d%.]+),([%-%d%.]+)$")
	if x and z then
		at = { tonumber(x) :: number, tonumber(z) :: number }
	end
	tunnelId = string.match(arg, "^tunnel=(.+)$") or tunnelId
	local px, pz = string.match(arg, "^pit=([%-%d%.]+),([%-%d%.]+)$")
	if px and pz then
		pit = { tonumber(px) :: number, tonumber(pz) :: number }
	end
	local sx, sz = string.match(arg, "^shift=([%d%.]+),([%d%.]+)$")
	if sx and sz then
		shift = { tonumber(sx) :: number, tonumber(sz) :: number }
	end
	deep = deep or arg == "deep"
	questsOnly = questsOnly or arg == "quests"
	local tx, ty, th = string.match(arg, "^trace=([%-%d%.]+),([%-%d%.]+),([%-%d%.]+)$")
	if tx and ty and th then
		trace = { tonumber(tx) :: number, tonumber(ty) :: number, tonumber(th) :: number }
	end
	grid = grid or arg == "grid"
	dump = string.match(arg, "^dump=(.+)$") or dump
	margin = tonumber(string.match(arg, "^margin=(%d+)$")) or margin
	terrainDump = string.match(arg, "^terrain=(.+)$") or terrainDump
	wide = tonumber(string.match(arg, "^wide=(%d+)$")) or wide
	rooms = string.match(arg, "^rooms=(.+)$") or rooms
end
local offset = assert(WorldLayout.offset(mapId, true), `no open map {mapId}`)
local OX, OZ = offset.x, offset.z

-- Ground ----------------------------------------------------------------------------------------------------------

type Column = { h: number, w: number? }
local columns: { [number]: Column } = {}
local function column(i: number, k: number): Column
	local key = i * 65536 + k
	local c = columns[key]
	if not c then
		local x, z = i * 4 + 2 - OX, k * 4 + 2 - OZ
		-- 2026-12-25: past the map's edge on another map's land (the Wolf Gorge's tower stands in Podgórze, 14 studs before
		-- Duskwood's square) the ground is that land's: the map's own height function draws its closed rim there
		local land = Lands.at(x + OX, z + OZ)
		if land and land.map ~= mapId then
			local o = assert(WorldLayout.offset(land.map, true))
			x, z = x + OX - o.x, z + OZ - o.z
			c = { h = MapTerrain.height(land.map, x, z) or 0, w = MapTerrain.water(land.map, x, z) }
		else
			c = { h = MapTerrain.height(mapId, x, z) or 0, w = MapTerrain.water(mapId, x, z) }
		end
		columns[key] = c
	end
	return c
end

local tunnel = if tunnelId then assert(TunnelWay.get(tunnelId), `no tunnel {tunnelId}`) else nil
local function always(): boolean
	return true
end

-- The drawn ground between the cells' middles.
local function ground(x: number, z: number): number
	if tunnel then
		local floor = TunnelWay.floorOf(tunnel, x, z, 0)
		return if floor then floor - TunnelWay.shaftDepth(tunnel, x, z, always) else 400
	end
	local fx, fz = (x - 2) / 4, (z - 2) / 4
	local i, k = math.floor(fx), math.floor(fz)
	local tx, tz = fx - i, fz - k
	local a, b = column(i, k).h, column(i + 1, k).h
	local c, d = column(i, k + 1).h, column(i + 1, k + 1).h
	return (a + (b - a) * tx) * (1 - tz) + (c + (d - c) * tx) * tz
end

local function water(x: number, z: number): number?
	local dock = tunnel and tunnel.dock
	if tunnel then
		if dock and (x - dock.x) ^ 2 + (z - dock.z) ^ 2 < dock.r * dock.r then
			return if ground(x, z) < dock.y - 1.3 then dock.y - 1 else nil -- a stud under the floor (TunnelWay.carve)
		end
		return nil
	end
	local w = column(x // 4, z // 4).w
	return if w and w > ground(x, z) + 0.3 then w else nil
end

local entries = {}
for _, entry in WorldModels.active(true) do
	local p = entry.placement
	if if tunnelId then p.tunnel == tunnelId else p.map == mapId and not p.persistent and p.role ~= "hall" then
		table.insert(entries, entry)
	end
end

-- The pads and holes in the server's order, over the bases it measures.
local bases: { [string]: number } = {}
local LIFT = TerrainLayers.LIFT
for _, entry in entries do
	local p, place = entry.placement, entry.place
	local base = p.ground.y
	if not base then
		local low = math.huge
		for _, s in p.ground.samples or { { 0, 0 } } do
			local x, z = WorldModels.point(place, s[1], s[2])
			local h = ground(x, z)
			if p.ground.water then
				h = math.max(h, water(x, z) or h)
			end
			low = math.min(low, h)
		end
		base = low - (p.ground.sink or 0)
	end
	bases[p.id] = base :: number
	local function each(bx: number, by: number, reach: number, fn: (c: Column, x: number, z: number, r: number) -> ())
		local cx, cz = WorldModels.point(place, bx, by)
		for i = (cx - reach) // 4, (cx + reach) // 4 do
			for k = (cz - reach) // 4, (cz + reach) // 4 do
				local x, z = i * 4 + 2, k * 4 + 2
				fn(column(i, k), x, z, math.sqrt((x - cx) ^ 2 + (z - cz) ^ 2))
			end
		end
	end
	local function pads(over: boolean)
		for _, pad in WorldModels.padsOf(p, over) do
			each(pad.x, pad.y, pad.rOut, function(c, _x, _z, r)
				if r <= pad.rOut then
					c.h = WorldModels.padFill(pad, r, base :: number, c.h - LIFT) + LIFT
				end
			end)
		end
	end
	pads(false)
	local relief = entry.geo.relief
	if relief then
		local w, d = (relief.nx - 1) * relief.step, (#relief.z // relief.nx - 1) * relief.step
		each(relief.x + w / 2, relief.y + d / 2, math.sqrt(w * w + d * d) / 2 + 4, function(c, x, z)
			local h = WorldModels.reliefHeight(relief, WorldModels.toLocal(place, x, z))
			if h then
				c.h, c.w = (base :: number) + h, nil
			end
		end)
	end
	pads(true)
	for _, hole in p.holes or {} do
		each(hole.x, hole.y, math.max(hole.rx, hole.ry) * 1.5, function(c, x, z)
			local bx, by = WorldModels.toLocal(place, x, z)
			local fill = WorldModels.holeFill(hole, bx, by, base :: number)
			if fill then
				c.h = math.min(c.h, fill + LIFT)
				if hole.water then
					c.w = (base :: number) + hole.water
				end
			end
		end)
	end
end

-- Solids ----------------------------------------------------------------------------------------------------------

type Solid = {
	kind: string, -- box, wedge, cyl (axis along local x), ball
	c: { number },
	r: { number }, -- row-major local -> world
	half: { number },
	of: string, -- placement id or Build name
	model: boolean,
	climb: boolean?,
}
local buckets: { [number]: { Solid } } = {}
local modelSolids: { [string]: { Solid } } = {}

local function bucketKey(i: number, k: number): number
	return i * 65536 + k
end

local function addSolid(s: Solid)
	local ex = math.abs(s.r[1]) * s.half[1] + math.abs(s.r[2]) * s.half[2] + math.abs(s.r[3]) * s.half[3] + 1
	local ez = math.abs(s.r[7]) * s.half[1] + math.abs(s.r[8]) * s.half[2] + math.abs(s.r[9]) * s.half[3] + 1
	for i = (s.c[1] - ex) // BUCKET, (s.c[1] + ex) // BUCKET do
		for k = (s.c[3] - ez) // BUCKET, (s.c[3] + ez) // BUCKET do
			local key = bucketKey(i, k)
			local list = buckets[key]
			if not list then
				list = {}
				buckets[key] = list
			end
			table.insert(list, s)
		end
	end
	if s.model then
		local list = modelSolids[s.of] or {}
		modelSolids[s.of] = list
		table.insert(list, s)
	end
end

local function yawed(deg: number): { number }
	local a = math.rad(deg)
	local c, s = math.cos(a), math.sin(a)
	return { c, 0, s, 0, 1, 0, -s, 0, c }
end

for _, entry in entries do
	local base = bases[entry.placement.id]
	local rot = entry.place.rot
	for _, c in entry.geo.collide do
		local function add(
			kind: string,
			cx: number,
			cy: number,
			lo: number,
			hi: number,
			sx: number,
			sy: number,
			yaw: number
		)
			local x, z = WorldModels.point(entry.place, cx, cy)
			addSolid({
				kind = kind,
				c = { x, base + (lo + hi) / 2, z },
				r = yawed(rot + yaw),
				half = { sx / 2, (hi - lo) / 2, sy / 2 },
				of = entry.placement.id,
				model = true,
				climb = c.kind == "truss",
			})
		end
		if c.kind == "cyl" then
			local x, z = WorldModels.point(entry.place, c.c[1], c.c[2])
			addSolid({
				kind = "cyl",
				c = { x, base + (c.z[1] + c.z[2]) / 2, z },
				r = { 0, -1, 0, 1, 0, 0, 0, 0, 1 },
				half = { (c.z[2] - c.z[1]) / 2, c.r, c.r },
				of = entry.placement.id,
				model = true,
			})
		elseif c.kind == "slab" then
			error(`slab in {entry.placement.id}: not measured`)
		else
			local cx, cy = (c.x[1] + c.x[2]) / 2, (c.y[1] + c.y[2]) / 2
			local sx, sy = c.x[2] - c.x[1], math.abs(c.y[2] - c.y[1])
			local yaw = c.yaw or 0
			if c.kind == "ramp" then
				if c.z[2] - c.z[1] > 0.05 then
					add("wedge", cx, cy, c.z[1], c.z[2], sx, sy, yaw + (if c.y[2] > c.y[1] then 0 else 180))
				end
				if c.z[1] - c.base > 0.05 then
					add("box", cx, cy, c.base, c.z[1], sx, sy, yaw)
				end
			elseif c.kind == "truss" then
				add("box", cx, cy, c.z[1], c.z[2], 2, 2, yaw)
			else
				add("box", cx, cy, c.z[1], c.z[2], sx, sy, yaw)
			end
		end
	end
end

-- The generators' Builds (those the models stand for left out), world studs.
type BuildPiece = {
	x: number,
	y: number,
	z: number,
	of: string,
	tag: string,
	size: { number },
	r: { number },
	col: boolean,
}
local buildPieces: { BuildPiece } = {}
local function addBuilds(builds: { any }, ox: number, oz: number, landId: string?)
	local replaced = WorldModels.replacedBuilds(mapId, always, landId)
	for _, b in builds do
		if replaced[b.name] then
			continue
		end
		local r = yawed(b.at.rot)
		for _, piece in b.bp.pieces do
			local p, q = piece.p, piece.r
			local x = ox + b.at.x + r[1] * p[1] + r[3] * p[3]
			local z = oz + b.at.z + r[7] * p[1] + r[9] * p[3]
			local y = b.at.y + p[2]
			local m = table.create(9, 0)
			for i = 0, 2 do
				for j = 1, 3 do
					m[i * 3 + j] = r[i * 3 + 1] * q[j] + r[i * 3 + 2] * q[j + 3] + r[i * 3 + 3] * q[j + 6]
				end
			end
			table.insert(
				buildPieces,
				{ x = x, y = y, z = z, of = b.name, tag = b.tag, size = piece.size, r = m, col = piece.col }
			)
			if piece.col then
				addSolid({
					kind = if piece.s == "corner" then "box" else piece.s,
					c = { x, y, z },
					r = m,
					half = { piece.size[1] / 2, piece.size[2] / 2, piece.size[3] / 2 },
					of = b.name,
					model = false,
				})
			end
		end
	end
end
-- 2026-12-23: a pass's own parts beside its model: the invisible walls and the props the model does not replace
local BRIDGE =
	{ plank = "BridgePlank", timber = "BridgeTimber", rope = "BridgeRope", pier = "BridgePier", rail = "BridgeRail" }
for _, entry in entries do
	local p = entry.placement
	local pass = if p.role == "pass" and p.way then PassTerrain.get(p.way.id) else nil
	if not pass then
		continue
	end
	local gone: { string } = if p.replaces then p.replaces.names else {}
	local function block(a: { number }, b: { number }, w: number, h: number, of: string, longer: number)
		local dx, dy, dz = b[1] - a[1], b[2] - a[2], b[3] - a[3]
		local flatLen = math.sqrt(dx * dx + dz * dz)
		if flatLen < 0.5 or math.abs(dy) > flatLen then
			return
		end
		local ux, uz = dx / flatLen, dz / flatLen
		addSolid({
			kind = "box",
			c = { (a[1] + b[1]) / 2, (a[2] + b[2]) / 2, (a[3] + b[3]) / 2 },
			r = { -uz, 0, -ux, 0, 1, 0, ux, 0, -uz },
			half = { w / 2, h / 2, (flatLen + longer) / 2 },
			of = of,
			model = false,
		})
	end
	for _, w in pass.walls() do
		block({ w[1], w[5] + 40, w[2] }, { w[3], w[5] + 40, w[4] }, 4, 80, "pass wall", 3)
	end
	for _, prop in pass.props() do
		if prop.kind ~= "rope" and not table.find(gone, BRIDGE[prop.kind] or "") then
			block(prop.a, prop.b, prop.w, prop.h or prop.w, prop.kind, 0)
		end
	end
end
if tunnel then
	for _, p in TunnelWay.props(tunnel, always) do
		if p.collide and not p.ground then
			local len = math.max(1e-6, math.sqrt(p.dx * p.dx + p.dz * p.dz))
			local dx, dz = p.dx / len, p.dz / len
			addSolid({
				kind = "box",
				c = { p.x, p.y, p.z },
				r = { -dz, 0, -dx, 0, 1, 0, dx, 0, -dz }, -- CFrame.lookAt: -Z along (dx, dz)
				half = { p.sx / 2, p.sy / 2, p.sz / 2 },
				of = p.kind,
				model = false,
			})
		end
	end
else
	addBuilds(WorldGen.get(mapId).all(), OX, OZ)
end
for _, land in Lands.list do
	-- (2026-12-25: and those of another map's land one of the models stands on)
	local here = land.map == mapId
	for _, entry in if tunnel or here then {} else entries do
		here = here or Lands.at(entry.place.x, entry.place.z) == land
	end
	local gen = if here and not tunnel then LandGen.get(land.id) else nil
	if gen then
		addBuilds(gen.builds, land.x, land.z, land.id)
	end
end

if questsOnly then
	local REACH = 10
	local function near(ax: number, az: number): boolean
		local function close(x: number, z: number, r: { number }, hx: number, hy: number, hz: number): boolean
			local ex = math.abs(r[1]) * hx + math.abs(r[2]) * hy + math.abs(r[3]) * hz
			local ez = math.abs(r[7]) * hx + math.abs(r[8]) * hy + math.abs(r[9]) * hz
			local dx, dz = math.max(0, math.abs(x - ax) - ex), math.max(0, math.abs(z - az) - ez)
			return dx * dx + dz * dz < REACH * REACH
		end
		for _, p in buildPieces do
			if p.tag ~= "trees" and close(p.x, p.z, p.r, p.size[1] / 2, p.size[2] / 2, p.size[3] / 2) then
				return true
			end
		end
		for _, list in modelSolids do
			for _, s in list do
				if close(s.c[1], s.c[3], s.r, s.half[1], s.half[2], s.half[3]) then
					return true
				end
			end
		end
		return false
	end
	local QuestThings = require("../src/shared/Logic/QuestThings")
	local Quests = require("../src/shared/Data/Quests")
	local seen, bare = 0, 0
	for _, list in { Quests.Main.list, Quests.Side.list } :: { any } do
		for _, quest in list do
			for _, o in quest.objectives do
				if (o.type ~= "use" and o.type ~= "mechanic" and o.type ~= "track") or QuestThings.TRACES[o.action] then
					continue
				end
				for _, id in o.anchors or { o.anchor } do
					local a, map = Areas.anchorById(id)
					if a and map == mapId then
						seen += 1
						if not QuestThings.THINGS[id] and not near(a.x + OX, a.z + OZ) then
							bare += 1
							print(`BARE {quest.id}: {id} ({a.x}, {a.z}) {o.action}`)
						end
					end
				end
			end
		end
	end
	print(`{mapId}: {seen} quest objects, {bare} bare`)
	process.exit(0)
end

-- Where the vertical line at (x, z) is inside the solid (grown sideways by `grow`): its low and high end.
local function hit(s: Solid, x: number, z: number, grow: number): (number?, number)
	local r, h = s.r, s.half
	local dx, dz = x - s.c[1], z - s.c[3]
	local o1, o2, o3 = r[1] * dx + r[7] * dz, r[2] * dx + r[8] * dz, r[3] * dx + r[9] * dz
	local d1, d2, d3 = r[4], r[5], r[6]
	local lo, hi = -math.huge, math.huge
	local function slab(o: number, d: number, half: number)
		local g = half + grow * math.sqrt(math.max(0, 1 - d * d))
		if math.abs(d) < 1e-6 then
			if math.abs(o) > g then
				lo, hi = 1, 0
			end
			return
		end
		local a, b = (-g - o) / d, (g - o) / d
		lo, hi = math.max(lo, math.min(a, b)), math.min(hi, math.max(a, b))
	end
	if s.kind == "ball" then
		local rad = math.min(h[1], h[2], h[3])
		local q = rad * rad - math.max(0, math.sqrt(dx * dx + dz * dz) - grow) ^ 2
		if q <= 0 then
			return nil, 0
		end
		lo, hi = -math.sqrt(q), math.sqrt(q)
	elseif s.kind == "cyl" then
		slab(o1, d1, h[1])
		local rad = math.min(h[2], h[3]) + grow
		local A = d2 * d2 + d3 * d3
		local B = o2 * d2 + o3 * d3
		local C = o2 * o2 + o3 * o3 - rad * rad
		if A < 1e-9 then
			if C > 0 then
				return nil, 0
			end
		else
			local D = B * B - A * C
			if D <= 0 then
				return nil, 0
			end
			D = math.sqrt(D)
			lo, hi = math.max(lo, (-B - D) / A), math.min(hi, (-B + D) / A)
		end
	else
		slab(o1, d1, h[1])
		slab(o2, d2, h[2])
		slab(o3, d3, h[3])
		if s.kind == "wedge" then
			-- under the slope: y / hy <= z / hz
			local o, d = o2 / h[2] - o3 / h[3], d2 / h[2] - d3 / h[3]
			if math.abs(d) < 1e-9 then
				if o > 0 then
					return nil, 0
				end
			elseif d > 0 then
				hi = math.min(hi, -o / d)
			else
				lo = math.max(lo, -o / d)
			end
		end
	end
	if lo >= hi then
		return nil, 0
	end
	return s.c[2] + lo, s.c[2] + hi
end

local NONE: { Solid } = {}
local function near(x: number, z: number): { Solid }
	return buckets[bucketKey(x // BUCKET, z // BUCKET)] or NONE
end

-- Does a body with its feet at y stand free at (x, z)? The solid in its way, nil when free.
local function blocked(x: number, z: number, y: number, radius: number): Solid?
	for _, s in near(x, z) do
		if s.climb then
			continue
		end
		local lo, hi = hit(s, x, z, radius)
		if lo and hi > y + STEP and lo < y + HEAD then
			return s
		end
	end
	return nil
end

-- The floors a body can stand on at (x, z), lowest first.
local function floors(x: number, z: number, radius: number?): { number }
	local g = ground(x, z)
	if tunnel and g > 300 then
		return {} -- the rock round the tunnel
	end
	local tops = { g }
	local spans: { { number } } = {}
	for _, s in near(x, z) do
		if s.climb then
			continue
		end
		local lo, hi = hit(s, x, z, 0)
		if lo then
			table.insert(spans, { lo, hi })
			if hi > g then
				table.insert(tops, hi)
			end
		end
	end
	table.sort(tops)
	local out: { number } = {}
	for _, y in tops do
		if #out > 0 and y - out[#out] < 0.1 then
			continue
		end
		local free = true
		for _, sp in spans do
			if sp[1] < y + 0.5 and sp[2] > y + 0.05 then
				-- a slightly higher top beside it is the floor instead
				free = false
				break
			end
		end
		if free and not blocked(x, z, y, radius or RADIUS) then
			table.insert(out, y)
		end
	end
	return out
end

if at then
	local x, z = at[1], at[2]
	print(`ground {ground(x, z)}  water {tostring(water(x, z))}`)
	for _, s in near(x, z) do
		local lo, hi = hit(s, x, z, 0)
		if lo then
			print(string.format("%s %s %.2f .. %.2f", s.of, s.kind, lo, hi))
		end
	end
	print(`stand at {table.concat(floors(x, z), ", ")}`)
	process.exit(0)
end

-- The second, direct measurement of a hollow at the world point (x0, z0), without the walk's grid of a stud: a body of
-- `radius` every eighth of a stud for REACH studs round, its jump up and over in the air. Which floors within 4 studs does it
-- get onto and not away from: one line each
-- (under LEAST sq: a point of the grid that only just touches the walls round it, a body slides on from there).
local function hollows(x0: number, z0: number, radius: number, step: number?): { string }
	local lines: { string } = {}
	if not step and #hollows(x0, z0, radius, 0.25) == 0 then
		return {} -- a body that gets away every quarter stud does so on the finer grid too
	end
	local S, REACH, UP = step or 0.125, 7, 0.5 -- the plan's grid, how far round, the heights' grid
	local LEAST = if step then 0 else 0.3
	local HOP = 4 / S -- steps of S a jump carries sideways
	local side = 2 * REACH / S + 1
	local ox, oz = x0 - REACH, z0 - REACH
	local tops: { { number } } = table.create(side * side)
	for c = 0, side * side - 1 do
		tops[c + 1] = floors(ox + c // side * S, oz + c % side * S, radius)
	end
	local free: { [number]: boolean } = {}
	-- room for a body with its feet at the height h * UP (no step up: it is in the air)
	local function room(c: number, h: number): boolean
		local key = c * 4096 + h + 2048
		local known = free[key]
		if known == nil then
			known = true
			local x, z, y = ox + c // side * S, oz + c % side * S, h * UP
			for _, s in if ground(x, z) > y + 0.1 then {} else near(x, z) do
				local lo, hi = hit(s, x, z, radius)
				if lo and hi > y + 0.1 and lo < y + HEAD then
					known = s.climb == true
					if not known then
						break
					end
				end
			end
			known = known and ground(x, z) <= y + 0.1
			free[key] = known
		end
		return known
	end
	local function onRim(c: number): boolean
		local i, k = c // side, c % side
		return i == 0 or k == 0 or i == side - 1 or k == side - 1
	end
	-- the floors (cell * 16 + number) a body gets to from `start`; nil once it stands on one that is `away`
	local function reach(start: { number }, away: ((node: number) -> boolean)?): { [number]: boolean }?
		local seen: { [number]: boolean } = {}
		local air: { [number]: number } = {}
		local queue: { { number } } = {}
		local function fly(c: number, h: number, left: number)
			local key = c * 4096 + h + 2048
			if (air[key] or -1) < left and room(c, h) then
				air[key] = left
				table.insert(queue, { c, h, left })
			end
		end
		local function stand(c: number, n: number)
			if seen[c * 16 + n] then
				return
			end
			seen[c * 16 + n] = true
			local y = tops[c + 1][n]
			for h = math.ceil(y / UP), math.floor((y + JUMP) / UP) do
				if not room(c, h) then
					if h * UP > y + STEP then
						break
					end
					continue
				end
				fly(c, h, HOP)
			end
		end
		for _, node in start do
			stand(node // 16, node % 16)
		end
		local head = 1
		while head <= #queue do
			local c, h, left = queue[head][1], queue[head][2], queue[head][3]
			head += 1
			local low = h * UP - UP
			for n, y in tops[c + 1] do
				if y > low and y <= h * UP + 0.1 then
					if away and away(c * 16 + n) then
						return nil
					end
					stand(c, n)
				end
			end
			fly(c, h - 1, left)
			if left > 0 then
				local i, k = c // side, c % side
				for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
					local a, b = i + d[1], k + d[2]
					if a >= 0 and b >= 0 and a < side and b < side then
						fly(a * side + b, h, left - 1)
					end
				end
			end
		end
		return seen
	end
	local rim: { number } = {}
	for c = 0, side * side - 1 do
		for n in if onRim(c) then tops[c + 1] else {} do
			table.insert(rim, c * 16 + n)
		end
	end
	local entered = assert(reach(rim), "the floors round it")
	local out: { [number]: boolean } = {}
	local function away(node: number): boolean
		return out[node] == true or onRim(node // 16)
	end
	for c = 0, side * side - 1 do
		local x, z = ox + c // side * S, oz + c % side * S
		for n in if (x - x0) ^ 2 + (z - z0) ^ 2 < 16 then tops[c + 1] else {} do
			local node = c * 16 + n
			if not entered[node] or out[node] ~= nil then
				continue
			end
			local got = reach({ node }, away)
			if not got then
				out[node] = true
				continue
			end
			local size, lo, hi, sx, sz = 0, math.huge, -math.huge, 0, 0
			for other in got do
				out[other] = false
				local oc = other // 16
				local oy = tops[oc + 1][other % 16]
				size += 1
				lo, hi = math.min(lo, oy), math.max(hi, oy)
				sx += ox + oc // side * S
				sz += oz + oc % side * S
			end
			local wx, wz = sx / size, sz / size
			if size * S * S >= LEAST then
				table.insert(
					lines,
					string.format(
						"TRAP %.1f sq  world (%.1f, %.1f) y %.1f..%.1f",
						size * S * S,
						sx / size,
						sz / size,
						lo,
						hi
					)
				)
			end
		end
	end
	return lines
end

if pit then
	for _, radius in BODIES do
		local found = hollows(pit[1], pit[2], radius)
		print(`a body {2 * radius} wide: {#found} traps`)
		for _, line in found do
			print(line)
		end
	end
	process.exit(0)
end

-- Roads and points --------------------------------------------------------------------------------------------------

local roadPoints: { { number } } = {} -- world x, z, half width, road number
local roadNames: { string } = {}
local function addRoad(name: string, pts: { { number } }, half: number)
	table.insert(roadNames, name)
	for i = 1, #pts - 1 do
		local a, b = pts[i], pts[i + 1]
		local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		for d = 0, len, 2 do
			local t = d / math.max(len, 1e-6)
			table.insert(roadPoints, {
				a[1] + (b[1] - a[1]) * t,
				a[2] + (b[2] - a[2]) * t,
				half,
				#roadNames,
				(b[1] - a[1]) / math.max(len, 1e-6),
				(b[2] - a[2]) / math.max(len, 1e-6),
			})
		end
	end
end
local function flat(points: { number }, ox: number, oz: number): { { number } }
	local out: { { number } } = {}
	for i = 1, #points - 1, 2 do
		table.insert(out, { points[i] + ox, points[i + 1] + oz })
	end
	return out
end
for i, road in Areas.byMap[mapId].roads do
	addRoad(`road {i}`, flat(road.points, OX, OZ), road.width / 2)
end
for _, land in Lands.list do
	if land.map == mapId then
		for i, road in LandTerrain.data(land.id).areas.roads do
			addRoad(`{land.id} road {i}`, flat(road.points, land.x, land.z), road.width / 2)
		end
	end
end
for _, way in WorldWays do
	if way.from == mapId or way.to == mapId then
		local first = #roadPoints
		addRoad(`way {way.id}`, way.pts, way.half)
		-- 2026-12-23: the walked floor's height: a bridge is started on its deck, not in the river under it
		local pass = PassTerrain.get(way.id)
		if pass then
			for i = first + 1, #roadPoints do
				local p = roadPoints[i]
				local _, s = pass.near(p[1], p[2])
				p[7] = pass.deckAt(p[1], p[2]) or pass.floorAt(s)
			end
		end
	end
end

-- The rooms of single points (tools/quest_room.luau): cells a stud wide, their floors measured when first asked for.
if rooms then
	local NEAR, CLOSE, MOST, STEP_FIGHT, REACH, TRIES = 20, 8, 24, 1.6, 6, 60000
	local SIDES = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }
	type Cell = { y: { number }, wet: boolean }
	local cells: { [number]: Cell } = {}
	local function cellAt(i: number, k: number): Cell
		local key = i * 65536 + k
		local c = cells[key]
		if not c then
			local x, z = i + 0.5, k + 0.5
			local w = water(x, z)
			local y = floors(x, z)
			local wet = false
			for n, h in y do
				if w and h < w - CLIMB_OUT then
					y[n], wet = w - CLIMB_OUT, true
				end
			end
			c = { y = y, wet = wet }
			cells[key] = c
		end
		return c
	end
	local roadCells: { [number]: { number } } = {}
	for _, p in roadPoints do
		for a = -1, 1 do
			for b = -1, 1 do
				roadCells[(p[1] // 1 + a) * 65536 + p[2] // 1 + b] = p
			end
		end
	end
	-- From the place back to the nearest road, the cells nearest to it first: the steps a body takes on its way there.
	local function reaches(i0: number, k0: number, y0: number, up: number, fall: number, swims: boolean): boolean
		local best, tx, tz = math.huge, 0, 0
		for _, p in roadPoints do
			local d = (p[1] - i0) ^ 2 + (p[2] - k0) ^ 2
			if d < best then
				best, tx, tz = d, p[1], p[2]
			end
		end
		local heap: { { number } } = {}
		local seen: { [number]: { number } } = {}
		local function push(i: number, k: number, y: number)
			local key = i * 65536 + k
			local known = seen[key]
			if known and table.find(known, y) then
				return
			end
			if known then
				table.insert(known, y)
			else
				seen[key] = { y }
			end
			local node = { math.sqrt((i - tx) ^ 2 + (k - tz) ^ 2), i, k, y }
			local at_ = #heap + 1
			while at_ > 1 and heap[at_ // 2][1] > node[1] do
				heap[at_] = heap[at_ // 2]
				at_ //= 2
			end
			heap[at_] = node
		end
		push(i0, k0, y0)
		local tries = 0
		while #heap > 0 and tries < TRIES do
			tries += 1
			local top, last = heap[1], table.remove(heap) :: { number }
			if #heap > 0 then
				local at_ = 1
				while true do
					local child = at_ * 2
					if child > #heap then
						break
					end
					if child < #heap and heap[child + 1][1] < heap[child][1] then
						child += 1
					end
					if heap[child][1] >= last[1] then
						break
					end
					heap[at_] = heap[child]
					at_ = child
				end
				heap[at_] = last
			end
			local i, k, y = top[2], top[3], top[4]
			local road = roadCells[i * 65536 + k]
			if road and math.abs(y - (road[7] or ground(i + 0.5, k + 0.5))) < 3 then
				return true
			end
			for _, d in SIDES do
				local c = cellAt(i + d[1], k + d[2])
				if c.wet and not swims then
					continue
				end
				for _, h in c.y do
					if y - h <= up and h - y <= fall then
						push(i + d[1], k + d[2], h)
					end
				end
			end
		end
		return false
	end
	local answers = {}
	for _, p in serde.decode("json", fs.readFile(rooms)) :: { { x: number, z: number } } do
		local ci, ck = p.x // 1, p.z // 1
		local span = NEAR + MOST + 1
		local width = 2 * span + 1
		-- the largest floor that starts within arm's reach of the place, and its cell nearest to it
		local taken: { [string]: boolean } = {}
		local mark: { [number]: boolean }, size = {}, 0
		local start: { number }? = nil
		for a = -REACH, REACH do
			for b = -REACH, REACH do
				local d = a * a + b * b
				for _, y in
					if d <= REACH * REACH and not cellAt(ci + a, ck + b).wet then cellAt(ci + a, ck + b).y else {}
				do
					if taken[`{a},{b},{y}`] then
						continue
					end
					taken[`{a},{b},{y}`] = true
					local own: { [number]: boolean }, count = {}, 0
					local first, firstD = { ci + a, ck + b, y }, d
					local stack = { { a, b, y } }
					while #stack > 0 do
						local node = table.remove(stack) :: { number }
						local key = (node[1] + span) * width + node[2] + span
						if not own[key] then
							own[key] = true
							count += 1
						end
						local far = node[1] ^ 2 + node[2] ^ 2
						if far < firstD then
							first, firstD = { ci + node[1], ck + node[2], node[3] }, far
						end
						for _, s in SIDES do
							local u, v = node[1] + s[1], node[2] + s[2]
							if math.abs(u) > span or math.abs(v) > span then
								continue
							end
							local c = cellAt(ci + u, ck + v)
							for _, h in if c.wet then {} else c.y do
								if math.abs(h - node[3]) <= STEP_FIGHT and not taken[`{u},{v},{h}`] then
									taken[`{u},{v},{h}`] = true
									table.insert(stack, { u, v, h })
								end
							end
						end
					end
					if count > size then
						mark, size, start = own, count, first
					end
				end
			end
		end
		-- the cells beside that floor, which narrow its circles
		local rim: { { number } } = {}
		for a = -span, span do
			for b = -span, span do
				if not mark[(a + span) * width + b + span] then
					for _, s in SIDES do
						local u, v = a + s[1], b + s[2]
						if math.abs(u) <= span and math.abs(v) <= span and mark[(u + span) * width + v + span] then
							table.insert(rim, { a, b })
							break
						end
					end
				end
			end
		end
		local r, rx, rz, close = 0, 0, 0, 0
		for a = -NEAR, NEAR do
			for b = -NEAR, NEAR do
				local d = a * a + b * b
				if d > NEAR * NEAR or not mark[(a + span) * width + b + span] then
					continue
				end
				local free = MOST * MOST
				for _, q in rim do
					free = math.min(free, (q[1] - a) ^ 2 + (q[2] - b) ^ 2)
					if free <= r * r and (free <= close * close or d > CLOSE * CLOSE) then
						break
					end
				end
				free = math.sqrt(free)
				-- of circles as large the one nearest to the place
				if free > r + 1e-6 or (free > r - 1e-6 and d < rx * rx + rz * rz) then
					r, rx, rz = free, a, b
				end
				if d <= CLOSE * CLOSE then
					close = math.max(close, free)
				end
			end
		end
		-- what stands round the circle
		local counts: { [string]: number } = {}
		for _, q in rim do
			if math.sqrt((q[1] - rx) ^ 2 + (q[2] - rz) ^ 2) < r + 2 then
				local x, z = ci + q[1] + 0.5, ck + q[2] + 0.5
				local s = blocked(x, z, ground(x, z), RADIUS)
				local name = if s then s.of elseif water(x, z) then "water" else "slope"
				counts[name] = (counts[name] or 0) + 1
			end
		end
		local walls: { string } = {}
		for name in counts do
			table.insert(walls, name)
		end
		table.sort(walls, function(a, b)
			return if counts[a] == counts[b] then a < b else counts[a] > counts[b]
		end)
		local road = "none"
		if start then
			local i, k, y = start[1], start[2], start[3]
			if reaches(i, k, y, STEP, 4, false) then
				road = "walk"
			elseif reaches(i, k, y, STEP, 4, true) then
				road = "wade"
			elseif reaches(i, k, y, JUMP, 60, true) then
				road = "jump"
			end
		end
		-- the surroundings, north up, a cell every 2 studs: `.` the measured floor (its height over the place's ground in
		-- twos once it is off by 2), `,` another floor, `~` water, `#` solid; `+` the place, `o` the circle's middle
		local drawn: { string } = {}
		for b = if table.find(process.args, "draw") then -32 else 34, 32, 2 do
			local row: { string } = {}
			for a = -32, 32, 2 do
				local c = cellAt(ci + a, ck + b)
				local text = if c.wet or water(p.x + a, p.z + b) then "~" elseif #c.y > 0 then "," else "#"
				if mark[(a + span) * width + b + span] and text ~= "~" then
					local off = math.round((c.y[1] - ground(p.x, p.z)) / 2)
					text = if off == 0 then "." elseif off > 0 then tostring(math.min(off, 9)) else "-"
				end
				if a == 0 and b == 0 then
					text = "+"
				elseif math.abs(a - rx) <= 1 and math.abs(b - rz) <= 1 then
					text = "o"
				end
				table.insert(row, text)
			end
			table.insert(drawn, table.concat(row))
		end
		-- under a deck or a terrace is not in a wall: he stands on it
		local stone = if #floors(p.x, p.z, 0.5) == 0 then blocked(p.x, p.z, ground(p.x, p.z), 0.5) else nil
		table.insert(answers, {
			r = r,
			close = close,
			x = ci + rx + 0.5,
			z = ck + rz + 0.5,
			road = road,
			inside = if stone then stone.of else nil,
			walls = table.move(walls, 1, 4, 1, {}),
			drawn = drawn,
		})
	end
	fs.writeFile(rooms, serde.encode("json", answers))
	process.exit(0)
end

type Point = { name: string, x: number, z: number, reach: number }
local points: { Point } = {}
local function point(name: string, x: number, z: number, reach: number)
	table.insert(points, { name = name, x = OX + x, z = OZ + z, reach = reach })
end
local data: AreaTypes.MapAreas = Areas.byMap[mapId]
for _, npc in Npcs.list do
	if npc.map == mapId and npc.position then
		point(`npc {npc.id}`, npc.position.x, npc.position.z, 5)
	end
end
for name, spot in data.npcSpots or {} :: any do
	point(`npcSpot {name}`, spot.x, spot.z, 5)
end
for _, outpost in Outposts.list do
	if outpost.map == mapId then
		point(`wagoner {outpost.id}`, outpost.spot.x, outpost.spot.z, 5)
		point(`landing {outpost.id}`, outpost.land.x, outpost.land.z, 1)
	end
end
for _, a in data.questAnchors or {} do
	point(`quest {a.id}`, a.x, a.z, 5)
end
for _, area in data.areas do
	point(`arrival {area.id}`, area.arrive.x, area.arrive.z, 1)
end
local shape = (Terrain.byMap :: any)[mapId]
for i, r in (shape and shape.respawns or {}) :: { any } do
	point(`respawn {i}`, r.x, r.z, 1)
end
if mapId == "meadows" then
	for i, r in { { -700, 30 }, { -60, -250 }, { 120, 300 }, { 395, -150 }, { 590, 284 } } do
		point(`respawn {i}`, r[1], r[2], 1) -- World/Layouts/meadows
	end
end
for _, stop in WanderingMerchant.spots do
	if stop.map == mapId then
		point(`merchant {stop.id}`, stop.x, stop.z, 5)
	end
end
for _, node in WorldGen.get(mapId).nodes() do
	point(`node {node.kind}`, node.x, node.z, 5)
end
for i, sign in SignSpots.forMap(mapId) do
	point(`sign {i}`, sign.x, sign.z, 5)
end
for _, e in SpawnerPlan.map(mapId, (Spawns.byMap :: any)[mapId] or {}) do
	table.insert(points, {
		name = `group {(e.data :: any).id or table.concat(e.kinds, "+")}`,
		x = e.origin.x,
		z = e.origin.z,
		reach = 3,
	})
end

-- The walk ----------------------------------------------------------------------------------------------------------

-- 2026-12-24: the frame of a model with the free circles of its camp lying beside it (the misty crossroads' yard, the
-- witch's mud bank), 14 studs of ground round them.
local function frameOf(e: any): ({ number }, { number })
	local box, camp = e.geo.box, e.placement.camp
	local lo, hi = { box.min[1], box.min[2] }, { box.max[1], box.max[2] }
	local function circle(x: number, y: number, r: number)
		for i, v in { x, y } do
			if v - r < lo[i] or v + r > hi[i] then
				lo[i], hi[i] = math.min(lo[i], v - r - 14), math.max(hi[i], v + r + 14)
			end
		end
	end
	if camp and not e.placement.piece then
		for _, q in camp.plaza do
			circle(q[1], q[2], q[3])
		end
		if camp.elite then
			circle(camp.elite.x, camp.elite.y, camp.elite.r)
		end
	end
	return lo, hi
end

-- The box a dump covers: the model's own (a set's piece: the piece's) and its camp's circles.
local function dumpBox(e: any): ({ number }, { number })
	local p = e.placement
	local lo, hi = frameOf(e)
	if p.piece then
		local pieces = assert(WorldModelsData.geo[p.model].pieces, "a set's pieces")
		lo, hi = pieces[p.piece].size.min, pieces[p.piece].size.max
	end
	-- the camp's circles too: a fighting ground before the model lies past its walls
	local camp = p.camp
	if camp then
		lo, hi = table.clone(lo), table.clone(hi)
		local circles = table.clone(camp.plaza)
		if camp.elite then
			table.insert(circles, { camp.elite.x, camp.elite.y, camp.elite.r })
		end
		for _, q in circles do
			for a = 1, 2 do
				lo[a] = math.min(lo[a], q[a] - q[3] - 6)
				hi[a] = math.max(hi[a], q[a] + q[3] + 6)
			end
		end
	end
	return lo, hi
end

-- 2026-12-24: the pieces dressing the place `e` (role "dressing"), in its frame, for tools/swiat/podglad_gracza.py
local function dressingOf(e: any): { any }
	local out = {}
	for _, d in if e.placement.piece then {} else WorldModels.dressing(e.placement.id) do
		local x, y = WorldModels.toLocal(e.place, d.place.x, d.place.z)
		table.insert(out, {
			model = d.placement.model,
			piece = d.geo.piece,
			origin = d.geo.origin,
			artYaw = d.geo.yaw or 0,
			x = x,
			y = y,
			z = bases[d.placement.id] - bases[e.placement.id],
			yaw = d.place.rot - e.place.rot,
		})
	end
	return out
end

if terrainDump then
	for _, e in entries do
		local p = e.placement
		if only and not string.find(p.id, only, 1, true) then
			continue
		end
		local lo, hi = dumpBox(e)
		if wide > 0 then
			lo, hi = { lo[1] - wide, lo[2] - wide }, { hi[1] + wide, hi[2] + wide }
		end
		local own = bases[p.id]
		local bx, by = math.floor(lo[1]) - 2, math.floor(lo[2]) - 2
		local rows, wet = {}, {}
		for y = by, math.ceil(hi[2]) + 2 do
			local row, pool = {}, {}
			for x = bx, math.ceil(hi[1]) + 2 do
				local wx, wz = WorldModels.point(e.place, x, y)
				local w = water(wx, wz)
				table.insert(row, math.floor((ground(wx, wz) - own) * 1000 + 0.5) / 1000)
				table.insert(pool, if w then math.floor((w - own) * 100 + 0.5) / 100 else -999)
			end
			table.insert(rows, row)
			table.insert(wet, pool)
		end
		fs.writeFile(
			`{terrainDump}/{p.id}.json`,
			serde.encode("json", {
				map = p.map,
				model = p.model,
				piece = e.geo.piece or "",
				origin = e.geo.origin or { 0, 0, 0 },
				yaw = e.geo.yaw or 0,
				scale = e.geo.scale or 1,
				base = own,
				camp = p.camp,
				dressing = dressingOf(e),
				x = bx,
				y = by,
				rows = rows,
				water = wet,
			})
		)
	end
	process.exit(0)
end

local function audit(list: { any })
	local entry = list[1]
	local place = entry.place
	local id = entry.placement.id
	local base = bases[id]
	local x1, z1, x2, z2 = math.huge, math.huge, -math.huge, -math.huge
	local function take(x: number, z: number, m: number)
		x1, z1, x2, z2 = math.min(x1, x - m), math.min(z1, z - m), math.max(x2, x + m), math.max(z2, z + m)
	end
	for _, e in list do
		take(e.place.x, e.place.z, MARGIN)
		for _, piece in WorldModels.footprint(e.geo, e.place) do
			for _, pt in piece.pts do
				take(pt[1], pt[2], MARGIN)
			end
		end
		local lo, hi = frameOf(e)
		for _, q in if e.placement.camp then { lo, hi, { lo[1], hi[2] }, { hi[1], lo[2] } } else {} do
			local x, z = WorldModels.point(e.place, q[1], q[2])
			take(x, z, 3)
		end
	end
	-- the nearest road (from the camp's door, else the model's middle)
	local from = { place.x, place.z }
	local camp = entry.placement.camp
	if camp then
		from = { WorldModels.point(place, camp.door[1], camp.door[2]) }
	end
	local best, road = math.huge, nil
	for _, p in roadPoints do
		local d = math.sqrt((p[1] - from[1]) ^ 2 + (p[2] - from[2]) ^ 2)
		if d < best then
			best, road = d, p
		end
	end
	assert(road, "no road")
	take(road[1], road[2], 12)
	x1, z1 = math.floor(x1) + shift[1], math.floor(z1) + shift[2]
	x2, z2 = math.ceil(x2) + shift[1], math.ceil(z2) + shift[2]
	local nx, nz = x2 - x1, z2 - z1
	print(string.format("== %s  base %.2f  window %dx%d  road %s at %.0f", id, base, nx, nz, roadNames[road[4]], best))

	-- the floors: cell -> list of node numbers
	local cells: { { number } } = table.create(nx * nz)
	local nodeY: { number }, nodeCell: { number } = {}, {}
	local swim: { boolean } = {}
	for i = 0, nx - 1 do
		for k = 0, nz - 1 do
			local x, z = x1 + i + 0.5, z1 + k + 0.5
			local own: { number } = {}
			local w = water(x, z)
			for _, y in floors(x, z) do
				local wet = w ~= nil and y < w - CLIMB_OUT
				table.insert(nodeY, if w and wet then w - CLIMB_OUT else y)
				table.insert(nodeCell, i * nz + k)
				swim[#nodeY] = wet
				table.insert(own, #nodeY)
			end
			cells[i * nz + k + 1] = own
		end
	end
	local n = #nodeY
	-- ladders: the floors beside a truss are joined
	local ladder: { [number]: { number } } = {}
	for _, e in list do
		for _, s in modelSolids[e.placement.id] or {} do
			if not s.climb then
				continue
			end
			local group: { number } = {}
			local lo, hi = s.c[2] - s.half[2] - 2, s.c[2] + s.half[2] + 2.5
			for i = math.floor(s.c[1] - x1) - 3, math.floor(s.c[1] - x1) + 3 do
				for k = math.floor(s.c[3] - z1) - 3, math.floor(s.c[3] - z1) + 3 do
					if i >= 0 and k >= 0 and i < nx and k < nz then
						for _, node in cells[i * nz + k + 1] do
							if nodeY[node] > lo and nodeY[node] < hi then
								table.insert(group, node)
							end
						end
					end
				end
			end
			for _, node in group do
				ladder[node] = group
			end
		end
	end
	local came: { [number]: number } = {}
	local function flood(start: { number }, up: number, back: boolean, fall: number): { boolean }
		local seen: { boolean } = table.create(n, false)
		local queue: { number } = {}
		for _, node in start do
			if not seen[node] then
				seen[node] = true
				table.insert(queue, node)
			end
		end
		local head = 1
		while head <= #queue do
			local node = queue[head]
			head += 1
			local cell, y = nodeCell[node], nodeY[node]
			local i, k = cell // nz, cell % nz
			for side = 1, 4 do
				local a = i + (if side == 1 then 1 elseif side == 2 then -1 else 0)
				local b = k + (if side == 3 then 1 elseif side == 4 then -1 else 0)
				if a < 0 or b < 0 or a >= nx or b >= nz then
					continue
				end
				for _, other in cells[a * nz + b + 1] do
					if seen[other] then
						continue
					end
					local rise = if back then y - nodeY[other] else nodeY[other] - y
					if rise < -HEAD then
						-- 2026-12-23: nobody falls through a deck onto the ground under it
						local low, high, ci, ck = nodeY[other], y, a, b
						if back then
							low, high, ci, ck = y, nodeY[other], i, k
						end
						local through = false
						local px, pz = x1 + ci + 0.5, z1 + ck + 0.5
						for _, q in near(px, pz) do
							local l2 = hit(q, px, pz, 0)
							through = through or (l2 ~= nil and l2 > low + 0.1 and l2 <= high + STEP)
						end
						if through then
							continue
						end
					end
					if rise <= up and rise >= -fall then
						seen[other] = true
						came[other] = node
						table.insert(queue, other)
					end
				end
			end
			-- 2026-12-23: over the edge of a ledge: no body stands within its radius of the wall under it, so the floor below
			-- is a cell further out: whoever steps off slides past the wall onto it, and a jump goes up the same way
			for side = 1, if up > STEP then 4 else 0 do
				local da = if side == 1 then 1 elseif side == 2 then -1 else 0
				local db = if side == 3 then 1 elseif side == 4 then -1 else 0
				local a, b = i + 2 * da, k + 2 * db
				if a < 0 or b < 0 or a >= nx or b >= nz then
					continue
				end
				for _, other in cells[a * nz + b + 1] do
					local rise = if back then y - nodeY[other] else nodeY[other] - y
					if seen[other] or rise > up or rise < -fall then
						continue
					end
					-- `lower` is the first floor under the ledge's height in its cell, free of walls up to there
					local high = math.max(y, nodeY[other])
					local lower, lx, lz = other, x1 + a + 0.5, z1 + b + 0.5
					if nodeY[other] > y then
						lower, lx, lz = node, x1 + i + 0.5, z1 + k + 0.5
					end
					local first = true
					for _, q in cells[nodeCell[lower] + 1] do
						first = first and not (nodeY[q] > nodeY[lower] and nodeY[q] <= high)
					end
					if
						first
						and not blocked(x1 + i + da + 0.5, z1 + k + db + 0.5, high, 0.3)
						and not blocked(lx, lz, high, RADIUS)
					then
						seen[other] = true
						came[other] = node
						table.insert(queue, other)
					end
				end
			end
			if ladder[node] then
				for _, other in ladder[node] do
					if not seen[other] then
						seen[other] = true
						came[other] = node
						table.insert(queue, other)
					end
				end
			end
		end
		return seen
	end
	local start: { number } = {}
	for _, p in roadPoints do
		local i, k = math.floor(p[1] - x1), math.floor(p[2] - z1)
		if p[4] == road[4] and i >= 0 and k >= 0 and i < nx and k < nz then
			local own: { number } = cells[i * nz + k + 1]
			local pick: number? = own[1]
			for _, node in own do
				if p[7] and math.abs(nodeY[node] - p[7]) < math.abs(nodeY[pick :: number] - p[7]) then
					pick = node
				end
			end
			if pick and (not p[7] or math.abs(nodeY[pick] - p[7]) < 3) then
				table.insert(start, pick)
			end
		end
	end
	local walk = flood(start, STEP, false, 4)
	came = {}
	local jump = flood(start, JUMP, false, math.huge)
	if trace then
		local near_, goal = math.huge, nil
		for node = 1, n do
			local x, z = x1 + nodeCell[node] // nz + 0.5, z1 + nodeCell[node] % nz + 0.5
			local bx, by = WorldModels.toLocal(place, x, z)
			local d = math.abs(bx - trace[1]) + math.abs(by - trace[2]) + math.abs(nodeY[node] - base - trace[3])
			if d < near_ and jump[node] then
				near_, goal = d, node
			end
		end
		local steps = 0
		while goal do
			local x, z = x1 + nodeCell[goal] // nz + 0.5, z1 + nodeCell[goal] % nz + 0.5
			local bx, by = WorldModels.toLocal(place, x, z)
			steps += 1
			if steps % 3 == 1 then
				print(string.format("  trace (%.0f, %.0f) h %.1f", bx, by, nodeY[goal] - base))
			end
			goal = came[goal]
		end
	end
	local home: { number } = {}
	for node = 1, n do
		if walk[node] then
			table.insert(home, node)
		end
	end
	local back = flood(home, JUMP, true, math.huge)

	if grid then
		local lo, hi = frameOf(entry)
		for pass = 1, 2 do
			print(if pass == 1 then "  the ground over the base" else "  the lowest floor walked to")
			for by = math.ceil(hi[2] / 3) * 3 + 6, lo[2] - 9, -3 do
				local row = { string.format("%5d |", by) }
				for bx = math.floor(lo[1] / 3) * 3 - 6, hi[1] + 6, 3 do
					local x, z = WorldModels.point(place, bx, by)
					local i, k = math.floor(x - x1), math.floor(z - z1)
					local text = "  ."
					if pass == 1 then
						text = string.format("%3d", math.floor(ground(x, z) - base + 0.5))
					elseif i >= 0 and k >= 0 and i < nx and k < nz then
						for _, node in cells[i * nz + k + 1] do
							if walk[node] or jump[node] then
								local h = math.floor(nodeY[node] - base + 0.5)
								text = string.format(if walk[node] then "%3d" else "%2dj", h)
								break
							end
						end
					end
					table.insert(row, text)
				end
				print(table.concat(row, ""))
			end
		end
	end

	for _, e in if dump then list else {} do
		local p = e.placement
		local lo, hi = dumpBox(e)
		lo, hi = { lo[1] - margin, lo[2] - margin }, { hi[1] + margin, hi[2] + margin }
		local own = bases[p.id]
		local bx, by = math.floor(lo[1]) - 2, math.floor(lo[2]) - 2
		local rows, walked, wet = {}, {}, {}
		for y = by, math.ceil(hi[2]) + 2 do
			local row, feet, pool = {}, {}, {}
			for x = bx, math.ceil(hi[1]) + 2 do
				local wx, wz = WorldModels.point(e.place, x, y)
				table.insert(row, math.floor((ground(wx, wz) - own) * 100 + 0.5) / 100)
				local here: { number } = {}
				local i, k = math.floor(wx - x1), math.floor(wz - z1)
				if i >= 0 and k >= 0 and i < nx and k < nz then
					for _, node in cells[i * nz + k + 1] do
						if jump[node] and not swim[node] then
							table.insert(here, math.floor((nodeY[node] - own) * 100 + 0.5) / 100)
						end
					end
				end
				table.insert(feet, here)
				local w = water(wx, wz)
				table.insert(pool, if w then math.floor((w - own) * 100 + 0.5) / 100 else -999)
			end
			table.insert(rows, row)
			table.insert(walked, feet)
			table.insert(wet, pool)
		end
		fs.writeFile(
			`{dump}/{p.id}.json`,
			serde.encode("json", {
				model = p.model,
				piece = e.geo.piece or "",
				origin = e.geo.origin or { 0, 0, 0 },
				yaw = e.geo.yaw or 0,
				scale = e.geo.scale or 1, -- of the art; every length here is in world studs
				camp = p.camp,
				dressing = dressingOf(e),
				x = bx,
				y = by,
				rows = rows,
				walked = walked,
				water = wet, -- -999: dry
			})
		)
	end

	-- clusters of the nodes `pick` chooses, joined by walking
	local function clusters(pick: (node: number) -> boolean): { { number } }
		local out: { { number } } = {}
		local seen: { [number]: boolean } = {}
		for node = 1, n do
			if seen[node] or not pick(node) then
				continue
			end
			local group = { node }
			seen[node] = true
			local head = 1
			while head <= #group do
				local cell, y = nodeCell[group[head]], nodeY[group[head]]
				head += 1
				for _, d in { nz, -nz, 1, -1 } do
					for _, other in cells[cell + d + 1] or {} do
						if not seen[other] and pick(other) and math.abs(nodeY[other] - y) <= STEP then
							seen[other] = true
							table.insert(group, other)
						end
					end
				end
			end
			table.insert(out, group)
		end
		table.sort(out, function(a, b)
			return #a > #b
		end)
		return out
	end
	local function describe(group: { number }): string
		local sx, sz, lo, hi = 0, 0, math.huge, -math.huge
		for _, node in group do
			sx += x1 + nodeCell[node] // nz + 0.5
			sz += z1 + nodeCell[node] % nz + 0.5
			lo, hi = math.min(lo, nodeY[node]), math.max(hi, nodeY[node])
		end
		local x, z = sx / #group, sz / #group
		local bx, by = WorldModels.toLocal(place, x, z)
		return string.format(
			"%4d sq  blender (%.0f, %.0f) h %.1f..%.1f  world (%.0f, %.0f)",
			#group,
			bx,
			by,
			lo - base,
			hi - base,
			x,
			z
		)
	end
	local function print_(label: string, groups: { { number } }, least: number, most: number)
		local shown = 0
		for _, g in groups do
			if #g >= least and (shown < most or deep) then
				shown += 1
				print(`  {label} {describe(g)}`)
			end
		end
	end
	local stuck = clusters(function(node)
		return jump[node] and not back[node]
	end)
	for _, group in stuck do
		local found: { string } = {}
		local measured: { { number } } = {}
		for _, node in group do
			local x, z = x1 + nodeCell[node] // nz + 0.5, z1 + nodeCell[node] % nz + 0.5
			local known = #found > 0
			for _, m in measured do
				known = known or math.abs(m[1] - x) + math.abs(m[2] - z) < 4
			end
			for _, radius in if known then {} else BODIES do
				if #found == 0 then
					found = hollows(x, z, radius)
				end
			end
			if not known then
				table.insert(measured, { x, z })
			end
		end
		print(`  STUCK  {describe(group)}{if #found == 0 then "  gets away" else ""}`)
		for _, line in found do
			print(`    {line}`)
		end
	end
	-- 2026-12-23: an enlarged model's steps: walked in the art's size, too high now (the floors either side of them)
	local scale = entry.geo.scale or 1
	local lo_, hi_ = entry.geo.box.min, entry.geo.box.max
	local tall: { [number]: number } = {}
	for node = 1, if scale > 1 then n else 0 do
		if not walk[node] then
			continue
		end
		local cell = nodeCell[node]
		local bx, by = WorldModels.toLocal(place, x1 + cell // nz + 0.5, z1 + cell % nz + 0.5)
		if bx < lo_[1] or bx > hi_[1] or by < lo_[2] or by > hi_[2] then
			continue
		end
		for side, d in { nz, -nz, 1, -1 } do
			if (side == 3 and cell % nz == nz - 1) or (side == 4 and cell % nz == 0) then
				continue
			end
			for _, other in cells[cell + d + 1] or {} do
				local rise = nodeY[other] - nodeY[node]
				if not walk[other] and jump[other] and rise > STEP and rise <= STEP * scale then
					tall[other] = math.max(tall[other] or 0, rise)
				end
			end
		end
	end
	for i, group in
		clusters(function(node)
			return tall[node] ~= nil
		end)
	do
		if i <= 12 or deep then
			local most = 0
			for _, node in group do
				most = math.max(most, tall[node])
			end
			print(string.format("  STEP   %.1f up, only by a jump since scale %.2f: %s", most, scale, describe(group)))
		end
	end
	print_(
		"JUMP  ",
		clusters(function(node)
			return jump[node] and not walk[node] and not swim[node]
		end),
		25,
		8
	)
	print_(
		"CLOSED",
		clusters(function(node)
			return not jump[node]
		end),
		20,
		10
	)

	-- the points
	local all: { Point } = {}
	for _, p in points do
		table.insert(all, p)
	end
	if camp then
		local function own(name: string, q: { number }, reach: number)
			local x, z = WorldModels.point(place, q[1], q[2])
			table.insert(all, { name = name, x = x, z = z, reach = reach })
		end
		own("camp gate", camp.gate, 1)
		own("camp door", camp.door, 1)
		for i, q in camp.plaza do
			own(`camp plaza {i}`, q, 1)
			for a = 0, 7 do
				local t = a * math.pi / 4
				own(`camp plaza {i} rim {a}`, { q[1] + math.cos(t) * q[3], q[2] + math.sin(t) * q[3] }, 1)
			end
		end
		local elite = camp.elite
		if elite then
			own("camp elite", { elite.x, elite.y }, 1)
			for a = 0, 7 do
				local t = a * math.pi / 4
				own(`camp elite rim {a}`, { elite.x + math.cos(t) * elite.r, elite.y + math.sin(t) * elite.r }, 1)
			end
		end
	end
	local fishing = entry.placement.fishing
	if fishing then
		for i, s in fishing.spots do
			local x, z = WorldModels.point(place, s[1], s[2])
			table.insert(all, { name = `fishing {i}`, x = x, z = z, reach = 1 })
		end
	end
	local checked = 0
	for _, p in all do
		local i, k = math.floor(p.x - x1), math.floor(p.z - z1)
		if i < 0 or k < 0 or i >= nx or k >= nz then
			continue
		end
		checked += 1
		local state = 0
		local r = math.ceil(p.reach)
		for a = math.max(0, i - r), math.min(nx - 1, i + r) do
			for b = math.max(0, k - r), math.min(nz - 1, k + r) do
				for _, node in cells[a * nz + b + 1] do
					state = math.max(state, if walk[node] then 2 elseif jump[node] then 1 else 0)
				end
			end
		end
		local g = ground(p.x, p.z)
		local inside: string? = nil
		for _, s in near(p.x, p.z) do
			local lo, hi = hit(s, p.x, p.z, 0.5)
			if lo and hi > g + STEP and lo < g + 4 then
				-- a deck over the ground is stood on, not stood in
				local deck = false
				for _, y in floors(p.x, p.z) do
					deck = deck or math.abs(y - hi) < 0.6
				end
				if not deck then
					inside = s.of
				end
			end
		end
		if state < 2 or inside then
			local bx, by = WorldModels.toLocal(place, p.x, p.z)
			print(
				string.format(
					"  POINT  %-34s %s%s  blender (%.1f, %.1f) ground %.1f",
					p.name,
					if state == 2 then "walked" elseif state == 1 then "only by a jump" else "NOT REACHED",
					if inside then `, INSIDE {inside}` else "",
					bx,
					by,
					g - base
				)
			)
		end
	end
	print(`  {checked} points checked`)

	-- the model against the ground and the Builds
	for _, e in list do
		local own = modelSolids[e.placement.id] or {}
		local b = bases[e.placement.id]
		local floats: { string }, buried: { string } = {}, {}
		for _, s in own do
			-- 5 x 5 points over the piece
			local over, under, count = math.huge, 0, 0
			local worst = 0
			local held = false
			for u = -2, 2 do
				for v = -2, 2 do
					local ax, az = if s.kind == "cyl" then 2 else 1, 3
					local px = s.c[1] + s.r[ax] * s.half[ax] * u * 0.45 + s.r[az] * s.half[az] * v * 0.45
					local pz = s.c[3] + s.r[6 + ax] * s.half[ax] * u * 0.45 + s.r[6 + az] * s.half[az] * v * 0.45
					local lo, hi = hit(s, px, pz, 0)
					if not lo then
						continue
					end
					local g = ground(px, pz)
					count += 1
					over = math.min(over, lo - g)
					if g > hi + 0.3 then
						under += 1
						worst = math.max(worst, g - hi)
					end
					for _, q in near(px, pz) do
						if q ~= s then
							local l2, h2 = hit(q, px, pz, 1)
							if l2 and h2 >= lo - 1 and l2 <= hi + 1 then
								held = true
							end
						end
					end
				end
			end
			local bx, by = WorldModels.toLocal(e.place, s.c[1], s.c[3])
			local where = string.format(
				"%s (%.0f, %.0f) %.1f x %.1f top %.1f",
				s.kind,
				bx,
				by,
				s.half[1] * 2,
				s.half[3] * 2,
				s.c[2] + (if s.kind == "cyl" then s.half[1] else s.half[2]) - b
			)
			if count > 0 and over > 1 and over < 100 and not held then
				table.insert(floats, string.format("%s: %.1f over the ground", where, over))
			end
			if count > 0 and under / count >= 0.3 and s.half[1] * s.half[3] >= 4 then
				table.insert(
					buried,
					string.format("%s: %d%% under the ground, up to %.1f", where, under / count * 100, worst)
				)
			end
		end
		for i, t in floats do
			if i <= 12 or deep then
				print(`  FLOATS {e.placement.id} {t}`)
			end
		end
		for i, t in buried do
			if i <= 12 or deep then
				print(`  BURIED {e.placement.id} {t}`)
			end
		end
		local hits: { [string]: number } = {}
		for _, p in buildPieces do
			if p.x < x1 or p.x > x2 or p.z < z1 or p.z > z2 then
				continue
			end
			for _, s in near(p.x, p.z) do
				if s.model and s.of == e.placement.id then
					local lo, hi = hit(s, p.x, p.z, 0)
					if lo and p.y > lo and p.y < hi then
						hits[p.of] = (hits[p.of] or 0) + 1
						break
					end
				end
			end
		end
		for name, count in hits do
			print(`  HIT    {e.placement.id}: {count} pieces of {name} inside its solids`)
		end
	end
end

-- The pieces of one set stand together: walked in one window.
local sets: { { any } } = {}
local bySet: { [string]: { any } } = {}
for _, entry in entries do
	local p = entry.placement
	local key = p.id
	if p.piece then
		key = string.gsub(p.id, `_{p.piece}$`, "")
	elseif string.sub(p.id, 1, 10) == "port_mists" then
		key = "port_mists"
	end
	if not bySet[key] then
		bySet[key] = {}
		table.insert(sets, bySet[key])
	end
	table.insert(bySet[key], entry)
end
for _, list in sets do
	if not only or tunnel or string.find(list[1].placement.id, only, 1, true) then
		audit(list)
	end
end

-- The roads: how wide they stay between solid things.
if not only and not tunnel then
	local last = ""
	for _, p in roadPoints do
		local wide, run = 0, 0
		for d = -p[3] - 1, p[3] + 1 do
			local x, z = p[1] - p[6] * d, p[2] + p[5] * d
			local free = false
			for _, y in floors(x, z) do
				free = free or math.abs(y - ground(x, z)) < 6
			end
			run = if free then run + 1 else 0
			wide = math.max(wide, run)
		end
		if wide < 4 then
			local key = `{p[4]} {p[1] // 12} {p[2] // 12}`
			if key ~= last then
				last = key
				print(string.format("ROAD %s: %d wide at world (%.0f, %.0f)", roadNames[p[4]], wide, p[1], p[2]))
			end
		end
	end
end
