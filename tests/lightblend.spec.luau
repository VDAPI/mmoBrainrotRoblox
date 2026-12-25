--!strict
-- Open world S1: the light, sky and music blend along a walked way (Logic/LightBlend, Data/WorldWays).

local DayCycle = require("../src/shared/Logic/DayCycle")
local LightBlend = require("../src/shared/Logic/LightBlend")
local MapLooks = require("../src/shared/Data/MapLooks")
local Maps = require("../src/shared/Data/Maps")
local Test = require("./Test")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local LINE = { { 0, 0 }, { 100, 0 }, { 100, 100 } } -- 200 studs long

local function near(a: LightBlend.RGB, b: LightBlend.RGB, eps: number): boolean
	return math.abs(a.r - b.r) < eps and math.abs(a.g - b.g) < eps and math.abs(a.b - b.b) < eps
end

local function sameState(a: LightBlend.State, b: LightBlend.State): boolean
	for key, value in a :: any do
		local other = (b :: any)[key]
		if type(value) == "number" then
			if math.abs(value - other) > 1e-6 then
				return false
			end
		elseif not near(value, other, 1e-6) then
			return false
		end
	end
	return true
end

describe("LightBlend.project", function()
	it("measures the progress by length along the polyline", function()
		local p, d = LightBlend.project(LINE, 50, 0)
		expect(p).toBeNear(0.25, 1e-9)
		expect(d).toBeNear(0, 1e-9)
		p, d = LightBlend.project(LINE, 110, 50)
		expect(p).toBeNear(0.75, 1e-9)
		expect(d).toBeNear(10, 1e-9)
	end)

	it("clamps before the first and after the last point", function()
		local p, d = LightBlend.project(LINE, -30, 40)
		expect(p).toBeNear(0, 1e-9)
		expect(d).toBeNear(50, 1e-9)
		p = LightBlend.project(LINE, 100, 140)
		expect(p).toBeNear(1, 1e-9)
	end)
end)

describe("LightBlend.weight", function()
	it("is 0 before the range, 1 after it and smooth between", function()
		local blend = { 0.2, 0.8 }
		expect(LightBlend.weight(0.1, blend)).toBe(0)
		expect(LightBlend.weight(0.2, blend)).toBe(0)
		expect(LightBlend.weight(0.5, blend)).toBeNear(0.5, 1e-9)
		expect(LightBlend.weight(0.8, blend)).toBe(1)
		expect(LightBlend.weight(0.95, blend)).toBe(1)
		local last = -1
		for i = 0, 100 do
			local w = LightBlend.weight(i / 100, blend)
			expect(w >= last).toBe(true)
			last = w
		end
	end)

	it("switches the sky side with hysteresis round 0.5", function()
		expect(LightBlend.side(0.5, false)).toBe(false)
		expect(LightBlend.side(0.6, false)).toBe(true)
		expect(LightBlend.side(0.5, true)).toBe(true)
		expect(LightBlend.side(0.4, true)).toBe(false)
	end)
end)

