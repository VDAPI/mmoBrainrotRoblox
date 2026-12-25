--!strict
-- Szronowa Dzicz (Data/Lands rimewilds, Logic/LandGenRimewilds; owner 2026-12-25: the larger Frost Peaks), the land west of
-- the Ice Wolf Valley:
--   * it is the Frost Peaks': its kit, its trees, its life points; its ground meets the square's and the edge is open over
--     half of its length, the square keeps its size;
--   * every road is walkable from the valley to the hunters' camp, the hold's gate, the yeti's and the harpies' homes;
--   * the harpies' ravine is a battlefield, every part of its floor has a way out, by three ways;
--   * the models, Eskil, the quests' anchors and places that moved here stand on their new places, nothing left behind;
--   * the camp and the hold's ground are level, the main road is free of groups; the outline is no rectangle; the cost.

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local Homes = require("../src/shared/Logic/FrostpeakGen/Homes")
local LandGen = require("../src/shared/Logic/LandGen")
local LandLife = require("../src/shared/Logic/LandLife")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local ModelFrame = require("../src/shared/Logic/ModelFrame")
local Npcs = require("../src/shared/Data/Npcs")
local QuestPlace = require("../src/shared/Logic/QuestPlace")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldKit = require("../src/shared/Logic/WorldGen/Kit")
local WorldModels = require("../src/shared/Logic/WorldModels")
local en = require("../src/shared/Data/Localization/en") :: { [string]: string }
local pl = require("../src/shared/Data/Localization/pl") :: { [string]: string }

local describe, it, expect = Test.describe, Test.it, Test.expect

local land = assert(Lands.get("rimewilds"))
local L = assert(LandTerrain.get("rimewilds"))
local data = LandTerrain.data("rimewilds")
local own = data.areas
local S = data.sites
local MAP = assert(Maps.get("frostpeak"))
local D = assert(RegionTerrain.get("frostpeak"))
local HALF = MAP.size.x / 2
local DX, DZ = land.x - MAP.offset.x, land.z - MAP.offset.z -- land-relative -> map-relative
local HOMES = { yeti_caves = "yetiDen", harpy_rocks = "harpyRocks" } -- model -> its site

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

-- the name of a build a player at (x, z) would stand in (nil: none), by its colliding pieces' boxes
local function blockedBy(x: number, z: number, margin: number): string?
	local g = L.height(x, z)
	for _, b in (assert(LandGen.get("rimewilds")) :: any).builds do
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

