--!strict
-- The Ice Wolves' Valley (Data/WorldModels ice_wolf_valley; prepared 2026-12-23, the camp itself:
-- tests/worldmodels.spec R08).

local Areas = require("../src/shared/Data/Areas")
local ModelFloor = require("./ModelFloor")
local ModelWalk = require("./ModelWalk")
local Test = require("./Test")
local WorldModelsData = require("../src/shared/Data/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("World models: the Ice Wolves' Valley", function()
	-- 2026-12-23: enlarged (Data/WorldModels `scale`): the points below are the art's, walked in the placed size
	local entry = ModelFloor.entry("ice_wolf_valley")
	local geo = entry.geo
	local function walk(points: { { number } }): (number, string?)
		return ModelWalk.walk(geo, ModelFloor.art(entry, points), ModelFloor.STEP)
	end

	it("lead up the snow ramp and over the ice bridge to the shelf by the wolf's neck", function()
		local _, stop = walk({
			{ 0, -61 },
			{ 1, -44 },
			{ 26, -48 },
			{ 35, -46, 0 },
			{ 49, -39, 4.2 },
			{ 56.5, -24, 9.6 },
			{ 57.5, -6.5, 15.2 },
			{ 53.5, 10, 20.2 },
			{ 45, 22, 24 },
			{ 36.5, 29.5, 24 },
			{ 33, 32, 24 },
			{ 28, 33, 24 },
			{ 15.5, 33, 24 }, -- over the split
			{ 6, 32, 24 },
			{ 1.5, 25, 24 },
			{ 2.6, 20, 24 },
		})
		expect(stop).toBeNil()
	end)

	it("keep the split's floor open under the bridge to its blind end, and the dens open", function()
		local _, stop = walk({
			{ 1, -32, 0 },
			{ 17, -8, 0 },
			{ 19, 0, 0 },
			{ 21.5, 12, 0 },
			{ 23, 24, 0 },
			{ 22.5, 33, 0 },
			{ 20, 44, 0 },
			{ 18.5, 50, 0 },
		})
		expect(stop).toBeNil()
		for _, den in { { -17, -19 }, { -46, -18 }, { 36, -16 } } do
			_, stop = walk({ { 1, -32, 0 }, { 1, den[2] - 1, 0 }, { den[1], den[2], 0 } })
			expect(stop).toBeNil()
		end
	end)

	it("leave the Howling Rock, the trappers' cabin and the leopards' ledge where they stand", function()
		local sites = assert(Areas.byMap.frostpeak.sites, "sites")
		expect(sites.howlRock.x == -690 and sites.howlRock.z == 286).toBe(true)
		for _, p in WorldModelsData.placements do
			if p.id == "ice_wolf_valley" then
				expect(#(p.replacesBuilds or {})).toBe(0)
				expect(p.at.x == sites.iceWolfValley.x and p.at.z == sites.iceWolfValley.z).toBe(true)
			end
		end
	end)
end)
