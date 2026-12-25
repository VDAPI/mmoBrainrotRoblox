--!strict
-- 2026-12-24 (perf/teren2): what the terrain's writers share between blocks and columns moves nothing. A block written
-- after its neighbours (it takes their columns: the block north of it, the strip west of it, TerrainLayers.voxels) has
-- the same cells as that block written alone, on every map; a row of noise is `fbm` point by point. No pinned numbers:
-- those are in tests/terrainprint.spec.

local LandTerrain = require("../src/shared/Logic/LandTerrain")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local describe, it, expect = Test.describe, Test.it, Test.expect

local BLOCK, N, BOTTOM, LAYERS = 64, 16, -24, 24

-- { map, its voxels, the south-west corners (x, z) of the squares of 2 x 3 blocks to write }
local MAPS: { { any } } = {
	{ "city", TownTerrain.voxels, { { -64, -128 } } },
	{ "meadows", MeadowsTerrain.voxels, { { -128, -64 } } },
	-- (the Duskwood: a pass's canyon, the plateau's scarp, the witches' marsh; Frostpeak: a glacier's edge, the rim)
	{ "duskwood", assert(RegionTerrain.get("duskwood")).voxels, { { 576, -448 }, { 576, -64 }, { -128, 64 } } },
	{ "ashen", assert(RegionTerrain.get("ashen")).voxels, { { -128, -128 } } },
	{ "frostpeak", assert(RegionTerrain.get("frostpeak")).voxels, { { -192, -640 }, { 640, 128 } } },
	{ "foothills", assert(LandTerrain.get("foothills")).voxels, { { -64, -64 } } },
}

-- A block of a terrain of its own: after it nothing is left to share
local function forget()
	TerrainLayers.voxels(function(): (number, any)
		return 0, nil
	end, function(): string
		return "Rock"
	end, function(): number?
		return nil
	end, 0, 0, 1, 1, 0, 1)
end

local function differing(a: any, b: any): number
	local wrong = 0
	for i = 1, N do
		for y = 1, LAYERS do
			for k = 1, N do
				if a.materials[i][y][k] ~= b.materials[i][y][k] or a.occupancy[i][y][k] ~= b.occupancy[i][y][k] then
					wrong += 1
				end
			end
		end
	end
	return wrong
end

describe("What the terrain's blocks share (terrainrows)", function()
	for _, map in MAPS do
		it(`{map[1]}: a block after its neighbours is the block alone`, function()
			local voxels = map[2]
			for _, at in map[3] do
				local written: { { any } } = {}
				forget()
				for i = 0, 1 do
					for k = 0, 2 do
						local x, z = at[1] + i * BLOCK, at[2] + k * BLOCK
						table.insert(written, { x, z, voxels(x, z, N, N, BOTTOM, LAYERS) })
					end
				end
				for _, block in written do
					forget()
					expect(differing(block[3], voxels(block[1], block[2], N, N, BOTTOM, LAYERS))).toBe(0)
				end
			end
		end)
	end

	it("a row of noise is fbm point by point, to the last bit", function()
		local row: { number } = {}
		for n = 1, 60 do
			local scale, octaves = ({ 9, 16, 40, 170 })[n % 4 + 1], n % 3 + 1
			local count = n % 17 + 1
			local x, z = (n * 37) % 900 - 450, (n * 53) % 1100 - 550 + (n % 3) * 0.5
			-- (its own seed: `fbm` has seen none of these cells)
			TerrainLayers.fbmRow(row, x, z, count, scale, 9000 + n % 5, octaves)
			for k = 1, count do
				expect(row[k]).toBe(TerrainLayers.fbm(x, z + 4 * (k - 1), scale, 9000 + n % 5, octaves))
			end
		end
	end)
end)
