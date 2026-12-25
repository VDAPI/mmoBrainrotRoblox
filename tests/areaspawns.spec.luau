--!strict
-- S134h: the two Elite IIs of every cave (Logic/AreaSpawns.cave): A ({id}_elite2) in the deepest fighting room, B
-- ({id}_elite2b) in the fighting room farthest from it, fixed kinds (no `choices`), at least ELITE2_SEPARATION apart,
-- both in the spawn area of a room (0.65 r), never in the entrance or the boss antechamber, each with the cave's Elite II
-- respawn (S134e); three normal groups in the big rooms.

local Areas = require("../src/shared/Data/Areas")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Cave spawners: two Elite IIs (S134h)", function()
	it("gives every cave two Elite II spawners of its two kinds, apart, in the cores of fighting rooms", function()
		for _, cave in Areas.caves.list do
			local rooms = AreaSpawns.caveRooms(cave)
			local last = if cave.boss then #rooms - 1 else #rooms
			local found: { [string]: any } = {}
			local n = 0
			for _, s in AreaSpawns.cave(cave) do
				if s.variant == "elite2" then
					n += 1
					found[s.id] = s
					expect(s.choices).toBeNil()
					expect(s.count).toBe(1)
					expect(s.respawn).toEqual(AreaSpawns.elite2Respawn(cave.levels[2]))
					-- in the spawn area of a fighting room (not the entrance, not the antechamber)
					local inRoom = false
					for i = 2, last do
						local r = rooms[i]
						local d = math.sqrt((s.position.x - r.x) ^ 2 + (s.position.z - r.z) ^ 2)
						if d <= r.r * 0.65 + 1 then
							inRoom = true
						end
					end
					expect(`{s.id} {inRoom}`).toBe(`{s.id} true`)
					for _, i in { 1, if cave.boss then #rooms else 0 } do
						local r = rooms[i]
						if r then
							local d = math.sqrt((s.position.x - r.x) ^ 2 + (s.position.z - r.z) ^ 2)
							expect(`{s.id} room {i} {d > r.r}`).toBe(`{s.id} room {i} true`)
						end
					end
				end
			end
			expect(n).toBe(2)
			local a, b = found[`{cave.id}_elite2`], found[`{cave.id}_elite2b`]
			expect(a ~= nil and b ~= nil).toBe(true)
			expect(a.monster).toBe(cave.elite2[1])
			expect(b.monster).toBe(cave.elite2[2])
			local d = math.sqrt((a.position.x - b.position.x) ^ 2 + (a.position.z - b.position.z) ^ 2)
			expect(`{cave.id} {d >= AreaSpawns.ELITE2_SEPARATION}`).toBe(`{cave.id} true`)
		end
	end)

	it("puts three normal groups in the big rooms and keeps the respawn of S134e", function()
		expect(AreaSpawns.THREE_GROUPS_RADIUS).toBe(70)
		local big = 0
		for _, cave in Areas.caves.list do
			local rooms = AreaSpawns.caveRooms(cave)
			local last = if cave.boss then #rooms - 1 else #rooms
			local expected = 0
			for i = 2, last do
				local r = rooms[i]
				expected += if r.r >= AreaSpawns.THREE_GROUPS_RADIUS then 3 elseif r.r >= 45 then 2 else 1
				big += if r.r >= AreaSpawns.THREE_GROUPS_RADIUS then 1 else 0
			end
			expected += cave.extraGroups or 0 -- audit 2026-12-15 P5: the density of every cave evened out
			local normal = 0
			for _, s in AreaSpawns.cave(cave) do
				normal += if s.variant == "normal" then 1 else 0
			end
			expect(`{cave.id} {normal}`).toBe(`{cave.id} {expected}`)
		end
		expect(big > 0).toBe(true)
		-- S134e: 300 s + 3 s a level, +-15 %
		local mid = AreaSpawns.elite2Respawn(66)
		expect(math.abs((mid.min + mid.max) / 2 - (300 + 3 * 66)) <= 1).toBe(true)
	end)
end)

