--!strict
-- miasto R22 (2026-12-23, art/zespol/miasto/ogrody-zamkowe v3): the formal gardens stay open round their benches, bushes
-- and middle things, the vineyards' rows stretch little and leave their aisles, the herb gardens hold at most eight beds,
-- and every solid body is the art's (WPISY) inside its model.

local Fill = require("../src/shared/Logic/TownGen/Fill")
local Furniture = require("../src/shared/Logic/TownGen/Furniture")
local GardenKit = require("../src/shared/Logic/TownGen/GardenKit")
local Gardens = require("../src/shared/Logic/TownGen/Gardens")
local Kit = require("../src/shared/Data/Kit")
local KitCollision = require("../src/shared/Logic/KitCollision")
local Parterre = require("../src/shared/Logic/TownGen/Parterre")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city = Town.city
type Thing = { box: { number }, x: number, z: number, rot: number, key: string, slot: any }

-- the solid things of every garden
local by: { [string]: { Thing } } = {}
for _, b in Gardens.all(city, TownTerrain.heightAt) do
	local id = string.match(b.name, "g%d+")
	if b.tag == "garden" or not id then
		continue
	end
	by[id] = by[id] or {}
	for _, slot in b.bp.kits do
		local box: { number }? = nil
		if slot.key == "prop:greenHedge" or slot.key == "prop:greenVinerow" then
			local half = (slot.x :: number) / 2
			box = { -half, half, -0.9, 0.9 }
		elseif slot.key == "prop:streetBench" then
			box = Furniture.KINDS.bench.box
		end
		for kind, own in Parterre.KINDS do
			if slot.key == Parterre.key(kind) then
				box = own
			end
		end
		if box then
			table.insert(by[id], {
				box = box,
				x = b.at.x + slot.p[1],
				z = b.at.z + slot.p[3],
				rot = b.at.rot + (slot.ry or 0),
				key = slot.key,
				slot = slot,
			})
		end
	end
end

T.describe("Castle gardens (miasto R22)", function()
	T.it("let a body 2 wide walk from every bench and the middle thing out of the garden", function()
		for _, g in city.gardens do
			local things = by[g.id]
			if g.kind ~= "formal" or not things then
				continue
			end
			local x1, z1 = Fill.innerPoint(g.poly)
			local function free(x: number, z: number): boolean
				for _, t in things do
					if GardenKit.boxDist(t.box, t.x, t.z, t.rot, x, z) < 1 then
						return false
					end
				end
				return true
			end
			-- everything reachable from outside the plot, on a half-stud grid
			local seen: { [string]: boolean } = {}
			local stack: { { number } } = {}
			local reach = 0
			for _, p in g.poly do
				reach = math.max(reach, math.abs(p[1] - x1), math.abs(p[2] - z1))
			end
			local n = math.ceil(reach * 2) + 4
			table.insert(stack, { n, n })
			while #stack > 0 do
				local s = table.remove(stack) :: { number }
				local key = `{s[1]}:{s[2]}`
				if seen[key] or math.abs(s[1]) > n or math.abs(s[2]) > n or not free(x1 + s[1] / 2, z1 + s[2] / 2) then
					continue
				end
				seen[key] = true
				for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
					table.insert(stack, { s[1] + d[1], s[2] + d[2] })
				end
			end
			for _, t in things do
				-- (a bush may stand in a corner)
				if t.key == "prop:greenHedge" or string.find(t.key, "Topiary") then
					continue
				end
				local near = false
				for i = -n, n do
					for j = -n, n do
						local d = GardenKit.boxDist(t.box, t.x, t.z, t.rot, x1 + i / 2, z1 + j / 2)
						near = near or (d < 1.8 and seen[`{i}:{j}`] == true)
					end
				end
				T.expect({ g.id, t.key, near }).toEqual({ g.id, t.key, true })
			end
		end
	end)

	T.it("stretch the vine rows by 25% at most and keep an aisle between them", function()
		for _, g in city.gardens do
			if g.kind ~= "vineyard" then
				continue
			end
			for i, t in by[g.id] do
				local f = (t.slot.x :: number) / Parterre.VINE
				T.expect(f >= 0.75 and f <= Parterre.VINE_MOST + 0.06).toBe(true)
				for j, other in by[g.id] do
					if i < j then
						-- in one row (their ends meet) or a whole aisle apart
						local dx, dz = other.x - t.x, other.z - t.z
						local r = math.rad(t.rot)
						local across = math.abs(dx * math.sin(r) + dz * math.cos(r))
						T.expect(across < 0.3 or across - 2 * Parterre.VINE_HALF >= 2.2).toBe(true)
					end
				end
			end
		end
	end)

	T.it("put at most eight beds into a herb garden", function()
		local beds = 0
		for _, g in city.gardens do
			if g.kind == "herbs" then
				local n = #(by[g.id] or {})
				T.expect(n <= Gardens.HERB_BEDS).toBe(true)
				beds += n
			end
		end
		T.expect(beds >= 20).toBe(true)
	end)

	T.it("collide as the generator's plain bodies inside the models", function()
		for kind, box in Parterre.KINDS do
			local bp = Parterre.build({ id = "t", kind = kind, x = 0, z = 0, rot = 0 }, 1, function(): number
				return 0
			end).bp
			local slot = bp.kits[1]
			T.expect(KitCollision.modelCollides(slot.key)).toBe(false)
			local entry = Kit.slots[slot.key]
			local solid = 0
			for _, p in bp.pieces do
				if p.col and p.lod == "shell" then
					solid += 1
					T.expect(p.size[1] / 2 <= box[2] and p.size[3] / 2 <= box[4]).toBe(true)
					T.expect(p.p[2] + p.size[2] / 2 <= entry.size).toBe(true)
				end
			end
			T.expect(solid >= 1).toBe(true)
		end
	end)
end)
