--!strict
-- miasto R10 (2026-12-18, owner: "Tylko żeby były w sensownych miejscach"): the city's fillers (Data/Town city
-- `fillers`, docs/miasto/tools/extras.py FILLERS, Logic/TownGen/Fillers) stand in gardens, off the streets, squares,
-- bridges, water, the models' cores, the houses, NPCs, lamps, signs and wells, on level ground, each where its kind
-- means something, in a moderate number.

local Kit = require("../src/shared/Data/Kit")
local KitSeat = require("../src/shared/Logic/KitSeat")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownModels = require("../src/shared/Logic/TownModels")
local TownSigns = require("../src/shared/Logic/TownSigns")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local LotPads = require("../src/shared/Logic/LotPads")

local city = Town.city
local fillers = city.fillers or {}
local R = KitSeat.FILL -- the patch's half side
local reach = R * math.sqrt(2) -- its corners, whatever its turn

local gardens: { [string]: any } = {}
for _, g in city.gardens do
	gardens[g.id] = g
end

-- distance from (x, z) to a lot's model footprint (LotPads.footprint, a turned rectangle)
local function lotDist(lot: any, x: number, z: number): number
	local W, D = LotPads.footprint(lot)
	local r = math.rad(lot.rot)
	local c, s = math.cos(r), math.sin(r)
	local dx, dz = x - lot.x, z - lot.z
	local lx, lz = dx * c - dz * s, dx * s + dz * c
	local ox, oz = math.max(math.abs(lx) - W / 2, 0), math.max(math.abs(lz) - D / 2, 0)
	return math.sqrt(ox * ox + oz * oz)
end

local function nearest(style: string, x: number, z: number): number
	local best = math.huge
	for _, lot in city.lots do
		if lot.style == style then
			best = math.min(best, lotDist(lot, x, z))
		end
	end
	return best
end

