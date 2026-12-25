--!strict
-- Open world S2 (Data/WorldLayout, docs/zespol/swiat/PLAN.md §2, §3, §12): the walked passes between two regions,
-- Spalony Bród (Duskwood -> Ashen, a burnt canyon with a ford) and Popielne Schody (Ashen -> Frostpeak, switchbacks
-- in stairs from ash to snow), built with the prototype forced on (Logic/PassTerrain, Logic/PassGap,
-- Logic/RegionTerrain): the floor is walkable all the way, the walls stand tall, the three terrains meet without a
-- step, the invisible walls keep off the floor and both regions' rim walls take over at the ends; the maps' terrain
-- margins never write the same ground twice; nothing changes with the prototype off.

local Areas = require("../src/shared/Data/Areas")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local PassGap = require("../src/shared/Logic/PassGap")
local PassTerrain = require("../src/shared/Logic/PassTerrain")
local Passes = require("../src/shared/Data/Terrain/Passes")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Shapes = require("../src/shared/Data/Terrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldSeam = require("../src/shared/Logic/WorldSeam")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local SEAM = 2 -- studs: the ground of two neighbouring terrains meets within this along the way
local REGIONS = { "duskwood", "ashen", "frostpeak", "coast" }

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

for _, ID in { "spalony_brod", "popielne_schody" } do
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
		return math.max(h, w or -math.huge)
	end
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

		it("keeps the floor at least 10 studs wide each side, the way's floor everywhere else", function()
			for s = 0, pass.line.length, 4 do
				expect(pass.halfAt(s) >= 10).toBe(true)
			end
		end)
	end)

	describe(`{ID}: the floor`, function()
		local s0 = pass.at(shape.enter[1])
		local s1 = pass.line.length

		it("is walkable from one region's road to the other's, on the middle and on both sides", function()
			local limit = PassTerrain.WALKABLE_SLOPE
			for _, off in { 0, -7, 7 } do
				local prev: { number }? = nil
				for _, p in walkLine(off, s0, s1) do
					local h = ground(p[1], p[2])
					local free = not nearBoulder(p[1], p[2], 3) and math.abs(off) < pass.halfAt(p[3]) - 2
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
				if not nearBoulder(p[1], p[2], 1) and not nearRiver(shape, p[1], p[2], 3) then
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
			for _, off in { 0, -6, 6 } do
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
							and not nearRiver(shape, px, pz, 16)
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
			expect(checked > 300).toBe(true)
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
			-- the step from one side's list to the other's; pieces left out at the inside of a sharp turn
			expect(breaks >= 1).toBe(true)
		end)

		it(
			"leave the walk free of every wall (both regions' rim walls included); the rim walls take over at both ends",
			function()
				local all: { { number } } = table.clone(walls)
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

describe("Spalony Bród: the ford", function()
	local pass = assert(PassTerrain.get("spalony_brod"))
	local shape = Passes.spalony_brod
	local river = assert(shape.river, "shape.river missing")
	local gap = assert(gaps.spalony_brod, "gaps.spalony_brod missing")

	it("crosses a shallow river in the hollow, its water in the maps' terrain and the strip alike", function()
		local line = TerrainLayers.line(river.pts)
		local wet, deepest = 0, 0
		for k = 0, 20 do
			local x, z = TerrainLayers.pointAt(line, line.length * k / 20)
			local d = pass.near(x, z)
			if d < pass.halfAt(select(2, pass.near(x, z))) - 2 then
				local h = pass.height(x, z)
				local w = pass.water(x, z, h)
				if w then
					wet += 1
					deepest = math.max(deepest, w - h)
				end
			end
		end
		expect(wet >= 3).toBe(true)
		expect(deepest).toBeBetween(1, 3) -- a wader's ford, no swimming
		-- the region's own terrain carries the same water (Duskwood or Ashen, whichever writes the ford)
		local mid = river.pts[2]
		local u = mid[1]
		local T = if u <= gap.low.edge then openT.duskwood else openT.ashen
		local o = if u <= gap.low.edge then offsetOf("duskwood") else offsetOf("ashen")
		if u > gap.low.edge and u < gap.high.edge then
			expect(gap.water(mid[1], mid[2], gap.height(mid[1], mid[2])) ~= nil).toBe(true)
		else
			expect(T.water(mid[1] - o.x, mid[2] - o.z) ~= nil).toBe(true)
		end
		-- the hollow round it
		local _, s = pass.near(mid[1], mid[2])
		expect(pass.halfAt(s) >= 30).toBe(true)
	end)

	it("has a pale floor between dark slopes, a worn road and gravel by the water", function()
		local mid = assert(shape.zones, "shape.zones missing")[1]
		local line = TerrainLayers.line(pass.way.pts)
		local along = line.along[7]
		local seen: { [string]: number } = {}
		local steep: { [string]: number } = {}
		for ds = -80, 80, 4 do
			local x, z, dx, dz = TerrainLayers.pointAt(line, along + ds)
			for off = -40, 40, 4 do
				local px, pz = x - dz * off, z + dx * off
				local d, s = pass.near(px, pz)
				if d < pass.halfAt(s) - 4 then
					local m = pass.material(px, pz, pass.height(px, pz), 0.05)
					seen[m] = (seen[m] or 0) + 1
				end
			end
			for side = -1, 1, 2 do
				local wall = (pass.halfAt(along + ds) + 7) * side
				local wx, wz = x - dz * wall, z + dx * wall
				local d, s = pass.near(wx, wz)
				if d > pass.halfAt(s) + 3 then -- (the inside of a bend is still floor there)
					local m = pass.material(wx, wz, pass.height(wx, wz), 2)
					steep[m] = (steep[m] or 0) + 1
				end
			end
		end
		for _, m in
			{ mid.look.floor, assert(mid.trail, "trail").material, assert(mid.bank, "bank"), (assert(mid.bed, "bed")) }
		do
			expect((seen[m] or 0) > 10).toBe(true)
		end
		expect(steep[mid.look.floor]).toBeNil()
		expect((steep[mid.look.rock] or 0) > 20).toBe(true)
	end)

	it("keeps the burnt bridge's timbers beside the ford, off the walk", function()
		local props = pass.props()
		local posts = 0
		for _, p in props do
			if p.kind == "post" then
				posts += 1
			end
			for _, q in { p.a, p.b } do
				local d = pass.near(q[1], q[3])
				expect(d > 3).toBe(true)
			end
		end
		expect(posts >= 4).toBe(true)
		expect(#props >= 6).toBe(true)
	end)
end)

describe("Popielne Schody: switchbacks and stairs", function()
	local pass = assert(PassTerrain.get("popielne_schody"))
	local shape = Passes.popielne_schody

	it("turns back on itself at least three times (hairpins)", function()
		local way = wayOf("popielne_schody")
		local turns = 0
		for i = 2, #way.pts - 2 do
			-- the direction of the legs before and after a short hairpin segment
			local a, b, c, d = way.pts[i - 1], way.pts[i], way.pts[i + 1], way.pts[i + 2]
			local ux, uz = b[1] - a[1], b[2] - a[2]
			local vx, vz = d[1] - c[1], d[2] - c[2]
			local cos = (ux * vx + uz * vz) / math.sqrt((ux * ux + uz * uz) * (vx * vx + vz * vz))
			if cos < -0.9 then
				turns += 1
			end
		end
		expect(turns >= 3).toBe(true)
	end)

	it("climbs in treads and risers, over 50 studs from Ashen", function()
		local st = assert(shape.stairs)[1]
		local s0, s1 = pass.at(st.from), pass.at(st.to)
		local flat, total = 0, 0
		for s = s0, s1 - 2, 2 do
			total += 1
			if math.abs(pass.floorAt(s + 2) - pass.floorAt(s)) < 0.05 then
				flat += 1
			end
		end
		expect(flat / total > 0.3).toBe(true)
		expect(pass.floorAt(s1) - pass.floorAt(s0) > 50).toBe(true)
		-- the stairs meet the floor at both ends
		expect(pass.floorAt(s0 - 0.01)).toBeNear(pass.floorAt(s0 + 0.01), 0.05)
		expect(pass.floorAt(s1 - 0.01)).toBeNear(pass.floorAt(s1 + 0.01), 0.05)
	end)

	it("turns from ash to snow along the way", function()
		local function floorMat(frac: number): string
			local s = pass.line.length * frac
			local x, z = TerrainLayers.pointAt(pass.line, s)
			return pass.material(x, z, pass.floorAt(s), 0)
		end
		expect(table.find({ "Basalt", "Slate" }, floorMat(0.12)) ~= nil).toBe(true)
		expect(table.find({ "Snow", "Rock" }, floorMat(0.75)) ~= nil).toBe(true)
	end)
end)

describe("Open world S2: the five maps' terrain writers", function()
	-- whether a map's writer (World/TerrainWriter: blocks from -half - margin, cut by `clip`) writes the 4-stud column
	-- whose centre is at world (x, z)
	local function writes(
		clip: WorldSeam.ClipFn?,
		half: number,
		o: { x: number, z: number },
		x: number,
		z: number
	): boolean
		local B, M = 64, 64
		local from = -half - M
		local to = from + ((half + M - 1 - from) // B + 1) * B -- whole blocks (the last one may overshoot)
		local lx, lz = x - o.x, z - o.z
		if lx < from or lx >= to or lz < from or lz >= to then
			return false
		end
		local bx = from + math.floor((lx - from) / B) * B
		local bz = from + math.floor((lz - from) / B) * B
		if not clip then
			return true
		end
		local x1, z1, x2, z2 = clip(bx, bz, B)
		if x1 == nil then
			return false
		end
		return lx >= x1 and lx < x2 and lz >= z1 and lz < z2
	end

	local writers: { { id: string, clip: WorldSeam.ClipFn?, half: number, o: { x: number, z: number } } } = {}
	for _, id in WorldLayout.PROTO_OPEN do
		local half = if id == "city" then 600 elseif id == "meadows" then MeadowsTerrain.HALF else openT[id].HALF
		table.insert(writers, {
			id = id,
			clip = WorldSeam.blockClip(id, true),
			half = half,
			o = WorldLayout.offset(id, true) or { x = 0, z = 0 },
		})
	end

	it("never write the same ground twice where two squares face each other", function()
		local open = WorldLayout.PROTO_OPEN
		local pairs_ = 0
		for i = 1, #open do
			for j = i + 1, #open do
				local split = WorldSeam.split(open[i], open[j], true)
				local a, b = WorldSeam.square(open[i], true), WorldSeam.square(open[j], true)
				if split and a and b then
					pairs_ += 1
					-- along the shared stretch of the two squares (64 studs in from its ends: corners stay out)
					local lo, hi
					if split.axis == "x" then
						lo, hi = math.max(a.z - a.hz, b.z - b.hz) + 64, math.min(a.z + a.hz, b.z + b.hz) - 64
					else
						lo, hi = math.max(a.x - a.hx, b.x - b.hx) + 64, math.min(a.x + a.hx, b.x + b.hx) - 64
					end
					for v = lo + 2, hi, 36 do
						for u = split.at - 130, split.at + 130, 4 do
							local x, z = if split.axis == "x" then u + 2 else v, if split.axis == "x" then v else u + 2
							local count = 0
							for _, w in writers do
								if writes(w.clip, w.half, w.o, x, z) then
									count += 1
								end
							end
							if count > 1 then
								error(`{open[i]} / {open[j]}: column ({x}, {z}) written {count} times`)
							end
						end
					end
				end
			end
		end
		expect(pairs_ >= 5).toBe(true)
	end)

	it("leave exactly the passes' strips to them along the passes", function()
		for id, gap in gaps do
			local R = gap.rect
			for x = R.x0 - 40, R.x1 + 40, 4 do
				for z = R.z0 - 40, R.z1 + 40, 4 do
					local cx, cz = x + 2, z + 2
					local strip = cx > R.x0 and cx < R.x1 and cz > R.z0 and cz < R.z1
					local count = if strip then 1 else 0
					for _, w in writers do
						if writes(w.clip, w.half, w.o, cx, cz) then
							count += 1
						end
					end
					-- the strip is written by it alone, the ground round it by one map at most (past a narrower map
					-- the void between the squares is the world's filler's, not this test's)
					if (strip and count ~= 1) or count > 1 then
						error(`{id}: column ({cx}, {cz}) written {count} times`)
					end
				end
			end
		end
	end)
end)
