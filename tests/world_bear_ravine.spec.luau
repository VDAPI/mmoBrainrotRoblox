--!strict
-- Prepared 2026-12-23 (not rated by the owner yet): the Bears' Ravine of the Meadows (Data/WorldModels bear_ravine) in
-- the bowl of the generated waterfall. The common rules of a camp are checked by tests/worldmodels.spec, the generated
-- waterfall it stands for (the fallback) by tests/waterfall.spec.

local Areas = require("../src/shared/Data/Areas/meadows")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local ModelFloor = require("./ModelFloor")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldGen = require("../src/shared/Logic/WorldGen")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- The Moss Cave's mouth in the model's frame (map (745, 330)), its way in 45 degrees between +x and +y
local MOUTH = { 30, 29 }
local D = math.sqrt(0.5)

describe("the Bears' Ravine (world_bear_ravine_01, prepared)", function()
	local entry = ModelFloor.entry("bear_ravine")
	local geo, at = entry.geo, entry.placement.at

	it(
		"keeps the Moss Cave open: from the road through the bowl into the passage, as wide and high as the cave's",
		function()
			local cave
			for _, c in Areas.caves :: { any } do
				if c.cave == "meadows_cave" then
					cave = c
				end
			end
			expect(math.abs(at.x + MOUTH[2] - cave.x) < 0.5 and math.abs(at.z + MOUTH[1] - cave.z) < 0.5).toBe(true)
			local feet, why =
				ModelFloor.walk(geo, { { 4, -66 }, { 5, -44 }, { 4, -12 }, { 21, -4 }, { 27, 12 }, MOUTH }, 0)
			expect(why).toBe("walked")
			expect((assert(feet, "the mouth")) < 1.5).toBe(true)
			for side = -8, 8, 1 do
				for deep = -8, 24, 1 do
					local x, y = MOUTH[1] + D * (deep + side), MOUTH[2] + D * (deep - side)
					local floor = ModelFloor.step(geo, x, y, 1)
					expect(`{side} {deep} {floor ~= nil and floor < 2}`).toBe(`{side} {deep} true`)
				end
			end
			for name in geo.colors do
				if string.find(name, "mrok", 1, true) then
					-- the den's own dark is fine, the veil across the passage was a model of its own
					expect(name).toBe("jar_mrok")
				end
			end
		end
	)

	it("opens the bears' den under its overhang", function()
		local _, why = ModelFloor.walk(geo, { { 4, -12 }, { -1, 30 }, { -1, 44 } }, 0)
		expect(why).toBe("walked")
	end)

	it("moves the respawn point out before the way in, on level dry ground off the road and off the brook", function()
		local spot
		for _, c in Areas.avoid :: { any } do
			if c.r == 35 and c.x > 500 then
				expect(spot).toBe(nil)
				spot = c
			end
		end
		expect(math.sqrt((spot.x - at.x) ^ 2 + (spot.z - at.z) ^ 2) > 110).toBe(true)
		local level = MeadowsTerrain.height(spot.x, spot.z)
		for dx = -8, 8, 4 do
			for dz = -8, 8, 4 do
				expect(MeadowsTerrain.isWater(spot.x + dx, spot.z + dz)).toBe(false)
				expect(math.abs(MeadowsTerrain.height(spot.x + dx, spot.z + dz) - level) < 1).toBe(true)
			end
		end
		expect(MeadowsTerrain.roadDistance(spot.x, spot.z) > 2).toBe(true)
	end)

	it("stands for the generated waterfall only: the cave's veil of water and the dens on the plateau stay", function()
		local replaced = WorldModels.replacedBuilds("meadows", function(model)
			return model == "world_bear_ravine_01"
		end)
		local names = {}
		for _, b in assert(WorldGen.get("meadows"), "the Meadows' generator").all() do
			names[b.name] = true
		end
		for _, name in { "Waterfall", "FallsLedge", "UpperFalls" } do
			expect(names[name]).toBe(true)
			expect(replaced[name]).toBe(true)
		end
		for _, name in { "CaveCurtain", "BearDen_1", "BearDen_2", "BearDen_3" } do
			expect(names[name]).toBe(true)
			expect(replaced[name]).toBe(nil)
		end
	end)

	it("levels the upper brook's bed behind the cliffs, so no water stands in them", function()
		local line = MeadowsTerrain.streamLine(3)
		for _, p in line.pts do
			local x, y = p[2] - at.z, p[1] - at.x
			local covered = false
			for _, pad in entry.placement.pads do
				covered = covered or (x - pad.x) ^ 2 + (y - pad.y) ^ 2 < (pad.rIn - 5) ^ 2
			end
			expect(`{p[1]} {covered}`).toBe(`{p[1]} true`)
		end
	end)

	it("lets a player wade the brook beside the bowl and gives the bears its plaza", function()
		for x = 655, 690, 5 do
			local z = 264 + (x - 655) * 4 / 50
			local water = MeadowsTerrain.water(x, z)
			expect(water ~= nil and water - MeadowsTerrain.height(x, z) < 2.6).toBe(true)
		end
		local n = 0
		for _, s in Spawns.byMap.meadows do
			if s.areaId == "meadows_bearridge" and s.role == "camp" then
				n += 1
				expect(s.kind).toBe("brownBear")
				expect(math.abs(s.position.x - 704) < 1 and math.abs(s.position.z - 304) < 1).toBe(true)
			end
		end
		expect(n).toBe(1)
	end)
end)
