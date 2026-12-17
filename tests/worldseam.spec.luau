--!strict
-- Open world S1 prototype, the city's east gate walked into the Meadows (Data/WorldWays city_meadows): the seam of the
-- two terrain squares at world x 600 (Logic/WorldSeam: every column written by exactly one map, the boundary open
-- only where the way crosses, the Meadows' rim walls clipped at the seam), the city's cutting from the gate to the
-- edge (Logic/TownWays: the moat untouched, a walkable floor reaching the seam height) and the Meadows' west edge
-- (Data/Terrain/meadows `variant`: owner 2026-12-17, open onto the city's square, the old canyon a road over meadow). Lune runs with the prototype off: the live
-- layout must be unchanged, the prototype is built explicitly (`on = true`).

local MapRim = require("../src/shared/Logic/MapRim")
local MeadowsShape = require("../src/shared/Data/Terrain/meadows")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local Test = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local TownWays = require("../src/shared/Logic/TownWays")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldSeam = require("../src/shared/Logic/WorldSeam")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local MEADOWS_X = WorldLayout.PROTO_OFFSETS.meadows.x
local SEAM_X = 600

local function way(id: string): WorldWays.Way
	for _, w in WorldWays do
		if w.id == id then
			return w
		end
	end
	error(`no way {id}`)
end

local function eastGate(): any
	for _, gate in Town.city.gates do
		if gate.id == "east" then
			return gate
		end
	end
	error("no east gate")
end

describe("World seam (prototype off)", function()
	it("changes nothing in the live layout", function()
		expect(WorldLayout.proto).toBe(false)
		expect(WorldSeam.blockClip("city")).toBeNil()
		expect(WorldSeam.blockClip("meadows")).toBeNil()
		expect(#WorldSeam.edgeGaps("city")).toBe(0)
		local walls = MeadowsTerrain.rim.walls()
		expect(WorldSeam.clipWalls("meadows", walls)).toBe(walls)
		expect(#TownWays.active).toBe(0)
		expect(#TownWays.cuts(false)).toBe(0)
		expect(MeadowsShape.halfCap).toBeNil()
		expect(#MeadowsShape.clear).toBe(0)
		expect(#MeadowsTerrain.seamClear).toBe(0)
		expect(MeadowsTerrain.HALF).toBe(1008)
		-- the live rim and ramps are the off variant's
		local off = MeadowsShape.variant(false)
		expect(MeadowsShape.rim).toBe(off.rim)
		expect(MeadowsShape.ramps).toBe(off.ramps)
	end)
end)

describe("World seam: terrain blocks (prototype)", function()
	-- whether a map's writer (World/TerrainWriter: blocks from -half - margin in steps of 64, cut by `clip`) writes the
	-- 4-stud column whose centre is at world (x, z)
	local function writes(clip: WorldSeam.ClipFn, half: number, ox: number, x: number, z: number): boolean
		local B = 64
		local from, to = -half - 64, half + 64
		local lx = x - ox
		if lx < from or lx >= to or z < from or z >= to then
			return false
		end
		local bx = from + math.floor((lx - from) / B) * B
		local bz = from + math.floor((z - from) / B) * B
		local x1, z1, x2, z2 = clip(bx, bz, B)
		if x1 == nil then
			return false
		end
		return lx >= x1 and lx < x2 and z >= z1 and z < z2
	end

	it("writes every column along the seam exactly once", function()
		local cityClip = assert(WorldSeam.blockClip("city", true))
		local meadowsClip = assert(WorldSeam.blockClip("meadows", true))
		for x = 530, 670, 4 do
			for z = -598, 598, 4 do
				local c = writes(cityClip, 600, 0, x, z)
				local m = writes(meadowsClip, 1008, MEADOWS_X, x, z)
				if c == m then
					error(`column {x}, {z}: city {c}, meadows {m}`)
				end
				expect(c).toBe(x < SEAM_X)
			end
		end
	end)

	it("writes the maps' own squares and far margins whole", function()
		local cityClip = assert(WorldSeam.blockClip("city", true))
		for bx = -600, 488, 64 do
			local x1, z1, x2, z2 = cityClip(bx, -24, 64)
			expect({ x1, z1, x2, z2 }).toEqual({ bx, -24, bx + 64, 40 })
		end
		-- owner 2026-12-17: west of the city's square lies Owcze Pastwiska (Data/Lands sheepdowns): its own ground
		expect((cityClip(-664, -24, 64))).toBeNil()
		-- the block over the seam: cut back to it
		local x1, _, x2 = cityClip(552, -24, 64)
		expect({ x1, x2 }).toEqual({ 552, 600 })
		local meadowsClip = assert(WorldSeam.blockClip("meadows", true))
		expect((meadowsClip(-1072, 8, 64))).toBeNil()
		local a1, _, a2 = meadowsClip(-1008, 8, 64)
		expect({ a1, a2 }).toEqual({ -1008, -944 })
		-- past the city's square the Meadows' west margin lies over its land south of the city (S4, Data/Lands)
		expect((meadowsClip(-1072, 656, 64))).toBeNil()
		expect((meadowsClip(-1072, 1008, 64))).toBeNil()
		-- the block over the city's south edge: the city's north of it, the land's south of it (S4)
		expect((meadowsClip(-1072, 592, 64))).toBeNil()
	end)
end)

describe("World seam: boundary and walls (prototype)", function()
	it("opens the city's boundary wherever an open square or a land touches it, and where a way crosses", function()
		-- owner 2026-12-17 (Szepczące Łąki all round the city): the Meadows east, Podgórze north, Owcze Pastwiska
		-- west, Mill Vale south: no invisible wall on any side of the city's square
		local w = way("city_meadows")
		local gaps = WorldSeam.edgeGaps("city", true)
		for _, side in { "north", "south", "east", "west" } do
			local list = {}
			for _, gap in gaps do
				if gap.side == side then
					table.insert(list, gap)
				end
			end
			expect({ side, #WorldSeam.wallPieces(-600, 600, list, side) }).toEqual({ side, 0 })
		end
		-- the east gate way's own crossing is listed too
		local found = false
		for _, gap in gaps do
			if gap.side == "east" and math.abs((gap.from + gap.to) / 2 - 48) < 0.01 then
				found = true
				expect(gap.to - gap.from).toBeNear(2 * (w.half + WorldSeam.GAP_PAD), 0.01)
			end
		end
		expect(found).toBe(true)
		-- a square with no neighbour on a side keeps one whole wall there (the Meadows' south edge)
		local south = {}
		for _, gap in WorldSeam.edgeGaps("meadows", true) do
			if gap.side == "south" then
				table.insert(south, gap)
			end
		end
		expect(#WorldSeam.wallPieces(600, 2616, south, "south")).toBe(1)
	end)

	it("splits walls around gaps and drops slivers", function()
		local gaps = { { side = "east", from = -10, to = 10 }, { side = "east", from = 5, to = 30 } }
		local pieces = WorldSeam.wallPieces(-50, 50, gaps, "east")
		expect(pieces).toEqual({ { -50, -10 }, { 30, 50 } })
		expect(WorldSeam.wallPieces(-50, 50, { { side = "east", from = -60, to = 49.8 } }, "east")).toEqual({})
	end)

	it("clips the Meadows' rim walls at the seam and leaves the canyon open", function()
		local proto = MeadowsShape.variant(true)
		local rim = MapRim.new(proto.rim)
		local walls = WorldSeam.clipWalls("meadows", rim.walls(), true)
		local edge = SEAM_X - MEADOWS_X -- -1008
		for _, seg in walls do
			expect(math.min(seg[1], seg[3]) >= edge - 1e-6).toBe(true)
		end
		-- walk the floor of the canyon from the old portal to the seam: no wall crosses it
		local floor = { { -904, 0 }, { -944, 20 }, { -978, 40 }, { -1008, 48 } }
		local function crosses(ax: number, az: number, bx: number, bz: number, s: { number }): boolean
			local function side(px: number, pz: number, qx: number, qz: number, rx: number, rz: number): number
				return (qx - px) * (rz - pz) - (qz - pz) * (rx - px)
			end
			local d1 = side(ax, az, bx, bz, s[1], s[2])
			local d2 = side(ax, az, bx, bz, s[3], s[4])
			local d3 = side(s[1], s[2], s[3], s[4], ax, az)
			local d4 = side(s[1], s[2], s[3], s[4], bx, bz)
			return d1 * d2 < 0 and d3 * d4 < 0
		end
		for i = 1, #floor - 1 do
			for _, seg in walls do
				expect(crosses(floor[i][1], floor[i][2], floor[i + 1][1], floor[i + 1][2] + 0.01, seg)).toBe(false)
			end
		end
		-- a segment over the seam keeps its Meadows part
		local clipped = WorldSeam.clipWalls("meadows", { { -1000, 0, -1020, 0 }, { -1030, 5, -1040, 5 } }, true)
		expect(#clipped).toBe(1)
		expect(clipped[1][3]).toBeNear(edge, 1e-6)
	end)
end)

describe("City cutting to the east edge (TownWays, prototype)", function()
	local cut = TownWays.cuts(true)[1]
	local clear = Town.city.terrain.moat.center + Town.city.terrain.moat.half
	-- the ground with the cut, as TownTerrain builds it (the plan's ground here is the live one: no cut in Lune)
	local px, pz = TownWays.pointAt(cut, cut.s1)
	cut.y0 = TownTerrain.planHeight(px, pz)
	local function ground(x: number, z: number): number
		local h = TownTerrain.planHeight(x, z)
		local dWall = TownGeom.edgeDist(Town.city.wall, x, z)
		if TownGeom.inPoly(Town.city.wall, x, z) then
			return h
		end
		return (TownWays.apply(cut, x, z, h, dWall, clear))
	end

	it("leaves the east gate on the way to the square's edge", function()
		expect(cut.id).toBe("city_meadows")
		expect(cut.gate).toBe("east")
		local gate = eastGate()
		expect(cut.pts[1][1]).toBe(gate.x)
		expect(cut.pts[1][2]).toBe(gate.z)
		local ex, ez = TownWays.pointAt(cut, cut.sEdge)
		expect(ex).toBeNear(SEAM_X, 0.01)
		expect(ez).toBeNear(48, 0.01)
		expect(cut.top).toBe(way("city_meadows").seamY)
	end)

	it("keeps the moat and the drawbridge's ground as they are", function()
		for x = 460, 500, 2 do
			for z = 30, 90, 4 do
				local dWall = TownGeom.edgeDist(Town.city.wall, x, z)
				if dWall <= clear and not TownGeom.inPoly(Town.city.wall, x, z) then
					expect(ground(x, z)).toBe(TownTerrain.planHeight(x, z))
				end
			end
		end
	end)

	it("reaches the seam height across the floor and stays walkable", function()
		local w = way("city_meadows")
		for off = -(w.half - 2), w.half - 2, 2 do
			expect(math.abs(ground(598, 48 + off) - cut.top) < 0.3).toBe(true)
		end
		-- along the floor (centre line and 8 studs to each side): rise per stud under tan 35 deg
		local step = 2
		for s = 0, cut.sEdge - step, step do
			local ax, az = TownWays.pointAt(cut, s)
			local bx, bz = TownWays.pointAt(cut, s + step)
			if TownGeom.edgeDist(Town.city.wall, ax, az) > clear + 2 then
				local rise = math.abs(ground(bx, bz) - ground(ax, az)) / step
				expect(rise < 0.7).toBe(true)
			end
		end
	end)

	it("paints a road along the floor", function()
		local roads = TownWays.roads({ cut })
		expect(#roads).toBe(1)
		expect(roads[1].pts).toBe(cut.pts)
	end)
end)

describe("Meadows west canyon to the seam (prototype)", function()
	local proto = MeadowsShape.variant(true)
	local rim = MapRim.new(proto.rim)
	local w = way("city_meadows")

	it("meets the way at the west edge, the ramp holding the seam height", function()
		local found = false
		for _, p in w.pts do
			if p[1] == SEAM_X then
				found = true
			end
		end
		expect(found).toBe(true)
		expect(proto.halfCap).toBe((SEAM_X - MEADOWS_X) * -1)
		-- the ramp holds the floor at the seam height from the first bend past the edge
		local ramp = proto.ramps[#proto.ramps]
		for i = 3, #ramp.pts do
			expect(ramp.pts[i][3]).toBe(w.seamY)
		end
		expect(#proto.ramps).toBe(#MeadowsShape.variant(false).ramps + 1)
	end)

	it("opens the west edge onto the city's square: the old canyon's floor is open meadow, no rim over it", function()
		-- owner 2026-12-17 (Szepczące Łąki all round the city): the outline runs past the west edge from the north-west
		-- mountains (over the smugglers' tunnel) to the reed lobe, the ground blends into the city's edge
		expect(proto.westSeam).toBe(96)
		for _, p in { { -904, 0 }, { -944, 20 }, { -978, 40 }, { -1006, 48 }, { -1000, -300 }, { -1000, 400 } } do
			expect({ p[1], p[2], rim.signed(p[1], p[2]) < -10 }).toEqual({ p[1], p[2], true })
		end
		-- the north-west mountains stay
		expect(rim.signed(-900, -700) > 0).toBe(true)
	end)

	it("ends at the first point of the way inside the Meadows' land", function()
		local last = w.pts[#w.pts]
		expect(MeadowsTerrain.rim.inside(last[1] - MEADOWS_X, last[2])).toBe(true)
		expect(w.pts[1][1]).toBe(eastGate().x)
		expect(w.pts[1][2]).toBe(eastGate().z)
	end)
end)
