--!strict
-- Prepared 2026-12-23 (not rated by the owner yet): the Wolves' Lair of the Meadows (Data/WorldModels wolf_den) on the
-- southern knoll of the Wolf Hills. The common rules of a camp are checked by tests/worldmodels.spec.

local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local ModelFloor = require("./ModelFloor")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldGen = require("../src/shared/Logic/WorldGen")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("the Wolves' Lair (world_wolf_den_01, prepared)", function()
	local entry = ModelFloor.entry("wolf_den")
	local geo, at = entry.geo, entry.placement.at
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
		top, why =
			ModelFloor.walk(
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

	it("is the only lair here: no den, trail or howling tree of the generator inside it, one den elsewhere", function()
		local gen = assert(WorldGen.get("meadows"), "the Meadows' generator")
		local dens, trails = 0, 0
		for _, b in gen.all() do
			local d = math.sqrt((b.at.x - at.x) ^ 2 + (b.at.z - at.z) ^ 2)
			if string.find(b.name, "howlTree", 1, true) then
				error("a second howling tree")
			end
			if string.find(b.name, "WolfDen_", 1, true) and b.name ~= "WolfDen_3" then
				dens += 1
				expect(d > 90).toBe(true)
			end
			if string.find(b.name, "WolfTrail_", 1, true) then
				trails += 1
				for _, piece in b.bp.pieces do
					local x, z = b.at.x + piece.p[1] - at.x, b.at.z + piece.p[3] - at.z
					expect(x * x + z * z > (62 * SCALE) ^ 2).toBe(true)
				end
			end
		end
		expect(dens).toBe(3)
		expect(trails).toBe(3)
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

	it("stands on the cut knoll, its way to the merchant road dry and gentle", function()
		expect(math.abs(MeadowsTerrain.height(at.x, at.z) - 14) < 0.5).toBe(true)
		local last = MeadowsTerrain.height(at.x, 128)
		for z = 128, 30, -2 do
			expect(MeadowsTerrain.walkable(at.x, z)).toBe(true)
			local h = MeadowsTerrain.height(at.x, z)
			expect(math.abs(h - last) < 2).toBe(true)
			last = h
		end
	end)
end)
