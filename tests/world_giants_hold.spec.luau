--!strict
-- The Frost Giants' Hold (Data/WorldModels giants_hold and giants_hold_keep: one art in two files at one origin;
-- 2026-12-23, the camp itself: tests/worldmodels.spec R08, its elite: tests/biggerplaces.spec).

local Areas = require("../src/shared/Data/Areas")
local ModelFloor = require("./ModelFloor")
local ModelWalk = require("./ModelWalk")
local Quests = require("../src/shared/Data/Quests")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local Terrain = require("../src/shared/Data/Terrain")
local Test = require("./Test")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")
local WorldModelsData = require("../src/shared/Data/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("World models: the Frost Giants' Hold", function()
	-- both files as they stand: one collision in one frame
	local hold, keep = ModelFloor.entry("giants_hold"), ModelFloor.entry("giants_hold_keep")
	local geo = table.clone(WorldModelsData.geo.world_giants_hold_01)
	geo.collide = table.clone(geo.collide)
	for _, c in WorldModelsData.geo.world_giants_hold_keep_01.collide do
		table.insert(geo.collide, c)
	end

	local function walk(points: { { number } }): string?
		local _, stop = ModelWalk.walk(geo, points)
		return stop
	end

	it("stand its two files on one point and one level", function()
		expect(keep.place.x == hold.place.x and keep.place.z == hold.place.z).toBe(true)
		expect(keep.place.rot).toBe(hold.place.rot)
		expect(hold.placement.ground.y ~= nil and keep.placement.ground.y == hold.placement.ground.y).toBe(true)
	end)

	it("lead from the road between the half open doors over the plaza, ten studs wide", function()
		for _, x in { -3, 2, 7 } do
			expect(walk({ { x, -180, 0 }, { x, -136, 0 }, { x, -66, 0 }, { x, -32, 0 } })).toBeNil()
		end
	end)

	it("lead up the players' ramp to the upper court, into the throne hall and to the throne's side", function()
		for _, x in { 38, 42.5, 47 } do
			expect(walk({ { 0, -66, 0 }, { x, -60, 0 }, { x, -27, 12 }, { x, 4, 24 } })).toBeNil()
		end
		expect(walk({
			{ 42, 4, 24 },
			{ 0, 24, 24 },
			{ 0, 50, 24 },
			{ 0, 67, 24 },
			{ 20, 76, 24 },
			{ 22, 100, 24 },
			{ 20, 122, 24 },
			{ -20, 124, 24 },
		})).toBeNil()
		expect(walk({ { 0, 24, 24 }, { -20, 16 }, { -48, 16, 25 }, { -78, 28, 24 }, { -86, 72, 24 } })).toBeNil()
		expect(walk({ { 40, 10, 24 }, { 40, 27, 24 }, { 74, 27, 24 }, { 95, 40, 24 }, { 88, 108, 24 } })).toBeNil()
	end)

	it("lead up both ramps to the wall walks and round the towers' galleries to the gate towers", function()
		-- (each side's way at 48: past the side tower, along the side wall, past the corner tower, along the front)
		expect(walk({
			{ -88, 60, 24 },
			{ -109, 64, 24 },
			{ -109, 33 },
			{ -109, 5, 48 },
			{ -105.5, -12, 48 },
			{ -111.8, -27.2, 48 },
			{ -120, -34, 48 },
			{ -118, -50, 48 },
			{ -115, -78.6, 48 },
			{ -101.8, -84.8, 48 },
			{ -95.5, -98, 48 },
			{ -88, -104, 48 },
			{ -65, -111, 48 },
		})).toBeNil()
		expect(walk({
			{ 90, 66, 24 },
			{ 106, 64, 24 },
			{ 106, 33 },
			{ 106, 5, 48 },
			{ 102.5, -14, 48 },
			{ 108.8, -29.2, 48 },
			{ 118, -36, 48 },
			{ 117, -50, 48 },
			{ 115, -80.6, 48 },
			{ 101.8, -86.8, 48 },
			{ 95.5, -100, 48 },
			{ 88, -106, 48 },
			{ 65, -111, 48 },
		})).toBeNil()
	end)

	it("keep the forge, the pen and the way under the table open", function()
		expect(walk({ { 20, -66, 0 }, { 58, -62, 0 }, { 60, -36, 0 }, { 73, -25, 0 } })).toBeNil()
		expect(walk({ { -30, -60, 0 }, { -58, -53, 0 }, { -78, -52, 0 } })).toBeNil()
		expect(walk({ { 74, 5, 24 }, { 74, 52, 24 } })).toBeNil()
	end)

	it("hold the giants on two floors: a group on the plaza, one in the upper court", function()
		local offset = assert(WorldLayout.offset("frostpeak"), "frostpeak")
		local camp = assert(WorldModels.camp("frostpeak_pass"), "the camp")
		local upper = assert(camp.upper, "its upper floor")
		expect(upper.y).toBe(57)
		local found = 0
		for _, e in SpawnerPlan.map("frostpeak", Spawns.byMap.frostpeak) do
			local x, z = e.origin.x - offset.x, e.origin.z - offset.z
			if e.area and e.area.id == "frostpeak_pass" and x == upper.x and z == upper.z then
				found += 1
				expect(e.data.post).toBe(true)
				expect(e.data.kind).toBe("frostGiant")
				expect(e.origin.y - e.offset.y).toBe(upper.y)
				expect(e.data.radius <= upper.r).toBe(true)
			end
		end
		expect(found).toBe(1)
		-- the floor there, free for a giant everywhere in the circle
		local q = hold.placement.camp.upper
		for dx = -q[3], q[3], 2 do
			for dy = -q[3], q[3], 2 do
				if dx * dx + dy * dy <= q[3] * q[3] then
					local feet = ModelFloor.step(geo, q[1] + dx, q[2] + dy, q[4])
					expect(feet).toBe(q[4])
				end
			end
		end
	end)

	it("hold the skald's Hall of Thrones at the foot of the giants' stair, on the way in from the pass road", function()
		local data = Areas.byMap.frostpeak
		local thrones = assert(data.sites, "sites").thrones
		local goal = assert(Quests.Side.get("side_fp_thrones"), "side_fp_thrones").objectives[1] :: any
		expect(goal.x == thrones.x and goal.z == thrones.z).toBe(true)
		expect(walk({ { 2, -176, 0 }, { 2, -60, 0 }, { 262 - thrones.x, thrones.z - 150, 0 } })).toBeNil()
		local spur = false
		for _, road in data.roads do
			spur = spur or (road.points[1] == 260 and road.points[2] == -40 and road.points[4] == 6)
		end
		expect(spur).toBe(true)
	end)

	it("leave the respawn by the temple free: 25 studs and more from the walls", function()
		local offset = assert(WorldLayout.offset("frostpeak"), "frostpeak")
		local near = math.huge
		for _, r in (Terrain.byMap :: any).frostpeak.respawns do
			for _, entry in { hold, keep } do
				for _, piece in WorldModels.footprint(entry.geo, entry.place) do
					for _, pt in piece.pts do
						near = math.min(near, math.sqrt((pt[1] - offset.x - r.x) ^ 2 + (pt[2] - offset.z - r.z) ^ 2))
					end
				end
			end
		end
		expect(near > 25).toBe(true)
	end)
end)
