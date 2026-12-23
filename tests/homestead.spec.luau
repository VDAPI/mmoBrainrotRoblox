--!strict
-- miasto R22 (2026-12-23, art/zespol/miasto/gospodarstwo v3): the farms' barn, the Forge's wheel and the alchemists'
-- cauldron: their slots, their smooth collision, and free ground round them.

local T = require("./Test")
local CauldronShape = require("../src/shared/Logic/CauldronShape")
local Experiments = require("../src/shared/Data/Experiments")
local Kit = require("../src/shared/Data/Kit")
local KitCollision = require("../src/shared/Logic/KitCollision")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city = Town.city
local all: { any } = TownGen.all(city, TownTerrain.heightAt) :: any

type Rect = { x: number, z: number, hw: number, hd: number, rot: number }

local function toWorld(at: any, x: number, z: number): (number, number)
	local r = math.rad(at.rot)
	return at.x + x * math.cos(r) + z * math.sin(r), at.z - x * math.sin(r) + z * math.cos(r)
end
-- a world point in the frame of `at`
local function into(at: any, x: number, z: number): (number, number)
	local r = math.rad(at.rot)
	local dx, dz = x - at.x, z - at.z
	return dx * math.cos(r) - dz * math.sin(r), dx * math.sin(r) + dz * math.cos(r)
end
-- the distance of a world point from a rectangle (0 inside)
local function off(q: Rect, x: number, z: number): number
	local u, v = into(q, x, z)
	return math.sqrt(math.max(math.abs(u) - q.hw, 0) ^ 2 + math.max(math.abs(v) - q.hd, 0) ^ 2)
end

-- the box of a slot's model in the frame of its Build (1:1, not turned in it)
local function modelBox(key: string, size: { number }): KitCollision.Box
	local entry = (Kit.slots :: any)[key]
	local v = entry.city[1]
	local x, z = v.anchor[1], v.anchor[2]
	local bottom = -v.sink * entry.size
	return {
		min = { x - size[1] / 2, bottom, z - size[2] / 2 },
		max = { x + size[1] / 2, bottom + entry.size, z + size[2] / 2 },
	}
end

