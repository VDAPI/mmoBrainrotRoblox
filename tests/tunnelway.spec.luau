--!strict
-- Open world S5: the tunnel shortcuts (Logic/TunnelWay, Data/Terrain/Tunnels): the floor is walkable and enclosed,
-- the roof at least MIN_H over it, rock over the lining, the mouths meet the maps' ground, the groups stand on the
-- side of the way's switch, and nothing exists with the open world off.

local Areas = require("../src/shared/Data/Areas")
local Config = require("../src/shared/Config")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Shapes = require("../src/shared/Data/Terrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local Tunnels = require("../src/shared/Data/Terrain/Tunnels")
local TunnelWay = require("../src/shared/Logic/TunnelWay")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldRegions = require("../src/shared/Logic/WorldRegions")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local IDS = { "sciezka_przemytnikow", "stara_sztolnia" }
local MAX_SLOPE = 0.6 -- rise per stud along the floor (about 31°; a character climbs 89°, carts and eyes like less)
local SEAM = 3 -- studs between a mouth's floor and the map's ground in front of it

local heights: { [string]: (number, number) -> number }? = nil
local function heightOf(mapId: string): (number, number) -> number
	if not heights then
		local h: { [string]: (number, number) -> number } = {}
		h.meadows = function(x: number, z: number): number
			return MeadowsTerrain.height(x, z)
		end
		for _, id in { "duskwood", "ashen" } do
			local rt = RegionTerrain.new(Shapes.byMap[id], Areas.byMap[id], { open = true })
			h[id] = rt.height
		end
		heights = h
	end
	return (heights :: any)[mapId]
end

-- The highest ground of the tunnel's two maps over a world point.
local function groundOver(t: TunnelWay.Tunnel, x: number, z: number): number
	local best = -math.huge
	for _, m in { t.way.from, t.way.to } do
		local o = WorldLayout.offset(m, true) :: any
		best = math.max(best, heightOf(m)(x - o.x, z - o.z))
	end
	return best
end

local function half(mapId: string): number
	for _, sq in WorldRegions.squares(true) do
		if sq.id == mapId then
			return math.min(sq.hx, sq.hz)
		end
	end
	error(mapId)
end

local function tunnel(id: string): TunnelWay.Tunnel
	local t = TunnelWay.get(id)
	assert(t, id)
	return t
end

describe("TunnelWay: the shortcuts", function()
	it("both ways exist in Data/WorldWays and the layout with a tunnel shape and their levels", function()
		local levels = { sciezka_przemytnikow = 20, stara_sztolnia = 45 }
		for _, id in IDS do
			local found = nil
			for _, way in WorldWays do
				if way.id == id then
					found = way
				end
			end
			expect(found ~= nil).toBe(true)
			expect((found :: any).tunnel).toBe(true)
			expect((found :: any).minLevel).toBe(levels[id])
			expect(Tunnels[id] ~= nil).toBe(true)
			expect((Config.Tunnels :: any)[id] ~= nil).toBe(true)
		end
		expect(#TunnelWay.all(true)).toBe(2)
	end)

	it("nothing exists with the open world off", function()
		expect(#TunnelWay.all(false)).toBe(0)
		expect(#TunnelWay.traps(false)).toBe(0)
		for _, m in { "meadows", "duskwood", "ashen" } do
			expect(#TunnelWay.spawners(m, false)).toBe(0)
			expect(#TunnelWay.clearings(m, false)).toBe(0)
		end
		expect((TunnelWay.darkAt(690, -762, nil, false))).toBe(0)
	end)

	it("the roof stands at least MIN_H over the floor everywhere (passage, halls, niches)", function()
		for _, id in IDS do
			local t = tunnel(id)
			expect(t.h >= TunnelWay.MIN_H).toBe(true)
			for _, hall in t.halls do
				expect(hall.h >= TunnelWay.MIN_H).toBe(true)
			end
			for _, n in t.niches do
				expect(n.h >= TunnelWay.MIN_H).toBe(true)
			end
			for s = 0, t.length, 4 do
				local x, z = TunnelWay.pointAt(t, s)
				local floor, roof = TunnelWay.floorOf(t, x, z), TunnelWay.roofOf(t, x, z)
				expect(floor ~= nil and roof ~= nil).toBe(true)
				expect((roof :: number) - (floor :: number) >= TunnelWay.MIN_H).toBe(true)
			end
		end
	end)

	it("the floor is walkable: no step or slope a character or cart cannot take, along and across", function()
		for _, id in IDS do
			local t = tunnel(id)
			local last = TunnelWay.floorAt(t, 0)
			for s = 2, t.length, 2 do
				local y = TunnelWay.floorAt(t, s)
				expect(math.abs(y - last) / 2 <= MAX_SLOPE).toBe(true)
				last = y
				-- across the passage the floor is level, wall to wall
				local x, z, dx, dz = TunnelWay.pointAt(t, s)
				local here = TunnelWay.floorOf(t, x, z) :: number
				for _, off in { -t.w / 2 + 1, t.w / 2 - 1 } do
					local side = TunnelWay.floorOf(t, x - dz * off, z + dx * off)
					expect(side ~= nil).toBe(true)
					expect(math.abs((side :: number) - here) <= 1.5).toBe(true)
				end
			end
		end
	end)

	it("the passage is enclosed: lining over the roof and the maps' mountains over that between the mouths", function()
		for _, id in IDS do
			local t = tunnel(id)
			expect(TunnelWay.cover(t) >= TunnelWay.ROOF - 1e-6).toBe(true)
			local c = TunnelWay.carve(t)
			-- every air box sits inside its lining box (walls and roof)
			for i = 1, math.ceil(t.length / TunnelWay.STEP) do
				local shell, air = c.shell[i], c.air[i]
				expect(shell.sx - air.sx >= 2 * TunnelWay.SHELL).toBe(true)
				expect(shell.y - shell.sy / 2 <= air.y - air.sy / 2).toBe(true)
			end
			-- past the dark threshold the ground over the passage (with its lining) closes over the roof
			for s = TunnelWay.DARK_IN, t.length - TunnelWay.DARK_IN, 8 do
				local x, z = TunnelWay.pointAt(t, s)
				local roof = TunnelWay.floorAt(t, s) + t.h
				expect(groundOver(t, x, z) >= roof + TunnelWay.ROOF).toBe(true)
			end
		end
	end)

	it("the mouths meet the maps' ground in front of them (seams) and lie on their maps' land", function()
		for _, id in IDS do
			local t = tunnel(id)
			for _, edge in { { 0, t.way.from, -1 }, { t.length, t.way.to, 1 } } do
				local s, mapId, sign = edge[1] :: number, edge[2] :: string, edge[3] :: number
				local o = WorldLayout.offset(mapId, true) :: any
				local x, z = TunnelWay.pointAt(t, s)
				expect(math.abs(x - o.x) < half(mapId) and math.abs(z - o.z) < half(mapId)).toBe(true)
				local floor = TunnelWay.floorAt(t, s)
				for d = 4, 8, 4 do
					local ox, oz = TerrainLayers.pointAt(t.line, t.s0 + s + sign * d)
					local ground = heightOf(mapId)(ox - o.x, oz - o.z)
					expect(math.abs(ground - floor) <= SEAM).toBe(true)
				end
			end
		end
	end)

	it("the ways start and end on their maps' land", function()
		for _, id in IDS do
			local t = tunnel(id)
			local pts = t.way.pts
			for _, e in { { pts[1], t.way.from }, { pts[#pts], t.way.to } } do
				local p, mapId = e[1] :: { number }, e[2] :: string
				local o = WorldLayout.offset(mapId, true) :: any
				expect(math.abs(p[1] - o.x) < half(mapId) - 32 and math.abs(p[2] - o.z) < half(mapId) - 32).toBe(true)
			end
		end
	end)

	it("a player inside stands on the tunnel's floor, not under the mountain (MapTerrain.tunnelFloor)", function()
		for _, id in IDS do
			local t = tunnel(id)
			local deep = 0
			for s = 4, t.length - 4, 8 do
				local x, z = TunnelWay.pointAt(t, s)
				for _, m in { t.way.from, t.way.to } do
					local o = WorldLayout.offset(m, true) :: any
					local floor, roof = MapTerrain.tunnelFloor(m, x - o.x, z - o.z)
					expect(math.abs((floor or math.huge) - (TunnelWay.floorOf(t, x, z) :: number)) < 0.01).toBe(true)
					expect((roof or 0) >= TunnelWay.MIN_H).toBe(true)
				end
				if groundOver(t, x, z) - 45 > TunnelWay.floorAt(t, s) + 3 then
					deep += 1 -- where the fall rescue (CharacterService, 45 studs) took a walker for a fallen one
				end
			end
			expect(deep > 0).toBe(true)
		end
		expect((MapTerrain.tunnelFloor("meadows", 0, 0))).toBeNil()
	end)

	it("each group stands on the map on its side of the way's switch, on the floor, with Config numbers", function()
		for _, id in IDS do
			local t = tunnel(id)
			local geo = WorldRegions.way(id, true)
			assert(geo, id)
			local elites = 0
			for _, g in t.shape.groups do
				local along = t.s0 + g.s
				local side = if along < geo.switch then t.way.from else t.way.to
				expect(g.map).toBe(side)
				if g.elite then
					elites += 1
				end
			end
			expect(elites >= 1).toBe(true)
			local cfg = (Config.Tunnels :: any)[id]
			local count = 0
			for _, m in { t.way.from, t.way.to } do
				local o = WorldLayout.offset(m, true) :: any
				for _, sp in TunnelWay.spawners(m, true) do
					if sp.tunnel ~= id then
						continue
					end
					count += 1
					expect(sp.under).toBe(true)
					expect(sp.post).toBe(true)
					local wx, wz = sp.position.x + o.x, sp.position.z + o.z
					local floor = TunnelWay.floorOf(t, wx, wz)
					expect(floor ~= nil).toBe(true)
					expect(math.abs(sp.position.y - ((floor :: number) + 1)) <= 1.5).toBe(true)
					local lv = if sp.variant == "elite" then cfg.eliteLevel else cfg.level
					expect(sp.level.min).toBe(lv[1])
					expect(sp.level.max).toBe(lv[2])
				end
			end
			expect(count).toBe(#t.shape.groups)
		end
	end)

	it("the traps lie on the floor under the roof, with Config damage", function()
		local traps = TunnelWay.traps(true)
		expect(#traps >= 6).toBe(true)
		for _, trap in traps do
			local t = tunnel(trap.way)
			local floor = TunnelWay.floorOf(t, trap.x, trap.z)
			expect(floor ~= nil).toBe(true)
			expect(trap.roof - trap.y >= TunnelWay.MIN_H).toBe(true)
			expect(trap.damage > 0 and trap.damage < 0.5).toBe(true)
			expect(TunnelWay.inTrap(trap, trap.x, trap.y + 3, trap.z)).toBe(true)
			expect(TunnelWay.inTrap(trap, trap.x + trap.r + 1, trap.y + 3, trap.z)).toBe(false)
		end
	end)

	it("the dark: whole deep inside with the cave look, none outside the rock or over the roof", function()
		for _, id in IDS do
			local t = tunnel(id)
			local x, z = TunnelWay.pointAt(t, t.length / 2)
			local y = TunnelWay.floorAt(t, t.length / 2)
			local w, look, way = TunnelWay.darkAt(x, z, y + 3, true)
			expect(w).toBe(1)
			expect(look).toBe(t.shape.look)
			expect(way).toBe(id)
			expect((TunnelWay.darkAt(x, z, y + t.h + 40, true))).toBe(0)
			local ox, oz = TerrainLayers.pointAt(t.line, 0)
			expect((TunnelWay.darkAt(ox, oz, nil, true))).toBe(0)
		end
	end)

	it("the dressing: lanterns light the passage and the den or the mine has its pieces", function()
		for _, id in IDS do
			local t = tunnel(id)
			local lights, kinds = 0, {}
			for _, p in TunnelWay.props(t) do
				kinds[p.kind] = true
				if p.light then
					lights += 1
				end
			end
			expect(lights >= math.floor(t.length / t.shape.lanternStep)).toBe(true)
			expect(next(kinds) ~= nil).toBe(true)
		end
		expect(tunnel("sciezka_przemytnikow").dock ~= nil).toBe(true)
	end)

	it(
		"a hall's own dressing stands inside it, off the walked line, and only the dock's own things in the pool",
		function()
			local WET = { jetty = true, jettyPile = true, barrier = true, boat = true, boatSide = true }
			for _, id in IDS do
				local t = tunnel(id)
				for _, hall in t.halls do
					local out: { TunnelWay.Prop } = {}
					TunnelWay.hallProps(out, t, hall)
					expect(#out > 10).toBe(true)
					for _, p in out do
						local r = math.sqrt((p.x - hall.x) ^ 2 + (p.z - hall.z) ^ 2)
						expect({ p.kind, r < hall.r + 1, p.y < hall.y + hall.h }).toEqual({ p.kind, true, true })
						if not p.collide or p.y - p.sy / 2 > hall.y + 8 then
							continue
						end
						local d = TunnelWay.project(t, p.x, p.z)
						expect({ p.kind, d >= 4 }).toEqual({ p.kind, true })
						local dock = t.dock
						if dock and not WET[p.kind] then
							local e = math.sqrt((p.x - dock.x) ^ 2 + (p.z - dock.z) ^ 2)
							expect({ p.kind, e >= dock.r }).toEqual({ p.kind, true })
						end
					end
				end
			end
		end
	)

	it(
		"a hall whose model is in the place keeps no generated dressing, rails or crystals, and gets its pits",
		function()
			local t = table.clone(tunnel("stara_sztolnia"))
			local hall = table.clone(t.halls[1])
			hall.model = "world_test_hall_01"
			hall.shafts = { { x = hall.x - 15, z = hall.z, hx = 4, hz = 8, depth = 20 } }
			t.halls = { hall }
			local function present(model: string): boolean
				return model == "world_test_hall_01"
			end
			local function none(): boolean
				return false
			end
			local function within(p: { x: number, z: number }): boolean
				return (p.x - hall.x) ^ 2 + (p.z - hall.z) ^ 2 < (hall.r - 2) ^ 2
			end
			local plain, bare = 0, 0
			for _, p in TunnelWay.props(t, none) do
				plain += if within(p) then 1 else 0
			end
			for _, p in TunnelWay.props(t, present) do
				bare += if within(p) then 1 else 0
			end
			expect(plain > 20).toBe(true)
			expect(bare).toBe(0)
			-- the pit: cut only with the model, 20 deep, lined with rock under and round it, never through the roof
			expect(TunnelWay.shaftDepth(t, hall.x - 15, hall.z, present)).toBe(20)
			expect(TunnelWay.shaftDepth(t, hall.x - 15, hall.z, none)).toBe(0)
			expect(TunnelWay.shaftDepth(t, hall.x, hall.z, present)).toBe(0)
			local whole, cut = TunnelWay.carve(t, none), TunnelWay.carve(t, present)
			expect(#cut.air).toBe(#whole.air + 1)
			expect(#cut.shell).toBe(#whole.shell + 1)
			local air, shell = cut.air[#cut.air - #t.niches], cut.shell[#cut.shell - #t.niches]
			expect(air.sx).toBe(8)
			expect(air.y + air.sy / 2 <= hall.y + 4).toBe(true)
			expect(shell.sx - air.sx >= 2 * TunnelWay.SHELL).toBe(true)
			expect(shell.y - shell.sy / 2 <= hall.y - 20 - TunnelWay.BELOW).toBe(true)
		end
	)

	it("an invisible wall closes the pool where it runs in under the hall's wall", function()
		local t = tunnel("sciezka_przemytnikow")
		local dock = assert(t.dock, "the hidden dock")
		local hall = t.halls[1]
		local walls: { TunnelWay.Prop } = {}
		for _, p in TunnelWay.props(t) do
			if p.hidden then
				expect(p.collide and p.kind == "barrier").toBe(true)
				table.insert(walls, p)
			end
		end
		for k = 0, 719 do
			local a = k * math.pi / 360
			local x, z = hall.x + math.cos(a) * (hall.r - 0.5), hall.z + math.sin(a) * (hall.r - 0.5)
			if (x - dock.x) ^ 2 + (z - dock.z) ^ 2 < dock.r ^ 2 then
				local best = math.huge
				for _, p in walls do
					best = math.min(best, math.sqrt((p.x - x) ^ 2 + (p.z - z) ^ 2) - p.sz / 2)
				end
				expect(best <= 0.1).toBe(true)
			end
		end
	end)

	it("the mouths keep a clearing on their maps (no trees or rocks in the way)", function()
		for _, id in IDS do
			local t = tunnel(id)
			for _, edge in { { 0, t.way.from }, { t.length, t.way.to } } do
				local x, z = TunnelWay.pointAt(t, edge[1] :: number)
				local o = WorldLayout.offset(edge[2] :: string, true) :: any
				local hit = false
				for _, c in TunnelWay.clearings(edge[2] :: string, true) do
					if (c[1] - (x - o.x)) ^ 2 + (c[2] - (z - o.z)) ^ 2 <= c[3] * c[3] then
						hit = true
					end
				end
				expect(hit).toBe(true)
			end
		end
	end)
end)

describe("Open world S5: Go-to and the tunnels (Logic/MapRoute)", function()
	local MapRoute = require("../src/shared/Logic/MapRoute")
	local Maps = require("../src/shared/Data/Maps")

	it("a tunnel is a shortcut: walked at its plain length it beats the main roads, weighed it does not", function()
		for _, id in IDS do
			local way = assert(WorldRegions.way(id, true))
			local data: any = nil
			for _, w in WorldWays do
				if w.id == id then
					data = w
				end
			end
			expect({ id, data.shortcut == true }).toEqual({ id, true })
			local oa, ob = assert(Maps.origin(way.from, true)), assert(Maps.origin(way.to, true))
			local a, b = way.pts[1], way.pts[#way.pts]
			local from = { map = way.from, x = a[1] - oa.x, z = a[2] - oa.z }
			local to = { map = way.to, x = b[1] - ob.x, z = b[2] - ob.z }
			local keep = MapRoute.SHORTCUT_COST
			MapRoute.SHORTCUT_COST = 1
			local ok, route = pcall(MapRoute.route, from, to, nil, true)
			MapRoute.SHORTCUT_COST = keep
			assert(ok, route)
			local used = false
			for _, point in assert(route, "route missing") do
				if point.exit and point.exit.id == id then
					used = true
				end
			end
			expect({ id, used }).toEqual({ id, true })
		end
		-- with the risk counted (the default) the guide keeps to the main roads from spawn to spawn
		expect(MapRoute.path("meadows", "ashen", nil, true)).toEqual({ "meadows", "city", "duskwood", "ashen" })
	end)
end)
