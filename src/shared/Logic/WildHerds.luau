--!strict
-- The wilds' herds (Data/Wilds, owner 2026-12-25). Two halves:
--   * `plan`: offline (tools/wilds_gen.luau, tests/wilds.spec): the free land of every ground, a flood over walkable
--     cells from the roads (nothing on a hilltop nobody reaches), and one looped route per cell (Logic/FrostPacks.route:
--     its rules of walkable legs). Slow, never called by the game;
--   * `spawners`: the game's half: Data/WildRoutes' routes as Data/Spawns records. No terrain is read here, so neither
--     the server's start nor a client's entry pays for it. MonsterService walks them as it walks the Frost Peaks' herds.

local AreaSpawns = require("./AreaSpawns")
local AreaTypes = require("../Data/Areas/Types")
local Areas = require("../Data/Areas")
local FrostPacks = require("./FrostPacks")
local Rng = require("./Rng")
local SpawnTypes = require("../Data/Spawns/Types")
local WildRoutes = require("../Data/WildRoutes")
local Wilds = require("../Data/Wilds")

local WildHerds = {}

export type Herd = { id: string, y: number, points: { { number } } } -- map-relative

WildHerds.GRID = 12 -- studs between the flood's cells
WildHerds.RIM = -24 -- as deep inside the land's free edge (Logic/MapRim, negative inside) a herd stays at least

