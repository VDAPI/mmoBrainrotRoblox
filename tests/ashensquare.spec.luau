--!strict
-- 2026-12-25 (owner: the hunting grounds larger, neighbours with the same monsters joined, no empty strips): the grounds
-- of the Ashen Wastes' square (docs/zespol/swiat/UKLAD-POTWOROW.md; the land east of it: tests/emberlands.spec):
--   * the five rects touch; only the junction of the main road and the warcamp's road is nobody's,
--   * the Dead Oasis and the Burnt Ruins are seats of their neighbours, each with its camp's own group and its Elite,
--   * levels rise from the roads into the wild; nobody stands on the tops of mesas and ledges no way leads to,
--   * the ids that moved east are no ground of the square, and nothing of the desert tombs is left on it.

local Absorbed = require("../src/shared/Data/Areas/Absorbed")
local Areas = require("../src/shared/Data/Areas")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local AshenGen = require("../src/shared/Logic/AshenGen")
local Maps = require("../src/shared/Data/Maps")
local QuestLogic = require("../src/shared/Logic/QuestLogic")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

local DATA = Areas.square.ashen
local HALF = 976

-- Every ground's camps, its main seat first.
local SEATS = {
	ashen_flats = { "salamander_springs", "dead_oasis" },
	ashen_warcamp = { "orc_camp" },
	ashen_golemfields = { "lava_forge", "burnt_ruins" },
	ashen_dunes = { "scorpion_nests" },
	ashen_crags = { "wyvern_crags", "basilisk_lair" },
}

