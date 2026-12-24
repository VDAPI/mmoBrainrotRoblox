--!strict
-- S21: service signs beside the city NPCs (Logic/TownSigns).

local Town = require("../src/shared/Data/Town")
local TownSigns = require("../src/shared/Logic/TownSigns")
local TownModels = require("../src/shared/Logic/TownModels")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Town signs", function()
	local signs = TownSigns.list()

	it("give every service building one sign", function()
		local wanted: { [string]: boolean } = {}
		for _, spot in Town.city.npcs do
			if spot.at and Town.special(spot.at) then
				wanted[spot.at] = true
			end
		end
		local seen: { [string]: number } = {}
		for _, sign in signs do
			seen[sign.at] = (seen[sign.at] or 0) + 1
		end
		for at in wanted do
			expect(seen[at]).toBe(1)
		end
	end)

	it("name the places without an NPC of their own", function()
		for _, id in { "gildia", "placProby" } do
			local n = 0
			for _, sign in signs do
				n += if sign.at == id then 1 else 0
			end
			expect({ id, n }).toEqual({ id, 1 })
		end
	end)

	it("stand on open ground, clear of the NPCs, near their NPC", function()
		for _, sign in signs do
			expect(TownTerrain.isOpen(sign.x, sign.z, 1.5)).toBe(true)
			local nearest = math.huge
			for _, spot in Town.city.npcs do
				local d = math.sqrt((spot.x - sign.x) ^ 2 + (spot.z - sign.z) ^ 2)
				expect(d >= 2.5).toBe(true)
				if spot.at == sign.at then
					nearest = math.min(nearest, d)
				end
			end
			-- 2026-12-16: a whole Blender building's sign stands by its stairs (by the arrival point), not by its NPC
			local model = Town.model(sign.at)
			if model then
				local ax, az = TownModels.arrive(model)
				-- 2026-12-16: beside the stairs (off TownModels.entranceLane): wide stairs push it farther out
				local lane = TownModels.entranceLane(model)
				-- miasto R29: a landmark's sign stands farther aside, so it does not cover the entrance in the approach's view
				local reach = math.max(12, math.min(lane[3] - lane[1], lane[4] - lane[2]) / 2 + 17.5)
				expect(math.sqrt((ax - sign.x) ^ 2 + (az - sign.z) ^ 2) <= reach).toBe(true)
			else
				expect(nearest <= TownSigns.SIDE * 2 + 0.01).toBe(true)
			end
		end
	end)

	it("have text in both languages", function()
		for _, sign in signs do
			expect(type((pl :: any)[sign.key])).toBe("string")
			expect(type((en :: any)[sign.key])).toBe("string")
		end
	end)
end)
