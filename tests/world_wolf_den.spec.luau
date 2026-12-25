--!strict
-- Prepared 2026-12-23 (not rated by the owner yet): the Wolves' Lair of the Meadows (Data/WorldModels wolf_den), since
-- 2026-12-25 in the Wolf Hills on Mill Vale (Data/Lands/millvale). The common rules of a camp are checked by
-- tests/worldmodels.spec.

local LandGen = require("../src/shared/Logic/LandGen")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local ModelFloor = require("./ModelFloor")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldGen = require("../src/shared/Logic/WorldGen")
local WorldLayout = require("../src/shared/Data/WorldLayout")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("the Wolves' Lair (world_wolf_den_01, prepared)", function()
	local entry = ModelFloor.entry("wolf_den")
	local geo = entry.geo
	local offset = assert(WorldLayout.offset("meadows"), "the Meadows' place")
	local at = { x = entry.place.x - offset.x, z = entry.place.z - offset.z } -- map-relative
	local SCALE = assert(entry.place.scale, "enlarged 2026-12-23")

	it("lets a player up the natural ramp and out on the Howling Rock", function()
		local top, why = ModelFloor.walk(
			geo,
			ModelFloor.art(entry, {
				{ 0, -60 },
				{ 0, -20 },
				{ 30, -10 },
				{ 50, -7 },
				{ 48.5, 9 },
				{ 38.5, 20 },
				{ 23, 23 },
			}),
			0
		)
		expect(why).toBe("walked")
		top, why = ModelFloor.walk(
			geo,
			ModelFloor.art(entry, { { 23, 23 }, { 8, 21.5 }, { 4, 22 }, { -5.5, 1 } }),
			(assert(top, "the ramp's top"))
		)
		expect(why).toBe("walked")
		expect((assert(top, "the rock's tip")) > 29 * SCALE).toBe(true)
	end)

	it("keeps its three dens open", function()
		for _, den in { { -14, 9 }, { 20, 8 }, { -41, 9.5 } } do
			local feet, why = ModelFloor.walk(geo, ModelFloor.art(entry, { { den[1], den[2] - 8 }, den }), 2 * SCALE)
			expect(why).toBe("walked")
			expect(feet ~= nil).toBe(true)
		end
	end)

	it("is the only lair here: the land's simple stones give way to it, the old hills in the east hold none", function()
		local dens = 0
		for _, b in assert(LandGen.get("millvale"), "Mill Vale").builds do
			if string.find(b.name, "WolfDen", 1, true) then
				dens += 1
				expect(table.find(entry.placement.replacesBuilds, b.name) ~= nil).toBe(true)
			end
		end
		expect(dens).toBe(1)
		for _, b in assert(WorldGen.get("meadows"), "the Meadows' generator").all() do
			for _, word in { "howlTree", "WolfDen", "WolfTrail" } do
				expect({ b.name, string.find(b.name, word, 1, true) }).toEqual({ b.name, nil })
			end
		end
	end)

	it("is home to the hunting ground's first group, the wolves in the bowl's gate", function()
		local n = 0
		-- (2026-12-23: the model enlarged, the pack in the gate, the Elite in the bowl)
		local px, pz = at.x, at.z - 38 * SCALE
		for _, s in Spawns.byMap.meadows do
			if s.areaId == "meadows_wolfhills" and s.role == "camp" then
				n += 1
				expect(s.kind).toBe("wolf")
				expect(math.abs(s.position.x - px) < 1 and math.abs(s.position.z - pz) < 1).toBe(true)
			end
		end
		expect(n).toBe(1)
	end)

	it("stands on its level, its way to the woodcutter's path dry and gentle", function()
		expect(math.abs(assert(MapTerrain.height("meadows", at.x, at.z)) - 10) < 0.5).toBe(true)
		local last = assert(MapTerrain.height("meadows", at.x, at.z - 118))
		for d = 118, 40, -2 do
			local z = at.z - d
			expect(MapTerrain.walkable("meadows", at.x, z)).toBe(true)
			local h = assert(MapTerrain.height("meadows", at.x, z))
			expect(math.abs(h - last) < 2).toBe(true)
			last = h
		end
	end)
end)
