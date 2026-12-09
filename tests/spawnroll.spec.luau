--!strict
-- 2026-12-09 (owner: groups always on the same spots, with the same sizes, and too few): every spawn of a group rolls
-- a fresh place in its area (Logic/AreaSpawns.randomSpot) or cave room (randomCaveSpot), a fresh size and members
-- (rollGroup / rollCaveGroup); the server adds AreaSpawns.extraGroups groups to every area and cave.

local AreaProfiles = require("../src/shared/Data/AreaProfiles")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local Maps = require("../src/shared/Data/Maps")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Rng = require("../src/shared/Logic/Rng")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Spawn rolls (2026-12-09)", function()
	it("rolls places inside the area, on walkable ground, off roads and far enough from taken points", function()
		local rng = Rng.new(12345)
		for mapId, def in Areas.byMap do
			local map = Maps.get(mapId)
			if not map then
				continue
			end
			for _, area in def.areas do
				local seen: { [string]: boolean } = {}
				local distinct = 0
				for _ = 1, 12 do
					local x, z = AreaSpawns.randomSpot(def, area, map.size, rng, {}, 0)
					expect(x ~= nil and z ~= nil).toBe(true)
					assert(x and z, "no spot")
					expect(x >= area.rect[1] and x <= area.rect[3] and z >= area.rect[2] and z <= area.rect[4]).toBe(
						true
					)
					expect(MapTerrain.walkable(mapId, x, z, AreaSpawns.CLIFF_CLEARANCE)).toBe(true)
					expect(AreaSpawns.nearRoad(def.roads, x, z, AreaSpawns.ROAD_CLEARANCE)).toBe(false)
					local key = `{math.floor(x / 20)}:{math.floor(z / 20)}`
					if not seen[key] then
						seen[key] = true
						distinct += 1
					end
				end
				expect(distinct >= 6).toBe(true) -- not the same few spots
				local tx, tz = AreaSpawns.randomSpot(def, area, map.size, rng, {}, 0)
				assert(tx and tz, "no spot")
				local x, z = AreaSpawns.randomSpot(def, area, map.size, rng, { { tx, tz } }, 30)
				if x and z then
					expect((x - tx) ^ 2 + (z - tz) ^ 2 >= 900).toBe(true)
				end
			end
		end
	end)

	it("rolls group sizes 1-4 from the profile's weights and members of the area's kinds", function()
		local rng = Rng.new(99)
		for _, def in Areas.byMap do
			for _, area in def.areas do
				local sizes: { [number]: boolean } = {}
				for _ = 1, 60 do
					local kinds = AreaSpawns.rollGroup(area, rng)
					expect(#kinds >= 1 and #kinds <= 4).toBe(true)
					sizes[#kinds] = true
					for _, kind in kinds do
						expect(table.find(area.kinds, kind) ~= nil).toBe(true)
					end
				end
				local profile = AreaProfiles.get(area.profile)
				local weights = if profile then profile.sizeWeights else AreaSpawns.GROUP_SIZE_WEIGHTS
				local n = 0
				for size in sizes do
					expect((weights[size] or 0) > 0).toBe(true)
					n += 1
				end
				expect(n >= 2).toBe(true)
			end
		end
	end)

	it("rolls cave places on the floor of a fighting room", function()
		local rng = Rng.new(7)
		for _, cave in Areas.caves.list do
			for _ = 1, 10 do
				local x, z = AreaSpawns.randomCaveSpot(cave, rng, {}, 0)
				expect(x ~= nil).toBe(true)
				assert(x and z, "no spot")
				expect(MapTerrain.height(cave.id, x, z) ~= nil).toBe(true)
			end
			for _ = 1, 10 do
				for _, kind in AreaSpawns.rollCaveGroup(cave.normal, rng) do
					expect(table.find(cave.normal, kind) ~= nil).toBe(true)
				end
			end
		end
	end)

	it("adds extra groups (rounded up)", function()
		expect(AreaSpawns.extraGroups(0)).toBe(0)
		expect(AreaSpawns.extraGroups(5)).toBe(math.ceil(5 * AreaSpawns.EXTRA_GROUPS))
		expect(AreaSpawns.extraGroups(8) >= 4).toBe(true)
	end)
end)
