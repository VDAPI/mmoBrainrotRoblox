--!strict
-- 2026-12-25 (owner fell into the Cathedral's terrace; the plaza's ways down stood off the ground; the Royal Ramp went
-- through the houses): under every floor a player sees in the city's Blender buildings and on the bridges there is a
-- solid or the ground (tests/data/townfloors, tools/kit/town_floors.py), the Four Paths plaza's ways meet the lawn, and
-- no ramp, stairs or bridge crosses another one or a house.

local Floors: { [string]: { string } } = require("./data/townfloors") :: any
local ModelFrame = require("../src/shared/Logic/ModelFrame")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city = Town.city
local HOLD = 0.9 -- studs a figure may sink into the floor it sees
local OVER = 3.5 -- studs a solid may stand over it (a kerb, a bench, a pillar's foot: tools/kit/town_floors.py)
local STEP = 0.7 -- studs from the end of a way to the lawn

-- The top of a solid over the point, or nil (tools/kit/town_floors.py `solids`).
local function top(c: any, x: number, y: number): number?
	if c.kind == "cyl" then
		return if math.sqrt((x - c.c[1]) ^ 2 + (y - c.c[2]) ^ 2) <= c.r then c.z[2] else nil
	elseif c.kind == "slab" then
		if x < c.a[1] - 0.3 or x > c.b[1] + 0.3 or y < c.y[1] or y > c.y[2] then
			return nil
		end
		return c.a[2] + (c.b[2] - c.a[2]) * (x - c.a[1]) / (c.b[1] - c.a[1])
	end
	local lx, ly = x, y
	if c.yaw then
		local cx, cy, r = (c.x[1] + c.x[2]) / 2, (c.y[1] + c.y[2]) / 2, -math.rad(c.yaw)
		local dx, dy = x - cx, y - cy
		lx, ly = cx + dx * math.cos(r) - dy * math.sin(r), cy + dx * math.sin(r) + dy * math.cos(r)
	end
	if
		lx < c.x[1] - 0.02
		or lx > c.x[2] + 0.02
		or ly < math.min(c.y[1], c.y[2]) - 0.02
		or ly > math.max(c.y[1], c.y[2]) + 0.02
	then
		return nil
	end
	if c.kind == "ramp" then
		return c.z[1] + (ly - c.y[1]) / (c.y[2] - c.y[1]) * (c.z[2] - c.z[1])
	end
	return c.z[2]
end

type Site = { place: ModelFrame.Place, collide: { any } }
local sites: { [string]: Site } = {}
for _, model in Town.models do
	sites[model.id] = { place = model, collide = model.geo.collide }
end
for _, bridge in city.bridges do
	local data = Town.bridgeModels[bridge.id]
	if data then
		sites[bridge.id] = { place = ModelFrame.bridge(bridge), collide = data.collide }
	end
end

local function held(site: Site, x: number, y: number, h: number): boolean
	local px, pz = ModelFrame.point(site.place, x, y)
	local function holds(at: number): boolean
		return at >= h - HOLD and at <= h + OVER
	end
	if holds(TownTerrain.heightAt(px, pz) - site.place.y) then
		return true
	end
	for _, c in site.collide do
		local t = top(c, x, y)
		if t and holds(t) then
			return true
		end
	end
	return false
end

T.describe("City floors (2026-12-25)", function()
	T.it("hold a figure wherever a floor is seen", function()
		local bad, seen = {}, 0
		for id, rows in Floors do
			local site = sites[id]
			local open, first = 0, ""
			for _, row in rows do
				local y, runs = string.match(row, "^(%-?%d+):(.*)$")
				for x0, x1, h in string.gmatch(runs :: string, "(%-?%d+),(%-?%d+),(%-?[%d%.]+)") do
					for x = tonumber(x0) :: number, tonumber(x1) :: number, 2 do
						seen += 1
						if not held(site, x, tonumber(y) :: number, tonumber(h) :: number) then
							open += 1
							first = `{x}, {y} at {h}`
						end
					end
				end
			end
			if open > 0 then
				table.insert(bad, `{id}: {open} open, one at {first}`)
			end
		end
		T.expect(bad).toEqual({})
		T.expect(seen > 10000).toBe(true)
	end)

	T.it("cover the Cathedral's terrace by its fire bowls", function()
		for x = -28, 28, 4 do
			for y = -23, -7, 4 do
				T.expect(held(sites.swiatynia, x, y, 9)).toBe(true)
			end
		end
	end)

	T.it("lead off the Four Paths plaza onto the lawn on all four sides", function()
		-- the last stud of each way: its height in the art, and the points of the ground just past it
		local ways = {
			{ x = -49, y = 1, h = -0.4 },
			{ x = 39, y = 1, h = -1.6 },
			{ x = 0, y = 39, h = 5.8 },
			{ x = 0, y = -66, h = -10.3 },
		}
		for _, way in ways do
			local px, pz = ModelFrame.point(sites.plac.place, way.x, way.y)
			local ground = TownTerrain.heightAt(px, pz) - sites.plac.place.y
			T.expect(ground <= way.h + 0.1 and ground >= way.h - STEP).toBe(true)
		end
	end)
end)

T.describe("City ramps, stairs and bridges (2026-12-25)", function()
	type Way = { id: string, x: number, z: number, w: number, d: number, rot: number }
	local ways: { Way } = {}
	for _, ramp in city.terrain.ramps do
		local a, b = ramp.pts[1], ramp.pts[#ramp.pts]
		local dx, dz = b[1] - a[1], b[2] - a[2]
		table.insert(ways, {
			id = ramp.id,
			x = (a[1] + b[1]) / 2,
			z = (a[2] + b[2]) / 2,
			w = ramp.w,
			d = math.sqrt(dx * dx + dz * dz),
			rot = math.deg(math.atan2(dx, dz)),
		})
	end
	for _, bridge in city.bridges do
		table.insert(ways, {
			id = bridge.id,
			x = bridge.x,
			z = bridge.z,
			w = bridge.w,
			d = bridge.len,
			rot = bridge.rot,
		})
	end
	-- the points of a way, every second stud
	local function crosses(way: Way, poly: { any }): boolean
		local r = math.rad(way.rot)
		for u = -way.w / 2 + 0.5, way.w / 2 - 0.5, 1 do
			for v = -way.d / 2 + 0.5, way.d / 2 - 0.5, 1 do
				local x = way.x + u * math.cos(r) + v * math.sin(r)
				local z = way.z - u * math.sin(r) + v * math.cos(r)
				if TownGeom.inPoly(poly, x, z) then
					return true
				end
			end
		end
		return false
	end

	T.it("cross neither each other nor a house", function()
		local bad = {}
		for i, way in ways do
			for j = i + 1, #ways do
				local other = ways[j]
				if crosses(way, TownGeom.rect(other.x, other.z, other.w, other.d, other.rot)) then
					table.insert(bad, `{way.id} and {other.id}`)
				end
			end
			for _, lot in city.lots do
				if crosses(way, TownGeom.rect(lot.x, lot.z, lot.w, lot.d, lot.rot)) then
					table.insert(bad, `{way.id} and the house {lot.id}`)
				end
			end
		end
		T.expect(bad).toEqual({})
	end)
end)
