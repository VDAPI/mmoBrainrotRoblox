--!strict
-- Open world (Data/WorldLayout; the only world since 2026-12-17): the Meadows' hunting grounds as their monsters' homes (PLAN §10, §11):
-- Logic/GroundSpawns' groups (counts, sizes, posts, pack loops, ambush pairs, walking) and the set dressing of
-- Logic/MeadowsGen/Grounds (inside its ground, off the roads, off the posts and loops, on the ground, in budget).

local AreaProfiles = require("../src/shared/Data/AreaProfiles")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local GroundSpawns = require("../src/shared/Logic/GroundSpawns")
local Grounds = require("../src/shared/Logic/MeadowsGen/Grounds")
local Maps = require("../src/shared/Data/Maps")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local MeadowsGen = require("../src/shared/Logic/MeadowsGen")
local MeadowsGrounds = require("../src/shared/Data/MeadowsGrounds")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local Monsters = require("../src/shared/Data/Monsters")
local PerfBudgets = require("./PerfBudgets")
local PerfCells = require("../tools/PerfCells")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local DATA = Areas.byMap.meadows
local MAP = assert(Maps.get("meadows"))

local function generated(): { any }
	local list = AreaSpawns.region(DATA, MAP.size)
	for _, s in AreaSpawns.lairs(DATA) do
		table.insert(list, s)
	end
	return list
end

local ON = GroundSpawns.apply(DATA, generated())

-- 2026-12-25: the least distance of (x, z) from the roads and brooks round it, its land's or the square's.
local function clearOf(x: number, z: number, d: number): boolean
	local ground = Areas.groundAt(DATA, x, z)
	return not AreaSpawns.nearRoad(ground.roads, x, z, d) and not AreaSpawns.nearStream(ground.streams, x, z, d)
end

local function areaOf(id: string): any
	for _, a in DATA.areas do
		if a.id == id then
			return a
		end
	end
	return nil
end

local function inRect(area: any, x: number, z: number): boolean
	local r = area.rect
	return x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4]
end

local function distSeg(px: number, pz: number, ax: number, az: number, bx: number, bz: number): number
	local dx, dz = bx - ax, bz - az
	local l2 = dx * dx + dz * dz
	local t = if l2 > 0 then math.clamp(((px - ax) * dx + (pz - az) * dz) / l2, 0, 1) else 0
	return math.sqrt((px - ax - dx * t) ^ 2 + (pz - az - dz * t) ^ 2)
end

-- To the nearest road's edge, on the square or on the land under the point (Data/Lands).
local function roadDistance(x: number, z: number): number
	local def = Areas.groundAt(DATA, x, z)
	if def == DATA then
		return MeadowsTerrain.roadDistance(x, z)
	end
	local best = math.huge
	for _, road in def.roads do
		local p = road.points
		for i = 1, #p - 3, 2 do
			best = math.min(best, distSeg(x, z, p[i], p[i + 1], p[i + 2], p[i + 3]) - road.width / 2)
		end
	end
	return best
end

