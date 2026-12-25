--!strict
-- Stary Bór (Data/Lands oldwood, Logic/LandGenOldwood; owner 2026-12-25: the larger Duskwood), the first land of a map that
-- is not the Meadows:
--   * it is the Duskwood's: its kit, its trees, its themes, its life points; its ground meets the square's and the edge is
--     open over most of its length, the Duskwood's square keeps its size;
--   * every road is walkable from the Dusk Gate to the hamlet, the fortress's gate, the bears' and the bats' homes;
--   * the red ravine and Niedźwiedzi Jar are battlefields, every part of their floors has a way out, by two ways or more;
--   * the models, the camp, the two NPCs and the quests' anchors that moved here stand on their new places, with nothing
--     left on the old ones;
--   * the hamlet and the fortress's rise are level, the road between the grounds is free of groups; the cost of its build.

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local DuskShape = require("../src/shared/Data/Terrain/duskwood")
local Homes = require("../src/shared/Logic/DuskwoodGen/Homes")
local LandGen = require("../src/shared/Logic/LandGen")
local LandLife = require("../src/shared/Logic/LandLife")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Npcs = require("../src/shared/Data/Npcs")
local Quest = require("../src/shared/Logic/DuskwoodGen/Quest")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldKit = require("../src/shared/Logic/WorldGen/Kit")
local WorldModels = require("../src/shared/Logic/WorldModels")
local en = require("../src/shared/Data/Localization/en") :: { [string]: string }
local pl = require("../src/shared/Data/Localization/pl") :: { [string]: string }

local describe, it, expect = Test.describe, Test.it, Test.expect

local land = assert(Lands.get("oldwood"))
local L = assert(LandTerrain.get("oldwood"))
local data = LandTerrain.data("oldwood")
local own = data.areas
local S = data.sites
local MAP = assert(Maps.get("duskwood"))
local D = assert(RegionTerrain.get("duskwood"))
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

