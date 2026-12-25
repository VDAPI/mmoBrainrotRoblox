--!strict
-- The Yeti Caves (Data/WorldModels yeti_caves; prepared 2026-12-23, the camp itself: tests/worldmodels.spec R08).

local LandTerrain = require("../src/shared/Logic/LandTerrain")
local ModelFloor = require("./ModelFloor")
local ModelWalk = require("./ModelWalk")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("World models: the Yeti Caves", function()
	-- 2026-12-23: enlarged (Data/WorldModels `scale`): the points below are the art's, walked in the placed size
	local entry = ModelFloor.entry("yeti_caves")
	local geo = entry.geo
	local function walk(points: { { number } }): (number, string?)
		return ModelWalk.walk(geo, ModelFloor.art(entry, points), ModelFloor.STEP)
	end

	it("lead from the gate of ice up the snow ramp to the den and over the grotto to the lookout", function()
		local _, stop = walk({
			{ -76, -46 },
			{ -50, -44 },
			{ 2, -35 },
			{ 28, -46 },
			{ 41, -51.5, 3.2 },
			{ 50.5, -46, 6.8 },
			{ 56, -33.5, 10.8 },
			{ 56, -16, 14 },
			{ 53, -10.5, 14 },
			{ 44, -8, 14 },
			{ 44, 5, 14 }, -- inside the den
			{ 44, -8, 14 },
			{ 40, -6, 14 },
			{ 34, 0, 14 },
			{ 26, 0, 14.7 }, -- between the snowballs and the wall
			{ 9, -4, 20.7 },
			{ -12, -1, 28.2 },
			{ -21, 4.95, 31 },
			{ -27, 4.95, 31 },
			{ -33.5, 4.95, 31 },
			{ -35, -3, 31 },
			{ -37.7, 6, 31 }, -- inside the lookout
		})
		expect(stop).toBeNil()
	end)

	it("keep the grotto's hall open under the ledge", function()
		local _, stop = walk({ { 2, -35, 0 }, { 0, -10, 0 }, { 0, 5, 0 }, { 4, 11, 0 } })
		expect(stop).toBeNil()
	end)

	it("stand for the generated den, their gate at the end of its road spur", function()
		-- 2026-12-25: on the Frost Peaks' land in the west (Data/Lands/rimewilds; the square's site -166, -702 before)
		local data = LandTerrain.data("rimewilds")
		local site = data.sites.yetiDen
		local place = ModelFloor.entry("yeti_caves").place
		expect({ place.x + 1104, place.z + 4252, place.rot }).toEqual({ site.x, site.z, site.rot })
		local spur = false
		for _, road in data.areas.roads do
			local n = #road.points
			spur = spur or (road.points[n - 1] == -64 and road.points[n] == -684)
		end
		expect(spur).toBe(true)
	end)
end)
