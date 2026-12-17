--!strict
-- Open world S2: the filler mountains between the maps' squares (Logic/WorldFiller, Logic/FillerTerrain): never over a
-- map's own terrain, another map's square or a way's corridor; no void between neighbouring squares or in the inner
-- corners; the ground meets each map's edge and climbs out of reach; the walls never cross a way.

local FillerTerrain = require("../src/shared/Logic/FillerTerrain")
local Maps = require("../src/shared/Data/Maps")
local Test = require("./Test")
local WorldFiller = require("../src/shared/Logic/WorldFiller")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldRegions = require("../src/shared/Logic/WorldRegions")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local STEP = 16

local function lineDistance(pts: { { number } }, x: number, z: number): number
	local best = math.huge
	for i = 2, #pts do
		local ax, az = pts[i - 1][1], pts[i - 1][2]
		local vx, vz = pts[i][1] - ax, pts[i][2] - az
		local len2 = vx * vx + vz * vz
		local f = if len2 > 0 then math.clamp(((x - ax) * vx + (z - az) * vz) / len2, 0, 1) else 0
		best = math.min(best, math.sqrt((x - ax - vx * f) ^ 2 + (z - az - vz * f) ^ 2))
	end
	return best
end

-- Every filler point on a STEP grid over the world (cached).
local fillerPoints: { { number } }? = nil
local function points(): { { number } }
	if fillerPoints then
		return fillerPoints
	end
	local out: { { number } } = {}
	local x1, z1, x2, z2 = WorldFiller.bounds(true)
	for x = x1 + STEP / 2, x2, STEP do
		for z = z1 + STEP / 2, z2, STEP do
			if WorldFiller.classify(x, z, true) == "filler" then
				table.insert(out, { x, z })
			end
		end
	end
	fillerPoints = out
	return out
end