describe("Stary Bór: a land of the Duskwood", function()
	it("the engine knows it as the Duskwood's, not the Meadows'", function()
		expect(land.map).toBe("duskwood")
		expect(LandTerrain.data("oldwood").shape.defaultTheme).toBe(DuskShape.defaultTheme)
		local x, z = S.woodHamlet.x + DX, S.woodHamlet.z + DZ
		expect(
			math.abs((MapTerrain.height("duskwood", x, z) :: number) - L.height(S.woodHamlet.x, S.woodHamlet.z)) < 0.01
		).toBe(true)
		-- its trees are the Duskwood's own
		local kinds: { [string]: number } = {}
		for _, t in (assert(LandGen.get("oldwood")) :: any).trees do
			kinds[t.kind] = (kinds[t.kind] or 0) + 1
		end
		expect((kinds.duskDead or 0) > 50 and (kinds.darkPine or 0) > 200).toBe(true)
		expect(kinds.mossWillow).toBeNil()
	end)

	it("its life points reach the client in the map's coordinates, after the map's own", function()
		local mine = { { kind = "wisp", x = 1, y = 2, z = 3 } }
		local list = LandLife.with("duskwood", mine)
		expect(#mine).toBe(1)
		expect(#list).toBe(1 + #data.life)
		for i, p in data.life do
			local q = list[i + 1]
			expect({ q.kind, q.x, q.z }).toEqual({ p.kind, p.x + DX, p.z + DZ })
			expect(math.abs(q.y - L.height(p.x, p.z) - p.up) < 0.01).toBe(true)
		end
		expect(LandLife.with("ashen", mine) == mine).toBe(true)
	end)

	it("meets the square's ground, open over most of the edge; the square keeps its size", function()
		expect(D.HALF).toBe(976)
		expect(MAP.size.x).toBe(1952)
		local open, count = 0, 0
		for z = -2920, -1036, 8 do
			local a, freeA = at(-1377, z)
			local b, freeB = at(-1375, z)
			if math.abs((a :: number) - (b :: number)) > 3 then
				error(`step at z {z}: {a} / {b}`)
			end
			count += 1
			if freeA ~= freeB then
				local _, near = at(-1377, z + 8)
				local _, near2 = at(-1377, z - 8)
				expect(near ~= near2 or near == freeB).toBe(true)
			elseif freeA then
				open += 1
			end
		end
		expect(open / count > 0.58).toBe(true)
	end)

	it("every road of it is walkable, the main one from the Dusk Gate to the fortress's gate", function()
		for i, road in own.roads do
			walkRoad(road.points, land.x, land.z, `road {i}`)
		end
		local main = own.roads[1].points
		local dusk = Areas.square.duskwood.roads[1].points
		walkRoad(table.move(dusk, 1, 14, 1, {}), MAP.offset.x, MAP.offset.z, "the square's main road") -- (to the thicket)
		-- the two overlap over the edge: the square's road runs on this one's line
		expect(dusk[1] + MAP.offset.x < -1376 and main[1] + land.x > -1376).toBe(true)
		expect(math.abs(dusk[2] + MAP.offset.z - (main[2] + land.z)) < 4).toBe(true)
		local n = #main
		expect(dist(main[n - 1], main[n], S.cultFortress.x, -234) < 8).toBe(true)
		-- the ways to the homes end at the models' doors
		for _, id in { "bear_hollow", "bat_cliffs" } do
			for _, entry in WorldModels.active(true) do
				local p = entry.placement
				if p.id == id then
					local ModelFrame = require("../src/shared/Logic/ModelFrame")
					local gx, gz = ModelFrame.point(entry.place, (p.camp :: any).door[1], (p.camp :: any).door[2])
					expect({ id, L.T.roadDistance(gx - land.x, gz - land.z) < 26 }).toEqual({ id, true })
				end
			end
		end
	end)
end)

describe("Stary Bór: the ravine and the gorge", function()
	local X1, Z1 = land.x - land.hx, land.z - land.hz
	local nx, nz = 2 * land.hx // STEP, 2 * land.hz // STEP
	local h: { number } = table.create(nx * nz, 0)
	local free: { boolean } = table.create(nx * nz, false)
	for k = 0, nz - 1 do
		for i = 0, nx - 1 do
			local y, ok = at(X1 + (i + 0.5) * STEP, Z1 + (k + 0.5) * STEP)
			h[k * nx + i + 1] = y or 0
			free[k * nx + i + 1] = ok and y ~= nil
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

	it("are wide enough to fight in, every part of their floors has a walkable way out", function()
		for gi, gorge in data.shape.gorges do
			for _, p in gorge.pts do
				expect({ gi, p.x, p.half * 2 >= 40 }).toEqual({ gi, p.x, true })
			end
		end
		local reached = flood(index(560, 106))
		local cells = 0
		for c = 1, nx * nz do
			local x, z = (c - 1) % nx * STEP - land.hx + 2, (c - 1) // nx * STEP - land.hz + 2
			local inside, y = L.T.gorgeFloor(x, z)
			if inside and free[c] and math.abs(h[c] - y) < 3 then
				cells += 1
				if not reached[c] then
					error(`no way out at ({x}, {z})`)
				end
			end
		end
		expect(cells > 2000).toBe(true)
	end)

	it("each has at least two ways that lead out alone", function()
		local road = index(560, 106)
		local function alone(fromX: number, fromZ: number, ways: { { number } }): number
			local n = 0
			for keep = 1, #ways do
				local seen = flood(index(fromX, fromZ), function(x: number, z: number): boolean
					for w, way in ways do
						if w ~= keep and (x - way[1]) ^ 2 + (z - way[2]) ^ 2 < way[3] ^ 2 then
							return true
						end
					end
					return false
				end)
				n += if seen[road] then 1 else 0
			end
			return n
		end
		-- the ravine: its mouth, and over the bowl's plateau down the western scarp
		expect(alone(380, -420, { { 430, -140, 60 }, { 120, -584, 60 } }) >= 2).toBe(true)
		-- the gorge: its head, the western and the southern ramp
		expect(alone(60, 512, { { 372, 326, 60 }, { -70, 485, 45 }, { 128, 556, 40 } }) >= 3).toBe(true)
	end)
end)

describe("Stary Bór: what moved here", function()
	it("the two homes stand on their sites, at their grounds' far ends", function()
		for _, id in { "bear_hollow", "bat_cliffs" } do
			local site = if id == "bear_hollow" then S.bearHollow else S.batCliffs
			local found = false
			for _, entry in WorldModels.active(true) do
				local p = entry.placement
				if p.id == id then
					found = true
					expect({ p.map, p.land }).toEqual({ "duskwood", "oldwood" })
					expect({ entry.place.x - land.x, entry.place.z - land.z, entry.place.rot }).toEqual({
						site.x,
						site.z,
						site.rot,
					})
					local r = areaOf((p.camp :: any).area).rect
					expect(site.x > r[1] and site.x < r[3] and site.z > r[2] and site.z < r[4]).toBe(true)
				end
			end
			expect({ id, found }).toEqual({ id, true })
		end
		-- (seen from their way in: no big tree in the models' `views`)
		local views = WorldModels.landViews("oldwood")
		expect(#views > 0).toBe(true)
		for _, tree in (assert(LandGen.get("oldwood")) :: any).trees do
			for _, c in views do
				expect((tree.x - c[1]) ^ 2 + (tree.z - c[2]) ^ 2 >= c[3] ^ 2).toBe(true)
			end
		end
	end)

	it("the Elite II's hideout lies in the bats' bowl, in the map's record at the same world place", function()
		local lair = own.lairs[1]
		expect({ lair.id, lair.place }).toEqual({ "duskwood_gallowsknoll", "bat_cliffs" })
		expect(dist(lair.x, lair.z, S.batCliffs.x, S.batCliffs.z) < 40).toBe(true)
		local found = false
		for _, l in Areas.byMap.duskwood.lairs or {} do
			if l.id == lair.id then
				found = true
				expect({ l.x, l.z }).toEqual({ lair.x + DX, lair.z + DZ })
			end
		end
		expect(found).toBe(true)
	end)

	it("nothing of them is left on the Duskwood's square", function()
		local square = Areas.square.duskwood
		for _, name in { "lostCamp", "batRoost", "batCliffs", "bearHollow" } do
			expect({ name, (square.sites :: any)[name] }).toEqual({ name })
		end
		for _, a in square.areas do
			expect(a.id ~= "duskwood_bearhollow" and a.id ~= "duskwood_bloodcliffs").toBe(true)
		end
		for _, name in { "beekeeper", "mason" } do
			expect({ name, (square.npcSpots :: any)[name] }).toEqual({ name })
		end
		for _, a in square.questAnchors or {} do
			for _, b in own.questAnchors do
				expect(a.id ~= b.id).toBe(true)
			end
		end
		for _, l in square.lairs or {} do
			expect(l.id ~= "duskwood_gallowsknoll").toBe(true)
		end
	end)

	-- the name of a build a player at (x, z) would stand in (nil: none), by its colliding pieces' boxes
	local function blockedBy(x: number, z: number, margin: number): string?
		local g = L.height(x, z)
		for _, b in (assert(LandGen.get("oldwood")) :: any).builds do
			if b.tag == "trees" or dist(b.at.x, b.at.z, x, z) > 260 then
				continue
			end
			for _, p in b.bp.pieces do
				if p.col then
					local wx, wy, wz = WorldKit.worldOf(b, p.p[1], p.p[2], p.p[3])
					local r = math.sqrt(p.size[1] ^ 2 + p.size[2] ^ 2 + p.size[3] ^ 2) / 2
					if dist(wx, wz, x, z) < math.min(r, 6) + margin and wy - r < g + 5 and wy + r > g then
						return b.name
					end
				end
			end
		end
		return nil
	end

	it("the beekeeper and the mason stand on dry level ground beside their road, clear of everything", function()
		for key, npcId in { beekeeper = "beekeeper_maciej", mason = "mason_wojslaw" } do
			local spot = own.npcSpots[key]
			local npc = assert(Npcs.get(npcId), npcId)
			expect({ npc.map, npc.position.x, npc.position.z }).toEqual({ "duskwood", spot.x + DX, spot.z + DZ })
			expect({ key, MapTerrain.walkable("duskwood", spot.x + DX, spot.z + DZ, 2) }).toEqual({ key, true })
			expect({ key, L.isWater(spot.x, spot.z) }).toEqual({ key, false })
			local rd = L.T.roadDistance(spot.x, spot.z)
			expect({ key, rd >= 6 and rd < 40 }).toEqual({ key, true })
			expect({ key, blockedBy(spot.x, spot.z, 1) }).toEqual({ key })
			for _, s in Spawns.byMap.duskwood do
				expect(dist(s.position.x, s.position.z, spot.x + DX, spot.z + DZ) > 25).toBe(true)
			end
		end
	end)

	it("the quests' anchors: dry, walkable, off the groups, each with what it is about", function()
		local builds: { [string]: any } = {}
		for _, b in (assert(LandGen.get("oldwood")) :: any).builds do
			builds[b.name] = b
		end
		expect(#own.questAnchors).toBe(6)
		for _, a in own.questAnchors do
			local _, mapId = Areas.anchorById(a.id)
			expect({ a.id, mapId }).toEqual({ a.id, "duskwood" })
			expect({ a.id, MapTerrain.walkable("duskwood", a.x + DX, a.z + DZ, 2) }).toEqual({ a.id, true })
			expect(L.isWater(a.x, a.z)).toBe(false)
			for _, s in Spawns.byMap.duskwood do
				expect(dist(s.position.x, s.position.z, a.x + DX, a.z + DZ) >= 10).toBe(true)
			end
			if Quest.kindOf(a.id) then
				local prop = assert(builds[`QuestProp_{a.id}`], a.id)
				expect(dist(prop.at.x, prop.at.z, a.x, a.z) < 1).toBe(true)
			else
				expect(a.id).toBe("lost_camp")
				expect(dist(builds.lostCamp.at.x, builds.lostCamp.at.z, a.x, a.z) < 10).toBe(true)
			end
		end
	end)
end)

describe("Stary Bór: the hamlet, the fortress and the grounds", function()
	it("the hamlet: houses round a level green, room for a wagon, no monsters within 110 studs", function()
		local n = 0
		for _, b in (assert(LandGen.get("oldwood")) :: any).builds do
			if b.tag == "home" then
				n += 1
				expect({ b.name, dist(b.at.x, b.at.z, S.woodHamlet.x, S.woodHamlet.z) < 70 }).toEqual({ b.name, true })
				expect(L.slope(b.at.x, b.at.z, 4) < 0.2).toBe(true)
			end
		end
		expect(n).toBe(6)
		expect(rise(S.woodHamlet.x - 36, S.woodHamlet.z - 36, S.woodHamlet.x + 36, S.woodHamlet.z + 36) < 3).toBe(true)
		expect(rise(S.woodWagon.x - 16, S.woodWagon.z - 16, S.woodWagon.x + 16, S.woodWagon.z + 16) < 2.5).toBe(true)
		for _, s in Spawns.byMap.duskwood do
			local d = dist(s.position.x - DX, s.position.z - DZ, S.woodHamlet.x, S.woodHamlet.z)
			expect(d > 110).toBe(true)
		end
	end)

	it("the fortress: level ground for its walls, its courtyards from the gate to the Elite's place", function()
		local F = S.cultFortress
		expect(rise(F.x - 148, F.z - 90, F.x + 148, F.z + 166) < 2.5).toBe(true)
		-- a rise: the ground round it lies well below
		expect(L.height(F.x, F.z) - L.height(F.x, -90) > 8).toBe(true)
		expect(L.height(F.x, F.z) - L.height(F.x + 210, F.z) > 5).toBe(true)
		local area = areaOf("duskwood_cultfortress")
		local last = -230
		for _, yard in area.party.courtyards do
			expect(yard.z + yard.r < last + 8).toBe(true)
			last = yard.z
		end
		expect(area.party.elite.z < last).toBe(true)
		-- it stands on the terrace, not in the rock under it; the groups of two courtyards keep apart
		local mapArea: any = nil
		for _, a in Areas.byMap.duskwood.areas do
			mapArea = if a.id == "duskwood_cultfortress" then a else mapArea
		end
		local groups = AreaSpawns.partyGround("duskwood", mapArea)
		local elite = groups[#groups]
		expect({ elite.position.y, elite.under }).toEqual({ 25, true })
		for i, a in groups do
			for j = i + 1, #groups do
				local dx, dz = a.position.x - groups[j].position.x, a.position.z - groups[j].position.z
				expect(dx * dx + dz * dz >= 41 * 41).toBe(true)
			end
		end
		expect(area.lv).toEqual({ 35, 40 })
		expect({ area.party.min, area.party.max }).toEqual({ 2, 4 })
	end)

	it("the grounds: their levels, no group within 50 studs of the main road", function()
		expect(areaOf("duskwood_bearhollow").lv).toEqual({ 21, 29 })
		expect(areaOf("duskwood_bloodcliffs").lv).toEqual({ 38, 45 })
		local main = own.roads[1]
		local per: { [string]: number } = {}
		for _, s in AreaSpawns.region(Areas.byMap.duskwood, MAP.size) do
			local x, z = s.position.x - DX, s.position.z - DZ
			if math.abs(x) < land.hx and math.abs(z) < land.hz then
				per[s.areaId] = (per[s.areaId] or 0) + 1
				expect({ s.id, AreaSpawns.nearRoad({ main }, x, z, 50) }).toEqual({ s.id, false })
			end
		end
		for _, id in { "duskwood_bearhollow", "duskwood_bloodcliffs" } do
			expect({ id, per[id] }).toEqual({ id, areaOf(id).groups })
		end
	end)

	it("the scenes of both grounds, the cost of the build, the names in both languages", function()
		local gen = assert(LandGen.get("oldwood")) :: any
		-- (1424 x 2048 studs, larger than Mill Vale with its 4200)
		expect(gen.parts < 3600).toBe(true)
		local scenes: { [string]: number } = {}
		for _, b in gen.builds do
			local short = string.match(b.name, "^Home_([%w]+)_%d+_%w+$")
			if short then
				scenes[short] = (scenes[short] or 0) + 1
			end
		end
		for _, short in { "bearhollow", "bloodcliffs" } do
			local want = 0
			for _, step in (Homes.RECIPES :: any)[`duskwood_{short}`] do
				want += step[2]
			end
			expect({ short, (scenes[short] or 0) >= math.ceil(want * 0.75) }).toEqual({ short, true })
		end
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