T.describe("City fillers (miasto R10)", function()
	T.it("places a moderate number of every kind, each a slot with a model", function()
		T.expect(#fillers >= 20 and #fillers <= 45).toBe(true)
		local kinds: { [string]: number } = {}
		for _, f in fillers do
			kinds[f.kind] = (kinds[f.kind] or 0) + 1
		end
		for kind, model in Kit.fillerModel do
			T.expect({ kind, (kinds[kind] or 0) >= 1 }).toEqual({ kind, true })
			local entry = Kit.slots[TownGen.Fillers.key(kind)]
			T.expect({ kind, entry ~= nil and entry.city[1].model == model }).toEqual({ kind, true })
		end
	end)

	T.it("keeps them in their gardens, apart, off the streets, squares, bridges, water and models", function()
		for i, f in fillers do
			local what = `filler {f.id} {f.kind}`
			local g = gardens[f.garden]
			T.expect({ what, g ~= nil and TownGeom.inPoly(g.poly, f.x, f.z) }).toEqual({ what, true })
			T.expect({ what, TownGeom.edgeDist(g.poly, f.x, f.z) >= R }).toEqual({ what, true })
			for _, st in city.streets do
				T.expect({ what, st.id, TownGeom.lineDist(st.pts, f.x, f.z) - st.w / 2 >= reach }).toEqual({
					what,
					st.id,
					true,
				})
			end
			for _, sq in city.squares do
				local off = not TownGeom.inPoly(sq.poly, f.x, f.z) and TownGeom.edgeDist(sq.poly, f.x, f.z) >= R
				T.expect({ what, sq.id, off }).toEqual({ what, sq.id, true })
			end
			for _, b in city.bridges do
				local poly = TownGeom.rect(b.x, b.z, b.w + 8, b.len + 8, b.rot)
				T.expect({ what, b.id, TownGeom.inPoly(poly, f.x, f.z) }).toEqual({ what, b.id, false })
			end
			T.expect({ what, TownModels.inCore(f.x, f.z, reach) }).toEqual({ what, false })
			for k = 0, 7 do
				local a = k * math.pi / 4
				local water = TownTerrain.water(f.x + math.cos(a) * reach, f.z + math.sin(a) * reach)
				T.expect({ what, water >= 1 }).toEqual({ what, true })
			end
			for _, lot in city.lots do
				T.expect({ what, lot.id, lotDist(lot, f.x, f.z) >= reach }).toEqual({ what, lot.id, true })
			end
			for j, other in fillers do
				if j ~= i then
					local d = math.sqrt((f.x - other.x) ^ 2 + (f.z - other.z) ^ 2)
					T.expect({ what, other.id, d >= 2 * reach }).toEqual({ what, other.id, true })
				end
			end
		end
	end)

	T.it("keeps them off the NPCs, lamps, signs and wells", function()
		for _, f in fillers do
			local what = `filler {f.id}`
			local function far(label: string, x: number, z: number, min: number)
				local d = math.sqrt((f.x - x) ^ 2 + (f.z - z) ^ 2)
				T.expect({ what, label, d >= min }).toEqual({ what, label, true })
			end
			for id, spot in Town.allNpcSpots() do
				far(`NPC {id}`, spot.x, spot.z, reach + 3)
			end
			for _, lamp in city.lamps do
				far(`lamp {lamp.id}`, lamp.x, lamp.z, reach + 1)
			end
			for _, sign in TownSigns.list() do
				far(`sign {sign.key}`, sign.x, sign.z, reach + 3)
			end
			for _, w in city.wells do
				far("well", w[1], w[2], reach + 5)
			end
			far("spawn", city.spawn.x, city.spawn.z, reach + 6)
		end
	end)

	T.it("stands each patch on level ground (its spot levels what the plan left uneven)", function()
		for _, f in fillers do
			local lo, hi = math.huge, -math.huge
			for ring = 0, 2 do
				for k = 0, 11 do
					local a = k * math.pi / 6
					local h = TownTerrain.heightAt(f.x + math.cos(a) * R * ring / 2, f.z + math.sin(a) * R * ring / 2)
					lo, hi = math.min(lo, h), math.max(hi, h)
				end
			end
			T.expect({ f.id, hi - lo <= 1 }).toEqual({ f.id, true })
		end
	end)

	T.it("puts each kind only where it means something", function()
		local stable = assert(Town.model("stajnia"), "stable")
		for _, f in fillers do
			local what = `filler {f.id} {f.kind}`
			local ok
			if f.kind == "garden" or f.kind == "henhouse" then
				ok = nearest("cottage", f.x, f.z) <= 24
			elseif f.kind == "dovecote" then
				ok = nearest("cottage", f.x, f.z) <= 40
			elseif f.kind == "woodpile" or f.kind == "workshop" then
				ok = nearest("craft", f.x, f.z) <= 14
			elseif f.kind == "hayCart" then
				local d = math.sqrt((f.x - stable.x) ^ 2 + (f.z - stable.z) ^ 2)
				for _, g in city.gates do
					d = math.min(d, math.sqrt((f.x - g.arrive[1]) ^ 2 + (f.z - g.arrive[2]) ^ 2))
				end
				ok = d <= 70
			elseif f.kind == "washing" then
				-- behind a house: on the back side of the nearest lot
				local best, lot = math.huge, nil
				for _, l in city.lots do
					local d = lotDist(l, f.x, f.z)
					if d < best then
						best, lot = d, l
					end
				end
				local fx, fz = TownGeom.front(assert(lot).rot)
				ok = best <= 14 and (f.x - lot.x) * fx + (f.z - lot.z) * fz < 0
			else
				ok = f.kind == "well"
				for _, w in city.wells do
					ok = ok and math.sqrt((f.x - w[1]) ^ 2 + (f.z - w[2]) ^ 2) >= 45
				end
			end
			T.expect({ what, ok }).toEqual({ what, true })
		end
	end)

	T.it("keeps a garden's own planting off its fillers' patches", function()
		local byGarden: { [string]: { any } } = {}
		for _, f in fillers do
			local list = byGarden[f.garden] or {}
			table.insert(list, f)
			byGarden[f.garden] = list
		end
		for _, g in city.gardens do
			local list = byGarden[g.id]
			if not list then
				continue
			end
			-- (miasto R11: the greens and the wall's stairs add their own circles)
			T.expect(g.clear ~= nil and #g.clear >= #list).toBe(true)
			local b = TownGen.Gardens.build(g, TownTerrain.heightAt)
			for _, p in b.bp.pieces do
				local x, z = b.at.x + p.p[1], b.at.z + p.p[3]
				for _, f in list do
					local d = math.sqrt((x - f.x) ^ 2 + (z - f.z) ^ 2)
					T.expect({ g.id, f.id, d >= R }).toEqual({ g.id, f.id, true })
				end
			end
		end
	end)
end)