describe("World filler: where", function()
	it("with the prototype off there is no filler and no wall", function()
		expect(WorldFiller.classify(0, -800, false)).toBe("void")
		expect(WorldFiller.isFiller(0, -3094)).toBe(false) -- Lune: the live layout
		expect(#WorldFiller.walls(false)).toBe(0)
		expect(#WorldFiller.written(false)).toBe(0)
		expect(WorldRegions.covered(0, -3094, "duskwood", 10, false)).toBe(false)
	end)

	it("never over a map's own terrain, another map's square or a way's corridor", function()
		local list = points()
		expect(#list > 1000).toBe(true)
		for _, p in list do
			local x, z = p[1], p[2]
			for id, def in Maps.byId do
				local at = assert(Maps.origin(id, true))
				local grow = if WorldLayout.isOpen(id, true) then WorldFiller.MARGIN else 0
				local inside = math.abs(x - at.x) <= def.size.x / 2 + grow
					and math.abs(z - at.z) <= def.size.z / 2 + grow
				if inside then
					error(`filler at ({x}, {z}) inside {id}'s terrain`)
				end
			end
			for _, way in WorldWays do
				-- S5: a tunnel way runs under the rock; the mountains stand over it. S4: a way into a land runs over the
				-- city and the land only (no corridor of its own)
				if
					not way.tunnel
					and not way.land
					and lineDistance(way.pts, x, z) <= way.half + WorldFiller.CORRIDOR
				then
					error(`filler at ({x}, {z}) in the corridor of {way.id}`)
				end
			end
		end
	end)

	it("closes the gaps between neighbouring squares and the inner corners (no void there)", function()
		-- the gap between Duskwood's north edge and the Frost Peaks' south edge (332 studs), across its whole span
		for x = -380, 560, 20 do
			for z = -3250, -2940, 10 do
				local c = WorldFiller.classify(x, z, true)
				if c == "void" then
					error(`void between Duskwood and the Frost Peaks at ({x}, {z})`)
				end
			end
		end
		-- the Meadows / Ashen gap (116 studs; the maps' margins write it) and the strip north of the city
		for x = 740, 2600, 40 do
			for z = -1120, -1010, 10 do
				expect({ x, z, WorldFiller.classify(x, z, true) ~= "void" }).toEqual({ x, z, true })
			end
		end
		for x = -1000, 560, 20 do
			for z = -970, -610, 20 do
				expect({ x, z, WorldFiller.classify(x, z, true) ~= "void" }).toEqual({ x, z, true })
			end
		end
		-- inner corners: both sides of the Frost Peaks' south edge (west of the old gorge strip lies Owcze Pastwiska now,
		-- owner 2026-12-17: Data/Lands sheepdowns, its own ground)
		expect(WorldFiller.classify(-1000, -800, true)).toBe("map")
		for _, p in { { -700, -3100 }, { 1900, -3170 }, { 2000, -3160 } } do
			expect({ p[1], p[2], WorldFiller.classify(p[1], p[2], true) }).toEqual({ p[1], p[2], "filler" })
		end
		-- S4: south of the city by the Meadows lies the Meadows' land (Data/Lands): its own ground
		expect(WorldFiller.classify(300, 850, true)).toBe("map")
		-- the outside of the world stays void (each map's own rim stands there)
		for _, p in { { -1300, 0 }, { 3000, -2000 }, { 600, -5600 }, { 1600, 1400 }, { -1700, -4000 } } do
			expect({ p[1], p[2], WorldFiller.classify(p[1], p[2], true) }).toEqual({ p[1], p[2], "void" })
		end
	end)

	it("the horizon is never painted over the filler (WorldRegions.covered)", function()
		expect(WorldRegions.covered(-700, -3100, "duskwood", 0, true)).toBe(true)
		expect(WorldRegions.covered(300, 850, "city", 0, true)).toBe(true)
		expect(WorldRegions.covered(-1300, 0, "city", 0, true)).toBe(false)
	end)

	it("walls stand between the filler and the ways' corridors, never across a way or in a square", function()
		local walls = WorldFiller.walls(true)
		for _, seg in walls do
			local ax, az, bx, bz = seg[1], seg[2], seg[3], seg[4]
			local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
			expect(len > 0).toBe(true)
			local n = math.max(1, math.ceil(len / 4))
			for k = 0, n do
				local x, z = ax + (bx - ax) * k / n, az + (bz - az) * k / n
				for _, way in WorldWays do
					if lineDistance(way.pts, x, z) <= way.half + 8 then
						error(`a filler wall crosses {way.id} at ({x}, {z})`)
					end
				end
				for _, sq in WorldRegions.squares(true) do
					if math.abs(x - sq.cx) < sq.hx and math.abs(z - sq.cz) < sq.hz then
						error(`a filler wall stands in {sq.id} at ({x}, {z})`)
					end
				end
			end
			-- one side is filler, the other a corridor
			local mx, mz = (ax + bx) / 2, (az + bz) / 2
			local dx, dz = (bz - az) / len, -(bx - ax) / len
			local a = WorldFiller.classify(mx + dx * 8, mz + dz * 8, true)
			local b = WorldFiller.classify(mx - dx * 8, mz - dz * 8, true)
			local pair = if a < b then `{a}|{b}` else `{b}|{a}`
			expect(pair).toBe("corridor|filler")
		end
	end)
end)

describe("World filler: ground", function()
	local filler = FillerTerrain.get(true)

	it("climbs out of reach away from the maps, from each map's own ground at its edge", function()
		local list = points()
		local high, checked = 0, 0
		for i = 1, #list, 7 do
			local x, z = list[i][1], list[i][2]
			local far = true
			for _, r in WorldFiller.written(true) do
				local _, _, d = WorldFiller.nearestIn(r, x, z)
				far = far and d > FillerTerrain.BLEND
			end
			for _, r in filler.strips do
				local _, _, d = WorldFiller.nearestIn(r, x, z)
				far = far and d > FillerTerrain.BLEND
			end
			if far then
				checked += 1
				local h = filler.height(x, z)
				if h < FillerTerrain.MIN_PEAK then
					error(`filler at ({x}, {z}) only {h} studs high`)
				end
				if h >= 150 then
					high += 1
				end
			end
		end
		expect(checked > 100).toBe(true)
		expect(high > checked / 3).toBe(true)
		-- across the Duskwood / Frost Peaks gap: the seam meets each map's ground within a voxel, the middle is high
		local function seam(x: number, zMap: number, zFiller: number)
			local edge = assert(filler.ground(x, zMap))
			local h = filler.height(x, zFiller)
			expect({ x, zFiller, math.abs(h - edge) <= 4 }).toEqual({ x, zFiller, true })
		end
		-- (S5: x -256..320 is Szlak Olbrzymów's strip now)
		for _, x in { -340, 400, 550 } do
			seam(x, -2990, -2993) -- Duskwood writes to z -2992
			seam(x, -3198, -3195) -- the Frost Peaks write from z -3196
			expect(filler.height(x, -3094) > 150).toBe(true)
		end
	end)

	it("wears the rock of the map round it", function()
		local seen: { [string]: boolean } = {}
		for _, name in FillerTerrain.MATERIALS do
			seen[name] = true
		end
		local snow, basalt = false, false
		for _, p in points() do
			local h = filler.height(p[1], p[2])
			local m = filler.material(p[1], p[2], h, 0.3)
			expect({ m, seen[m] == true }).toEqual({ m, true })
			snow = snow or m == "Snow" or m == "Glacier"
			basalt = basalt or m == "Basalt"
		end
		expect(snow).toBe(true)
		expect(basalt).toBe(true)
		-- one block's voxels: solid under the ground, air over it
		local v = filler.voxels(-704, -3136, 4, 4, FillerTerrain.BOTTOM, 60)
		expect(#v.materials).toBe(4)
		expect(v.occupancy[1][1][1]).toBe(1)
		expect(v.occupancy[1][60][1]).toBe(0)
	end)
end)
