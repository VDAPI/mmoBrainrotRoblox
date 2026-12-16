--!strict
-- S1 open world: the map of a world point (Logic/WorldRegions): ways with hysteresis, squares, the world's edge, saved
-- positions between the layouts.

local MapRoute = require("../src/shared/Logic/MapRoute")
local WorldRegions = require("../src/shared/Logic/WorldRegions")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- Walks a way from one end to the other (and back when `back`), returns every map change as "from>to@along".
local function walk(id: string, start: string, back: boolean): { string }
	local geo = assert(WorldRegions.way(id, true))
	local changes = {}
	local current = start
	local function step(along: number)
		local x, z = WorldRegions.pointOn(geo, along)
		local place = WorldRegions.locate(x, z, current, true)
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
	it("with the prototype off keeps the current map", function()
		expect(WorldRegions.mapAt(1608, 0, "city", false)).toBe("city")
		expect(WorldRegions.mapAt(99999, 0, "ashen_cave", false)).toBe("ashen_cave")
		expect(#WorldRegions.ways(false)).toBe(0)
		expect(WorldRegions.near(0, 0, "city", false)).toEqual({ "city" })
	end)

	it("the middle of a map's square is that map", function()
		expect(WorldRegions.mapAt(0, 0, "meadows", true)).toBe("city")
		expect(WorldRegions.mapAt(1608, 0, "city", true)).toBe("meadows")
		expect(WorldRegions.mapAt(-400, -1952, "city", true)).toBe("duskwood")
	end)

	it("the east gate way switches once each way, past the switch point", function()
		local geo = assert(WorldRegions.way("city_meadows", true))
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
		for _, id in { "city_meadows", "wilczy_wawoz" } do
			local geo = assert(WorldRegions.way(id, true))
			for _, start in { geo.from, geo.to } do
				local current = start
				for i = 0, 40 do
					local along = geo.switch + math.sin(i) * (WorldRegions.HYSTERESIS - 2)
					local x, z = WorldRegions.pointOn(geo, along)
					current = WorldRegions.mapAt(x, z, current, true)
				end
				expect(current).toBe(start)
			end
		end
	end)

	it("Wolf Gorge switches in the gap between the city and Duskwood", function()
		local geo = assert(WorldRegions.way("wilczy_wawoz", true))
		local _, sz = WorldRegions.pointOn(geo, geo.switch)
		expect(sz).toBeBetween(-974, -600)
		local changes = walk("wilczy_wawoz", "city", true)
		expect(#changes).toBe(2)
		expect(string.sub(changes[1], 1, 14)).toBe("city>duskwood@")
		-- the gorge's floor belongs to both ends
		local gx, gz = WorldRegions.pointOn(geo, geo.switch)
		expect(WorldRegions.belongs("city", gx, gz, true)).toBe(true)
		expect(WorldRegions.belongs("duskwood", gx, gz, true)).toBe(true)
		expect(WorldRegions.belongs("meadows", gx, gz, true)).toBe(false)
	end)

	it("reports the way and the progress along it", function()
		local geo = assert(WorldRegions.way("wilczy_wawoz", true))
		local x, z = WorldRegions.pointOn(geo, geo.length / 2)
		local place = WorldRegions.locate(x, z, "city", true)
		expect(place.way).toBe("wilczy_wawoz")
		expect(place.t :: number).toBeNear(0.5, 0.02)
		expect(place.switchT :: number).toBeBetween(0, 1)
	end)

	it("a square's edge has hysteresis off the ways", function()
		-- x 600 is the city / Meadows edge; z 500 is far from the east gate way
		expect(WorldRegions.mapAt(610, 500, "city", true)).toBe("city")
		expect(WorldRegions.mapAt(640, 500, "city", true)).toBe("meadows")
		expect(WorldRegions.mapAt(590, 500, "meadows", true)).toBe("meadows")
		expect(WorldRegions.mapAt(560, 500, "meadows", true)).toBe("city")
	end)

	it("outside every map and way: the current map near it, else the nearest map", function()
		expect(WorldRegions.mapAt(0, 700, "city", true)).toBe("city")
		expect(WorldRegions.mapAt(0, 700, "meadows", true)).toBe("city")
		expect(WorldRegions.mapAt(5000, 5000, "city", true)).toBe("meadows")
		expect(WorldRegions.mapAt(-3000, -4000, "meadows", true)).toBe("duskwood")
		-- an unknown current map (not open) still gets a map
		expect(WorldRegions.mapAt(-100, 900, "nowhere", true)).toBe("city")
	end)

	it("lists the maps near a point for the client's detail", function()
		expect(WorldRegions.near(467, 60, "city", true)).toEqual({ "city", "meadows" })
		expect(WorldRegions.near(0, 0, "city", true)).toEqual({ "city" })
		expect(WorldRegions.near(0, 0, "ashen", true)).toEqual({ "ashen" })
	end)

	it("moves saved positions between the layouts", function()
		local x, z = WorldRegions.convertSaved("meadows", 4100, 50, true)
		expect({ x, z }).toEqual({ 1708, 50 })
		x, z = WorldRegions.convertSaved("meadows", 1708, 50, false)
		expect({ x, z }).toEqual({ 4100, 50 })
		x, z = WorldRegions.convertSaved("duskwood", 8000 + 10, -20, true)
		expect({ x, z }).toEqual({ -390, -1972 })
		-- the city does not move; a point outside the map's old square has nothing to convert
		x = WorldRegions.convertSaved("city", 10, 10, true)
		expect(x).toBeNil()
		x = WorldRegions.convertSaved("meadows", 9999, 0, true)
		expect(x).toBeNil()
	end)

	it("Go-to routes walk the ways in place of the missing portals", function()
		expect(MapRoute.path("city", "meadows", nil, true)).toEqual({ "city", "meadows" })
		expect(MapRoute.path("duskwood", "city", nil, true)).toEqual({ "duskwood", "city" })
		local exit = assert(MapRoute.nextExit("city", "meadows", nil, true))
		expect({ exit.kind, exit.id, exit.target }).toEqual({ "way", "city_meadows", "meadows" })
		-- the way out stands past the switch with its hysteresis: walking there changes the map
		local geo = assert(WorldRegions.way("city_meadows", true))
		expect(WorldRegions.mapAt(exit.x, exit.z, "city", true)).toBe("meadows")
		local back = assert(MapRoute.nextExit("meadows", "city", nil, true))
		expect(back.id).toBe("city_meadows")
		expect(WorldRegions.mapAt(back.x + 1608, back.z, "meadows", true)).toBe("city")
		-- the route lists the way's bends from the gate on, then the way out and the same point on the next map
		local route =
			assert(MapRoute.route({ map = "city", x = 0, z = 0 }, { map = "meadows", x = 0, z = 0 }, nil, true))
		expect(route[2]).toEqual({ map = "city", x = geo.pts[1][1], z = geo.pts[1][2] })
		local outAt = 0
		for i, point in route do
			if point.exit then
				outAt = i
			end
		end
		expect(route[outAt + 1].map).toBe("meadows")
		expect(route[outAt + 1].x + 1608).toBeNear(route[outAt].x, 0.001)
		expect(MapRoute.length(route)).toBeBetween(1608 - 100, 1608 + 600)
		-- the live layout keeps the portals
		local live = assert(MapRoute.nextExit("city", "meadows", nil, false))
		expect(live.kind).toBe("gate")
	end)
end)
