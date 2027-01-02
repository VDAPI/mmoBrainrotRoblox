--!strict
-- S25: route between maps (Logic/MapRoute) and the portal data it uses (Data/Portals); since 2026-12-17 the open
-- maps are one world joined by walked ways (Data/WorldWays), portals lead only into caves and dungeons.

local Areas = require("../src/shared/Data/Areas")
local MapRoute = require("../src/shared/Logic/MapRoute")
local Maps = require("../src/shared/Data/Maps")
local Portals = require("../src/shared/Data/Portals")
local Town = require("../src/shared/Data/Town")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldRegions = require("../src/shared/Logic/WorldRegions")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("MapRoute", function()
	it("reaches every open map from the city and back", function()
		local missing = {}
		for id, map in Maps.byId do
			-- S127: maps of reserved servers (arena_pit) are not on the routes of a world server
			if map.buildMode ~= "none" and map.serverModes == nil then
				local there = MapRoute.path("city", id)
				local back = MapRoute.path(id, "city")
				if not there or not back then
					table.insert(missing, id)
				end
			end
		end
		table.sort(missing)
		expect(missing).toEqual({})
	end)

	it("a map to itself is the map alone", function()
		expect(MapRoute.path("meadows", "meadows")).toEqual({ "meadows" })
		expect(MapRoute.nextExit("meadows", "meadows")).toBeNil()
		expect(MapRoute.hops("ashen", "ashen")).toBe(0)
	end)

	it("from a cave to the city goes through its region map", function()
		for _, cave in Areas.caves.list do
			local route = MapRoute.path(cave.id, "city")
			assert(route, cave.id)
			expect({ cave = cave.id, second = route[2], last = route[#route] }).toEqual({
				cave = cave.id,
				second = cave.region,
				last = "city",
			})
		end
	end)

	it("the next exit stands on the start map and leads along the route", function()
		-- 2026-12-17 (one world): between the open maps the exits are the walked ways, into a cave its portal
		local exit = MapRoute.nextExit("duskwood_den", "city")
		assert(exit, "exit")
		local portal = Portals.get(exit.id)
		assert(portal, "portal")
		expect(portal.map).toBe("duskwood_den")
		expect({ exit.x, exit.z }).toEqual({ portal.x, portal.z })
		expect(MapRoute.path("city", "duskwood_den")).toEqual({ "city", "duskwood", "duskwood_den" })
		local first = MapRoute.nextExit("city", "duskwood_den")
		assert(first, "first")
		expect(first.kind).toBe("way")
	end)

	it("skips maps that are not open", function()
		local function open(id: string): boolean
			return id ~= "duskwood"
		end
		-- Without Duskwood the Ashen Wastes are still reachable through the Meadows (the Stara Sztolnia tunnel).
		expect(MapRoute.path("city", "ashen", open)).toEqual({ "city", "meadows", "ashen" })
		expect(MapRoute.path("city", "duskwood", open)).toBeNil()
		expect(MapRoute.path("city", "duskwood_den", open)).toBeNil()
		expect(MapRoute.nextExit("city", "duskwood", open)).toBeNil()
	end)

	it("is deterministic", function()
		local a = MapRoute.path("frostpeak_hold", "meadows_burrow")
		for _ = 1, 5 do
			expect(MapRoute.path("frostpeak_hold", "meadows_burrow")).toEqual(a)
		end
		-- (2026-12-17, one world: on foot over the passes, no portal from the Frost Peaks to the city; 2026-12-25: along the
		-- roads through Stara Sztolnia, more than SHORTCUT_COST times shorter than round by Duskwood and the city)
		expect(a).toEqual({ "frostpeak_hold", "frostpeak", "ashen", "meadows", "meadows_burrow" })
	end)

	it("reaches the boss chambers through the dungeon gate", function()
		expect(MapRoute.path("city", "dungeon_meadows")).toEqual({
			"city",
			"meadows",
			"meadows_cave",
			"dungeon_meadows",
		})
		local exit = MapRoute.nextExit("meadows_cave", "dungeon_meadows")
		assert(exit, "gate")
		expect(exit.kind).toBe("dungeon")
	end)

	it("a route lists the way out and the landing on every map, then the goal", function()
		local route = MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "duskwood_den", x = 5, z = 7 })
		assert(route, "route")
		-- (2026-12-17, one world: the walked way's bends on the city and Duskwood, then the cave's portal)
		local maps, exits = {}, {}
		for _, point in route do
			if maps[#maps] ~= point.map then
				table.insert(maps, point.map)
			end
			if point.exit then
				table.insert(exits, point.exit)
			end
		end
		expect(maps).toEqual({ "city", "duskwood", "duskwood_den" })
		expect(#exits).toBe(2)
		expect(exits[1].kind).toBe("way")
		expect(exits[1]).toEqual(MapRoute.nextExit("city", "duskwood_den"))
		expect(exits[2].kind).toBe("cave")
		expect({ route[#route].x, route[#route].z }).toEqual({ 5, 7 })
		-- the same map: the start and the goal, the straight leg between them
		local here = MapRoute.route({ map = "meadows", x = 0, z = 0 }, { map = "meadows", x = 30, z = 40 })
		assert(here, "here")
		expect(#here).toBe(2)
		expect(MapRoute.length(here)).toBe(50)
		expect(MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "nowhere", x = 0, z = 0 })).toBeNil()
	end)

	-- bug 213: "Go to" stopped at the mouth of a walk-in cave, 50 to 65 studs before its portal
	it("bug 218: into a walk-in cave's hall through its mouth, never round the mountain over it", function()
		local caves = 0
		for _, portal in Portals.list do
			local hall = portal.hall
			if hall then
				caves += 1
				local dx, dz = portal.x - hall.x, portal.z - hall.z
				local l = math.sqrt(dx * dx + dz * dz)
				local from = { map = portal.map, x = portal.x + dx / l * 60, z = portal.z + dz / l * 60 }
				local goal = { map = portal.map, x = hall.x, z = hall.z }
				local route = assert(MapRoute.route(from, goal, nil, nil, function() end))
				local mouth, last = route[#route - 1], route[#route]
				expect(`{portal.id} {mouth.x == portal.x and mouth.z == portal.z}`).toBe(`{portal.id} true`)
				expect(last.x == hall.x and last.z == hall.z).toBe(true)
				-- from inside: straight on, not out to the mouth first
				local inside = { map = portal.map, x = hall.x + dx * 0.3, z = hall.z + dz * 0.3 }
				local short = assert(MapRoute.route(inside, goal, nil, nil, nil))
				for _, point in short do
					expect(point.x == portal.x and point.z == portal.z).toBe(false)
				end
			end
		end
		expect(caves >= 12).toBe(true)
	end)

	it("the way into a walk-in cave goes on to the arch in its hall", function()
		local halls = 0
		for _, portal in Portals.list do
			if portal.hall then
				halls += 1
				local route = MapRoute.route({ map = "city", x = 0, z = 0 }, { map = portal.target, x = 0, z = 0 })
				assert(route, portal.id)
				local x, z = Portals.stand(portal)
				for i, point in route do
					if point.exit and point.exit.id == portal.id then
						expect({ point.x, point.z, point.exit.x, point.exit.z }).toEqual({ x, z, x, z })
						expect({ route[i - 1].x, route[i - 1].z }).toEqual({ portal.x, portal.z })
					end
				end
			end
		end
		expect(halls > 0).toBe(true)
	end)

	it("the length counts only the legs inside one map", function()
		local route = {
			{ map = "a", x = 0, z = 0 },
			{ map = "a", x = 3, z = 4 },
			{ map = "b", x = 100, z = 100 },
			{ map = "b", x = 100, z = 110 },
		}
		expect(MapRoute.length(route)).toBe(15)
		expect(MapRoute.length(route, 2)).toBe(10)
	end)

	it("along a companion's way: joined where the player stands, on to its end (2026-12-31)", function()
		local via = { { x = 0, z = 0 }, { x = 100, z = 0 }, { x = 100, z = 100 } }
		local function along(x: number, z: number, map: string?): any
			return MapRoute.along({ map = map or "meadows", x = x, z = z }, "meadows", via, 60)
		end
		local on = along(40, 5)
		expect(#on).toBe(3) -- the bend and the end; what lies behind the player is left out
		expect(on[2]).toEqual({ map = "meadows", x = 100, z = 0 })
		expect(on[3]).toEqual({ map = "meadows", x = 100, z = 100 })
		local beside = along(40, -30)
		expect(beside[2]).toEqual({ map = "meadows", x = 40, z = 0 })
		expect(#beside).toBe(4)
		expect(#along(100, 60)).toBe(2)
		expect(along(40, -90)).toBeNil()
		expect(along(40, 5, "duskwood")).toBeNil()
	end)

	it("unknown maps have no route", function()
		expect(MapRoute.path("city", "nowhere")).toBeNil()
		expect(MapRoute.path("nowhere", "city")).toBeNil()
	end)
end)

describe("Portals data", function()
	it("every portal stands on a map and leads to an existing map", function()
		local bad = {}
		for _, portal in Portals.list do
			if not Maps.get(portal.map) or not Maps.get(portal.target) or portal.map == portal.target then
				table.insert(bad, portal.id)
			end
		end
		expect(bad).toEqual({})
	end)

	it("portals stand inside their map", function()
		local outside = {}
		for _, portal in Portals.list do
			local map = Maps.get(portal.map)
			if map and (math.abs(portal.x) > map.size.x / 2 or math.abs(portal.z) > map.size.z / 2) then
				table.insert(outside, portal.id)
			end
		end
		expect(outside).toEqual({})
	end)

	it("every map link of Data/Maps has a portal (between two open maps: a walked way)", function()
		local missing = {}
		for id, map in Maps.byId do
			for _, link in map.links do
				local found = WorldLayout.isOpen(id) and WorldLayout.isOpen(link)
				for _, portal in Portals.onMap(id) do
					if portal.target == link then
						found = true
					end
				end
				if not found then
					table.insert(missing, `{id}->{link}`)
				end
			end
		end
		table.sort(missing)
		expect(missing).toEqual({})
	end)

	it("no portal stands in a city gate and none joins two open maps (one world, 2026-12-17)", function()
		for _, gate in Town.city.gates do
			expect((gate :: any).portal).toBe(nil)
		end
		for _, portal in Portals.list do
			expect({ portal.id, WorldLayout.isOpen(portal.map) and WorldLayout.isOpen(portal.target) }).toEqual({
				portal.id,
				false,
			})
		end
	end)
end)

describe("MapRoute in the open world (S3)", function()
	local function maps(route: { MapRoute.Waypoint }): { string }
		local list = {}
		for _, point in route do
			if list[#list] ~= point.map then
				table.insert(list, point.map)
			end
		end
		return list
	end

	it("walks from the city to Frostpeak over the passes, not through portals", function()
		local route = MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "frostpeak", x = 0, z = 0 })
		assert(route, "route")
		local ways = {}
		for _, point in route do
			local exit = point.exit
			if exit then
				expect(exit.kind).toBe("way")
				table.insert(ways, exit.id)
			end
		end
		-- 2026-12-29: Szlak Olbrzymów is the main way into the Frost Peaks (before: by the Ashen Wastes)
		expect(ways).toEqual({ "wilczy_wawoz", "szlak_olbrzymow" })
		expect(maps(route)).toEqual({ "city", "duskwood", "frostpeak" })
		-- every way's bends are on the route: far more points than the map changes
		expect(#route > 30).toBe(true)
		expect(MapRoute.path("city", "frostpeak")).toEqual({ "city", "duskwood", "frostpeak" })
		local first = MapRoute.nextExit("city", "frostpeak")
		assert(first, "first")
		expect(first.id).toBe("wilczy_wawoz")
	end)

	it(
		"keeps to the ways of the character's level: from the Wastes to the Peaks by the Popielne Schody from 85",
		function()
			local from = { map = "ashen", x = 0, z = -300 }
			local function out(level: number): string
				local route = assert(MapRoute.route(from, { map = "frostpeak", x = -640, z = 200 }, nil, level))
				for _, point in route do
					if point.exit then
						return point.exit.id
					end
				end
				return "none"
			end
			expect(out(70)).toBe("spalony_brod")
			expect(out(90)).toBe("popielne_schody")
		end
	)

	it("walks the streets to the way's first point from afar and joins it ahead from its corridor", function()
		local geo = WorldRegions.way("wilczy_wawoz")
		local city = Maps.origin("city")
		assert(geo and city, "geo")
		local far = MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "duskwood", x = 0, z = 0 })
		assert(far, "far")
		local gate = 0
		for i, point in far do
			if point.x == geo.pts[1][1] - city.x and point.z == geo.pts[1][2] - city.z then
				gate = i
			end
		end
		expect(gate > 5).toBe(true)
		-- standing on the gorge's road by its 5th point: the next point is the 6th, never back to the gate
		local sx, sz = geo.pts[5][1] - city.x + 1, geo.pts[5][2] - city.z
		local near = MapRoute.route({ map = "city", x = sx, z = sz }, { map = "duskwood", x = 0, z = 0 })
		assert(near, "near")
		expect({ near[2].x, near[2].z }).toEqual({ geo.pts[6][1] - city.x, geo.pts[6][2] - city.z })
		expect(MapRoute.length(near) < MapRoute.length(far) + 1).toBe(true)
	end)

	it("caves stay portal links and the passes carry their land's level", function()
		local route = MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "duskwood_den", x = 0, z = 0 })
		assert(route, "route")
		local kinds = {}
		for _, point in route do
			if point.exit then
				table.insert(kinds, point.exit.kind)
			end
		end
		expect(kinds[1]).toBe("way")
		expect(kinds[#kinds] ~= "way").toBe(true)
		local level, mapId = MapRoute.wayLevel(route)
		expect(level).toBe((Maps.get("duskwood") :: any).minLevel)
		expect(mapId).toBe("duskwood")
		local high = MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "frostpeak", x = 0, z = 0 })
		assert(high, "high")
		expect((MapRoute.wayLevel(high))).toBe((Maps.get("frostpeak") :: any).minLevel)
	end)

	it("Mill Vale is a ground of its own: the way there runs through the city and its south gate", function()
		-- 2026-12-22: the Mill Village's wagoner and a hunting ground on the Meadows' square, both location.map "meadows"
		local village = { map = "meadows", x = -2130, z = 1150 }
		local glade = { map = "meadows", x = -640, z = 60 }
		expect(MapRoute.sameGround(village, glade)).toBe(false)
		expect(MapRoute.sameGround(village, { map = "meadows", x = -1700, z = 1700 })).toBe(true)
		expect(MapRoute.sameGround(glade, { map = "meadows", x = 500, z = 0 })).toBe(true)
		local function ways(from: MapRoute.Place, to: MapRoute.Place): { string }
			local list = {}
			local route = assert(MapRoute.route(from, to), "route")
			expect(route[#route]).toEqual({ map = to.map, x = to.x, z = to.z })
			for _, point in route do
				if point.exit then
					table.insert(list, point.exit.id)
				end
			end
			return list
		end
		expect(ways(village, glade)).toEqual({ "brama_mlynska", "city_meadows" })
		expect(ways(glade, village)).toEqual({ "city_meadows", "brama_mlynska" })
		expect(ways({ map = "city", x = 0, z = 0 }, village)).toEqual({ "brama_mlynska" })
		-- the coast lies past Mill Vale: from the village straight on, from the city over the village's road
		local coast = { map = "coast", x = 0, z = 126 }
		expect(ways(village, coast)).toEqual({ "nadmorski_trakt" })
		expect(ways({ map = "city", x = 0, z = 0 }, coast)).toEqual({ "brama_mlynska", "nadmorski_trakt" })
		expect(MapRoute.path("city", "coast")).toEqual({ "city", "meadows", "coast" })
		-- from Owcze Pastwiska over the lands' own road, no gate and no way out
		local downs = { map = "meadows", x = -2508, z = 200 }
		expect(ways(downs, village)).toEqual({})
		expect(#assert(MapRoute.route(downs, village), "route") > 5).toBe(true)
		-- the arrows: the way out from where the character stands
		local out = assert(MapRoute.wayOut(village, "meadows", glade.x, glade.z), "out")
		expect({ out.id, out.target }).toEqual({ "brama_mlynska", "city" })
		expect(MapRoute.wayOut(village, "meadows", -2000, 1200)).toBeNil()
	end)

	it("the ground holds on the gate roads between a land's edge and the map's change", function()
		local origin = assert(Maps.origin("meadows"), "meadows")
		-- on Brama Młyńska's road, still on the city's square but location.map the Meadows' yet
		expect(WorldRegions.groundOf("meadows", -96 - origin.x, 588 - origin.z)).toBe("millvale")
		expect(WorldRegions.groundOf("meadows", -590 - origin.x, 60 - origin.z)).toBe("sheepdowns")
		expect(WorldRegions.groundOf("city", -96, 588)).toBe("city")
		expect(WorldRegions.groundOf("meadows", 560 - origin.x, 40 - origin.z)).toBe("meadows")
		expect(WorldRegions.groundOf("meadows_cave", 0, 0)).toBe("meadows_cave")
	end)
end)

return nil
