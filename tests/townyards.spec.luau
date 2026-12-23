--!strict
-- miasto R23 (2026-12-23, art/zespol/miasto/podworka and kwiaty-glazy v3): the fences' two looks take turns and their posts
-- stand where a fence ends or breaks, once; the boulders' collision is the ball or the boxes of the model, never both,
-- and turns with the model; reeds and lilies stand in shallow water off everything else.

local Blueprint = require("../src/shared/Logic/TownGen/Blueprint")
local Kit = require("../src/shared/Data/Kit")
local KitCollision = require("../src/shared/Logic/KitCollision")
local KitSeat = require("../src/shared/Logic/KitSeat")
local Parts = require("../src/shared/Logic/TownGen/Parts")
local Props = require("../src/shared/Logic/TownGen/Props")
local Quays = require("../src/shared/Logic/TownGen/Quays")
local Shore = require("../src/shared/Logic/TownGen/Shore")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city: any = Town.city
local WATER = TownTerrain.WATER_LEVEL

local function flat(_x: number, _z: number): number
	return 0
end

-- the slots of a fence: spans { key, x, z, length }, posts { x, z }
local function read(bp: Blueprint.Blueprint): ({ { any } }, { { number } })
	local spans, posts = {}, {}
	for _, s in bp.kits do
		if s.key == "prop:fencePost" then
			table.insert(posts, { s.p[1], s.p[3] })
		else
			table.insert(spans, { s.key, s.p[1], s.p[3], s.x or 0 })
		end
	end
	return spans, posts
end

