--!strict
-- 2026-12-22 (R15): the fixes of the city's static audit that are pure logic: a garden fence's posts on the ground
-- (Parts.fence `gy`), the formal garden's middle inside its plot and its benches only where they fit
-- (Fill.innerPoint, Gardens.benchFits), the ramp lanterns off the streets (TownLamps.rampLanternSpot), the models'
-- light tags (Logic/TownModels.lightTag) and the outer wall's foot below the castle hill (TownTerrain.WALL_FOOT).

local Blueprint = require("../src/shared/Logic/TownGen/Blueprint")
local Fill = require("../src/shared/Logic/TownGen/Fill")
local Gardens = require("../src/shared/Logic/TownGen/Gardens")
local Parts = require("../src/shared/Logic/TownGen/Parts")
local KitPick = require("../src/shared/Logic/KitPick")
local KitSeat = require("../src/shared/Logic/KitSeat")
local LotPads = require("../src/shared/Logic/LotPads")
local Structures = require("../src/shared/Logic/TownGen/Structures")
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

	it("stop a garden fence at a bank and lower a span over a dip", function()
		local function spots(gy: (number, number) -> number): ({ { number } }, { { number } })
			local bp = Blueprint.new(1)
			Parts.fence(bp, 0, gy(0, 0), 0, 16, gy(16, 0), 0, "picket", gy)
			local spans, posts = {}, {}
			for _, slot in bp.kits do
				table.insert(if slot.key == "prop:fencePicket" then spans else posts, { slot.p[1], slot.p[2] })
			end
			return spans, posts
		end
		-- a bank 10 high between x = 4 and 8: no span over it, a post at its foot and the fence's last one
		local spans, posts = spots(function(x: number, _z: number): number
			return 10 * math.clamp((x - 4) / 4, 0, 1)
		end)
		expect(spans).toEqual({ { 2, -1 }, { 10, 9 }, { 14, 9 } })
		expect(posts).toEqual({ { 4, -1 }, { 16, 9 } })
		-- a pit 2 deep in the middle of the first span: the span goes down to it
		spans = spots(function(x: number, _z: number): number
			return -2 * math.max(0, 1 - math.abs(x - 2))
		end)
		expect(math.abs(spans[1][2] - (-2 + Parts.FENCE_DIP - 1)) < 1e-6).toBe(true)
		expect(spans[2][2]).toBe(-1)
	end)

	it("keep the eaves of the houses in a row out of the next house", function()
		-- how far each model reaches past its middle to the lot's local -X and +X (its walls, jetties and eaves in
		-- studs, measured on the GLBs of docs/ASSETS.md R10)
		local REACH: { [string]: { number } } = {
			city_patrician_01 = { 8.92, 8.92 },
			["house:corner:R"] = { 9.4, 7.91 },
			["house:corner:L"] = { 8.29, 9.4 },
			city_workshop_02 = { 8.31, 8.31 },
			city_cottage_02 = { 4.07, 4.07 },
			city_townhouse_2f = { 6.04, 6.04 },
			city_townhouse_3f = { 6.02, 6.02 },
			city_townhouse_narrow = { 4.02, 4.02 },
		}
		-- next to a craftsman's house or a cottage (its ridge under the corner house's eaves) only the walls count
		local WALLS = { 7.52, 7.52 }
		local function reach(lot: any, other: any): (number, number)
			local W, D = LotPads.footprint(lot)
			local key = LotPads.kitKey(lot)
			local choice = KitPick.pick(key, "city", lot.x, lot.z, D, W)
			assert(choice and choice.variant.foot, lot.id)
			local v = choice.variant
			local quarter = choice.yaw % 180 == 90
			local scale, stretch = KitSeat.houseFit(v.foot :: { number }, W, D, quarter, v.stretch)
			local low = other.style == "craft" or other.style == "cottage"
			local r = if lot.corner and low and not other.corner then WALLS else REACH[key] or REACH[v.model]
			return r[1] * scale * stretch, r[2] * scale * stretch
		end
		local rows = 0
		for i, a in Town.city.lots do
			for j, b in Town.city.lots do
				if i == j or a.rot ~= b.rot then
					continue
				end
				local r = math.rad(a.rot)
				local dx, dz = b.x - a.x, b.z - a.z
				local lx, lz = dx * math.cos(r) - dz * math.sin(r), dx * math.sin(r) + dz * math.cos(r)
				-- `b` next to `a` on its +X side in the same row
				if lx > 0 and lx < (a.w + b.w) / 2 + 2 and math.abs(lz) < 6 then
					rows += 1
					local _, right = reach(a, b)
					local left = reach(b, a)
					-- terraces share a party wall: a few hundredths of trim may meet
					expect({ a.id, b.id, right + left <= lx + 0.05 }).toEqual({ a.id, b.id, true })
				end
			end
		end
		expect(rows > 15).toBe(true)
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

	it("keep every ramp lantern on a post of its ramp (miasto R19)", function()
		local flames = Structures.rampFlames(Town.city)
		local seen = 0
		for _, l in Town.city.lamps do
			if l.kind == "rampLantern" then
				local near = math.huge
				for _, p in flames do
					near = math.min(near, math.sqrt((p.x - l.x) ^ 2 + (p.z - l.z) ^ 2))
				end
				expect({ l.id, near < 0.2 }).toEqual({ l.id, true })
				seen += 1
			end
		end
		expect(seen).toBe(#TownLamps.RAMP_SPOTS)
		-- one light a lantern, no pole
		local lights = 0
		for _, b in Structures.lamps(Town.city, TownTerrain.heightAt) do
			lights += #b.bp.lights
		end
		expect(lights).toBe(#Town.city.lamps)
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
