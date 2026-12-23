--!strict
-- 2026-12-23: the Blender models in place of the city's old props (Logic/TownGen/GardenKit, Gardens): coops and washing
-- lines in the yards, stone benches and clipped hedges in the formal gardens, wicker-fenced beds, apple trees in the
-- orchards. Each stands whole in its plot, off its edge, the houses, doors, streets, squares, water, NPCs, lamps, signs,
-- the plan's fillers, greens and furniture and each other, on level ground; the hedges have no break but their ways in.

local Fill = require("../src/shared/Logic/TownGen/Fill")
local Furniture = require("../src/shared/Logic/TownGen/Furniture")
local GardenKit = require("../src/shared/Logic/TownGen/GardenKit")
local Gardens = require("../src/shared/Logic/TownGen/Gardens")
local Greens = require("../src/shared/Logic/TownGen/Greens")
local KitSeat = require("../src/shared/Logic/KitSeat")
local LotPads = require("../src/shared/Logic/LotPads")
local Parterre = require("../src/shared/Logic/TownGen/Parterre")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownModels = require("../src/shared/Logic/TownModels")
local TownSigns = require("../src/shared/Logic/TownSigns")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city = Town.city

local BOX: { [string]: GardenKit.Box } = {
	["prop:fillWashing"] = GardenKit.WASHING,
	["prop:fillHenhouse"] = GardenKit.HENHOUSE,
	["prop:greenBeds"] = GardenKit.BEDS,
	["prop:greenAppletree"] = GardenKit.APPLETREE,
	["prop:greenTopiaryDouble"] = Parterre.KINDS.topiaryDouble,
	["prop:greenTopiaryCone"] = Parterre.KINDS.topiaryCone,
	["prop:greenSundial"] = Parterre.KINDS.sundial,
	["prop:greenStag"] = Parterre.KINDS.stag,
	["prop:greenHerbbed"] = Parterre.KINDS.herbbed,
	["prop:streetBench"] = Furniture.KINDS.bench.box,
}

type Thing = { garden: any, key: string, box: GardenKit.Box, x: number, z: number, rot: number, what: string }

-- every model of the gardens: the hedge's modules as boxes of their length
local things: { Thing } = {}
local names: { [string]: boolean } = {}
local gardenOf: { [string]: any } = {}
for _, g in city.gardens do
	gardenOf[g.id] = g
end
for _, b in Gardens.all(city, TownTerrain.heightAt) do
	T.expect({ b.name, names[b.name] }).toEqual({ b.name, nil })
	names[b.name] = true
	if b.tag == "garden" then
		continue
	end
	local id = assert(string.match(b.name, "g%d+"), b.name)
	for _, slot in b.bp.kits do
		local box = BOX[slot.key]
		if slot.key == "prop:greenHedge" then
			local half = (slot.x :: number) / 2
			box = { -half, half, -GardenKit.HEDGE_HALF, GardenKit.HEDGE_HALF }
		end
		if slot.key == "prop:greenVinerow" then
			local half = (slot.x :: number) / 2
			box = { -half, half, -Parterre.VINE_HALF, Parterre.VINE_HALF }
		end
		table.insert(things, {
			garden = gardenOf[id],
			key = slot.key,
			box = assert(box, slot.key),
			x = b.at.x + slot.p[1],
			z = b.at.z + slot.p[3],
			rot = b.at.rot + (slot.ry or 0),
			what = `{b.name} {slot.key}`,
		})
	end
end

