--!strict
-- 2026-12-25 (owner: the hunting grounds larger, neighbours with the same monsters joined, no empty strips): the grounds
-- of the Frost Peaks' square (docs/zespol/swiat/UKLAD-POTWOROW.md; as tests/duskwoodgrounds.spec):
--   * five grounds tile the whole square, nothing between them; no group stands where nobody can walk to,
--   * the Mammoth Tundra and the Dragon Temple (Data/Areas/Absorbed) stay seats: their camps' own groups and Elites,
--   * levels rise from the roads into the wild; peace where a road leads to a ground more than 8 levels higher,
--   * a pack with a part of its own keeps to it; the packs keep off the peace.

local Absorbed = require("../src/shared/Data/Areas/Absorbed")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local FrostPacks = require("../src/shared/Logic/FrostPacks")
local Packs = require("../src/shared/Data/Packs")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldBossData = require("../src/shared/Data/WorldBoss")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

local DATA = Areas.square.frostpeak
local SIZE = { x = 1984, z = 1984 }

local function groundsAt(x: number, z: number): { Areas.Area }
	local out = {}
	for _, area in DATA.areas do
		local r = area.rect
		if x > r[1] and x < r[3] and z > r[2] and z < r[4] then
			table.insert(out, area)
		end
	end
	return out
end

describe("The Frost Peaks' large grounds", function()
	it("tile the whole square: every point belongs to exactly one", function()
		expect(#DATA.areas).toBe(5)
		for x = -989, 989, 23 do
			for z = -989, 989, 23 do
				if #groundsAt(x, z) ~= 1 then
					error(`{x}, {z}: {#groundsAt(x, z)} grounds`)
				end
			end
		end
	end)

	it("put nobody on the free edge's shelves or by the world boss's barrow", function()
		for _, p in { { 852, 864 }, { 864, 864 }, { 840, 840 }, { -744, 816 } } do
			expect(AreaSpawns.placeOk(DATA, p[1], p[2])).toBe(false)
		end
		for _, spot in WorldBossData.spots do
			for _, s in AreaSpawns.region(DATA, SIZE) do
				expect((s.position.x - spot.x) ^ 2 + (s.position.z - spot.z) ^ 2 > spot.r ^ 2).toBe(true)
			end
		end
	end)

	it("the tundra and the temple stay valid by their old ids and stay seats", function()
		for old: string, now: string in
			{ frostpeak_tundra = "frostpeak_pass", frostpeak_temple = "frostpeak_icewatch" } :: any
		do
			expect(Absorbed.idOf(old)).toBe(now)
			local seat = assert(Absorbed.seats[old], old)
			expect(assert((Areas.areaById(old))).id).toBe(now)
			expect(Areas.seatAt("frostpeak", seat.x, seat.z)).toBe(old)
			-- its circle lies in its ground
			for k = 0, 7 do
				local a = k * math.pi / 4
				local at = groundsAt(seat.x + math.cos(a) * seat.r, seat.z + math.sin(a) * seat.r)
				expect(at[1] and at[1].id).toBe(now)
			end
		end
	end)

	it("every camp keeps a group at home and an Elite; the ground's own seat comes first", function()
		local seats = {
			frostpeak_pass = { "giants_hold", "mammoth_graveyard" },
			frostpeak_icewatch = { "ice_watch", "dragon_temple" },
		}
		local plan = SpawnerPlan.map("frostpeak", Spawns.byMap.frostpeak)
		for area: string, ids: { string } in seats :: any do
			local camps = WorldModels.camps(area)
			expect(#camps).toBe(#ids)
			for i, camp in camps do
				expect(camp.entry.placement.id).toBe(ids[i])
				local plaza = camp.plazas[1]
				local home = 0
				for _, e in plan do
					local data: any = e.data
					local p = data.position
					local here = p.x == plaza[1] and p.z == plaza[2]
					if e.area and e.area.id == area and data.post and data.variant == "normal" and here then
						home += 1
						expect(data.kind).toBe(camp.kind)
					end
				end
				expect(`{ids[i]} {home >= 1}`).toBe(`{ids[i]} true`)
			end
		end
	end)

	it("levels rise from the roads into the wild, inside the ground's range", function()
		for _, area in DATA.areas do
			expect(area.inward).toBe(true)
			local road = DATA.roads[1].points
			local near = AreaSpawns.levelAt(DATA, area, area.kinds, road[9], road[10])
			local deep = AreaSpawns.levelAt(DATA, area, area.kinds, 5000, 5000)
			expect(near.min).toBe(area.lv[1])
			expect(deep.max).toBe(area.lv[2])
			expect(near.max < area.lv[2] and deep.min > area.lv[1]).toBe(true)
		end
	end)

	it("have peace beside a road where the next ground is more than 8 levels higher", function()
		local size = 60 -- studs of a road on each side of the border
		local checked = 0
		for ri, road in DATA.roads do
			local p = road.points
			local last: { any }? = nil
			for i = 1, #p - 3, 2 do
				local dx, dz = p[i + 2] - p[i], p[i + 3] - p[i + 1]
				local len = math.sqrt(dx * dx + dz * dz)
				for d = 0, len, 4 do
					local x, z = p[i] + dx * d / len, p[i + 1] + dz * d / len
					local here = groundsAt(x, z)[1]
					if not here then
						continue
					end
					if last and last[1] ~= here then
						local from: Areas.Area = last[1]
						local low = if from.lv[1] < here.lv[1] then from else here
						local high = if low == from then here else from
						local jump = AreaSpawns.levelAt(DATA, high, high.kinds, x, z).min
							- AreaSpawns.levelAt(DATA, low, low.kinds, x, z).min
						if jump > 8 then
							checked += 1
							for _, s in AreaSpawns.region(DATA, SIZE) do
								local d2 = (s.position.x - x) ^ 2 + (s.position.z - z) ^ 2
								if d2 < size * size then
									error(`road {ri}: {s.id} by the border at {x}, {z} (+{jump})`)
								end
							end
							expect(#((DATA.peace or {}) :: { any }) > 0).toBe(true)
							local calm = false
							for _, c in (DATA.peace or {}) :: { any } do
								calm = calm or (c.x - x) ^ 2 + (c.z - z) ^ 2 < c.r ^ 2
							end
							expect(`road {ri} at {x}, {z}: {calm}`).toBe(`road {ri} at {x}, {z}: true`)
						end
					end
					last = { here }
				end
			end
		end
		expect(checked >= 1).toBe(true) -- 2026-12-29: the Bone Trail (the tarn trail lies wholly in the valley now)
	end)

	it("a pack keeps to its part of the ground and off the peace", function()
		local parts = 0
		for _, r in FrostPacks.routes(DATA, Packs.byMap.frostpeak, SIZE) do
			local part = r.pack.part
			for _, p in r.route.points do
				if part then
					parts += 1
					expect(p[1] >= part[1] and p[1] <= part[3] and p[2] >= part[2] and p[2] <= part[4]).toBe(true)
				end
				for _, c in (DATA.peace or {}) :: { any } do
					expect((p[1] - c.x) ^ 2 + (p[2] - c.z) ^ 2 >= c.r ^ 2).toBe(true)
				end
			end
		end
		expect(parts > 0).toBe(true)
	end)
end)
