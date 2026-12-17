--!strict
-- S25: route between maps (Logic/MapRoute) and the portal data it uses (Data/Portals).

local Areas = require("../src/shared/Data/Areas")
local MapRoute = require("../src/shared/Logic/MapRoute")
local Maps = require("../src/shared/Data/Maps")
local Portals = require("../src/shared/Data/Portals")
local Town = require("../src/shared/Data/Town")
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
		local exit = MapRoute.nextExit("duskwood", "city")
		assert(exit, "exit")
		expect(exit.id).toBe("duskwood_city")
		local portal = Portals.get(exit.id)
		assert(portal, "portal")
		expect(portal.map).toBe("duskwood")
		expect({ exit.x, exit.z }).toEqual({ portal.x, portal.z })
		-- From the city to a cave of the second region: through Duskwood's gate first.
		expect(MapRoute.path("city", "duskwood_den")).toEqual({ "city", "duskwood", "duskwood_den" })
		local first = MapRoute.nextExit("city", "duskwood_den")
		assert(first, "first")
		expect(first.kind).toBe("gate")
	end)

	it("skips maps that are not open", function()
		local function open(id: string): boolean
			return id ~= "duskwood"
		end
		-- Without Duskwood the Ashen Wastes are still reachable straight from the city gate.
		expect(MapRoute.path("city", "ashen", open)).toEqual({ "city", "ashen" })
		expect(MapRoute.path("city", "duskwood", open)).toBeNil()
		expect(MapRoute.path("city", "duskwood_den", open)).toBeNil()
		expect(MapRoute.nextExit("city", "duskwood", open)).toBeNil()
	end)

	it("is deterministic", function()
		local a = MapRoute.path("frostpeak_hold", "meadows_burrow")
		for _ = 1, 5 do
			expect(MapRoute.path("frostpeak_hold", "meadows_burrow")).toEqual(a)
		end
		expect(a).toEqual({ "frostpeak_hold", "frostpeak", "city", "meadows", "meadows_burrow" })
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
		local maps = {}
		for _, point in route do
			table.insert(maps, point.map)
		end
		expect(maps).toEqual({ "city", "city", "duskwood", "duskwood", "duskwood_den", "duskwood_den" })
		local first = route[2].exit
		assert(first, "exit")
		expect(first.kind).toBe("gate")
		expect(route[2].exit).toEqual(MapRoute.nextExit("city", "duskwood_den"))
		expect({ route[#route].x, route[#route].z }).toEqual({ 5, 7 })
		-- the same map: the start and the goal, the straight leg between them
		local here = MapRoute.route({ map = "meadows", x = 0, z = 0 }, { map = "meadows", x = 30, z = 40 })
		assert(here, "here")
		expect(#here).toBe(2)
		expect(MapRoute.length(here)).toBe(50)
		expect(MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "nowhere", x = 0, z = 0 })).toBeNil()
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

	it("a portal back to the city lands at its gate", function()
		local portal = Portals.get("duskwood_city")
		assert(portal and portal.arrive, "portal")
		local x, z = MapRoute.arrival(portal)
		expect({ x, z }).toEqual({ portal.arrive.x, portal.arrive.z })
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

	it("every map link of Data/Maps has a portal", function()
		local missing = {}
		for id, map in Maps.byId do
			for _, link in map.links do
				local found = false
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

	it("city gates come from the city plan", function()
		local portals = 0
		for _, gate in Town.city.gates do
			-- R06: the Rabbit Postern (Furtka Królicza) is a gate without a portal (docs/zespol/swiat/PLAN.md §13)
			if not gate.portal then
				expect(gate.target).toBe(nil)
				continue
			end
			portals += 1
			local portal = Portals.get(gate.portal)
			assert(portal, gate.portal)
			expect({ portal.map, portal.target, portal.x, portal.z }).toEqual({ "city", gate.target, gate.x, gate.z })
		end
		expect(portals).toBe(4)
	end)

	it("portals back to the city land inside its gate", function()
		for _, portal in Portals.list do
			if portal.target == "city" and portal.kind == "portal" then
				local gate = Town.gate(portal.map)
				assert(gate and portal.arrive, portal.id)
				expect({ portal.arrive.x, portal.arrive.z }).toEqual({ gate.arrive[1], gate.arrive[2] })
			end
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
		local route = MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "frostpeak", x = 0, z = 0 }, nil, true)
		assert(route, "route")
		local ways = {}
		for _, point in route do
			local exit = point.exit
			if exit then
				expect(exit.kind).toBe("way")
				table.insert(ways, exit.id)
			end
		end
		-- S5: the main roads; Stara Sztolnia (Meadows -> Ashen) is a shortcut weighed SHORTCUT_COST times its walk
		expect(ways).toEqual({ "wilczy_wawoz", "spalony_brod", "popielne_schody" })
		expect(maps(route)).toEqual({ "city", "duskwood", "ashen", "frostpeak" })
		-- every way's bends are on the route: far more points than the map changes
		expect(#route > 30).toBe(true)
		expect(MapRoute.path("city", "frostpeak", nil, true)).toEqual({ "city", "duskwood", "ashen", "frostpeak" })
		local first = MapRoute.nextExit("city", "frostpeak", nil, true)
		assert(first, "first")
		expect(first.id).toBe("wilczy_wawoz")
	end)

	it("starts at the way's first point from afar and joins it ahead from its corridor", function()
		local geo = WorldRegions.way("wilczy_wawoz", true)
		local city = Maps.origin("city", true)
		assert(geo and city, "geo")
		local far = MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "duskwood", x = 0, z = 0 }, nil, true)
		assert(far, "far")
		expect({ far[2].x, far[2].z }).toEqual({ geo.pts[1][1] - city.x, geo.pts[1][2] - city.z })
		-- standing on the gorge's road by its 5th point: the next point is the 6th, never back to the gate
		local sx, sz = geo.pts[5][1] - city.x + 1, geo.pts[5][2] - city.z
		local near = MapRoute.route({ map = "city", x = sx, z = sz }, { map = "duskwood", x = 0, z = 0 }, nil, true)
		assert(near, "near")
		expect({ near[2].x, near[2].z }).toEqual({ geo.pts[6][1] - city.x, geo.pts[6][2] - city.z })
		expect(MapRoute.length(near) < MapRoute.length(far) + 1).toBe(true)
	end)

	it("caves stay portal links and the passes carry their land's level", function()
		local route = MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "duskwood_den", x = 0, z = 0 }, nil, true)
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
		local high = MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "frostpeak", x = 0, z = 0 }, nil, true)
		assert(high, "high")
		expect((MapRoute.wayLevel(high))).toBe((Maps.get("frostpeak") :: any).minLevel)
	end)

	it("off, the route is the portal one", function()
		local route = MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "frostpeak", x = 0, z = 0 }, nil, false)
		assert(route, "route")
		expect((MapRoute.wayLevel(route))).toBe(0)
		for _, point in route do
			if point.exit then
				expect(point.exit.kind ~= "way").toBe(true)
			end
		end
	end)
end)

return nil
