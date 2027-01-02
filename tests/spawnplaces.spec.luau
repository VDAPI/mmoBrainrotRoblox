--!strict
-- Where groups come back (Logic/SpawnPlaces, owner 2026-12-23): never the same place twice in a row, crowds at the
-- monsters' camps that move, a gap between groups, the owner's respawn times on every map.

local Test = require("./Test")
local AreaArrival = require("../src/shared/Logic/AreaArrival")
local AreaProfiles = require("../src/shared/Data/AreaProfiles")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local Combat = require("../src/shared/Data/Combat")
local GroundSpawns = require("../src/shared/Logic/GroundSpawns")
local Maps = require("../src/shared/Data/Maps")
local AshenPatrol = require("../src/shared/Logic/AshenPatrol")
local GroupSpots = require("../src/shared/Logic/GroupSpots")
local PackMove = require("../src/shared/Logic/PackMove")
local PullModel = require("../tools/PullModel")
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
					elseif e.data.court then
						-- a party's ground: whole courtyards fall before the Elite is called (Data/AreaProfiles PARTY)
						expect(e.data.respawn).toEqual(
							if e.variant == "elite" then { min = 0, max = 0 } else AreaProfiles.PARTY.respawn
						)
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

	-- 2027-01-02: rolled over the whole ground, a woken group left the player's reach and the field round him emptied
	it("finds a woken group a place within the player's reach", function()
		local def = Areas.byMap.duskwood
		local size = assert(Maps.get("duskwood")).size
		local area = assert(Areas.areaById("duskwood_werethicket"))
		local rng = Rng.new(7)
		local taken: { { number } } = {}
		for _ = 1, 9 do
			local x, z = SpawnPlaces.nearby(def, area, size, rng, taken, { -908, 126 }, -908, 126, 260)
			assert(x and z, "no place near the player")
			expect((x + 908) ^ 2 + (z - 126) ^ 2 < 260 ^ 2).toBe(true)
			expect((x + 908) ^ 2 + (z - 126) ^ 2 >= SpawnPlaces.MOVE ^ 2).toBe(true)
			table.insert(taken, { x, z })
		end
		local x = SpawnPlaces.nearby(def, area, size, rng, {}, nil, 90000, 90000, 260)
		expect(x).toBe(nil)
	end)

	it("moves a group every time and keeps it off the others and off the arrival, on every ground", function()
		for mapId, def in Areas.byMap do
			local size = assert(Maps.get(mapId)).size
			for _, area in def.areas do
				local rng = Rng.new(Rng.seedOf(area.id))
				local taken: { { number } } = {}
				for _ = 1, 8 do
					local x, z = SpawnPlaces.spot(def, area, size, rng, taken, nil, nil)
					table.insert(taken, { (assert(x, area.id)), (assert(z, area.id)) })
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
		-- (2026-12-25: the trakt of the ground's own land)
		local roads = Areas.groundOf(def, assert(Areas.areaById("meadows_banditroad"))).roads
		for _, s in spots do
			expect(AreaSpawns.nearRoad(roads, s.x1, s.z1, 14)).toBe(true)
			expect(AreaSpawns.nearRoad(roads, s.x2, s.z2, 14)).toBe(true)
		end
	end)
end)

-- Owner 2026-12-24 (Studio): one hit at the wolves' camp brought six wolves on a level 3-5 player.
describe("Packs of a hunting ground (one hit, one pack)", function()
	it("brings at most 3 monsters up to level 20 and 4 above, wherever the standing groups come back", function()
		for mapId, def in Areas.byMap do
			local rows = PullModel.run(mapId, 4)
			for _, area in (def :: any).areas do
				local row = rows[area.id]
				local limit = if area.lv[2] <= 20 then 3 else 4
				expect(SpawnerPlan.limit(area)).toBe(limit)
				expect(`{area.id} no place {row.failed}`).toBe(`{area.id} no place 0`)
				if row.most > limit then
					error(`{area.id}: a hit brings {row.most} ({row.who})`)
				end
			end
		end
	end)

	it("keeps every group itself within the limit, but for the Frost Peaks' walking packs (level 70 and up)", function()
		for mapId in Areas.byMap do
			for _, e in PullModel.plan(mapId) do
				if not e.area and not e.data.herd then
					continue -- hideouts, passes, tunnels: designed encounters off the grounds
				end
				if string.sub(e.data.id, 1, 5) == "wild_" then
					expect(e.maxSize <= 3).toBe(true) -- (2026-12-25: the wilds' herds, up to level 20)
				elseif e.data.herd then
					expect(mapId).toBe("frostpeak")
					expect(e.data.level.min >= 70 and e.maxSize <= 8).toBe(true)
				elseif e.maxSize > SpawnerPlan.limit(e.area) then
					error(`{e.data.id}: {e.maxSize}`)
				end
			end
		end
	end)

	it("leaves a ground as many monsters as before, or a few less, never more", function()
		local function mean(list: { { [number]: number } }): number
			local sum = 0
			for _, sizes in list do
				sum += GroundSpawns.meanSize(sizes)
			end
			return sum
		end
		for _, limit in { 3, 4 } do
			for _, first in { 0, 1, 2, 3 } do
				for low = 1, 7 do
					for high = low, 8 do
						local sizes = { [low] = 1, [high] = 1 }
						local parts = SpawnerPlan.divide(sizes, limit, if first > 0 then first else nil)
						local before, after = GroundSpawns.meanSize(sizes), mean(parts)
						expect(after <= before + 1e-6).toBe(true)
						expect(after > before - 1.01).toBe(true)
						for _, part in parts do
							for n, w in part do
								expect(w == 0 or (n >= 1 and n <= limit)).toBe(true)
							end
						end
					end
				end
			end
		end
		-- and on the live grounds: every group's packs together, by its id
		for _, area in Areas.byMap.meadows.areas do
			local ground = assert(GroundSpawns.rules("meadows")).grounds[area.id]
			local members, groups = 0, 0
			for _, e in PullModel.plan("meadows") do
				if e.area == area and e.variant == "normal" then
					members += GroundSpawns.meanSize(assert(SpawnerPlan.sizesOf(e)))
					groups += 1
				end
			end
			expect(groups > ground.groups).toBe(true)
			expect(members <= ground.groups * 6.6 and members >= ground.groups * 4).toBe(true)
		end
	end)

	it("keeps a camp's other packs beside its seat", function()
		local n = 0
		local seats: { [string]: { x: number, z: number } } = {}
		for _, e in PullModel.plan("meadows") do
			seats[e.data.id] = { x = e.data.position.x, z = e.data.position.z }
		end
		for _, e in PullModel.plan("meadows") do
			local near = e.data.near
			if near then
				n += 1
				expect(e.data.kind ~= nil and e.data.post == nil).toBe(true)
				-- a camp's model names its door; a camp of the ground alone (the Old Willows, the Wolf's Lookout) has its seat
				local camp = WorldModels.camp(e.area.id)
				if camp then
					expect(near).toEqual({ camp.door[1], camp.door[2] })
				else
					expect(e.area.id == "meadows_wetmeads" or e.area.id == "meadows_sheepdowns").toBe(true)
					local seat = assert(seats[(string.gsub(e.data.id, "_s%d+$", ""))], e.data.id)
					expect(near).toEqual({ seat.x, seat.z })
				end
			end
		end
		expect(n >= 9).toBe(true)
	end)
end)

