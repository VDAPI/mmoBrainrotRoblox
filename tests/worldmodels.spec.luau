--!strict
-- 2026-12-17: the open world's landmark models (Data/WorldModels, Logic/WorldModels; tools/kit/world_models.py):
-- every one on its map (or past its edge as a backdrop), off the regions' roads and places and off every walked way's
-- floor, the gates across a way keeping their passage, the generators keeping their spots clear.

local Areas = require("../src/shared/Data/Areas")
local Maps = require("../src/shared/Data/Maps")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local WorldFiller = require("../src/shared/Logic/WorldFiller")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")
local WorldModelsData = require("../src/shared/Data/WorldModels")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local active = WorldModels.active(true)

local function wayOf(id: string): WorldWays.Way
	for _, way in WorldWays do
		if way.id == id then
			return way
		end
	end
	error(`no way {id}`)
end

local function lineDist(pts: { { number } }, x: number, z: number): number
	local best = math.huge
	for i = 1, #pts - 1 do
		local a, b = pts[i], pts[i + 1]
		best = math.min(best, (TerrainLayers.segDist(a[1], a[2], b[1], b[2], x, z)))
	end
	return best
end

local function flatDist(points: { number }, x: number, z: number): number
	local best = math.huge
	for i = 1, #points - 3, 2 do
		local d = TerrainLayers.segDist(points[i], points[i + 1], points[i + 2], points[i + 3], x, z)
		best = math.min(best, d)
	end
	return best
end

