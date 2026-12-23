--!strict
-- The Frost Giants' Hold, the Hall of Thrones (Data/WorldModels giants_hold; prepared 2026-12-23, the camp itself:
-- tests/worldmodels.spec R08).

local Areas = require("../src/shared/Data/Areas")
local ModelWalk = require("./ModelWalk")
local Quests = require("../src/shared/Data/Quests")
local Test = require("./Test")
local WorldModelsData = require("../src/shared/Data/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("World models: the Frost Giants' Hold", function()
	local geo = WorldModelsData.geo.world_giants_hold_01

	it("lead from the gate over the yard, past the hearth to the throne's side", function()
		local _, stop = ModelWalk.walk(geo, {
			{ 2, -76, 0 },
			{ 2, -28, 0 },
			{ 9, -8, 0 },
			{ 9, 8, 0 },
			{ -6, 14, 0 },
			{ -8, 36, 0 },
			{ -8, 44, 0 },
		})
		expect(stop).toBeNil()
	end)

	it("lead up the snow ramp to the throwing ledge", function()
		local _, stop = ModelWalk.walk(geo, {
			{ 2, -40, 0 },
			{ -14, -46, 0 },
			{ -26, -52, 0 },
			{ -31.5, -52, 0 },
			{ -32, -45, 2.4 },
			{ -32.5, -34, 8.3 },
			{ -33, -22, 14.8 },
			{ -33, -10, 21.2 },
			{ -33.5, -2.5, 25 },
			{ -35, 6, 25 },
			{ -46, 4, 25 },
		})
		expect(stop).toBeNil()
	end)

	it("let whoever falls off the ledge walk out to the yard between it and the hall", function()
		-- three lines abreast from behind the ledge, between it and the hall's wall (4.4 studs clear at a wedge stone 2
		-- high, 7 and more elsewhere), out past the snow-shoes
		for _, x in { -27.4, -26, -24.95 } do
			local _, stop = ModelWalk.walk(geo, { { x, 27, 0 }, { x, 8 }, { x, 0 }, { -22, -4, 0 }, { -14, -14, 0 } })
			expect(`{x}: {stop}`).toBe(`{x}: nil`)
		end
		-- and off the ledge's far side, past the woodpile
		local _, stop = ModelWalk.walk(geo, { { -52, 29, 0 }, { -34, 27, 0 }, { -24.5, 25, 0 } })
		expect(stop).toBeNil()
	end)

	it("keep the way under the table and the benches open", function()
		local _, stop = ModelWalk.walk(geo, { { 24, -24, 0 }, { 56, -24, 0 } })
		expect(stop).toBeNil()
	end)

	it("hold the skald's Hall of Thrones in the yard, at the end of the spur from the pass road", function()
		local data = Areas.byMap.frostpeak
		local thrones = assert(data.sites, "sites").thrones
		local goal = assert(Quests.Side.get("side_fp_thrones"), "side_fp_thrones").objectives[1] :: any
		expect(goal.x == thrones.x and goal.z == thrones.z).toBe(true)
		local _, stop = ModelWalk.walk(geo, { { 2, -76, 0 }, { 222 - thrones.x, thrones.z - 106, 0 } })
		expect(stop).toBeNil()
		local spur = false
		for _, road in data.roads do
			spur = spur or (road.points[1] == 220 and road.points[4] == 20)
		end
		expect(spur).toBe(true)
	end)
end)
