--!strict
-- The Crystal Heart of the Frozen Lake (Data/WorldModels crystal_heart; prepared 2026-12-23, the camp itself:
-- tests/worldmodels.spec R08).

local Areas = require("../src/shared/Data/Areas")
local CutsceneData = require("../src/shared/Data/Cutscenes")
local Cutscenes = require("../src/shared/Logic/Cutscenes")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local ModelFloor = require("./ModelFloor")
local ModelWalk = require("./ModelWalk")
local Test = require("./Test")
local WorldModelsData = require("../src/shared/Data/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("World models: the Crystal Heart", function()
	-- 2026-12-23: enlarged (Data/WorldModels `scale`): the points below are the art's, walked in the placed size
	local entry = ModelFloor.entry("crystal_heart")
	local geo = entry.geo
	local function walk(points: { { number } }): (number, string?)
		return ModelWalk.walk(geo, ModelFloor.art(entry, points), ModelFloor.STEP)
	end
	local AT = { x = 306, z = 638 }

	it("lead through the cave under the heart from the plaza to the lake behind", function()
		local _, stop = walk({
			{ 0, -72, 0 },
			{ 0, -32, 0 },
			{ 0, -4, 0 },
			{ 0, 4, 0 },
			{ 1.5, 14, 0 },
			{ 0, 24, 0 },
			{ -1.5, 34, 0 },
			{ 0, 44, 0 },
			{ 0, 50, 0 },
			{ 4, 66, 0 },
		})
		expect(stop).toBeNil()
	end)

	it(
		"lead the loop over the plates: the lookout, the back of the cave, the ship's deck and down to the plaza",
		function()
			local _, stop = walk({
				{ 14, -31, 0 },
				{ 21.5, -26, 0 },
				{ 42, -13.2, 8 },
				{ 49, -9, 8 },
				{ 49.7, -1.5, 8 },
				{ 47.3, 21.5, 17 },
				{ 45, 29.5, 17 },
				{ 42, 27.5, 17 },
				{ 31, 6.2, 22.7 },
				{ 25.5, -4.5, 25.5 }, -- the lookout
				{ 31, 6.2, 22.7 },
				{ 42, 27.5, 17 },
				{ 45, 29.5, 17 },
				{ 41.5, 34, 17 },
				{ 10, 53.5, 22 },
				{ -3.5, 53, 22 },
				{ -33, 42, 14.6 },
				{ -34.5, 18.9, 9.8 }, -- over the broken stern
				{ -42.1, 13.6, 10.7 },
				{ -49.3, 5.6, 11.4 }, -- amidships, by the mast's foot
				{ -46.1, 1.2, 10.6 }, -- the gap in the rail
				{ -38, -16.4, 5.4 },
				{ -30, -34, 0 },
				{ -14, -33, 0 },
			})
			expect(stop).toBeNil()
		end
	)

	it("hold the story's crystals on open ice before the cave, in the clear sight of their scene", function()
		local anchor = assert(Areas.anchorById("crystal_garden"), "crystal_garden")
		expect(anchor.x == 306 and anchor.z == 621).toBe(true)
		local bx, by = AT.x - anchor.x, anchor.z - AT.z
		-- three studs round it a player stands free, and walks there from the plaza
		for _, d in { { 0, 0 }, { 3, 0 }, { -3, 0 }, { 0, 3 }, { 0, -3 } } do
			local _, stop =
				ModelWalk.walk(geo, { { 0, -32 * assert(entry.place.scale), 0 }, { bx + d[1], by + d[2], 0 } })
			expect(stop).toBeNil()
		end
		local shot
		for _, scene in CutsceneData.list do
			if scene.id == "crystalPulse" then
				shot = scene.shot
			end
		end
		-- the camera's way (Logic/Cutscenes.frame) and its line to the crystals, off every solid by a stud
		for k = 0, 10 do
			local eye, look =
				Cutscenes.frame(assert(shot, "shot") :: any, { x = anchor.x, y = 4, z = anchor.z }, nil, k / 10)
			for n = 0, 20 do
				local x, z = eye.x + (look.x - eye.x) * n / 20, eye.z + (look.z - eye.z) * n / 20
				local y = eye.y + (look.y - eye.y) * n / 20
				local top = ModelWalk.top(geo, AT.x - x, z - AT.z, 1, y + 1)
				expect(`{k}/{n} {top < y - 1}`).toBe(`{k}/{n} true`)
			end
		end
	end)

	it("open from the patrol road down a gentle ramp on the lake's steep shore", function()
		local steepest = 0
		for z = 444, 572 do
			local rise = math.abs(MapTerrain.height("frostpeak", 306, z + 1) - MapTerrain.height("frostpeak", 306, z))
			steepest = math.max(steepest, rise)
		end
		expect(`{steepest < 0.36}`).toBe("true") -- under 20 degrees
		expect(math.abs(MapTerrain.height("frostpeak", 306, 562) - 22) < 0.3).toBe(true)
	end)

	it("leave the trappers' ice holes and the frozen boat out of its circle", function()
		local data = Areas.byMap.frostpeak
		local sites = assert(data.sites, "sites")
		expect(sites.crystals.x == AT.x and sites.crystals.z == AT.z).toBe(true)
		local function away(x: number, z: number): number
			return math.sqrt((x - AT.x) ^ 2 + (z - AT.z) ^ 2)
		end
		expect(away(sites.frozenBoat.x, sites.frozenBoat.z) > 115 + 16).toBe(true)
		for _, p in WorldModelsData.placements do
			if p.id == "trapper_camp" then
				for _, spot in (p :: any).fishing.spots do
					expect(away(p.at.x - spot[1], p.at.z + spot[2]) > 110).toBe(true)
				end
			end
		end
	end)
end)
