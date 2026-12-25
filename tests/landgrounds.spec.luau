--!strict
-- Hunting grounds on the lands round the city (Data/Lands/<land>.areas, 2026-12-25): Data/Areas gives them to their map in
-- its coordinates, and everything that reads a map's grounds works with them:
--   * the conversion: ids once, world places right, the square's own record untouched, roads and waters of the land,
--   * the groups: inside the rectangle, on walkable dry ground of the land, off roads, water, the kept-off places,
--   * the monster budget, the places a group comes back to, packs, the arrival points,
--   * the consumers: area under a point, banners' record, Go-to's search and route, contracts, quests' zone and trigger,
--     Auto Hunt, the Map Stone, the party finder, low cover, events, the day's prey, travel advice.

local AreaAdvice = require("../src/shared/Logic/AreaAdvice")
local AreaArrival = require("../src/shared/Logic/AreaArrival")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local AutoGrind = require("../src/shared/Logic/AutoGrind")
local Combat = require("../src/shared/Data/Combat")
local Config = require("../src/shared/Config")
local FieldWatch = require("../src/shared/Logic/FieldWatch")
local GroundSpawns = require("../src/shared/Logic/GroundSpawns")
local LandDefs = require("../src/shared/Data/LandDefs")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local LowCover = require("../src/shared/Logic/LowCover")
local MapRoute = require("../src/shared/Logic/MapRoute")
local MapSearch = require("../src/shared/Logic/MapSearch")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Maps = require("../src/shared/Data/Maps")
local MonsterBudget = require("../src/shared/Logic/MonsterBudget")
local PartyFinder = require("../src/shared/Logic/PartyFinder")
local Prey = require("../src/shared/Logic/Prey")
local QuestSpawns = require("../src/shared/Logic/QuestSpawns")
local QuestZone = require("../src/shared/Logic/QuestZone")
local Rng = require("../src/shared/Logic/Rng")
local SpawnPlaces = require("../src/shared/Logic/SpawnPlaces")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local StonePlaces = require("../src/shared/Logic/StonePlaces")
local T = require("./Test")
local WorldEvents = require("../src/shared/Logic/WorldEvents")
local WorldMapView = require("../src/shared/Logic/WorldMapView")
local WorldRegions = require("../src/shared/Logic/WorldRegions")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local describe, it, expect = T.describe, T.it, T.expect

type Ground = { area: Areas.Area, raw: Areas.Area, land: Lands.Land, map: Maps.MapDef }

-- Every ground on a land: as its map knows it, as its land's file writes it.
local GROUNDS: { Ground } = {}
for _, land in Lands.list do
	for i, raw in LandDefs[land.id].areas.areas do
		local area = Areas.lands[land.id].areas[i]
		table.insert(GROUNDS, { area = area, raw = raw, land = land, map = assert(Maps.get(land.map)) })
	end
end

local function toLand(g: Ground, x: number, z: number): (number, number)
	return x + g.map.offset.x - g.land.x, z + g.map.offset.z - g.land.z
end

local function inRect(r: { number }, x: number, z: number): boolean
	return x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4]
end

