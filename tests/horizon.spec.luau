--!strict
-- W12: the horizon ring beyond a map's edge (Data/Horizons, Logic/HorizonGen).

local HorizonGen = require("../src/shared/Logic/HorizonGen")
local Horizons = require("../src/shared/Data/Horizons")
local Maps = require("../src/shared/Data/Maps")
local Test = require("./Test")
local WorldLayout = require("../src/shared/Data/WorldLayout")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- The closest other map (studs between the offsets) of `mapId`. 2026-12-17 (one world): the open maps touch; the
-- client drops the ring's pieces over a neighbour (HorizonController, WorldRegions.covered), so only the maps outside
-- the open world (caves, dungeons) count.
local function nearest(mapId: string): number
	local self = Maps.get(mapId) :: any
	local best = math.huge
	for id, map in Maps.byId do
		if id ~= mapId and not (WorldLayout.isOpen(id) and WorldLayout.isOpen(mapId)) then
			local dx, dz = map.offset.x - self.offset.x, map.offset.z - self.offset.z
			best = math.min(best, math.sqrt(dx * dx + dz * dz))
		end
	end
	return best
end

describe("Horizon (W12)", function()
	it("is deterministic and has pieces in every arc", function()
		for mapId, def in Horizons.byMap do
			local a = HorizonGen.pieces(mapId)
			local b = HorizonGen.pieces(mapId)
			expect(#a > 0).toBe(true)
			expect(a).toEqual(b)
			expect(#HorizonGen.pieces(mapId, true) < #a).toBe(true)
			for _, arc in def.arcs do
				expect(arc.to > arc.from and arc.step > 0).toBe(true)
			end
		end
	end)

	it("stays beyond the playable area and away from every other map, within the part budget", function()
		for mapId, def in Horizons.byMap do
			local map = Maps.get(mapId) :: any
			local half = math.max(map.size.x, map.size.z) / 2
			local room = nearest(mapId) - half
			local pieces = HorizonGen.pieces(mapId)
			-- 2026-12-24: 700 with the city's snowy massifs (no collision, no queries, no shadows)
			expect(#pieces <= 700).toBe(true)
			for _, p in pieces do
				local r = math.sqrt(p.x * p.x + p.z * p.z)
				-- a piece's reach toward the centre and away from it
				local reach = math.max(p.sx, p.sz) / 2
				expect(`{mapId} {r - reach >= half - 40}`).toBe(`{mapId} true`)
				expect(`{mapId} {r + reach < room}`).toBe(`{mapId} true`)
			end
			for _, mark in def.landmarks do
				-- (the massifs are up to 680 studs deep at 560 high)
				if mark.far then
					expect(mark.dist - mark.height * 0.65 > 1000).toBe(true)
				end
				expect(mark.dist > half and mark.dist + mark.height < room).toBe(true)
			end
		end
	end)

	it("keeps the far vistas out of what streams in round a player on the map", function()
		for mapId in Horizons.byMap do
			for _, p in HorizonGen.pieces(mapId) do
				if p.far then
					local r = math.sqrt(p.x * p.x + p.z * p.z) - math.max(p.sx, p.sz) / 2
					expect(`{mapId} {r > 1000}`).toBe(`{mapId} true`)
				end
			end
		end
	end)

	it("puts compass degrees where the doc says (0 north = -Z, 90 east = +X)", function()
		local x, z = HorizonGen.at(0, 100)
		expect(math.abs(x) < 1e-9 and math.abs(z + 100) < 1e-9).toBe(true)
		x, z = HorizonGen.at(90, 100)
		expect(math.abs(x - 100) < 1e-9 and math.abs(z) < 1e-9).toBe(true)
	end)

	it("pulls a vista toward the camera without changing how it looks", function()
		local cam, top, foot, share = { 176, 10, 60 }, { 397, 361, -1591 }, { 397, -19, -1591 }, 0.7
		local function drawn(p: { number }): { number }
			local out = {}
			for axis = 1, 3 do
				out[axis] = HorizonGen.pull(p[axis], cam[axis], share)
			end
			return out
		end
		-- same direction from the camera (the offset is only shorter) and a height smaller by the same share
		for axis = 1, 3 do
			local off = drawn(top)[axis] - cam[axis]
			expect(math.abs(off - (top[axis] - cam[axis]) * share) < 1e-6).toBe(true)
		end
		expect(math.abs((drawn(top)[2] - drawn(foot)[2]) - 380 * share) < 1e-6).toBe(true)
	end)

	it("keeps the city's mountains behind the walls and what streams in, from every gate", function()
		local def = Horizons.get("city") :: any
		for _, mark in def.landmarks do
			if mark.far then
				-- the camera at the wall (470) right under the mountain, the model up to 340 studs deep toward it
				expect(`{mark.deg} {(mark.dist - 470 - 340) * def.pull > 450}`).toBe(`{mark.deg} true`)
			end
		end
	end)

	it("shows the city's mountains on the Meadows too, past what streams in at their far ends", function()
		expect(HorizonGen.vistasOf("meadows")).toBe("city")
		expect(HorizonGen.vistasOf("city")).toBe("city")
		expect(HorizonGen.vistasOf("duskwood")).toBe("duskwood")
		local def = Horizons.get("city") :: any
		local map = Maps.get("meadows") :: any
		-- the Meadows' own square and the corners of their lands round the city (Data/Lands)
		local east, half = map.offset.x + map.size.x / 2, map.size.z / 2
		for _, eye in { { east, 0 }, { east, -half }, { east, half }, { 600, 2200 }, { -1000, 2200 }, { -1000, 600 } } do
			local sx, _, sz = HorizonGen.drift(def, eye[1], 0, eye[2])
			for _, mark in def.landmarks do
				if mark.far then
					local x, z = HorizonGen.at(mark.deg, mark.dist)
					local dx, dz = x * def.pull + sx - eye[1], z * def.pull + sz - eye[2]
					-- the model reaches up to 0.65 of its height toward the camera
					local gap = math.sqrt(dx * dx + dz * dz) - mark.height * 0.65 * def.pull
					expect(`{mark.deg} from {eye[1]},{eye[2]}: {gap > 512}`).toBe(
						`{mark.deg} from {eye[1]},{eye[2]}: true`
					)
				end
			end
		end
	end)
end)
