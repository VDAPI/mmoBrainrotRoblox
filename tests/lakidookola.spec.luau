--!strict
-- Owner 2026-12-17 ("Szepczące Łąki should be all around the city ... e.g. the river suddenly ends halfway"): the
-- Meadows' lands ring the city (Data/Lands: Podgórze north, Owcze Pastwiska west, Mill Vale south; the Meadows'
-- own square east). With the open world:
--   * every side of the city's square opens onto a land or the Meadows, the lands overlap no map's square and no
--     other land, and their grounds meet the city's and each other's along the shared edges,
--   * the river is water all the way: from the pool under the White Cascade (Podgórze) through the city's channel
--     (Wodna Brama to Krata Rzeczna) through Mill Vale into Młyński Staw and out of its outflow's cleft past the
--     land's edge (towards the coast), never rising,
--   * no stream of a land or of the Meadows ends without a sink (a lake, another stream, a waterfall's pool, the
--     city's channel or past the land's edge),
--   * every open gate's way leads walkable onto a land's road, and every land road is walkable,
--   * the smugglers' tunnel keeps its rock cover where it runs under Podgórze, the builds fit their part budgets.

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local CityGround = require("../src/shared/Logic/CityGround")
local Combat = require("../src/shared/Data/Combat")
local Farmland = require("../src/shared/Logic/Farmland")
local FieldWatch = require("../src/shared/Logic/FieldWatch")
local LandGen = require("../src/shared/Logic/LandGen")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local MapRim = require("../src/shared/Logic/MapRim")
local MeadowsShape = require("../src/shared/Data/Terrain/meadows")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local TunnelWay = require("../src/shared/Logic/TunnelWay")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local SEAM = 5.5 -- studs: two grounds meet within this along a shared edge (as tests/lands.spec)
local MAX_SLOPE = 35 -- degrees over STRIDE studs: a road stays walkable
local STRIDE = 8
local PART_BUDGET = 3000 -- server parts of a ring land's builds (Owcze Pastwiska, Podgórze)
local RING = { "sheepdowns", "foothills" }

local CITY_HALF = assert(Maps.get("city")).size.x / 2
local cityGround = CityGround.open()
local MEADOWS = assert(WorldLayout.offset("meadows", true))
local MHALF = MeadowsTerrain.HALF
local MEADOWS_ROADS = require("../src/shared/Data/Areas/meadows").roads

local function landAt(x: number, z: number): (Lands.Land?, LandTerrain.Land?)
	local land = Lands.at(x, z, true)
	if not land then
		return nil, nil
	end
	return land, LandTerrain.get(land.id)
end

-- The floor a walker stands on (world studs): a land's ground (the water's surface over a ford), the city's.
local function floorAt(x: number, z: number): number?
	local land, L = landAt(x, z)
	if land and L then
		local lx, lz = x - land.x, z - land.z
		return math.max(L.height(lx, lz), L.water(lx, lz) or -math.huge)
	end
	if math.abs(x) <= CITY_HALF and math.abs(z) <= CITY_HALF then
		return math.max(cityGround(x, z), TownTerrain.WATER_LEVEL)
	end
	if math.abs(x - MEADOWS.x) <= MHALF and math.abs(z - MEADOWS.z) <= MHALF then
		return MeadowsTerrain.height(x - MEADOWS.x, z - MEADOWS.z)
	end
	return nil
end

