--!strict
-- Open world S5 (Data/WorldLayout, docs/zespol/swiat/PLAN.md §1 passes 5 and 7, §12): the mountain shortcuts,
-- Wiszący Most (Duskwood -> Ashen, a rope-and-plank bridge over a deep chasm by Grobowiec Morvane) and Szlak Olbrzymów
-- (Duskwood -> Frostpeak, a narrow high path with a carved stair, a ledge over a drop, giant cairns and the Schronisko
-- hut), built with the prototype forced on (Logic/PassTerrain, Logic/PassGap, Logic/RegionTerrain): the floor (and the
-- bridge's deck) is walkable all the way, the three terrains meet without a step, the walls stand tall (but over the
-- ledge's drop), the invisible walls and the bridge's rails keep off the walk, no pass weighs where another does; the
-- dangers (Data/WayDangers, Logic/PassDangers): stronger groups and elites on the floor, falling-rock zones on the way;
-- nothing changes with the prototype off.

local Areas = require("../src/shared/Data/Areas")
local MapRoute = require("../src/shared/Logic/MapRoute")
local PassDangers = require("../src/shared/Logic/PassDangers")
local PassGap = require("../src/shared/Logic/PassGap")
local PassTerrain = require("../src/shared/Logic/PassTerrain")
local Passes = require("../src/shared/Data/Terrain/Passes")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Shapes = require("../src/shared/Data/Terrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local WayDangers = require("../src/shared/Data/WayDangers")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldSeam = require("../src/shared/Logic/WorldSeam")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local SEAM = 2 -- studs: the ground of two neighbouring terrains meets within this along the way
local REGIONS = { "duskwood", "ashen", "frostpeak" }
local IDS = { "wiszacy_most", "szlak_olbrzymow" }

local openT: { [string]: RegionTerrain.Terrain } = {}
local offT: { [string]: RegionTerrain.Terrain } = {}
for _, id in REGIONS do
	openT[id] = RegionTerrain.new(Shapes.byMap[id], Areas.byMap[id], { open = true })
	offT[id] = RegionTerrain.new(Shapes.byMap[id], Areas.byMap[id])
end

local gaps: { [string]: PassGap.Gap } = {}
for _, g in PassGap.all(true) do
	gaps[g.pass.id] = g
end

local function offsetOf(id: string): { x: number, z: number }
	return assert(WorldLayout.offset(id, true), id)
end

local function wayOf(id: string): WorldWays.Way
	for _, w in WorldWays do
		if w.id == id then
			return w
		end
	end
	error("no way " .. id)
end

local function nearRiver(shape: Passes.Pass, x: number, z: number, extra: number): boolean
	local river = shape.river
	if not river then
		return false
	end
	local line = TerrainLayers.line(river.pts)
	local d = TerrainLayers.nearest(line, x, z)
	return d < river.half + extra
end

for _, ID in IDS do
	local pass = assert(PassTerrain.get(ID), ID)
	local shape = Passes[ID]
	local way = wayOf(ID)
	local gap = assert(gaps[ID], `the strip of {ID}`)
	local R = gap.rect
	local A, B = way.from, way.to
	local lowT, highT = openT[gap.low.map], openT[gap.high.map]
	local lowO, highO = offsetOf(gap.low.map), offsetOf(gap.high.map)

	-- The ground a walker stands on (world studs): the low map up to its written edge, the strip, the high map. The
	-- water's surface counts where the river runs (a wader's feet).
	local function ground(x: number, z: number): number
		local u = if gap.axis == "z" then z else x
		local h, w
		if u <= gap.low.edge then
			h, w = lowT.height(x - lowO.x, z - lowO.z), lowT.water(x - lowO.x, z - lowO.z)
		elseif u >= gap.high.edge then
			h, w = highT.height(x - highO.x, z - highO.z), highT.water(x - highO.x, z - highO.z)
		else
			h = gap.height(x, z)
			w = gap.water(x, z, h)
		end
		-- S5: the bridge's deck where it spans the chasm
		return math.max(h, w or -math.huge, pass.deckAt(x, z) or -math.huge)
	end
	local bridge = shape.bridge
	local b0 = if bridge then pass.at(bridge.from) else math.huge
	local b1 = if bridge then pass.at(bridge.to) else -math.huge
	-- on the bridge's stretch only the deck is walked (its rails hold the rest off)
	local function offDeck(s: number, off: number): boolean
		return bridge ~= nil and s >= b0 - 1 and s <= b1 + 1 and math.abs(off) > bridge.half - 1
	end
	-- S5: (x, z) over a ledge's drop side (or its ease), where the walls fall away
	local function overLedge(x: number, z: number): boolean
		local side, s = pass.sideAt(x, z)
		for _, l in shape.ledges or {} do
			if l.side == side and s > pass.at(l.from) - 40 and s < pass.at(l.to) + 40 then
				return true
			end
		end
		return false
	end
	local SIDE = way.half - 4 -- the walk lines left and right of the middle
	-- the bare ground (no water)
	local function bare(x: number, z: number): number
		local u = if gap.axis == "z" then z else x
		if u <= gap.low.edge then
			return lowT.height(x - lowO.x, z - lowO.z)
		elseif u >= gap.high.edge then
			return highT.height(x - highO.x, z - highO.z)
		end
		return gap.height(x, z)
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

	describe(`{ID}: data`, function()
		it("has one floor height per way point and positions on the way", function()
			expect(#shape.floor).toBe(#way.pts)
			for _, at in
				{ shape.enter[1], shape.enter[2], shape.leave[1], shape.leave[2], shape.walls.from, shape.walls.to }
			do
				expect(at[1]).toBeBetween(1, #way.pts - 1)
			end
			for _, mapId in { A, B } do
				local c = assert(shape.canyons[mapId], `{ID}: a canyon in {mapId}`)
				expect(c.land).toBeBetween(1, #way.pts)
				expect(c.out).toBeBetween(1, #way.pts)
			end
		end)

		it("starts on the first region's land and ends on the last one's, joining two open maps", function()
			local first, last = way.pts[1], way.pts[#way.pts]
			local oa, ob = offsetOf(A), offsetOf(B)
			-- on the land as it is today (the canyons only add to it)
			expect(offT[A].inside(first[1] - oa.x, first[2] - oa.z, 20)).toBe(true)
			expect(offT[B].inside(last[1] - ob.x, last[2] - ob.z, 20)).toBe(true)
			expect(WorldLayout.isOpen(A, true) and WorldLayout.isOpen(B, true)).toBe(true)
			-- the first and the last point stand by a road of their region
			expect(offT[A].roadDistance(first[1] - oa.x, first[2] - oa.z) < 30).toBe(true)
			expect(offT[B].roadDistance(last[1] - ob.x, last[2] - ob.z) < 30).toBe(true)
		end)

		it("keeps the floor at least 8 studs wide each side (a narrow mountain path)", function()
			for s = 0, pass.line.length, 4 do
				expect(pass.halfAt(s) >= 8).toBe(true)
			end
		end)
	end)

	describe(`{ID}: the floor`, function()
		local s0 = pass.at(shape.enter[1])
		local s1 = pass.line.length

		it("is walkable from one region's road to the other's, on the middle and on both sides", function()
			local limit = PassTerrain.WALKABLE_SLOPE
			for _, off in { 0, -SIDE, SIDE, -1.5, 1.5 } do
				local prev: { number }? = nil
				for _, p in walkLine(off, s0, s1) do
					local h = ground(p[1], p[2])
					local free = not nearBoulder(p[1], p[2], 3)
						and math.abs(off) < pass.halfAt(p[3]) - 2
						and not offDeck(p[3], off)
					if prev and free then
						local run = math.sqrt((p[1] - prev[2]) ^ 2 + (p[2] - prev[3]) ^ 2)
						local rise = math.abs(h - prev[1]) / run
						if rise >= limit then
							error(
								string.format(
									"too steep at s %.0f off %d (%.0f, %.0f): %.2f",
									p[3],
									off,
									p[1],
									p[2],
									rise
								)
							)
						end
					end
					prev = if free then { h, p[1], p[2] } else nil
				end
			end
		end)

		it("runs along the floor height of the data where the pass weighs fully", function()
			for _, p in walkLine(0, pass.at(shape.enter[2]), pass.at(shape.leave[1])) do
				if
					not nearBoulder(p[1], p[2], 1)
					and not nearRiver(shape, p[1], p[2], 3)
					and not (p[3] >= b0 and p[3] <= b1)
				then
					local d = bare(p[1], p[2]) - pass.floorAt(p[3])
					if d < -1 or d > 1.5 then
						error(string.format("floor off by %.2f at s %.0f (%.0f, %.0f)", d, p[3], p[1], p[2]))
					end
				end
			end
		end)

		it("meets every terrain it crosses within 2 studs (the maps' written edges and the strip)", function()
			local function who(x: number, z: number): string
				local u = if gap.axis == "z" then z else x
				return if u <= gap.low.edge then "low" elseif u >= gap.high.edge then "high" else "strip"
			end
			local crossings = 0
			for _, off in { 0, -SIDE, SIDE } do
				local prev: { number }? = nil
				local prevWho = ""
				for _, p in walkLine(off, 0, s1) do
					local w = who(p[1], p[2])
					if prev and w ~= prevWho then
						crossings += 1
						-- both sides at the middle point
						local mx, mz = (p[1] + prev[1]) / 2, (p[2] + prev[2]) / 2
						local function side(name: string): number
							if name == "low" then
								return lowT.height(mx - lowO.x, mz - lowO.z)
							elseif name == "high" then
								return highT.height(mx - highO.x, mz - highO.z)
							end
							return gap.height(mx, mz)
						end
						local a, b = side(prevWho), side(w)
						if math.abs(a - b) > SEAM then
							error(
								string.format("seam %s -> %s at (%.0f, %.0f): %.1f vs %.1f", prevWho, w, mx, mz, a, b)
							)
						end
					end
					prev, prevWho = p, w
				end
			end
			expect(crossings >= 3).toBe(true)
		end)

		it("leaves a passage of at least 12 studs at every boulder", function()
			for _, b in pass.boulders do
				local _, s = pass.near(b.x, b.z)
				local x, z, dx, dz = TerrainLayers.pointAt(pass.line, s)
				local hw = pass.halfAt(s)
				local free = 0
				for off = -hw, hw, 1 do
					if bare(x - dz * off, z + dx * off) < pass.floorAt(s) + shape.dish + 1 then
						free += 1
					end
				end
				if free < 12 or free > 2 * hw - 4 then
					error(string.format("boulder at (%.0f, %.0f): %d studs free of %.0f", b.x, b.z, free, 2 * hw))
				end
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
				expect(worst > way.half).toBe(true)
			end
		end)
	end)

	describe(`{ID}: the walls`, function()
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
						-- the probe's own place in the pass, off the river's cleft through the rock
						if
							d - pass.halfAt(sp) >= 8
							and pass.weight(px, pz) >= 0.999
							and not nearRiver(shape, px, pz, 45)
							and not overLedge(px, pz)
						then
							checked += 1
							local over = bare(px, pz) - pass.floorAt(sp)
							if over <= 25 then
								error(string.format("wall only %.1f high at s %.0f (%.0f, %.0f)", over, s, px, pz))
							end
						end
					end
				end
				s += 6
			end
			expect(checked > 250).toBe(true)
		end)
	end)

	describe(`{ID}: the strip and the seams`, function()
		it("meets both maps' terrains at their written edges", function()
			local lo, hi = shape.gap.lo, shape.gap.hi
			for v = lo, hi, 8 do
				if gap.axis == "z" then
					expect(gap.height(v, R.z0)).toBeNear(lowT.height(v - lowO.x, R.z0 - lowO.z), 1e-6)
					expect(gap.height(v, R.z1)).toBeNear(highT.height(v - highO.x, R.z1 - highO.z), 1e-6)
				else
					expect(gap.height(R.x0, v)).toBeNear(lowT.height(R.x0 - lowO.x, v - lowO.z), 1e-6)
					expect(gap.height(R.x1, v)).toBeNear(highT.height(R.x1 - highO.x, v - highO.z), 1e-6)
				end
			end
		end)

		it("lies between the maps' written squares, the pass and its mountains inside its range", function()
			local split = assert(WorldSeam.split(A, B, true))
			expect(split.axis).toBe(gap.axis)
			expect(gap.low.edge <= split.at and gap.high.edge >= split.at).toBe(true)
			for _, v in { R.x0, R.x1, R.z0, R.z1 } do
				expect(v % 4).toBe(0)
			end
			for _, p in walkLine(0, 0, pass.line.length) do
				local u = if gap.axis == "z" then p[2] else p[1]
				local along = if gap.axis == "z" then p[1] else p[2]
				if u > gap.low.edge and u < gap.high.edge then
					expect(along - pass.halfAt(p[3]) - 120 > shape.gap.lo).toBe(true)
					expect(along + pass.halfAt(p[3]) + 120 < shape.gap.hi).toBe(true)
				end
			end
		end)
	end)

	describe(`{ID}: the invisible walls`, function()
		local walls = pass.walls()

		it("keep off the floor on both sides, without gaps", function()
			expect(#walls > 60).toBe(true)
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
			-- only the step from one side's list to the other's
			-- (2026-12-23: a hollow's fast opening left 66-stud holes there)
			expect(breaks).toBe(1)
		end)

		it(
			"leave the walk free of every wall (both regions' rim walls included); the rim walls take over at both ends",
			function()
				local all: { { number } } = table.clone(walls)
				-- S5: the bridge's invisible rails too
				for _, prop in pass.props() do
					if prop.kind == "barrier" then
						table.insert(all, { prop.a[1], prop.a[3], prop.b[1], prop.b[3] })
					end
				end
				local rims: { [string]: { { number } } } = {}
				for _, mapId in { A, B } do
					local T = openT[mapId]
					local o = offsetOf(mapId)
					local cut = assert(T.passCut, `{mapId} has passCut`)(assert(T.rim, `{mapId} has a rim`).walls())
					local world: { { number } } = {}
					for _, w in cut do
						local ww = { w[1] + o.x, w[2] + o.z, w[3] + o.x, w[4] + o.z }
						table.insert(world, ww)
						table.insert(all, ww)
					end
					rims[mapId] = world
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
				local line = walkLine(0, 0, pass.line.length)
				for i = 2, #line do
					local a, b = line[i - 1], line[i]
					for _, w in all do
						if crosses(a[1], a[2], b[1], b[2], w) then
							error(string.format("a wall crosses the way at s %.0f (%.0f, %.0f)", b[3], b[1], b[2]))
						end
					end
				end
				-- the ends of the pass's walls lie close to the rim walls of the map there or on its land (inside the rim
				-- walls' ring): no opening from the pass into the mountains behind its walls
				for _, e in { { pass.at(shape.walls.from), A, 1 }, { pass.at(shape.walls.to), B, 3 } } do
					local ends: { { number } } = {}
					for _, w in walls do
						local px, pz = w[e[3] :: number], w[(e[3] :: number) + 1]
						local _, s = pass.near(px, pz)
						if math.abs(s - (e[1] :: number)) < 6 then
							table.insert(ends, { px, pz })
						end
					end
					expect(#ends >= 2).toBe(true)
					for _, p in ends do
						local best = math.huge
						for _, w in rims[e[2] :: string] do
							best = math.min(best, (TerrainLayers.segDist(w[1], w[2], w[3], w[4], p[1], p[2])))
						end
						local o = offsetOf(e[2] :: string)
						local onLand = openT[e[2] :: string].inside(p[1] - o.x, p[2] - o.z)
						if best >= 8 and not onLand then
							error(
								string.format(
									"%s end of the walls at (%.0f, %.0f): %.1f studs to its rim walls",
									e[2] :: string,
									p[1],
									p[2],
									best
								)
							)
						end
					end
				end
			end
		)
	end)

	describe(`{ID}: the canyons through the rims`, function()
		it("cut through both rims without growing the maps' squares", function()
			for _, mapId in { A, B } do
				expect(openT[mapId].HALF).toBe(offT[mapId].HALF)
				local o = offsetOf(mapId)
				local canyon = assert(pass.canyon(mapId, o))
				for _, p in canyon.pts do
					expect(openT[mapId].inside(p[1], p[2], 2)).toBe(true)
				end
				-- the land ends before the canyon's last point today
				local last = canyon.pts[#canyon.pts]
				expect(offT[mapId].inside(last[1], last[2])).toBe(false)
			end
		end)

		it("keep clear of the regions' cave mouths and sites", function()
			for _, mapId in { A, B } do
				local areas = Areas.byMap[mapId]
				for _, p in assert(pass.canyon(mapId, offsetOf(mapId))).pts do
					for _, c in areas.caves do
						expect(math.sqrt((p[1] - c.x) ^ 2 + (p[2] - c.z) ^ 2) > 110).toBe(true)
					end
					for _, s in areas.sites or {} do
						expect(math.sqrt((p[1] - s.x) ^ 2 + (p[2] - s.z) ^ 2) > 60).toBe(true)
					end
				end
			end
		end)

		it("change nothing far from the passes", function()
			local probes: { [string]: { { number } } } = {
				duskwood = { { 0, 0 }, { -646, 9 }, { 150, 372 }, { 560, 560 } },
				ashen = { { 0, 0 }, { 300, 300 }, { -480, 0 }, { 600, 600 } },
				frostpeak = { { 0, 0 }, { -480, 20 }, { 300, -600 }, { -300, 600 } },
			}
			for _, mapId in { A, B } do
				for _, p in probes[mapId] do
					expect(openT[mapId].height(p[1], p[2])).toBeNear(offT[mapId].height(p[1], p[2]), 1e-9)
				end
			end
		end)

		it("keep the generators' trees and rocks off the pass's floor (clearings)", function()
			expect(#PassTerrain.clearings(A, true) > 5).toBe(true)
			expect(#PassTerrain.clearings(B, true) > 5).toBe(true)
		end)
	end)
end

describe("Wiszący Most: the bridge over the chasm", function()
	local pass = assert(PassTerrain.get("wiszacy_most"))
	local shape = Passes.wiszacy_most
	local bridge = assert(shape.bridge, "shape.bridge missing")
	local gap = assert(gaps.wiszacy_most, "gaps.wiszacy_most missing")
	local s0, s1 = pass.at(bridge.from), pass.at(bridge.to)

	-- the bare ground at world (x, z): the strip between the maps, else the map whose written side holds it
	local function bare(x: number, z: number): number
		if x <= gap.low.edge then
			local o = offsetOf("duskwood")
			return openT.duskwood.height(x - o.x, z - o.z)
		elseif x >= gap.high.edge then
			local o = offsetOf("ashen")
			return openT.ashen.height(x - o.x, z - o.z)
		end
		return gap.height(x, z)
	end

	it("spans a chasm over 40 studs deep from solid ground to solid ground", function()
		local deepest = math.huge
		for s = s0, s1, 2 do
			local x, z = TerrainLayers.pointAt(pass.line, s)
			local deck = assert(pass.deckAt(x, z), "a deck along the bridge")
			deepest = math.min(deepest, bare(x, z) - deck)
		end
		expect(deepest < -40).toBe(true)
		for _, s in { s0 + 1, s1 - 1 } do
			local x, z = TerrainLayers.pointAt(pass.line, s)
			local d = bare(x, z) - assert(pass.deckAt(x, z))
			if d < -1.5 or d > 1 then
				error(string.format("the deck's end at s %.0f is %.1f studs off the ground", s, d))
			end
		end
		-- the chasm's bottom holds a stream (in the strip between the squares)
		local river = assert(shape.river, "shape.river missing")
		local mx, mz = river.pts[2][1], river.pts[2][2]
		expect(gap.water(mx, mz, gap.height(mx, mz)) ~= nil).toBe(true)
	end)

	it("lays planks over the whole deck, with rope rails on posts and an invisible rail each side", function()
		-- the bridge stands on one straight piece of the way: positions along it by projection
		local ax, az, dx, dz = TerrainLayers.pointAt(pass.line, s0)
		local function along(x: number, z: number): number
			return s0 + (x - ax) * dx + (z - az) * dz
		end
		local planks: { number } = {}
		local rails, rims, ropes, posts = 0, 0, 0, 0
		for _, prop in pass.props() do
			local mx, mz = (prop.a[1] + prop.b[1]) / 2, (prop.a[3] + prop.b[3]) / 2
			local d, s = pass.near(mx, mz)
			if prop.kind == "plank" and s >= s0 - 1 and s <= s1 + 1 then
				table.insert(planks, along(mx, mz))
				-- across the deck, its top at the deck's height
				expect(d < 0.5).toBe(true)
				expect((prop.a[2] + (prop.h or prop.w) / 2) - assert(pass.deckAt(mx, mz))).toBeNear(0, 0.3)
			elseif prop.kind == "barrier" then
				-- along the chasm's rims (2026-12-23): off the deck, on the ground's edge
				rims += 1
				for _, p in { prop.a, prop.b } do
					local off, sp = pass.near(p[1], p[3])
					expect(off >= bridge.half + 1).toBe(true)
					expect(math.min(math.abs(sp - s0), math.abs(sp - s1)) < 20).toBe(true)
				end
			elseif prop.kind == "rail" then
				rails += 1
				for _, p in { prop.a, prop.b } do
					expect((pass.near(p[1], p[3])) >= bridge.half + 0.5).toBe(true)
				end
				local _, sa = pass.near(prop.a[1], prop.a[3])
				local _, sb = pass.near(prop.b[1], prop.b[3])
				expect(math.min(sa, sb) <= s0 and math.max(sa, sb) >= s1).toBe(true)
			elseif prop.kind == "rope" then
				ropes += 1
			elseif prop.kind == "timber" then
				posts += 1
			end
		end
		table.sort(planks)
		expect(#planks > 30).toBe(true)
		expect(planks[1] - s0 < 1.5 and s1 - planks[#planks] < 1.5).toBe(true)
		for i = 2, #planks do
			expect(planks[i] - planks[i - 1] - 1.7 <= 0.5).toBe(true)
		end
		expect(rails).toBe(2)
		expect(rims >= 4).toBe(true)
		expect(ropes >= 8 and posts >= 8).toBe(true)
	end)

	it(
		"nobody steps off the chasm's rims: an invisible wall before the drop between the rails and the pass's walls",
		function()
			local walls: { { number } } = {}
			for _, prop in pass.props() do
				if prop.kind == "barrier" or prop.kind == "rail" then
					table.insert(walls, { prop.a[1], prop.a[3], prop.b[1], prop.b[3] })
				end
			end
			for _, w in pass.walls() do
				table.insert(walls, w)
			end
			local function crosses(a: { number }, b: { number }): boolean
				for _, w in walls do
					local function side(ax: number, az: number, bx: number, bz: number, x: number, z: number): number
						return (bx - ax) * (z - az) - (bz - az) * (x - ax)
					end
					local p, q = side(w[1], w[2], w[3], w[4], a[1], a[2]), side(w[1], w[2], w[3], w[4], b[1], b[2])
					local r, t = side(a[1], a[2], b[1], b[2], w[1], w[2]), side(a[1], a[2], b[1], b[2], w[3], w[4])
					if p * q <= 0 and r * t <= 0 then
						return true
					end
				end
				return false
			end
			-- from the floor before each end of the bridge towards the chasm, every 2 studs across the pass's floor
			for _, e in { { s0, 1 }, { s1, -1 } } do
				local s, into = e[1], e[2]
				local x, z, dx, dz = TerrainLayers.pointAt(pass.line, s - into * 8)
				local half = pass.halfAt(s - into * 8)
				for lat = -half + 1, half - 1, 2 do
					if math.abs(lat) <= bridge.half + 1.2 then
						continue
					end
					local a = { x - dz * lat, z + dx * lat }
					local b = { a[1] + dx * into * 34, a[2] + dz * into * 34 }
					if bare(b[1], b[2]) < pass.floorAt(s) - 12 then
						expect({ lat, crosses(a, b) }).toEqual({ lat, true })
					end
				end
			end
		end
	)
end)

describe("Szlak Olbrzymów: the ledge, the cairns and the Schronisko", function()
	local pass = assert(PassTerrain.get("szlak_olbrzymow"))
	local shape = Passes.szlak_olbrzymow
	local way = wayOf("szlak_olbrzymow")
	local ledge = assert(shape.ledges)[1]
	local gap = assert(gaps.szlak_olbrzymow, "gaps.szlak_olbrzymow missing")

	-- the bare ground at world (x, z) (Frostpeak north of the strip, Duskwood south of it)
	local function bare(x: number, z: number): number
		if z <= gap.low.edge then
			local o = offsetOf("frostpeak")
			return openT.frostpeak.height(x - o.x, z - o.z)
		elseif z >= gap.high.edge then
			local o = offsetOf("duskwood")
			return openT.duskwood.height(x - o.x, z - o.z)
		end
		return gap.height(x, z)
	end

	it("runs along a ledge: a drop of 25+ studs past the lip on one side, the rock wall on the other", function()
		local a, b = pass.at(ledge.from), pass.at(ledge.to)
		local checked = 0
		for s = a, b, 8 do
			local x, z, dx, dz = TerrainLayers.pointAt(pass.line, s)
			local floor = pass.floorAt(s)
			local function at(off: number): number
				return bare(x - dz * off, z + dx * off)
			end
			local hw = pass.halfAt(s)
			local drop = at(ledge.side * (hw + ledge.lip + 22))
			local wall = at(-ledge.side * (hw + 14))
			if drop > floor - 25 then
				error(string.format("the ledge at s %.0f drops only to %.1f (floor %.1f)", s, drop, floor))
			end
			expect(wall > floor + 25).toBe(true)
			-- the lip is flat ground up to the invisible wall
			expect(math.abs(at(ledge.side * (hw + shape.walls.gap)) - floor - shape.dish) < 2).toBe(true)
			checked += 1
		end
		expect(checked > 15).toBe(true)
		-- the invisible walls on the drop side stand on the lip, never over the drop
		local onLip = 0
		for _, w in pass.walls() do
			local side, s = pass.sideAt(w[1], w[2])
			if side == ledge.side and s > a and s < b then
				local d = pass.near(w[1], w[2])
				expect(d - pass.halfAt(s) <= ledge.lip + 0.5).toBe(true)
				onLip += 1
			end
		end
		expect(onLip > 10).toBe(true)
	end)

	it("keeps the giant cairns at the walls' foot, clear of the walk", function()
		local stones, tall = 0, 0
		local heaps: { [number]: { lo: number, hi: number } } = {}
		for _, prop in pass.props() do
			if prop.kind == "stone" then
				stones += 1
				local mx, mz = (prop.a[1] + prop.b[1]) / 2, (prop.a[3] + prop.b[3]) / 2
				local len = math.sqrt((prop.a[1] - prop.b[1]) ^ 2 + (prop.a[3] - prop.b[3]) ^ 2)
				local reach = math.sqrt((len / 2) ^ 2 + (prop.w / 2) ^ 2)
				local d, s = pass.near(mx, mz)
				if d - reach < way.half - 3 then
					error(string.format("a cairn stone at s %.0f reaches %.1f studs from the way", s, d - reach))
				end
				local key = math.floor(s / 40)
				local heap = heaps[key] or { lo = math.huge, hi = -math.huge }
				heap.lo = math.min(heap.lo, prop.a[2] - (prop.h or prop.w) / 2)
				heap.hi = math.max(heap.hi, prop.a[2] + (prop.h or prop.w) / 2)
				heaps[key] = heap
			end
		end
		for _, heap in heaps do
			if heap.hi - heap.lo >= 10 then
				tall += 1
			end
		end
		expect(stones).toBe(#assert(shape.cairns, "shape.cairns missing") * 5)
		expect(tall).toBe(#assert(shape.cairns, "shape.cairns missing"))
	end)

	it("stands the Schronisko on the top, in the hollow beside the path, its door towards it", function()
		local hut = assert(shape.hut, "shape.hut missing")
		local s = pass.at(hut.at)
		-- the top of the path
		for k = 0, pass.line.length, 8 do
			expect(pass.floorAt(k) <= pass.floorAt(s) + 1).toBe(true)
		end
		local logs, roofs = 0, 0
		for _, prop in pass.props() do
			if prop.kind == "log" or prop.kind == "roof" or prop.kind == "chimney" then
				logs += if prop.kind == "log" then 1 else 0
				roofs += if prop.kind == "roof" then 1 else 0
				for _, p in { prop.a, prop.b } do
					local d, sp = pass.near(p[1], p[3])
					expect(math.abs(sp - s) < 20).toBe(true)
					expect(d > way.half - 1 and d < pass.halfAt(sp)).toBe(true)
				end
				if prop.kind == "log" and (prop.h or 0) >= 7 then
					-- the walls stand on the hollow's floor
					local foot = prop.a[2] - (prop.h :: number) / 2
					expect(math.abs(foot - pass.floorAt(s)) < 2.5).toBe(true)
				end
			end
		end
		expect(logs >= 7).toBe(true)
		expect(roofs).toBe(2)
	end)
end)

describe("Open world S5: the shortcuts never touch the other ways", function()
	local all: { PassTerrain.Pass } = {}
	for _, way in WorldWays do
		local p = PassTerrain.get(way.id)
		if p then
			table.insert(all, p)
		end
	end

	it("no other pass weighs where a shortcut does, and their strips do not overlap", function()
		for _, id in IDS do
			local pass = assert(PassTerrain.get(id))
			local b = pass.box
			local checked = 0
			for x = b.x1, b.x2, 16 do
				for z = b.z1, b.z2, 16 do
					if pass.weight(x, z) > 0 then
						checked += 1
						for _, other in all do
							if other ~= pass and other.weight(x, z) > 0 then
								error(string.format("%s and %s both weigh at (%d, %d)", id, other.id, x, z))
							end
						end
					end
				end
			end
			expect(checked > 500).toBe(true)
			local r = assert(gaps[id]).rect
			for otherId, g in gaps do
				if otherId ~= id then
					local o = g.rect
					local overlap = r.x0 < o.x1 and o.x0 < r.x1 and r.z0 < o.z1 and o.z0 < r.z1
					expect({ id, otherId, overlap }).toEqual({ id, otherId, false })
				end
			end
		end
	end)

	it("keep every walked way's corridor apart (the floors and walls of two ways never meet)", function()
		for _, id in IDS do
			local mine = assert(PassTerrain.get(id))
			for _, other in WorldWays do
				if other.id ~= id then
					local line = TerrainLayers.line(other.pts)
					local best = math.huge
					for s = 0, mine.line.length, 8 do
						local x, z = TerrainLayers.pointAt(mine.line, s)
						best = math.min(best, (TerrainLayers.nearest(line, x, z)))
					end
					if best < 250 then
						error(string.format("%s comes %.0f studs from %s", id, best, other.id))
					end
				end
			end
		end
	end)
end)

describe("Open world S5: the shortcuts' dangers (Data/WayDangers, Logic/PassDangers)", function()
	it("belong to the shortcuts, at or over their level", function()
		for id, danger in WayDangers.ways do
			local way = wayOf(id)
			expect(table.find(IDS, id) ~= nil).toBe(true)
			expect(danger.level[1] >= way.minLevel).toBe(true)
			local elites, groups = 0, 0
			for _, guard in danger.guards do
				local pass = assert(PassTerrain.get(id))
				local s = pass.at(guard.at)
				expect(math.abs(guard.off) <= pass.halfAt(s) - 2).toBe(true)
				if guard.elite then
					elites += 1
					expect(guard.count).toBe(1)
				else
					groups += 1
					-- stronger than the hunting grounds' groups of 1-4; 2026-12-29: threes on the main way (Szlak Olbrzymów)
					expect(guard.count >= (if way.shortcut then 4 else 3)).toBe(true)
				end
			end
			expect(elites >= (if way.shortcut then 2 else 1) and groups >= 3).toBe(true)
			expect(#danger.rockfalls >= 1).toBe(true)
		end
	end)

	it("keep the Elite off the main entry of the Frost Peaks", function()
		-- the way opens at 70: a walker on its middle stays out of the Elite's sight (20 + the 4 it may stand off its point)
		for _, guard in WayDangers.ways.szlak_olbrzymow.guards do
			if guard.elite then
				expect(math.abs(guard.off) >= 28).toBe(true)
			end
		end
	end)

	it("stand every guard group once on the floor of its map's part of the way", function()
		local total = 0
		for _, danger in WayDangers.ways do
			total += #danger.guards
		end
		local seen = 0
		for _, mapId in REGIONS do
			local o = offsetOf(mapId)
			for _, sp in PassDangers.spawners(mapId, true) do
				seen += 1
				local h = openT[mapId].height(sp.position.x, sp.position.z)
				if math.abs(h - sp.position.y) > 1.5 then
					error(string.format("%s stands at %d over ground %.1f on %s", sp.id, sp.position.y, h, mapId))
				end
				-- on the walk of its way
				local wayId = string.match(sp.id, "^(.-)_guard_") :: string
				local pass = assert(PassTerrain.get(wayId))
				local d, s = pass.near(sp.position.x + o.x, sp.position.z + o.z)
				expect(d <= pass.halfAt(s)).toBe(true)
				expect(sp.count).toBe(#assert(sp.members, "sp.members missing"))
				expect(sp.level.min <= sp.level.max).toBe(true)
				expect(sp.level.min >= wayOf(wayId).minLevel).toBe(true)
				if sp.variant == "elite" then
					expect(sp.count).toBe(1)
				end
			end
		end
		expect(seen).toBe(total)
	end)

	it("finds the falling-rock zone a walker stands in and drops its rocks on the floor of it", function()
		local zones = PassDangers.zones(true)
		expect(#zones >= 2).toBe(true)
		local Rng = require("../src/shared/Logic/Rng")
		local rng = Rng.new(7)
		for _, zone in zones do
			local pass = zone.pass
			local s = (zone.s0 + zone.s1) / 2
			local x, z = TerrainLayers.pointAt(pass.line, s)
			local found = PassDangers.zoneAt(x, pass.floorAt(s) + 3, z, true)
			expect(found and found.id).toBe(zone.id)
			-- far over the floor or off the way: none
			expect(PassDangers.zoneAt(x, pass.floorAt(s) + 60, z, true)).toBeNil()
			for _ = 1, 20 do
				local px, py, pz = PassDangers.pick(zone, x, z, 5, rng)
				local d, ps = pass.near(px, pz)
				expect(ps >= zone.s0 - 0.01 and ps <= zone.s1 + 0.01).toBe(true)
				expect(d <= pass.halfAt(ps)).toBe(true)
				expect(py).toBeNear(pass.height(px, pz), 1e-6)
			end
		end
		expect(PassDangers.zoneAt(0, 0, 0, true)).toBeNil()
	end)
end)

describe("Open world S5: Go-to and the shortcuts (Logic/MapRoute)", function()
	local function waysOf(route: { MapRoute.Waypoint }): { string }
		local out: { string } = {}
		for _, point in route do
			if point.exit then
				table.insert(out, point.exit.id)
			end
		end
		return out
	end

	it("keeps to the main roads from spawn to spawn", function()
		expect(MapRoute.path("city", "frostpeak")).toEqual({ "city", "duskwood", "frostpeak" })
		expect(MapRoute.path("duskwood", "ashen")).toEqual({ "duskwood", "ashen" })
	end)

	it("is a real shortcut: walked at its plain length it beats the main roads between its ends", function()
		local keep = MapRoute.SHORTCUT_COST
		MapRoute.SHORTCUT_COST = 1
		local ok, err = pcall(function()
			for _, id in IDS do
				local way = wayOf(id)
				local oa, ob = offsetOf(way.from), offsetOf(way.to)
				local a, b = way.pts[1], way.pts[#way.pts]
				local from = { map = way.from, x = a[1] - oa.x, z = a[2] - oa.z }
				local to = { map = way.to, x = b[1] - ob.x, z = b[2] - ob.z }
				expect(waysOf(assert(MapRoute.route(from, to)))).toEqual({ id })
			end
		end)
		MapRoute.SHORTCUT_COST = keep
		assert(ok, err)
		-- with the risk counted (the default) the guide keeps to the main road from spawn to spawn
		expect(MapRoute.path("city", "frostpeak")).toEqual({ "city", "duskwood", "frostpeak" })
	end)
end)
