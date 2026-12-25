--!strict
-- The Frost Wyrms' Lair (Data/WorldModels wyrm_lair and wyrm_lair_bones: one art in two files at one origin;
-- 2026-12-24, the camp itself: tests/worldmodels.spec R08, its elite: tests/biggerplaces.spec).

local Areas = require("../src/shared/Data/Areas")
local DrawnGround = require("./DrawnGround")
local ModelFloor = require("./ModelFloor")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldBoss = require("../src/shared/Data/WorldBoss")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")
local WorldModelsData = require("../src/shared/Data/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("World models: the Frost Wyrms' Lair", function()
	-- both files as they stand: one collision in one frame, on the terrain's own bowl
	local lair, bones = ModelFloor.entry("wyrm_lair"), ModelFloor.entry("wyrm_lair_bones")
	local offset = assert(WorldLayout.offset("frostpeak"), "frostpeak")
	local collide = table.clone(WorldModelsData.geo.world_wyrm_lair_01.collide)
	for _, c in WorldModelsData.geo.world_wyrm_lair_bones_01.collide do
		table.insert(collide, c)
	end
	local _, ground = DrawnGround.of(lair, offset.x, offset.z)

	-- where a body `r` wide coming from `feet` stands at (x, y); nil and what is in its way
	local function stand(x: number, y: number, feet: number, r: number): (number?, string?)
		local floor = ground(x, y)
		for _, c in collide do
			local lo, hi = ModelFloor.span(c, x, y, 0.05)
			if lo and hi <= feet + ModelFloor.STEP then
				floor = math.max(floor, hi)
			end
		end
		for _, c in collide do
			local lo, hi = ModelFloor.span(c, x, y, r)
			if lo and hi > floor + ModelFloor.STEP and lo < floor + 12 then
				return nil, string.format("%s %.1f..%.1f at (%.1f, %.1f)", c.kind, lo, hi, x, y)
			end
		end
		if floor > feet + ModelFloor.STEP or floor < feet - 3 then
			return nil, string.format("from %.1f to %.1f at (%.1f, %.1f)", feet, floor, x, y)
		end
		return floor, nil
	end
	local function walk(points: { { number } }, r: number): string?
		local feet = ground(points[1][1], points[1][2])
		for i = 1, #points - 1 do
			local a, b = points[i], points[i + 1]
			local n = math.ceil(math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2))
			for k = 0, n do
				local to, stop = stand(a[1] + (b[1] - a[1]) * k / n, a[2] + (b[2] - a[2]) * k / n, feet, r)
				if not to then
					return stop
				end
				feet = to
			end
		end
		return nil
	end

	it("stand its two files on one point and one level", function()
		expect(bones.place.x == lair.place.x and bones.place.z == lair.place.z).toBe(true)
		expect(bones.place.rot).toBe(lair.place.rot)
		expect(lair.placement.ground.y ~= nil and bones.placement.ground.y == lair.placement.ground.y).toBe(true)
	end)

	it("lead in under the ribs to the plaza and the brood's hollow, sixteen studs wide and more", function()
		expect(walk({ { -40, -112 }, { -36, -60 }, { -12, 7 }, { 7, 73 } }, 8)).toBeNil()
	end)

	it("lead out north to the Rite Circle and south-east through the cleft, twenty studs wide", function()
		expect(walk({ { -12, 0 }, { -40, -16 }, { -72, -20 } }, 10)).toBeNil()
		expect(walk({ { 7, 66 }, { 40, 73 }, { 62, 75 }, { 82, 82 }, { 106, 84 } }, 10)).toBeNil()
	end)

	it("lead up the terrace's steps and round the obelisk to its anchor", function()
		expect(walk({ { 20, 10 }, { 44, 10 }, { 62, 8 }, { 60, 2 } }, 1.5)).toBeNil()
	end)

	it("let a player into the brood mother's cave", function()
		expect(walk({ { 7, 80 }, { 7, 114 } }, 3)).toBeNil()
	end)

	it("hold the wyrms on the plaza and the dragonspawn before their steps", function()
		local camp = assert(WorldModels.camp("frostpeak_wyrmspire"), "the camp")
		local upper = assert(camp.upper, "the second group's place")
		expect(upper.kind).toBe("dragonspawn")
		local at: { [string]: number } = {}
		for _, e in SpawnerPlan.map("frostpeak", Spawns.byMap.frostpeak) do
			local data: any = e.data
			if e.area and e.area.id == "frostpeak_wyrmspire" and data.post and not data.variant then
				error("a group with no variant")
			end
			if e.area and e.area.id == "frostpeak_wyrmspire" and data.post and data.variant == "normal" then
				local x, z = e.origin.x - offset.x, e.origin.z - offset.z
				at[data.kind] = (at[data.kind] or 0) + 1
				local place = if data.kind == "dragonspawn" then { upper.x, upper.z, upper.r } else camp.plazas[1]
				expect(x == place[1] and z == place[2] and data.radius <= place[3]).toBe(true)
				expect(math.abs(e.origin.y - (lair.placement.ground.y :: number) + 3.6) < 0.1).toBe(true)
			end
		end
		expect(at).toEqual({ frostWyrm = 1, dragonspawn = 1 })
		-- the two circles free of the model
		for _, q in { { -12, 7, 28 }, { 25.5, 3, 9 } } do
			for dx = -q[3], q[3], 2 do
				for dy = -q[3], q[3], 2 do
					if dx * dx + dy * dy <= q[3] * q[3] then
						local x, y = q[1] + dx, q[2] + dy
						local _, stop = stand(x, y, ground(x, y), 0.9)
						expect(stop).toBeNil()
					end
				end
			end
		end
	end)

	it("end the Bone Trail under the ribs and keep off the world boss's ground", function()
		local road = Areas.byMap.frostpeak.roads[lair.placement.throughRoad].points
		local bx, by = WorldModels.toLocal(lair.place, road[#road - 1] + offset.x, road[#road] + offset.z)
		expect(math.abs(bx + 34) < 17 and by > -60 and by < -28).toBe(true)
		for _, spot in WorldBoss.spots :: any do
			if (spot.map or WorldBoss.map) == "frostpeak" then
				local d = math.sqrt((spot.x - 650) ^ 2 + (spot.z + 484) ^ 2)
				expect(d > (spot.r or 0) + 174 + 100).toBe(true)
			end
		end
	end)
end)
