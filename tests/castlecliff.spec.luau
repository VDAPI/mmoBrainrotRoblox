--!strict
-- miasto R22 (2026-12-23, art/zespol/miasto/skala-zamkowa v3): the castle rock's cliffs. The plan's ten pieces are four
-- straight runs of 9 modules, a buttress stands on the bend and on every free end, the collision is smooth, and nothing
-- of the city stands in the rock.

local T = require("./Test")
local Kit = require("../src/shared/Data/Kit")
local KitCollision = require("../src/shared/Logic/KitCollision")
local KitSeat = require("../src/shared/Logic/KitSeat")
local Structures = require("../src/shared/Logic/TownGen/Structures")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city = Town.city
local function ground(x: number, z: number): number
	return TownTerrain.heightAt(x, z)
end

local runs = Structures.cliffRuns(city)
local posts = Structures.cliffPosts(city, ground)
local cliffs, buttresses = {}, {}
for _, b in Structures.retaining(city, ground) do
	if b.name == "Cliff" then
		table.insert(cliffs, b)
	elseif b.name == "CliffPost" then
		table.insert(buttresses, b)
	end
end

-- (x, z) in the frame of `at`: along its local X and out to its front (local -Z)
local function into(at: any, x: number, z: number): (number, number)
	local r = math.rad(at.rot)
	local dx, dz = x - at.x, z - at.z
	return dx * math.cos(r) - dz * math.sin(r), -(dx * math.sin(r) + dz * math.cos(r))
end

T.describe("Castle rock (miasto R22)", function()
	T.it("joins the plan's pieces into four runs of modules in the art's order", function()
		local names, count = {}, 0
		for i, b in cliffs do
			local keys = {}
			for _, slot in b.bp.kits do
				table.insert(keys, string.sub(slot.key, 7))
				local entry = Kit.slots[slot.key]
				local v = (entry :: any).city[1]
				-- 1:1 in height: z 0 on the plan's bottom, the coping's top on its top
				T.expect({ slot.s, slot.p[2] }).toEqual({ 1, runs[i].bottom })
				local top = slot.p[2] + entry.size * (1 - v.sink)
				T.expect(top >= runs[i].top - 0.01 and top < runs[i].top + 0.11).toBe(true)
				-- squeezed by 30%, stretched by 15% at most, side by side
				local f = KitSeat.stretch(slot.x, 28.324, v.span)
				T.expect(f >= 0.7 and f <= 1.15).toBe(true)
				count += 1
			end
			local r = math.rad(b.at.rot)
			local dx, dz = runs[i].b[1] - runs[i].a[1], runs[i].b[2] - runs[i].a[2]
			local along = dx * math.cos(r) - dz * math.sin(r) > 0
			local text = table.concat(keys)
			table.insert(names, if along then text else string.reverse(text))
			T.expect(math.abs(#keys * b.bp.kits[1].x - runs[i].len) < 0.01).toBe(true)
			-- the front to the low side
			local fx, fz = TownGeom.front(b.at.rot)
			T.expect(ground(b.at.x + fx * 4, b.at.z + fz * 4) < ground(b.at.x - fx * 4, b.at.z - fz * 4) - 8).toBe(true)
		end
		T.expect(names).toEqual({ "ab", "ab", "ab", "aba" })
		T.expect(count).toBe(9)
	end)

	T.it("closes the bend and every free end with a buttress", function()
		T.expect({ #posts, #buttresses }).toEqual({ 7, 7 })
		local bends = 0
		for _, p in posts do
			local near = 0
			for i, run in runs do
				for _, e in { run.a, run.b } do
					if (e[1] - p.x) ^ 2 + (e[2] - p.z) ^ 2 < 1.5 then
						near += 1
						-- turned with the run, on the bend by half of its 41 degrees
						local off = math.abs((p.rot - cliffs[i].at.rot + 180) % 360 - 180)
						T.expect(off < 0.01 or math.abs(off - 20.7) < 0.5).toBe(true)
					end
				end
			end
			T.expect(near >= 1).toBe(true)
			bends += if near == 2 then 1 else 0
		end
		T.expect(bends).toBe(1)
	end)

	T.it("collides as two plain boxes a run, up to the rock's face, with a lining behind the open backs", function()
		T.expect(KitCollision.modelCollides("cliff:a")).toBe(false)
		for _, b in { table.unpack(cliffs), table.unpack(buttresses) } do
			local solid = 0
			for _, p in b.bp.pieces do
				if p.col then
					solid += 1
					T.expect({ p.s, p.tag, p.k, p.t }).toEqual({ "box", "barrier", nil, 1 })
				end
			end
			T.expect(solid).toBe(2)
		end
		for i, b in cliffs do
			local width, lining = 0, false
			for _, p in b.bp.pieces do
				if p.col then
					width = p.size[1]
				elseif not p.k then
					-- behind the faces, inside the plain rock, up to the parapet's foot
					lining = p.p[3] - p.size[3] / 2 >= -1.2 and p.p[3] + p.size[3] / 2 < 1.5
					T.expect(p.p[2] + p.size[2] / 2).toBe(runs[i].top - Structures.CLIFF_LEDGE)
				end
			end
			T.expect(math.abs(width - runs[i].len) < 0.01 and lining).toBe(true)
		end
	end)

	T.it("stands clear of the city: ways, people, furniture, buildings, the terraces' walls", function()
		local frames = {}
		for i, b in cliffs do
			table.insert(frames, { at = b.at, half = runs[i].len / 2 })
		end
		for _, b in buttresses do
			table.insert(frames, { at = b.at, half = 3.85 })
		end
		-- the least distance of a point from any rock's outline (0 inside)
		local function near(x: number, z: number): number
			local best = math.huge
			for _, f in frames do
				local u, v = into(f.at, x, z)
				local du, dv = math.max(math.abs(u) - f.half, 0), math.max(v - 4.45, -1.55 - v, 0)
				best = math.min(best, math.sqrt(du * du + dv * dv))
			end
			return best
		end
		for id, spot in Town.allNpcSpots() do
			T.expect({ id, near(spot.x, spot.z) > 2 }).toEqual({ id, true })
		end
		for _, f in frames do
			for u = -f.half, f.half, 0.5 do
				for _, v in { -1.5, 0, 2, 4.45 } do
					local r = math.rad(f.at.rot)
					local x, z = f.at.x + u * math.cos(r) - v * math.sin(r), f.at.z - u * math.sin(r) - v * math.cos(r)
					T.expect(Structures.onWay(city, x, z)).toBe(false)
				end
			end
		end
		for _, b in TownGen.all(city, ground) do
			if
				b.tag == "wall"
				or string.sub(b.name, 1, 5) == "Cliff"
				or (b.at.x + 340) ^ 2 + (b.at.z + 200) ^ 2 > 220 * 220
			then
				continue
			end
			local r = math.rad(b.at.rot)
			for _, p in b.bp.pieces do
				local x = b.at.x + p.p[1] * math.cos(r) + p.p[3] * math.sin(r)
				local z = b.at.z - p.p[1] * math.sin(r) + p.p[3] * math.cos(r)
				local low, high = b.at.y + p.p[2] - p.size[2] / 2, b.at.y + p.p[2] + p.size[2] / 2
				if high > 14 and low < 32 and near(x, z) <= math.min(p.size[1], p.size[3]) / 2 - 0.05 then
					error(`{b.name} {p.s} {x} {low}..{high} {z} stands in the castle rock`)
				end
			end
		end
	end)
end)
