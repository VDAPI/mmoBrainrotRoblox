--!strict
-- Prepared 2026-12-23 (not rated by the owner yet): the Crows' Field of the Meadows (Data/WorldModels crow_field) south
-- of the burnt mill. The common rules of a camp are checked by tests/worldmodels.spec.

local Areas = require("../src/shared/Data/Areas/meadows")
local ModelFloor = require("./ModelFloor")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldGen = require("../src/shared/Logic/WorldGen")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("the Crows' Field (world_crow_field_01, prepared)", function()
	local entry = ModelFloor.entry("crow_field")
	local geo, at = entry.geo, entry.placement.at

	it("carries a player up the rock's ramp to the oak", function()
		local feet, why = ModelFloor.walk(geo, {
			{ 0, -64 },
			{ 0, -15 },
			{ -15, 10 },
			{ -17, 19 },
			{ -14.4, 18.4 },
			{ -10, 16 },
			{ -5.5, 14.2 },
			{ 4.2, 13.7 },
			{ 12.2, 17.2 },
			{ 16.9, 23.4 },
			{ 17.4, 30 },
			{ 14.9, 35.5 },
		}, 0)
		expect(why).toBe("walked")
		expect((assert(feet, "the rock's top")) > 12).toBe(true)
	end)

	it("winds the shelf once round the tower and in through the breach, the ground floor open at its door", function()
		local way = {}
		for k = 0, 24 do
			local a = math.rad(-105 - 15 * k)
			table.insert(way, { -42 + 11 * math.cos(a), 15 + 11 * math.sin(a) })
		end
		table.insert(way, { -44.2, 9 })
		table.insert(way, { -42, 15 })
		local feet, why = ModelFloor.walk(geo, way, 0)
		expect(why).toBe("walked")
		expect(math.abs((assert(feet, "the tower's floor")) - 17) < 0.3).toBe(true)
		feet, why = ModelFloor.walk(geo, { { -24, 9 }, { -31, 12 }, { -34, 12.4 }, { -38, 13.5 }, { -42, 15 } }, 0)
		expect(why).toBe("walked")
		expect((assert(feet, "the tower's ground")) < 1).toBe(true)
	end)

	it("has no still crows on it (owner 2026-11-01), only the monsters' own", function()
		for _, name in geo.meshes or {} do
			expect(string.find(tostring(name), "wron", 1, true)).toBe(nil)
		end
		expect(geo.colors.krucze_oko).toBe(nil)
		expect(geo.colors.krucze_dziob).toBe(nil)
	end)

	it("leaves the burnt mill, its quest place and the other fields as they are", function()
		local names = {}
		for _, b in assert(WorldGen.get("meadows"), "the Meadows' generator").all() do
			names[b.name] = math.sqrt((b.at.x - at.x) ^ 2 + (b.at.z - at.z) ^ 2)
		end
		for _, name in { "BurntMill", "WitheredField_1", "WitheredField_2", "WitheredField_4", "AbandonedCart" } do
			expect(`{name} {names[name] ~= nil}`).toBe(`{name} true`)
		end
		for _, a in Areas.questAnchors :: { any } do
			if a.id == "mill_ruin" then
				expect(math.sqrt((a.x - at.x) ^ 2 + (a.z - at.z) ^ 2) > 100).toBe(true)
			end
		end
	end)

	it("is home to the crows' first group; the ground keeps its other kinds for the quests that count them", function()
		local first, kinds = nil, {}
		for _, s in Spawns.byMap.meadows do
			if s.areaId == "meadows_crowfield" then
				first = first or s
				for _, kind in s.members do
					kinds[kind] = (kinds[kind] or 0) + 1
				end
			end
		end
		expect(first.role).toBe("camp")
		expect(first.kind).toBe("carrionCrow")
		for _, area in Areas.areas do
			if area.id == "meadows_crowfield" then
				for _, kind in area.kinds do
					expect(`{kind} {(kinds[kind] or 0) > 0}`).toBe(`{kind} true`)
				end
			end
		end
	end)
end)
