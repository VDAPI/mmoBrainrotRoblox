--!strict
-- miasto R11 (2026-12-22, art/zespol/miasto/baszta-schody v4): the wall's stairs and guard posts (Data/Town city
-- `wallStairs`, docs/miasto/tools/extras.py WALL_STAIRS, Logic/TownGen/Structures.wallSite) stand on the wall's inner
-- face, off the streets, houses, gates and NPCs, their foot on the ground and the stairs' top landing at the walk.

local Kit = require("../src/shared/Data/Kit")
local LotPads = require("../src/shared/Logic/LotPads")
local Structures = require("../src/shared/Logic/TownGen/Structures")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city = Town.city
local sites = city.wallStairs or {}
local ground = TownTerrain.heightAt

local builds: { [string]: any } = {}
for _, b in Structures.walls(city, ground) do
	builds[b.name] = b
end

-- a point of the site's frame (x along the wall, z into the city) in the map
local function world(site: any, lx: number, lz: number): (number, number)
	local r = math.rad(site.rot)
	return site.x + math.cos(r) * lx + math.sin(r) * lz, site.z - math.sin(r) * lx + math.cos(r) * lz
end

-- the footprint's corners, edge midpoints and middle (from the wall's face to the model's front, the turret too)
local function footprint(site: any): { { number } }
	local spec = Structures.WALL_SITE[site.kind]
	local z0 = Structures.WALL_THICK / 2 + 0.5
	local z1 = Structures.WALL_THICK / 2 + spec.face + (if site.kind == "stairs" then 6.5 else 1.5)
	local out = {}
	for _, fx in { -1, 0, 1 } do
		for _, fz in { 0, 0.5, 1 } do
			local x, z = world(site, fx * spec.half, z0 + (z1 - z0) * fz)
			table.insert(out, { x, z })
		end
	end
	return out
end

local function lotDist(lot: any, x: number, z: number): number
	local W, D = LotPads.footprint(lot)
	local r = math.rad(lot.rot)
	local c, s = math.cos(r), math.sin(r)
	local dx, dz = x - lot.x, z - lot.z
	local lx, lz = dx * c - dz * s, dx * s + dz * c
	local ox, oz = math.max(math.abs(lx) - W / 2, 0), math.max(math.abs(lz) - D / 2, 0)
	return math.sqrt(ox * ox + oz * oz)
end

T.describe("Wall stairs and guard posts (miasto R11)", function()
	T.it("places a few of each, each a kit slot with its model", function()
		local n: { [string]: number } = { stairs = 0, guard = 0 }
		for _, site in sites do
			n[site.kind] += 1
		end
		T.expect(n.stairs >= 3 and n.stairs <= 6).toBe(true)
		T.expect(n.guard >= 2 and n.guard <= 6).toBe(true)
		T.expect(Kit.slots["wall:stairs"].city[1].model).toBe("city_wallstairs_01")
		T.expect(Kit.slots["wall:guard"].city[1].model).toBe("city_wallguard_01")
	end)

	T.it("builds every site as one kit slot with a collision shell", function()
		for _, site in sites do
			local b = builds[`WallSite_{site.id}`]
			T.expect({ site.id, b ~= nil }).toEqual({ site.id, true })
			if b then
				T.expect({ site.id, #b.bp.kits, b.bp.kits[1].key }).toEqual({
					site.id,
					1,
					Structures.WALL_SITE[site.kind].key,
				})
				local solid = 0
				for _, p in b.bp.pieces do
					if p.lod == "shell" and p.col then
						solid += 1
					end
				end
				T.expect({ site.id, solid >= 1 }).toEqual({ site.id, true })
			end
		end
	end)

	T.it("stands its foot on the ground and the stairs' top landing at the wall's walk", function()
		for _, site in sites do
			local b = builds[`WallSite_{site.id}`]
			if not b then
				continue
			end
			local foot = b.bp.kits[1].p[2]
			local spec = Structures.WALL_SITE[site.kind]
			local x, z = world(site, 0, Structures.WALL_THICK / 2 + spec.face)
			local g = ground(x, z)
			T.expect({ site.id, math.abs(foot - g) <= 1.5 }).toEqual({ site.id, true })
			if site.kind == "stairs" then
				-- the walk behind the top landing: the wall's pieces near it reach it (Structures.walkAt found one)
				local lx, lz = world(site, spec.landing, 0)
				local top = foot + spec.rise
				local wallTop = ground(lx, lz) + Structures.WALL_HEIGHT + Structures.WALK
				T.expect({ site.id, math.abs(top - wallTop) <= 2 }).toEqual({ site.id, true })
			end
		end
	end)

	T.it("keeps off the streets, houses, gates, NPCs and the other sites", function()
		for i, site in sites do
			local spec = Structures.WALL_SITE[site.kind]
			for _, p in footprint(site) do
				local x, z = p[1], p[2]
				local what = `site {site.id} {site.kind}`
				for _, st in city.streets do
					local off = TownGeom.lineDist(st.pts, x, z) - st.w / 2 >= 0
					T.expect({ what, st.id, off }).toEqual({ what, st.id, true })
				end
				for _, sq in city.squares do
					T.expect({ what, sq.id, TownGeom.inPoly(sq.poly, x, z) }).toEqual({ what, sq.id, false })
				end
				for _, lot in city.lots do
					T.expect({ what, lot.id, lotDist(lot, x, z) >= 0.5 }).toEqual({ what, lot.id, true })
				end
				T.expect({ what, TownTerrain.water(x, z) >= 1 }).toEqual({ what, true })
			end
			for _, gate in city.gates do
				local d = math.sqrt((site.x - gate.x) ^ 2 + (site.z - gate.z) ^ 2) - spec.half
				T.expect({ site.id, gate.id, d >= 30 }).toEqual({ site.id, gate.id, true })
			end
			for id, npc in Town.allNpcSpots() do
				local d = math.sqrt((site.x - npc.x) ^ 2 + (site.z - npc.z) ^ 2) - spec.half
				T.expect({ site.id, id, d >= 5 }).toEqual({ site.id, id, true })
			end
			for j, other in sites do
				if j ~= i then
					local d = math.sqrt((site.x - other.x) ^ 2 + (site.z - other.z) ^ 2)
					local gap = d - spec.half - Structures.WALL_SITE[other.kind].half
					T.expect({ site.id, other.id, gap >= 2 }).toEqual({ site.id, other.id, true })
				end
			end
		end
	end)
end)
