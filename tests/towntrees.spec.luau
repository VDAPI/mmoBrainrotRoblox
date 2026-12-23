--!strict
-- miasto R21 (2026-12-23, art/zespol/miasto/drzewa-miejskie v3): the city's own trees and bushes stand inside the walls
-- only, and no crown reaches into a building (Logic/KitPick `room`, Data/Kit `town`, Logic/TownGen/Gardens).

local Kit = require("../src/shared/Data/Kit")
local KitCollision = require("../src/shared/Logic/KitCollision")
local KitPick = require("../src/shared/Logic/KitPick")
local Test = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local describe, it, expect = Test.describe, Test.it, Test.expect

local city = Town.city
local KEYS = { ["tree:oak"] = true, ["tree:willow"] = true, ["tree:birch"] = true, ["tree:apple"] = true }
KEYS["under:bush"] = true

type Spot = { key: string, x: number, z: number, s: number, room: number?, name: string }
local spots: { Spot } = {}
for _, b in TownGen.all(city, TownTerrain.heightAt) do
	local r = math.rad(b.at.rot)
	local c, sn = math.cos(r), math.sin(r)
	for _, k in (b.bp :: any).kits do
		if KEYS[k.key] then
			local x, z = b.at.x + c * k.p[1] + sn * k.p[3], b.at.z - sn * k.p[1] + c * k.p[3]
			table.insert(spots, { key = k.key, x = x, z = z, s = k.s, room = k.room, name = b.name })
		end
	end
end

local function ours(model: string): boolean
	return string.sub(model, 1, 10) == "city_tree_" or string.sub(model, 1, 10) == "city_bush_"
end

describe("The city's trees (miasto R21)", function()
	it("stand inside the walls only: the farmland and the farms keep their trees", function()
		local inside, outside = 0, 0
		for _, t in spots do
			local town = TownGeom.inPoly(city.wall, t.x, t.z)
			local pick = assert(KitPick.pick(t.key, "city", t.x, t.z, t.s, nil, t.room), t.key)
			expect({ t.name, t.key, t.room ~= nil, ours(pick.variant.model) }).toEqual({ t.name, t.key, town, town })
			if town then
				inside += 1
			else
				outside += 1
			end
		end
		expect(inside > 500).toBe(true)
		expect(outside > 50).toBe(true)
	end)

	it("keep every crown out of the buildings, the wide oak at least 6 studs off", function()
		local oaks = { city_tree_oak_01 = 0, city_tree_oak_02 = 0 } :: { [string]: number }
		for _, t in spots do
			local room = t.room
			if not room then
				continue
			end
			local pick = assert(KitPick.pick(t.key, "city", t.x, t.z, t.s, nil, room), t.key)
			local v = pick.variant
			local crown = assert(v.reach, v.model) * pick.size / Kit.slots[t.key].size
			expect(`{t.name} {t.key} {crown <= room + 1e-6}`).toBe(`{t.name} {t.key} true`)
			if v.model == "city_tree_oak_01" then
				expect(room >= 6).toBe(true)
			end
			if oaks[v.model] then
				oaks[v.model] += 1
			end
		end
		expect(oaks.city_tree_oak_01 > oaks.city_tree_oak_02 and oaks.city_tree_oak_02 > 0).toBe(true)
	end)

	it("takes the narrow oak near a house and shrinks where none fits; without a room nothing changes", function()
		for i = 1, 40 do
			local x, z = i * 13.7, i * -7.9
			local near = assert(KitPick.pick("tree:oak", "city", x, z, 0.8, nil, 5.9))
			expect(near.variant.model).toBe("city_tree_oak_02")
			local tight = assert(KitPick.pick("tree:oak", "city", x, z, 1, nil, 4.5))
			expect(tight.variant.model).toBe("city_tree_oak_02")
			expect(tight.size / 17 * assert(tight.variant.reach, "reach") <= 4.5 + 1e-6).toBe(true)
			local wild = assert(KitPick.pick("tree:oak", "city", x, z, 1))
			expect(string.sub(wild.variant.model, 1, 6)).toBe("grass_")
			local meadow = assert(KitPick.pick("tree:oak", "grass", x, z, 1))
			expect(string.sub(meadow.variant.model, 1, 6)).toBe("grass_")
		end
	end)

	it("collide with the generator's trunk alone and have the old model until the import", function()
		for key in KEYS do
			expect(KitCollision.modelCollides(key)).toBe(false)
			for _, v in (Kit.slots[key] :: any).town :: { Kit.Variant } do
				expect({ v.model, v.fallback ~= nil, v.yaw }).toEqual({ v.model, true, true })
			end
		end
	end)
end)