describe("The Ashen Wastes' large grounds", function()
	it("cover the square but for the roads' junction", function()
		expect(#DATA.areas).toBe(5)
		for x = -HALF + 6, HALF - 6, 20 do
			for z = -HALF + 6, HALF - 6, 20 do
				local n = 0
				for _, area in DATA.areas do
					local r = area.rect
					n += if x >= r[1] and x < r[3] and z >= r[2] and z < r[4] then 1 else 0
				end
				local junction = x >= -280 and x < 0 and z >= -200 and z < -100
				if n ~= (if junction then 0 else 1) then
					error(`{x}, {z}: {n} grounds`)
				end
			end
		end
	end)

	it("keep the oasis and the ruins as seats under their old ids", function()
		for old, ground in { ashen_oasis = "ashen_flats", ashen_burntruins = "ashen_golemfields" } do
			local seat = assert(Absorbed.seats[old], old)
			expect(seat.ground).toBe(ground)
			expect(Absorbed.idOf(old)).toBe(ground)
			expect(assert(Areas.areaById(old), old).id).toBe(ground)
			expect(Areas.seatAt("ashen", seat.x, seat.z)).toBe(old)
			local goal: any = { type = "kill", n = 5, area = old }
			expect(QuestLogic.amount(goal, "kill", { monsterId = "fireImp", areaId = ground }, 0)).toBe(1)
			expect(QuestLogic.amount(goal, "kill", { monsterId = "fireImp", areaId = "ashen_crags" }, 0)).toBe(0)
		end
		expect(Areas.seatAt("ashen", 0, 0)).toBeNil()
	end)

	it("have their camps' homes, groups and Elites in every seat", function()
		local plan = AshenGen.packPlan()
		local entries = SpawnerPlan.map("ashen", Spawns.byMap.ashen)
		for id, want in SEATS do
			local camps = WorldModels.camps(id)
			local names, homes = {}, {}
			for _, camp in camps do
				table.insert(names, camp.entry.placement.id)
			end
			expect(names).toEqual(want)
			for _, h in plan.homes do
				if h.area == id and h.theme == "camp" then
					table.insert(homes, h)
				end
			end
			expect(#homes).toBe(#camps)
			for i, camp in camps do
				expect(homes[i].x).toBeNear(camp.plazas[1][1], 1e-6)
				expect(homes[i].z).toBeNear(camp.plazas[1][2], 1e-6)
				local elite, packs = 0, 0
				for _, e in entries do
					elite += if string.find(e.data.id, `^{camp.entry.placement.id}_elite`) then 1 else 0
					packs += if e.patrol and e.patrol.home and e.patrol.home.id == homes[i].id then 1 else 0
				end
				-- (an Elite II's place is the ground's hideout: tests/biggerplaces.spec)
				local hideout = false
				for _, lair in DATA.lairs or {} do
					hideout = hideout or lair.place == camp.entry.placement.id
				end
				expect(`{names[i]} {elite == 1 or hideout} {packs >= 1}`).toBe(`{names[i]} true true`)
			end
		end
	end)

	it("raise their levels from the roads into the wild, neighbours along a road at most 8 apart", function()
		for _, area in DATA.areas do
			expect(area.inward).toBe(true)
			local r = area.rect
			for _, kind in area.kinds do
				local whole = AreaSpawns.levelRange(area.lv, { kind })
				local road = DATA.roads[1].points
				local near = AreaSpawns.levelAt(DATA, area, { kind }, road[11], road[12])
				local deep = AreaSpawns.levelAt(DATA, area, { kind }, 5000, 5000)
				expect(near.min).toBe(whole.min)
				expect(deep.max).toBe(whole.max)
			end
		end
		-- along every road: from one ground into the next
		for ri, road in DATA.roads do
			local p = road.points
			local last: Areas.Area? = nil
			for i = 1, #p - 3, 2 do
				for t = 0, 1, 0.05 do
					local x, z = p[i] + (p[i + 2] - p[i]) * t, p[i + 1] + (p[i + 3] - p[i + 1]) * t
					for _, area in DATA.areas do
						local r = area.rect
						if x >= r[1] and x < r[3] and z >= r[2] and z < r[4] then
							if last and math.abs(area.lv[1] - last.lv[1]) > 8 then
								error(`road {ri}: from {last.id} into {area.id} at {x}, {z}`)
							end
							last = area
						end
					end
				end
			end
		end
	end)

	it("let nobody stand where no way leads", function()
		local T = assert(RegionTerrain.get("ashen"))
		local STEP = 8
		local N = 2 * HALF // STEP
		local rise = math.tan(math.rad(32)) * STEP
		local hs: { number } = {}
		local function idx(i: number, k: number): number
			return i * (N + 1) + k
		end
		for i = 0, N do
			for k = 0, N do
				hs[idx(i, k)] = T.height(-HALF + i * STEP, -HALF + k * STEP)
			end
		end
		local si, sk = (HALF - 740) // STEP, HALF // STEP
		local seen: { [number]: boolean } = { [idx(si, sk)] = true }
		local queue = { { si, sk } }
		local head = 1
		while head <= #queue do
			local c = queue[head]
			head += 1
			for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
				local a, b = c[1] + d[1], c[2] + d[2]
				if a >= 0 and a <= N and b >= 0 and b <= N and not seen[idx(a, b)] then
					if math.abs(hs[idx(a, b)] - hs[idx(c[1], c[2])]) <= rise then
						seen[idx(a, b)] = true
						table.insert(queue, { a, b })
					end
				end
			end
		end
		local ok, bad = 0, 0
		local map = assert(Maps.get("ashen"))
		for _, area in DATA.areas do
			-- the part of the ground its groups are rolled in
			local x1, z1, x2, z2 = AreaSpawns.frame(DATA, area, map.size)
			for i = 0, N do
				for k = 0, N do
					local x, z = -HALF + i * STEP, -HALF + k * STEP
					if x >= x1 and x <= x2 and z >= z1 and z <= z2 and AreaSpawns.placeOk(DATA, x, z) then
						if seen[idx(i, k)] then
							ok += 1
						else
							bad += 1
						end
					end
				end
			end
		end
		-- (a lattice point or two on the brink of a ledge)
		expect(bad <= 4).toBe(true)
		-- most of the square's level ground belongs to monsters: over 1.5 million square studs
		expect(ok * STEP * STEP > 1_500_000).toBe(true)
	end)

	it("left the Ash Road and the Desert Tombs to the land in the east", function()
		for _, id in { "ashen_ashroad", "ashen_tombs" } do
			for _, area in DATA.areas do
				expect(area.id ~= id).toBe(true)
			end
			local area, map = Areas.areaById(id)
			expect(map).toBe("ashen")
			expect(assert(area, id).land).toBe("emberlands")
		end
		expect((DATA.sites :: any).courtyardWest).toBeNil()
		for _, lair in DATA.lairs or {} do
			expect(lair.id ~= "ashen_sunkengrave").toBe(true)
		end
		for _, b in AshenGen.all() do
			expect(b.name ~= "courtyardWest").toBe(true)
		end
	end)
end)
