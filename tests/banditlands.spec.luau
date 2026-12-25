--!strict
-- Zbójecki Kanion (Data/Lands banditlands, Logic/LandGenCanyon; owner 2026-12-25: the larger Meadows): the land south of
-- the Meadows' square and east of Mill Vale:
--   * its ground meets both neighbours', and both edges are open over most of their length;
--   * the canyon is a battlefield (its floor over 50 studs wide and level), every part of its floor has a walkable way out,
--     and there are at least three separate ones;
--   * the trade road runs walkable from the Meadows' crossroads to Mill Vale's coast road, its branch to the settlement;
--   * the bandits' camp, the wagon, the merchant and his goods stand here and nothing refers to their old places;
--   * the west is Mokre Łęgi, gentle and wet, its seat with room for a group and an Elite; the build stays within Mill Vale's cost.

local fs = require("@lune/fs")

local Areas = require("../src/shared/Data/Areas/meadows")
local AllAreas = require("../src/shared/Data/Areas")
local Combat = require("../src/shared/Data/Combat")
local GroundSpawns = require("../src/shared/Logic/GroundSpawns")
local LandGen = require("../src/shared/Logic/LandGen")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local MapRim = require("../src/shared/Logic/MapRim")
local MeadowsGrounds = require("../src/shared/Data/MeadowsGrounds")
local MeadowsShape = require("../src/shared/Data/Terrain/meadows")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local Spawns = require("../src/shared/Data/Spawns")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local WorldKit = require("../src/shared/Logic/WorldGen/Kit")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

local land = assert(Lands.get("banditlands"))
local L = assert(LandTerrain.get("banditlands"))
local data = LandTerrain.data("banditlands")
local vale = assert(Lands.get("millvale"))
local V = assert(LandTerrain.get("millvale"))
local meadowsRim = MapRim.new(MeadowsShape.rim)

local WALK = math.tan(math.rad(35)) -- the slope a walker climbs, over STEP studs
local STEP = 4

