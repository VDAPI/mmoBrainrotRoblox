--!strict
-- Open world S1 prototype (Data/WorldLayout, docs/zespol/swiat/PLAN.md §3, §6): Wolf Gorge, the walked pass from the
-- city's north-west gate to Duskwood (Logic/PassTerrain, Data/Terrain/Passes, Data/WorldWays). Owner 2026-12-17
-- (Szepczące Łąki round the city): the ground a walker crosses is the city's cutting through its low northern ridge
-- (Logic/TownWays), Podgórze's road over the meadow (Data/Lands foothills, Logic/LandTerrain; no strip between the
-- squares any more) and Duskwood's terrain with its south canyon (Logic/RegionTerrain), the only part the pass shapes:
-- the floor is walkable all the way, the canyon's walls stand tall, the three grounds meet without a step, the
-- invisible walls keep off the floor, nothing changes with the prototype off.

local Areas = require("../src/shared/Data/Areas")
local CityGround = require("../src/shared/Logic/CityGround")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local PassGap = require("../src/shared/Logic/PassGap")
local PassTerrain = require("../src/shared/Logic/PassTerrain")
local Passes = require("../src/shared/Data/Terrain/Passes")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Shapes = require("../src/shared/Data/Terrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local ID = "wilczy_wawoz"
local pass = assert(PassTerrain.get(ID), "the Wolf Gorge pass")
local shape = Passes[ID]
local OFF = assert(WorldLayout.offset("duskwood", true))
local dusk = RegionTerrain.new(Shapes.byMap.duskwood, Areas.byMap.duskwood, { open = true })
local duskOff = RegionTerrain.new(Shapes.byMap.duskwood, Areas.byMap.duskwood)
local cityGround = CityGround.open()
local foothills = assert(Lands.get("foothills"))
local FH = assert(LandTerrain.get("foothills"))
local CITY_EDGE = -Town.city.size / 2
local DUSK_EDGE = foothills.z - foothills.hz

local function way(): WorldWays.Way
	for _, w in WorldWays do
		if w.id == ID then
			return w
		end
	end
	error("no way " .. ID)
end

-- The ground a walker stands on in the open world (world studs): the city's square with its cuttings, Podgórze,
-- Duskwood past Podgórze's north edge.
local function ground(x: number, z: number): number
	if z >= CITY_EDGE then
		return cityGround(x, z)
	elseif z >= DUSK_EDGE then
		return FH.worldHeight(x, z)
	end
	return dusk.height(x - OFF.x, z - OFF.z)
end

local function walkLine(off: number, from: number, to: number): { { number } }
	local out: { { number } } = {}
	local s = from
	while s <= to do
		local x, z, dx, dz = TerrainLayers.pointAt(pass.line, s)
		table.insert(out, { x - dz * off, z + dx * off, s })
		s += 4
	end
	return out
end

local function nearBoulder(x: number, z: number, extra: number): boolean
	for _, b in pass.boulders do
		if (x - b.x) ^ 2 + (z - b.z) ^ 2 < (b.r + extra) ^ 2 then
			return true
		end
	end
	return false
end

describe("Wolf Gorge: data", function()
	it("has one floor height per way point and positions on the way", function()
		local w = way()
		expect(#shape.floor).toBe(#w.pts)
		for _, at in
			{ shape.enter[1], shape.enter[2], shape.leave[1], shape.leave[2], shape.walls.from, shape.walls.to }
		do
			expect(at[1]).toBeBetween(1, #w.pts - 1)
		end
		expect(w.blend[1] < w.blend[2]).toBe(true)
		expect(w.blend[1]).toBeBetween(0, 1)
		expect(w.blend[2]).toBeBetween(0, 1)
	end)

	it("starts at the city's north-west gate and ends on Duskwood's land", function()
		local w = way()
		local gate
		for _, g in Town.city.gates do
			if g.id == "north" then
				gate = g
			end
		end
		assert(gate, "north gate")
		local first, last = w.pts[1], w.pts[#w.pts]
		expect(math.abs(first[1] - gate.x) + math.abs(first[2] - gate.z) < 4).toBe(true)
		expect(dusk.inside(last[1] - OFF.x, last[2] - OFF.z, 30)).toBe(true)
		expect(w.from).toBe("city")
		expect(w.to).toBe("duskwood")
	end)

	it("keeps Duskwood's offset on the voxel grid", function()
		for _, id in WorldLayout.PROTO_OPEN do
			local at = WorldLayout.offset(id, true)
			if at then
				expect(at.x % 4).toBe(0)
				expect(at.z % 4).toBe(0)
			end
		end
	end)
end)

describe("Wolf Gorge: the floor", function()
	-- from the cutting past the gate's drawbridge (the way's point 3) to Duskwood's forest
	local s0 = pass.at({ 3, 0 })
	local s1 = pass.line.length

	it("is walkable from the city's road to Duskwood's forest, on the middle and on both sides", function()
		local limit = PassTerrain.WALKABLE_SLOPE
		for _, off in { 0, -9, 9 } do
			local prev: { number }? = nil
			for _, p in walkLine(off, s0, s1) do
				local h = ground(p[1], p[2])
				local free = not nearBoulder(p[1], p[2], 3) and math.abs(off) < pass.halfAt(p[3]) - 2
				if prev and free then
					local rise = math.abs(h - prev[1]) / math.sqrt((p[1] - prev[2]) ^ 2 + (p[2] - prev[3]) ^ 2)
					if rise >= limit then
						error(
							string.format("too steep at s %.0f off %d (%.0f, %.0f): %.2f", p[3], off, p[1], p[2], rise)
						)
					end
				end
				prev = if free then { h, p[1], p[2] } else nil
			end
		end
	end)

	it("runs along the floor height of the data where the pass weighs fully", function()
		for _, p in walkLine(0, pass.at(shape.enter[2]), pass.at(shape.leave[1])) do
			if not nearBoulder(p[1], p[2], 1) then
				expect(ground(p[1], p[2]) - pass.floorAt(p[3])).toBeBetween(-1, 1.5)
			end
		end
	end)

	it("leaves a passage of at least 12 studs at every boulder", function()
		for _, b in pass.boulders do
			local _, s = pass.near(b.x, b.z)
			local x, z, dx, dz = TerrainLayers.pointAt(pass.line, s)
			local hw = pass.halfAt(s)
			local free = 0
			for off = -hw, hw, 1 do
				local px, pz = x - dz * off, z + dx * off
				if ground(px, pz) < pass.floorAt(s) + shape.dish + 1 then
					free += 1
				end
			end
			-- a passage beside it, and the boulder does narrow the floor
			if free < 12 or free > 2 * hw - 4 then
				error(string.format("boulder at (%.0f, %.0f): %d studs free of %.0f", b.x, b.z, free, 2 * hw))
			end
		end
	end)

	it("shapes only Duskwood's side: no weight in the city's square or over Podgórze", function()
		for _, p in walkLine(0, 0, pass.line.length) do
			-- (it fades in from the way's point 10, z -936, to Duskwood's edge, where Podgórze's ground gives way)
			if p[2] > way().pts[10][2] + 4 then
				expect({ p[1], p[2], pass.weight(p[1], p[2]) < 1e-3 }).toEqual({ p[1], p[2], true })
			end
		end
		expect(#PassGap.all(true) >= 1).toBe(true) -- the other passes keep their strips
		for _, g in PassGap.all(true) do
			expect(g.pass.id ~= ID).toBe(true)
		end
	end)

	it("never shows a straight view through: no stretch of 400 studs runs straight", function()
		local L = pass.line
		for s = pass.at(shape.enter[2]), L.length - 400, 20 do
			local ax, az = TerrainLayers.pointAt(L, s)
			local bx, bz = TerrainLayers.pointAt(L, s + 400)
			local worst = 0
			for k = 1, 19 do
				local px, pz = TerrainLayers.pointAt(L, s + 20 * k)
				worst = math.max(worst, (TerrainLayers.segDist(ax, az, bx, bz, px, pz)))
			end
			-- the line of sight leaves the floor (half 16) somewhere along the way
			expect(worst > 16).toBe(true)
		end
	end)
end)

describe("Wolf Gorge: the walls", function()
	it("stand at least 25 studs over the floor 8 studs past its edge", function()
		local a, b = pass.at(shape.enter[2]), pass.at(shape.leave[1])
		local checked = 0
		local L = pass.line
		local s = a
		while s <= b do
			local x, z, dx, dz = TerrainLayers.pointAt(L, s)
			for _, side in { -1, 1 } do
				for _, extra in { 8, 14, 30 } do
					local off = (pass.halfAt(s) + extra) * side
					local px, pz = x - dz * off, z + dx * off
					local d, sp = pass.near(px, pz)
					-- the probe's own place in the gorge (the inside of a bend belongs to the next stretch)
					if d - pass.halfAt(sp) >= 8 and pass.weight(px, pz) >= 0.999 then
						checked += 1
						local over = ground(px, pz) - pass.floorAt(sp)
						if over <= 25 then
							error(string.format("wall only %.1f high at s %.0f (%.0f, %.0f)", over, s, px, pz))
						end
					end
				end
			end
			s += 6
		end
		expect(checked > 60).toBe(true)
	end)
end)

describe("Wolf Gorge: the seams", function()
	-- the way's x where it crosses the line z
	local function wayX(z: number): number
		local pts = way().pts
		for i = 1, #pts - 1 do
			local a, b = pts[i], pts[i + 1]
			if (a[2] - z) * (b[2] - z) <= 0 and a[2] ~= b[2] then
				return a[1] + (b[1] - a[1]) * (z - a[2]) / (b[2] - a[2])
			end
		end
		error(`the way never crosses z {z}`)
	end

	it("the city's cutting meets Podgórze's road at the city's north edge", function()
		local x0 = wayX(CITY_EDGE)
		for x = x0 - 12, x0 + 12, 4 do
			expect(math.abs(cityGround(x, CITY_EDGE + 1) - FH.worldHeight(x, CITY_EDGE - 1)) < 2.5).toBe(true)
		end
		expect(math.abs(cityGround(x0, CITY_EDGE + 1) - assert(way().seamY)) < 1.5).toBe(true)
	end)

	it("Podgórze's road meets the canyon's floor at Duskwood's edge", function()
		local x0 = wayX(DUSK_EDGE)
		for x = x0 - 8, x0 + 8, 4 do
			local d = dusk.height(x - OFF.x, DUSK_EDGE - 2 - OFF.z)
			expect(math.abs(FH.worldHeight(x, DUSK_EDGE + 1) - d) < 3).toBe(true)
		end
	end)

	it("keeps the city's ground inside the walls and at the gate as it was", function()
		for _, p in { { -407, -288 }, { -466, -298 }, { -380, -330 }, { -300, -420 }, { 0, -400 } } do
			expect(TownTerrain.openHeight(p[1], p[2])).toBeNear(TownTerrain.planHeight(p[1], p[2]), 1e-9)
		end
	end)
end)

describe("Wolf Gorge: the invisible walls", function()
	local walls = pass.walls()

	it("keep off the floor on both sides, without gaps", function()
		expect(#walls > 20).toBe(true)
		for _, w in walls do
			for _, t in { 0, 0.5, 1 } do
				local x, z = w[1] + (w[3] - w[1]) * t, w[2] + (w[4] - w[2]) * t
				local d, s = pass.near(x, z)
				expect(d >= pass.halfAt(s) + shape.walls.gap * 0.5).toBe(true)
			end
		end
		local breaks = 0
		for i = 2, #walls do
			local a, b = walls[i - 1], walls[i]
			if math.abs(a[3] - b[1]) + math.abs(a[4] - b[2]) > 0.01 then
				breaks += 1
			end
		end
		expect(breaks).toBe(1) -- the step from one side's list to the other's
	end)

	it("leave the walk free of every wall, Duskwood's rim walls included", function()
		local rimWalls = assert(dusk.passCut, "Duskwood has passCut")(assert(dusk.rim, "Duskwood has a rim").walls())
		local all: { { number } } = {}
		for _, w in walls do
			table.insert(all, w)
		end
		for _, w in rimWalls do
			table.insert(all, { w[1] + OFF.x, w[2] + OFF.z, w[3] + OFF.x, w[4] + OFF.z })
		end
		local function crosses(ax: number, az: number, bx: number, bz: number, w: { number }): boolean
			local function side(px: number, pz: number, qx: number, qz: number, rx: number, rz: number): number
				return (qx - px) * (rz - pz) - (qz - pz) * (rx - px)
			end
			local d1 = side(ax, az, bx, bz, w[1], w[2])
			local d2 = side(ax, az, bx, bz, w[3], w[4])
			local d3 = side(w[1], w[2], w[3], w[4], ax, az)
			local d4 = side(w[1], w[2], w[3], w[4], bx, bz)
			return d1 * d2 < 0 and d3 * d4 < 0
		end
		local line = walkLine(0, pass.at(shape.enter[1]), pass.line.length)
		for i = 2, #line do
			local a, b = line[i - 1], line[i]
			for _, w in all do
				if crosses(a[1], a[2], b[1], b[2], w) then
					error(string.format("a wall crosses the way at s %.0f", b[3]))
				end
			end
		end
		-- and Duskwood's rim walls take over the canyon where the pass's walls end (no gap between them)
		local ends: { { number } } = {}
		local s1 = pass.at(shape.walls.to)
		for _, w in walls do
			local _, s = pass.near(w[3], w[4])
			if math.abs(s - s1) < 6 then
				table.insert(ends, { w[3], w[4] })
			end
		end
		expect(#ends).toBe(2)
		for _, e in ends do
			local best = math.huge
			for _, w in rimWalls do
				local d = TerrainLayers.segDist(w[1] + OFF.x, w[2] + OFF.z, w[3] + OFF.x, w[4] + OFF.z, e[1], e[2])
				best = math.min(best, d)
			end
			expect(best < 6).toBe(true)
		end
	end)
end)

describe("Wolf Gorge: Duskwood's south canyon", function()
	it("cuts through the rim without growing the map's square", function()
		expect(dusk.HALF).toBe(duskOff.HALF)
		local canyon = assert(pass.canyon("duskwood", OFF))
		for _, p in canyon.pts do
			expect(dusk.inside(p[1], p[2], 4)).toBe(true)
		end
		-- the land ends near the canyon's first rim point without the prototype
		local last = canyon.pts[#canyon.pts]
		expect(duskOff.inside(last[1], last[2])).toBe(false)
	end)

	it("stays clear of Duskwood's sites, camps, caves and roads", function()
		local areas = Areas.byMap.duskwood
		for _, p in assert(pass.canyon("duskwood", OFF)).pts do
			for _, s in areas.sites or {} do
				expect(math.sqrt((p[1] - s.x) ^ 2 + (p[2] - s.z) ^ 2) > 120).toBe(true)
			end
			for _, a in areas.avoid do
				expect(math.sqrt((p[1] - a.x) ^ 2 + (p[2] - a.z) ^ 2) > a.r + 40).toBe(true)
			end
			for _, c in areas.caves do
				expect(math.sqrt((p[1] - c.x) ^ 2 + (p[2] - c.z) ^ 2) > 120).toBe(true)
			end
			expect(dusk.roadDistance(p[1], p[2]) > 60).toBe(true)
		end
	end)

	it("changes nothing far from the canyon", function()
		-- exp-bor (2026-12-17): the open world's own relief (Data/Terrain/duskwood openRelief) changes its hills only
		local relief = Shapes.byMap.duskwood.openRelief or {}
		local function reliefAt(x: number, z: number): boolean
			for _, list in { relief.hills or {}, relief.basins or {} } :: { { any } } do
				for _, h in list do
					local reach = math.max(h.rx, h.rz) + 4
					if (x - h.x) ^ 2 + (z - h.z) ^ 2 < reach * reach then
						return true
					end
				end
			end
			return false
		end
		for _, p in { { 0, 0 }, { -646, 9 }, { 560, -560 }, { 150, 372 }, { -514, 566 }, { 300, 700 }, { 300, 760 } } do
			if not reliefAt(p[1], p[2]) then
				expect(dusk.height(p[1], p[2])).toBeNear(duskOff.height(p[1], p[2]), 1e-9)
			end
		end
	end)
end)

describe("Wolf Gorge: prototype off", function()
	it("touches no map", function()
		expect(#PassTerrain.forMap("city", false)).toBe(0)
		expect(#PassTerrain.forMap("duskwood", false)).toBe(0)
		expect(#PassGap.all(false)).toBe(0)
		expect(duskOff.baseHeight).toBeNil()
		expect(duskOff.passCut).toBeNil()
		expect(TownTerrain.blockTop).toBeNil()
	end)

	it("leaves the city's ground as the plan has it", function()
		for _, p in { { -528, -410 }, { -566, -592 }, { -520, -500 } } do
			expect(TownTerrain.heightAt(p[1], p[2])).toBeNear(TownTerrain.baseHeight(p[1], p[2]), 1e-9)
		end
		-- the open world's ridge is low (Logic/TownTerrain OPEN_RIDGE_Y), the live one keeps its height
		expect(TownTerrain.openHeight(300, -580) < TownTerrain.planHeight(300, -580) - 20).toBe(true)
	end)
end)
