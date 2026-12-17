--!strict
-- Owner 2026-12-17: the city's important buildings on the map (Data/MapLandmarks + the city plan).
local T = require("./Test")
local CityLandmarks = require("../src/shared/Logic/CityLandmarks")
local MapLandmarks = require("../src/shared/Data/MapLandmarks")
local MapSearch = require("../src/shared/Logic/MapSearch")
local Town = require("../src/shared/Data/Town")
local pl = require("../src/shared/Data/Localization/pl")
local en = require("../src/shared/Data/Localization/en")

local describe, it, expect = T.describe, T.it, T.expect

describe("City landmarks", function()
	it(
		"every listed building stands in the city plan, has a name in both languages and sits inside the walls",
		function()
			local specials: { [string]: boolean } = {}
			for _, special in Town.city.specials do
				specials[special.id] = true
			end
			local bad = {}
			for _, def in MapLandmarks do
				if not specials[def.id] or pl[def.nameKey] == nil or en[def.nameKey] == nil then
					table.insert(bad, def.id)
				end
			end
			expect(bad).toEqual({})
			expect(#CityLandmarks.list()).toBe(#MapLandmarks)
			local half = Town.city.size / 2
			for _, landmark in CityLandmarks.list() do
				expect(math.abs(landmark.x) <= half and math.abs(landmark.z) <= half).toBe(true)
			end
		end
	)

	it("the town hall is major, keeps its banker and a door to walk to; only the city shows landmarks", function()
		local hall = CityLandmarks.get("ratusz")
		expect(hall ~= nil).toBe(true)
		if hall then
			expect(hall.major).toBe(true)
			expect(table.find(hall.npcs, "banker") ~= nil).toBe(true)
			expect((hall.doorX - hall.x) ^ 2 + (hall.doorZ - hall.z) ^ 2 > 0).toBe(true)
		end
		expect(#CityLandmarks.onMap("meadows")).toBe(0)
		expect(#CityLandmarks.onMap("city")).toBe(#CityLandmarks.list())
	end)

	it("the map search finds a building by its name without Polish letters", function()
		local index = MapSearch.build(function(key: string): string
			return pl[key] or key
		end)
		local found = false
		for _, result in MapSearch.search(index, "sukiennice") do
			if result.kind == "building" and result.id == "hala" then
				found = true
			end
		end
		expect(found).toBe(true)
	end)
end)
