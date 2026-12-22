--!strict
-- miasto R11 (2026-12-22, art/zespol/miasto/ogrody v5, owner "tylko w sensownych miejscach"): the gardens' greens
-- (Data/Town city `greens`, docs/miasto/tools/extras.py GREENS, Logic/TownGen/Greens) stand in their gardens, off the
-- streets, squares, bridges, water, models, houses, NPCs, lamps, wells, fillers and each other, on level ground, each
-- kind where it means something (the hedges along a yard's street edge), and the gardens plant nothing on them.

local Kit = require("../src/shared/Data/Kit")
local LotPads = require("../src/shared/Logic/LotPads")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownModels = require("../src/shared/Logic/TownModels")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local Greens = TownGen.Greens
local city = Town.city
local greens = city.greens or {}

local gardens: { [string]: any } = {}
for _, g in city.gardens do
	gardens[g.id] = g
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

local function nearest(styles: { string }, x: number, z: number): number
	local best = math.huge
	for _, lot in city.lots do
		if table.find(styles, lot.style) then
			best = math.min(best, lotDist(lot, x, z))
		end
	end
	return best
end

T.describe("City greens (miasto R11)", function()
	T.it("places a moderate number of every kind, each a slot with its model", function()
		T.expect(#greens >= 30 and #greens <= 70).toBe(true)
		local kinds: { [string]: number } = {}
		for _, g in greens do
			kinds[g.kind] = (kinds[g.kind] or 0) + 1
			if g.kind == "hedge" then
				T.expect(g.n ~= nil and g.n >= 2 and g.n <= 4).toBe(true)
			end
		end
		for kind, model in Kit.greenModel do
			T.expect({ kind, (kinds[kind] or 0) >= 1 }).toEqual({ kind, true })
			local entry = Kit.slots[Greens.key(kind)]
			T.expect({ kind, entry ~= nil and entry.city[1].model == model }).toEqual({ kind, true })
		end
	end)

	T.it("keeps them in their gardens, off the streets, squares, bridges, water, models and houses", function()
		for _, g in greens do
			local r = Greens.R[g.kind]
			local garden = gardens[g.garden]
			for _, spot in Greens.spots(g) do
				local x, z = spot[1], spot[2]
				local what = `green {g.id} {g.kind}`
				T.expect({ what, garden ~= nil and TownGeom.inPoly(garden.poly, x, z) }).toEqual({ what, true })
				for _, st in city.streets do
					local off = TownGeom.lineDist(st.pts, x, z) - st.w / 2 >= r
					T.expect({ what, st.id, off }).toEqual({ what, st.id, true })
				end
				for _, sq in city.squares do
					T.expect({ what, sq.id, TownGeom.inPoly(sq.poly, x, z) }).toEqual({ what, sq.id, false })
				end
				for _, b in city.bridges do
					local poly = TownGeom.rect(b.x, b.z, b.w + 8, b.len + 8, b.rot)
					T.expect({ what, b.id, TownGeom.inPoly(poly, x, z) }).toEqual({ what, b.id, false })
				end
				T.expect({ what, TownModels.inCore(x, z, r) }).toEqual({ what, false })
				for k = 0, 7 do
					local a = k * math.pi / 4
					local wet = TownTerrain.water(x + math.cos(a) * r, z + math.sin(a) * r)
					T.expect({ what, wet >= 1 }).toEqual({ what, true })
				end
				for _, lot in city.lots do
					local d = lotDist(lot, x, z)
					T.expect({ what, lot.id, d >= (if g.kind == "hedge" then 0.5 else r - 0.5) }).toEqual({
						what,
						lot.id,
						true,
					})
				end
			end
		end
	end)

	T.it("keeps them apart and off the NPCs, lamps, wells and fillers", function()
		for i, g in greens do
			for _, spot in Greens.spots(g) do
				local x, z = spot[1], spot[2]
				local what = `green {g.id}`
				local function far(label: string, px: number, pz: number, min: number)
					local d = math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
					T.expect({ what, label, d >= min }).toEqual({ what, label, true })
				end
				for id, npc in Town.allNpcSpots() do
					far(`NPC {id}`, npc.x, npc.z, 5)
				end
				for _, lamp in city.lamps do
					far(`lamp {lamp.id}`, lamp.x, lamp.z, Greens.R[g.kind] + 1)
				end
				for _, w in city.wells do
					far("well", w[1], w[2], 6)
				end
				for _, f in city.fillers or {} do
					far(`filler {f.id}`, f.x, f.z, 8)
				end
				for j, other in greens do
					if j ~= i then
						for _, o in Greens.spots(other) do
							far(`green {other.id}`, o[1], o[2], 6)
						end
					end
				end
			end
		end
	end)

	T.it("stands each on level ground and each kind where it means something", function()
		for _, g in greens do
			local what = `green {g.id} {g.kind}`
			for _, spot in Greens.spots(g) do
				local lo, hi = math.huge, -math.huge
				local r = Greens.R[g.kind]
				for k = 0, 11 do
					local a = k * math.pi / 6
					local h = TownTerrain.heightAt(spot[1] + math.cos(a) * r, spot[2] + math.sin(a) * r)
					lo, hi = math.min(lo, h), math.max(hi, h)
				end
				T.expect({ what, hi - lo <= 1.5 }).toEqual({ what, true })
			end
			local ok
			if g.kind == "pergola" or g.kind == "flowerbed" or g.kind == "appletree" then
				ok = nearest({ "burgher", "patrician" }, g.x, g.z) <= 22
			elseif g.kind == "beds" then
				ok = nearest({ "cottage" }, g.x, g.z) <= 20
			elseif g.kind == "compost" then
				ok = nearest({ "cottage", "craft" }, g.x, g.z) <= 16
			else
				-- a hedge along its garden's edge that faces a street
				local best = math.huge
				for _, st in city.streets do
					best = math.min(best, TownGeom.lineDist(st.pts, g.x, g.z) - st.w / 2)
				end
				for _, sq in city.squares do
					best = math.min(best, TownGeom.edgeDist(sq.poly, g.x, g.z))
				end
				ok = best <= 16 and TownGeom.edgeDist(gardens[g.garden].poly, g.x, g.z) <= 3.5
			end
			T.expect({ what, ok }).toEqual({ what, true })
		end
	end)

	T.it("keeps a garden's own planting off its greens", function()
		local byGarden: { [string]: { any } } = {}
		for _, g in greens do
			local list = byGarden[g.garden] or {}
			table.insert(list, g)
			byGarden[g.garden] = list
		end
		for _, garden in city.gardens do
			local list = byGarden[garden.id]
			if not list then
				continue
			end
			local b = TownGen.Gardens.build(garden, TownTerrain.heightAt)
			for _, p in b.bp.pieces do
				local x, z = b.at.x + p.p[1], b.at.z + p.p[3]
				for _, g in list do
					for _, spot in Greens.spots(g) do
						local d = math.sqrt((x - spot[1]) ^ 2 + (z - spot[2]) ^ 2)
						local min = if g.kind == "hedge" then 3 else Greens.R[g.kind] - 0.5
						T.expect({ garden.id, g.id, d >= min }).toEqual({ garden.id, g.id, true })
					end
				end
			end
		end
	end)
end)
