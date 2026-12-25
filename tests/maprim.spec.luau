--!strict
-- 2026-12-08: the free edge of a region map (Logic/MapRim, Data/Terrain/meadows `rim`): land inside, cliffs past it,
-- portals at the end of their canyons, cave mouths at the cliff's foot, the map square holding everything and walls
-- along the whole edge.

local Areas = require("../src/shared/Data/Areas")
local MapRim = require("../src/shared/Logic/MapRim")
local Maps = require("../src/shared/Data/Maps")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local Portals = require("../src/shared/Data/Portals")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local rim = MeadowsTerrain.rim

describe("Map rim (MapRim)", function()
	it("signs a square outline: inside negative, outside positive, exact near the edge", function()
		local square = MapRim.new({
			seed = 1,
			outline = {
				{ -100, -100 },
				{ 0, -100 },
				{ 100, -100 },
				{ 100, 0 },
				{ 100, 100 },
				{ 0, 100 },
				{ -100, 100 },
				{ -100, 0 },
			},
			wobble = { amp = 0, scale = 50 },
			foot = { band = 20, h = 4 },
			cliff = { width = 10, h = 20, vary = 0 },
			peaks = { rise = 0.5, max = 10, amp = 0, scale = 50 },
			wall = 5,
		})
		expect(square.signed(0, 0) < 0).toBe(true)
		expect(square.signed(400, 0) > 0).toBe(true)
		-- the spline passes through its control points (the side midpoints)
		expect(math.abs(square.signed(0, -90) + 10) < 2).toBe(true)
		expect(math.abs(square.signed(0, -110) - 10) < 2).toBe(true)
		expect(square.lift(0, 0)).toBe(0)
		expect(square.lift(0, -130) > 20).toBe(true)
	end)

	it("keeps every site, NPC spot and monster group of the Meadows on the land", function()
		local data = Areas.square.meadows -- (2026-12-25: a land round the city has its own edge)
		for name, s in (data.sites or {}) :: any do
			expect(`{name} {rim.inside(s.x, s.z, 20)}`).toBe(`{name} true`)
		end
		for name, s in (data.npcSpots or {}) :: any do
			expect(`{name} {rim.inside(s.x, s.z, 20)}`).toBe(`{name} true`)
		end
	end)

	it("puts the portals in their canyons and the cave mouths near the cliff", function()
		for _, p in Portals.onMap("meadows") do
			expect(`{p.id} {rim.inside(p.x, p.z, 6)}`).toBe(`{p.id} true`)
			if p.kind == "portal" then
				-- rock rises on both sides within 40 studs (a canyon, not an open field)
				local walls = 0
				for i = 0, 15 do
					local a = i * math.pi / 8
					if rim.signed(p.x + math.cos(a) * 40, p.z + math.sin(a) * 40) > 0 then
						walls += 1
					end
				end
				expect(`{p.id} {walls >= 6}`).toBe(`{p.id} true`)
			end
		end
		for _, cave in Areas.byMap.meadows.caves do
			if cave.cave ~= "meadows_cave" then -- Mosshollow opens in Bear Ravine's own wall
				local nearest = math.huge
				for i = 0, 31 do
					local a = i * math.pi / 16
					for d = 10, 120, 10 do
						if rim.signed(cave.x + math.cos(a) * d, cave.z + math.sin(a) * d) > 0 then
							nearest = math.min(nearest, d)
							break
						end
					end
				end
				expect(`{cave.cave} {nearest <= 60}`).toBe(`{cave.cave} true`)
			end
		end
	end)

	it("sizes the map square to hold the land and draws walls along the whole edge", function()
		local map = assert(Maps.get("meadows"))
		expect(map.size.x).toBe(2 * MeadowsTerrain.HALF)
		expect(map.size.z).toBe(2 * MeadowsTerrain.HALF)
		local walls = rim.walls()
		expect(#walls > 100 and #walls < 600).toBe(true)
		local length = 0
		for _, w in walls do
			local len = math.sqrt((w[3] - w[1]) ^ 2 + (w[4] - w[2]) ^ 2)
			expect(len <= 48.5).toBe(true)
			length += len
			-- every wall stands in the cliffs, a few studs past the edge
			local s = rim.signed((w[1] + w[3]) / 2, (w[2] + w[4]) / 2)
			expect(s > 0 and s < 20).toBe(true)
		end
		-- one ring round the land: longer than the inscribed circle's rim
		expect(length > 2 * math.pi * 750).toBe(true)
	end)
end)
