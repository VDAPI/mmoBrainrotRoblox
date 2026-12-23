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

-- miasto R18 (2026-12-23, art/zespol/miasto/mur-oporowy v3): the terraces' retaining walls
T.describe("Retaining walls (miasto R18)", function()
	local function ground(x: number, z: number): number
		return TownTerrain.heightAt(x, z)
	end
	local walls: { [string]: any } = {}
	local plan = {}
	for _, w in city.retaining do
		walls[w.id] = w
		local len = math.sqrt((w.b[1] - w.a[1]) ^ 2 + (w.b[2] - w.a[2]) ^ 2)
		if len >= 0.5 then
			table.insert(plan, { w = w, len = len })
		end
	end
	local builds = Structures.retaining(city, ground)
	local posts = Structures.retainPosts(city, ground)

	T.it("covers every piece's whole length with its models, none sticking out past it", function()
		local plain = 0
		for i, item in plan do
			local bd = builds[i]
			if item.w.kind == "cliff" then
				T.expect(#bd.bp.kits).toBe(0)
				continue
			end
			if #bd.bp.kits == 0 then
				-- too short for a model: the generator's box over the whole length
				plain += 1
				T.expect(item.len < 5).toBe(true)
				T.expect(bd.bp.pieces[1].size[1] >= item.len).toBe(true)
				continue
			end
			local reach = -item.len / 2
			for _, slot in bd.bp.kits do
				local size, kind = string.match(slot.key, "^retain:(%l+)(%u%l+)$")
				local height = ({ low = 8, mid = 12, high = 18 } :: any)[size]
				local v = variant(slot.key)
				local length = (if kind == "Long" then 22 else 9) * slot.s / height
				local _, body = KitSeat.stretch(slot.x, length, v.span)
				T.expect(slot.p[1] - body / 2 <= reach + 0.01).toBe(true)
				T.expect(slot.p[1] - body / 2 >= -item.len / 2 - 0.75).toBe(true)
				reach = slot.p[1] + body / 2
				-- the coping on the generator's cap (3 studs over the terrace), the foot on the plan's bottom
				T.expect(slot.p[2]).toBe(item.w.bottom)
				T.expect(math.abs(slot.p[2] + slot.s - item.w.top - Structures.RETAIN_CAP) < 0.01).toBe(true)
			end
			T.expect(reach >= item.len / 2 - 0.01 and reach <= item.len / 2 + 0.75).toBe(true)
		end
		T.expect(plain).toBe(8)
	end)

	T.it("turns every front to the low side and closes every back with a lining under the coping", function()
		for i, item in plan do
			local bd = builds[i]
			local r = math.rad(bd.at.rot)
			local nx, nz = -math.sin(r), -math.cos(r)
			for _, d in { 4, 6 } do
				local low = ground(bd.at.x + nx * d, bd.at.z + nz * d)
				T.expect({ item.w.id, low < ground(bd.at.x - nx * d, bd.at.z - nz * d) }).toEqual({ item.w.id, true })
			end
			if #bd.bp.kits > 0 then
				local lining = bd.bp.pieces[#bd.bp.pieces]
				T.expect({ lining.k, lining.lod, lining.col }).toEqual({ nil, "shell", false })
				-- behind the front, inside the box and the cap that stand before the import
				T.expect(lining.p[3] > 0 and lining.p[3] + lining.size[3] / 2 < 1.25).toBe(true)
				local top = lining.p[2] + lining.size[2] / 2
				T.expect(top > item.w.top - 0.1 and top < item.w.top + 0.5).toBe(true)
			end
		end
	end)

	T.it("steps walls that meet apart, so that their overlapping faces do not flicker", function()
		local steps = Structures.retainSteps(city)
		local met = 0
		for i, item in plan do
			local v = item.w
			if v.kind ~= "cliff" then
				T.expect(steps[v.id] >= 0 and steps[v.id] <= 3 * Structures.RETAIN_STEP).toBe(true)
				T.expect(builds[i].at.y).toBe(-steps[v.id])
				for j = i + 1, #plan do
					local w = plan[j].w
					if w.kind ~= "cliff" and v.b[1] == w.a[1] and v.b[2] == w.a[2] then
						met += 1
						T.expect({ v.id, w.id, steps[v.id] ~= steps[w.id] }).toEqual({ v.id, w.id, true })
					end
				end
			end
		end
		T.expect(met > 60).toBe(true)
	end)

	T.it("stands posts only in square corners, their bonded sides to the low sides, off the ways", function()
		T.expect(#posts).toBe(6)
		T.expect(#builds).toBe(#plan + #posts)
		for i, p in posts do
			local bd = builds[#plan + i]
			T.expect({ bd.at.x, bd.at.z, bd.bp.kits[1].key }).toEqual({ p.x, p.z, "retain:midPost" })
			local v, w = walls[p.walls[1]], walls[p.walls[2]]
			local function dir(q: any): (number, number)
				local dx, dz = q.b[1] - q.a[1], q.b[2] - q.a[2]
				local len = math.sqrt(dx * dx + dz * dz)
				return dx / len, dz / len
			end
			local ax, az = dir(v)
			local bx, bz = dir(w)
			T.expect(math.abs(ax * bx + az * bz) < 0.27).toBe(true)
			T.expect(p.top).toBe(math.max(v.top, w.top))
			for _, q in { v, w } do
				local d = math.min(
					math.sqrt((q.a[1] - p.x) ^ 2 + (q.a[2] - p.z) ^ 2),
					math.sqrt((q.b[1] - p.x) ^ 2 + (q.b[2] - p.z) ^ 2)
				)
				T.expect(d < 2.6).toBe(true)
				-- the wall's low side is the post's -Z or -X
				local qx, qz = dir(q)
				local mx, mz = (q.a[1] + q.b[1]) / 2, (q.a[2] + q.b[2]) / 2
				local nx, nz = qz, -qx
				if ground(mx + nx * 4, mz + nz * 4) > ground(mx - nx * 4, mz - nz * 4) then
					nx, nz = -nx, -nz
				end
				local r = math.rad(p.rot)
				local front = math.max(-math.sin(r) * nx - math.cos(r) * nz, -math.cos(r) * nx + math.sin(r) * nz)
				T.expect(front > 0.95).toBe(true)
			end
			-- off the roadways, the lamps, the street furniture and the NPCs
			local half = Structures.POST_HALF * 14 / 12
			for _, c in TownGeom.rect(p.x, p.z, 2 * half, 2 * half, p.rot) do
				T.expect(Structures.onWay(city, c[1], c[2])).toBe(false)
			end
			local function clear(what: string, x: number, z: number, d: number)
				T.expect({ what, (x - p.x) ^ 2 + (z - p.z) ^ 2 > d * d }).toEqual({ what, true })
			end
			for _, l in city.lamps do
				clear(l.id, l.x, l.z, half + 1)
			end
			for _, f in city.furniture or {} do
				clear(f.id, f.x, f.z, half + 3)
			end
			for id, spot in Town.allNpcSpots() do
				clear(id, spot.x, spot.z, half + 2)
			end
		end
	end)
end)
