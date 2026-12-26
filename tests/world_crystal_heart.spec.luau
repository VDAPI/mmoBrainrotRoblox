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

	it("lead over the plaza and the Elite's round through the cavern under the heart to the lake behind", function()
		local _, stop = walk({
			{ 0, -72, 0 },
			{ 0, -36, 0.25 },
			{ 0, -14, 0.25 },
			{ 0, 9, 0.85 },
			{ 0, 30, 0.25 },
			{ 0, 40, 0.25 },
			{ -1.5, 52, 0.25 },
			{ -1, 61, 0.25 },
			{ 0, 69, 0 },
			{ 0, 78, 0 },
		})
		expect(stop).toBeNil()
	end)

	it("lead up the tilted floes: to the ship's deck and to the lookout over both circles, and back down", function()
		local _, ship = walk({
			{ -10, -14, 0.25 },
			{ -23.9, 13.5, 0.3 },
			{ -33, 7.3, 5.4 },
			{ -42.5, 0.9, 9.9 }, -- the gap in the rail
			{ -45, -3, 9.9 }, -- amidships
			{ -42.5, 0.9, 9.9 },
			{ -23.9, 13.5, 0.3 },
		})
		expect(ship).toBeNil()
		local _, lookout = walk({
			{ 14, 9, 0.85 },
			{ 27, 12, 0.3 },
			{ 42.5, 10, 7 },
			{ 47.5, 9.5, 7 },
			{ 48, 3, 7 },
			{ 44.5, -8, 12 },
			{ 40.5, -11.8, 12 }, -- the lookout
			{ 44.5, -8, 12 },
			{ 48, 3, 7 },
			{ 47.5, 9.5, 7 },
			{ 27, 12, 0.3 },
		})
		expect(lookout).toBeNil()
	end)

	it("give the pack and the Elite each a wide round of level ice, one behind the other from the way in", function()
		local scale = entry.place.scale or 1
		for _, spot in { { 0, -36, 25, 0.25 }, { 0, 9, 19, 0.85 } } do
			for k = 0, 11 do
				local a = k * math.pi / 6
				local r = (spot[3] - 1) * scale
				local _, stop = ModelWalk.walk(geo, {
					{ spot[1] * scale, spot[2] * scale, spot[4] * scale },
					{ spot[1] * scale + r * math.cos(a), spot[2] * scale + r * math.sin(a), spot[4] * scale },
				}, ModelFloor.STEP)
				expect(`{spot[3]} {k} {stop}`).toBe(`{spot[3]} {k} nil`)
			end
		end
	end)

	it("hold the story's crystals on open ice before the cave, in the clear sight of their scene", function()
		local anchor = assert(Areas.anchorById("crystal_garden"), "crystal_garden")
		expect(anchor.x == 306 and anchor.z == 612).toBe(true)
		local bx, by = AT.x - anchor.x, anchor.z - AT.z
		-- three studs round it a player stands free, and walks there from the plaza
		for _, d in { { 0, 0 }, { 3, 0 }, { -3, 0 }, { 0, 3 }, { 0, -3 } } do
			local _, stop =
				ModelWalk.walk(geo, { { 0, -32 * (entry.place.scale or 1), 0 }, { bx + d[1], by + d[2], 0 } })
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
