--!strict
-- Studio review 2026-10-21 (the Meadows' fishing sign stood in the ravine wall under the waterfall, its buoys on the
-- pool's dry rim): every fishing spot of every map stands on dry, gentle ground at the water's edge with no wall over
-- it, its three buoys float on water the voxels show and the marker keeps clear of the map's builds
-- (Logic/FishingSpots, the rule the generators place them by and the server turns the buoys by).

local fs = require("@lune/fs")

local AshenGen = require("../src/shared/Logic/AshenGen")
local DuskwoodGen = require("../src/shared/Logic/DuskwoodGen")
local FishingSpots = require("../src/shared/Logic/FishingSpots")
local FrostpeakGen = require("../src/shared/Logic/FrostpeakGen")
local MeadowsGen = require("../src/shared/Logic/MeadowsGen")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

type Spot = { x: number, z: number }

local MAPS: { { id: string, T: any, spots: () -> { Spot }, builds: () -> { any }, count: number } } = {
	-- R09: the waterfall's and the southern pond's, the four on the Fisher's Haven's jetty
	{ id = "meadows", T = MeadowsTerrain, spots = MeadowsGen.fishingSpots, builds = MeadowsGen.all, count = 6 },
	{
		id = "duskwood",
		T = RegionTerrain.get("duskwood"),
		spots = DuskwoodGen.fishingSpots,
		builds = DuskwoodGen.all,
		count = 2,
	},
	{ id = "ashen", T = RegionTerrain.get("ashen"), spots = AshenGen.fishingSpots, builds = AshenGen.all, count = 2 },
	{
		id = "frostpeak",
		T = RegionTerrain.get("frostpeak"),
		spots = FrostpeakGen.fishingSpots,
		builds = FrostpeakGen.all,
		count = 2 + 4, -- R10: the four stools by the trappers' camp's ice holes
	},
}

describe("Fishing spots (studio review 2026-10-21)", function()
	it("stand on dry, gentle ground with no wall over them, the buoys on water the voxels show", function()
		for _, map in MAPS do
			local spots = map.spots()
			expect(#spots).toBe(map.count)
			for _, s in spots do
				-- R09: a spot on a model's deck over the water (Data/WorldModels `fishing`): water under it, its own
				-- turn of the buoys, all three on water
				local deck = WorldModels.deckSpotAt(map.id, s.x, s.z)
				local hole = deck and deck.hole
				if hole then
					-- R10: a stool by a model's ice hole (the trappers' camp): the stool and the hole on the frozen
					-- lake's ice, the hole a step ahead, the buoys in it (GatherService)
					expect(map.T.ice(s.x, s.z) ~= nil and map.T.ice(hole.x, hole.z) ~= nil).toBe(true)
					local d = math.sqrt((hole.x - s.x) ^ 2 + (hole.z - s.z) ^ 2)
					expect(d > hole.r and d < 4).toBe(true)
					continue
				elseif deck then
					expect(TerrainLayers.voxelWater(map.T.height, map.T.water, s.x, s.z) ~= nil).toBe(true)
					for _, b in FishingSpots.buoys(s.x, s.z, deck.face) do
						expect(TerrainLayers.voxelWater(map.T.height, map.T.water, b[1], b[2]) ~= nil).toBe(true)
					end
					continue
				end
				if not FishingSpots.ok(map.T, s.x, s.z) then
					error(`{map.id}: the fishing spot at {s.x}, {s.z} breaks the rule`)
				end
				-- the water is right beside the spot: the nearest buoy floats within 6 studs
				local face = FishingSpots.face(map.T.height, map.T.water, s.x, s.z) :: number
				local nearest = math.huge
				for _, b in FishingSpots.buoys(s.x, s.z, face) do
					expect(TerrainLayers.voxelWater(map.T.height, map.T.water, b[1], b[2]) ~= nil).toBe(true)
					nearest = math.min(nearest, math.sqrt((b[1] - s.x) ^ 2 + (b[2] - s.z) ^ 2))
				end
				expect(nearest < 6).toBe(true)
			end
		end
	end)

	it("keep the sign and the buoys clear of the builds (jetties, huts, rocks)", function()
		for _, map in MAPS do
			local builds = map.builds()
			-- R09: without the generator's Builds a model stands for (the haven's jetty replaces the old one)
			local replaced = WorldModels.replacedBuilds(map.id, function()
				return true
			end)
			local kept = {}
			for _, b in builds do
				if not replaced[b.name] then
					table.insert(kept, b)
				end
			end
			for _, s in map.spots() do
				local deck = WorldModels.deckSpotAt(map.id, s.x, s.z)
				if deck then
					if not FishingSpots.clearOf(map.T, kept, s.x, s.z, deck.face) then
						error(`{map.id}: the deck's fishing spot at {s.x}, {s.z} stands in a build`)
					end
					continue
				end
				local face = FishingSpots.face(map.T.height, map.T.water, s.x, s.z) :: number
				if not FishingSpots.clearOf(map.T, builds, s.x, s.z, face) then
					error(`{map.id}: the fishing spot at {s.x}, {s.z} stands in a build`)
				end
			end
		end
	end)

	it("puts the Meadows' waterfall spot on the pool's bank, off the ravine wall", function()
		local spot = MeadowsGen.fishingSpots()[1]
		local pool = MeadowsTerrain.streamLevel(1, 0)
		local h = MeadowsTerrain.height(spot.x, spot.z)
		expect(h > pool and h < pool + 2).toBe(true)
		expect(math.sqrt((spot.x - 742) ^ 2 + (spot.z - 270) ^ 2) < 25).toBe(true)
	end)

	it("turns the buoys by the same rule on the server and floats them on the water", function()
		local src = fs.readFile("src/server/Services/GatherService.luau")
		expect(string.find(src, "FishingSpots.face(", 1, true) ~= nil).toBe(true)
		expect(string.find(src, "FishingSpots.buoys(x, z, face)", 1, true) ~= nil).toBe(true)
		expect(string.find(src, "MapTerrain.water(map.id, b[1], b[2])", 1, true) ~= nil).toBe(true)
		-- a turn keeps the buoys' distances from the spot
		for _, face in FishingSpots.FACES do
			for i, b in FishingSpots.buoys(0, 0, face) do
				local o = FishingSpots.BUOYS[i]
				expect(math.abs(math.sqrt(b[1] ^ 2 + b[2] ^ 2) - math.sqrt(o[1] ^ 2 + o[2] ^ 2)) < 1e-9).toBe(true)
			end
		end
		local b = FishingSpots.buoys(10, 20, 90)[3]
		-- the third buoy (9 across, ~8 out): turned a quarter, out is +X
		expect(math.abs(b[1] - (10 + 8 + 5 * math.sin(6.3))) < 1e-6).toBe(true)
	end)
end)
