--!strict
-- The town wall's kit pieces leave no gap (owner 2026-12-16: see-through slits along the wall every few pieces): on
-- every line of the wall the pieces' stone bodies (after the kit stretch), the corner towers, the gatehouses and the
-- water gates cover the whole line, on the real terrain and on level ground.

local T = require("./Test")
local Kit = require("../src/shared/Data/Kit")
local KitPick = require("../src/shared/Logic/KitPick")
local KitSeat = require("../src/shared/Logic/KitSeat")
local Structures = require("../src/shared/Logic/TownGen/Structures")
local Town = require("../src/shared/Data/Town")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city = Town.city

-- the Blender models' boxes (art/zespol/miasto/mur-brama/budzet.txt): wall piece 16.8 long, 23.2 high; miasto R13
-- (art/zespol/miasto/baszty v3): the round tower 47.84 high with a body of radius 7.5, the square one 36.76 high with
-- a body of half side 6.6 (its inscribed circle); the Rabbit Postern (art/zespol/miasto/furtka v3) 31.86 wide with its
-- wall stubs reaching Structures.GATE_HALF from its axis
local WALL_X, WALL_H = 16.8, 23.2
local TOWER = { ["wall:tower"] = { 47.84, 7.5 }, ["wall:towerSquare"] = { 36.76, 6.6 } }
local POSTERN_W = 31.86
local GATE3_W = 40.16 -- miasto R12: the gate tower's box (its wings reach Structures.TOWER_GATE_WING)

-- the radius of a tower's body (the part of the wall's line it covers) in its slot
local function towerReach(slot: any): number
	local t = TOWER[slot.key]
	return t[2] * Kit.slots[slot.key].size * slot.s / t[1]
end
local GAP = 0.1

local function variant(key: string): any
	return Kit.slots[key].city[1]
end

-- covered intervals { from, to } along the line a-b from every Build on it
local function cover(builds: { any }, a: { number }, b: { number }): ({ { number } }, number)
	local dx, dz = b[1] - a[1], b[2] - a[2]
	local len = math.sqrt(dx * dx + dz * dz)
	local ux, uz = dx / len, dz / len
	local out: { { number } } = {}
	local function along(x: number, z: number): (number, number)
		local rx, rz = x - a[1], z - a[2]
		return rx * ux + rz * uz, math.abs(rx * uz - rz * ux)
	end
	for _, bd in builds do
		local t, off = along(bd.at.x, bd.at.z)
		if bd.tag == "wall" and off < 0.5 then
			local r = math.rad(bd.at.rot)
			-- local +X of the build (rot) against the line
			if math.abs(math.cos(r) * ux - math.sin(r) * uz) > 0.999 then
				local slot = bd.bp.kits[1]
				local half: number
				if slot then
					local scale = Kit.slots["wall:segment"].size * slot.s / WALL_H
					local _, body = KitSeat.stretch(slot.x, WALL_X * scale, variant("wall:segment").span)
					half = body / 2
				else
					half = bd.bp.pieces[1].size[1] / 2 -- a water gate: the generator's arch
				end
				table.insert(out, { t - half, t + half })
			end
		elseif bd.tag == "tower" and off < 0.5 then
			local r = towerReach(bd.bp.kits[1])
			table.insert(out, { t - r, t + r })
		elseif bd.tag == "gate" and off < 4 then
			local slot = bd.bp.kits[1]
			-- miasto R12: the gate tower (art miasto.brama-kupiecka v3, 1:1) reaches the wings' outer faces
			local r = if slot.key == "wall:gatetower"
				then Structures.TOWER_GATE_WING * Kit.slots["wall:gatetower"].size * slot.s / GATE3_W
				else Structures.GATE_HALF * Kit.slots["wall:postern"].size * slot.s / POSTERN_W
			table.insert(out, { t - r, t + r })
		end
	end
	table.sort(out, function(p, q)
		return p[1] < q[1]
	end)
	return out, len
end

