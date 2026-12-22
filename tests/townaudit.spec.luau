--!strict
-- 2026-12-22 (R15): the fixes of the city's static audit that are pure logic: a garden fence's posts on the ground
-- (Parts.fence `gy`), the formal garden's middle inside its plot and its benches only where they fit
-- (Fill.innerPoint, Gardens.benchFits), the ramp lanterns off the streets (TownLamps.rampLanternSpot), the models'
-- light tags (Logic/TownModels.lightTag) and the outer wall's foot below the castle hill (TownTerrain.WALL_FOOT).

local Blueprint = require("../src/shared/Logic/TownGen/Blueprint")
local Fill = require("../src/shared/Logic/TownGen/Fill")
local Gardens = require("../src/shared/Logic/TownGen/Gardens")
local Parts = require("../src/shared/Logic/TownGen/Parts")
local Town = require("../src/shared/Data/Town")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownLamps = require("../src/shared/Logic/TownLamps")
local TownModels = require("../src/shared/Logic/TownModels")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("City audit fixes (R15)", function()
	it("stand each fence post and span on the ground under it", function()
		-- a bump 3 high in the middle of a 16-stud side
		local function gy(x: number, _z: number): number
			return 3 * math.max(0, 1 - math.abs(x - 8) / 4)
		end
		local bp = Blueprint.new(1)
		Parts.fence(bp, 0, gy(0, 0), 0, 16, gy(16, 0), 0, "wattle", gy)
		local spans = 0
		for _, slot in bp.kits do
			-- a span's foot a stud under the mean of its two posts' ground; the last post's under its own
			local x = slot.p[1]
			if slot.key == "prop:fenceWattle" then
				spans += 1
				local mean = (gy(x - 2, 0) + gy(x + 2, 0)) / 2
				expect(math.abs(slot.p[2] - (mean - 1)) < 1e-6).toBe(true)
			else
				expect(math.abs(slot.p[2] - (gy(x, 0) - 1)) < 1e-6).toBe(true)
			end
		end
		expect(spans).toBe(4)
		-- without `gy` the old straight line from end to end (the other maps' fences)
		local flat = Blueprint.new(1)
		Parts.fence(flat, 0, 0, 0, 16, 0, 0, "wattle")
		for _, slot in flat.kits do
			expect(slot.p[2]).toBe(-1)
		end
	end)

	it("put a formal garden's middle inside an L-shaped plot and its benches only inside it", function()
		-- an L whose vertices' mean lies in the missing corner
		local poly = { { -12, -12 }, { 12, -12 }, { 12, -4 }, { -4, -4 }, { -4, 12 }, { -12, 12 } }
		local mx, mz = Fill.centroid(poly)
		expect(TownGeom.inPoly(poly, mx, mz)).toBe(false)
		local x, z = Fill.innerPoint(poly)
		expect(TownGeom.inPoly(poly, x, z)).toBe(true)
		expect(TownGeom.edgeDist(poly, x, z) >= 3.5).toBe(true)
		-- a bench across the inner corner or into a `clear` circle does not fit, one inside does
		expect(Gardens.benchFits(poly, {}, 0, 0, 0, 4)).toBe(false)
		expect(Gardens.benchFits(poly, {}, -8, -8, 0, 4)).toBe(true)
		expect(Gardens.benchFits(poly, { { -8, -8, 3 } }, -8, -8, 0, 4)).toBe(false)
		expect(Gardens.benchFits(poly, {}, -8, 6, 90, 4)).toBe(true)
		expect(Gardens.benchFits(poly, {}, -10.5, 6, 0, 4)).toBe(false)
	end)

	it("keep every formal garden's benches and middle inside the garden", function()
		local function ground(_x: number, _z: number): number
			return 0
		end
		for _, g in Town.city.gardens do
			if g.kind ~= "formal" then
				continue
			end
			local b = Gardens.build(g, ground)
			for _, slot in b.bp.kits do
				if slot.key == "prop:bench" then
					expect({ g.id, TownGeom.inPoly(g.poly, b.at.x + slot.p[1], b.at.z + slot.p[3]) }).toEqual({
						g.id,
						true,
					})
				end
			end
		end
	end)

	it("keep the ramp lanterns off the streets other than their ramp's own", function()
		for _, l in Town.city.lamps do
			if l.kind == "rampLantern" then
				local x, z = TownLamps.rampLanternSpot(Town.city, l.x, l.z)
				-- the written lanterns are where the rule puts them (tools/town_lamps.luau)
				expect({ l.id, x, z }).toEqual({ l.id, l.x, l.z })
			end
		end
		-- the Royal Ramp's foot lantern of the plan (-261, 66.6) stood in the Herbalists' Lane: slid up the ramp
		local x, z = TownLamps.rampLanternSpot(Town.city, -261, 66.6)
		assert(x and z, "a spot up the ramp")
		expect(x > -261).toBe(true)
		expect(z).toBe(66.6)
	end)

	it("tag the models' lights: warm ones lamps, cold and coloured ones lights", function()
		expect(TownModels.lightTag("#FFBA6E")).toBe("lamp")
		expect(TownModels.lightTag("#FF9650")).toBe("lamp")
		expect(TownModels.lightTag("#8FA8C8")).toBe("light")
		expect(TownModels.lightTag("#7A6CFF")).toBe("light")
		expect(TownModels.lightTag("#BFF5DA")).toBe("light")
	end)

	it("keep the castle hill's fall-off low at the outer wall's foot by the north gate", function()
		-- 2 studs outside the wall's second run (the castle hill's side, toward Duskwood): ~8 or more under its top (30)
		local a, b = Town.city.wall[2], Town.city.wall[3]
		local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		local ux, uz = (b[1] - a[1]) / len, (b[2] - a[2]) / len
		for _, t in { 58, 62, 66 } do
			local x, z = a[1] + ux * t, a[2] + uz * t
			local nx, nz = -uz, ux
			if TownGeom.inPoly(Town.city.wall, x - nx * 2, z - nz * 2) then
				nx, nz = -nx, -nz
			end
			expect({ t, TownTerrain.heightAt(x - nx * 2, z - nz * 2) < 22 }).toEqual({ t, true })
		end
	end)
end)