describe("Members of a group (Logic/GroupSpots)", function()
	it("measures a wolf at 6-7 studs, an Elite larger, a mammoth as the largest", function()
		expect(GroupSpots.body("wolf")).toBeBetween(6, 7)
		expect(GroupSpots.body("wolf", "elite") > GroupSpots.body("wolf") * 1.2).toBe(true)
		expect(GroupSpots.body("iceMammoth") > GroupSpots.body("yeti")).toBe(true)
	end)

	-- the least room between two members' bodies when both stroll towards each other
	local function gapOf(places: { any }): number
		local least = math.huge
		for i, a in places do
			for k = i + 1, #places do
				local b = places[k]
				local d = math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2)
				least = math.min(least, d - (a.body + b.body) / 2 - a.stroll - b.stroll)
			end
		end
		return least
	end

	it(
		"stands no two members closer than their bodies, on every ground, with the Elite and on cramped ground",
		function()
			for mapId in Areas.byMap do
				local rng = Rng.new(Rng.seedOf(`spots:{mapId}`))
				for _, e in PullModel.plan(mapId) do
					local kinds: { string } = {}
					local from = if e.data.herd
						then e.data.herd.kinds
						elseif e.data.kind then { e.data.kind }
						elseif e.area then e.area.kinds
						else e.kinds
					local leader = if e.leader then from[1] else nil
					for _ = 1, e.maxSize - (if leader then 1 else 0) do
						table.insert(kinds, rng:pick(from))
					end
					local variant = e.variant
					local largest = GroupSpots.largest(kinds, variant, leader)
					local all = table.clone(kinds)
					if leader then
						table.insert(all, 1, leader)
					end
					local turn = rng:float(0, 6.28)
					for _, wall in { math.huge, largest * 0.8 } do -- open ground; a wall beside the middle
						local places: { any } = {}
						for i, kind in all do
							local body = GroupSpots.body(kind, if leader and i == 1 then "elite" else variant)
							local at, stroll = GroupSpots.pick(0, 0, #all, largest, body, turn, places, function(x, z)
								return if x < wall then { x, z } else nil
							end)
							local p = assert(at, `{e.data.id}: no place for member {i} of {#all}`)
							table.insert(places, { x = p[1], z = p[2], body = body, stroll = stroll })
						end
						if gapOf(places) < -1e-6 then
							error(`{e.data.id}: bodies {-gapOf(places)} studs into each other`)
						end
					end
				end
			end
		end
	)

	it("keeps a walking pack's members a body apart in every formation", function()
		local function least(n: number, at: (i: number) -> (number, number)): number
			local best = math.huge
			for i = 1, n do
				for k = i + 1, n do
					local ax, az = at(i)
					local bx, bz = at(k)
					best = math.min(best, math.sqrt((ax - bx) ^ 2 + (az - bz) ^ 2))
				end
			end
			return best
		end
		local s = GroupSpots.spacing(GroupSpots.body("wolf"))
		for n = 2, 8 do
			expect(least(n, function(i)
				return GroundSpawns.slot(i, 0.6, 0.8, s / GroundSpawns.SLOT_NEAR)
			end) >= s - 1e-6).toBe(true)
			expect(least(n, function(i)
				return PackMove.formation(i, n, s)
			end) >= s - 1e-6).toBe(true)
			expect(least(n, function(i)
				return AshenPatrol.slot(i, s)
			end) >= s - 1e-6).toBe(true)
			expect(least(n, function(i)
				return GroupSpots.gridAt(i, s)
			end) >= s - 1e-6).toBe(true)
		end
	end)

	it("lets a walking pack rest only where its whole formation has room", function()
		local function west(x: number, _z: number): boolean
			return x < 10
		end
		expect(PackMove.roomy(0, 0, 1, 12, west)).toBe(true)
		expect(PackMove.roomy(0, 0, 4, 12, west)).toBe(false)
		expect(PackMove.roomy(-20, 0, 4, 12, west)).toBe(true)
	end)
end)
