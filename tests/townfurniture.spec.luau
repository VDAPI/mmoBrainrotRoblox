--!strict
-- miasto R13 (2026-12-22, art/zespol/miasto/meble-ulic v3, owner 100/100): the street furniture (Data/Town
-- `furniture`, Logic/TownFurniture through tools/town_furniture.luau, Logic/TownGen/Furniture) is up to date, a
-- moderate number of every kind, off the roadway, the houses, the water, the NPCs and the lamps, on level ground, each
-- piece one kit slot with its model and its lantern's light.

local Kit = require("../src/shared/Data/Kit")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownFurniture = require("../src/shared/Logic/TownFurniture")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local Furniture = TownGen.Furniture
local city = Town.city
local pieces = city.furniture or {}

T.describe("City street furniture (miasto R13)", function()
	T.it("is the placement of the current plan (tools/town_furniture.luau)", function()
		local fresh = TownFurniture.place(city)
		T.expect(#fresh).toBe(#pieces)
		for i, p in fresh do
			local q = pieces[i]
			T.expect({ p.id, p.kind, p.x, p.z, p.rot }).toEqual({ q.id, q.kind, q.x, q.z, q.rot })
		end
	end)

	T.it("places a moderate number of every kind, each a slot with its model", function()
		T.expect(#pieces >= 48 and #pieces <= 68).toBe(true)
		local kinds: { [string]: number } = {}
		for _, p in pieces do
			kinds[p.kind] = (kinds[p.kind] or 0) + 1
		end
		for kind, spec in Furniture.KINDS do
			T.expect({ kind, (kinds[kind] or 0) >= 1 }).toEqual({ kind, true })
			local entry = Kit.slots[Furniture.key(kind)]
			T.expect({ kind, entry ~= nil and entry.city[1].model == spec.model }).toEqual({ kind, true })
		end
		T.expect((kinds.signpost or 0) >= 8 and (kinds.signpost or 0) <= TownFurniture.SIGNPOSTS).toBe(true)
		T.expect(table.find(Kit.KEEP_PIECES, "prop:street") ~= nil).toBe(true)
	end)

	T.it("keeps them off the roadway, the houses, the water, the NPCs, the lamps and each other", function()
		for i, p in pieces do
			local what = `{p.id} {p.kind}`
			local r = Furniture.KINDS[p.kind].r
			for _, s in TownFurniture.samples(p.kind, p.x, p.z, p.rot) do
				for _, st in city.streets do
					local off = TownGeom.lineDist(st.pts, s[1], s[2]) >= st.w / 2
					T.expect({ what, st.id, off }).toEqual({ what, st.id, true })
				end
				for _, lot in city.lots do
					local inside = TownGeom.inPoly(TownGeom.rect(lot.x, lot.z, lot.w, lot.d, lot.rot), s[1], s[2])
					T.expect({ what, lot.id, inside }).toEqual({ what, lot.id, false })
				end
				T.expect({ what, (TownTerrain.water(s[1], s[2])) >= 1 }).toEqual({ what, true })
				T.expect({ what, TownGeom.inPoly(city.wall, s[1], s[2]) }).toEqual({ what, true })
			end
			local function far(label: string, x: number, z: number, min: number)
				local d = math.sqrt((p.x - x) ^ 2 + (p.z - z) ^ 2)
				T.expect({ what, label, d >= min }).toEqual({ what, label, true })
			end
			for id, npc in Town.allNpcSpots() do
				far(`NPC {id}`, npc.x, npc.z, r + 3)
			end
			for _, lamp in city.lamps do
				far(`lamp {lamp.id}`, lamp.x, lamp.z, if lamp.kind == "rampLantern" then r else r + 1)
			end
			for j, q in pieces do
				if j ~= i then
					far(q.id, q.x, q.z, r + Furniture.KINDS[q.kind].r)
				end
			end
		end
	end)

	T.it("stands each on level ground", function()
		for _, p in pieces do
			local lo, hi = math.huge, -math.huge
			for _, s in TownFurniture.samples(p.kind, p.x, p.z, p.rot) do
				local h = TownTerrain.heightAt(s[1], s[2])
				lo, hi = math.min(lo, h), math.max(hi, h)
			end
			T.expect({ p.id, hi - lo <= TownFurniture.SLOPE + 0.01 }).toEqual({ p.id, true })
		end
	end)

	T.it("builds one detail slot each with its solid body and the lanterns' lights", function()
		local builds = Furniture.all(city, TownTerrain.heightAt)
		T.expect(#builds).toBe(#pieces)
		for i, b in builds do
			local p = pieces[i]
			T.expect(#b.bp.kits).toBe(1)
			local slot = b.bp.kits[1]
			T.expect({ slot.key, slot.lod }).toEqual({ Furniture.key(p.kind), "detail" })
			local solid = 0
			for _, piece in b.bp.pieces do
				if piece.col and piece.lod == "shell" then
					solid += 1
				end
			end
			T.expect({ p.id, solid >= 1 }).toEqual({ p.id, true })
			local lights: { [string]: number } = {
				signpost = 1,
				peddlercart = 1,
				innGarden = 1,
				herald = 1,
				fruitStall = 1,
				bard = 1,
				flowerShop = 1,
				ciderWagon = 1,
				puppetBooth = 1,
				oldLinden = 1,
				baker = 1,
				quayMarket = 1,
				arenaStall = 1,
				arenaShields = 1,
				forgeYard = 2,
				oreYard = 1,
				archeryRange = 1,
				ticketBooth = 1,
			}
			local lit = lights[p.kind] or 0
			T.expect({ p.id, #b.bp.lights }).toEqual({ p.id, lit })
		end
	end)
end)
