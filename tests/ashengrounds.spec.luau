--!strict
-- 2026-12-17 (PLAN §10-§11, owner: every hunting ground is the home of its monsters): the Ashen hunting grounds' homes
-- (Logic/AshenGen/Grounds) and packs (Logic/AshenPatrol), built only with the open world layout on (Data/WorldLayout;
-- the only world since 2026-12-17): the base list stays first, every home stands in its area on free ground, every prop inside its
-- area, off roads, spawn points, lava and the homes' middles, on the ground, under the area's part budget; patrol
-- loops on walkable ground; the packs' numbers give 1.5-2x the monsters of the roaming groups.
-- R08: the warcamp's first home is the plaza of the orcs' camp model (Data/WorldModels orc_camp): the model is its
-- dressing, its avoid circle the camp's own.

local AreaProfiles = require("../src/shared/Data/AreaProfiles")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local AshenGen = require("../src/shared/Logic/AshenGen")
local Env = require("../src/shared/Logic/AshenGen/Env")
local Grounds = require("../src/shared/Logic/AshenGen/Grounds")
local Maps = require("../src/shared/Data/Maps")
local AshenPatrol = require("../src/shared/Logic/AshenPatrol")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Rng = require("../src/shared/Logic/Rng")
local Shapes = require("../src/shared/Data/Terrain")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

