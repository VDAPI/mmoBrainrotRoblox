--!strict
-- miasto R11 (2026-12-22, art/zespol/miasto/nabrzeze v7): the quay sets along the river (Data/Town city `quays`,
-- docs/miasto/tools/plan.py QUAYS, Logic/TownGen/Quays): a few sets, each part a slot with its model, the water parts
-- in the water and the land parts on the bank off the streets, bridges, models and NPCs; the stairs' top step on the
-- bank, the pier's abutment a step under it; no parapet along a set and no quay wall across its stairs or abutment.

local Kit = require("../src/shared/Data/Kit")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownModels = require("../src/shared/Logic/TownModels")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local Quays = TownGen.Quays
local city = Town.city
local quays = city.quays or {}
local water = city.terrain.river.water
local function ground(x: number, z: number): number
	return TownTerrain.heightAt(x, z)
end

T.describe("City quays (miasto R11)", function()
	T.it("places a few sets, every part a slot with its model", function()
		T.expect(#quays >= 3 and #quays <= 6).toBe(true)
		local kinds: { [string]: number } = {}
		for _, q in quays do
			for _, p in q.parts do
				kinds[p.kind] = (kinds[p.kind] or 0) + 1
			end
		end
		for kind, model in Kit.quayModel do
			T.expect({ kind, (kinds[kind] or 0) >= 1 }).toEqual({ kind, true })
			local entry = Kit.slots[Quays.key(kind)]
			T.expect({ kind, entry ~= nil and entry.city[1].model == model }).toEqual({ kind, true })
		end
		for _, prefix in Kit.KEEP_PIECES do
			if prefix == "prop:quay" then
				return
			end
		end
		error("prop:quay keeps its generator collision")
	end)

	T.it("keeps the water parts in the water and the land parts on the bank, off streets, bridges and NPCs", function()
		for _, q in quays do
			for _, p in q.parts do
				local what = `{q.id} {p.kind}`
				local x, z = Quays.point(q, p.x, p.z)
				local wet = (TownTerrain.water(x, z)) < 0
				local onLand = p.kind == "crane" or p.kind == "bollards"
				T.expect({ what, wet }).toEqual({ what, not onLand })
				for _, b in city.bridges do
					local poly = TownGeom.rect(b.x, b.z, b.w + 8, b.len + 8, b.rot)
					T.expect({ what, b.id, TownGeom.inPoly(poly, x, z) }).toEqual({ what, b.id, false })
				end
				if onLand then
					local bx, bz = Quays.point(q, p.x, p.z + 2)
					for _, st in city.streets do
						local off = TownGeom.lineDist(st.pts, bx, bz) - st.w / 2 >= 2
						T.expect({ what, st.id, off }).toEqual({ what, st.id, true })
					end
					T.expect({ what, TownModels.inCore(x, z, 3) }).toEqual({ what, false })
				end
				for id, spot in Town.allNpcSpots() do
					local d = math.sqrt((x - spot.x) ^ 2 + (z - spot.z) ^ 2)
					T.expect({ what, id, d >= 10 }).toEqual({ what, id, true })
				end
			end
		end
	end)

	T.it("sets the stairs' top step on the bank and the pier's abutment a step under it", function()
		for _, q in quays do
			for _, p in q.parts do
				local what = `{q.id} {p.kind}`
				local y = Quays.pivot(q, p, ground, water)
				local bank = Quays.bank(q, p, ground)
				if p.kind == "stairs" then
					local tx, tz = Quays.point(q, p.x, p.z + 7 + Quays.INLAND)
					T.expect({ what, math.abs(y + Quays.STAIRS_TOP - ground(tx, tz)) <= 0.3 }).toEqual({ what, true })
					-- the landing at the water (0.4 over the pivot) stays out of it
					T.expect({ what, y + 0.4 >= water - 0.1 }).toEqual({ what, true })
				elseif p.kind == "pier" then
					T.expect({ what, y == water and bank - (y + 2.15) <= 1.2 }).toEqual({ what, true })
				elseif p.kind == "crane" or p.kind == "bollards" then
					T.expect({ what, y == bank and bank > water + 2 }).toEqual({ what, true })
				end
			end
		end
	end)

	T.it("lowers the quay wall along a set and opens it at the stairs and the pier", function()
		for _, q in quays do
			local r = math.rad(q.rot)
			local ux, uz = math.cos(r), -math.sin(r)
			for _, w in city.retaining do
				if w.kind ~= "retaining" then
					continue
				end
				for k = 0, 4 do
					local x = w.a[1] + (w.b[1] - w.a[1]) * k / 4
					local z = w.a[2] + (w.b[2] - w.a[2]) * k / 4
					local dx, dz = x - q.x, z - q.z
					local along = dx * ux + dz * uz
					local across = math.abs(dx * math.sin(r) + dz * math.cos(r))
					if across > 4 then
						continue
					end
					for _, p in q.parts do
						local what = `{q.id} {p.kind} {w.id}`
						if p.kind == "stairs" or p.kind == "pier" then
							local gap = if p.kind == "stairs" then 4.8 else 3.2
							T.expect({ what, math.abs(along - p.x) > gap }).toEqual({ what, true })
						elseif math.abs(along - p.x) < 3 then
							T.expect({ what, w.parapet }).toEqual({ what, false })
						end
					end
				end
			end
		end
	end)

	T.it("builds the stand-ins: a ramp up the stairs and solid parts under every slot", function()
		local all = Quays.all(city, ground)
		T.expect(#all).toBe(#quays)
		for _, b in all do
			local wedge = false
			for _, piece in b.bp.pieces do
				wedge = wedge or piece.s == "wedge"
				T.expect(piece.k ~= nil).toBe(true)
			end
			local hasStairs = false
			for _, q in quays do
				if `Quay_{q.id}` == b.name then
					for _, p in q.parts do
						hasStairs = hasStairs or p.kind == "stairs"
					end
				end
			end
			if hasStairs then
				T.expect(wedge).toBe(true)
			end
		end
	end)
end)
