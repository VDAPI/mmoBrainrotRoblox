--!strict
-- The farmland round the city (owner 2026-12-17: "more fields round the city ... now they're cut off kind of weirdly"):
-- Data/Farmland (tools/maps/farmland_gen.luau), Logic/Farmland, Logic/FarmBuild.
--   * every strip is a whole rectangle inside its own land's square, never past an edge (no field cut off by the
--     city's square, the seam with Mill Vale or the forest band), of a field's size, off the walls and the moat, the
--     gate roads, the walked ways' cuttings and passes, the river, Mill Vale's roads, streams and lake;
--   * no two strips of a layout overlap; the city's ring has fields under both layouts, the lands (Mill Vale, Owcze
--     Pastwiska, Podgórze: Data/Lands, owner 2026-12-17 "Szepczące Łąki all round the city") only with the open world; the open world's city ground does not rise into a rim along the south edge (the fields run on), the live
--     city keeps its rim;
--   * the ground under the ploughed strips and the stubble is painted, the hamlets have their cottages off the roads,
--     the builds are deterministic and inside their budgets.

local Farmland = require("../src/shared/Logic/Farmland")
local FarmBuild = require("../src/shared/Logic/FarmBuild")
local LandGen = require("../src/shared/Logic/LandGen")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local PassTerrain = require("../src/shared/Logic/PassTerrain")
local Test = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local TownWays = require("../src/shared/Logic/TownWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local city = Town.city
local HALF = city.size / 2
local MOAT_CLEAR = city.terrain.moat.center + city.terrain.moat.half
local L = assert(LandTerrain.get("millvale"))
local LAND_IDS = { "millvale", "sheepdowns", "foothills" }
local CUTS = TownWays.cuts(true)
local PASSES = PassTerrain.forMap("city", true)

-- Points over a strip: its corners, edges and inside, every `step` studs.
local function samples(s: Farmland.Strip, step: number): { { number } }
	local out = {}
	local vx, vz = -s.uz, s.ux
	local nu, nv = math.max(1, math.ceil(s.l / step)), math.max(1, math.ceil(s.w / step))
	for i = 0, nu do
		for j = 0, nv do
			local u, v = -s.l / 2 + s.l * i / nu, -s.w / 2 + s.w * j / nv
			table.insert(out, { s.x + s.ux * u + vx * v, s.z + s.uz * u + vz * v })
		end
	end
	return out
end

local function overlap(a: Farmland.Strip, b: Farmland.Strip): boolean
	if (a.x - b.x) ^ 2 + (a.z - b.z) ^ 2 > ((a.l + b.l) / 2 + (a.w + b.w) / 2) ^ 2 then
		return false
	end
	for _, p in samples(a, 2) do
		if Farmland.onStrip(b, p[1], p[2], -0.3) then
			return true
		end
	end
	return false
end

describe("Farmland round the city (owner 2026-12-17)", function()
	it("has a ring of fields under both layouts and Mill Vale's only with the open world", function()
		expect(#Farmland.strips("city", false) >= 60).toBe(true)
		expect(#Farmland.strips("city", true) >= 80).toBe(true)
		expect(#Farmland.strips("millvale", true) >= 60).toBe(true)
		for _, id in LAND_IDS do
			expect({ id, #Farmland.strips(id, true) >= 30, #Farmland.sites(id, true) >= 2 }).toEqual({ id, true, true })
			expect(#Farmland.strips(id, false)).toBe(0)
			expect(#Farmland.sites(id, false)).toBe(0)
		end
		local crops: { [string]: boolean } = {}
		for _, s in Farmland.strips("city", true) do
			crops[s.crop] = true
		end
		for _, s in Farmland.strips("millvale", true) do
			crops[s.crop] = true
		end
		for name in Farmland.CROPS do
			expect({ name, crops[name] == true }).toEqual({ name, true })
		end
	end)

	it("keeps every strip a whole field inside its own land's square (never cut by an edge)", function()
		for _, s in Farmland.strips("city", true) do
			expect(s.l >= 28 and s.w >= 10).toBe(true)
			for _, c in Farmland.corners(s) do
				expect({ s.x, s.z, math.max(math.abs(c[1]), math.abs(c[2])) < HALF - 10 }).toEqual({ s.x, s.z, true })
			end
		end
		for _, s in Farmland.strips("city", false) do
			for _, c in Farmland.corners(s) do
				-- the live city's forest band starts at forestStart: the fields stay inside it
				expect(math.max(math.abs(c[1]), math.abs(c[2])) < city.outside.forestStart).toBe(true)
			end
		end
		for _, id in LAND_IDS do
			local land = assert(Lands.get(id))
			for _, s in Farmland.strips(id, true) do
				expect(s.l >= 28 and s.w >= 10).toBe(true)
				for _, c in Farmland.corners(s) do
					-- land-relative: inside the rectangle, a little off its edges (the seams)
					expect({ id, s.x, s.z, math.abs(c[1]) < land.hx - 10 and math.abs(c[2]) < land.hz - 8 }).toEqual({
						id,
						s.x,
						s.z,
						true,
					})
				end
			end
		end
	end)

	it("keeps the city's strips off the walls, the moat, the roads, the cuttings, the passes and the river", function()
		for _, on in { false, true } do
			for _, s in Farmland.strips("city", on) do
				for _, p in samples(s, 4) do
					local x, z = p[1], p[2]
					local where = { on, s.x, s.z }
					expect({ where, TownGeom.inPoly(city.wall, x, z) }).toEqual({ where, false })
					expect({ where, TownGeom.edgeDist(city.wall, x, z) > MOAT_CLEAR + 6 }).toEqual({ where, true })
					expect({ where, (TownTerrain.water(x, z)) > city.terrain.river.bank + 6 }).toEqual({ where, true })
					for _, road in city.outside.roads do
						expect({ where, TownGeom.lineDist(road.pts, x, z) > road.w / 2 + 2 }).toEqual({ where, true })
					end
					if on then
						for _, cut in CUTS do
							local d = TownGeom.lineDist(cut.pts, x, z)
							expect({ where, cut.id, d > cut.half + cut.bank }).toEqual({ where, cut.id, true })
						end
						expect({ where, PassTerrain.onCorridor(PASSES, x, z, 4) }).toEqual({ where, false })
					end
				end
			end
		end
	end)

	it("keeps the lands' strips off their roads, streams, lakes and water, and their sites", function()
		for _, landId in LAND_IDS do
			local data = LandTerrain.data(landId)
			local LT = assert(LandTerrain.get(landId))
			for _, s in Farmland.strips(landId, true) do
				for _, p in samples(s, 4) do
					local x, z = p[1], p[2]
					local where = { landId, s.x, s.z }
					expect({ where, LT.T.roadDistance(x, z) > 2 }).toEqual({ where, true })
					expect({ where, LT.T.streamDistance(x, z) > 5 }).toEqual({ where, true })
					expect({ where, LT.isWater(x, z) }).toEqual({ where, false })
				end
				for id, site in data.sites do
					local d = math.sqrt((s.x - site.x) ^ 2 + (s.z - site.z) ^ 2)
					expect({ id, s.x, s.z, d > 14 }).toEqual({ id, s.x, s.z, true })
				end
			end
		end
	end)

	it("never lets two strips of one layout overlap", function()
		for _, pair in
			{ { "city", false }, { "city", true }, { "millvale", true }, { "sheepdowns", true }, { "foothills", true } }
		do
			local list = Farmland.strips(pair[1] :: string, pair[2] :: boolean)
			for i = 1, #list do
				for j = i + 1, #list do
					local a, b = list[i], list[j]
					expect({ pair[1], a.x, a.z, b.x, b.z, overlap(a, b) }).toEqual({
						pair[1],
						a.x,
						a.z,
						b.x,
						b.z,
						false,
					})
				end
			end
		end
	end)

	it("opens the city's south edge onto Mill Vale with the open world, keeps the rim without it", function()
		for x = -500, 500, 50 do
			-- open: the ground swells only a little towards the seam; Mill Vale's meets it there (tests/lands.spec)
			expect(TownTerrain.openHeight(x, 596) < 14).toBe(true)
		end
		-- the live city keeps the rim that hides the map's end (riseFrom, 0.35 a stud)
		expect(TownTerrain.heightAt(0, 596) > 25).toBe(true)
		expect(TownTerrain.southOpen(true)).toBe(true)
		expect(TownTerrain.southOpen(false)).toBe(false)
	end)

	it("paints the ploughed earth and the stubble under their strips", function()
		local seen = { Ground = 0, Sand = 0 }
		for _, s in Farmland.strips("city", false) do
			local paint = Farmland.CROPS[s.crop].paint
			if paint then
				local h = TownTerrain.heightAt(s.x, s.z)
				expect(TownTerrain.materialAt(s.x, s.z, h, 0, nil, false)).toBe(paint)
				seen[paint] += 1
			end
		end
		for _, landId in LAND_IDS do
			local LT = assert(LandTerrain.get(landId))
			for _, s in Farmland.strips(landId, true) do
				local paint = Farmland.CROPS[s.crop].paint
				if paint then
					local h, info = LT.sample(s.x, s.z)
					expect({ landId, LT.materialAt(s.x, s.z, h, LT.slope(s.x, s.z, 2), info) }).toEqual({
						landId,
						paint,
					})
					seen[paint] += 1
				end
			end
		end
		expect(seen.Ground > 5 and seen.Sand > 5).toBe(true)
	end)

	it("builds the hamlets' cottages off the roads and the water", function()
		for _, on in { false, true } do
			local cottages: { [string]: number } = {}
			for _, b in TownGen.Outside.all(city, TownTerrain.heightAt, on) do
				local site = string.match(b.name, "^(ring%w+)_Cottage")
				if site then
					cottages[site] = (cottages[site] or 0) + 1
					for _, road in city.outside.roads do
						expect(TownGeom.lineDist(road.pts, b.at.x, b.at.z) > road.w / 2 + 6).toBe(true)
					end
					if on then
						for _, cut in CUTS do
							expect(TownGeom.lineDist(cut.pts, b.at.x, b.at.z) > cut.half + cut.bank).toBe(true)
						end
					end
				end
			end
			for _, site in Farmland.sites("city", on) do
				expect({ on, site.id, cottages[site.id] }).toEqual({ on, site.id, site.n })
			end
		end
		local gen = assert(LandGen.get("millvale"))
		local homes = 0
		for _, b in gen.builds do
			if string.find(b.name, "Hamlet_Cottage") or string.find(b.name, "riverFarm_") then
				if b.tag == "home" then
					homes += 1
					expect({ b.name, L.T.roadDistance(b.at.x, b.at.z) > 6 }).toEqual({ b.name, true })
					expect({ b.name, L.isWater(b.at.x, b.at.z) }).toEqual({ b.name, false })
				end
			end
		end
		expect(homes >= 8).toBe(true)
	end)

	it("is deterministic and inside the budgets", function()
		local function sum(list: { any }): (number, number, string)
			local shell, detail = 0, 0
			for _, b in list do
				shell += b.bp.shell
				detail += b.bp.detail
			end
			local last = list[#list]
			return shell, detail, if last then last.name else ""
		end
		local opts = { tags = { field = "farmland", home = "outside", yard = "outside" } }
		local a1, a2, a3 = sum(FarmBuild.all("city", TownTerrain.heightAt, true, opts))
		local b1, b2, b3 = sum(FarmBuild.all("city", TownTerrain.heightAt, true, opts))
		expect({ a1, a2, a3 }).toEqual({ b1, b2, b3 })
		-- the ring's shell (the server's parts; tests/towngen holds the city's total)
		expect(a1 < 1200).toBe(true)
		for _, on in { false, true } do
			local shell = sum(FarmBuild.all("city", TownTerrain.heightAt, on, opts))
			expect(shell < 1200).toBe(true)
		end
	end)
end)
