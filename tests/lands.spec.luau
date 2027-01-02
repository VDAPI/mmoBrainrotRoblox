--!strict
-- Open world S4: the lands (Data/Lands) — Mill Vale, the Meadows' ground south of the city behind Brama Młyńska
-- (Logic/LandTerrain, Logic/LandGen, World/LandWriter; the ring of lands round the city: tests/lakidookola.spec):
--   * the land's square overlaps no map's square under the prototype and exists only with it,
--   * its ground meets the city's and the Meadows' at the seams, the Mill Road's way crosses the city's edge at the
--     land's height and runs on walkable along the land's road,
--   * the river leaves the city at Krata Rzeczna and runs on to the village (water all the way, never rising), no
--     road crosses it between the city and the village, every crossing has its bridge or ford,
--   * the world's rules see the land as the Meadows' (WorldRegions, WorldFiller), the builds fit the part budget,
--     the names are in both languages and the late build writes it.

local fs = require("@lune/fs")

local LandGen = require("../src/shared/Logic/LandGen")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Test = require("./Test")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local TownWays = require("../src/shared/Logic/TownWays")
local WorldFiller = require("../src/shared/Logic/WorldFiller")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldRegions = require("../src/shared/Logic/WorldRegions")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local SEAM = 2.5 -- studs: the two grounds meet within this where they touch
local MAX_SLOPE = 35 -- degrees over STRIDE studs: the roads stay walkable
local STRIDE = 8
-- server parts of a land's builds (shell + detail, the trees' shells). Owner 2026-12-17: +1200 for the farmland
-- between the seam and the village (Logic/FarmBuild's lean set: ~100 strips, hedges, 2 hamlets, a farmstead; its
-- oaks, wells, carts and haystacks are kit models counted by their stand-in pieces), docs/DECYZJE.md
local PART_BUDGET = 4200

local land = assert(Lands.get("millvale"), "Data/Lands has millvale")
local L = assert(LandTerrain.get("millvale"))
local data = LandTerrain.data("millvale")

-- The city's ground in world studs with the ways' cuttings (TownTerrain bakes them in only with the switch on).
local CUTS = TownWays.cuts(true)
-- (owner 2026-12-17: the open world's ground, its south edge open onto Mill Vale's fields, Logic/TownTerrain)
local function cityHeight(x: number, z: number): number
	local h = TownTerrain.openHeight(x, z)
	for _, cut in CUTS do
		h = TownWays.apply(cut, x, z, h, math.huge, 0)
	end
	return math.max(h, TownTerrain.WATER_LEVEL)
end

-- The land's floor in world studs (the water's surface where a road fords a stream).
local function landFloor(x: number, z: number): number
	local lx, lz = x - land.x, z - land.z
	return math.max(L.height(lx, lz), L.water(lx, lz) or -math.huge)
end

local function landWays(): { WorldWays.Way }
	local out = {}
	for _, way in WorldWays do
		if way.land == "millvale" then
			table.insert(out, way)
		end
	end
	return out
end

