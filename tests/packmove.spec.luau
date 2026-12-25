--!strict
-- exp-bor (2026-12-17, PLAN §10-§11): moving packs. Logic/PackMove (loops round a place on the caller's ground, the
-- formation, a member's own loop, the members of a pack) and Data/HuntPacks (2-4 packs of 4-8 per hunting ground, the
-- Duskwood ~1.5-2x its monsters, loops inside the server's lost-member limit, room to walk on the open-world ground).

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local Combat = require("../src/shared/Data/Combat")
local HuntPacks = require("../src/shared/Data/HuntPacks")
local Maps = require("../src/shared/Data/Maps")
local PackMove = require("../src/shared/Logic/PackMove")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Rng = require("../src/shared/Logic/Rng")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function always(_x: number, _z: number): boolean
	return true
end

describe("PackMove", function()
	it("walks a loop of waypoints round the place, each on the caller's ground", function()
		local rng = Rng.new(5)
		local route = PackMove.route(100, -50, { radius = 60, points = 4 }, rng, always)
		expect(#route).toBe(4)
		for _, p in route do
			local d = math.sqrt((p.x - 100) ^ 2 + (p.z + 50) ^ 2)
			expect(d >= 60 * 0.7 - 1e-6 and d <= 60 * 1.3 + 1e-6).toBe(true)
		end
		-- only the west half is ground: every waypoint there (pulled in where needed), or none
		local west = PackMove.route(0, 0, { radius = 50, points = 6 }, Rng.new(9), function(x: number, _z: number)
			return x < 0
		end)
		for _, p in west do
			expect(p.x < 0).toBe(true)
		end
		expect(#PackMove.route(0, 0, { radius = 50, points = 4 }, Rng.new(1), function()
			return false
		end)).toBe(0)
	end)

	it("puts the leader in front and the others in rows behind, every slot apart", function()
		local x, z = PackMove.formation(1, 8)
		expect(x).toBe(0)
		expect(z).toBe(0)
		local seen: { [string]: boolean } = {}
		for i = 1, 8 do
			local dx, dz = PackMove.formation(i, 8)
			expect(dz >= 0).toBe(true)
			local key = `{dx},{dz}`
			expect(seen[key]).toBe(nil)
			seen[key] = true
			expect(math.abs(dx) <= PackMove.SPACING + 1e-6).toBe(true)
		end
	end)

	it("moves a member's loop by its slot and keeps the shared point where its own fails", function()
		local route = { { x = 0, z = 0 }, { x = 0, z = -40 }, { x = 40, z = -40 } }
		local own = PackMove.offsetRoute(route, 4, 4, always)
		expect(#own).toBe(3)
		-- the second point is reached walking -z (north): the slot is 4 to the right (+x) and 4 behind (+z)
		expect(math.abs(own[2].x - 4) < 1e-6 and math.abs(own[2].z + 36) < 1e-6).toBe(true)
		local kept = PackMove.offsetRoute(route, 4, 4, function()
			return false
		end)
		for i, p in kept do
			expect(p.x == route[i].x and p.z == route[i].z).toBe(true)
		end
		expect(PackMove.nearest(route, 39, -41)).toBe(3)
	end)

	it("rolls a pack of exactly its size, led by its first pick, from the area's kinds", function()
		local rng = Rng.new(3)
		for size = 4, 8 do
			local m = PackMove.members({ "werewolf", "blackBear" }, size, rng)
			expect(#m).toBe(size)
			for _, k in m do
				expect(k == "werewolf" or k == "blackBear").toBe(true)
			end
		end
	end)
end)

describe("HuntPacks (exp-bor)", function()
	it("gives existing hunting grounds 2-4 packs of 4-8 whose loops stay within the lost-member limit", function()
		local known: { [string]: boolean } = {}
		for _, data in Areas.byMap do
			for _, a in data.areas do
				known[a.id] = true
			end
		end
		for id, p in HuntPacks.byArea do
			assert(known[id], `HuntPacks: unknown area {id}`)
			expect(p.packs >= 2 and p.packs <= 4).toBe(true)
			expect(p.size.min >= 4 and p.size.min <= p.size.max and p.size.max <= 8).toBe(true)
			expect(p.points >= 2 and p.pause > 0).toBe(true)
			-- the farthest waypoint (radius + 30 % jitter) plus the deepest formation slot, under MonsterService's limit
			local reach = p.radius * 1.3 + PackMove.SPACING * 3
			expect(reach < Combat.leashMax + 60).toBe(true)
		end
	end)

	it("brings every Duskwood ground to ~1.5-2x its live monsters", function()
		local per: { [string]: { g: number, m: number } } = {}
		for _, s in Spawns.byMap.duskwood do
			if s.lair == nil and s.areaId then
				local p = per[s.areaId] or { g = 0, m = 0 }
				p.g += 1
				p.m += s.count
				per[s.areaId] = p
			end
		end
		local before, after = 0, 0
		for _, a in Areas.byMap.duskwood.areas do
			if a.party then
				continue -- (a party's ground runs on its courtyards' groups alone)
			end
			local p = assert(per[a.id], a.id)
			local live = p.m + AreaSpawns.extraGroups(p.g) * p.m / p.g
			local pack = assert(HuntPacks.get(a.id), `{a.id} has no packs`)
			local added = pack.packs * (pack.size.min + pack.size.max) / 2
			local ratio = (live + added) / live
			if ratio < 1.3 or ratio > 2.1 then
				error(`{a.id}: x{ratio}`)
			end
			before += live
			after += live + added
		end
		expect(after / before >= 1.4 and after / before <= 2).toBe(true)
	end)

	it("finds a walking loop round most of the Duskwood's group places on the open-world ground", function()
		RegionTerrain.forceLayout("duskwood", true)
		local ok, err = pcall(function()
			local data = Areas.byMap.duskwood
			local map = assert(Maps.get("duskwood"))
			local function ground(x: number, z: number): boolean
				return AreaSpawns.patrolOk(data, x, z)
			end
			for _, a in data.areas do
				if a.party then
					continue
				end
				local pack = assert(HuntPacks.get(a.id))
				local tried, walked = 0, 0
				for _, s in AreaSpawns.region(data, map.size) do
					if s.areaId == a.id then
						tried += 1
						local route = PackMove.route(
							s.position.x,
							s.position.z,
							{ radius = pack.radius, points = pack.points },
							Rng.new(tried),
							ground
						)
						if #route >= 2 then
							walked += 1
						end
					end
				end
				if walked < tried * 0.6 then
					error(`{a.id}: a loop round {walked} of {tried} group places`)
				end
			end
		end)
		RegionTerrain.forceLayout("duskwood", nil)
		if not ok then
			error(err)
		end
	end)
end)
