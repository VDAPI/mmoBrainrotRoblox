--!strict
-- 2026-12-24: the meadow beyond the Merchant Gate (Data/Town/merchantMeadow, set by hand): its fields read as the ring's own
-- (every check of tests/farmland and tests/townfields holds them too), everything on it off the road and its cutting's
-- floor, the patrol's loop, the Map Stone's landing and the field watch's model, the undergrowth off the crops.

local Farmland = require("../src/shared/Logic/Farmland")
local FieldWatch = require("../src/shared/Data/FieldWatch")
local Generated = require("../src/shared/Data/Farmland")
local Meadow = require("../src/shared/Data/Town/merchantMeadow")
local Test = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local WorldModels = require("../src/shared/Logic/WorldModels")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local site: any = nil
for _, s in FieldWatch.SITES do
	site = if s.id == "kupiecka" then s else site
end

-- Every single thing of the meadow: what, x, z, the radius it takes.
local things: { { any } } = {}
for _, t in Meadow.trees do
	table.insert(things, { t.kind, t.x, t.z, 1.2 })
end
for _, r in Meadow.ricks do
	table.insert(things, { "rick", r[1], r[2], r[3] })
end
for _, p in Meadow.bushes do
	table.insert(things, { "bush", p[1], p[2], 1.4 })
end
for _, p in Meadow.flowers do
	table.insert(things, { "flowers", p[1], p[2], 1 })
end

local function roadGap(x: number, z: number): number
	local best = math.huge
	for _, road in Town.city.outside.roads do
		best = math.min(best, TownGeom.lineDist(road.pts, x, z) - road.w / 2)
	end
	for _, way in WorldWays do
		best = math.min(best, TownGeom.lineDist(way.pts, x, z) - way.half)
	end
	return best
end

local function each(fault: (thing: { any }) -> any): { string }
	local out = {}
	for _, t in things do
		local f = fault(t)
		if f then
			table.insert(out, `{t[1]} {t[2]}, {t[3]}: {f}`)
		end
	end
	return out
end

describe("The meadow beyond the Merchant Gate (2026-12-24)", function()
	it("light the paved way out from both its sides and hang the banners on the wall (miasto R37)", function()
		local lamps, banners = 0, 0
		for _, b in TownGen.all(Town.city, TownTerrain.heightAt) :: { any } do
			if b.name == "GateBanner" then
				banners += 1
				expect(math.abs(TownGeom.edgeDist(Town.city.wall, b.at.x, b.at.z) - 3.45) < 0.1).toBe(true)
				expect(TownGeom.inPoly(Town.city.wall, b.at.x, b.at.z)).toBe(false)
			end
			for _, l in Meadow.lamps do
				if b.name == "Lamp" and b.at.x == l[1] and b.at.z == l[2] then
					lamps += 1
				end
			end
		end
		expect(lamps).toBe(#Meadow.lamps)
		expect(banners).toBe(#Meadow.banners)
		for _, l in Meadow.lamps do
			for _, road in Town.city.outside.roads do
				expect(TownGeom.lineDist(road.pts, l[1], l[2]) > road.w / 2 + 2).toBe(true)
			end
		end
	end)

	it("adds its fields to the city's ring with the open world alone, their furlongs' numbers their own", function()
		local on, off = #Farmland.strips("city", true), #Farmland.strips("city", false)
		local open, live = 0, 0
		local numbers: { [number]: boolean } = {}
		for _, s in (Generated :: any).city.strips do
			open += if s.layout ~= "live" then 1 else 0
			live += if s.layout ~= "open" then 1 else 0
			numbers[s.f] = true
		end
		expect({ on - open, off - live }).toEqual({ #Meadow.strips, 0 })
		for _, s in Meadow.strips do
			expect(numbers[s.f]).toBeNil()
			-- off the patrol's loop, the landing and the watch's model
			for _, patrol in site.patrols do
				for i, p in patrol.points do
					local q = patrol.points[i % #patrol.points + 1]
					for k = 0, 20 do
						local x, z = p[1] + (q[1] - p[1]) * k / 20, p[2] + (q[2] - p[2]) * k / 20
						expect({ s.x, s.z, Farmland.onStrip(s, x, z, 4) }).toEqual({ s.x, s.z, false })
					end
				end
			end
			expect(Farmland.onStrip(s, site.stone.x, site.stone.z, 12)).toBe(false)
		end
	end)

	it("keeps every tree, rick, bush and flower off the road, the moat and the square's edge", function()
		local moat = Town.city.terrain.moat
		expect(each(function(t)
			if roadGap(t[2], t[3]) < t[4] + 1 then
				return `the road {roadGap(t[2], t[3])}`
			elseif TownGeom.edgeDist(Town.city.wall, t[2], t[3]) < moat.center + moat.half + 3 then
				return "the moat"
			elseif math.max(math.abs(t[2]), math.abs(t[3])) + t[4] > Town.city.size / 2 - 4 then
				return "the edge"
			end
			return nil
		end)).toEqual({})
	end)

	it("keeps them off the patrol's loop, the Map Stone's landing, the watch, the props by it and the crops", function()
		local walls = {}
		for _, entry in WorldModels.active(true) do
			local p = entry.placement
			if p.fieldWatch == "kupiecka" or p.dresses == "fieldwatch_kupiecka" then
				for _, piece in WorldModels.footprint(entry.geo, entry.place) do
					table.insert(walls, { p.id, piece.pts })
				end
			end
		end
		expect(#walls > 10).toBe(true)
		expect(each(function(t)
			local x, z, r = t[2], t[3], t[4]
			for _, patrol in site.patrols do
				local loop = table.clone(patrol.points)
				table.insert(loop, loop[1])
				if TownGeom.lineDist(loop, x, z) < r + 3 then
					return "the patrol"
				end
			end
			if math.sqrt((x - site.stone.x) ^ 2 + (z - site.stone.z) ^ 2) < r + 3.5 then
				return "the landing"
			end
			for _, wall in walls do
				if TownGeom.inPoly(wall[2], x, z) or TownGeom.edgeDist(wall[2], x, z) < r + 0.4 then
					return wall[1]
				end
			end
			for _, s in Farmland.strips("city", true) do
				if Farmland.onStrip(s, x, z, r) then
					return "a crop"
				end
			end
			return nil
		end)).toEqual({})
	end)

	it("is one Build of the open world, small, its undergrowth the client's, only trunks solid", function()
		local function find(on: boolean): any
			for _, b in TownGen.Outside.all(Town.city, TownTerrain.heightAt, on) do
				if b.name == "MerchantMeadow" then
					return b
				end
			end
			return nil
		end
		expect(find(false)).toBeNil()
		local b = assert(find(true), "no MerchantMeadow")
		local solid = 0
		for _, p in b.bp.pieces do
			solid += if p.col then 1 else 0
		end
		expect(solid).toBe(#Meadow.trees)
		expect({ b.bp.shell <= 60, b.bp.detail <= 80, #things >= 50 }).toEqual({ true, true, true })
	end)
end)