T.describe("The city's fences (miasto R23)", function()
	T.it("take the two looks in turn along the whole fence", function()
		local bp = Blueprint.new(1)
		Parts.fences(bp, "wattle", flat, { { 0, 0, 21, 0 }, { 21, 0, 21, 14 }, { 21, 14, 0, 14 }, { 0, 14, 0, 0 } })
		local spans, posts = read(bp)
		T.expect(#spans).toBe(10)
		for i, s in spans do
			T.expect(s[1]).toBe(if i % 2 == 1 then "prop:fenceWattle" else "prop:fenceWattleB")
			local model = Kit.slots[s[1]].city[1]
			T.expect(model.model).toBe(if i % 2 == 1 then "city_fencewattle_04" else "city_fencewattle_04b")
			T.expect(model.fallback.model).toBe("common_fencewattle_01")
			-- the 5.4-stud model reaches both ends of its span
			local _, body = KitSeat.stretch(s[4], 5.4)
			T.expect(math.abs(body - s[4]) < 1e-6).toBe(true)
		end
		-- every corner's post is the next side's first span's
		T.expect(posts).toEqual({})
	end)

	T.it("end with a post at a gate, before a bank and before a kept circle, once", function()
		local bp = Blueprint.new(1)
		Parts.fences(bp, "rail", flat, { { 0, 0, 8, 0 }, { 12, 0, 20, 0 }, { 20, 0, 0, 0.5 } })
		local _, posts = read(bp)
		T.expect(posts).toEqual({ { 8, 0 }, { 0, 0.5 } })

		local function bank(x: number, _z: number): number
			return 10 * math.clamp((x - 8) / 4, 0, 1)
		end
		bp = Blueprint.new(1)
		Parts.fences(bp, "rail", bank, { { 0, 0, 20, 0 } })
		local spans
		spans, posts = read(bp)
		T.expect(#spans).toBe(4)
		T.expect(posts).toEqual({ { 8, 0 }, { 20, 0 } })

		-- a circle over the middle: no span reaches into it
		bp = Blueprint.new(1)
		Parts.fences(bp, "rail", flat, { { 0, 0, 24, 0 } }, { { 14, 0, 3 } })
		spans, posts = read(bp)
		for _, s in spans do
			T.expect(math.abs(s[2] - 14) > 3 and math.abs(s[2] + s[4] / 2 - 14) > 3).toBe(true)
		end
		T.expect(posts).toEqual({ { 8, 0 }, { 24, 0 } })
	end)

	T.it("leave the later random draws of the garden as they were", function()
		local function hills(x: number, z: number): number
			return 3 * math.sin(x / 5) + 2 * math.cos(z / 3)
		end
		local sides = { { 0, 0, 30, 0 }, { 30, 0, 30, 9 }, { 30, 9, 0, 0 } }
		for _, kind in { "rail", "wattle", "picket" } do
			local old, new = Blueprint.new(77), Blueprint.new(77)
			for _, s in sides do
				Parts.fence(old, s[1], hills(s[1], s[2]), s[2], s[3], hills(s[3], s[4]), s[4], kind, hills)
			end
			Parts.fences(new, kind, hills, sides, { { 10, 0, 4 } })
			T.expect(new.rng:nextUint()).toBe(old.rng:nextUint())
		end
	end)
end)

local boulders = {}
for _, b in Props.all(city, TownTerrain.heightAt) do
	if string.match(b.name, "^Boulder_") then
		table.insert(boulders, b)
	end
end

-- Top corner and axis-aligned box of a piece, in the Build's frame.
local function boxOf(piece: any): KitCollision.Box
	return KitCollision.aabb(piece.p, piece.r, { piece.size[1] / 2, piece.size[2] / 2, piece.size[3] / 2 })
end

T.describe("The pond's boulders (miasto R23)", function()
	T.it("collide as the ball without the model and as its boxes with it", function()
		T.expect(#boulders).toBe(9)
		T.expect(KitCollision.modelCollides("prop:boulderA")).toBe(false)
		local last = ""
		for _, b in boulders do
			local slot = b.bp.kits[1]
			T.expect(#b.bp.kits).toBe(1)
			T.expect(slot.key ~= last and Kit.slots[slot.key] ~= nil and slot.lod == "shell").toBe(true)
			last = slot.key
			-- the slot stands on the water's level
			T.expect(math.abs(b.at.y + slot.p[2] - WATER) < 1e-6).toBe(true)
			local plain, model = 0, 0
			for _, p in b.bp.pieces do
				T.expect(p.k).toBe(1)
				if p.col then
					T.expect(p.lod).toBe("shell")
					if p.only == "plain" then
						plain += 1
					elseif p.only == "model" then
						model += 1
						-- the top over the water, not over the model's (a corner may stand out of a slanted face)
						local top = boxOf(p).max[2] - slot.p[2]
						T.expect(top > 0.2 and top < 4.2 * slot.s).toBe(true)
					end
				end
			end
			T.expect(plain).toBe(1)
			T.expect(model).toBe(#Props.BOULDER_BOXES[string.sub(slot.key, -1)])
		end
	end)

	T.it("turn their boxes with the model", function()
		for _, b in boulders do
			local slot = b.bp.kits[1]
			local boxes = Props.BOULDER_BOXES[string.sub(slot.key, -1)]
			local r = math.rad(slot.ry or 0)
			local c, s = math.cos(r), math.sin(r)
			local i = 0
			for _, p in b.bp.pieces do
				if p.only == "model" then
					i += 1
					local q = boxes[i]
					local x, z = q[4] * slot.s, q[6] * slot.s
					local want = { x * c + z * s, slot.p[2] + q[5] * slot.s, -x * s + z * c }
					for a = 1, 3 do
						T.expect(math.abs(p.p[a] - want[a]) < 1e-6).toBe(true)
						T.expect(math.abs(p.size[a] - q[a] * slot.s) < 1e-6).toBe(true)
					end
				end
			end
		end
	end)
end)

T.describe("The reeds and lilies (miasto R23)", function()
	T.it("stand in shallow water, off quays, bridges and boulders", function()
		local reeds, lilies = 0, 0
		for _, b in Shore.all(city, TownTerrain.heightAt) do
			T.expect(#b.bp.pieces).toBe(0)
			for _, slot in b.bp.kits do
				local x, z = b.at.x + slot.p[1], b.at.z + slot.p[3]
				local bed = TownTerrain.heightAt(x, z) - WATER
				T.expect(Kit.NEAR[slot.key]).toBe(true)
				if slot.key == "prop:reeds" then
					reeds += 1
					-- in the water, the roots (2.2 deep) in the bed
					T.expect(bed < -0.5 and bed > -2.2 * slot.s).toBe(true)
				else
					lilies += 1
					T.expect(bed < -2).toBe(true)
				end
				for _, q in city.quays do
					for _, p in q.parts do
						local qx, qz = Quays.point(q, p.x, p.z)
						T.expect((qx - x) ^ 2 + (qz - z) ^ 2 > 64).toBe(true)
					end
				end
				for _, m in city.boulders do
					T.expect((m[1] - x) ^ 2 + (m[2] - z) ^ 2 > (m[3] * 1.4 + 2) ^ 2).toBe(true)
				end
				for _, bridge in city.bridges do
					local r = math.rad(bridge.rot)
					local dx, dz = x - bridge.x, z - bridge.z
					local across = math.abs(dx * math.cos(r) - dz * math.sin(r))
					local along = math.abs(dx * math.sin(r) + dz * math.cos(r))
					T.expect(across > bridge.w / 2 + 6 or along > bridge.len / 2 + 6).toBe(true)
				end
			end
		end
		T.expect(reeds >= 25 and reeds <= 35).toBe(true)
		T.expect(lilies >= 8 and lilies <= 13).toBe(true)
	end)
end)
