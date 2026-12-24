--!strict
-- miasto R28 (2026-12-24): the fountain niches and the banners on the terraces' high walls (Logic/TownGen/Structures
-- WALL_DECOR): on a wall tall enough, in the middle of its run, nothing of the city in front of a niche.

local T = require("./Test")
local Kit = require("../src/shared/Data/Kit")
local Structures = require("../src/shared/Logic/TownGen/Structures")
local Town = require("../src/shared/Data/Town")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city: any = Town.city
local builds = Structures.wallDecor(city, TownTerrain.heightAt)

T.describe("Terrace wall niches and banners (miasto R28)", function()
	T.it("stand on walls high enough and long enough on both sides", function()
		T.expect(#builds).toBe(#Structures.WALL_DECOR)
		for i, d in Structures.WALL_DECOR do
			local x, z, high, long = nil, nil, 0, 0
			for _, w in city.retaining do
				if w.id == d.wall then
					x, z, high = w.b[1], w.b[2], w.top - w.bottom
					long = math.sqrt((w.a[1] - w.b[1]) ^ 2 + (w.a[2] - w.b[2]) ^ 2)
				end
			end
			T.expect({ d.wall, high >= 13 }).toEqual({ d.wall, true })
			-- the next wall starts there and runs on nearly straight; with `at` (miasto R31) the piece hangs on the one wall
			local on = d.at ~= nil and math.min(d.at, 1 - d.at) * long > 6
			for _, w in city.retaining do
				if not d.at and (w.a[1] - x) ^ 2 + (w.a[2] - z) ^ 2 < 1 and w.top - w.bottom == high then
					on = TownGeom.segDist(w.a[1], w.a[2], w.b[1], w.b[2], x, z) < 1
						and (w.a[1] - w.b[1]) ^ 2 + (w.a[2] - w.b[2]) ^ 2 > 36
				end
			end
			T.expect({ d.wall, on }).toEqual({ d.wall, true })
			T.expect(Kit.slots[`retain:{d.kind}`] ~= nil and #builds[i].bp.kits == 1).toBe(true)
		end
	end)
	T.it("leave the ways free and nothing stands in front of a niche", function()
		for i, d in Structures.WALL_DECOR do
			local at = builds[i].at
			local fx, fz = TownGeom.front(at.rot)
			local deep, half =
				if d.kind == "niche" then 8 else 2, if d.kind == "niche" then Structures.NICHE_HALF else 3.4
			for u = -half, half, 2 do
				local r = math.rad(at.rot)
				local x, z = at.x + u * math.cos(r), at.z - u * math.sin(r)
				for v = 1, deep do
					local px, pz = x + fx * v, z + fz * v
					if v <= 5 then
						T.expect({ d.wall, "way", Structures.onWay(city, px, pz) }).toEqual({ d.wall, "way", false })
					end
					if v >= 3 then
						T.expect({ d.wall, "open", TownTerrain.isOpen(px, pz, 0.2) }).toEqual({ d.wall, "open", true })
					end
				end
				local gap = math.abs(TownTerrain.heightAt(x + fx * 3, z + fz * 3) - at.y)
				if gap > 1.6 then
					error(`{d.wall} {d.kind}: the ground {gap} off the wall's foot`)
				end
			end
		end
	end)
end)