T.describe("City homestead (miasto R22)", function()
	local barns, yards, houses = {}, {}, {}
	for _, b in all do
		if b.name == "Barn" then
			table.insert(barns, b)
		elseif string.sub(b.name, 1, 8) == "Farmyard" then
			table.insert(yards, b)
		elseif string.sub(b.name, 1, 9) == "Farmhouse" then
			table.insert(houses, b)
		end
	end

	T.it("gives every farm the barn's model and the cottage, with smooth walls and a roof to stand on", function()
		T.expect({ #barns, #yards, #houses }).toEqual({ 4, 4, 4 })
		T.expect(KitCollision.modelCollides("outside:barn")).toBe(false)
		local box = modelBox("outside:barn", { 23.147, 16.1 })
		for _, b in barns do
			T.expect({ #b.bp.kits, b.bp.kits[1].key }).toEqual({ 1, "outside:barn" })
			local solid = 0
			for _, p in b.bp.pieces do
				if p.col and p.lod == "shell" and p.k and p.s ~= "box" or p.col and p.size[1] >= 17 and p.k then
					local piece = {
						min = { p.p[1] - p.size[1] / 2, p.p[2] - p.size[2] / 2, p.p[3] - p.size[3] / 2 },
						max = { p.p[1] + p.size[1] / 2, p.p[2] + p.size[2] / 2, p.p[3] + p.size[3] / 2 },
					}
					solid += if p.size[1] < 18.6 and KitCollision.keepPiece(piece, box) then 1 else 0
				end
			end
			T.expect(solid >= 4).toBe(true)
		end
		for _, h in houses do
			local v = (Kit.slots :: any)[h.bp.kits[1].key]
			T.expect(string.sub(h.bp.kits[1].key, 1, 14)).toBe("house:cottage:")
			T.expect(v.city[1].model).toBe("city_cottage_lt_01")
		end
	end)

	T.it("keeps the barn's ramp, ladder and hay inside the fence, clear of the yard's things", function()
		for i, b in barns do
			local yard = yards[i].at
			-- on the yard's own ground (the north-west farm's stood 13 studs up the castle's hill)
			T.expect(math.abs(b.at.y - yard.y) < 2.5).toBe(true)
			-- the model's things outside the walls: { x, z } in the barn's frame
			for _, p in
				{ { -4.1, -8.5 }, { 4.1, -8.5 }, { -12.4, -0.1 }, { -12.4, -1.8 }, { -13, 3.4 }, { -10.7, 5.7 } }
			do
				local x, z = into(yard, toWorld(b.at, p[1], p[2]))
				T.expect(x > -2 and x < 18.9 and z > -11.9 and z < 10.95).toBe(true)
			end
			local walls: Rect = { x = b.at.x, z = b.at.z, hw = 9.25, hd = 6.25, rot = b.at.rot }
			local rx, rz = toWorld(b.at, 0, -7.4)
			local ramp: Rect = { x = rx, z = rz, hw = 4.1, hd = 1.2, rot = b.at.rot }
			local hx, hz = toWorld(b.at, -11.2, 1.95)
			local hay: Rect = { x = hx, z = hz, hw = 1.8, hd = 3.75, rot = b.at.rot }
			local cottage = houses[i].at
			local home: Rect = { x = cottage.x, z = cottage.z, hw = 5.5, hd = 6.3, rot = cottage.rot }
			local seen = 0
			for _, slot in yards[i].bp.kits do
				local r = if slot.key == "prop:haystack"
					then slot.s
					elseif slot.key == "prop:cart" then 1.9
					elseif string.sub(slot.key, 1, 5) == "tree:" then 1
					else nil
				if r then
					seen += 1
					local x, z = toWorld(yard, slot.p[1], slot.p[3])
					for _, q in { walls, ramp, hay, home } do
						T.expect({ slot.key, slot.p[1], slot.p[3], off(q, x, z) - r > 0 and 0 or off(q, x, z) - r })
							.toEqual({ slot.key, slot.p[1], slot.p[3], 0 })
					end
					-- and off the gate
					T.expect(math.abs(slot.p[1]) > 2.5 + r or slot.p[3] > -5).toBe(true)
				end
			end
			T.expect(seen).toBe(5)
		end
	end)

	T.it("turns the Forge's wheel the way its water falls, on a pier that stands still", function()
		local wheel: any, race: any = nil, nil
		for _, b in all do
			wheel = if b.name == "ForgeWheel" then b else wheel
			race = if b.name == "ForgeRace" then b else race
		end
		T.expect(wheel ~= nil and race ~= nil).toBe(true)
		T.expect(Kit.SPIN["prop:forgeWheel"]).toBe("gos_kolo_")
		local box = modelBox("prop:forgeWheel", { 7.319, 13.416 })
		local pier, axle = 0, nil
		for _, p in wheel.bp.pieces do
			if p.tag == "wheelAxle" then
				axle = p
			elseif p.col then
				pier += 1
				T.expect(KitCollision.keepPiece({
					min = { p.p[1] - p.size[1] / 2, p.p[2] - p.size[2] / 2, p.p[3] - p.size[3] / 2 },
					max = { p.p[1] + p.size[1] / 2, p.p[2] + p.size[2] / 2, p.p[3] + p.size[3] / 2 },
				}, box)).toBe(true)
			end
		end
		T.expect(pier).toBe(1)
		-- out of the slot and turned half round (its local X the other way), over the art's axle at 5.5
		T.expect({ axle.k, axle.p[2], axle.col }).toEqual({ nil, 5.5, false })
		T.expect(math.abs(axle.r[1] + 1) < 1e-6).toBe(true)
		-- the race ends over the chute: behind the wheel's axle, short of its middle, on its line, over its top
		local u, v = into(wheel.at, city.forgeRace.b[1], city.forgeRace.b[2])
		T.expect(math.abs(u + 1.2) < 0.1 and v > 1.5 and v < 4).toBe(true)
		T.expect(city.forgeRace.b[3] > 5.5 + 6.5).toBe(true)
	end)

	T.it("stands the cauldron clear of the apothecary, its terrace's wall, the streets and the people", function()
		local spot = Experiments.CAULDRON
		local at = { x = spot.x, z = spot.z, rot = spot.facing }
		-- the outline of the cauldron: its podium, wall and steps
		local points: { { number } } = {}
		for a = 0, 350, 10 do
			local r = math.rad(a)
			table.insert(points, { spot.x + 5.2 * math.cos(r), spot.z + 5.2 * math.sin(r) })
		end
		for _, c in CauldronShape.SOLIDS do
			if c.w and c.d then
				for _, k in { { -1, -1 }, { 1, -1 }, { 1, 1 }, { -1, 1 }, { 1, 0 } } do
					local x, z = toWorld(
						{ x = c.x, z = c.z, rot = c.rot } :: any,
						k[1] * (c.w :: number) / 2,
						k[2] * (c.d :: number) / 2
					)
					local wx, wz = toWorld(at, x, z)
					table.insert(points, { wx, wz })
				end
			end
		end
		for _, p in points do
			-- the apothecary's own collision (Data/BuildingModels): its stairs west of -246, the terrace's wall from 213.4
			T.expect(p[1] > -245.8 and p[2] < 213.2).toBe(true)
			for _, st in city.streets do
				T.expect({
					st.id,
					TownGeom.lineDist(st.pts, p[1], p[2]) - st.w / 2 > 0 and 0
						or TownGeom.lineDist(st.pts, p[1], p[2]) - st.w / 2,
					p[1] - spot.x,
					p[2] - spot.z,
				}).toEqual({ st.id, 0, p[1] - spot.x, p[2] - spot.z })
			end
			for _, npc in Town.allNpcSpots() do
				T.expect((npc.x - p[1]) ^ 2 + (npc.z - p[2]) ^ 2 > 36).toBe(true)
			end
			local h = TownTerrain.heightAt(p[1], p[2])
			local h0 = TownTerrain.heightAt(spot.x, spot.z)
			if math.abs(h - h0) > 0.6 then
				error(`the ground under the cauldron's edge {p[1]}, {p[2]} is {h}, its middle {h0}`)
			end
		end
		for _, b in all do
			if (b.at.x - spot.x) ^ 2 + (b.at.z - spot.z) ^ 2 > 80 * 80 then
				continue
			end
			for _, piece in b.bp.pieces do
				local r = piece.r
				if piece.col and b.at.y + piece.p[2] + piece.size[2] / 2 > 5.3 and math.abs(r[5]) > 0.9 then
					local x, z = toWorld(b.at, piece.p[1], piece.p[3])
					local rect: Rect = {
						x = x,
						z = z,
						hw = piece.size[1] / 2,
						hd = piece.size[3] / 2,
						rot = b.at.rot + math.deg(math.atan2(-r[7], r[1])),
					}
					for _, p in points do
						if off(rect, p[1], p[2]) <= 0 then
							error(`{b.name} {piece.s} at {x}, {z} stands in the cauldron`)
						end
					end
				end
			end
		end
		-- the two stirring steps
		local tops = {}
		for _, c in CauldronShape.SOLIDS do
			if c.w and c.h < 2 then
				table.insert(tops, c.h)
			end
		end
		T.expect(tops).toEqual({ 1, 1.8 })
	end)
end)
