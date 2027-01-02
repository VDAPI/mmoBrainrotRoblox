--!strict
-- Ways over the known breaks of the navmesh (Logic/NavSeams, bug 215).

local MapTerrain = require("../src/shared/Logic/MapTerrain")
local NavPath = require("../src/shared/Logic/NavPath")
local NavSeams = require("../src/shared/Logic/NavSeams")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

type Point = NavPath.Point

-- A navmesh of three closed parts: the two halls south of z = -151 and the rest of the cave.
local function part(p: Point): string
	return if p.z > -151 then "cave" elseif p.x > 0 then "queen" else "larder"
end
local function find(a: Point, b: Point): { Point }?
	return if part(a) == part(b) then { a, b } else nil
end

describe("NavSeams", function()
	local queen: Point = { x = 199, y = -6, z = -211 }
	local larder: Point = { x = -118, y = -4, z = -211 }
	local cave: Point = { x = 0, y = 0, z = 100 }

	it("joins the two sides of one break, both ways", function()
		for _, hall in { queen, larder } do
			local out = assert(NavSeams.cross("ashen_lair", hall, cave, find))
			expect(#out).toBe(4)
			expect(out[1]).toEqual(hall)
			expect(out[4]).toEqual(cave)
			local back = assert(NavSeams.cross("ashen_lair", cave, hall, find))
			expect(back[1]).toEqual(cave)
			expect(back[4]).toEqual(hall)
		end
	end)

	it("goes from one closed hall to the other over two breaks", function()
		for _, pair in { { queen, larder }, { larder, queen } } do
			local way = assert(NavSeams.cross("ashen_lair", pair[1], pair[2], find))
			expect(#way).toBe(6)
			expect(way[1]).toEqual(pair[1])
			expect(way[6]).toEqual(pair[2])
			for i = 1, #way, 2 do
				expect(part(way[i])).toBe(part(way[i + 1]))
			end
		end
	end)

	it("finds nothing on a map without breaks or without a way to them", function()
		expect(NavSeams.cross("ashen_cave", queen, cave, find)).toBeNil()
		expect(NavSeams.cross("ashen_lair", queen, cave, function()
			return nil
		end)).toBeNil()
	end)

	it("crosses on even ground", function()
		for mapId, seams in NavSeams.byMap do
			for _, seam in seams do
				local last: number? = nil
				for i = 0, 12 do
					local t = i / 12
					local x = seam.a.x + (seam.b.x - seam.a.x) * t
					local z = seam.a.z + (seam.b.z - seam.a.z) * t
					local floor = assert(MapTerrain.height(mapId, x, z))
					expect(math.abs(floor - (last or floor)) < 1).toBe(true)
					last = floor
				end
			end
		end
	end)
end)