-- Points every `step` studs along a polyline of { x, z } points.
local function along(pts: { { number } }, step: number): { { number } }
	local out = {}
	for i = 1, #pts - 1 do
		local a, b = pts[i], pts[i + 1]
		local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		local n = math.max(1, math.ceil(len / step))
		for k = 0, n - 1 do
			local t = k / n
			table.insert(out, { a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t })
		end
	end
	table.insert(out, pts[#pts])
	return out
end

-- A flat { x, z, x, z ... } list of land-relative points as world { x, z } points.
local function worldPts(flat: { number }, land: Lands.Land): { { number } }
	local out = {}
	for i = 1, #flat - 1, 2 do
		table.insert(out, { flat[i] + land.x, flat[i + 1] + land.z })
	end
	return out
end

local function slopeProblem(pts: { { number } }, what: string): string?
	local samples = along(pts, STRIDE)
	for i = 1, #samples - 1 do
		local a, b = samples[i], samples[i + 1]
		local ha, hb = floorAt(a[1], a[2]), floorAt(b[1], b[2])
		local run = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		if ha and hb and run > 0.5 then
			local deg = math.deg(math.atan(math.abs(hb - ha) / run))
			if deg > MAX_SLOPE then
				return `{what}: slope {math.floor(deg)}° at ({math.floor(a[1])}, {math.floor(a[2])})`
			end
		end
	end
	return nil
end

local function overlap(ax: number, az: number, ahx: number, ahz: number, b: { [string]: number }): boolean
	return math.min(ax + ahx, b.x + b.hx) - math.max(ax - ahx, b.x - b.hx) > 0
		and math.min(az + ahz, b.z + b.hz) - math.max(az - ahz, b.z - b.hz) > 0
end

describe("Szepczące Łąki round the city: the lands", function()
	it("every side of the city's square opens onto a land or the Meadows", function()
		local sides = TownTerrain.openSides(true)
		expect({ sides.north, sides.south, sides.east, sides.west }).toEqual({ true, true, true, true })
		local out = CITY_HALF + 20
		for t = -CITY_HALF - 16, CITY_HALF + 16, 16 do
			for _, p in { { t, -out }, { t, out }, { -out, t }, { out, t } } do
				local inMeadows = math.abs(p[1] - MEADOWS.x) <= MHALF and math.abs(p[2] - MEADOWS.z) <= MHALF
				if not (Lands.at(p[1], p[2], true) or inMeadows) then
					error(`nothing open past the city's edge at ({p[1]}, {p[2]})`)
				end
			end
		end
	end)

	it("no land overlaps a map's square or another land, and each one touches the city's square", function()
		local lands = Lands.active(true)
		-- (2026-12-25: with the lands of the other maps, which touch their own squares)
		expect(#lands).toBe(7)
		for i, land in lands do
			for id, def in Maps.byId do
				local at = WorldLayout.offset(id, true) or { x = def.offset.x, z = def.offset.z }
				local sq = { x = at.x, z = at.z, hx = def.size.x / 2, hz = def.size.z / 2 }
				expect({ land.id, id, overlap(land.x, land.z, land.hx, land.hz, sq) }).toEqual({ land.id, id, false })
			end
			for k = i + 1, #lands do
				local other = lands[k]
				local sq = { x = other.x, z = other.z, hx = other.hx, hz = other.hz }
				expect({ land.id, other.id, overlap(land.x, land.z, land.hx, land.hz, sq) }).toEqual({
					land.id,
					other.id,
					false,
				})
			end
			if land.map ~= "meadows" then
				continue -- (2026-12-25: another map's land lies by that map's square: tests/oldwood.spec)
			end
			local touches = math.abs(math.abs(land.x) - land.hx - CITY_HALF) < 1e-6
				or math.abs(math.abs(land.z) - land.hz - CITY_HALF) < 1e-6
				-- (2026-12-25: Zbójecki Kanion lies south of the Meadows' own square: tests/banditlands.spec)
				or land.id == "banditlands"
			expect({ land.id, touches }).toEqual({ land.id, true })
			expect(Lands.mapOf(land.id)).toBe("meadows")
		end
	end)

	it("the grounds meet along every shared edge: city and lands, land and land, land and Meadows", function()
		local function check(what: string, a: (number) -> (number, number), b: (number) -> (number, number), lo, hi)
			for t = lo, hi, 8 do
				local ax, az = a(t)
				local bx, bz = b(t)
				local ha, hb = floorAt(ax, az), floorAt(bx, bz)
				if not ha or not hb or math.abs(ha - hb) > SEAM then
					error(`{what}: step at {t}: {ha} / {hb}`)
				end
			end
		end
		local c = CITY_HALF
		-- city north / Podgórze, city west / Owcze Pastwiska (the corners stay to the city's seam)
		check("city-north", function(t)
			return t, -c + 1
		end, function(t)
			return t, -c - 1
		end, -c + 8, c - 8)
		check("city-west", function(t)
			return -c + 1, t
		end, function(t)
			return -c - 1, t
		end, -c + 8, c - 8)
		-- Podgórze / Owcze Pastwiska (x -600, z -976..-600), Owcze Pastwiska / Mill Vale (z 600, x -1000..-600): the
		-- later land takes the earlier one's last column (2 studs in, Logic/LandTerrain; on the rims' cliffs too)
		check("foothills-sheepdowns", function(t)
			return -c + 1, t
		end, function(t)
			return -c - 2, t
		end, -968, -c - 8)
		check("sheepdowns-millvale", function(t)
			return t, c - 1
		end, function(t)
			return t, c + 2
		end, -992, -c - 8)
		-- Podgórze / the Meadows' west edge (the Meadows' own ground)
		local foothills = assert(LandTerrain.get("foothills"))
		local mx = MEADOWS.x - MHALF
		for z = -960, -c - 104, 8 do
			local m = MeadowsTerrain.height(mx + 1 - MEADOWS.x, z - MEADOWS.z)
			local g = foothills.worldHeight(mx - 1, z)
			if math.abs(m - g) > SEAM then
				error(`foothills-meadows: step at z {z}: meadows {m}, land {g}`)
			end
		end
	end)
end)

describe("Szepczące Łąki round the city: the river", function()
	local fh = assert(Lands.get("foothills"))
	local mv = assert(Lands.get("millvale"))
	local FH = assert(LandTerrain.get("foothills"))
	local MV = assert(LandTerrain.get("millvale"))
	local fhData = LandTerrain.data("foothills")
	local mvData = LandTerrain.data("millvale")

	local function streamOf(data: any, id: string): any
		for _, s in data.areas.streams do
			if s.id == id then
				return s
			end
		end
		error("no stream " .. id)
	end

	-- The water's level at a world point on the course, or nil when it is dry there.
	local function levelAt(x: number, z: number): number?
		local land, L = landAt(x, z)
		if land and L then
			return L.water(x - land.x, z - land.z)
		end
		if math.abs(x) <= CITY_HALF and math.abs(z) <= CITY_HALF then
			local _, ratio = TownTerrain.water(x, z)
			return if ratio < 1 then Town.city.terrain.river.water else nil
		end
		return nil
	end

	local function nearCourse(pts: { { number } }, x: number, z: number): number
		local best = math.huge
		for _, p in along(pts, 2) do
			best = math.min(best, math.sqrt((p[1] - x) ^ 2 + (p[2] - z) ^ 2))
		end
		return best
	end

	it("joins up: Podgórze's river ends in the city's channel, the city's runs on into Mill Vale's", function()
		local up = streamOf(fhData, "river")
		expect(up.into).toBe("city")
		local cityPts = Town.city.terrain.river.pts
		local last = worldPts(up.points, fh)
		local a = last[#last]
		expect(nearCourse(cityPts, a[1], a[2]) < 6).toBe(true)
		local down = worldPts(streamOf(mvData, "river").points, mv)
		expect(nearCourse(cityPts, down[1][1], down[1][2]) < 8).toBe(true)
	end)

	it("is water all the way from the cascade's pool to past Mill Vale's edge, never rising", function()
		-- the course in pieces (the city's main course crosses the Mage's Rock in its pool: its channels instead)
		local pieces: { { { number } } } = {}
		local function add(pts: { { number } })
			table.insert(pieces, pts)
		end
		-- the pool under the cascade, the river to the city's edge
		add(worldPts(streamOf(fhData, "river").points, fh))
		-- the city's channels: Wodna Brama's inflow, (the Mage's Pool), north, the west arm, south to Krata Rzeczna
		for _, id in { "inflow", "north", "westArm", "south" } do
			for _, ch in Town.city.terrain.river.channels do
				if ch.id == id then
					add(ch.pts)
				end
			end
		end
		-- Mill Vale: the river to Młyński Staw, across the pond, the outflow's cleft
		add(worldPts(streamOf(mvData, "river").points, mv))
		add(worldPts(streamOf(mvData, "outflow").points, mv))
		local last = math.huge
		local dry = {}
		local outside = 0
		local course: { { number } } = {}
		for _, piece in pieces do
			for _, p in along(piece, 6) do
				table.insert(course, p)
			end
		end
		for _, p in course do
			if not Lands.at(p[1], p[2], true) and not (math.abs(p[1]) <= CITY_HALF and math.abs(p[2]) <= CITY_HALF) then
				outside += 1 -- past Mill Vale's south edge: off towards the coast
				continue
			end
			local level = levelAt(p[1], p[2])
			if not level then
				table.insert(dry, `({math.floor(p[1])}, {math.floor(p[2])})`)
			else
				if level > last + 0.05 then
					error(`the river rises at ({math.floor(p[1])}, {math.floor(p[2])}): {last} -> {level}`)
				end
				last = level
			end
		end
		expect(table.concat(dry, " ")).toBe("")
		expect(outside > 0).toBe(true)
		expect(last <= 0.05).toBe(true)
	end)

	it("falls as the White Cascade into the pool: the brook's lip over the pool, a waterfall build", function()
		local brook = streamOf(fhData, "cascadeBrook")
		expect(brook.into).toBe("fall")
		local lx, lz = brook.points[#brook.points - 1], brook.points[#brook.points]
		local pool = fhData.areas.lakes[1]
		expect(math.sqrt((lx - pool.x) ^ 2 + (lz - pool.z) ^ 2) < pool.r + 16).toBe(true)
		local found = false
		for _, b in assert(LandGen.get("foothills")).builds do
			if b.tag == "waterfall" or string.find(b.name, "Waterfall", 1, true) then
				found = true
			end
		end
		expect(found).toBe(true)
		-- the water stands in the pool, at the river's level
		expect(FH.water(pool.x, pool.z) ~= nil).toBe(true)
		expect(MV.water(mvData.areas.lakes[1].x, mvData.areas.lakes[1].z) ~= nil).toBe(true)
	end)
end)

describe("Szepczące Łąki round the city: every water has a sink", function()
	local function nearPolyline(flat: { number }, x: number, z: number, r: number): boolean
		for i = 1, #flat - 1, 2 do
			if (flat[i] - x) ^ 2 + (flat[i + 1] - z) ^ 2 < r * r then
				return true
			end
		end
		for _, p in
			along(
				(function()
					local out = {}
					for i = 1, #flat - 1, 2 do
						table.insert(out, { flat[i], flat[i + 1] })
					end
					return out
				end)(),
				4
			)
		do
			if (p[1] - x) ^ 2 + (p[2] - z) ^ 2 < r * r then
				return true
			end
		end
		return false
	end

	-- `hx`, `hz`: the rectangle the streams' points are given in (a land's, or the Meadows' square)
	local function checkStreams(what: string, areas: any, hx: number, hz: number)
		for i, s in areas.streams or {} do
			local n = #s.points
			local x, z = s.points[n - 1], s.points[n]
			local into = s.into
			local ok = false
			if into == "lake" then
				for _, l in areas.lakes do
					if math.sqrt((x - l.x) ^ 2 + (z - l.z) ^ 2) <= l.r + 10 then
						ok = true
					end
				end
			elseif into == "fall" then
				-- a stream below the lip starts within reach (the waterfall's pool feeds it), or a lake takes it
				for k, o in areas.streams do
					if k ~= i and math.sqrt((x - o.points[1]) ^ 2 + (z - o.points[2]) ^ 2) < 60 then
						ok = true
					end
				end
				for _, l in areas.lakes do
					if math.sqrt((x - l.x) ^ 2 + (z - l.z) ^ 2) <= l.r + 20 then
						ok = true
					end
				end
			elseif into == "edge" or into == "city" then
				ok = math.abs(x) >= hx or math.abs(z) >= hz
			else
				local k = tonumber(string.match(into or "", "^stream:(%d+)$"))
				if k and areas.streams[k] and k ~= i then
					ok = nearPolyline(areas.streams[k].points, x, z, 24)
				end
			end
			if not ok then
				error(`{what}: stream {s.id or i} ends at ({x}, {z}) without a sink ({into})`)
			end
		end
	end

	it("in every land", function()
		for _, land in Lands.active(true) do
			checkStreams(land.id, LandTerrain.data(land.id).areas, land.hx, land.hz)
		end
	end)

	it("in the Meadows' own square", function()
		checkStreams("meadows", Areas.byMap.meadows, MHALF, MHALF)
	end)

	it("Podgórze's river runs into the city's channel past the land's south edge", function()
		local fh = assert(Lands.get("foothills"))
		for _, s in LandTerrain.data("foothills").areas.streams do
			if s.into == "city" then
				local z = s.points[#s.points] + fh.z
				expect(z >= -CITY_HALF).toBe(true)
			end
		end
	end)
end)

describe("Szepczące Łąki round the city: the gates and the roads", function()
	-- the land road each open gate's way runs onto (Data/Lands roads, by index)
	local ROADS = {
		wilczy_wawoz = { "foothills", 1 },
		brama_wilcza = { "sheepdowns", 1 },
		brama_mlynska = { "millvale", 1 },
	}
	local meadowsRim = MapRim.new(MeadowsShape.rim)

	it("every open gate's way leads walkable from past the drawbridge onto its land's road", function()
		local gates = 0
		for _, g in Town.city.gates do
			if not WorldLayout.gateOpen(g.id, true) then
				continue
			end
			local way: WorldWays.Way? = nil
			for _, w in WorldLayout.PROTO_WAYS do
				if w.gate == g.id then
					for _, ww in WorldWays do
						if ww.id == w.id then
							way = ww
						end
					end
				end
			end
			local wy = assert(way, `gate {g.id}: no way`)
			gates += 1
			if wy.id == "city_meadows" then
				continue -- onto the Meadows' own square: tests/worldseam
			end
			local pts: { { number } } = {}
			for i, p in wy.pts do
				-- from past the drawbridge to where the way reaches its land's road
				if i > 1 and floorAt(p[1], p[2]) then
					table.insert(pts, p)
				end
			end
			local problem = slopeProblem(pts, wy.id)
			if problem then
				error(problem)
			end
			local road
			if wy.id == "furtka_krolicza" then
				-- 2026-12-25: the postern's path runs onto the Meadows' own square: the road that starts at the seam
				for _, list in MEADOWS_ROADS do
					local p = list.points
					if p[1] == -MHALF and p[2] == 480 - MEADOWS.z then
						road = worldPts(p, MEADOWS :: any)
					end
				end
				road = assert(road, "no road of the Meadows at the postern's seam")
				local rest = slopeProblem(road, "the postern's path on the Meadows")
				if rest then
					error(rest)
				end
				-- through the open edge, dry, onto the Fisher's Haven's road (the last one)
				for _, p in along(road, 4) do
					local x, z = p[1] - MEADOWS.x, p[2] - MEADOWS.z
					expect({ x, z, meadowsRim.signed(x, z) < -20, MeadowsTerrain.isWater(x, z) }).toEqual({
						x,
						z,
						true,
						false,
					})
				end
				local haven = worldPts(MEADOWS_ROADS[#MEADOWS_ROADS].points, MEADOWS :: any)
				local near, e = math.huge, road[#road]
				for _, p in along(haven, 2) do
					near = math.min(near, math.sqrt((p[1] - e[1]) ^ 2 + (p[2] - e[2]) ^ 2))
				end
				expect(near < 5).toBe(true)
			else
				local r = assert(ROADS[wy.id], wy.id)
				local land = assert(Lands.get(r[1]))
				road = worldPts(LandTerrain.data(r[1]).areas.roads[r[2]].points, land)
			end
			-- the land's road starts by the way's crossing of the city's edge
			local near = math.huge
			for _, p in along(pts, 4) do
				if not (math.abs(p[1]) <= CITY_HALF and math.abs(p[2]) <= CITY_HALF) then
					near = math.min(near, math.sqrt((p[1] - road[1][1]) ^ 2 + (p[2] - road[1][2]) ^ 2))
				end
			end
			expect({ wy.id, near < wy.half + 30 }).toEqual({ wy.id, true })
		end
		expect(gates).toBe(5)
	end)

	it("every road of every ring land is walkable", function()
		for _, id in RING do
			local land = assert(Lands.get(id))
			for i, road in LandTerrain.data(id).areas.roads do
				local problem = slopeProblem(worldPts(road.points, land), `{id} road {i}`)
				if problem then
					error(problem)
				end
			end
		end
	end)

	it("the Shepherds' Road runs on into Mill Vale's Wolf Road and Podgórze's valley road", function()
		local sd = assert(Lands.get("sheepdowns"))
		local roads = LandTerrain.data("sheepdowns").areas.roads
		local function ends(id: string, k: number): { { number } }
			local land = assert(Lands.get(id))
			local p = worldPts(LandTerrain.data(id).areas.roads[k].points, land)
			return { p[1], p[#p] }
		end
		local south = worldPts(roads[2].points, sd)
		local north = worldPts(roads[3].points, sd)
		local wolf = ends("millvale", 2)[1]
		local valley = ends("foothills", 2)[1]
		local s, n = south[#south], north[#north]
		expect(math.sqrt((s[1] - wolf[1]) ^ 2 + (s[2] - wolf[2]) ^ 2) < 40).toBe(true)
		expect(math.sqrt((n[1] - valley[1]) ^ 2 + (n[2] - valley[2]) ^ 2) < 80).toBe(true)
	end)
end)

describe("Owcze Pastwiska: monsters all along the west side of the city (2026-12-25)", function()
	local sd = assert(Lands.get("sheepdowns"))
	local own = LandTerrain.data("sheepdowns")
	local area = own.areas.areas[1]
	local at = MEADOWS

	it("the ground runs from Duskwood's rim to the south hills, its groups with it", function()
		expect(area.id).toBe("meadows_sheepdowns")
		expect(area.rect[2] + sd.z < -880 and area.rect[4] + sd.z > 520).toBe(true)
		-- every 250 studs of it, north to south, holds groups
		local bands: { [number]: number } = {}
		for _, s in Spawns.byMap.meadows do
			if s.role and string.find(s.id, area.id, 1, true) then
				local band = (s.position.z - (area.rect[2] + sd.z)) // 250
				bands[band] = (bands[band] or 0) + 1
			end
		end
		for band = 0, 5 do
			expect({ band, (bands[band] or 0) >= 2 }).toEqual({ band, true })
		end
	end)

	it("no place a group may come back to lies within its leash of a field, by the hamlet or the main roads", function()
		local keep = Combat.leashMax + 20
		local places = 0
		local hamlet = own.sites.hamlet
		for x = area.rect[1] + 2, area.rect[3], 12 do
			for z = area.rect[2] + 2, area.rect[4], 12 do
				local wx, wz = x + sd.x, z + sd.z
				if AreaSpawns.placeOk(Areas.byMap.meadows, wx - at.x, wz - at.z) then
					places += 1
					expect({ wx, wz, FieldWatch.beltDistance(wx, wz, keep + 1) > keep }).toEqual({ wx, wz, true })
					expect({ wx, wz, (x - hamlet.x) ^ 2 + (z - hamlet.z) ^ 2 > 130 ^ 2 }).toEqual({ wx, wz, true })
					for i = 1, 3 do -- the Shepherds' Road, south to Mill Vale and north to Podgórze
						local road = own.areas.roads[i]
						local gap = AreaSpawns.nearRoad({ road }, x, z, 100)
						expect({ wx, wz, i, gap }).toEqual({ wx, wz, i, false })
					end
				end
			end
		end
		-- (about 144 square studs each: five times the ground of the wooded north alone)
		expect(places > 3500).toBe(true)
	end)

	it("the city's fields stay a belt between the walls and the Shepherds' Road", function()
		local strips = Farmland.strips("sheepdowns", true)
		expect(#strips >= 50).toBe(true)
		for _, s in strips do
			expect({ s.x, s.z, s.x + sd.x > -720 }).toEqual({ s.x, s.z, true })
		end
	end)
end)

describe("Szepczące Łąki round the city: builds and cover", function()
	it("the ring lands build within their part budget, every crossing with its bridge", function()
		for _, id in RING do
			local gen = assert(LandGen.get(id))
			local L = assert(LandTerrain.get(id))
			expect({ id, gen.parts < PART_BUDGET }).toEqual({ id, true })
			for _, c in L.T.crossings() do
				local found = false
				for _, b in gen.builds do
					if b.tag == "bridge" and math.abs(b.at.x - c.x) < 8 and math.abs(b.at.z - c.z) < 8 then
						found = true
					end
				end
				expect({ id, c.x, c.z, found }).toEqual({ id, c.x, c.z, true })
			end
			for _, b in gen.builds do
				if b.tag == "home" then
					expect({ b.name, L.T.roadDistance(b.at.x, b.at.z) > 6 }).toEqual({ b.name, true })
					expect({ b.name, L.isWater(b.at.x, b.at.z) }).toEqual({ b.name, false })
				end
			end
		end
	end)

	it("the names are in both languages", function()
		local pl = require("../src/shared/Data/Localization/pl") :: { [string]: string }
		local en = require("../src/shared/Data/Localization/en") :: { [string]: string }
		for _, id in RING do
			local gen = assert(LandGen.get(id))
			local keys = { assert(Lands.get(id)).nameKey }
			for _, z in gen.zones do
				table.insert(keys, z.nameKey)
			end
			for _, s in gen.signs do
				table.insert(keys, s.nameKey)
			end
			for _, k in keys do
				expect({ k, pl[k] ~= nil, en[k] ~= nil }).toEqual({ k, true, true })
			end
		end
	end)

	it("the smugglers' tunnel keeps its rock cover where it runs under Podgórze", function()
		local t = assert(TunnelWay.get("sciezka_przemytnikow"))
		local fh = assert(Lands.get("foothills"))
		local L = assert(LandTerrain.get("foothills"))
		local under = 0
		for s = TunnelWay.DARK_IN, t.length - TunnelWay.DARK_IN, 4 do
			local x, z = TunnelWay.pointAt(t, s)
			if Lands.at(x, z, true) == fh then
				under += 1
				local roof = TunnelWay.floorAt(t, s) + t.h
				local g = L.worldHeight(x, z)
				if g < roof + TunnelWay.ROOF then
					error(`the tunnel's roof shows at ({math.floor(x)}, {math.floor(z)}): ground {g}, roof {roof}`)
				end
			end
		end
		expect(under > 0).toBe(true)
	end)
end)
