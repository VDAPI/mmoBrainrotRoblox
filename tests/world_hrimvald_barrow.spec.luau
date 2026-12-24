--!strict
-- Hrimvald's Barrow (Data/WorldModels hrimvald_barrow, 2026-12-23): the world boss's place. Its floor is free and level,
-- the ring of thrones closed but for its three ways in, the gate shut for players only, the roads run down to the floor
-- without a step.

local BodyGroups = require("../src/shared/Data/BodyGroups")
local ModelFloor = require("./ModelFloor")
local ModelWalk = require("./ModelWalk")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Areas = require("../src/shared/Data/Areas")
local Test = require("./Test")
local WorldBossArena = require("../src/shared/Logic/WorldGen/WorldBossArena")
local WorldBossData = require("../src/shared/Data/WorldBoss")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("World models: Hrimvald's Barrow", function()
	local entry = ModelFloor.entry("hrimvald_barrow")
	local geo, placement = entry.geo, entry.placement
	local spot = WorldBossData.spots[1]
	local offset = assert(WorldLayout.offset("frostpeak"), "frostpeak")
	local T = assert(RegionTerrain.get("frostpeak"), "frostpeak")

	-- the ground of the map at the Blender point (bx, by), over the placement's level
	local function ground(bx: number, by: number): number
		local x, z = WorldModels.point(entry.place, bx, by)
		return T.height(x - offset.x, z - offset.z) - placement.ground.y
	end

	it("stands on the boss's spot, turned as its stand-in, which goes with it", function()
		expect(
			math.abs(entry.place.x - offset.x - spot.x) < 0.01 and math.abs(entry.place.z - offset.z - spot.z) < 0.01
		).toBe(true)
		expect(entry.place.rot).toBe(WorldBossArena.ROT)
		expect(placement.replacesBuilds).toEqual({ `WorldBossArena_{spot.id}` })
	end)

	it("keeps the whole floor free: nothing over the slabs, the ground level under them", function()
		for d = 0, spot.r, 5 do
			for k = 0, 47 do
				local a = k * math.pi / 24
				local x, y = math.sin(a) * d, math.cos(a) * d
				expect(ModelWalk.top(geo, x, y, 0, 200) <= 0.1).toBe(true)
				local g = ground(x, y)
				expect(`{d} {k} {g > -0.6 and g < 0}`).toBe(`{d} {k} true`)
			end
		end
	end)

	it("closes the ring but for its three ways in", function()
		local open: { number } = {}
		for deg = 0, 359 do
			local a = math.rad(deg)
			local top = 0
			for d = 136, 190, 2 do
				top = math.max(top, ModelWalk.top(geo, math.sin(a) * d, math.cos(a) * d, 0.5, 10))
			end
			if top < 12 then
				table.insert(open, deg)
			end
		end
		for _, deg in open do
			local way = math.abs(deg - 180) <= 14 or math.abs(deg - 76) <= 16 or math.abs(deg - 284) <= 16
			expect(`{deg} {way}`).toBe(`{deg} true`)
		end
		for _, deg in { 180, 76, 284 } do
			expect(table.find(open, deg) ~= nil).toBe(true)
		end
	end)

	it("lets a player walk in from each side: the main way sixty wide, the two side ones", function()
		for _, x in { -24, 0, 24 } do
			local _, stop = ModelWalk.walk(geo, { { x, -290 }, { x, -120, 0.07 }, { 0, 0, 0.07 } })
			expect(stop).toBeNil()
		end
		for _, side in { -1, 1 } do
			local _, stop = ModelWalk.walk(geo, { { side * 235, 50 }, { side * 120, 30, 0.07 }, { 0, 0, 0.07 } })
			expect(stop).toBeNil()
		end
	end)

	it("shuts the gate for players only, the chamber behind it with no other way in", function()
		local _, stop = ModelWalk.walk(geo, { { 0, 100, 0.07 }, { 0, 200 } })
		expect(stop ~= nil).toBe(true)
		local walls, rest = 0, table.clone(geo)
		rest.collide = {}
		for _, c in geo.collide do
			if (c :: any).players then
				walls += 1
				expect(c.kind).toBe("box")
				expect(c.x[1] <= -54 and c.x[2] >= 54 and c.z[2] >= 120).toBe(true)
			else
				table.insert(rest.collide, c)
			end
		end
		expect(walls).toBe(1)
		local W = BodyGroups.PLAYER_WALLS
		expect(BodyGroups.collide(W, BodyGroups.PLAYERS)).toBe(true)
		for _, group in { "Default", BodyGroups.MONSTERS, BodyGroups.BLOCKERS, BodyGroups.COMPANIONS, W } do
			expect(BodyGroups.collide(W, group)).toBe(false)
		end
		-- without it a boss's way out: the opening 100 wide free from the chamber to the floor
		for _, x in { -48, 0, 48 } do
			local _, blocked = ModelWalk.walk(rest, { { x, 214 }, { x, 100 } })
			expect(blocked).toBeNil()
		end
		-- its roof, back and sides hold (nobody falls in from the hill)
		for x = -52, 52, 8 do
			for y = 164, 220, 8 do
				expect(ModelWalk.top(geo, x, y, 0, 125) >= 140).toBe(true)
			end
			expect(ModelWalk.top(geo, x, 230, 0, 10) >= 120).toBe(true)
		end
		for y = 178, 234, 8 do
			expect(ModelWalk.top(geo, 61, y, 0, 10) >= 120 and ModelWalk.top(geo, -61, y, 0, 10) >= 120).toBe(true)
		end
	end)

	it("cuts the chamber down to the floor through the whole hill", function()
		local hole = assert(placement.holes, "holes")[1]
		for bx = -60, 60, 10 do
			for by = 160, 222, 6 do
				expect(ground(bx, by) < (hole.top or 64) - 8).toBe(true)
			end
		end
		expect(hole.depth).toBe(0.4)
	end)

	it("has its roads run down to the floor's edge without a step", function()
		local roads = Areas.byMap.frostpeak.roads
		for _, i in assert(placement.throughRoads, "throughRoads") do
			local p = roads[i].points
			local x, z = p[#p - 1], p[#p]
			local d = math.sqrt((x - spot.x) ^ 2 + (z - spot.z) ^ 2)
			expect(`{i} {d < spot.r + 5}`).toBe(`{i} true`)
			-- the last 60 studs, every stud: no step over half a stud, the end at the floor
			local ax, az = p[#p - 3], p[#p - 2]
			local len = math.sqrt((x - ax) ^ 2 + (z - az) ^ 2)
			local last: number? = nil
			for s = math.max(0, len - 60), len do
				local h = T.height(ax + (x - ax) * s / len, az + (z - az) * s / len)
				if last then
					expect(`{i} {math.floor(s)} {math.abs(h - last) < 0.5}`).toBe(`{i} {math.floor(s)} true`)
				end
				last = h
			end
			expect(math.abs(assert(last, "no road") - (placement.ground.y - 0.4)) < 0.4).toBe(true)
		end
	end)

	it("burns ten lamps within Roblox's reach", function()
		expect(#geo.lights).toBe(10)
		for _, l in geo.lights do
			expect(l.range <= 60).toBe(true)
		end
	end)
end)