-- The free ground of one ground's rectangle, map-relative.
local function groundOf(g: Wilds.Ground): (any, { number }, (number, number) -> boolean, { { number } })
	-- (required here: the game never plans)
	local FieldWatch = require("./FieldWatch")
	local LandTerrain = require("./LandTerrain")
	local Farmland = require("./Farmland")
	local Lands = require("../Data/Lands")
	local Maps = require("../Data/Maps")
	local MapTerrain = require("./MapTerrain")
	local Npcs = require("../Data/Npcs")
	local Outposts = require("../Data/Outposts")
	local RegionTerrain = require("./RegionTerrain")
	local WorldModels = require("./WorldModels")

	local origin = assert(Maps.origin(g.map), g.map)
	local def: AreaTypes.MapAreas
	local dx, dz = 0, 0
	local sample: (number, number) -> (number, any)
	local keep = Wilds.keep
	local avoid: { AreaTypes.Circle } = {}
	if g.land then
		local land = assert(Lands.get(g.land), g.land)
		dx, dz = land.x - origin.x, land.z - origin.z
		def = LandTerrain.data(g.land).areas
		sample = (LandTerrain.get(g.land) :: any).T.sample
	else
		def = assert(Areas.byMap[g.map], g.map)
		sample = (RegionTerrain.get(g.map) :: any).sample
	end
	for _, c in def.avoid do
		table.insert(avoid, { x = c.x + dx, z = c.z + dz, r = c.r })
	end
	if g.land then
		local sites: { [string]: AreaTypes.Site } = def.sites or {}
		for name, site in sites do
			local lived = table.find(Wilds.villages :: any, name) ~= nil
			table.insert(avoid, { x = site.x + dx, z = site.z + dz, r = if lived then keep.village else keep.site })
		end
		-- the fields' own hamlets and farmsteads (Data/Farmland)
		for _, site in Farmland.sites(g.land) do
			table.insert(avoid, { x = site.x + dx, z = site.z + dz, r = keep.farm })
		end
	end
	for _, npc in Npcs.list do
		if npc.map == g.map and npc.position then
			table.insert(avoid, { x = npc.position.x, z = npc.position.z, r = keep.npc })
		end
	end
	for _, o in Outposts.list do
		if o.map == g.map then
			table.insert(avoid, { x = o.land.x, z = o.land.z, r = keep.npc })
		end
	end
	for _, c in WorldModels.clearings(g.map) do
		table.insert(avoid, { x = c[1], z = c[2], r = c[3] + 10 })
	end
	for _, entry in WorldModels.active() do
		local p = entry.placement
		if p.land == g.land and p.map == g.map and p.clear then
			table.insert(avoid, { x = entry.place.x - origin.x, z = entry.place.z - origin.z, r = p.clear + 20 })
		end
	end

	local function shifted(points: { number }): { number }
		local out = {}
		for i, v in points do
			out[i] = v + (if i % 2 == 1 then dx else dz)
		end
		return out
	end
	local roads, streams, lakes = {}, {}, {}
	for _, r in def.roads do
		local copy: any = table.clone(r)
		copy.points = shifted(r.points)
		table.insert(roads, copy)
	end
	local brooks: { AreaTypes.Stream } = def.streams or {}
	for _, s in brooks do
		local copy: any = table.clone(s)
		copy.points = shifted(s.points)
		table.insert(streams, copy)
	end
	for _, l in def.lakes do
		table.insert(lakes, { x = l.x + dx, z = l.z + dz, r = l.r })
	end
	local world: any = {
		map = g.map,
		roads = roads,
		lakes = lakes,
		streams = streams,
		avoid = avoid,
		caves = def.caves,
		-- the arrival points of its hunting grounds
		areas = (if g.land then Areas.lands[g.land] else def).areas,
		sites = {},
	}
	local rules = FrostPacks.ground(world)
	local grounds: { { number } } = {}
	local own = Areas.byMap[g.map]
	if own then
		for _, area in own.areas do
			table.insert(grounds, area.rect)
		end
	end
	local function free(x: number, z: number): boolean
		for _, r in grounds do
			if
				x > r[1] - keep.ground
				and x < r[3] + keep.ground
				and z > r[2] - keep.ground
				and z < r[4] + keep.ground
			then
				return false
			end
		end
		local wx, wz = origin.x + x, origin.z + z
		if math.max(math.abs(wx), math.abs(wz)) < 600 + keep.city - 80 then
			return false -- the city's own square and the meadow under its walls
		end
		if FieldWatch.beltDistance(wx, wz, keep.field + 1) <= keep.field then
			return false
		end
		local _, info = sample(x - dx, z - dz)
		return (info.rim or -math.huge) < WildHerds.RIM
	end
	local rect = { g.rect[1] + dx, g.rect[2] + dz, g.rect[3] + dx, g.rect[4] + dz }

	-- the flood: cells of the whole land joined to a road over ground a body can walk
	local half: { number }
	if g.land then
		local land = assert(Lands.get(g.land), g.land)
		half = { land.hx, land.hz }
	else
		local size = (assert(Maps.get(g.map), g.map) :: any).size
		half = { size.x / 2, size.z / 2 }
	end
	local whole = { dx - half[1], dz - half[2], dx + half[1], dz + half[2] }
	local step = WildHerds.GRID
	local nx, nz = math.floor((whole[3] - whole[1]) / step), math.floor((whole[4] - whole[2]) / step)
	local seen: { [number]: boolean } = {}
	local queue: { { number } } = {}
	local function push(i: number, k: number, road: boolean)
		local key = i * 4096 + k
		if i < 0 or k < 0 or i > nx or k > nz or seen[key] then
			return
		end
		local x, z = whole[1] + i * step, whole[2] + k * step
		if road and not AreaSpawns.nearRoad(roads, x, z, 4) then
			return
		end
		if not MapTerrain.walkable(g.map, x, z, 3) then
			return
		end
		seen[key] = true
		table.insert(queue, { i, k })
	end
	for i = 0, nx do
		for k = 0, nz do
			push(i, k, true)
		end
	end
	local at = 1
	while at <= #queue do
		local i, k = queue[at][1], queue[at][2]
		at += 1
		push(i + 1, k, false)
		push(i - 1, k, false)
		push(i, k + 1, false)
		push(i, k - 1, false)
	end
	local function reached(x: number, z: number): boolean
		local i, k = math.floor((x - whole[1]) / step + 0.5), math.floor((z - whole[2]) / step + 0.5)
		return seen[i * 4096 + k] == true
	end

	local cells: { { number } } = {}
	-- (asked at the whole stud a route keeps)
	local function rest(px: number, pz: number): boolean
		local x, z = math.floor(px + 0.5), math.floor(pz + 0.5)
		return free(x, z) and reached(x, z) and rules.rest(x, z)
	end
	for i = 0, nx, 2 do
		for k = 0, nz, 2 do
			local x, z = whole[1] + i * step, whole[2] + k * step
			if x >= rect[1] and x <= rect[3] and z >= rect[2] and z <= rect[4] and rest(x, z) then
				table.insert(cells, { x, z })
			end
		end
	end
	return {
		rest = rest,
		pass = function(x: number, z: number): boolean
			return free(x, z) and rules.pass(x, z)
		end,
		height = rules.height,
	},
		rect,
		rest,
		cells
