--!strict
-- miasto R21 (2026-12-23, art/zespol/miasto/mosty-zwodzone v3): the drawbridges at the five gates
-- (Logic/TownGen/Outside drawbridge): one kit slot each, no sill between the road, the deck and the gate's passage,
-- nothing solid in the way, and the painted road and the open world's way on the bridge's axis.

local Kit = require("../src/shared/Data/Kit")
local KitCollision = require("../src/shared/Logic/KitCollision")
local KitSeat = require("../src/shared/Logic/KitSeat")
local Outside = require("../src/shared/Logic/TownGen/Outside")
local Test = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local city = Town.city
local builds: { [string]: any } = {}
for _, b in TownGen.all(city, TownTerrain.heightAt) do
	if string.sub(b.name, 1, 11) == "Drawbridge_" or string.sub(b.name, 1, 5) == "Gate_" then
		builds[b.name] = b
	end
end

local function toWorld(at: any, x: number, z: number): (number, number)
	local r = math.rad(at.rot)
	local c, s = math.cos(r), math.sin(r)
	return at.x + c * x + s * z, at.z - s * x + c * z
end

local function toLocal(at: any, wx: number, wz: number): (number, number)
	local r = math.rad(at.rot)
	local c, s = math.cos(r), math.sin(r)
	local dx, dz = wx - at.x, wz - at.z
	return dx * c - dz * s, dx * s + dz * c
end

-- the bottom and top (map y) of the solid pieces of `b` over the map point; a wedge's top follows its slope
local function solids(b: any, wx: number, wz: number, out: { { number } })
	local lx, lz = toLocal(b.at, wx, wz)
	for _, p in b.bp.pieces do
		if p.col and p.lod == "shell" and p.tag ~= "barrier" then
			local r, half = p.r, { p.size[1] / 2, p.size[2] / 2, p.size[3] / 2 }
			local dx, dz = lx - p.p[1], lz - p.p[3]
			local px, pz = r[1] * dx + r[7] * dz, r[3] * dx + r[9] * dz
			if math.abs(r[5]) > 0.99 and math.abs(px) <= half[1] and math.abs(pz) <= half[3] then
				local top = half[2]
				if p.s == "wedge" and r[5] > 0 then
					top = -half[2] + p.size[2] * (pz + half[3]) / p.size[3]
				end
				local y = b.at.y + p.p[2]
				table.insert(out, { y - half[2], y + top })
			end
		end
	end
end

describe("Drawbridges (miasto R21)", function()
	it("are one 1:1 kit slot each: four wide ones and the postern's, their collision the generator's", function()
		local count: { [string]: number } = {}
		for _, road in city.outside.roads do
			local b = assert(builds["Drawbridge_" .. road.gate], road.gate)
			expect(#b.bp.kits).toBe(1)
			local slot = b.bp.kits[1]
			count[slot.key] = (count[slot.key] or 0) + 1
			expect({ slot.s, slot.lod, slot.p[2] }).toEqual({ 1, "shell", Outside.BRIDGE_DECK })
			expect(KitCollision.modelCollides(slot.key)).toBe(false)
			expect(#b.bp.lights).toBe(2)
			for _, p in b.bp.pieces do
				if p.lod == "shell" then
					expect({ road.gate, p.col }).toEqual({ road.gate, WorldLayout.gateOpen(road.gate) })
				end
			end
		end
		expect(count).toEqual({ ["outside:drawbridge"] = 4, ["outside:drawbridgeSmall"] = 1 })
		-- the models' boxes: 18.5 / 9.8 under the deck's top
		expect(Kit.slots["outside:drawbridge"].size).toBe(31.2)
		expect(Kit.slots["outside:drawbridgeSmall"].size).toBe(19.3)
	end)

	it("lead from the road into every open gate without a sill and with nothing in the way", function()
		local walked = 0
		for _, road in city.outside.roads do
			if not WorldLayout.gateOpen(road.gate) then
				continue
			end
			walked += 1
			local bridge, gate = builds["Drawbridge_" .. road.gate], builds["Gate_" .. road.gate]
			-- the postern's bridge is 8 wide, the others 14
			for _, x in if road.gate == "southeast" then { -2.4, -1.2, 0, 1.2, 2.4 } else { -5.5, -3, 0, 3, 5.5 } do
				local y: number? = nil
				for i = 0, 76 do
					local z = -22 + i * 0.5 -- to 3 past the gate's axis
					local wx, wz = toWorld(bridge.at, x, z)
					local list: { { number } } = {}
					solids(bridge, wx, wz, list)
					solids(gate, wx, wz, list)
					local before = y or KitSeat.drawn(TownTerrain.heightAt, wx, wz)
					local top = KitSeat.drawn(TownTerrain.heightAt, wx, wz)
					for _, v in list do
						if v[1] <= before + 1 then
							top = math.max(top, v[2])
						end
					end
					local what = `{road.gate} x {x} z {z}`
					expect({ what, math.abs(top - before) <= 0.6 }).toEqual({ what, true })
					for _, v in list do
						if v[1] > before + 1 then
							expect({ what, v[1] >= top + 7 }).toEqual({ what, true }) -- the passage's arch
						end
					end
					y = top
				end
			end
		end
		expect(walked).toBe(5)
	end)

	it("the road leaves on the bridge's axis, on the plan and on the open world's way", function()
		for _, road in city.outside.roads do
			local b = road.bridge
			-- (the east road turns off at the ramp's foot, 16: the fields stand close)
			local axis = if road.gate == "east" then -16 else -20
			local ax, az = toWorld(b, 0, axis)
			local on = TownGeom.lineDist(road.pts, ax, az)
			expect({ road.gate, on < 0.2 }).toEqual({ road.gate, true })
			for _, z in { -16, (axis - 16) / 2, axis } do
				local x1, z1 = toWorld(b, 0, z)
				local h = TownTerrain.heightAt(x1, z1)
				local mat = TownTerrain.materialAt(x1, z1, h, 0)
				expect({ road.gate, z, mat } :: any).toEqual({ road.gate, z, "Cobblestone" } :: any) -- miasto R37: paved out of the gate
			end
			for _, w in WorldLayout.PROTO_WAYS do
				if w.gate == road.gate then
					for _, way in WorldWays do
						if way.id == w.id then
							for _, z in { -15, -10, 0, 10 } do
								local x1, z1 = toWorld(b, 0, z)
								local off = TownGeom.lineDist(way.pts, x1, z1)
								expect({ way.id, z, off < 1.5 } :: any).toEqual({ way.id, z, true } :: any)
							end
						end
					end
				end
			end
		end
	end)
end)
