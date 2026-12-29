--!strict
-- 2026-12-25 (owner: the hunting grounds larger, neighbours with the same monsters joined, no empty strips): the grounds
-- of the Duskwood's square (docs/zespol/swiat/UKLAD-POTWOROW.md):
--   * their rects touch; only the main road's belt is nobody's; most of the walkable forest belongs to a ground,
--   * a ground taken in by its neighbour (Data/Areas/Absorbed) stays valid by its old id for quests, contracts, map
--     stones and the day's route, and stays as a second seat: its camp's own group and its Elite,
--   * levels rise from the roads into the wild; the two narrow roads from Wolf Gorge and the smugglers' tunnel run from
--     the ways' very ends to the forest's roads and have peace.

local Absorbed = require("../src/shared/Data/Areas/Absorbed")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local QuestLogic = require("../src/shared/Logic/QuestLogic")
local RoadNet = require("../src/shared/Logic/RoadNet")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local StonePlaces = require("../src/shared/Logic/StonePlaces")
local Test = require("./Test")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local DATA = Areas.byMap.duskwood
local GROUNDS = {
	"duskwood_werethicket",
	"duskwood_ruins",
	"duskwood_heart",
	"duskwood_cultvillage",
	"duskwood_swamp",
	"duskwood_witchmarsh",
	"duskwood_thicketedge",
}

local function ground(id: string): Areas.Area
	return assert(Areas.areaById(id), id)
end

describe("The Duskwood's large grounds", function()
	it("touch: only the main road's belt between them", function()
		-- every point of the square lies in a ground or within the belt x -300 .. 340, z -40 .. 40
		for x = -970, 970, 20 do
			for z = -970, 970, 20 do
				local inside = false
				for _, id in GROUNDS do
					local r = ground(id).rect
					inside = inside or (x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4])
				end
				if not inside and not (x > -300 and x < 340 and z >= -40 and z <= 40) then
					error(`{x}, {z} is nobody's`)
				end
			end
		end
	end)

	it("put nobody on the rocks' tops no path leads to", function()
		for _, p in { { 664, 176 }, { 684, 172 }, { 806, 100 }, { 544, -856 } } do
			expect(AreaSpawns.placeOk(DATA, p[1], p[2])).toBe(false)
		end
	end)

	it("the absorbed ids lead to a living ground everywhere", function()
		for old, seat in Absorbed.seats do
			local area, map = Areas.areaById(old)
			local now = assert(area, old)
			expect(now.id).toBe(seat.ground)
			expect(map).toBe(seat.map)
			for _, a in Areas.byMap[seat.map].areas do
				expect(a.id ~= old).toBe(true)
			end
			local r = now.rect
			expect(seat.x > r[1] and seat.x < r[3] and seat.z > r[2] and seat.z < r[4]).toBe(true)
			expect(Areas.seatAt(seat.map, seat.x, seat.z)).toBe(old)
			-- a quest or contract taken before still counts the kills of today, a map stone still finds its place
			local goal: any = { type = "kill", n = 5, area = old }
			expect(QuestLogic.amount(goal, "kill", { monsterId = "darkCultist", areaId = seat.ground }, 0)).toBe(1)
			expect(QuestLogic.amount(goal, "kill", { monsterId = "darkCultist", areaId = "duskwood_heart" }, 0)).toBe(0)
			expect(assert(StonePlaces.get(seat.map, `area:{old}`), old).ref).toBe(seat.ground)
			expect(StonePlaces.refusal(seat.map, `area:{old}`, 100)).toBeNil()
		end
		expect(Absorbed.idOf("duskwood_heart")).toBe("duskwood_heart")
	end)

	it("the crossroads stay a seat: a camp's own group and an Elite in both places of the cultists", function()
		local camps = WorldModels.camps("duskwood_cultvillage")
		expect(#camps).toBe(2)
		expect(camps[1].entry.placement.id).toBe("cult_village")
		expect(camps[2].entry.placement.id).toBe("misty_crossroads")
		local plan = SpawnerPlan.map("duskwood", Spawns.byMap.duskwood)
		for _, camp in camps do
			local plaza = camp.plazas[1]
			local home, elite = 0, 0
			for _, e in plan do
				local p = e.data.position
				if e.data.post and e.data.areaId == "duskwood_cultvillage" then
					if e.data.variant == "elite" then
						elite += if e.data.id == `{camp.entry.placement.id}_elite` then 1 else 0
					elseif math.abs(p.x - plaza[1]) < 1 and math.abs(p.z - plaza[2]) < 1 then
						home += 1
						expect(e.data.under).toBeNil()
					end
				end
			end
			expect(`{camp.entry.placement.id} {home} {elite}`).toBe(`{camp.entry.placement.id} 1 1`)
		end
	end)

	it("levels rise from the roads into the wild, inside the ground's range", function()
		for _, id in GROUNDS do
			local area = ground(id)
			expect(area.inward).toBe(true)
			for _, kind in area.kinds do
				local whole = AreaSpawns.levelRange(area.lv, { kind })
				local road = DATA.roads[1].points
				local near = AreaSpawns.levelAt(DATA, area, { kind }, road[9], road[10])
				local deep = AreaSpawns.levelAt(DATA, area, { kind }, 5000, 5000)
				expect(near.min).toBe(whole.min)
				expect(deep.max).toBe(whole.max)
				expect(near.max < whole.max and deep.min > whole.min).toBe(true)
			end
		end
	end)
end)

