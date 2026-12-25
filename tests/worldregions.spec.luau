--!strict
-- S1 open world: the map of a world point (Logic/WorldRegions): ways with hysteresis, squares, the world's edge, saved
-- positions of the old layout (2026-12-17: the one world, WorldRegions.savedOnMap).

local Maps = require("../src/shared/Data/Maps")
local MapRoute = require("../src/shared/Logic/MapRoute")
local WorldRegions = require("../src/shared/Logic/WorldRegions")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- Walks a way from one end to the other (and back when `back`), returns every map change as "from>to@along".
local function walk(id: string, start: string, back: boolean): { string }
	local geo = assert(WorldRegions.way(id))
	local changes = {}
	local current = start
	local function step(along: number)
		local x, z = WorldRegions.pointOn(geo, along)
		local place = WorldRegions.locate(x, z, current)
		if place.map ~= current then
			table.insert(changes, `{current}>{place.map}@{math.floor(along)}`)
			current = place.map
		end
	end
	local s = 0
	while s <= geo.length do
		step(s)
		s += 3
	end
	if back then
		s = geo.length
		while s >= 0 do
			step(s)
			s -= 3
		end
	end
	return changes
end

describe("WorldRegions", function()
	it("the middle of a map's square is that map", function()
		expect(WorldRegions.mapAt(0, 0, "meadows")).toBe("city")
		expect(WorldRegions.mapAt(1608, 0, "city")).toBe("meadows")
		expect(WorldRegions.mapAt(-400, -1952, "city")).toBe("duskwood")
	end)

	it("the east gate way switches once each way, past the switch point", function()
		local geo = assert(WorldRegions.way("city_meadows"))
		-- the city's square ends at x 600 = the Meadows' west edge: the switch is there
		local sx = WorldRegions.pointOn(geo, geo.switch)
		expect(sx).toBeBetween(590, 610)
		local changes = walk("city_meadows", "city", true)
		expect(#changes).toBe(2)
		expect(string.sub(changes[1], 1, 13)).toBe("city>meadows@")
		expect(string.sub(changes[2], 1, 13)).toBe("meadows>city@")
		local there = tonumber(string.match(changes[1], "@(%d+)")) :: number
		local back = tonumber(string.match(changes[2], "@(%d+)")) :: number
		expect(there).toBeBetween(geo.switch + WorldRegions.HYSTERESIS, geo.switch + WorldRegions.HYSTERESIS + 4)
		expect(back).toBeBetween(geo.switch - WorldRegions.HYSTERESIS - 4, geo.switch - WorldRegions.HYSTERESIS)
	end)

	it("standing on the switch point and stepping back and forth never flickers", function()
		for _, id in { "city_meadows", "brama_mlynska" } do
			local geo = assert(WorldRegions.way(id))
			for _, start in { geo.from, geo.to } do
				local current = start
				for i = 0, 40 do
					local along = geo.switch + math.sin(i) * (WorldRegions.HYSTERESIS - 2)
					local x, z = WorldRegions.pointOn(geo, along)
					current = WorldRegions.mapAt(x, z, current)
				end
				expect(current).toBe(start)
			end
		end
	end)

	it("Wolf Gorge crosses Podgórze (the Meadows' land) and switches to Duskwood at its edge", function()
		-- owner 2026-12-17: between the city's square and Duskwood's lies Podgórze (Data/Lands foothills)
		local geo = assert(WorldRegions.way("wilczy_wawoz"))
		local _, sz = WorldRegions.pointOn(geo, geo.switch)
		expect(sz).toBeBetween(-990, -962)
		local changes = walk("wilczy_wawoz", "city", true)
		expect(#changes).toBe(4)
		expect(string.sub(changes[1], 1, 13)).toBe("city>meadows@")
		expect(string.sub(changes[2], 1, 17)).toBe("meadows>duskwood@")
		expect(string.sub(changes[3], 1, 17)).toBe("duskwood>meadows@")
		expect(string.sub(changes[4], 1, 13)).toBe("meadows>city@")
		-- the road over the land's meadow is the Meadows'
		local mx, mz = WorldRegions.pointOn(geo, geo.switch - 200)
		expect(WorldRegions.locate(mx, mz, "city").map).toBe("meadows")
		expect(WorldRegions.locate(mx, mz, "city").way).toBeNil()
	end)

	it("reports the way and the progress along it", function()
		local geo = assert(WorldRegions.way("spalony_brod"))
		local x, z = WorldRegions.pointOn(geo, geo.length / 2)
		local place = WorldRegions.locate(x, z, "duskwood")
		expect(place.way).toBe("spalony_brod")
		expect(place.t :: number).toBeNear(0.5, 0.02)
		expect(place.switchT :: number).toBeBetween(0, 1)
	end)

	it("a square's edge has hysteresis off the ways", function()
		-- x 600 is the city / Meadows edge; z 500 is far from the east gate way
		expect(WorldRegions.mapAt(610, 500, "city")).toBe("city")
		expect(WorldRegions.mapAt(640, 500, "city")).toBe("meadows")
		expect(WorldRegions.mapAt(590, 500, "meadows")).toBe("meadows")
		expect(WorldRegions.mapAt(560, 500, "meadows")).toBe("city")
	end)

	it("outside every map and way: the current map near it, else the nearest map", function()
		-- (owner 2026-12-17: north of the city lies Podgórze, the Meadows' land; the void west of Owcze Pastwiska)
		expect(WorldRegions.mapAt(300, -700, "city")).toBe("meadows")
		expect(WorldRegions.mapAt(-1230, 0, "meadows")).toBe("meadows")
		-- S4: south of the city lies the Meadows' land (Data/Lands, tests/lands.spec)
		expect(WorldRegions.mapAt(0, 700, "city")).toBe("meadows")
		-- (2026-12-25: the far east: Kraina Żaru, the Wastes' land, is nearest now; before: the Meadows' square)
		expect(WorldRegions.mapAt(5000, 0, "city")).toBe("ashen")
		-- the south-east: Zbójecki Kanion, the Meadows' land, is nearest (2026-12-25; before: Wybrzeże Mgieł's square)
		expect(WorldRegions.mapAt(5000, 5000, "city")).toBe("meadows")
		expect(WorldRegions.mapAt(0, 6000, "city")).toBe("coast")
		expect(WorldRegions.mapAt(-3000, -4000, "meadows")).toBe("duskwood")
		-- a map outside the open world (a cave, an unknown one) keeps itself (2026-12-17)
		expect(WorldRegions.mapAt(100, -700, "nowhere")).toBe("nowhere")
		expect(WorldRegions.mapAt(100, -700, "ashen_cave")).toBe("ashen_cave")
	end)

	it("lists the maps near a point for the client's detail", function()
		expect(WorldRegions.near(467, 60, "city")).toEqual({ "city", "meadows" })
		expect(WorldRegions.near(0, 0, "city")).toEqual({ "city" })
		-- S2: every region is open; a map stays near while its square is close, a map outside the world never is
		expect(WorldRegions.near(1700, -2100, "ashen")).toEqual({ "ashen" })
		expect(WorldRegions.near(0, 0, "ashen")).toEqual({ "ashen", "city" })
		expect(WorldRegions.near(0, -3200, "frostpeak")).toEqual({ "frostpeak", "duskwood" })
		expect(WorldRegions.near(650, -3100, "ashen")).toEqual({ "ashen", "duskwood", "frostpeak" })
		expect(WorldRegions.near(0, 0, "ashen_cave")).toEqual({ "ashen_cave" })
	end)

	it("S2: the middle of every region's square is that region", function()
		expect(WorldRegions.mapAt(1700, -2100, "city")).toBe("ashen")
		expect(WorldRegions.mapAt(600, -4252, "duskwood")).toBe("frostpeak")
		-- between Duskwood and the Frost Peaks (no way: mountains): the current map holds near its square
		expect(WorldRegions.mapAt(0, -3094, "duskwood")).toBe("duskwood")
		expect(WorldRegions.mapAt(0, -3094, "frostpeak")).toBe("frostpeak")
	end)

	it("S2: every way switches once each way in the gap between its two squares", function()
		for _, geo in WorldRegions.ways(true) do
			if geo.id == "wilczy_wawoz" then
				continue -- over Podgórze: city > meadows > duskwood (above)
			end
			local changes = walk(geo.id, geo.from, true)
			expect({ geo.id, #changes }).toEqual({ geo.id, 2 })
			expect({ geo.id, string.sub(changes[1], 1, #geo.from + #geo.to + 2) }).toEqual({
				geo.id,
				`{geo.from}>{geo.to}@`,
			})
			-- the switch point lies outside both squares or on their shared edge
			local x, z = WorldRegions.pointOn(geo, geo.switch)
			for _, sq in WorldRegions.squares(true) do
				if sq.id == geo.from or sq.id == geo.to then
					local inside = math.abs(x - sq.cx) < sq.hx - 8 and math.abs(z - sq.cz) < sq.hz - 8
					expect({ geo.id, sq.id, inside }).toEqual({ geo.id, sq.id, false })
				end
			end
			-- standing on the switch never flickers
			for _, start in { geo.from, geo.to } do
				local current = start
				for i = 0, 40 do
					local along = geo.switch + math.sin(i) * (WorldRegions.HYSTERESIS - 2)
					local px, pz = WorldRegions.pointOn(geo, along)
					current = WorldRegions.mapAt(px, pz, current)
				end
				expect({ geo.id, current }).toEqual({ geo.id, start })
			end
		end
	end)

	it("2026-12-17 (one world): a saved position from the old layout is not on its map, a new one is", function()
		-- the old layout kept every region 4000 studs apart east of the city (Meadows 4000, Duskwood 8000, ...)
		expect(WorldRegions.savedOnMap("meadows", 4100, 50)).toBe(false)
		expect(WorldRegions.savedOnMap("duskwood", 8010, -20)).toBe(false)
		expect(WorldRegions.savedOnMap("ashen", 12000 - 770, 160)).toBe(false)
		expect(WorldRegions.savedOnMap("frostpeak", 16500, -900)).toBe(false)
		-- the same places on today's layout
		expect(WorldRegions.savedOnMap("meadows", 1708, 50)).toBe(true)
		expect(WorldRegions.savedOnMap("duskwood", -390, -1972)).toBe(true)
		expect(WorldRegions.savedOnMap("ashen", 1700 - 770, -2100 + 160)).toBe(true)
		expect(WorldRegions.savedOnMap("frostpeak", 1100, -5152)).toBe(true)
		-- the city never moved; a cave keeps its own place; an unknown map is never "on" it
		expect(WorldRegions.savedOnMap("city", 10, 10)).toBe(true)
		local cave = assert(Maps.get("ashen_cave"))
		expect(WorldRegions.savedOnMap("ashen_cave", cave.offset.x + 5, cave.offset.z - 5)).toBe(true)
		expect(WorldRegions.savedOnMap("nowhere", 0, 0)).toBe(false)
		-- every point of every map's square is on the map
		for _, id in { "city", "meadows", "duskwood", "ashen", "frostpeak" } do
			local map = assert(Maps.get(id))
			for _, d in { { 0, 0 }, { 0.45, 0.45 }, { -0.45, 0.3 } } do
				local x, z = map.offset.x + d[1] * map.size.x, map.offset.z + d[2] * map.size.z
				expect({ id, WorldRegions.savedOnMap(id, x, z) }).toEqual({ id, true })
			end
		end
		-- the server puts such a character at its map's spawn (WorldService.ResolveLocation)
		local service = require("@lune/fs").readFile("src/server/Services/WorldService.luau")
		expect(string.find(service, "not WorldRegions.savedOnMap(mapId, x, z)", 1, true) ~= nil).toBe(true)
	end)

	it("Go-to routes walk the ways (no portal between the open maps since 2026-12-17)", function()
		expect(MapRoute.path("city", "meadows", nil)).toEqual({ "city", "meadows" })
		expect(MapRoute.path("duskwood", "city", nil)).toEqual({ "duskwood", "city" })
		local exit = assert(MapRoute.nextExit("city", "meadows", nil))
		expect({ exit.kind, exit.id, exit.target }).toEqual({ "way", "city_meadows", "meadows" })
		-- the way out stands past the switch with its hysteresis: walking there changes the map
		local geo = assert(WorldRegions.way("city_meadows"))
		expect(WorldRegions.mapAt(exit.x, exit.z, "city")).toBe("meadows")
		local back = assert(MapRoute.nextExit("meadows", "city", nil))
		expect(back.id).toBe("city_meadows")
		expect(WorldRegions.mapAt(back.x + 1608, back.z, "meadows")).toBe("city")
		-- the route lists the way's bends from the gate on, then the way out and the same point on the next map
		local route = assert(MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "meadows", x = 0, z = 0 }, nil))
		local gate = false
		for _, point in route do
			gate = gate or (point.map == "city" and point.x == geo.pts[1][1] and point.z == geo.pts[1][2])
		end
		expect(gate).toBe(true)
		local outAt = 0
		for i, point in route do
			if point.exit then
				outAt = i
			end
		end
		expect(route[outAt + 1].map).toBe("meadows")
		expect(route[outAt + 1].x + 1608).toBeNear(route[outAt].x, 0.001)
		expect(MapRoute.length(route)).toBeBetween(1608 - 100, 1608 + 600)
	end)

	it("S2: Go-to crosses several ways between any two open maps, never through a portal", function()
		-- S5: the tunnels are shortcuts (Data/WorldWays `shortcut`, weighed MapRoute.SHORTCUT_COST times their walk):
		-- Go-to keeps to the main roads from spawn to spawn (tests/tunnelway.spec: at plain length a tunnel wins)
		expect(MapRoute.path("city", "frostpeak", nil)).toEqual({ "city", "duskwood", "ashen", "frostpeak" })
		expect(MapRoute.path("frostpeak", "city", nil)).toEqual({ "frostpeak", "ashen", "duskwood", "city" })
		expect(MapRoute.path("meadows", "ashen", nil)).toEqual({ "meadows", "city", "duskwood", "ashen" })
		expect(MapRoute.path("meadows", "duskwood", nil)).toEqual({ "meadows", "city", "duskwood" })
		local open = { "city", "meadows", "duskwood", "ashen", "frostpeak" }
		for _, a in open do
			for _, b in open do
				if a ~= b then
					local exit = assert(MapRoute.nextExit(a, b, nil), `{a} -> {b}`)
					expect({ a, b, exit.kind }).toEqual({ a, b, "way" })
					-- the way out changes the map to the next one on the path
					local path = assert(MapRoute.path(a, b, nil))
					local here = assert(Maps.origin(a))
					expect({ a, b, WorldRegions.mapAt(here.x + exit.x, here.z + exit.z, a) }).toEqual({
						a,
						b,
						path[2],
					})
					-- the whole route: map changes only along the path, legs on the right maps
					local route = assert(MapRoute.route({ map = a, x = 0, z = 0 }, { map = b, x = 0, z = 0 }, nil))
					expect(route[#route].map).toBe(b)
					local hops = 0
					for _, point in route do
						if point.exit then
							hops += 1
							expect(point.exit.kind).toBe("way")
						end
					end
					-- (S5: from the square's centre, not the spawn, a shortcut can save its weighed cost: Meadows ->
					-- Ashen by Stara Sztolnia; never more hops than the path)
					expect({ a, b, hops >= 1 and hops <= #path - 1 }).toEqual({ a, b, true })
					expect(MapRoute.length(route) > 0).toBe(true)
				end
			end
		end
	end)
end)
