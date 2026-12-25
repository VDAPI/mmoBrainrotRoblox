--!strict
-- Kraina Żaru (Data/Lands emberlands, Logic/LandGenEmberlands; owner 2026-12-25: the larger Ashen Wastes), the Wastes' land
-- east of their square:
--   * it is the Wastes': its kit, its trees, its life points and nodes; its ground meets the square's at two openings, north
--     and south of the Forge Mountain; the square keeps its size;
--   * every road is walkable, the main one from the square through the caravanserai to the citadel's gate;
--   * the canyon of Szlak Popiołu is a battlefield, every part of its floor has a way out, by two ways or more;
--   * the desert tombs and their hideout stand on their new places, with nothing left of them on the square;
--   * the caravanserai is level and in peace, the citadel's rise is level, the main road is free of groups; every group and
--     node can be walked to; lava blocks no road; the cost of its build.

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local AshenGen = require("../src/shared/Logic/AshenGen")
local LandGen = require("../src/shared/Logic/LandGen")
local LandLife = require("../src/shared/Logic/LandLife")
local LandNodes = require("../src/shared/Logic/LandNodes")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local ModelFrame = require("../src/shared/Logic/ModelFrame")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldModels = require("../src/shared/Logic/WorldModels")
local en = require("../src/shared/Data/Localization/en") :: { [string]: string }
local pl = require("../src/shared/Data/Localization/pl") :: { [string]: string }

local describe, it, expect = Test.describe, Test.it, Test.expect

local land = assert(Lands.get("emberlands"))
local L = assert(LandTerrain.get("emberlands"))
local data = LandTerrain.data("emberlands")
local own = data.areas
local S = data.sites
local MAP = assert(Maps.get("ashen"))
local D = assert(RegionTerrain.get("ashen"))
local HALF = MAP.size.x / 2
local DX, DZ = land.x - MAP.offset.x, land.z - MAP.offset.z -- land-relative -> map-relative

local WALK = math.tan(math.rad(35)) -- the slope a walker climbs, over STEP studs
local STEP = 4

-- The ground and whether a player may stand there (inside the free edge), world studs.
local function at(x: number, z: number): (number?, boolean)
	if Lands.at(x, z, true) == land then
		local lx, lz = x - land.x, z - land.z
		return L.height(lx, lz), (L.T.rim :: any).signed(lx, lz) < 5
	end
	local dx, dz = x - MAP.offset.x, z - MAP.offset.z
	if math.abs(dx) < HALF and math.abs(dz) < HALF then
		return D.height(dx, dz), (D.rim :: any).signed(dx, dz) < 5
	end
	return nil, false
end

local function walkRoad(points: { number }, ox: number, oz: number, what: string)
	local px, pz, ph = nil :: number?, 0, 0
	for i = 1, #points - 3, 2 do
		local ax, az, bx, bz = points[i], points[i + 1], points[i + 2], points[i + 3]
		local n = math.ceil(math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2) / 8)
		for k = 0, n do
			local x, z = ox + ax + (bx - ax) * k / n, oz + az + (bz - az) * k / n
			local h, free = at(x, z)
			if not h then
				continue
			end
			if not free then
				error(`{what}: a wall at ({x // 1}, {z // 1})`)
			end
			if px then
				local run = math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
				if run > 1 and math.abs(h - ph) / run > WALK then
					error(`{what}: too steep at ({x // 1}, {z // 1}): {ph} -> {h}`)
				end
			end
			px, pz, ph = x, z, h
		end
	end
end

local function dist(ax: number, az: number, bx: number, bz: number): number
	return math.sqrt((ax - bx) ^ 2 + (az - bz) ^ 2)
end

-- Highest minus lowest ground in the rectangle.
local function rise(x1: number, z1: number, x2: number, z2: number): number
	local lo, hi = math.huge, -math.huge
	for x = x1, x2, 6 do
		for z = z1, z2, 6 do
			local h = L.height(x, z)
			lo, hi = math.min(lo, h), math.max(hi, h)
		end
	end
	return hi - lo