describe("Meadows grounds: groups (open world)", function()
	it("is the live list (one world, 2026-12-17): Data/Spawns holds the grounds' groups", function()
		local n = 0
		for _, s in Spawns.byMap.meadows do
			-- the tunnels' groups (tests/tunnelway) and the wilds' herds (tests/wilds) are not the grounds'
			if s.tunnel == nil and string.sub(s.id, 1, 5) ~= "wild_" then
				n += 1
			end
		end
		-- (2026-12-23: and the Elites with their own place in the monster camps' models)
		expect(n).toBe(#ON + #AreaSpawns.placeElites(DATA))
	end)

	it("gives every ruled ground exactly its count, ~1.5-2x today's monsters (§11)", function()
		for _, area in DATA.areas do
			local ground = MeadowsGrounds.grounds[area.id]
			if ground then
				local groups, mean = 0, 0
				for _, s in ON do
					if s.areaId == area.id then
						groups += 1
						expect(s.role ~= nil).toBe(true)
						mean += GroundSpawns.meanSize((assert(s.sizes, "s.sizes missing")))
						for size in assert(s.sizes, "s.sizes missing") do
							if size < 3 or size > 8 then
								error(`{s.id}: size {size} outside 3-8`)
							end
						end
					end
				end
				expect(groups).toBe(ground.groups)
				-- today: the generated groups plus AreaSpawns.extraGroups, sized by the profile
				local before = 0
				for _, s in generated() do
					if s.areaId == area.id then
						before += 1
					end
				end
				local profile = AreaProfiles.get(area.profile)
				local today = (before + AreaSpawns.extraGroups(before))
					* GroundSpawns.meanSize(if profile then profile.sizeWeights else AreaSpawns.GROUP_SIZE_WEIGHTS)
				local ratio = mean / today
				if ratio < 1.5 or ratio > 2.2 then
					error(`{area.id}: {mean} monsters on average vs {today} today (x{ratio})`)
				end
			end
		end
	end)

	it("keeps the hideouts' spawners and every group's members of a real kind of its ground", function()
		local lairs = 0
		for _, s in ON do
			if s.lair then
				lairs += 1
			else
				local area = areaOf((assert(s.areaId, "s.areaId missing")))
				for _, kind in assert(s.members, "s.members missing") do
					expect(table.find(area.kinds, kind) ~= nil).toBe(true)
					expect(Monsters.get(kind) ~= nil).toBe(true)
				end
				expect(#assert(s.members, "s.members missing")).toBe(s.count)
			end
		end
		expect(lairs).toBe(#AreaSpawns.lairs(DATA))
	end)

	it("puts the camp first, so the pack leader Elite leads the bandits' chief and the goblins' hoard", function()
		local first: { [string]: any } = {}
		for _, s in ON do
			if s.areaId and not first[s.areaId] then
				first[s.areaId] = s
			end
		end
		expect(first.meadows_banditroad.role).toBe("camp")
		expect(first.meadows_goblincamp.role).toBe("camp")
		expect(first.meadows_wolfhills.role).toBe("camp") -- the wolves in their lair (wolf_den)
	end)

	it("finds a loop for every pack and two ambush pairs on the merchant road", function()
		for id, ground in MeadowsGrounds.grounds do
			if ground.packs then
				expect(#GroundSpawns.packRoutes(DATA, id)).toBe(ground.packs.count)
			end
			if ground.ambush then
				expect(#GroundSpawns.ambushPosts(DATA, id)).toBe(ground.ambush.pairs * 2)
			end
		end
	end)

	it("walks the packs over dry ground inside their ground, off roads and water", function()
		for _, s in ON do
			local route = s.route
			local area = areaOf((assert(s.areaId, "s.areaId missing")))
			-- (2026-12-25: the packs on the lands walk their land's ground: tests/landgrounds.spec)
			if route and not area.land then
				expect(#route >= 3).toBe(true)
				expect(s.kind ~= nil).toBe(true)
				for i, p in route do
					local q = route[i % #route + 1]
					local len = math.sqrt((q[1] - p[1]) ^ 2 + (q[2] - p[2]) ^ 2)
					local n = math.max(1, math.ceil(len / GroundSpawns.ROUTE_STEP))
					for k = 0, n do
						local x, z = p[1] + (q[1] - p[1]) * k / n, p[2] + (q[2] - p[2]) * k / n
						if not inRect(area, x, z) or not MapTerrain.walkable("meadows", x, z) then
							error(`{s.id}: leg {i} leaves dry ground at {x}, {z}`)
						end
						if not clearOf(x, z, 2) then
							error(`{s.id}: leg {i} crosses a road or a brook at {x}, {z}`)
						end
					end
				end
			end
		end
	end)

	it("sets every ambush on both sides of its road, off the road, paired with the group across", function()
		local byId: { [string]: any } = {}
		for _, s in ON do
			byId[s.id] = s
		end
		local n = 0
		for _, s in ON do
			if s.role == "ambush" then
				n += 1
				expect(s.post).toBe(true)
				local partner = byId[assert(s.partner, "s.partner missing")]
				expect(partner.partner).toBe(s.id)
				-- (2026-12-25: the bandits' trakt runs over their own land, Zbójecki Kanion)
				local d = roadDistance(s.position.x, s.position.z)
				expect(d > 4 and d < 20).toBe(true)
				-- across the road: the line between the two crosses it
				local mx, mz = (s.position.x + partner.position.x) / 2, (s.position.z + partner.position.z) / 2
				expect(roadDistance(mx, mz) < 0).toBe(true)
				expect(MapTerrain.walkable("meadows", s.position.x, s.position.z)).toBe(true)
				local arrive = areaOf((assert(s.areaId, "s.areaId missing"))).arrive
				expect((s.position.x - arrive.x) ^ 2 + (s.position.z - arrive.z) ^ 2 > 60 * 60).toBe(true)
			end
		end
		expect(n).toBe(4)
	end)

	it("waits at the camps on dry ground", function()
		for _, s in ON do
			if s.role == "camp" then
				expect(s.post).toBe(true)
				expect(MapTerrain.walkable("meadows", s.position.x, s.position.z)).toBe(true)
			end
		end
	end)

	it("steps a walk along its loop, resting on every waypoint", function()
		local route = { { 0, 0 }, { 10, 0 }, { 10, 10 } }
		local walk = GroundSpawns.startWalk(route)
		expect(walk.index).toBe(2)
		GroundSpawns.step(route, walk, 1, 4, function()
			return 5
		end)
		expect(walk.x).toBe(4)
		GroundSpawns.step(route, walk, 2, 4, function()
			return 5
		end)
		expect(walk.x).toBe(10)
		expect(walk.wait).toBe(5)
		expect(walk.index).toBe(3)
		expect(GroundSpawns.step(route, walk, 3, 4, function()
			return 5
		end)).toBe(false)
		GroundSpawns.step(route, walk, 2, 4, function()
			return 5
		end) -- rest over
		GroundSpawns.step(route, walk, 10, 4, function()
			return 1
		end)
		expect(walk.z).toBe(10)
		expect(walk.index).toBe(1) -- the loop closes
	end)

	it("puts the first member in front and the others behind it, apart", function()
		local seen: { { number } } = {}
		for i = 1, 8 do
			local x, z = GroundSpawns.slot(i, 0, 1, 5)
			if i == 1 then
				expect(z > 0).toBe(true)
			else
				expect(z < 0.01).toBe(true)
			end
			for _, p in seen do
				expect((x - p[1]) ^ 2 + (z - p[2]) ^ 2 > 2 * 2).toBe(true)
			end
			table.insert(seen, { x, z })
		end
	end)
end)

describe("Meadows grounds: set dressing (open world)", function()
	local all = MeadowsGen.all()
	local plan = Grounds.plan(true)
	local scenes: { any } = {}
	for _, b in all do
		if b.tag == "ground" then
			table.insert(scenes, b)
		end
	end
	local counts = MeadowsGen.counts()

	it("dresses every ground, within its budget", function()
		expect(#scenes).toBe(#plan.builds)
		-- (2026-12-25: a ground on a land is dressed with its land, Logic/LandGenRing, Logic/LandDress: tests/landgrounds.spec)
		for _, area in Areas.square.meadows.areas do
			local report = plan.report[area.id]
			expect(report ~= nil).toBe(true)
			expect(report.scenes >= 8).toBe(true)
			expect(report.client <= Grounds.BUDGET.client).toBe(true)
			expect(report.shell <= Grounds.BUDGET.shell).toBe(true)
		end
		-- the server budget holds with the scenes (portals, cave mouths, signposts ~300 more)
		expect(counts.shell + 300 <= (MAP.maxParts or 0)).toBe(true)
	end)

	it("stands every scene in its ground, on the ground, off the roads and the water", function()
		for _, b in scenes do
			local area: any = nil
			for _, a in DATA.areas do
				if string.find(b.name, a.id, 1, true) then
					area = a
				end
			end
			expect(area ~= nil).toBe(true)
			expect(inRect(area, b.at.x, b.at.z)).toBe(true)
			expect(math.abs(b.at.y - MeadowsTerrain.height(b.at.x, b.at.z)) < 0.01).toBe(true)
			expect(MeadowsTerrain.isWater(b.at.x, b.at.z)).toBe(false)
			for _, piece in b.bp.pieces do
				local wx = b.at.x
					+ math.cos(math.rad(b.at.rot)) * piece.p[1]
					+ math.sin(math.rad(b.at.rot)) * piece.p[3]
				local wz = b.at.z
					- math.sin(math.rad(b.at.rot)) * piece.p[1]
					+ math.cos(math.rad(b.at.rot)) * piece.p[3]
				if MeadowsTerrain.roadDistance(wx, wz) < -0.5 then
					error(`{b.name}: a piece on the road at {wx}, {wz}`)
				end
			end
		end
	end)

	it("keeps off the spawn points and the packs' loops", function()
		for _, b in scenes do
			local cover = string.find(b.name, "Ground_cover_", 1, true) ~= nil
			for _, s in ON do
				if s.lair == nil then
					local d = math.sqrt((b.at.x - s.position.x) ^ 2 + (b.at.z - s.position.z) ^ 2)
					local least = if cover then 3 else 6
					if d < least then
						error(`{b.name} stands {d} from group {s.id}`)
					end
				end
				local route = s.route
				if route then
					for i, p in route do
						local q = route[i % #route + 1]
						if distSeg(b.at.x, b.at.z, p[1], p[2], q[1], q[2]) < Grounds.ROUTE_GAP then
							error(`{b.name} stands on the loop of {s.id}`)
						end
					end
				end
			end
		end
	end)

	it("keeps the Meadows within their per-cell budgets (tests/PerfBudgets) with the scenes", function()
		local r = PerfCells.analyse("meadows", all)
		local b = assert(PerfBudgets.of("meadows"))
		local w = r.worst
		expect(r.totals.shell <= b.shell).toBe(true)
		expect(w.shell.shell <= b.cellShell).toBe(true)
		expect(w.client.shell + w.client.detail + w.client.fine <= b.cellClient).toBe(true)
		expect(w.lights.lights <= b.cellLights).toBe(true)
		expect(PerfCells.clientParts(r, "low", "mid") <= b.lowParts).toBe(true)
	end)

	it("adds no light and keeps the cover between each ambush and its road", function()
		-- (2026-12-25: the bandits' ambushes and their covers stand on their land: tests/banditlands.spec)
		local covers = 0
		for _, b in scenes do
			expect(#b.bp.lights).toBe(0)
			if string.find(b.name, "Ground_cover_", 1, true) then
				covers += 1
				expect(MeadowsTerrain.roadDistance(b.at.x, b.at.z) > 0).toBe(true)
			end
		end
		expect(covers).toBe(0)
	end)
end)