describe("The Duskwood's new roads", function()
	-- way -> the map its last point lies on
	local ENDS = { wilczy_wawoz = "duskwood", sciezka_przemytnikow = "duskwood", stara_sztolnia = "ashen" }

	it("begin where the way ends and meet another road", function()
		for _, way in WorldWays do
			local map = (ENDS :: any)[way.id]
			if not map then
				continue
			end
			local off = assert(WorldLayout.offset(map))
			local last = way.pts[#way.pts]
			local x, z = last[1] - off.x, last[2] - off.z
			local own: any, rest = nil, {}
			for _, road in Areas.byMap[map].roads do
				if road.points[1] == x and road.points[2] == z then
					own = road
				else
					table.insert(rest, road)
				end
			end
			assert(own, `{way.id}: no road at its end {x}, {z}`)
			local p = own.points
			expect(AreaSpawns.roadDistance(rest, p[#p - 1], p[#p]) < 4).toBe(true)
			-- walkable all along, and "Go to" keeps to it
			for i = 1, #p - 3, 2 do
				for k = 0, 10 do
					local px, pz = p[i] + (p[i + 2] - p[i]) * k / 10, p[i + 1] + (p[i + 3] - p[i + 1]) * k / 10
					if not MapTerrain.walkable(map, px, pz, 2) then
						error(`{way.id}: the road is not walkable at {px}, {pz}`)
					end
				end
			end
			local mid = (#p // 4) * 2 + 1
			local route = assert(
				RoadNet.route(x + off.x, z + off.z, p[#p - 1] + off.x, p[#p] + off.z, { pause = function() end }),
				way.id
			)
			local met = false
			for _, q in route do
				met = met or (math.abs(q.x - p[mid] - off.x) < 3 and math.abs(q.z - p[mid + 1] - off.z) < 3)
			end
			expect(`{way.id} {met}`).toBe(`{way.id} true`)
		end
	end)

	it("have peace in the Duskwood: no group of a ground within 44 studs", function()
		local peace = assert(DATA.peace, "peace")
		for _, s in AreaSpawns.region(DATA, { x = 1952, z = 1952 }) do
			for _, c in peace do
				expect((s.position.x - c.x) ^ 2 + (s.position.z - c.z) ^ 2 >= (c.r - 1) ^ 2).toBe(true)
			end
		end
		for _, c in peace do
			expect(AreaSpawns.placeOk(DATA, c.x + 10, c.z + 10, 0)).toBe(false)
		end
	end)
end)