-- The ground (or a ford's water) and whether a player may stand there (inside the free edge), world studs.
local function at(x: number, z: number): (number?, boolean)
	local here = Lands.at(x, z, true)
	if here == land then
		local lx, lz = x - land.x, z - land.z
		return L.height(lx, lz), (L.T.rim :: any).signed(lx, lz) < 5
	elseif here == vale then
		local lx, lz = x - vale.x, z - vale.z
		return V.height(lx, lz), (V.T.rim :: any).signed(lx, lz) < 5
	elseif x > 600 and x < 2616 and math.abs(z) < 1008 then
		return MeadowsTerrain.height(x - 1608, z), meadowsRim.signed(x - 1608, z) < 5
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

-- Whether a circle of `r` studs round (x, z) is level enough to fight on: no way across it climbs over `rise`.
local function level(x: number, z: number, r: number, rise: number): boolean
	local lo, hi = math.huge, -math.huge
	for dx = -r, r, 4 do
		for dz = -r, r, 4 do
			if dx * dx + dz * dz <= r * r then
				local h = L.height(x + dx, z + dz)
				lo, hi = math.min(lo, h), math.max(hi, h)
			end
		end
	end
	return hi - lo <= rise
end

describe("Zbójecki Kanion: the edges", function()
	it("meets the Meadows' and Mill Vale's grounds, open over most of both edges", function()
		local open, count = 0, 0
		for x = 780, 2440, 8 do
			local a, freeA = at(x, 1007)
			local b, freeB = at(x, 1009)
			if math.abs((a :: number) - (b :: number)) > 3 then
				error(`step at x {x}: {a} / {b}`)
			end
			count += 1
			if freeA ~= freeB then
				-- (the two walls end within a few studs of each other)
				local _, near = at(x + 8, 1007)
				local _, near2 = at(x - 8, 1007)
				expect(near ~= near2 or near == freeB).toBe(true)
			elseif freeA then
				open += 1
			end
		end
		expect(open / count > 0.8).toBe(true)
		open, count = 0, 0
		for z = 1016, 2190, 8 do
			local a, freeA = at(599, z)
			local b, freeB = at(601, z)
			if math.abs((a :: number) - (b :: number)) > 3 then
				error(`step at z {z}: {a} / {b}`)
			end
			count += 1
			open += if freeA and freeB then 1 else 0
		end
		expect(open / count > 0.6).toBe(true)
	end)

	it("every road of it is walkable, the trakt from the Meadows' road onto Mill Vale's coast road", function()
		for i, road in data.areas.roads do
			walkRoad(road.points, land.x, land.z, `road {i}`)
		end
		local trakt = data.areas.roads[1].points
		local north = Areas.roads[#Areas.roads - 1].points -- (the haven's road stays the last)
		walkRoad(north, 1608, 0, "the Meadows' part")
		expect(math.abs(north[#north - 1] + 1608 - (trakt[1] + land.x)) < 12).toBe(true)
		local vRoads = LandTerrain.data("millvale").areas.roads
		local west = vRoads[#vRoads].points
		walkRoad(west, vale.x, vale.z, "Mill Vale's part")
		local n = #trakt
		expect(math.abs(west[2] + vale.z - (trakt[n] + land.z)) < 8).toBe(true)
		-- it ends on Nadmorski Trakt (road 9), which goes on to Port Mgieł
		local coast, joined = vRoads[9].points, false
		for i = 1, #coast - 1, 2 do
			joined = joined or (coast[i] == west[#west - 1] and coast[i + 1] == west[#west])
		end
		expect(joined).toBe(true)
	end)
end)

describe("Zbójecki Kanion: the canyon", function()
	local gorge = data.shape.gorges[1].pts

	it("is wide and level enough to fight in all along, its brook wadeable", function()
		for i = 1, #gorge - 1 do
			local a, b = gorge[i], gorge[i + 1]
			expect(a.half * 2 >= 56).toBe(true)
			local x, z = (a.x + b.x) / 2, (a.z + b.z) / 2
			if math.abs(z) < 420 and not level(x, z, 20, 4.5) then
				error(`the floor is not level round ({x}, {z})`)
			end
		end
		expect(data.areas.streams[1].depth <= 1.2).toBe(true)
	end)

	it("every part of its floor has a walkable way out, by at least three ways", function()
		-- a flood over the land and the Meadows' south from the trakt, climbing no more than a walker does
		local X1, Z1, X2, Z2 = 1500, 940, 2480, 2130
		local nx, nz = (X2 - X1) // STEP, (Z2 - Z1) // STEP
		local h: { number } = table.create(nx * nz, 0)
		local free: { boolean } = table.create(nx * nz, false)
		for k = 0, nz - 1 do
			for i = 0, nx - 1 do
				local y, ok = at(X1 + (i + 0.5) * STEP, Z1 + (k + 0.5) * STEP)
				h[k * nx + i + 1] = y or 0
				free[k * nx + i + 1] = ok and y ~= nil
			end
		end
		local function index(x: number, z: number): number
			return ((z - Z1) // STEP) * nx + (x - X1) // STEP + 1
		end
		-- the cells reached from `from` (a set), never entering a `shut` one
		local function flood(from: number, shut: ((i: number) -> boolean)?): { [number]: boolean }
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
					if
						not seen[to]
						and free[to]
						and math.abs(h[to] - h[c]) <= WALK * STEP
						and not (shut and shut(to))
					then
						seen[to] = true
						table.insert(queue, to)
					end
				end
			end
			return seen
		end
		local reached = flood(index(1680, 1560))
		local floorCells = 0
		for k = 0, nz - 1 do
			for i = 0, nx - 1 do
				local x, z = X1 + (i + 0.5) * STEP - land.x, Z1 + (k + 0.5) * STEP - land.z
				local c = k * nx + i + 1
				local inside, y = L.T.gorgeFloor(x, z)
				if inside and free[c] and math.abs(h[c] - y) < 3 then
					floorCells += 1
					if not reached[c] then
						error(`no way out of the canyon at ({x // 1}, {z // 1})`)
					end
				end
			end
		end
		expect(floorCells > 2000).toBe(true)
		-- each way alone leads out of it: from the floor at (372, -30) with the others shut off
		local ways = {
			{ x = 470, z = -560, r = 60 }, -- the head
			{ x = 250, z = -214, r = 40 }, -- the west ramp
			{ x = 400, z = -180, r = 40 }, -- the east ramp
			{ x = 350, z = 245, r = 40 }, -- the goats' trail
			{ x = 140, z = 390, r = 80 }, -- the mouth
		}
		local out = { index(1680, 1560), index(2160, 1560) } -- the trakt, the settlement's side
		local inside = index(372 + land.x, -30 + land.z)
		local alone = 0
		for keep = 1, #ways do
			local seen = flood(inside, function(c: number): boolean
				local i, k = (c - 1) % nx, (c - 1) // nx
				local x, z = X1 + (i + 0.5) * STEP - land.x, Z1 + (k + 0.5) * STEP - land.z
				for w, way in ways do
					if w ~= keep and (x - way.x) ^ 2 + (z - way.z) ^ 2 < way.r * way.r then
						return true
					end
				end
				return false
			end)
			if seen[out[1]] or seen[out[2]] then
				alone += 1
			end
		end
		expect(alone >= 3).toBe(true)
	end)
end)

describe("Zbójecki Kanion: the camp, the wagon, the settlement", function()
	it("the camp's model stands on its site over the canyon, off the roads but by its gate", function()
		local found = nil
		for _, e in WorldModels.active() do
			if e.placement.id == "bandit_camp" then
				found = e
			end
		end
		local e = assert(found, "no bandit_camp")
		local S = data.sites
		expect({ e.placement.land, e.place.x, e.place.z, e.place.rot, e.place.scale }).toEqual({
			"banditlands",
			S.banditCamp.x + land.x,
			S.banditCamp.z + land.z,
			S.banditCamp.rot,
			1.55,
		})
		-- over the canyon: its ground 12+ studs above the floor beside it, the lip within 130 studs
		expect(L.height(S.banditCamp.x, S.banditCamp.z) - L.height(372, 0) > 12).toBe(true)
		-- the gate looks to the trakt: its way in ends within 40 studs of a road
		local camp = e.placement.camp :: any
		local gx, gz = WorldModels.artPoint(e.place, camp.door[1] / 1.55, camp.door[2] / 1.55)
		expect(L.T.roadDistance(gx - land.x, gz - land.z) < 40).toBe(true)
	end)

	it("nothing refers to their old places on the Meadows' square", function()
		local sites = Areas.sites :: { [string]: any }
		expect({ sites.banditCamp == nil, sites.wagon == nil }).toEqual({ true, true })
		expect((Areas.npcSpots :: any).merchant).toBeNil()
		for _, a in Areas.questAnchors :: { any } do
			expect(a.id ~= "wagon_goods").toBe(true)
		end
		for _, area in Areas.areas do
			expect(area.id ~= "meadows_banditroad").toBe(true)
		end
		for _, c in Areas.avoid do
			for _, old in { { 350, 470 }, { 172, 262 } } do
				expect((c.x - old[1]) ^ 2 + (c.z - old[2]) ^ 2 > 100).toBe(true)
			end
		end
		-- the new ones
		expect(data.areas.areas[1].id).toBe("meadows_banditroad")
		expect(data.areas.npcSpots.merchant ~= nil).toBe(true)
		expect(data.areas.questAnchors[1].id).toBe("wagon_goods")
		-- and no file of the game writes the old points any more
		local function scan(dir: string)
			for _, name in fs.readDir(dir) do
				local path = `{dir}/{name}`
				if fs.isDir(path) then
					scan(path)
				elseif string.sub(name, -5) == ".luau" and dir ~= "src/shared/Data/Localization" then
					local src = fs.readFile(path)
					for _, old in { "x = 350, z = 470", "x = 172, z = 262", "sites%.banditCamp", "sites%.wagon[^S]" } do
						if string.find(src, old) then
							error(`{path} still writes "{old}"`)
						end
					end
				end
			end
		end
		scan("src")
	end)

	it("the wagon, its merchant and his goods lie together beside the trakt", function()
		local w = data.sites.wagon
		local road = L.T.roadDistance(w.x, w.z)
		expect(road > 8 and road < 60).toBe(true)
		for _, p in { data.areas.npcSpots.merchant, data.areas.questAnchors[1] } do
			expect((p.x - w.x) ^ 2 + (p.z - w.z) ^ 2 < 14 * 14).toBe(true)
			expect(L.isWater(p.x, p.z)).toBe(false)
			expect(level(p.x, p.z, 6, 2)).toBe(true)
		end
	end)

	it(
		"a cover stands between every ambush and the trakt, off the road; the camp's loot and captive in its yard",
		function()
			local built: { [string]: any } = {}
			for _, b in assert(LandGen.get("banditlands")).builds do
				built[b.name] = b
			end
			local posts = GroundSpawns.ambushPosts(AllAreas.byMap.meadows, "meadows_banditroad")
			expect(#posts).toBe(4)
			for i, post in posts do
				local b = assert(built[`BanditCover_{i}`], `cover {i}`)
				local lx, lz = post.x, post.z - land.z
				expect((b.at.x - lx) ^ 2 + (b.at.z - lz) ^ 2 < 6 * 6).toBe(true)
				local d = L.T.roadDistance(b.at.x, b.at.z)
				expect(d > 1.5 and d < L.T.roadDistance(lx, lz)).toBe(true)
			end
			local camp = data.sites.banditCamp
			for _, name in { "BanditLoot", "BanditCaptive" } do
				local b = assert(built[name], name)
				expect((b.at.x - camp.x) ^ 2 + (b.at.z - camp.z) ^ 2 < 60 * 60).toBe(true)
			end
		end
	)

	it("the settlement: its houses on level ground round a wide green, room for a wagon stop, no monsters", function()
		local S = data.sites.settlement
		expect(level(S.x, S.z, 40, 2.5)).toBe(true)
		expect(level(data.sites.wagonStop.x, data.sites.wagonStop.z, 12, 2)).toBe(true)
		local homes = 0
		for _, b in assert(LandGen.get("banditlands")).builds do
			if b.tag == "home" then
				homes += 1
				expect(L.T.roadDistance(b.at.x, b.at.z) > 6).toBe(true)
				expect(L.isWater(b.at.x, b.at.z)).toBe(false)
			end
		end
		expect(homes).toBe(5)
		local kept = false
		for _, c in data.areas.avoid do
			kept = kept or (c.x == S.x and c.z == S.z and c.r >= 90)
		end
		expect(kept).toBe(true)
	end)
end)

-- 2026-12-25: the west, free until now, is the flood meadows between Krucze Pole and the canyon.
describe("Mokre Łęgi", function()
	local area = data.areas.areas[2]
	local S = data.sites.oldWillows
	local gen = assert(LandGen.get("banditlands"))

	it("fills the west of the land up to the canyon's ground, level 6-10, toads, boars and lynxes", function()
		expect({ area.id, area.lv }).toEqual({ "meadows_wetmeads", { 6, 10 } })
		expect(area.kinds).toEqual({ "swampToad", "boar", "lynx" })
		expect(area.rect[1] <= -968 and area.rect[2] <= -584 and area.rect[4] >= 400).toBe(true)
		local gap = data.areas.areas[1].rect[1] - area.rect[3]
		expect(gap >= 0 and gap < 20).toBe(true)
		-- groups in every quarter of it, not only round the pond
		local quarters = { 0, 0, 0, 0 }
		for _, s in Spawns.byMap.meadows do
			if s.areaId == area.id then
				local x, z = s.position.x, s.position.z - land.z
				quarters[(if x < -520 then 1 else 2) + (if z < -80 then 0 else 2)] += 1
			end
		end
		for i, n in quarters do
			expect({ i, n >= 4 }).toEqual({ i, true })
		end
	end)

	it("is gentle ground but for the banks of its ponds and its brook", function()
		for x = -840, -140, 28 do
			for z = -470, 260, 28 do
				if L.T.lakeDistance(x, z) > 24 and L.T.streamDistance(x, z) > 20 and L.slope(x, z, 4) > 0.5 then
					error(`steep at ({x}, {z}): {L.slope(x, z, 4)}`)
				end
			end
		end
	end)

	it("is wet: three reed ponds, pools round the largest, a wadeable brook into it, dry muddy wallows", function()
		for _, p in { { -560, 44 }, { -362, -432 }, { -872, -150 } } do
			expect({ p[1], L.isWater(p[1], p[2]) }).toEqual({ p[1], true })
		end
		local pools = 0
		for x = -720, -440, 8 do
			for z = -60, 170, 8 do
				if L.isWater(x, z) and L.T.lakeDistance(x, z) > 4 then
					pools += 1
				end
			end
		end
		expect(pools > 10).toBe(true)
		local brook = data.areas.streams[2]
		expect({ brook.id, brook.into, brook.depth <= 1.2 }).toEqual({ "wetBrook", "lake", true })
		expect(#data.shape.basins >= 4).toBe(true)
		for _, w in data.shape.basins do
			expect(L.isWater(w.x, w.z)).toBe(false)
			local rim = (L.height(w.x + w.rx + 4, w.z) + L.height(w.x - w.rx - 4, w.z)) / 2
			expect({ w.x, rim > L.height(w.x, w.z) }).toEqual({ w.x, true })
			expect({ w.x, L.T.material(w.x, w.z) }).toEqual({ w.x, "Mud" })
		end
	end)

	it("the Old Willows: level ground for the camp group and a free circle of 20 studs for an Elite", function()
		expect({ (area.landmark :: any).x, (area.landmark :: any).z }).toEqual({ S.x, S.z })
		local foe = area.foe :: any
		local rule = (MeadowsGrounds.grounds :: any).meadows_wetmeads.camp
		expect({ rule.kind, rule.at }).toEqual({ "swampToad", "oldWillows" })
		local camp = { x = S.x + rule.dx, z = S.z + rule.dz }
		expect(level(foe.x, foe.z, 20, 2.5)).toBe(true)
		expect(level(camp.x, camp.z, 16, 2.5)).toBe(true)
		-- the two do not overlap
		expect(math.sqrt((foe.x - camp.x) ^ 2 + (foe.z - camp.z) ^ 2) > 36).toBe(true)
		-- nothing solid stands in either, nor in the way in from the path (4 studs either side)
		local function solid(b: any, x: number, z: number, r: number): boolean
			for _, piece in b.bp.pieces do
				local px, _, pz = WorldKit.worldOf(b, piece.p[1], piece.p[2], piece.p[3])
				if piece.col ~= false and (px - x) ^ 2 + (pz - z) ^ 2 < r * r then
					return true
				end
			end
			return false
		end
		for _, b in gen.builds do
			expect({ b.name, solid(b, foe.x, foe.z, 20) }).toEqual({ b.name, false })
			expect({ b.name, solid(b, camp.x, camp.z, 16) }).toEqual({ b.name, false })
			for x = -312, S.x, 4 do
				expect({ b.name, solid(b, x, -198, 4) }).toEqual({ b.name, false })
			end
		end
		expect(L.T.roadDistance(S.x - 50, S.z) < 10).toBe(true)
	end)

	it("the trakt through its south stays free of its groups; its own path joins the Toads' Mire's", function()
		local reach = Combat.variants.normal.aggroRange
		for _, s in Spawns.byMap.meadows do
			if s.areaId == area.id then
				local pts = data.areas.roads[1].points
				for i = 1, #pts - 3, 2 do
					local d = TerrainLayers.segDist(
						pts[i],
						pts[i + 1],
						pts[i + 2],
						pts[i + 3],
						s.position.x,
						s.position.z - land.z
					)
					-- (past the Meads' last bend the canyon's edge and Mill Vale's have their own rules)
					if pts[i] <= -26 and pts[i + 2] >= -940 then
						expect({ s.id, d > reach + 12 }).toEqual({ s.id, true })
					end
				end
			end
		end
		local path = data.areas.roads[6].points
		local own: any = nil
		for _, road in Areas.roads do
			local p = road.points
			if math.abs(p[#p - 1] - path[#path - 1]) < 8 and p[#p] > 1008 and road.width == 8 then
				own = p
			end
		end
		assert(own, "no path of the Meadows to it")
		walkRoad(own, 1608, 0, "the Meadows' part of the path")
		local joined = false
		for _, road in Areas.roads do
			for i = 1, #road.points - 1, 2 do
				if road.points ~= own and road.points[i] == own[1] and road.points[i + 1] == own[2] then
					joined = true
				end
			end
		end
		expect(joined).toBe(true)
	end)
end)

describe("Zbójecki Kanion: room and cost", function()
	it(
		"the builds: fewer parts than a ring land's budget, every crossing with its bridge or ford, the names there",
		function()
			local gen = assert(LandGen.get("banditlands"))
			expect(gen.parts < 3000).toBe(true)
			for _, c in L.T.crossings() do
				local found = false
				for _, b in gen.builds do
					found = found or (b.tag == "bridge" and math.abs(b.at.x - c.x) < 8 and math.abs(b.at.z - c.z) < 8)
				end
				expect({ c.x, c.z, found }).toEqual({ c.x, c.z, true })
			end
			local pl = require("../src/shared/Data/Localization/pl") :: { [string]: string }
			local en = require("../src/shared/Data/Localization/en") :: { [string]: string }
			local keys = { land.nameKey, data.areas.areas[1].nameKey, data.areas.areas[2].nameKey }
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
			expect(pl["area.meadows_banditroad"]).toBe("Zbójecki Kanion")
		end
	)
end)