-- A group rolls fresh members on every spawn (MonsterService.spawnGroup); its levels follow those members. The Wyrm
-- Spire's generated groups are all dragonspawn (94-95): a group rolled as frost wyrms must still reach 100.
describe("Area groups: levels of rolled members", function()
	it("levelRange narrows the area range to the members, or keeps it when they miss it", function()
		local area = Areas.areaById("frostpeak_wyrmspire")
		assert(area, "frostpeak_wyrmspire")
		expect(AreaSpawns.levelRange(area.lv, { "dragonspawn" })).toEqual({ min = 94, max = 95 })
		expect(AreaSpawns.levelRange(area.lv, { "frostWyrm" })).toEqual({ min = 95, max = 100 })
		expect(AreaSpawns.levelRange(area.lv, { "frostWyrm", "dragonspawn" })).toEqual({ min = 94, max = 100 })
		expect(AreaSpawns.levelRange({ 1, 3 }, { "frostWyrm" })).toEqual({ min = 1, max = 3 })
	end)
end)

-- 2026-12-11 (owner): live groups roll their members by the generated mix (AreaSpawns.liveWeights over kindShares,
-- what ContractGen and Logic/Prey size kill counts on); no kind of an area drops below half an even share.
describe("Area groups: live members follow the generated mix", function()
	local Rng = require("../src/shared/Logic/Rng")
	local Spawns = require("../src/shared/Data/Spawns")
	it("liveWeights raises missing kinds to the floor and sums to 1", function()
		local w = AreaSpawns.liveWeights({ "a", "b" }, { b = 1 })
		assert(w, "weights")
		expect(math.abs(w.a - 0.25 / 1.25) < 1e-9).toBe(true)
		expect(math.abs(w.a + w.b - 1) < 1e-9).toBe(true)
		expect(AreaSpawns.liveWeights({ "a" }, { a = 1 })).toBeNil()
		expect(AreaSpawns.liveWeights({ "a", "b" }, {})).toBeNil()
	end)
	it("long-run member shares of every area match its live weights, every kind keeps spawning", function()
		for mapId, def in Areas.byMap do
			for _, area in def.areas do
				local shares = AreaSpawns.kindShares(Spawns.byMap[mapId] or {}, area.id)
				local weights = AreaSpawns.liveWeights(area.kinds, shares)
				if weights then
					local rng = Rng.new(Rng.seedOf(area.id))
					local counts: { [string]: number } = {}
					local total = 0
					for _ = 1, 4000 do
						for _, kind in AreaSpawns.rollGroup(area, rng, weights) do
							counts[kind] = (counts[kind] or 0) + 1
							total += 1
						end
					end
					for _, kind in area.kinds do
						local got = (counts[kind] or 0) / total
						expect(got >= 0.5 / #area.kinds * 0.8).toBe(true)
						if math.abs(got - weights[kind]) > 0.03 then
							error(`{area.id} {kind}: {got} vs {weights[kind]}`)
						end
					end
				end
			end
		end
	end)
	it(
		"a ground with its own mix lives by it whatever its generated groups are (the Wyrm Spire: all dragonspawn)",
		function()
			local area = Areas.areaById("frostpeak_wyrmspire")
			assert(area, "frostpeak_wyrmspire")
			local w = AreaSpawns.liveWeights(area.kinds, AreaSpawns.kindShares(Spawns.byMap.frostpeak, area.id))
			assert(w, "weights")
			expect(w.frostWyrm > w.dragonspawn).toBe(true)
		end
	)
	it("every mix names the ground's own kinds, all of them, and sums to 1", function()
		for _, def in Areas.byMap do
			for _, area in def.areas do
				if area.mix then
					local sum, n = 0, 0
					for kind, share in area.mix do
						expect({ area.id, kind, table.find(area.kinds, kind) ~= nil }).toEqual({ area.id, kind, true })
						sum += share
						n += 1
					end
					expect({ area.id, n, math.abs(sum - 1) < 1e-9 }).toEqual({ area.id, #area.kinds, true })
				end
			end
		end
	end)
end)

return nil