end

local function areaOf(id: string): any
	for _, a in own.areas do
		if a.id == id then
			return a
		end
	end
	error(id)
end

describe("Kraina Żaru: a land of the Ashen Wastes", function()
	it("the engine knows it as the Wastes', its trees are their own", function()
		expect(land.map).toBe("ashen")
		local x, z = S.emberInn.x + DX, S.emberInn.z + DZ
		expect(math.abs((MapTerrain.height("ashen", x, z) :: number) - L.height(S.emberInn.x, S.emberInn.z)) < 0.01).toBe(
			true
		)
		local own_kinds = { charredStump = true, burntTree = true, blackDead = true, deadPalm = true }
		local n = 0
		for _, t in (assert(LandGen.get("emberlands")) :: any).trees do
			n += 1
			expect({ t.kind, own_kinds[t.kind] }).toEqual({ t.kind, true })
		end
		expect(n > 60).toBe(true)
	end)

	it("its life points and nodes reach the map in the map's coordinates, after the map's own", function()
		local mine = { { kind = "wisp", x = 1, y = 2, z = 3 } }
		local list = LandLife.with("ashen", mine)
		expect(#list).toBe(1 + #data.life)
		for i, p in data.life do
			local q = list[i + 1]
			expect({ q.kind, q.x, q.z }).toEqual({ p.kind, p.x + DX, p.z + DZ })
		end
		local known: { [string]: boolean } = {}
		for _, n in AshenGen.nodes() do
			known[`{n.kind} {n.x} {n.z}`] = true
		end
		local want = 0
		for _, rule in data.nodes do
			want += rule.count
		end
		local nodes = LandNodes.of("ashen")
		expect(#nodes).toBe(want)
		for _, n in nodes do
			expect(known[`{n.kind} {n.x} {n.z}`]).toBe(true)
		end
	end)

	it("meets the square's ground at two openings beside the Forge Mountain; the square keeps its size", function()
		expect(D.HALF).toBe(976)
		expect(MAP.size.x).toBe(1952)
		local open: { number } = { 0, 0 }
		for z = -3060, -1140, 8 do
			local a, freeA = at(2675, z)
			local b, freeB = at(2677, z)
			if math.abs((a :: number) - (b :: number)) > 3 then
				error(`step at z {z}: {a} / {b}`)
			end
			if freeA ~= freeB then
				local _, near = at(2675, z + 8)
				local _, near2 = at(2675, z - 8)
				expect(near ~= near2 or near == freeB).toBe(true)
			elseif freeA then
				open[if z < land.z then 1 else 2] += 8
			end
		end
		-- (studs of open edge, north and south of the mountain)
		expect(open[1] > 380 and open[2] > 460).toBe(true)
	end)

	it("every road of it is walkable, off the lava; the square's roads run on its lines over the edge", function()
		for i, road in own.roads do
			walkRoad(road.points, land.x, land.z, `road {i}`)
			for k = 1, #road.points - 1, 2 do
				expect({ i, k, L.T.lavaDistance(road.points[k], road.points[k + 1]) > 8 }).toEqual({ i, k, true })
			end
		end
		local square = Areas.square.ashen.roads
		for k, mine in { 1, 3 } do
			local theirs = square[#square - 2 + k]
			walkRoad(theirs.points, MAP.offset.x, MAP.offset.z, `the square's road {#square - 2 + k}`)
			local p, q = own.roads[mine].points, theirs.points
			expect(q[#q - 1] > 976 and p[1] < -land.hx).toBe(true)
			-- the last two points of the one and the first two of the other: the same line at the edge
			local at976 = function(x1: number, z1: number, x2: number, z2: number): number
				return z1 + (z2 - z1) * (976 - x1) / (x2 - x1)
			end
			local a = at976(q[#q - 3], q[#q - 2], q[#q - 1], q[#q])
			local b = at976(p[1] + DX, p[2] + DZ, p[3] + DX, p[4] + DZ)
			expect({ mine, math.abs(a - b) < 6 }).toEqual({ mine, true })
			expect(own.roads[mine].width).toBe(theirs.width)
		end
		local main = own.roads[1].points
		local n = #main
		expect(dist(main[n - 1], main[n], S.lavaCitadel.x, S.lavaCitadel.z + 186) < 8).toBe(true)
	end)
end)

describe("Kraina Żaru: the canyon and the ways", function()
	local X1, Z1 = land.x - land.hx, land.z - land.hz
	local nx, nz = 2 * land.hx // STEP, 2 * land.hz // STEP
	local h: { number } = table.create(nx * nz, 0)
	local free: { boolean } = table.create(nx * nz, false)
	for k = 0, nz - 1 do
		for i = 0, nx - 1 do
			local y, ok = at(X1 + (i + 0.5) * STEP, Z1 + (k + 0.5) * STEP)
			h[k * nx + i + 1] = y or 0
			free[k * nx + i + 1] = ok
				and y ~= nil
				and L.T.lavaDistance((i + 0.5) * STEP - land.hx, (k + 0.5) * STEP - land.hz) > 1
		end
	end
	local function index(lx: number, lz: number): number
		return ((lz + land.hz) // STEP) * nx + (lx + land.hx) // STEP + 1
	end
	local function flood(from: number, shut: ((x: number, z: number) -> boolean)?): { [number]: boolean }
		local seen: { [number]: boolean } = { [from] = true }
		local queue, head = { from }, 1
		while head <= #queue do
			local c = queue[head]
			head += 1
			local cx = (c - 1) % nx
			for _, d in { 1, -1, nx, -nx } do
				local to = c + d
				if (d == 1 and cx == nx - 1) or (d == -1 and cx == 0) or to < 1 or to > nx * nz then
					continue
				end
				if not seen[to] and free[to] and math.abs(h[to] - h[c]) <= WALK * STEP then
					local x = (to - 1) % nx * STEP - land.hx + 2
					local z = (to - 1) // nx * STEP - land.hz + 2
					if not (shut and shut(x, z)) then
						seen[to] = true
						table.insert(queue, to)
					end
				end
			end
		end
		return seen
	end

	local ROAD = index(-396, 96) -- on the main road before the caravanserai

	it("is wide enough to fight in, every part of its floor has a walkable way out", function()
		for gi, gorge in data.shape.gorges do
			for _, p in gorge.pts do
				expect({ gi, p.x, p.half * 2 >= 48 }).toEqual({ gi, p.x, true })
			end
		end
		local reached = flood(ROAD)
		local cells = 0
		for c = 1, nx * nz do
			local x, z = (c - 1) % nx * STEP - land.hx + 2, (c - 1) // nx * STEP - land.hz + 2
			local inside, y = L.T.gorgeFloor(x, z)
			if inside and free[c] and math.abs(h[c] - y) < 1.5 then
				cells += 1
				if not reached[c] then
					error(`no way out at ({x}, {z})`)
				end
			end
		end
		expect(cells > 2000).toBe(true)
	end)

	it(
		"has three ways that lead out alone: the southern mouth, the western breach, the road over the upland",
		function()
			local ways = { { -340, -110, 56 }, { -560, -392, 60 }, { -290, -526, 40 } }
			for keep = 1, #ways do
				local seen = flood(index(-398, -446), function(x: number, z: number): boolean
					for w, way in ways do
						if w ~= keep and (x - way[1]) ^ 2 + (z - way[2]) ^ 2 < way[3] ^ 2 then
							return true
						end
					end
					return false
				end)
				-- (the breach leads out to the square's crags: past the land's own west edge)
				local out = seen[if keep == 2 then index(-700, -302) else ROAD] == true
				expect({ keep, out }).toEqual({ keep, true })
			end
		end
	)

	it("every group, node and scene of the grounds can be walked to; nearly all of the land is one ground", function()
		local reached = flood(ROAD)
		local function near(x: number, z: number): boolean
			for dx = -4, 4, 4 do
				for dz = -4, 4, 4 do
					if reached[index(x + dx, z + dz)] then
						return true
					end
				end
			end
			return false
		end
		for _, s in Spawns.byMap.ashen do
			local x, z = s.position.x - DX, s.position.z - DZ
			if x > -land.hx then
				expect({ s.id, near(x, z) }).toEqual({ s.id, true })
			end
		end
		for _, n in LandNodes.onLand("emberlands") do
			expect({ n.kind, n.x, n.z, near(n.x, n.z) }).toEqual({ n.kind, n.x, n.z, true })
		end
		for _, b in (assert(LandGen.get("emberlands")) :: any).builds do
			if b.tag == "ground" then
				expect({ b.name, near(b.at.x, b.at.z) }).toEqual({ b.name, true })
			end
		end
		local all, got = 0, 0
		for c = 1, nx * nz do
			if free[c] then
				all += 1
				got += if reached[c] then 1 else 0
			end
		end
		expect(got / all > 0.98).toBe(true)
	end)
end)

describe("Kraina Żaru: what moved here", function()
	it("the desert tombs stand on their site, their avenue's mouth at the end of the tomb road", function()
		local found = false
		for _, entry in WorldModels.active(true) do
			local p = entry.placement
			if p.id == "desert_tombs" then
				found = true
				expect({ p.map, p.land }).toEqual({ "ashen", "emberlands" })
				local site = S.greatTombs
				expect({ entry.place.x - land.x, entry.place.z - land.z, entry.place.rot }).toEqual({
					site.x,
					site.z,
					site.rot,
				})
				local gx, gz = ModelFrame.point(entry.place, (p.camp :: any).door[1], (p.camp :: any).door[2])
				local tomb = own.roads[5].points
				local d = dist(gx - land.x, gz - land.z, tomb[#tomb - 1], tomb[#tomb])
				expect(d < 30).toBe(true)
			end
		end
		expect(found).toBe(true)
	end)

	it("the Elite II's hideout lies by them, in the map's record at the same world place", function()
		local lair = own.lairs[1]
		expect({ lair.id, lair.place }).toEqual({ "ashen_sunkengrave", "desert_tombs" })
		expect(dist(lair.x, lair.z, S.greatTombs.x, S.greatTombs.z) < 134).toBe(true)
		local found = false
		for _, l in Areas.byMap.ashen.lairs or {} do
			if l.id == lair.id then
				found = true
				expect({ l.x, l.z }).toEqual({ lair.x + DX, lair.z + DZ })
			end
		end
		expect(found).toBe(true)
	end)

	it("nothing of them is left on the square", function()
		local square = Areas.square.ashen
		expect((square.sites :: any).courtyardWest).toBeNil()
		for _, a in square.areas do
			expect(a.id ~= "ashen_ashroad" and a.id ~= "ashen_tombs").toBe(true)
		end
		for _, l in square.lairs or {} do
			expect(l.id ~= "ashen_sunkengrave").toBe(true)
		end
	end)
end)

describe("Kraina Żaru: the caravanserai, the citadel and the grounds", function()
	it("the caravanserai: a level court, room for a wagon, no monsters within 110 studs", function()
		expect(rise(S.emberInn.x - 40, S.emberInn.z - 32, S.emberInn.x + 40, S.emberInn.z + 32) < 1.5).toBe(true)
		expect(rise(S.emberWagon.x - 16, S.emberWagon.z - 16, S.emberWagon.x + 16, S.emberWagon.z + 16) < 1.5).toBe(
			true
		)
		for _, s in Spawns.byMap.ashen do
			local d = dist(s.position.x - DX, s.position.z - DZ, S.emberInn.x, S.emberInn.z)
			expect(d > 110).toBe(true)
		end
		-- its gate opens to the road
		expect(L.T.roadDistance(S.emberInn.x, S.emberInn.z + 50) < 30).toBe(true)
	end)

	it("the citadel: level ground for its walls, its courtyards from the gate to the Elite's place", function()
		local F = S.lavaCitadel
		expect(rise(F.x - 156, F.z - 196, F.x + 156, F.z + 186) < 2).toBe(true)
		expect(math.abs(L.height(F.x, F.z) - 24) < 1).toBe(true)
		expect(L.height(F.x, F.z) - L.height(F.x, -20) > 15).toBe(true)
		-- the way up is broad: 36 studs of the same height across it
		for z = -150, -40, 10 do
			expect({ z, rise(F.x - 18, z, F.x + 18, z) < 2 }).toEqual({ z, true })
		end
		local area = areaOf("ashen_lavacitadel")
		local last = -184
		for _, yard in area.party.courtyards do
			expect(yard.z + yard.r < last + 8).toBe(true)
			last = yard.z
		end
		expect(area.party.elite.z < last).toBe(true)
		local mapArea: any = nil
		for _, a in Areas.byMap.ashen.areas do
			mapArea = if a.id == "ashen_lavacitadel" then a else mapArea
		end
		local groups = AreaSpawns.partyGround("ashen", mapArea)
		local elite = groups[#groups]
		expect({ elite.position.y, elite.under }).toEqual({ 31, true })
		for i, a in groups do
			for j = i + 1, #groups do
				expect(dist(a.position.x, a.position.z, groups[j].position.x, groups[j].position.z) >= 41).toBe(true)
			end
		end
		expect(area.lv).toEqual({ 62, 68 })
		expect({ area.party.min, area.party.max }).toEqual({ 2, 4 })
	end)

	it("the grounds: their levels, no group within 50 studs of the main road, monsters on most of the land", function()
		expect(areaOf("ashen_ashroad").lv).toEqual({ 61, 69 })
		expect(areaOf("ashen_tombs").lv).toEqual({ 63, 70 })
		local main = own.roads[1]
		local per: { [string]: number } = {}
		for _, s in Spawns.byMap.ashen do
			local x, z = s.position.x - DX, s.position.z - DZ
			if x > -land.hx and s.herd == nil and s.areaId ~= "ashen_lavacitadel" then -- (the main road ends in its gate)
				if per[s.areaId] == nil then
					per[s.areaId] = 0
				end
				per[s.areaId] += 1
				expect({ s.id, AreaSpawns.nearRoad({ main }, x, z, 50) }).toEqual({ s.id, false })
			end
		end
		for _, id in { "ashen_ashroad", "ashen_tombs" } do
			expect({ id, per[id] }).toEqual({ id, areaOf(id).groups })
		end
	end)

	it("the scenes of both grounds, the cost of the build, the names in both languages", function()
		local gen = assert(LandGen.get("emberlands")) :: any
		expect(gen.parts < 2600).toBe(true)
		local scenes: { [string]: number } = {}
		for _, b in gen.builds do
			local short = string.match(b.name, "^Ground_ashen_(%w+)_land_%d+_1_%w+$")
			if short then
				scenes[short] = (scenes[short] or 0) + 1
			end
		end
		expect((scenes.ashroad or 0) >= 4 and (scenes.tombs or 0) >= 6).toBe(true)
		local keys = { land.nameKey }
		for _, a in own.areas do
			table.insert(keys, a.nameKey)
		end
		for _, z in gen.zones do
			table.insert(keys, z.nameKey)
		end
		for _, s in gen.signs do
			table.insert(keys, s.nameKey)
			local rd = L.T.roadDistance(s.x, s.z)
			expect({ s.nameKey, rd >= 2 and rd <= 7 }).toEqual({ s.nameKey, true })
		end
		for _, k in keys do
			expect({ k, pl[k] ~= nil, en[k] ~= nil }).toEqual({ k, true, true })
		end
	end)
end)