-- Points every `step` studs along a polyline of { x, z } pairs (flat list).
local function along(pts: { number }, step: number): { { number } }
	local out = {}
	for i = 1, #pts - 3, 2 do
		local ax, az, bx, bz = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
		local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
		local n = math.max(1, math.ceil(len / step))
		for k = 0, n - 1 do
			local t = k / n
			table.insert(out, { ax + (bx - ax) * t, az + (bz - az) * t })
		end
	end
	table.insert(out, { pts[#pts - 1], pts[#pts] })
	return out
end

local function flat(pts: { { number } }): { number }
	local out = {}
	for _, p in pts do
		table.insert(out, p[1])
		table.insert(out, p[2])
	end
	return out
end

local function slopeProblem(pts: { { number } }, height: (x: number, z: number) -> number, what: string): string?
	local samples = along(flat(pts), STRIDE)
	for i = 1, #samples - 1 do
		local a, b = samples[i], samples[i + 1]
		local run = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		if run > 0.5 then
			local deg = math.deg(math.atan(math.abs(height(b[1], b[2]) - height(a[1], a[2])) / run))
			if deg > MAX_SLOPE then
				return `{what}: slope {math.floor(deg)}° at ({math.floor(a[1])}, {math.floor(a[2])})`
			end
		end
	end
	return nil
end

describe("Open world S4: the land's place", function()
	it("Mill Vale is the Meadows' land and exists only with the prototype", function()
		expect(land.map).toBe("meadows")
		expect(#Lands.active(false)).toBe(0)
		expect(#Lands.active(true) >= 1).toBe(true)
		expect(Lands.mapOf("millvale")).toBe("meadows")
		expect(Lands.mapOf("city")).toBe("city")
		expect((assert(Lands.at(land.x, land.z, true))).id).toBe("millvale")
		expect(Lands.at(land.x, land.z, false)).toBeNil()
		expect(Maps.get("millvale")).toBeNil() -- no map of its own: no new map id anywhere
	end)

	it("its square overlaps no map's square under the prototype and touches the city's south edge", function()
		for id, def in Maps.byId do
			local at = WorldLayout.offset(id, true) or { x = def.offset.x, z = def.offset.z }
			local hx, hz = def.size.x / 2, def.size.z / 2
			local overlap = math.min(at.x + hx, land.x + land.hx) - math.max(at.x - hx, land.x - land.hx) > 0
				and math.min(at.z + hz, land.z + land.hz) - math.max(at.z - hz, land.z - land.hz) > 0
			expect({ id, overlap }).toEqual({ id, false })
		end
		local city = assert(Maps.get("city"))
		expect(land.z - land.hz).toBe(city.size.z / 2)
		local seams = {}
		for _, s in L.seams do
			seams[s.map] = s
		end
		expect(seams.city ~= nil).toBe(true)
		expect(seams.meadows ~= nil).toBe(true)
	end)
end)

describe("Open world S4: the seams", function()
	it("the land's ground meets the city's all along the city's south edge", function()
		local edge = assert(Maps.get("city")).size.z / 2
		for x = -596, 596, 8 do
			local c = cityHeight(x, edge - 1)
			local g = landFloor(x, edge + 1)
			if math.abs(c - g) > SEAM + 3 then
				error(`step at x {x}: city {math.floor(c * 10) / 10}, land {math.floor(g * 10) / 10}`)
			end
		end
	end)

	it("the land's ground meets the Meadows' along their shared edge", function()
		local at = assert(WorldLayout.offset("meadows", true))
		local mx = at.x - MeadowsTerrain.HALF
		local top = at.z + MeadowsTerrain.HALF
		-- past the city's corner (where the three squares meet the city's seam wins, as the city's own east edge
		-- meets the Meadows' rim)
		for z = land.z - land.hz + LandTerrain.SEAM, top - 8, 16 do
			local m = MeadowsTerrain.height(mx + 2 - at.x, z - at.z)
			local g = L.worldHeight(mx - 1, z)
			if math.abs(m - g) > SEAM + 3 then
				error(`step at z {z}: meadows {math.floor(m)}, land {math.floor(g)}`)
			end
		end
	end)

	it("the Mill Road's way crosses the city's edge at the land's height and stays walkable onto the road", function()
		local ways = landWays()
		expect(#ways).toBe(1)
		local edge = assert(Maps.get("city")).size.z / 2
		local roads = { brama_mlynska = 1 }
		for _, way in ways do
			expect(way.from).toBe("city")
			expect(way.to).toBe("meadows")
			expect(way.minLevel ~= nil).toBe(true)
			-- the crossing of the edge
			local cx: number? = nil
			for i = 1, #way.pts - 1 do
				local a, b = way.pts[i], way.pts[i + 1]
				if (a[2] - edge) * (b[2] - edge) <= 0 and a[2] ~= b[2] then
					cx = a[1] + (b[1] - a[1]) * (edge - a[2]) / (b[2] - a[2])
				end
			end
			local x = assert(cx, `{way.id} never crosses the city's south edge`)
			local c, g = cityHeight(x, edge - 1), landFloor(x, edge + 1)
			if math.abs(c - g) > SEAM then
				error(`{way.id}: seam step at x {math.floor(x)}: city {c}, land {g}`)
			end
			expect(math.abs(g - way.seamY) < SEAM).toBe(true)
			-- the city's cutting up to the edge (from past the gate's drawbridge over the moat), the land's road on
			local cityPts = {}
			for i, p in way.pts do
				if p[2] <= edge and i > 1 then
					table.insert(cityPts, p)
				end
			end
			local problem = slopeProblem(cityPts, cityHeight, `{way.id} (city)`)
			if problem then
				error(problem)
			end
			local road = data.areas.roads[roads[way.id]].points
			local landPts = {}
			for i = 1, #road - 1, 2 do
				table.insert(landPts, { road[i] + land.x, road[i + 1] + land.z })
			end
			problem = slopeProblem(landPts, landFloor, `{way.id} (land road {roads[way.id]})`)
			if problem then
				error(problem)
			end
			-- the land's road starts where the way leaves the city
			local first = landPts[1]
			expect(math.abs(first[1] - x) < way.half).toBe(true)
		end
	end)

	it("every road of the land is walkable", function()
		for i, road in data.areas.roads do
			local pts = {}
			for k = 1, #road.points - 1, 2 do
				table.insert(pts, { road.points[k] + land.x, road.points[k + 1] + land.z })
			end
			local problem = slopeProblem(pts, landFloor, `road {i}`)
			if problem then
				error(problem)
			end
		end
	end)
end)

describe("Open world S4: the river", function()
	local river = data.areas.streams[1].points

	it("leaves the city at Krata Rzeczna with water at the city's level", function()
		local x = river[1] + land.x
		expect(math.abs(x - 125) < 40).toBe(true) -- Krata Rzeczna (+125, +470) runs on south to the edge
		local edge = assert(Maps.get("city")).size.z / 2
		local level = L.water(x - land.x, edge + 2 - land.z)
		expect(level ~= nil).toBe(true)
		expect(math.abs((level :: number) - TownTerrain.WATER_LEVEL) < 1).toBe(true)
	end)

	it("runs as water all the way to the village and its pond, never rising", function()
		local last = math.huge
		local dry = 0
		for _, p in along(river, 8) do
			local level = L.water(p[1], p[2])
			if not level then
				dry += 1
			else
				expect(level <= last + 0.05).toBe(true)
				last = level
			end
		end
		expect(dry).toBe(0)
		-- it passes the village
		local v = data.sites.village
		local near = math.huge
		for _, p in along(river, 8) do
			near = math.min(near, math.sqrt((p[1] - v.x) ^ 2 + (p[2] - v.z) ^ 2))
		end
		expect(near < 200).toBe(true)
	end)

	it("no road crosses it between the city and the village: the one bridge is the village's", function()
		local roadsOver = {}
		for _, c in L.T.crossings() do
			if c.stream == 1 then
				table.insert(roadsOver, c.road)
				expect(c.kind).toBe("wood")
			end
		end
		expect(roadsOver).toEqual({ 5 })
		-- the Mill Road, the Wolf Road and the smugglers' trail never reach the river's banks
		local bank = data.areas.streams[1].bank
		for _, r in { 1, 2, 3, 4 } do
			for _, p in along(data.areas.roads[r].points, 4) do
				local _, info = L.T.sample(p[1], p[2])
				if info.stream == 1 and info.streamD < bank then
					error(`road {r} runs into the river at ({math.floor(p[1])}, {math.floor(p[2])})`)
				end
			end
		end
	end)
end)

describe("Open world S4: the builds", function()
	local gen = assert(LandGen.get("millvale"))

	it("every crossing has its bridge or ford", function()
		local bridges = {}
		for _, b in gen.builds do
			if b.tag == "bridge" then
				table.insert(bridges, b)
			end
		end
		for _, c in L.T.crossings() do
			local found = false
			for _, b in bridges do
				if math.abs(b.at.x - c.x) < 8 and math.abs(b.at.z - c.z) < 8 then
					found = true
				end
			end
			expect({ c.x, c.z, found }).toEqual({ c.x, c.z, true })
		end
	end)

	it("the village, the mill, the hills and Krucze Pole stand, within the part budget", function()
		local names = {}
		local cottages = 0
		for _, b in gen.builds do
			names[b.name] = true
			if string.find(b.name, "VillageCottage", 1, true) then
				cottages += 1
			end
		end
		expect(cottages).toBe(7)
		for _, name in
			{
				"VillageGreen",
				"Watermill",
				"MillWheel",
				"Shrine",
				"StoneCircle",
				"WolfDen",
				"SmugglersCairn",
				"CrowField",
				"BurntMill",
				"CrowStubble",
				"AbandonedCart",
				"Watchtower",
				"WoodcutterHut",
				"FisherHut",
				"Jetty",
			}
		do
			expect({ name, names[name] == true }).toEqual({ name, true })
		end
		expect(#gen.trees > 150).toBe(true)
		expect(gen.parts < PART_BUDGET).toBe(true)
		-- the wheel turns in the river's water
		for _, b in gen.builds do
			if b.name == "MillWheel" then
				expect(L.water(b.at.x, b.at.z) ~= nil).toBe(true)
			end
		end
	end)

	it("no house stands on a road or in the water", function()
		for _, b in gen.builds do
			if b.tag == "home" then
				expect({ b.name, L.T.roadDistance(b.at.x, b.at.z) > 6 }).toEqual({ b.name, true })
				expect({ b.name, L.isWater(b.at.x, b.at.z) }).toEqual({ b.name, false })
			end
		end
	end)

	it("signs stand by the roads, zones lie inside the land", function()
		expect(#gen.signs >= 3).toBe(true)
		for _, s in gen.signs do
			local rd = L.T.roadDistance(s.x, s.z)
			expect({ s.nameKey, rd >= 2 and rd <= 7 }).toEqual({ s.nameKey, true })
		end
		for _, z in gen.zones do
			local r = z.rect
			expect(r[1] >= -land.hx and r[3] <= land.hx and r[2] >= -land.hz and r[4] <= land.hz).toBe(true)
		end
	end)
end)

describe("Open world S4: the world's rules", function()
	it(
		"WorldRegions places a player in the land on the Meadows, and on the city south of its edge no longer",
		function()
			local v = data.sites.village
			local x, z = v.x + land.x, v.z + land.z
			expect(WorldRegions.locate(x, z, "city", true).map).toBe("meadows")
			expect(WorldRegions.locate(x, z, "meadows", true).map).toBe("meadows")
			expect(WorldRegions.belongs("meadows", x, z, true)).toBe(true)
			expect(WorldRegions.covered(x, z, "city", 0, true)).toBe(true)
			-- deep in the city it stays the city
			expect(WorldRegions.locate(0, 0, "city", true).map).toBe("city")
			-- the minimap's squares stay the maps' own
			for _, sq in WorldRegions.squares(true) do
				expect(sq.id ~= "millvale").toBe(true)
			end
		end
	)

	it("WorldFiller treats the land as written ground (no filler mountain over it)", function()
		local found = false
		for _, r in WorldFiller.written(true) do
			if r.id == "millvale" then
				found = true
			end
		end
		expect(found).toBe(true)
		expect(WorldFiller.classify(land.x, land.z, true)).toBe("map")
		-- the land ways' corridor is the land itself: no filler corridor along them
		expect(WorldFiller.nearWay(-546, 300, true, 0)).toBe(false)
	end)

	it("the names are in both languages and the late build writes the land", function()
		local pl = require("../src/shared/Data/Localization/pl") :: { [string]: string }
		local en = require("../src/shared/Data/Localization/en") :: { [string]: string }
		local gen = assert(LandGen.get("millvale"))
		local keys = { land.nameKey }
		for _, z in gen.zones do
			table.insert(keys, z.nameKey)
		end
		for _, s in gen.signs do
			table.insert(keys, s.nameKey)
		end
		for _, k in keys do
			expect({ k, pl[k] ~= nil, en[k] ~= nil }).toEqual({ k, true, true })
		end
		local builder = fs.readFile("src/server/World/WorldBuilder.luau")
		expect(string.find(builder, "LandWriter.write(land, root, Steps.pause)", 1, true) ~= nil).toBe(true)
	end)
end)

describe("Open world S4: the map's height function", function()
	it("MapTerrain reads the land's ground on the land (fall rescue, click-to-walk)", function()
		local MapTerrain = require("../src/shared/Logic/MapTerrain")
		local at = assert(Maps.origin("meadows"))
		local v = data.sites.village
		local wx, wz = v.x + land.x, v.z + land.z
		-- (2026-12-17, one world: the land's own ground, not the Meadows' function)
		expect(MapTerrain.height("meadows", wx - at.x, wz - at.z)).toBe(L.height(v.x, v.z))
		local src = fs.readFile("src/shared/Logic/MapTerrain.luau")
		expect(string.find(src, "local land, lx, lz = landAt(mapId, x, z)", 1, true) ~= nil).toBe(true)
		-- 2026-12-22: walkable too: the village green, never the river
		expect(MapTerrain.walkable("meadows", wx - at.x, wz - at.z, 6)).toBe(true)
		expect(MapTerrain.walkable("meadows", -50 + land.x - at.x, -280 + land.z - at.z)).toBe(false)
	end)
end)

describe("The seam between a region and its own land (bug 212)", function()
	it("has no invisible wall across ground that is open on both sides", function()
		local WorldSeam = require("../src/shared/Logic/WorldSeam")
		local REACH = 40 -- studs walked to each side of the seam
		local pairsOf =
			{ { "duskwood", "oldwood", -1 }, { "ashen", "emberlands", 1 }, { "frostpeak", "rimewilds", -1 } }
		for _, p in pairsOf do
			local mapId, landId, side = p[1] :: string, p[2] :: string, p[3] :: number
			local square = assert(WorldSeam.square(mapId))
			local own = assert(Lands.get(landId))
			local regionRim = (assert(RegionTerrain.get(mapId)) :: any).rim
			local landRim = (LandTerrain.get(landId) :: any).T.rim :: any
			local walls: { { number } } = {}
			local function add(id: string, segments: { { number } }, ox: number, oz: number)
				for _, s in WorldSeam.clipWalls(id, segments) do
					table.insert(walls, { s[1] + ox, s[2] + oz, s[3] + ox, s[4] + oz })
				end
			end
			add(mapId, regionRim.walls(), square.x, square.z)
			add(landId, landRim.walls(), own.x, own.z)
			local seam = square.x + side * square.hx
			local open, blocked = 0, 0
			for z = square.z - square.hz, square.z + square.hz, 8 do
				local free = regionRim.signed(seam - square.x, z - square.z) < -REACH
					and landRim.signed(seam - own.x, z - own.z) < -REACH
				if free then
					open += 1
					for _, w in walls do
						-- the wall crosses the line z within reach of the seam
						if (w[2] - z) * (w[4] - z) <= 0 and w[2] ~= w[4] then
							local x = w[1] + (w[3] - w[1]) * (z - w[2]) / (w[4] - w[2])
							if math.abs(x - seam) < 200 then
								blocked += 1
								break
							end
						end
					end
				end
			end
			expect({ mapId, open > 50, blocked }).toEqual({ mapId, true, 0 })
		end
		-- the region writer clips every region's walls (an option only the coast set closed the three seams)
		local writer = fs.readFile("src/server/World/RegionLayout.luau")
		expect(string.find(writer, "\n\t\tsegments = WorldSeam.clipWalls(mapId, segments)", 1, true) ~= nil).toBe(true)
	end)
end)

describe("The lands' closing walls (2026-12-25)", function()
	it("each reaches from one rim's invisible wall to another's", function()
		local WorldSeam = require("../src/shared/Logic/WorldSeam")
		-- the ends of every written rim wall, in the world
		local ends: { { number } } = {}
		local function add(id: string, segments: { { number } }, ox: number, oz: number)
			for _, s in WorldSeam.clipWalls(id, segments) do
				table.insert(ends, { s[1] + ox, s[2] + oz })
				table.insert(ends, { s[3] + ox, s[4] + oz })
			end
		end
		for _, l in Lands.list do
			add(l.id, ((LandTerrain.get(l.id) :: any).T.rim :: any).walls(), l.x, l.z)
		end
		local o = assert(Maps.origin("meadows"))
		add("meadows", (MeadowsTerrain :: any).rim.walls(), o.x, o.z)
		local n = 0
		for _, c in Lands.closing do
			expect(#Lands.closingWalls(c.land) >= #c.points - 1).toBe(true)
			for _, p in { c.points[1], c.points[#c.points] } do
				local best = math.huge
				for _, e in ends do
					best = math.min(best, math.sqrt((e[1] - p[1]) ^ 2 + (e[2] - p[2]) ^ 2))
				end
				expect({ c.land, best < 3 }).toEqual({ c.land, true })
				n += 1
			end
		end
		expect(n).toBe(6)
		local writer = fs.readFile("src/server/World/LandWriter.luau")
		expect(string.find(writer, "Build.rimWalls(ctx, Lands.closingWalls(land.id))", 1, true) ~= nil).toBe(true)
	end)
end)