describe("grounds on the lands: one conversion (Data/Areas)", function()
	it("every land has its data file, and only lands have one", function()
		local n = 0
		for id in LandDefs do
			n += 1
			expect({ id, Lands.get(id) ~= nil }).toEqual({ id, true })
		end
		expect(n).toBe(#Lands.list)
	end)

	it("a map's own square stays as its file writes it; the lands' grounds follow it, each id once", function()
		for mapId, square in Areas.square do
			local whole = Areas.byMap[mapId]
			for i, area in square.areas do
				expect(whole.areas[i] == area).toBe(true)
				expect({ area.id, area.land }).toEqual({ area.id, nil })
			end
			expect(whole.roads == square.roads and whole.lakes == square.lakes and whole.avoid == square.avoid).toBe(
				true
			)
			local seen: { [string]: boolean } = {}
			for _, area in whole.areas do
				expect({ area.id, seen[area.id] }).toEqual({ area.id, nil })
				seen[area.id] = true
			end
		end
	end)

	it("a ground's rectangle, arrival and landmark stand at the same world place in both records", function()
		for _, g in GROUNDS do
			local a, r = g.area, g.raw
			expect({ a.id, a.land }).toEqual({ r.id, g.land.id })
			for k = 1, 4 do
				local world = if k % 2 == 1 then g.map.offset.x + a.rect[k] else g.map.offset.z + a.rect[k]
				expect(world).toBe((if k % 2 == 1 then g.land.x else g.land.z) + r.rect[k])
			end
			for _, key in { "arrive", "landmark", "foe" } do
				local p, q = (a :: any)[key], (r :: any)[key]
				expect({ a.id, key, p ~= nil }).toEqual({ a.id, key, q ~= nil })
				if p and q then
					local lx, lz = toLand(g, p.x, p.z)
					expect({ lx, lz }).toEqual({ q.x, q.z })
				end
			end
			-- on its land, and nothing of another map under it
			expect({ a.id, math.abs(r.rect[1]) <= g.land.hx and math.abs(r.rect[3]) <= g.land.hx }).toEqual({
				a.id,
				true,
			})
			expect({ a.id, math.abs(r.rect[2]) <= g.land.hz and math.abs(r.rect[4]) <= g.land.hz }).toEqual({
				a.id,
				true,
			})
			local found, map = Areas.areaById(a.id)
			expect({ found == a, map }).toEqual({ true, g.land.map })
			local x, z = AreaAdvice.centre(a)
			expect((Areas.areaAt(g.land.map, x, z) :: any).id).toBe(a.id)
			expect(WorldRegions.mapAt(g.map.offset.x + x, g.map.offset.z + z, "city")).toBe(g.land.map)
			expect(WorldRegions.savedOnMap(g.land.map, g.map.offset.x + x, g.map.offset.z + z)).toBe(true)
		end
	end)

	it("the record round a point is its land's: roads and waters where the land has them", function()
		for _, land in Lands.list do
			local map = assert(Maps.get(land.map))
			local def = Areas.byMap[land.map]
			local dx, dz = land.x - map.offset.x, land.z - map.offset.z
			expect(Areas.groundAt(def, dx, dz) == Areas.lands[land.id]).toBe(true)
			expect(Areas.groundAt(def, 0, 0) == def).toBe(true)
			for i, road in LandDefs[land.id].areas.roads do
				local moved = Areas.lands[land.id].roads[i]
				expect({ moved.points[1] - dx, moved.points[2] - dz, moved.width }).toEqual({
					road.points[1],
					road.points[2],
					road.width,
				})
				local k = (#road.points // 4) * 2 + 1
				local x, z = road.points[k], road.points[k + 1]
				if math.abs(x) <= land.hx and math.abs(z) <= land.hz then
					-- nobody spawns or patrols from the road's middle
					expect({ land.id, i, AreaSpawns.placeOk(def, x + dx, z + dz) }).toEqual({ land.id, i, false })
				end
			end
		end
	end)
end)

describe("grounds on the lands: their groups", function()
	local plans = {}
	for _, g in GROUNDS do
		plans[g.land.map] = plans[g.land.map] or SpawnerPlan.map(g.land.map, Spawns.byMap[g.land.map])
	end

	it("every ground has its groups, all on walkable dry ground of the land, off roads and kept-off places", function()
		for _, g in GROUNDS do
			local own = LandDefs[g.land.id].areas
			local L = assert(LandTerrain.get(g.land.id))
			local plan = plans[g.land.map]
			local n, generated = 0, 0
			for _, s in Spawns.byMap[g.land.map] do
				if s.areaId == g.area.id and s.lair == nil and s.variant == "normal" then
					generated += 1
				end
			end
			expect({ g.area.id, generated >= g.area.groups }).toEqual({ g.area.id, true })
			for _, e in plan do
				if e.area ~= g.area or e.data.post then
					continue
				end
				n += 1
				local x, z = e.data.position.x, e.data.position.z
				local lx, lz = toLand(g, x, z)
				local tag = `{e.data.id} at {lx},{lz}`
				expect({ tag, "in", inRect(g.raw.rect, lx, lz) }).toEqual({ tag, "in", true })
				expect({ tag, "wet", L.isWater(lx, lz) }).toEqual({ tag, "wet", false })
				-- (a pack starts on its loop, which keeps GroundSpawns.ROUTE_ROAD off the roads' edges)
				local off = if e.data.role == "pack" then GroundSpawns.ROUTE_ROAD else 8
				expect({ tag, "road", AreaSpawns.nearRoad(own.roads, lx, lz, off) }).toEqual({ tag, "road", false })
				expect({ tag, "walk", MapTerrain.walkable(g.land.map, x, z, 6) }).toEqual({ tag, "walk", true })
				expect({ tag, "y", math.abs(e.data.position.y - L.height(lx, lz)) <= 1.5 }).toEqual({ tag, "y", true })
				for _, c in own.avoid do
					local off = (lx - c.x) ^ 2 + (lz - c.z) ^ 2 >= (c.r - 1) ^ 2
					expect({ tag, "kept off", off }).toEqual({ tag, "kept off", true })
				end
				expect({ tag, e.origin.x, e.origin.z }).toEqual({ tag, g.map.offset.x + x, g.map.offset.z + z })
			end
			expect({ g.area.id, n >= g.area.groups }).toEqual({ g.area.id, true })
		end
	end)

	it("a group that comes back finds a place in its ground, and a walking pack its loop", function()
		for _, g in GROUNDS do
			local def = Areas.byMap[g.land.map]
			local rng = Rng.new(7)
			local found = 0
			local crowd = SpawnPlaces.crowd(def, g.area, g.map.size :: any, rng, 0, nil)
			for _ = 1, 20 do
				local x, z = SpawnPlaces.spot(def, g.area, g.map.size :: any, rng, {}, crowd, nil)
				if x and z then
					found += 1
					expect(inRect(g.area.rect, x, z)).toBe(true)
					expect(MapTerrain.walkable(g.land.map, x, z, 6)).toBe(true)
					expect(AreaSpawns.patrolOk(def, x, z)).toBe(true)
				end
			end
			expect({ g.area.id, found >= 18 }).toEqual({ g.area.id, true })
		end
	end)

	it("a pack walks its loop over dry ground inside its ground, off roads and water", function()
		for _, g in GROUNDS do
			local L = assert(LandTerrain.get(g.land.id))
			local packs = 0
			for _, s in Spawns.byMap[g.land.map] do
				local route = s.route
				if s.areaId ~= g.area.id or not route then
					continue
				end
				packs += 1
				for i, p in route do
					local q = route[i % #route + 1]
					local n = math.max(1, math.ceil(math.sqrt((q[1] - p[1]) ^ 2 + (q[2] - p[2]) ^ 2) / 8))
					for k = 0, n do
						local x, z = p[1] + (q[1] - p[1]) * k / n, p[2] + (q[2] - p[2]) * k / n
						local lx, lz = toLand(g, x, z)
						local ok = inRect(g.area.rect, x, z)
							and MapTerrain.walkable(g.land.map, x, z)
							and L.T.roadDistance(lx, lz) >= 2
							and L.T.streamDistance(lx, lz) >= 2
						expect({ s.id, i, lx, lz, ok }).toEqual({ s.id, i, lx, lz, true })
					end
				end
			end
			local rules = GroundSpawns.rules(g.land.map)
			local ground = rules and rules.grounds[g.area.id]
			expect({ g.area.id, packs }).toEqual({
				g.area.id,
				if ground and ground.packs then ground.packs.count else 0,
			})
		end
	end)

	it("no roll of a place comes within the leash of a crop strip, no wild herd walks through a ground", function()
		for _, g in GROUNDS do
			local r = g.area.rect
			for x = r[1], r[3], 12 do
				for z = r[2], r[4], 12 do
					if AreaSpawns.placeOk(Areas.byMap[g.land.map], x, z) then
						local d = FieldWatch.beltDistance(g.map.offset.x + x, g.map.offset.z + z, 260)
						local lx, lz = toLand(g, x, z)
						local far = d > Combat.leashMax + 20
						expect({ g.area.id, lx, lz, far }).toEqual({ g.area.id, lx, lz, true })
					end
				end
			end
			for _, s in Spawns.byMap[g.land.map] do
				if s.areaId == g.area.id then
					continue -- the ground's own packs (2026-12-25: the Frost Peaks' walk theirs, Data/Packs)
				end
				for _, p in s.herdRoute or {} do
					expect({ s.id, inRect(r, p[1], p[2]) }).toEqual({ s.id, false })
				end
			end
		end
	end)

	it("the monsters round a player in the middle of a ground fit the server's cap", function()
		for _, g in GROUNDS do
			local x, z = AreaAdvice.centre(g.area)
			local px, pz = g.map.offset.x + x, g.map.offset.z + z
			local plan = plans[g.land.map]
			local groups, near = {}, 0
			for _, e in plan do
				local group = {
					x = e.origin.x,
					y = e.origin.y,
					z = e.origin.z,
					cost = e.maxSize,
					alive = 0,
					busy = false,
					awake = false,
					asleep = 0,
				}
				table.insert(groups, group)
				if (e.origin.x - px) ^ 2 + (e.origin.z - pz) ^ 2 <= Config.MonsterBudget.wakeRadius ^ 2 then
					near += 1
				end
			end
			local y = MapTerrain.height(g.land.map, x, z) or 0
			local result = MonsterBudget.plan(
				groups,
				{ { x = px, y = y, z = pz } } :: any,
				Config.MonsterBudget :: any,
				Config.MaxActiveMonsters,
				0
			)
			-- one player fills far less than the cap: nobody of the ground waits asleep for room
			expect({ g.area.id, near > 3, #result.order >= near }).toEqual({ g.area.id, true, true })
			expect({ g.area.id, result.used <= Config.MaxActiveMonsters }).toEqual({ g.area.id, true })
		end
	end)

	it("the server wakes no group before its ground is written", function()
		local source = require("@lune/fs").readFile("src/server/Services/MonsterService.luau")
		expect(string.find(source, "x = if grounded(spawner) then spawner.origin.X else math.huge", 1, true) ~= nil).toBe(
			true
		)
		local groups = {
			{ x = math.huge, y = 0, z = 0, cost = 3, alive = 0, busy = false, awake = false, asleep = 0 },
			{ x = 10, y = 0, z = 0, cost = 3, alive = 0, busy = false, awake = false, asleep = 0 },
		}
		local result = MonsterBudget.plan(
			groups :: any,
			{ { x = 0, y = 0, z = 0 } } :: any,
			Config.MonsterBudget :: any,
			Config.MaxActiveMonsters,
			0
		)
		expect(result.awake).toEqual({ false, true })
	end)
end)

describe("grounds on the lands: everything that reads a map's grounds", function()
	it("names in both languages; the arrival is valid, on the ground, off the groups", function()
		for _, g in GROUNDS do
			expect({ g.area.id, pl[g.area.nameKey] ~= nil, en[g.area.nameKey] ~= nil }).toEqual({
				g.area.id,
				true,
				true,
			})
			local arrive = g.area.arrive
			expect({ g.area.id, arrive ~= nil }).toEqual({ g.area.id, true })
			if arrive then
				local spawners = {}
				for _, s in Spawns.byMap[g.land.map] do
					if s.areaId == g.area.id then
						table.insert(spawners, s)
					end
				end
				expect(inRect(g.area.rect, arrive.x, arrive.z)).toBe(true)
				local ok =
					AreaArrival.valid(Areas.byMap[g.land.map], spawners :: any, g.map.size :: any, arrive.x, arrive.z)
				expect({ g.area.id, ok }).toEqual({ g.area.id, true })
			end
		end
	end)

	it("the map's search leads to it, Go-to walks there from the city over the roads", function()
		local index = MapSearch.build(function(key: string): string
			return pl[key] or key
		end)
		for _, g in GROUNDS do
			local hit: any = nil
			for _, prepared in index.entries do
				if prepared.entry.kind == "area" and prepared.entry.id == g.area.id then
					hit = prepared.entry
				end
			end
			local x, z = AreaAdvice.centre(g.area)
			expect({ g.area.id, hit.map, hit.x, hit.z }).toEqual({ g.area.id, g.land.map, x, z })
			-- its place lies off the map's own canvas: the window opens it on the world's
			expect(WorldMapView.offCanvas(g.land.map, x, z)).toBe(true)
			local goal = g.area.arrive or { x = x, z = z }
			local route = MapRoute.route(
				{ map = "city", x = 0, z = 150 } :: any,
				{ map = g.land.map, x = goal.x, z = goal.z } :: any
			) :: any
			expect({ g.area.id, route ~= nil }).toEqual({ g.area.id, true })
		end
	end)

	it("Auto Hunt, the Map Stone, the party finder and low cover know it", function()
		for _, g in GROUNDS do
			local x, z = AreaAdvice.centre(g.area)
			local id, rect = AutoGrind.groundAt(g.land.map, g.map.offset.x + x, g.map.offset.z + z)
			-- (a party's ground takes no Auto Hunt: Data/PartyGrounds)
			expect({ id, rect }).toEqual(if g.area.party then {} else { g.area.id, g.area.rect })
			local place = assert(StonePlaces.get(g.land.map, `area:{g.area.id}`), g.area.id)
			expect({ place.lock, (g.area.arrive :: any).x }).toEqual({ g.area.lv[1], place.x })
			expect(StonePlaces.lockAt(g.land.map, x, z)).toBe(g.area.lv[1])
			local lx, lz = toLand(g, x, z)
			expect(LowCover.at(g.land.id, lx, lz) and LowCover.at(g.land.map, x, z)).toBe(true)
			local listed = false
			for _, kind in PartyFinder.KINDS do
				for _, group in PartyFinder.byMap(kind) do
					for _, target in group.targets do
						listed = listed or target.id == `{g.land.map}:{g.area.id}`
					end
				end
			end
			expect({ g.area.id, listed }).toEqual({ g.area.id, true })
		end
	end)

	it("quests: the zone, the trigger and the point of an objective; the day's prey; events", function()
		for _, g in GROUNDS do
			local x, z = AreaAdvice.centre(g.area)
			local zone = { map = g.land.map, rect = g.area.rect } :: any
			expect(QuestZone.inside(zone, g.land.map, x, z)).toBe(true)
			local objective = { type = "packLeader", n = 1, monster = g.area.kinds[1], area = g.area.id } :: any
			expect(QuestSpawns.inTrigger(objective, g.land.map, x, z)).toBe(true)
			local point = assert(QuestSpawns.point(objective))
			expect({ point.map, inRect(g.area.rect, point.x, point.z) }).toEqual({ g.land.map, true })
			local prey = false
			for _, ground in Prey.allGrounds() do
				prey = prey or ground.area == g.area
			end
			-- (the day's prey is one player's work: never a party's ground)
			expect({ g.area.id, prey }).toEqual({ g.area.id, g.area.party == nil })
			if WorldEvents.canHost(g.area) then
				local centre = WorldEvents.centre(g.land.map, g.area)
				expect(inRect(g.area.rect, centre.x, centre.z)).toBe(true)
			end
			local kinds = AreaSpawns.kindShares(Spawns.byMap[g.land.map], g.area.id)
			for _, kind in g.area.kinds do
				expect({ g.area.id, kind, (kinds[kind] or 0) > 0 }).toEqual({ g.area.id, kind, true })
			end
		end
	end)
end)
