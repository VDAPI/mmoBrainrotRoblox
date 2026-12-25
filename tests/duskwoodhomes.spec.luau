--!strict
-- exp-bor (2026-12-17, docs/zespol/swiat/PLAN.md §10-§12): the Duskwood's hunting grounds as homes of their monsters,
-- built with the open world (Data/WorldLayout; the only world since 2026-12-17):
--   * every ground gets its scenes (DuskwoodGen/Homes) inside its area, on the ground, off the roads, the generated
--     group points and the story places, within its part budget; the server's shell stays within Data/Maps maxParts,
--   * the open world's relief (Data/Terrain/duskwood openRelief) roughens the flattest grounds, keeps off the roads
--     (no road gets steeper), the story places and arrivals stay walkable and every area still places its groups.

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local DuskwoodGen = require("../src/shared/Logic/DuskwoodGen")
local Homes = require("../src/shared/Logic/DuskwoodGen/Homes")
local Maps = require("../src/shared/Data/Maps")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Shapes = require("../src/shared/Data/Terrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local DATA = Areas.square.duskwood
local SHAPE = Shapes.byMap.duskwood
local MAP = assert(Maps.get("duskwood"))

type Snapshot = {
	T: any,
	builds: { any },
	parts: { [string]: { pieces: number, shell: number, scenes: number } },
	counts: { shell: number, detail: number, fine: number, builds: number, lights: number },
	groups: { any },
}

-- Everything the open layout builds, taken once; the live layout is restored at once (the specs share one process).
local function take(on: boolean): Snapshot
	RegionTerrain.forceLayout("duskwood", on)
	DuskwoodGen.reset()
	local ok, result = pcall(function(): Snapshot
		return {
			T = assert(RegionTerrain.get("duskwood")),
			builds = DuskwoodGen.all(),
			parts = DuskwoodGen.homeParts(),
			counts = DuskwoodGen.counts(),
			groups = AreaSpawns.region(DATA, MAP.size),
		}
	end)
	RegionTerrain.forceLayout("duskwood", nil)
	DuskwoodGen.reset()
	if not ok then
		error(result)
	end
	return result :: Snapshot
end

local openSnap: Snapshot? = nil
local function opened(): Snapshot
	if not openSnap then
		openSnap = take(true)
	end
	return openSnap :: Snapshot
end

local function areaOf(id: string): any
	for _, a in DATA.areas do
		if a.id == id then
			return a
		end
	end
	return nil
end

-- The ground the relief was made for (2026-12-17); the grounds round it grew on 2026-12-25 over ground with its own.
local RELIEF: { [string]: { number } } = {
	duskwood_crossroads = { 80, -280, 515, -20 },
	duskwood_ruins = { -400, -780, 60, -150 },
	duskwood_werethicket = { -760, -780, -410, 400 },
	duskwood_witchmarsh = { -220, 20, 300, 195 },
}

local function sd(T: any, rect: { number }): number
	local n, sum, sq = 0, 0, 0
	for x = rect[1], rect[3], 16 do
		for z = rect[2], rect[4], 16 do
			if not T.isWater(x, z) and T.inside(x, z, 8) then
				local h = T.height(x, z)
				n += 1
				sum += h
				sq += h * h
			end
		end
	end
	local m = sum / n
	return math.sqrt(sq / n - m * m)
end

describe("Duskwood homes (exp-bor, open world only)", function()
	it("gives every hunting ground its scenes within its part budget", function()
		local snap = opened()
		expect(snap.T.open).toBe(true)
		for _, area in DATA.areas do
			local recipe = Homes.RECIPES[area.id]
			assert(recipe, `{area.id} has no scenes`)
			local want = 0
			for _, step in recipe do
				want += step[2]
			end
			local used = snap.parts[area.id]
			assert(used, `{area.id}: no scene placed`)
			if used.scenes < math.ceil(want * 0.75) then
				error(`{area.id}: {used.scenes} of {want} scenes`)
			end
			local budget = Homes.budget(area.id) -- (2026-12-25: the grounds that doubled carry twice the scenes)
			expect(used.pieces <= budget.pieces).toBe(true)
			expect(used.shell <= budget.shell).toBe(true)
		end
		-- every kind drawn somewhere and every recipe kind known
		for _, recipe in Homes.RECIPES do
			for _, step in recipe do
				assert(Homes.KINDS[step[1]] and Homes.RADIUS[step[1]], `unknown scene kind {step[1]}`)
			end
		end
	end)

	it("keeps the server's shell within maxParts (generator shell + 300)", function()
		local c = opened().counts
		if c.shell + 300 > assert(MAP.maxParts, "MAP.maxParts missing") then
			error(`open shell {c.shell} + 300 > {MAP.maxParts}`)
		end
	end)

	it("stands every scene in its area, on the ground, off roads, group points and story places", function()
		local snap = opened()
		local T = snap.T
		local n = 0
		for _, b in snap.builds do
			if b.tag ~= "hunthome" then
				continue
			end
			n += 1
			local x, z = b.at.x, b.at.z
			local short, kind = string.match(b.name, "^Home_([%w]+)_%d+_(%w+)$")
			assert(short and kind, `odd scene name {b.name}`)
			local area = assert(areaOf(`duskwood_{short}`), b.name)
			local r = Homes.RADIUS[kind]
			local rect = area.rect
			expect(x >= rect[1] and x <= rect[3] and z >= rect[2] and z <= rect[4]).toBe(true)
			expect(math.abs(b.at.y - T.height(x, z)) <= 1).toBe(true)
			if AreaSpawns.nearRoad(DATA.roads, x, z, r) then
				error(`{b.name} on a road`)
			end
			for _, g in snap.groups do
				if (g.position.x - x) ^ 2 + (g.position.z - z) ^ 2 < (r + 8) ^ 2 then
					error(`{b.name} on group {g.id}`)
				end
			end
			for _, a in DATA.questAnchors or {} do
				if (a.x - x) ^ 2 + (a.z - z) ^ 2 < (r + 4) ^ 2 then
					error(`{b.name} on the quest anchor {a.id}`)
				end
			end
			if kind ~= "stiltHut" and not T.walkable(x, z) then
				error(`{b.name} not on walkable ground`)
			end
		end
		expect(n >= 60).toBe(true) -- (2026-12-25: 80 before two grounds moved to Stary Bór, tests/oldwood.spec)
	end)
end)

describe("Duskwood open relief (exp-bor, PLAN §12 upland)", function()
	it("roughens the flattest grounds and keeps every road as walkable as before", function()
		local On = opened().T
		-- (2026-12-17, one world: against the engine without the open world, `open` off)
		local Off = RegionTerrain.new(SHAPE, DATA, { open = false })
		for id, rect in RELIEF do
			if sd(On, rect) < sd(Off, rect) * 1.1 then
				error(`{id} no rougher in the open world`)
			end
		end
		local steepOn, steepOff = 0, 0
		for ri in DATA.roads do
			local line = On.roadLine(ri)
			local s = 0
			while s < line.length do
				local x, z = TerrainLayers.pointAt(line, s)
				if On.slope(x, z, 2) > RegionTerrain.WALKABLE_SLOPE then
					steepOn += 1
				end
				if Off.slope(x, z, 2) > RegionTerrain.WALKABLE_SLOPE then
					steepOff += 1
				end
				s += 4
			end
		end
		if steepOn > steepOff then
			error(`roads: {steepOn} steep samples in the open world, {steepOff} live`)
		end
	end)

	it("lies inside the hunting grounds, 40+ studs off the roads", function()
		local relief = assert(SHAPE.openRelief, "SHAPE.openRelief missing")
		local all: { any } = {}
		for _, h in relief.hills or {} do
			table.insert(all, h)
		end
		for _, b in relief.basins or {} do
			table.insert(all, b)
		end
		for _, h in all do
			local inside = false
			for _, a in DATA.areas do
				local r = a.rect
				if h.x >= r[1] and h.x <= r[3] and h.z >= r[2] and h.z <= r[4] then
					inside = true
				end
			end
			expect(inside).toBe(true)
			if AreaSpawns.nearRoad(DATA.roads, h.x, h.z, 40) then
				error(`relief at {h.x}, {h.z} within 40 studs of a road`)
			end
		end
	end)

	it("keeps the story places, arrivals and respawns walkable and every area's groups", function()
		local snap = opened()
		local T = snap.T
		for name, spot in DATA.npcSpots or {} do
			if not T.walkable(spot.x, spot.z) then
				error(`NPC place {name} not walkable in the open world`)
			end
		end
		for _, a in DATA.areas do
			if not T.walkable(a.arrive.x, a.arrive.z) then
				error(`{a.id} arrival not walkable in the open world`)
			end
		end
		local per: { [string]: number } = {}
		for _, g in snap.groups do
			per[g.areaId] = (per[g.areaId] or 0) + 1
		end
		for _, a in DATA.areas do
			expect(per[a.id]).toBe(a.groups)
		end
	end)
end)