T.describe("The gardens' Blender models", function()
	T.it("stand in a moderate number, no old bricks of theirs beside them", function()
		local n: { [string]: number } = {}
		for _, t in things do
			n[t.key] = (n[t.key] or 0) + 1
		end
		T.expect(n["prop:fillWashing"] >= 3 and n["prop:fillWashing"] <= 12).toBe(true)
		T.expect(n["prop:fillHenhouse"] >= 3 and n["prop:fillHenhouse"] <= 12).toBe(true)
		T.expect(n["prop:greenBeds"] >= 20 and n["prop:greenBeds"] <= 60).toBe(true)
		T.expect(n["prop:greenAppletree"] >= 20 and n["prop:greenAppletree"] <= 50).toBe(true)
		T.expect(n["prop:streetBench"] >= 20 and n["prop:streetBench"] <= 60).toBe(true)
		-- miasto R22: about as many clipped bushes as the old balls (41), a middle thing in most formal gardens
		local bushes = n["prop:greenTopiaryDouble"] + n["prop:greenTopiaryCone"]
		T.expect(bushes >= 30 and bushes <= 45).toBe(true)
		T.expect(n["prop:greenSundial"] + n["prop:greenStag"] >= 15).toBe(true)
		T.expect(n["prop:greenVinerow"] >= 20 and n["prop:greenHerbbed"] >= 20).toBe(true)
		T.expect(n["prop:greenHedge"] >= 100 and n["prop:greenHedge"] <= 260).toBe(true)
		for _, b in TownGen.all(city, TownTerrain.heightAt) :: { any } do
			if b.tag == "well" or b.tag == "plaza" then
				for _, slot in b.bp.kits do
					T.expect({ b.name, slot.key == "prop:well" or slot.key == "prop:bench" }).toEqual({ b.name, false })
				end
			end
		end
	end)

	T.it("lie whole in their plots, off the houses, doors, streets, squares, models and water", function()
		for _, t in things do
			local margin = if t.key == "prop:greenHedge" or t.key == "prop:greenVinerow" then 0.1 else 1
			for _, p in GardenKit.samples(t.box, t.x, t.z, t.rot) do
				local x, z = p[1], p[2]
				local inside = TownGeom.inPoly(t.garden.poly, x, z) and TownGeom.edgeDist(t.garden.poly, x, z) >= margin
				T.expect({ t.what, "in its plot", inside }).toEqual({ t.what, "in its plot", true })
				for _, st in city.streets do
					if TownGeom.lineDist(st.pts, x, z) < st.w / 2 then
						error(`{t.what} on the street {st.id}`)
					end
				end
				for _, sq in city.squares do
					if TownGeom.inPoly(sq.poly, x, z) then
						error(`{t.what} on the square {sq.id}`)
					end
				end
				T.expect({ t.what, "in a model", TownModels.inCore(x, z, 0.5) })
					.toEqual({ t.what, "in a model", false })
				T.expect({ t.what, "dry", TownTerrain.water(x, z) >= 1 }).toEqual({ t.what, "dry", true })
			end
			for _, lot in city.lots do
				local W, D = LotPads.footprint(lot)
				for _, p in TownGeom.rect(lot.x, lot.z, W, D, lot.rot) do
					if GardenKit.boxDist(t.box, t.x, t.z, t.rot, p[1], p[2]) < 0.5 then
						error(`{t.what} at the house {lot.id}`)
					end
				end
				local r = math.rad(lot.rot)
				for _, p in GardenKit.samples(t.box, t.x, t.z, t.rot) do
					local dx, dz = p[1] - lot.x, p[2] - lot.z
					local lx = dx * math.cos(r) - dz * math.sin(r)
					local lz = dx * math.sin(r) + dz * math.cos(r)
					if math.abs(lx) < W / 2 + 0.5 and math.abs(lz) < D / 2 + 0.5 then
						error(`{t.what} in the house {lot.id}`)
					end
				end
				local dx, dz = TownGeom.door(lot.x, lot.z, lot.d, lot.rot)
				if GardenKit.boxDist(t.box, t.x, t.z, t.rot, dx, dz) < 2.5 then
					error(`{t.what} before the door of {lot.id}`)
				end
			end
		end
	end)

	T.it("keep off the NPCs, lamps, signs, wells, fillers, greens and street furniture", function()
		local points: { { any } } = {}
		for id, npc in Town.allNpcSpots() do
			table.insert(points, { `NPC {id}`, npc.x, npc.z, 3 })
		end
		for _, lamp in city.lamps do
			table.insert(points, { lamp.id, lamp.x, lamp.z, 1.5 })
		end
		for _, sign in TownSigns.list() do
			table.insert(points, { sign.key, sign.x, sign.z, 2 })
		end
		for _, w in city.wells do
			table.insert(points, { "well", w[1], w[2], 5 })
		end
		for _, f in city.fillers or {} do
			table.insert(points, { f.id, f.x, f.z, 6 })
		end
		for _, g in city.greens or {} do
			for _, spot in Greens.spots(g) do
				table.insert(points, { g.id, spot[1], spot[2], if g.kind == "hedge" then 2 else Greens.R[g.kind] })
			end
		end
		for _, f in city.furniture or {} do
			table.insert(points, { f.id, f.x, f.z, Furniture.KINDS[f.kind].r })
		end
		for _, t in things do
			for _, p in points do
				if GardenKit.boxDist(t.box, t.x, t.z, t.rot, p[2], p[3]) < p[4] then
					error(`{t.what} at {p[1]}`)
				end
			end
		end
	end)

	T.it("keep off each other and off what the garden plants, on level ground", function()
		for i, t in things do
			if t.key == "prop:greenHedge" or t.key == "prop:greenVinerow" then
				continue
			end
			for j, other in things do
				if i ~= j and t.garden == other.garden then
					for _, p in GardenKit.samples(other.box, other.x, other.z, other.rot) do
						if GardenKit.boxDist(t.box, t.x, t.z, t.rot, p[1], p[2]) <= 0 then
							error(`{t.what} in {other.what}`)
						end
					end
				end
			end
			local lo, hi = math.huge, -math.huge
			for _, p in GardenKit.samples(t.box, t.x, t.z, t.rot) do
				local h = KitSeat.drawn(TownTerrain.heightAt, p[1], p[2])
				lo, hi = math.min(lo, h), math.max(hi, h)
			end
			T.expect({ t.what, hi - lo <= 1.2 }).toEqual({ t.what, true })
		end
		for _, b in Gardens.all(city, TownTerrain.heightAt) do
			if b.tag ~= "garden" then
				continue
			end
			for _, piece in b.bp.pieces do
				for _, t in things do
					if t.garden.id == b.name then
						local x, z = b.at.x + piece.p[1], b.at.z + piece.p[3]
						if GardenKit.boxDist(t.box, t.x, t.z, t.rot, x, z) <= 0 and piece.p[2] < 6 then
							error(`{t.what} in a planted piece {piece.m} of {b.name}`)
						end
					end
				end
			end
		end
	end)

	T.it("close a formal garden's hedge but for the ways in", function()
		-- a square plot: four sides, a way in through the middle of each, no other break
		local side = 20
		local poly = { { -side, -side }, { side, -side }, { side, side }, { -side, side } }
		local modules = GardenKit.hedge(poly, {})
		local line = side - GardenKit.INSET
		local broken = 0
		for _, axis in { 0, 90, 180, 270 } do
			for u = -line, line, 0.25 do
				local x, z = GardenKit.point(0, 0, axis, u, line)
				local near = math.huge
				for _, m in modules do
					near = math.min(near, (TownGeom.segDist(m[1], m[2], m[3], m[4], x, z)))
				end
				if near > GardenKit.HEDGE_HALF + 0.05 then
					broken += 1
					T.expect({ axis, u, math.abs(u) <= GardenKit.GAP / 2 }).toEqual({ axis, u, true })
				end
			end
		end
		T.expect(broken > 8).toBe(true)
		for _, m in modules do
			local len = math.sqrt((m[3] - m[1]) ^ 2 + (m[4] - m[2]) ^ 2)
			T.expect(len >= GardenKit.HEDGE_LEAST - 1e-6 and len <= GardenKit.HEDGE_MOST + 1e-6).toBe(true)
		end
		-- a strip has one row, a circle of `clear` stays open
		local strip = GardenKit.hedge({ { -15, -3 }, { 15, -3 }, { 15, 3 }, { -15, 3 } }, {})
		for _, m in strip do
			T.expect(math.abs(m[2] - strip[1][2]) < 1e-6).toBe(true)
		end
		for _, m in GardenKit.hedge(poly, { { 0, side, 6 } }) do
			local d = TownGeom.segDist(m[1], m[2], m[3], m[4], 0, side)
			T.expect(d >= 6).toBe(true)
		end
	end)

	T.it("leave a formal garden open and its benches face its middle", function()
		for _, g in city.gardens do
			local ox, oz = Fill.innerPoint(g.poly)
			-- (a strip has one row along one side)
			if g.kind ~= "formal" or TownGeom.edgeDist(g.poly, ox, oz) < GardenKit.NARROW then
				continue
			end
			-- a body 2 wide walks from the middle out through the hedge somewhere
			local modules: { Thing } = {}
			for _, t in things do
				if t.garden == g and t.key == "prop:greenHedge" then
					table.insert(modules, t)
				elseif t.garden == g and t.key == "prop:streetBench" then
					local fx, fz = TownGeom.front(t.rot)
					T.expect({ t.what, fx * (ox - t.x) + fz * (oz - t.z) > 2 }).toEqual({ t.what, true })
				end
			end
			local seen: { [string]: boolean } = {}
			local stack: { { number } } = { { 0, 0 } }
			local out = false
			while #stack > 0 and not out do
				local s = table.remove(stack) :: { number }
				local key = `{s[1]}:{s[2]}`
				local x, z = ox + s[1] * 0.5, oz + s[2] * 0.5
				if seen[key] then
					continue
				end
				seen[key] = true
				local free = true
				for _, m in modules do
					free = free and GardenKit.boxDist(m.box, m.x, m.z, m.rot, x, z) >= 1
				end
				if not free then
					continue
				end
				if not TownGeom.inPoly(g.poly, x, z) then
					out = true
				end
				for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
					table.insert(stack, { s[1] + d[1], s[2] + d[2] })
				end
			end
			T.expect({ g.id, out }).toEqual({ g.id, true })
		end
	end)
end)
