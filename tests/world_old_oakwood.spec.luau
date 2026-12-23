--!strict
-- Prepared 2026-12-23 (not rated by the owner yet): the Old Oakwood of the Meadows (Data/WorldModels old_oakwood) on the
-- boars' wallow. The common rules of a camp are checked by tests/worldmodels.spec.

local Areas = require("../src/shared/Data/Areas/meadows")
local ModelFloor = require("./ModelFloor")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("the Old Oakwood (world_old_oakwood_01, prepared)", function()
	local entry = ModelFloor.entry("old_oakwood")
	local geo, at = entry.geo, entry.placement.at
	local SCALE = assert(entry.place.scale, "enlarged 2026-12-23")

	it("keeps its glade open and lets a player in, through the arch in the great trunk and into the den", function()
		expect(ModelFloor.open(geo, ModelFloor.art(entry, { { 0, -24, 14 } })[1])).toBe(true)
		local feet, why =
			ModelFloor.walk(geo, ModelFloor.art(entry, { { 0, -64 }, { 0, -24 }, { -2, 0 }, { -2, 32 } }), 0)
		expect(why).toBe("walked")
		expect(math.abs(assert(feet, "behind the oak")) < 1.5).toBe(true)
		feet, why = ModelFloor.walk(geo, ModelFloor.art(entry, { { 0, -24 }, { -26, -14 }, { -36, -10.3 } }), 0)
		expect(why).toBe("walked")
	end)

	it("carries a player all along the seven knolls, up a root and down a log", function()
		local feet, why = ModelFloor.walk(
			geo,
			ModelFloor.art(entry, {
				{ 0, -56 },
				{ -14, -47.8 },
				{ -17, -47 },
				{ -26, -45 },
				{ -33, -42 },
				{ -41, -38 },
				{ -49, -29 },
				{ -54, -14 },
				{ -53, 2 },
				{ -49, 15 },
				{ -46, 24 },
				{ -41, 33 },
				{ -35, 41 },
				{ -26, 47 },
				{ -17, 51 },
				{ -8, 53 },
				{ 2, 53 },
				{ 13, 52 },
				{ 22, 49 },
				{ 30, 45 },
				{ 38, 41 },
				{ 49, 32 },
				{ 56, 20 },
				{ 57, 7 },
				{ 57, 2 },
				{ 54.2, -34.6 },
				{ 46, -41 },
				{ 20, -47 },
				{ 0, -52 },
			}),
			0
		)
		expect(why).toBe("walked")
		expect(math.abs(assert(feet, "the way out")) < 1).toBe(true)
	end)

	it("steps nine brackets from the root's back up to the owl's hole, each a jump from the last", function()
		local feet, why = ModelFloor.walk(
			geo,
			ModelFloor.art(entry, { { 23, 27 }, { 20, 25 }, { 17, 23.6 }, { 14, 21.8 }, { 11.8, 20.7 } }),
			0
		)
		expect(why).toBe("walked")
		local caps = {}
		for _, c in geo.collide :: { any } do
			if c.kind == "cyl" and math.abs(c.z[2] - c.z[1] - 0.9 * SCALE) < 0.01 then
				table.insert(caps, c)
			end
		end
		expect(#caps).toBe(9)
		table.sort(caps, function(a, b)
			return a.z[2] < b.z[2]
		end)
		local x, y, r, z = 11.6 * SCALE, 20.6 * SCALE, 1.6 * SCALE, assert(feet, "the root's back")
		for _, c in caps do
			local gap = math.sqrt((c.c[1] - x) ^ 2 + (c.c[2] - y) ^ 2) - r - c.r
			expect(`{c.z[2]} {c.z[2] - z < 4 and gap < 4}`).toBe(`{c.z[2]} true`)
			x, y, r, z = c.c[1], c.c[2], c.r, c.z[2]
		end
		expect(z > 22 * SCALE).toBe(true)
	end)

	it("keeps the forester's woodpiles of the quest off it", function()
		for _, a in Areas.questAnchors :: { any } do
			if string.find(a.id, "logpile", 1, true) then
				expect(`{a.id} {math.sqrt((a.x - at.x) ^ 2 + (a.z - at.z) ^ 2) > 90}`).toBe(`{a.id} true`)
			end
		end
	end)

	it("is home to the ground's one sounder of boars; crows stay on the ground for Mira's quest", function()
		local camps, crows = 0, 0
		for _, s in Spawns.byMap.meadows do
			if s.areaId == "meadows_oldforest" then
				if s.role == "camp" then
					camps += 1
					expect(s.kind).toBe("boar")
				end
				expect(s.role ~= "pack").toBe(true)
				for _, kind in s.members do
					crows += if kind == "carrionCrow" then 1 else 0
				end
			end
		end
		expect(camps).toBe(1)
		expect(crows >= 6).toBe(true)
	end)
end)