end
WildHerds.groundOf = groundOf

-- Plans every herd of a ground (offline).
function WildHerds.plan(g: Wilds.Ground): ({ Herd }, number)
	local ground, rect, _, cells = groundOf(g)
	local studs = (WildHerds.GRID * 2) ^ 2 * #cells
	local want = math.floor(studs / (g.cell * g.cell) + 0.5)
	local homes: { { number } } = {}
	local out: { Herd } = {}
	-- `reach` / 2 is the homes' distance in FrostPacks.route: ask for the cell's
	local def: any = { kinds = g.kinds, size = Wilds.size, reach = Wilds.reach, points = Wilds.points }
	local gap = g.cell * 0.7
	local spaced = table.clone(ground)
	local home = true
	spaced.rest = function(x: number, z: number): boolean
		if home then
			for _, h in homes do
				if (x - h[1]) ^ 2 + (z - h[2]) ^ 2 < gap * gap then
					return false
				end
			end
			if not ground.rest(x, z) then
				return false
			end
			home = false
			return true
		end
		return ground.rest(x, z)
	end
	for n = 1, want do
		home = true
		-- (one home a call: the later picks of FrostPacks.route see `rest` for their rest points only)
		local route = FrostPacks.route(`wild_{g.id}_{n}`, rect, def, spaced, homes)
		if not route then
			break
		end
		table.insert(homes, route.home)
		local first = route.points[1]
		table.insert(out, {
			id = `wild_{g.id}_{n}`,
			y = math.floor(ground.height(first[1], first[2]) + 0.5),
			points = route.points,
		})
	end
	return out, want
end

-- Whether a planned route enters a hunting ground on a land (Data/Lands): the ground's own monsters live there. A plan
-- older than the ground still crosses it until tools/wilds_gen.luau runs again.
local function inLandGround(mapId: string, points: { { number } }): boolean
	for _, area in Areas.byMap[mapId].areas do
		if area.land then
			local r = area.rect
			for _, p in points do
				if p[1] >= r[1] and p[1] <= r[3] and p[2] >= r[2] and p[2] <= r[4] then
					return true
				end
			end
		end
	end
	return false
end

-- The Data/Spawns records of a map's herds.
function WildHerds.spawners(mapId: string): { SpawnTypes.Spawner }
	local out: { SpawnTypes.Spawner } = {}
	for _, g in Wilds.grounds do
		if g.map ~= mapId then
			continue
		end
		local herds: { Herd } = WildRoutes[g.id] or {}
		for n, herd in herds do
			if inLandGround(mapId, herd.points) then
				continue
			end
			local kind = g.kinds[(n - 1) % #g.kinds + 1]
			local count = Rng.new(Rng.seedOf(herd.id)):int(Wilds.size[1], Wilds.size[2])
			table.insert(out, {
				id = herd.id,
				monster = kind,
				members = table.create(count, kind),
				variant = "normal",
				level = AreaSpawns.levelRange(g.lv, { kind }),
				position = { x = herd.points[1][1], y = herd.y, z = herd.points[1][2] },
				radius = math.ceil(Wilds.spacing * 1.5),
				count = count,
				respawn = { min = Wilds.respawn[1], max = Wilds.respawn[2] },
				herdRoute = herd.points,
				herd = {
					kinds = { kind },
					size = Wilds.size :: any,
					speed = Wilds.speed,
					pause = Wilds.pause :: any,
					spacing = Wilds.spacing,
				},
			})
		end
	end
	return out
end

return WildHerds
