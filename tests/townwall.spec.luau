--!strict
-- The town wall's kit pieces leave no gap (owner 2026-12-16: see-through slits along the wall every few pieces): on
-- every line of the wall the pieces' stone bodies (after the kit stretch), the corner towers, the gatehouses and the
-- water gates cover the whole line, on the real terrain and on level ground.

local T = require("./Test")
local Kit = require("../src/shared/Data/Kit")
local KitSeat = require("../src/shared/Logic/KitSeat")
local Structures = require("../src/shared/Logic/TownGen/Structures")
local Town = require("../src/shared/Data/Town")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city = Town.city

-- the Blender models' boxes (art/zespol/miasto/mur-brama/budzet.txt): wall piece 16.8 long, 23.2 high; the round
-- tower 42.1 high with a body of radius 7.5; the barbican 46.3 wide with its towers reaching 20 from its axis
local WALL_X, WALL_H = 16.8, 23.2
local TOWER_H, TOWER_R = 42.1, 7.5
local GATE_W, GATE_REACH = 46.3, 20
local GATE3_W = 40.16 -- miasto R12: the gate tower's box (its wings reach Structures.TOWER_GATE_WING)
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
			local slot = bd.bp.kits[1]
			local r = TOWER_R * Kit.slots["wall:tower"].size * slot.s / TOWER_H
			table.insert(out, { t - r, t + r })
		elseif bd.tag == "gate" and off < 4 then
			local slot = bd.bp.kits[1]
			-- miasto R12: the gate tower (art miasto.brama-kupiecka v3, 1:1) reaches the wings' outer faces
			local r = if slot.key == "wall:gatetower"
				then Structures.TOWER_GATE_WING * Kit.slots["wall:gatetower"].size * slot.s / GATE3_W
				else GATE_REACH * Kit.slots["wall:gate"].size * slot.s / GATE_W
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
			local r = TOWER_R * Kit.slots["wall:tower"].size * bd.bp.kits[1].s / TOWER_H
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

-- miasto R12 (2026-12-22): the gate tower (art miasto.brama-kupiecka v3) at every gate but the Rabbit Postern, its
-- 14 x 14 passage clear of every colliding piece, the Postern keeping the old gatehouse
T.describe("Gate towers", function()
	T.it("stand at every gate but the Rabbit Postern with their passage open", function()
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
			T.expect({ id, slot.key }).toEqual({ id, if id == "southeast" then "wall:gate" else "wall:gatetower" })
			if slot.key == "wall:gatetower" then
				T.expect(slot.s).toBe(34)
				for _, p in bd.bp.pieces do
					if p.col and p.s == "box" and p.tag ~= "barrier" and p.r[1] > 0.999 and p.r[5] > 0.999 then
						-- an upright box (the arch's spandrels are wedges): its extent along x, y (up), z
						local hx, hy, hz = p.size[1] / 2, p.size[2] / 2, p.size[3] / 2
						local inPassage = math.abs(p.p[1]) - hx < 7 - 0.01
							and p.p[2] - hy < slot.p[2] + 14 - 0.01
							and p.p[2] + hy > slot.p[2] + 0.2
							and p.p[3] - hz < 7
							and p.p[3] + hz > -9
						T.expect({ id, p.p[1], p.p[2], p.p[3], inPassage })
							.toEqual({ id, p.p[1], p.p[2], p.p[3], false })
					end
				end
			end
		end
		T.expect(seen).toBe(#city.gates)
	end)
end)
