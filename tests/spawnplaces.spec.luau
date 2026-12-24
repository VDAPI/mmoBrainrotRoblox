--!strict
-- Where groups come back (Logic/SpawnPlaces, owner 2026-12-23): never the same place twice in a row, crowds at the
-- monsters' camps that move, a gap between groups, the owner's respawn times on every map.

local Test = require("./Test")
local AreaArrival = require("../src/shared/Logic/AreaArrival")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local Combat = require("../src/shared/Data/Combat")
local GroundSpawns = require("../src/shared/Logic/GroundSpawns")
local Maps = require("../src/shared/Data/Maps")
local Rng = require("../src/shared/Logic/Rng")
local SpawnPlaces = require("../src/shared/Logic/SpawnPlaces")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local Temperaments = require("../src/shared/Data/Temperaments")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect
local CROWD = SpawnPlaces.CROWD

describe("Spawn places (owner 2026-12-23)", function()
	it(
		"brings ordinary groups back after 1 minute and Elites after 2, everywhere; the Elite II keeps its times",
		function()
			expect(Combat.respawn.min == 60 and Combat.respawn.max == 60).toBe(true)
			expect(Combat.eliteRespawn.min == 120 and Combat.eliteRespawn.max == 120).toBe(true)
			for mapId, list in Spawns.byMap do
				for _, e in SpawnerPlan.map(mapId, list) do
					if e.variant == "elite2" then
						expect(e.data.respawn.min > 200).toBe(true)
					else
						local want = if e.variant == "elite" then 120 else 60
						expect(`{e.data.id} {e.data.respawn.min} {e.data.respawn.max}`).toBe(
							`{e.data.id} {want} {want}`
						)
					end
				end
			end
		end
	)

	it("moves a group every time and keeps it off the others and off the arrival, on every ground", function()
		for mapId, def in Areas.byMap do
			local size = assert(Maps.get(mapId)).size
			for _, area in def.areas do
				local rng = Rng.new(Rng.seedOf(area.id))
				local taken: { { number } } = {}
				for _ = 1, 8 do
					local x, z = SpawnPlaces.spot(def, area, size, rng, taken, nil, nil)
					table.insert(taken, { assert(x, area.id), assert(z, area.id) })
				end
				local crowd: SpawnPlaces.Crowd? = nil
				for n = 1, 40 do
					crowd = SpawnPlaces.crowd(def, area, size, rng, n * 30, crowd)
					local last = table.remove(taken, 1) :: { number }
					local x, z = SpawnPlaces.spot(def, area, size, rng, taken, crowd, last)
					assert(x and z, `{area.id}: no place`)
					local moved = math.sqrt((x - last[1]) ^ 2 + (z - last[2]) ^ 2)
					if moved < SpawnPlaces.MOVE then
						error(`{area.id}: moved only {moved}`)
					end
					for _, p in taken do
						expect((x - p[1]) ^ 2 + (z - p[2]) ^ 2 >= CROWD.gap ^ 2).toBe(true)
					end
					local a = area.arrive
					if a then
						expect((x - a.x) ^ 2 + (z - a.z) ^ 2 >= AreaArrival.GROUP_CLEARANCE ^ 2).toBe(true)
					end
					table.insert(taken, { x, z })
				end
			end
		end
	end)

	it("gathers a crowd several times denser than the ground, mostly at the camp, and moves it", function()
		local crowded, groups, camps, places = 0, 0, 0, 0
		for mapId, def in Areas.byMap do
			local size = assert(Maps.get(mapId)).size
			for _, area in def.areas do
				local rng = Rng.new(Rng.seedOf(`crowd:{area.id}`))
				for n = 1, 10 do
					local crowd = SpawnPlaces.crowd(def, area, size, rng, n * CROWD.seconds.max, nil)
					assert(crowd, area.id)
					expect(SpawnPlaces.crowd(def, area, size, rng, crowd.untilAt - 1, crowd)).toBe(crowd)
					expect(SpawnPlaces.crowd(def, area, size, rng, crowd.untilAt, crowd) ~= crowd).toBe(true)
					if WorldModels.camp(area.id) then
						camps += if crowd.camp then 1 else 0
						places += 1
					end
					local taken: { { number } } = {}
					for _ = 1, 12 do
						local x, z = SpawnPlaces.spot(def, area, size, rng, taken, crowd, nil)
						if x and z then
							table.insert(taken, { x, z })
						end
					end
					local inside = SpawnPlaces.inCrowd(crowd, taken)
					expect(inside <= CROWD.groups + 4).toBe(true)
					crowded += inside
					groups += #taken
				end
			end
		end
		expect(crowded / groups).toBeBetween(0.2, 0.5)
		expect(camps / places).toBeBetween(0.5, 0.7)
	end)

	it("keeps the groups of a crowd out of each other's shout for help", function()
		for _, t in Temperaments.KINDS do
			expect(((t :: any).help or 0) < CROWD.gap).toBe(true)
		end
	end)

	it("gives the Meadows' ambushes more places along the road than pairs, both sides at the road", function()
		local def = Areas.byMap.meadows
		local spots = GroundSpawns.ambushSpots(def, "meadows_banditroad")
		expect(#spots >= 6).toBe(true)
		for _, s in spots do
			expect(AreaSpawns.nearRoad(def.roads, s.x1, s.z1, 14)).toBe(true)
			expect(AreaSpawns.nearRoad(def.roads, s.x2, s.z2, 14)).toBe(true)
		end
	end)
end)
