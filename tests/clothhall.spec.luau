--!strict
-- 2026-12-26 (owner: "są boczne wejścia w sukiennicach, przez które nie da się wejść"): a figure walks into the Cloth
-- Hall through every way in that is seen: the portals of both ends, the middle bay of both arcades over its stairs and
-- the arches at the arcades' ends. The solids are the model's own (Data/Town/Models), the ground the town's terrain.

local ModelFloor = require("./ModelFloor")
local ModelFrame = require("../src/shared/Logic/ModelFrame")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local BODY, STEP, HALF = 5, 2.2, 1 -- a figure's height, the most it walks up, half its width

local hall: any
for _, m in Town.models do
	if m.model == "city_clothhall_01" then
		hall = m
	end
end

-- Walks { x, y } points of the model a half stud at a time: nil, or what stopped it.
local function walk(points: { { number } }): string?
	local feet: number? = nil
	for i = 1, #points - 1 do
		local a, b = points[i], points[i + 1]
		local n = math.ceil(math.max(math.abs(b[1] - a[1]), math.abs(b[2] - a[2])) * 2)
		for k = 0, n do
			local x, y = a[1] + (b[1] - a[1]) * k / n, a[2] + (b[2] - a[2]) * k / n
			local wx, wz = ModelFrame.point(hall, x, y)
			local floor = TownTerrain.heightAt(wx, wz) - hall.y
			local from = feet or floor
			for _, c in hall.geo.collide do
				local lo, hi = ModelFloor.span(c, x, y, 0)
				if lo and hi > floor and hi <= from + STEP then
					floor = hi
				end
			end
			if floor > from + STEP then
				return string.format("a step from %.1f to %.1f at (%.1f, %.1f)", from, floor, x, y)
			end
			for _, c in hall.geo.collide do
				local lo, hi = ModelFloor.span(c, x, y, HALF)
				if lo and hi > floor + STEP and lo < floor + BODY then
					return string.format("a wall %.1f..%.1f at (%.1f, %.1f), feet %.1f", lo, hi, x, y, floor)
				end
			end
			feet = floor
		end
	end
	return nil
end

T.describe("The Cloth Hall's ways in (2026-12-26)", function()
	T.it("lets a figure through the middle of both long sides", function()
		for _, x in { -1, 0, 1 } do
			T.expect(walk({ { x, -34 }, { x, 34 } })).toBe(nil)
			T.expect(walk({ { x, 34 }, { x, -34 } })).toBe(nil)
		end
	end)

	T.it("lets a figure in at both ends", function()
		T.expect(walk({ { -48, 0 }, { -26, 0 } })).toBe(nil)
		T.expect(walk({ { 43, 0 }, { 26, 0 } })).toBe(nil)
	end)

	T.it("lets a figure into the arcades from their ends", function()
		for _, y in { -15.5, 15.5 } do
			T.expect(walk({ { -46, y }, { -30, y }, { 0, y } })).toBe(nil)
		end
	end)
end)