local function check(ground: Structures.Ground)
	local builds = Structures.walls(city, ground)
	local wall = city.wall
	for i = 1, #wall do
		local a, b = wall[i], wall[i % #wall + 1]
		local spans, len = cover(builds, a, b)
		local reach = 0
		for _, s in spans do
			if s[1] > reach + GAP and reach < len then
				error(`wall line {i}: gap from {reach} to {s[1]} of {len}`)
			end
			reach = math.max(reach, s[2])
		end
		if reach < len - GAP then
			error(`wall line {i}: gap from {reach} to the corner at {len}`)
		end
	end
	-- a piece's outer corner (its body's end beside a tower, half the kit wall's depth out) stays inside the tower
	for _, bd in builds do
		if bd.tag == "tower" then
			local r = towerReach(bd.bp.kits[1])
			local e = Structures.TOWER_INSET - Structures.OVERLAP
			T.expect(math.sqrt(e * e + Structures.KIT_HALF_DEPTH ^ 2) < r).toBe(true)
		end
	end
end

T.describe("Town wall", function()
	T.it("has no gap on the real terrain", function()
		check(function(x: number, z: number): number
			return TownTerrain.heightAt(x, z)
		end)
	end)

	T.it("has no gap on level ground", function()
		check(function(): number
			return 0
		end)
	end)

	T.it("never stretches a piece past the kit's limit", function()
		-- the shortest scale (level ground) and the longest piece with its overlaps
		local scale = Kit.slots["wall:segment"].size * (Structures.WALL_HEIGHT + 3.7) / WALL_H
		local f =
			KitSeat.stretch(Structures.PIECE + 2 * Structures.OVERLAP, WALL_X * scale, variant("wall:segment").span)
		T.expect(f < KitSeat.STRETCH_MAX).toBe(true)
	end)
end)

-- miasto R17 (2026-12-23): the wall's two models (art miasto.mur v2) share the old one's box, and the one with the
-- torch never stands behind stairs or a guard post
T.describe("Wall pieces", function()
	T.it("use both models, the plain one behind stairs and guard posts", function()
		for _, key in { "wall:segment", "wall:segmentPlain" } do
			for _, v in Kit.slots[key].city :: any do
				T.expect({ v.model, v.span, v.sink }).toEqual({ v.model, 16 / 16.8, 0.103 })
				T.expect(v.fallback.model).toBe("city_wall_02")
				T.expect(v.fallback.span).toBe(v.span)
			end
			T.expect(Kit.slots[key].size).toBe(Kit.slots["wall:segment"].size)
		end
		local builds = Structures.walls(city, function(x: number, z: number): number
			return TownTerrain.heightAt(x, z)
		end)
		local seen: { [string]: number } = {}
		for _, bd in builds do
			local slot = bd.bp.kits[1]
			if bd.tag ~= "wall" or not slot then
				continue
			end
			local pick = KitPick.pick(slot.key, "city", bd.at.x, bd.at.z, slot.s) :: any
			seen[pick.variant.model] = (seen[pick.variant.model] or 0) + 1
			if pick.variant.model == "city_wall_04" then
				for _, st in city.wallStairs :: any do
					local d = math.sqrt((st.x - bd.at.x) ^ 2 + (st.z - bd.at.z) ^ 2)
					-- the torch stands about 3 off the piece's middle; the narrowest thing (a guard post) is 7.5 to a side
					T.expect(d > 10.5).toBe(true)
				end
			end
		end
		T.expect((seen.city_wall_03 or 0) > (seen.city_wall_04 or 0)).toBe(true)
		T.expect((seen.city_wall_04 or 0) > 0).toBe(true)
	end)
end)

-- miasto R12 (2026-12-22): the gate tower (art miasto.brama-kupiecka v3) at every gate but the Rabbit Postern, its
-- 14 x 14 passage clear of every colliding piece; miasto R13: the Rabbit Postern (art miasto.furtka v3) with its
-- 12 x 14.2 passage clear
T.describe("Gate towers", function()
	T.it("stand at every gate, the Rabbit Postern its own, with their passage open", function()
		local builds = Structures.walls(city, function(): number
			return 0
		end)
		local seen = 0
		for _, bd in builds do
			if bd.tag ~= "gate" then
				continue
			end
			seen += 1
			local slot = bd.bp.kits[1]
			local id = bd.gate.id
			T.expect({ id, slot.key }).toEqual({ id, if id == "southeast" then "wall:postern" else "wall:gatetower" })
			T.expect(slot.s).toBe(34)
			-- the passage: half its width, its height, its depth (local z) from the outer mouth to the inner
			local half, high, z0, z1 = 7, 14, -9, 7
			if slot.key == "wall:postern" then
				half, high, z0, z1 = Structures.POSTERN_PASSAGE / 2, 14.2, -4.5, 4
			end
			for _, p in bd.bp.pieces do
				if p.col and p.s == "box" and p.tag ~= "barrier" and p.r[1] > 0.999 and p.r[5] > 0.999 then
					-- an upright box (the arch's spandrels are wedges): its extent along x, y (up), z
					local hx, hy, hz = p.size[1] / 2, p.size[2] / 2, p.size[3] / 2
					local inPassage = math.abs(p.p[1]) - hx < half - 0.01
						and p.p[2] - hy < slot.p[2] + high - 0.01
						and p.p[2] + hy > slot.p[2] + 0.2
						and p.p[3] - hz < z1
						and p.p[3] + hz > z0
					T.expect({ id, p.p[1], p.p[2], p.p[3], inPassage }).toEqual({ id, p.p[1], p.p[2], p.p[3], false })
				end
			end
		end
		T.expect(seen).toBe(#city.gates)
	end)
end)

-- miasto R13 (2026-12-22): the corner towers of art miasto.baszty v3, the round and the square one in turn along the
-- wall, each with its field side (local -Z) out of the city
T.describe("Corner towers", function()
	T.it("alternate round and square and face out of the city", function()
		local builds = Structures.walls(city, function(): number
			return 0
		end)
		local keys: { string } = {}
		for _, bd in builds do
			if bd.tag ~= "tower" then
				continue
			end
			table.insert(keys, bd.bp.kits[1].key)
			-- local -Z of the build's turn: (-sin, -cos) of rot
			local r = math.rad(bd.at.rot)
			local fx, fz = -math.sin(r), -math.cos(r)
			local outer = TownGeom.inPoly(city.wall, bd.at.x + fx * 12, bd.at.z + fz * 12)
			local inner = TownGeom.inPoly(city.wall, bd.at.x - fx * 12, bd.at.z - fz * 12)
			T.expect({ bd.at.x, outer, inner }).toEqual({ bd.at.x, false, true })
		end
		T.expect(#keys >= 4).toBe(true)
		for i, key in keys do
			T.expect(key).toBe(if i % 2 == 0 then "wall:towerSquare" else "wall:tower")
		end
	end)
end)