describe("Szronowa Dzicz: a land of the Frost Peaks", function()
	it("the engine knows it as the Frost Peaks', in their climate", function()
		expect(land.map).toBe("frostpeak")
		local c = S.peakHunters
		expect(math.abs((MapTerrain.height("frostpeak", c.x + DX, c.z + DZ) :: number) - L.height(c.x, c.z)) < 0.01).toBe(
			true
		)
		local kinds: { [string]: number } = {}
		for _, t in (assert(LandGen.get("rimewilds")) :: any).trees do
			kinds[t.kind] = (kinds[t.kind] or 0) + 1
		end
		for kind in kinds do
			expect({ kind, kind == "snowPine" or kind == "frozenDead" or kind == "iceSpike" }).toEqual({ kind, true })
		end
		expect((kinds.snowPine or 0) > 200).toBe(true)
	end)

	it("its life points reach the client in the map's coordinates, after the map's own", function()
		local mine = { { kind = "smoke", x = 1, y = 2, z = 3 } }
		local list = LandLife.with("frostpeak", mine)
		expect(#list).toBe(1 + #data.life)
		for i, p in data.life do
			local q = list[i + 1]
			expect({ q.kind, q.x, q.z }).toEqual({ p.kind, p.x + DX, p.z + DZ })
		end
	end)

	it("meets the square's ground without a step, open over half of the edge; the square keeps its size", function()
		expect({ MAP.size.x, D.HALF }).toEqual({ 1984, 992 })
		local open, count = 0, 0
		for z = -5236, -3268, 8 do
			local a, freeA = at(-393, z)
			local b, freeB = at(-391, z)
			if math.abs((a :: number) - (b :: number)) > 3 then
				error(`step at z {z}: {a} / {b}`)
			end
			count += 1
			if freeA ~= freeB then
				local _, near = at(-393, z + 8)
				local _, near2 = at(-393, z - 8)
				expect(near ~= near2 or near == freeB).toBe(true)
			elseif freeA then
				open += 1
			end
		end
		expect(open / count > 0.5).toBe(true)
	end)

	it("the outline wanders on every side: a headland and a bay 60+ studs apart", function()
		-- the free edge's distance from the rectangle, over the middle three quarters of each side
		local function reach(line: (t: number, d: number) -> (number, number), half: number): number
			local lo, hi = math.huge, 0
			for t = -0.72 * half, 0.72 * half, 12 do
				for d = 0, 500, 6 do
					local x, z = line(t, d)
					if (L.T.rim :: any).signed(x, z) < 0 then
						lo, hi = math.min(lo, d), math.max(hi, d)
						break
					end
				end
			end
			return hi - lo
		end
		for side, line in
			{
				north = function(t: number, d: number): (number, number)
					return t, -land.hz + d
				end,
				south = function(t: number, d: number): (number, number)
					return t, land.hz - d
				end,
				west = function(t: number, d: number): (number, number)
					return -land.hx + d, t
				end,
			}
		do
			local wander = reach(line, if side == "west" then land.hz else land.hx)
			expect({ side, wander >= 60 }).toEqual({ side, true })
		end
	end)

	it("every road of it is walkable, the main one from the valley to the hold's gate", function()
		for i, road in own.roads do
			walkRoad(road.points, land.x, land.z, `road {i}`)
		end
		-- the square's two western roads run on this land's lines over the edge
		local square = Areas.square.frostpeak.roads
		for k, mine in { own.roads[1].points, own.roads[8].points } do
			local theirs = square[k].points
			walkRoad(theirs, MAP.offset.x, MAP.offset.z, `the square's road {k}`)
			expect(theirs[1] + MAP.offset.x < -392 and mine[1] + land.x > -392).toBe(true)
			expect(math.abs(theirs[2] + MAP.offset.z - (mine[2] + land.z)) < 4).toBe(true)
		end
		local main = own.roads[1].points
		local n = #main
		expect(dist(main[n - 1], main[n], S.iceHold.x + 186, S.iceHold.z) < 10).toBe(true)
		-- the ways to the homes end at the models' doors
		for _, entry in WorldModels.active(true) do
			local p = entry.placement
			if HOMES[p.id] then
				local gx, gz = ModelFrame.point(entry.place, (p.camp :: any).door[1], (p.camp :: any).door[2])
				expect({ p.id, L.T.roadDistance(gx - land.x, gz - land.z) < 26 }).toEqual({ p.id, true })
			end
		end
	end)
end)

describe("Szronowa Dzicz: the harpies' ravine", function()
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

	it("is wide enough to fight in, every part of its floor has a walkable way out", function()
		for gi, gorge in data.shape.gorges do
			for _, p in gorge.pts do
				expect({ gi, p.x, p.half * 2 >= 40 }).toEqual({ gi, p.x, true })
			end
		end
		local reached = flood(index(560, 12))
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
		expect(cells > 1000).toBe(true)
	end)

	it("three ways lead out, each alone: its mouth, the climbers' ramp, the ramp over the highlands", function()
		local road = index(560, 12)
		local ways = { { 446, 286, 70 }, { 243, 545, 40 }, { -80, 518, 40 } }
		for keep = 1, #ways do
			local seen = flood(index(100, 512), function(x: number, z: number): boolean
				for w, way in ways do
					if w ~= keep and (x - way[1]) ^ 2 + (z - way[2]) ^ 2 < way[3] ^ 2 then
						return true
					end
				end
				return false
			end)
			expect({ keep, seen[road] == true }).toEqual({ keep, true })
		end
	end)
end)

describe("Szronowa Dzicz: what moved here", function()
	it("the two homes stand on their sites, in their grounds", function()
		local found = 0
		for _, entry in WorldModels.active(true) do
			local p = entry.placement
			local name = HOMES[p.id]
			if name then
				local site = S[name]
				found += 1
				expect({ p.map, p.land }).toEqual({ "frostpeak", "rimewilds" })
				expect({ entry.place.x - land.x, entry.place.z - land.z, entry.place.rot }).toEqual({
					site.x,
					site.z,
					site.rot,
				})
				local r = areaOf((p.camp :: any).area).rect
				expect(site.x > r[1] and site.x < r[3] and site.z > r[2] and site.z < r[4]).toBe(true)
			end
		end
		expect(found).toBe(2)
		local views = WorldModels.landViews("rimewilds")
		for _, tree in (assert(LandGen.get("rimewilds")) :: any).trees do
			for _, c in views do
				expect((tree.x - c[1]) ^ 2 + (tree.z - c[2]) ^ 2 >= c[3] ^ 2).toBe(true)
			end
		end
	end)

	it("nothing of them is left on the Frost Peaks' square", function()
		local square = Areas.square.frostpeak
		for name in S do
			if name ~= "tarn" and name ~= "frozenFalls" then -- (the square has its own)
				expect({ name, (square.sites :: any)[name] }).toEqual({ name })
			end
		end
		for _, a in square.areas do
			expect(a.id ~= "frostpeak_slopes" and a.id ~= "frostpeak_harpyrocks").toBe(true)
		end
		expect((square.npcSpots :: any).horn).toBeNil()
		for _, a in square.questAnchors or {} do
			for _, b in own.questAnchors do
				expect(a.id ~= b.id).toBe(true)
			end
		end
	end)

	it("Eskil stands on level ground beside the road up the benches, clear of everything", function()
		local spot = own.npcSpots.horn
		local npc = assert(Npcs.get("hornblower_eskil"))
		expect({ npc.map, npc.position.x, npc.position.z }).toEqual({ "frostpeak", spot.x + DX, spot.z + DZ })
		expect(MapTerrain.walkable("frostpeak", spot.x + DX, spot.z + DZ, 2)).toBe(true)
		local rd = L.T.roadDistance(spot.x, spot.z)
		expect(rd >= 6 and rd < 40).toBe(true)
		expect(blockedBy(spot.x, spot.z, 1)).toBeNil()
		for _, s in Spawns.byMap.frostpeak do
			expect(dist(s.position.x, s.position.z, spot.x + DX, spot.z + DZ) > 25).toBe(true)
		end
	end)

	it("the quests' anchors and places: walkable, off the groups, by what they are about", function()
		local builds: { [string]: any } = {}
		for _, b in (assert(LandGen.get("rimewilds")) :: any).builds do
			builds[b.name] = b
		end
		local about = {
			climbers_camp = "climbersCamp",
			fp_avalanche_horn = "avalanche",
			fp_boulders_1 = "yetiBoulders",
			fp_boulders_2 = "yetiBoulders",
			fp_boulders_3 = "yetiBoulders",
		}
		expect(#own.questAnchors).toBe(5)
		for _, a in own.questAnchors do
			local _, mapId = Areas.anchorById(a.id)
			expect({ a.id, mapId }).toEqual({ a.id, "frostpeak" })
			expect({ a.id, MapTerrain.walkable("frostpeak", a.x + DX, a.z + DZ, 2) }).toEqual({ a.id, true })
			for _, s in Spawns.byMap.frostpeak do
				expect({ a.id, s.id, dist(s.position.x, s.position.z, a.x + DX, a.z + DZ) >= 10 }).toEqual({
					a.id,
					s.id,
					true,
				})
			end
			local b = assert(builds[(about :: any)[a.id]], a.id)
			expect({ a.id, dist(b.at.x, b.at.z, a.x, a.z) < 30 }).toEqual({ a.id, true })
		end
		for id, name in { ["frostpeak.avalanche"] = "avalanche", ["frostpeak.harpyRocks"] = "climbersCamp" } do
			local p = assert(QuestPlace.get(id), id)
			expect({ id, dist(p.x - DX, p.z - DZ, S[name].x, S[name].z) < 10 }).toEqual({ id, true })
		end
	end)
end)

describe("Szronowa Dzicz: the hunters' camp, the hold and the grounds", function()
	it("the camp: shelters round a level fire, room for a wagon, no monsters within 110 studs", function()
		local n = 0
		for _, b in (assert(LandGen.get("rimewilds")) :: any).builds do
			if string.match(b.name, "^Hunter[HT]") then
				n += 1
				expect({ b.name, dist(b.at.x, b.at.z, S.peakHunters.x, S.peakHunters.z) < 70 }).toEqual({ b.name, true })
				expect({ b.name, L.slope(b.at.x, b.at.z, 4) < 0.2 }).toEqual({ b.name, true })
			end
		end
		expect(n).toBe(6)
		local c, w = S.peakHunters, S.peakWagon
		expect(rise(c.x - 36, c.z - 36, c.x + 36, c.z + 36) < 3).toBe(true)
		expect(rise(w.x - 16, w.z - 16, w.x + 16, w.z + 16) < 2.5).toBe(true)
		for _, s in Spawns.byMap.frostpeak do
			local d = dist(s.position.x - DX, s.position.z - DZ, c.x, c.z)
			expect({ s.id, d > 110 }).toEqual({ s.id, true })
		end
	end)

	it("the hold: level ground for its walls, its courtyards from the gate to the Elite's terrace", function()
		local F = S.iceHold
		expect(rise(F.x - 184, F.z - 124, F.x + 184, F.z + 124) < 2.5).toBe(true)
		expect(L.height(F.x, F.z) - L.height(-20, F.z) > 15).toBe(true) -- it looks down on the way in
		local area = areaOf("frostpeak_icehold")
		local last = -240
		for _, yard in area.party.courtyards do
			expect(yard.x + yard.r < last + 8).toBe(true)
			last = yard.x
		end
		expect(area.party.elite.x < last).toBe(true)
		local mapArea: any = nil
		for _, a in Areas.byMap.frostpeak.areas do
			mapArea = if a.id == "frostpeak_icehold" then a else mapArea
		end
		local groups = AreaSpawns.partyGround("frostpeak", mapArea)
		local elite = groups[#groups]
		expect({ elite.position.y, elite.under }).toEqual({ 47, true })
		for i, a in groups do
			for j = i + 1, #groups do
				expect(dist(a.position.x, a.position.z, groups[j].position.x, groups[j].position.z) >= 41).toBe(true)
			end
		end
		expect(area.lv).toEqual({ 90, 95 })
		expect({ area.party.min, area.party.max }).toEqual({ 2, 4 })
	end)

	it("the grounds: their levels, their groups and packs, no group within 50 studs of the main road", function()
		expect(areaOf("frostpeak_slopes").lv).toEqual({ 71, 80 })
		expect(areaOf("frostpeak_harpyrocks").lv).toEqual({ 76, 83 })
		local main = own.roads[1]
		local per: { [string]: number } = {}
		for _, s in AreaSpawns.region(Areas.byMap.frostpeak, MAP.size) do
			local x, z = s.position.x - DX, s.position.z - DZ
			if math.abs(x) < land.hx and math.abs(z) < land.hz then
				per[s.areaId] = (per[s.areaId] or 0) + 1
				expect({ s.id, AreaSpawns.nearRoad({ main }, x, z, 50) }).toEqual({ s.id, false })
			end
		end
		for _, id in { "frostpeak_slopes", "frostpeak_harpyrocks" } do
			expect({ id, per[id] }).toEqual({ id, areaOf(id).groups })
			local packs = 0
			for _, s in Spawns.herds("frostpeak", true) do
				if s.areaId == id then
					packs += 1
					for _, p in assert(s.herdRoute, s.id) do
						expect({ s.id, L.T.roadDistance(p[1] - DX, p[2] - DZ) > 0 }).toEqual({ s.id, true })
						expect({ s.id, AreaSpawns.nearRoad({ main }, p[1] - DX, p[2] - DZ, 50) }).toEqual({
							s.id,
							false,
						})
					end
				end
			end
			expect({ id, packs >= 4 }).toEqual({ id, true })
		end
	end)

	it("no colliding piece of a build stands on a road", function()
		for i, road in own.roads do
			local p = road.points
			for k = 1, #p - 3, 2 do
				local n = math.ceil(dist(p[k], p[k + 1], p[k + 2], p[k + 3]) / 12)
				for t = 0, n - 1 do
					local x, z = p[k] + (p[k + 2] - p[k]) * t / n, p[k + 1] + (p[k + 3] - p[k + 1]) * t / n
					if math.abs(x) < land.hx then
						local by = blockedBy(x, z, 1)
						expect({ i, x // 1, z // 1, by }).toEqual({ i, x // 1, z // 1 })
					end
				end
			end
		end
	end)

	it("the scenes of both grounds, the cost of the build, the names in both languages", function()
		local gen = assert(LandGen.get("rimewilds")) :: any
		expect({ gen.parts, gen.parts < 3600 }).toEqual({ gen.parts, true })
		local scenes: { [string]: number } = {}
		for _, b in gen.builds do
			local short = string.match(b.name, "^Home_%w+_frostpeak_(%w+)_%d+$")
			if short then
				scenes[short] = (scenes[short] or 0) + 1
			end
		end
		for _, short in { "slopes", "harpyrocks" } do
			local want = 0
			for _, step in Homes.THEMES[`frostpeak_{short}`] do
				want += step.n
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
			expect({ s.nameKey, s.x, s.z, rd >= 2 and rd <= 7 }).toEqual({ s.nameKey, s.x, s.z, true })
		end
		for _, k in keys do
			expect({ k, pl[k] ~= nil, en[k] ~= nil }).toEqual({ k, true, true })
		end
	end)
end)