describe("LightBlend.locate", function()
	it("finds the way within its half-width and margin, nil elsewhere", function()
		for _, way in WorldWays do
			local a, b = way.pts[1], way.pts[#way.pts]
			local start = LightBlend.locate(WorldWays :: any, a[1], a[2])
			expect(start ~= nil and start.way.id == way.id).toBe(true)
			expect((start :: LightBlend.Hit).weight).toBe(0)
			local finish = LightBlend.locate(WorldWays :: any, b[1], b[2]) :: LightBlend.Hit
			expect(finish.way.id).toBe(way.id)
			expect(finish.weight).toBe(1)
		end
		expect(LightBlend.locate(WorldWays :: any, 0, 0)).toBeNil()
	end)

	it("walks every way from its first map to its second without a jump", function()
		for _, way in WorldWays do
			local last = 0
			for i = 1, #way.pts - 1 do
				local a, b = way.pts[i], way.pts[i + 1]
				for s = 0, 20 do
					local t = s / 20
					local hit = LightBlend.locate(WorldWays :: any, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
					expect(hit ~= nil).toBe(true)
					local w = (hit :: LightBlend.Hit).weight
					expect(w >= last - 1e-9).toBe(true)
					expect(w - last < 0.25).toBe(true)
					last = w
				end
			end
			expect(last).toBe(1)
		end
	end)
end)

describe("LightBlend.resolve and mix", function()
	it("resolves the open world maps and their ways' ends", function()
		for _, way in WorldWays do
			expect(LightBlend.resolve(way.from, 12) ~= nil).toBe(true)
			expect(LightBlend.resolve(way.to, 12) ~= nil).toBe(true)
		end
		expect(LightBlend.resolve("nowhere", 12)).toBeNil()
	end)

	it("follows the city's day and night and keeps the Meadows' fixed hour", function()
		local noon = LightBlend.resolve("city", 12) :: LightBlend.State
		local midnight = LightBlend.resolve("city", 0) :: LightBlend.State
		expect(noon.clock).toBe(12)
		expect(midnight.clock).toBe(0)
		local city = Maps.get("city") :: Maps.MapDef
		local night = city.nightLighting :: Maps.Lighting
		expect(midnight.brightness).toBeNear(night.brightness, 1e-9)
		expect(noon.brightness).toBeNear(city.lighting.brightness, 1e-9)
		local meadows = LightBlend.resolve("meadows", 0) :: LightBlend.State
		expect(meadows.clock).toBe(MapLooks.of("meadows").clock)
		expect(LightBlend.isNight("meadows", 0)).toBe(false)
		expect(LightBlend.isNight("city", 0)).toBe(DayCycle.isNight(0))
		expect(LightBlend.skyClock("city", 3)).toBe(3)
		expect(LightBlend.skyClock("meadows", 3)).toBeNil()
	end)

	it("equals each side at the ends, even with the fog peak", function()
		local a = LightBlend.resolve("city", 21) :: LightBlend.State
		local b = LightBlend.resolve("duskwood", 21) :: LightBlend.State
		expect(sameState(LightBlend.mix(a, b, 0, LightBlend.DIP), a)).toBe(true)
		expect(sameState(LightBlend.mix(a, b, 1, LightBlend.DIP), b)).toBe(true)
	end)

	it("thickens the air in the middle and lerps the rest", function()
		local a = LightBlend.resolve("city", 12) :: LightBlend.State
		local b = LightBlend.resolve("meadows", 12) :: LightBlend.State
		local plain = LightBlend.mix(a, b, 0.5)
		local dipped = LightBlend.mix(a, b, 0.5, LightBlend.DIP)
		expect(plain.brightness).toBeNear((a.brightness + b.brightness) / 2, 1e-9)
		expect(dipped.density).toBeNear(math.min(1, plain.density + LightBlend.DIP.density), 1e-9)
		expect(dipped.fogEnd < plain.fogEnd).toBe(true)
	end)

	it("blends the clock the short way round the day", function()
		expect(LightBlend.mixClock(22, 17, 0.5)).toBeNear(19.5, 1e-9)
		expect(LightBlend.mixClock(3, 17, 0.5)).toBeNear(22, 1e-9)
		expect(LightBlend.mixClock(23, 1, 0.5)).toBeNear(0, 1e-9)
	end)

	it("blends only the terrain colours the two maps differ in", function()
		local half = LightBlend.terrainColors("city", "meadows", 0.5)
		local lawnCity = LightBlend.rgb((MapLooks.of("city").terrainColors :: any).LeafyGrass)
		local lawnMeadows = LightBlend.rgb(MapLooks.terrainColorsOf("meadows").LeafyGrass)
		expect(near(half.LeafyGrass, LightBlend.mixRgb(lawnCity, lawnMeadows, 0.5), 1e-9)).toBe(true)
		expect(half.Rock).toBeNil()
	end)
end)

describe("LightBlend: every way of the open world (S2)", function()
	it("blends the light and picks music at both ends of every way, region to region too", function()
		local MusicPick = require("../src/shared/Logic/MusicPick")
		for _, way in WorldWays do
			for _, clock in { 6, 12, 21 } do
				local a = LightBlend.resolve(way.from, clock)
				local b = LightBlend.resolve(way.to, clock)
				assert(a and b, `{way.id}: no look for {way.from} or {way.to}`)
				local mid = LightBlend.mix(a, b, 0.5, LightBlend.DIP)
				expect({ way.id, mid.fogEnd > 0 }).toEqual({ way.id, true })
			end
			-- along the way the weight runs 0 -> 1 between its own ends (LightBlend.locate on its first and last point)
			local first, last = way.pts[1], way.pts[#way.pts]
			local hitA = assert(LightBlend.locate({ way :: any }, first[1], first[2]))
			local hitB = assert(LightBlend.locate({ way :: any }, last[1], last[2]))
			expect({ way.id, hitA.weight, hitB.weight }).toEqual({ way.id, 0, 1 })
			expect({ way.id, MusicPick.mapPick(way.from) ~= nil, MusicPick.mapPick(way.to) ~= nil }).toEqual({
				way.id,
				true,
				true,
			})
		end
	end)
end)

describe("LightBlend.air", function()
	it("holds a way's own air over the ford's valley and lets go at its ends and off its reach", function()
		for _, way in WorldWays do
			local air = way.air
			if not air then
				continue
			end
			expect(air.from < air.full[1] and air.full[1] < air.full[2] and air.full[2] < air.to).toBe(true)
			local mid = (air.full[1] + air.full[2]) / 2
			expect(LightBlend.airWeight(air, mid, 0)).toBe(1)
			expect(LightBlend.airWeight(air, mid, air.reach)).toBe(1)
			expect(LightBlend.airWeight(air, mid, air.reach + LightBlend.AIR_FADE)).toBe(0)
			expect(LightBlend.airWeight(air, air.from, 0)).toBe(0)
			expect(LightBlend.airWeight(air, air.to, 0)).toBe(0)
			local plain = assert(LightBlend.resolve(way.to, 12), way.to)
			expect(sameState(LightBlend.air(plain, air, 0), plain)).toBe(true)
			local own = LightBlend.air(plain, air, 1)
			expect(own.density).toBeNear(assert(air.density, "air.density"), 1e-9)
			expect(near(own.airColor, LightBlend.rgb(assert(air.airColor, "air.airColor")), 1e-9)).toBe(true)
			expect(own.clock).toBe(plain.clock)
		end
		-- the Burnt Ford itself (its river crosses the way at point 7) stands in it, thinner and greyer than Ashen's
		for _, way in WorldWays do
			if way.id == "spalony_brod" then
				local p = LightBlend.project(way.pts, way.pts[7][1], way.pts[7][2])
				expect(LightBlend.airWeight(way.air, p, 60)).toBe(1)
				local ashen = assert(LightBlend.resolve("ashen", 12), "ashen")
				local s = LightBlend.air(ashen, way.air, 1)
				expect(s.density < ashen.density).toBe(true)
				expect(s.airColor.r - s.airColor.b < 0.1).toBe(true)
			end
		end
	end)
end)