-- World points round a placement: its collision outline (edges sampled every 2 studs) and its pads' outer circles.
local function outline(entry: any, padsToo: boolean): { { number } }
	local out: { { number } } = {}
	for _, piece in WorldModels.footprint(entry.geo, entry.place) do
		local pts = piece.pts
		for i = 1, #pts do
			local a, b = pts[i], pts[i % #pts + 1]
			local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
			local n = math.max(1, math.ceil(len / 2))
			for k = 0, n - 1 do
				table.insert(out, { a[1] + (b[1] - a[1]) * k / n, a[2] + (b[2] - a[2]) * k / n })
			end
		end
	end
	if padsToo then
		for _, pad in entry.placement.pads do
			for k = 0, 23 do
				local a = k * math.pi / 12
				local x, z =
					WorldModels.point(entry.place, pad.x + math.cos(a) * pad.rOut, pad.y + math.sin(a) * pad.rOut)
				table.insert(out, { x, z })
			end
		end
	end
	return out
end

local function squareOf(mapId: string): (number, number, number)
	local offset = assert(WorldLayout.offset(mapId, true), mapId)
	local map = assert(Maps.get(mapId), mapId)
	return offset.x, offset.z, map.size.x / 2
end

describe("World models: placements", function()
	it("are seven, each with its generated model, and none with the open world off", function()
		expect(#WorldModelsData.placements).toBe(7)
		expect(#active).toBe(7)
		expect(#WorldModels.active(false)).toBe(0)
		local seen: { [string]: boolean } = {}
		for _, entry in active do
			local p, geo = entry.placement, entry.geo
			expect(seen[p.model]).toBeNil()
			seen[p.model] = true
			expect(geo.model).toBe(p.model)
			-- a Kit.world name (tools/studio/sort_imports files `world_<what>_NN` into Assets.Kit.world)
			expect(string.match(p.model, "^world_[%l_]+_%d%d$") ~= nil).toBe(true)
			-- one Import 3D file: under the MeshPart budget, the marker cube (0 .. 1 over the origin) inside the box
			expect(geo.tris <= 20000).toBe(true)
			for i = 1, 3 do
				expect(geo.box.min[i] <= 0 and geo.box.max[i] >= (if i == 3 then 1 else 0)).toBe(true)
			end
			expect(next(geo.colors) ~= nil).toBe(true)
		end
	end)

	it(
		"stand on their own map: landmarks well inside its square, backdrops past every square near their map",
		function()
			for _, entry in active do
				local p, place = entry.placement, entry.place
				local cx, cz, half = squareOf(p.map)
				local dx, dz = math.abs(place.x - cx), math.abs(place.z - cz)
				if p.role == "landmark" then
					local reach = 0
					for _, pt in outline(entry, true) do
						reach = math.max(reach, math.abs(pt[1] - cx), math.abs(pt[2] - cz))
					end
					-- clear of the square's rim (its mountains take the outer ~200 studs)
					expect(reach < half - 200).toBe(true)
				elseif p.role == "backdrop" then
					expect(dx > half or dz > half).toBe(true)
					expect(math.max(dx, dz) < half + 1200).toBe(true)
					-- in the filler mountains or past the world's edge: nobody walks there
					local class = WorldFiller.classify(place.x, place.z, true)
					expect(class == "filler" or class == "void").toBe(true)
					expect(p.persistent).toBe(true)
					expect(#entry.geo.collide).toBe(0)
				else
					local way = wayOf(assert(p.way).id)
					expect(p.map == way.from or p.map == way.to).toBe(true)
				end
			end
		end
	)

	it("keep off the regions' roads, places, NPC spots and the spots monsters must not take", function()
		for _, entry in active do
			local p = entry.placement
			if p.role ~= "landmark" then
				continue
			end
			local data = Areas.byMap[p.map]
			local ox, oz = squareOf(p.map)
			for _, pt in outline(entry, true) do
				local x, z = pt[1] - ox, pt[2] - oz
				for _, road in data.roads do
					expect(flatDist(road.points, x, z) > road.width / 2 + 2).toBe(true)
				end
				for _, c in data.avoid do
					expect(math.sqrt((c.x - x) ^ 2 + (c.z - z) ^ 2) > c.r).toBe(true)
				end
				for _, site in (data.sites or {}) :: { [string]: any } do
					expect(math.sqrt((site.x - x) ^ 2 + (site.z - z) ^ 2) > 30).toBe(true)
				end
				for _, spot in (data.npcSpots or {}) :: { [string]: any } do
					expect(math.sqrt((spot.x - x) ^ 2 + (spot.z - z) ^ 2) > 20).toBe(true)
				end
			end
		end
	end)

	it("never put collision or a raised pad on a walked way's floor (a gate only round its passage)", function()
		for _, entry in active do
			local p = entry.placement
			local own = p.way and p.way.id
			local points = outline(entry, false)
			for _, way in WorldWays do
				local keep = way.half
				if way.id == own then
					if p.gate then
						continue -- its passage: the next test
					end
					keep = p.walk or way.half
				end
				for _, pt in points do
					expect(lineDist(way.pts, pt[1], pt[2]) >= keep - 0.01).toBe(true)
				end
				-- a pad that raises the ground (a knoll, a bank) keeps off the floor too; levelling pads may reach it
				for _, pad in p.pads do
					if pad.h > 0.5 then
						for k = 0, 23 do
							local a = k * math.pi / 12
							local x, z = WorldModels.point(
								entry.place,
								pad.x + math.cos(a) * pad.rOut,
								pad.y + math.sin(a) * pad.rOut
							)
							expect(lineDist(way.pts, x, z) >= keep - 0.01).toBe(true)
						end
					end
				end
			end
			if p.role == "backdrop" then
				-- far from every way: the volcano's and the spire's feet stand in the mountains
				for _, way in WorldWays do
					expect(lineDist(way.pts, entry.place.x, entry.place.z) > 450).toBe(true)
				end
			end
		end
	end)

	it("keep a gate's passage open: the way runs through it, wide and high enough", function()
		local gates = 0
		for _, entry in active do
			local p, place = entry.placement, entry.place
			local gate = p.gate
			if not gate then
				continue
			end
			gates += 1
			local way = wayOf(assert(p.way).id)
			-- no collision piece lower than the gate's height reaches into the strip |x| < width / 2 (Blender x
			-- across the way; the anchor is the way's centre)
			local ax = if p.way and p.way.anchor then p.way.anchor[1] else 0
			for _, c in entry.geo.collide do
				if c.kind == "cyl" then
					if c.z[1] < gate.height then
						expect(math.abs(c.c[1] - ax) - c.r >= gate.width / 2).toBe(true)
					end
				else
					local low = if c.kind == "ramp" then c.base else math.min(c.z[1], c.z[2])
					if low < gate.height then
						local yaw = math.rad(c.yaw or 0)
						local cx, cy = (c.x[1] + c.x[2]) / 2, (c.y[1] + c.y[2]) / 2
						local lo, hi = math.huge, -math.huge
						for _, corner in
							{ { c.x[1], c.y[1] }, { c.x[2], c.y[1] }, { c.x[2], c.y[2] }, { c.x[1], c.y[2] } }
						do
							local ux, uy = corner[1] - cx, corner[2] - cy
							local x = cx + ux * math.cos(yaw) - uy * math.sin(yaw) - ax
							lo, hi = math.min(lo, x), math.max(hi, x)
						end
						-- wholly on one side of the passage
						expect(lo >= gate.width / 2 - 0.01 or hi <= -gate.width / 2 + 0.01).toBe(true)
					end
				end
			end
			-- the way itself runs through: 30 studs either side of the gate it stays inside the passage
			local s = assert(place.s)
			local line = TerrainLayers.line(way.pts)
			for d = -30, 30, 5 do
				local x, z = TerrainLayers.pointAt(line, s + d)
				local r = math.rad(place.rot)
				local bx = -((x - place.x) * math.cos(r) - (z - place.z) * math.sin(r)) - ax
				expect(math.abs(bx) < gate.width / 2 - 2).toBe(true)
			end
		end
		expect(gates).toBe(2)
	end)

	it("let players walk the ford: the burnt bridge beside it, its timbers' placeholders replaced", function()
		for _, entry in active do
			local p = entry.placement
			if p.id ~= "burnt_ford" then
				continue
			end
			expect(assert(p.way).river).toBe(true)
			expect((p.walk or 0) >= wayOf("spalony_brod").half).toBe(true)
			expect(p.replaces ~= nil).toBe(true)
			-- the ford line (the model's stones, x 14..34) runs along the way at the river
			local x, z = WorldModels.point(entry.place, 24, 0)
			expect(lineDist(wayOf("spalony_brod").pts, x, z) < 6).toBe(true)
		end
	end)

	it("turn the windmill's sails about the hub and give the generators the landmarks' clearings", function()
		local geo = WorldModelsData.geo.world_windmill_01
		local spin = assert(geo.spin)
		local sails = 0
		for name in geo.colors do
			if string.sub(name, 1, #spin.prefix) == spin.prefix then
				sails += 1
			end
		end
		expect(sails >= 2).toBe(true)
		expect(#WorldModels.clearings("meadows", true)).toBe(1)
		expect(#WorldModels.clearings("duskwood", true)).toBe(1)
		expect(#WorldModels.clearings("meadows", false)).toBe(0)
	end)
end)
