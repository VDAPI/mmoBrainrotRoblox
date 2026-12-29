--!strict
-- Owner 2026-12-29 ("the first quest led me to rabbits where there are none"): where a hunting step leads
-- (Logic/HuntSpot), and that every kill / collect step of the quests up to level 20 names a ground where its monsters
-- really live, enough for two players at once.

local AreaAdvice = require("../src/shared/Logic/AreaAdvice")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local HuntSpot = require("../src/shared/Logic/HuntSpot")
local Quests = require("../src/shared/Data/Quests")
local Rng = require("../src/shared/Logic/Rng")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local ROLLS = 60
local ENTRIES = SpawnerPlan.map("meadows", Spawns.byMap.meadows)

-- The mean number of living `kind` on the ground `areaId`, of all its groups or of those at home only.
local function living(areaId: string, kind: string, home: boolean): number
	local n = 0
	for _, e in ENTRIES do
		if e.area and e.area.id == areaId and e.variant == "normal" and (not home or e.data.post) then
			local rng = Rng.new(Rng.seedOf(e.data.id))
			for _ = 1, ROLLS do
				for _, k in AreaSpawns.rollGroup(e.area, rng, nil, e.data.sizes, e.data.kind) do
					if k == kind then
						n += 1 / ROLLS
					end
				end
			end
		end
	end
	return n
end

describe("HuntSpot.pick", function()
	it("takes the nearest, and keeps it until another is much nearer", function()
		expect(HuntSpot.pick({}, "a")).toBe(nil)
		expect(HuntSpot.pick({ { id = "a", distance = 50 }, { id = "b", distance = 30 } }, nil)).toBe("b")
		expect(HuntSpot.pick({ { id = "a", distance = 50 }, { id = "b", distance = 30 } }, "a")).toBe("a")
		expect(HuntSpot.pick({ { id = "a", distance = 90 }, { id = "b", distance = 30 } }, "a")).toBe("b")
	end)
	it("goes on to the next one when the one led to is dead", function()
		expect(HuntSpot.pick({ { id = "b", distance = 200 } }, "a")).toBe("b")
	end)
end)

describe("hunting steps of the quests 1-20", function()
	it("the rabbits' ground leads to the glade, with rabbits at home there for a few players", function()
		local x, z = HuntSpot.seat("meadows", "meadows_rabbitfields", "rabbit")
		local hill = Areas.byMap.meadows.sites.rabbitHill
		assert(x and z, "no seat")
		expect(math.abs(x - hill.x) < 100 and math.abs(z - hill.z) < 100).toBe(true)
		expect(living("meadows_rabbitfields", "rabbit", true) >= 10).toBe(true)
	end)

	it("every step's ground has its monsters", function()
		local function check(quest: any)
			for _, o in quest.objectives do
				if (o.type ~= "kill" and o.type ~= "collect") or not o.monster or o.variant or quest.level > 20 then
					continue
				end
				local area, map
				if o.area then
					area, map = Areas.areaById(o.area)
				else
					area, map = AreaAdvice.forKind(o.monster, quest.level)
				end
				if area and map == "meadows" and living(area.id, o.monster, false) < 2 * o.n then
					error(`{quest.id}: too few {o.monster} on {area.id}`)
				end
			end
		end
		for _, quest in Quests.Main.list do
			check(quest)
		end
		for _, quest in Quests.Side.list do
			check(quest)
		end
	end)
end)
