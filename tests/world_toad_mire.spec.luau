--!strict
-- Prepared 2026-12-23 (not rated by the owner yet): the Toads' Mire of the Meadows (Data/WorldModels toad_mire)
-- south-east of Toad Pond. The common rules of a camp are checked by tests/worldmodels.spec.

local Areas = require("../src/shared/Data/Areas/meadows")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local ModelFloor = require("./ModelFloor")
local Outposts = require("../src/shared/Data/Outposts")
local QuestPlace = require("../src/shared/Logic/QuestPlace")
local Side = require("../src/shared/Data/Quests/Side")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("the Toads' Mire (world_toad_mire_01, prepared)", function()
	local entry = ModelFloor.entry("toad_mire")
	local geo, at = entry.geo, entry.placement.at
	local SCALE = assert(entry.place.scale, "enlarged 2026-12-23")

	it("opens the Toad King's hall in the hollow stump, over the pads and through the shallow pond", function()
		local _, why = ModelFloor.walk(
			geo,
			ModelFloor.art(entry, { { 0, -62 }, { 0, -24 }, { 0, -8 }, { -3.5, -3.6 }, { -6.2, 6.6 } }),
			0
		)
		expect(why).toBe("walked")
		_, why = ModelFloor.walk(geo, ModelFloor.art(entry, { { 0, -10 }, { 1, 12 }, { 2, 20 }, { 2, 30 } }), 0)
		expect(why).toBe("walked")
	end)

	it("carries a player over the boardwalk to the hall's doorstep", function()
		local feet, why = ModelFloor.walk(
			geo,
			ModelFloor.art(
				entry,
				{ { 10, -20 }, { 14.2, -19 }, { 18.5, -15.8 }, { 22.5, -14 }, { 27.5, -16.4 }, { 32.5, -18.5 } }
			),
			0
		)
		expect(why).toBe("walked")
		expect((assert(feet, "the deck")) > 1).toBe(true)
	end)

	it("lets the curious up the root's back and the seven brackets, one jump each", function()
		local feet, why = ModelFloor.walk(
			geo,
			ModelFloor.art(entry, { { 31, 31.3 }, { 28.5, 30.9 }, { 25, 30.4 }, { 20, 30.4 }, { 17, 29.7 } }),
			1
		)
		expect(why).toBe("walked")
		expect((assert(feet, "the root")) > 8 * SCALE).toBe(true)
		local steps: { number } = {}
		for _, c in geo.collide do
			if c.kind == "cyl" and c.z[2] > 10 * SCALE and c.z[2] - c.z[1] < 1.2 * SCALE then
				table.insert(steps, c.z[2])
			end
		end
		table.sort(steps)
		expect(#steps >= 7).toBe(true)
		expect(steps[1] - (feet :: number) < 2.5 * SCALE).toBe(true)
	end)

	it("holds a pond a player can always wade out of, at the lake's level", function()
		for _, z in geo.relief.z do
			if type(z) == "number" then
				expect(z > -2.9).toBe(true)
			end
		end
	end)

	it(
		"reaches its way in dry from the ground's arrival, and leaves the lake, the haven and its wagon alone",
		function()
			for k = 0, 1, 0.05 do
				local x, z = -456 + 56 * k, 632 + 4 * k
				expect(`{x} {MeadowsTerrain.isWater(x, z)}`).toBe(`{x} false`)
			end
			for _, lake in Areas.lakes :: { any } do
				expect(math.sqrt((lake.x - at.x) ^ 2 + (lake.z - at.z) ^ 2) - lake.r > 80).toBe(true)
			end
			for _, id in { "fisher", "jetty" } do
				local s = (Areas.sites :: any)[id]
				expect(math.sqrt((s.x - at.x) ^ 2 + (s.z - at.z) ^ 2) > 200).toBe(true)
			end
			for _, o in Outposts.list :: { any } do
				if o.map == "meadows" and o.wagon then
					expect(math.sqrt((o.wagon.x - at.x) ^ 2 + (o.wagon.z - at.z) ^ 2) > 120).toBe(true)
				end
			end
		end
	)

	it("is where Wit sends a player for the toads: a dry place before its way in, the toads' group inside", function()
		local place = QuestPlace.must("meadows.toadHall")
		expect(MeadowsTerrain.walkable(place.x, place.z)).toBe(true)
		local hinted = false
		for _, quest in Side.list :: { any } do
			if quest.id == "side_venom" then
				for _, choice in quest.choices.options do
					local effect = type(choice) == "table" and choice.effect
					hinted = hinted or (type(effect) == "table" and effect.at == "meadows.toadHall")
				end
			end
		end
		expect(hinted).toBe(true)
		local first
		for _, s in Spawns.byMap.meadows do
			if s.areaId == "meadows_toadmire" then
				first = first or s
			end
		end
		expect(first.role).toBe("camp")
		expect(first.kind).toBe("swampToad")
		expect(math.sqrt((first.position.x - place.x) ^ 2 + (first.position.z - place.z) ^ 2) < 60).toBe(true)
	end)
end)