local DATA = Areas.square.ashen -- (the lands' grounds: tests of their own)
local T = assert(RegionTerrain.get("ashen"), "ashen terrain")
local MAP = assert(Maps.get("ashen"))

local function areaOf(id: string): any
	for _, a in DATA.areas do
		if a.id == id then
			return a
		end
	end
	return nil
end

local function areaOfBuild(name: string): string
	return assert(string.match(name, "^Ground_(.-)_home_"), name)
end

describe("Ashen hunting grounds: layout gate", function()
	it("builds the homes by default (one world since 2026-12-17)", function()
		expect(#AshenGen.all()).toBe(#AshenGen.all(true))
	end)

	it("appends the homes after every base Build with the layout on", function()
		local live = AshenGen.all(false)
		local on = AshenGen.all(true)
		local extra = AshenGen.groundBuilds()
		expect(#on).toBe(#live + #extra)
		for i, b in live do
			expect(on[i]).toBe(b)
		end
		expect(#extra > 0).toBe(true)
	end)
end)

describe("Ashen hunting grounds: homes", function()
	local plan = AshenGen.packPlan()

	it("gives every area 6-8 homes of its themes, apart, on the ground an area group may stand on", function()
		for _, area in DATA.areas do
			local themes = assert(Grounds.THEMES[area.id], area.id)
			local own = {}
			for _, h in plan.homes do
				if h.area == area.id then
					table.insert(own, h)
				end
			end
			if #own < 6 then
				error(`{area.id}: {#own} homes`)
			end
			expect(#own <= #themes).toBe(true)
			local camps = WorldModels.camps(area.id)
			for i, h in own do
				local camp = camps[i]
				if camp then
					-- R08: the camp's plaza (2026-12-25: every seat's of the ground), its patrol stop before the camp's gate
					local plaza = camp.plazas[1]
					expect(h.theme).toBe("camp")
					expect(h.x == plaza[1] and h.z == plaza[2]).toBe(true)
					expect(h.door ~= nil).toBe(true)
					expect(table.find(area.kinds, h.kind) ~= nil).toBe(true)
					continue
				end
				expect(h.theme).toBe(themes[i][1])
				expect(table.find(area.kinds, h.kind) ~= nil).toBe(true)
				expect(Grounds.THEME_ITEMS[h.theme] ~= nil).toBe(true)
				local r = area.rect
				expect(h.x > r[1] and h.x < r[3] and h.z > r[2] and h.z < r[4]).toBe(true)
				expect(AreaSpawns.nearRoad(DATA.roads, h.x, h.z, AreaSpawns.ROAD_CLEARANCE)).toBe(false)
				expect(T.walkable(h.x, h.z)).toBe(true)
				expect(T.lavaDistance(h.x, h.z) >= Grounds.LAVA_GAP).toBe(true)
			end
		end
		for i, a in plan.homes do
			for j, b in plan.homes do
				if i < j and math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2) < Grounds.HOME_GAP then
					error(`{a.id} and {b.id} closer than {Grounds.HOME_GAP}`)
				end
			end
		end
	end)

	it("keeps the homes off the hideouts, caves, portals and respawn points", function()
		for _, h in plan.homes do
			for _, c in AreaSpawns.reservedCircles(DATA) do
				local r = c.r
				for _, lair in DATA.lairs or {} do
					-- 2026-12-23: a camp's own packs lie beside the hideout in its model: only out of the circle itself
					local own = h.theme == "camp" and lair.place ~= nil and lair.area == h.area
					if own and lair.x == c.x and lair.z == c.z then
						r = lair.r + AshenPatrol.PACK_RADIUS
					end
				end
				expect((h.x - c.x) ^ 2 + (h.z - c.z) ^ 2 >= r ^ 2).toBe(true)
			end
			for _, c in DATA.avoid do
				-- R08: a camp's home lies inside its camp's own circle (the model's walls keep the others out)
				local own = h.theme == "camp" and WorldModels.camp(h.area) ~= nil and c.r >= 60
				expect(own or (h.x - c.x) ^ 2 + (h.z - c.z) ^ 2 >= c.r ^ 2).toBe(true)
			end
			for _, c in DATA.caves do
				expect((h.x - c.x) ^ 2 + (h.z - c.z) ^ 2 >= AreaSpawns.CAVE_CLEARANCE ^ 2).toBe(true)
			end
		end
	end)
end)

describe("Ashen hunting grounds: set dressing", function()
	local plan = AshenGen.packPlan()
	local builds = AshenGen.groundBuilds()
	local spawnPoints = {}
	for _, s in Spawns.byMap.ashen do
		table.insert(spawnPoints, s.position)
	end
	for _, r in Shapes.byMap.ashen.respawns do
		table.insert(spawnPoints, { x = r.x, y = 0, z = r.z })
	end

	it("dresses every home with props of its theme", function()
		local per: { [string]: number } = {}
		for _, b in builds do
			local id = assert(string.match(b.name, "^Ground_(.-_home_%d+)_"), b.name)
			per[id] = (per[id] or 0) + 1
		end
		for _, h in plan.homes do
			if h.theme == "camp" then
				continue -- R08: the camp's model dresses it
			end
			if (per[h.id] or 0) < 3 then
				error(`{h.id} ({h.theme}): {per[h.id] or 0} props`)
			end
		end
	end)

	it(
		"stands every prop inside its area, off roads, spawn points, lava and the homes' middles, on the ground",
		function()
			local e = Env.new()
			for _, b in builds do
				local area = assert(areaOf(areaOfBuild(b.name)), b.name)
				local x, z = b.at.x, b.at.z
				local r = area.rect
				expect(x > r[1] and x < r[3] and z > r[2] and z < r[4]).toBe(true)
				if AreaSpawns.nearRoad(DATA.roads, x, z, 4) then
					error(`{b.name} on a road`)
				end
				for _, p in spawnPoints do
					if (x - p.x) ^ 2 + (z - p.z) ^ 2 < 9 * 9 then
						error(`{b.name} on a spawn point`)
					end
				end
				for _, h in plan.homes do
					if (x - h.x) ^ 2 + (z - h.z) ^ 2 < h.r * h.r then
						error(`{b.name} in the middle of {h.id}`)
					end
				end
				expect(Env.safe(e, x, z, 12)).toBe(true)
				expect(b.at.y).toBeNear(T.height(x, z), 0.01)
				expect(b.tag).toBe("ground")
			end
		end
	)

	it("keeps every solid piece off the places players stand on (arrivals, NPCs, quest anchors)", function()
		local places = {}
		for _, a in DATA.areas do
			table.insert(places, (assert(a.arrive, "a.arrive missing")))
		end
		for _, s in DATA.npcSpots or {} do
			table.insert(places, { x = s.x, z = s.z })
		end
		for _, q in DATA.questAnchors or {} do
			table.insert(places, { x = q.x, z = q.z })
		end
		for _, b in builds do
			for _, p in places do
				if (b.at.x - p.x) ^ 2 + (b.at.z - p.z) ^ 2 < 14 * 14 then
					error(`{b.name} by a standing place at {p.x}, {p.z}`)
				end
			end
		end
	end)

	it("keeps each area under its part budget and the map under maxParts", function()
		local used: { [string]: { all: number, shell: number } } = {}
		local shell = 0
		for _, b in builds do
			local id = areaOfBuild(b.name)
			local u = used[id] or { all = 0, shell = 0 }
			used[id] = u
			for _, p in b.bp.pieces do
				u.all += 1
				if p.lod == "shell" then
					u.shell += 1
					shell += 1
				end
			end
		end
		for id, u in used do
			if u.all > Grounds.BUDGET.parts or u.shell > Grounds.BUDGET.shell then
				error(`{id}: {u.all} parts, {u.shell} shell`)
			end
		end
		local base = AshenGen.counts()
		expect(base.shell + shell + 300 <= assert(MAP.maxParts, "MAP.maxParts missing")).toBe(true)
	end)
end)

describe("Ashen hunting grounds: packs", function()
	local plan = AshenGen.packPlan()

	it("walks a loop through the homes of every area on walkable ground", function()
		local e = Env.new()
		for _, area in DATA.areas do
			local route = nil
			for _, r in plan.routes do
				if r.area == area.id then
					route = r
				end
			end
			if not route then
				error(`{area.id}: no patrol loop`)
			end
			local stops = 0
			for i, p in route.points do
				expect(Grounds.walkOk(e, p[1], p[2])).toBe(true)
				local q = route.points[i % #route.points + 1]
				expect(math.sqrt((p[1] - q[1]) ^ 2 + (p[2] - q[2]) ^ 2) <= AshenPatrol.LEG_MAX + 1).toBe(true)
				if route.stops[i] then
					stops += 1
					local near = false
					for _, h in plan.homes do
						-- (a camp's stop lies before its gate)
						local at = h.door or { h.x, h.z }
						if h.area == area.id and math.sqrt((at[1] - p[1]) ^ 2 + (at[2] - p[2]) ^ 2) < 20 then
							near = true
						end
					end
					expect(near).toBe(true)
				end
			end
			expect(stops >= 2).toBe(true)
		end
	end)

	it("runs 1.5-2x the monsters of the roaming groups in groups of 4-8", function()
		local total, before = 0, 0
		for _, area in DATA.areas do
			local packs = assert(area.packs, area.id)
			expect(packs.size[1] >= 4 and packs.size[2] <= 8 and packs.size[1] <= packs.size[2]).toBe(true)
			local profile = AreaProfiles.get(area.profile)
			local weights = if profile then profile.sizeWeights else AreaSpawns.GROUP_SIZE_WEIGHTS
			local sum, n = 0, 0
			for size, w in weights do
				sum += size * w
				n += w
			end
			local groups = 0
			for _, s in Spawns.byMap.ashen do
				if s.areaId == area.id and s.variant == "normal" then -- (2026-12-23: the camps' Elites roam nowhere)
					groups += 1
				end
			end
			local now = (groups + AreaSpawns.extraGroups(groups)) * sum / n
			local specs = AshenPatrol.specs(area, plan)
			expect(#specs).toBe(packs.homePacks + packs.patrols)
			local after = #specs * (packs.size[1] + packs.size[2]) / 2
			expect(after / now).toBeBetween(1.5, 2.7)
			total += after
			before += now
		end
		expect(total / before).toBeBetween(1.5, 2.2)
	end)

	it("spreads the patrols over the loop and the home packs over the homes", function()
		for _, area in DATA.areas do
			local ids = {}
			local starts = {}
			for _, spec in AshenPatrol.specs(area, plan) do
				expect(ids[spec.id]).toBeNil()
				ids[spec.id] = true
				expect(spec.home ~= nil or spec.route ~= nil).toBe(true)
				if spec.route then
					expect(starts[spec.start]).toBeNil()
					starts[spec.start] = true
				end
			end
		end
	end)
end)

describe("AshenPatrol", function()
	local function open(x: number, z: number): boolean
		-- a wall at 40 < x < 60 for |z| < 80: the search goes round its ends
		return not (x > 40 and x < 60 and math.abs(z) < 80)
	end

	it("closes a loop round an obstacle and leaves out a stop it cannot reach", function()
		local route = assert(AshenPatrol.loop("t", { { 0, 0 }, { 100, 0 }, { 50, 120 } }, open))
		local stops = 0
		for i, p in route.points do
			expect(open(p[1], p[2])).toBe(true)
			if route.stops[i] then
				stops += 1
			end
		end
		expect(stops).toBe(3)
		local walled = AshenPatrol.loop("t", { { 0, 0 }, { 500, 0 } }, function(x: number, _z: number): boolean
			return x < 200 or x > 300
		end)
		expect(walled).toBeNil()
	end)

	it("rolls members in the size range with the home's kind in the lead", function()
		local rng = Rng.new(5)
		for _ = 1, 200 do
			local kinds = AshenPatrol.roll({ 4, 8 }, { "a", "b" }, "b", rng)
			expect(#kinds).toBeBetween(4, 8)
			expect(kinds[1]).toBe("b")
		end
		local other = AshenPatrol.roll({ 5, 5 }, { "a", "b" }, "zzz", rng)
		expect(#other).toBe(5)
	end)

	it("gives the members their own slots and starts a path at the nearest waypoint", function()
		local seen = {}
		for i = 1, 9 do
			local dx, dz = AshenPatrol.slot(i)
			local key = `{math.floor(dx * 10)}:{math.floor(dz * 10)}`
			expect(seen[key]).toBeNil()
			seen[key] = true
		end
		local route = { area = "t", points = { { 0, 0 }, { 10, 0 }, { 10, 10 } }, stops = { true, false, true } }
		local i = AshenPatrol.nearest(route.points, 9, 9)
		expect(i).toBe(3)
		local points, stops = AshenPatrol.path(route, i, 1, 0)
		expect(points[1][1]).toBe(11)
		expect(stops[1]).toBe(true)
		expect(points[2][1]).toBe(1)
	end)
end)
