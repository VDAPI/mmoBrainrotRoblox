--!strict
-- S3 open world map (audit R01 mapa-okno, owner 2026-12-25): Logic/WorldMapView, the one-world view's geometry.

local Maps = require("../src/shared/Data/Maps")
local T = require("./Test")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local Lands = require("../src/shared/Data/Lands")
local WorldPicture = require("../src/shared/Data/WorldPicture")
local WorldWays = require("../src/shared/Data/WorldWays")
local WorldMapView = require("../src/shared/Logic/WorldMapView")

T.describe("WorldMapView", function()
	T.it("places every open region at its world origin inside the bounds", function()
		local regions = WorldMapView.regions(true)
		T.expect(#regions).toBe(#WorldLayout.PROTO_OPEN)
		local b = WorldMapView.bounds(true)
		for _, r in regions do
			local at = Maps.origin(r.id, true) :: any
			T.expect(r.cx).toBe(at.x)
			T.expect(r.cz).toBe(at.z)
			T.expect(r.cx - r.side / 2 >= b.x0).toBe(true)
			T.expect(r.cx + r.side / 2 <= b.x1).toBe(true)
			T.expect(r.cz - r.side / 2 >= b.z0).toBe(true)
			T.expect(r.cz + r.side / 2 <= b.z1).toBe(true)
		end
		T.expect(math.abs(b.w - (b.x1 - b.x0)) < 1e-6).toBe(true)
	end)

	T.it("marks passes into higher regions with the higher region's first level", function()
		local passes = WorldMapView.passes(true)
		T.expect(#passes >= 3).toBe(true)
		for _, pass in passes do
			local a, b = Maps.get(pass.from) :: any, Maps.get(pass.to) :: any
			-- the way's own level (Data/WorldWays minLevel): a shortcut may ask more than the higher region
			local wayLevel = nil
			for _, way in WorldWays do
				if way.id == pass.id then
					wayLevel = way.minLevel
				end
			end
			T.expect(pass.level).toBe(wayLevel or math.max(a.minLevel, b.minLevel))
			T.expect(pass.level >= math.max(a.minLevel, b.minLevel)).toBe(true)
			T.expect(pass.level > math.min(a.minLevel, b.minLevel)).toBe(true)
			T.expect(WorldMapView.locked(pass, pass.level - 1)).toBe(true)
			T.expect(WorldMapView.locked(pass, pass.level)).toBe(false)
		end
		-- the Meadows' road from the city is no pass (both start at level 1)
		for _, pass in passes do
			T.expect(pass.id ~= "city_meadows").toBe(true)
		end
	end)

	T.it("finds the region under a world point", function()
		for _, r in WorldMapView.regions() do
			T.expect(WorldMapView.regionAt(r.cx, r.cz)).toBe(r.id)
		end
	end)

	T.it("covers the picture's frame with its tiles, the city's own one inside", function()
		local b = WorldMapView.bounds()
		T.expect(#WorldPicture.tiles).toBe(WorldPicture.COLUMNS * WorldPicture.ROWS)
		T.expect(WorldPicture.COLUMNS * WorldPicture.TILE).toBe(b.w)
		T.expect(WorldPicture.ROWS * WorldPicture.TILE).toBe(b.h)
		local city = WorldPicture.city
		T.expect(city.x >= b.x0 and city.x + city.w <= b.x1 and city.z >= b.z0 and city.z + city.h <= b.z1).toBe(true)
	end)

	T.it("has every land on the picture, with room for its mountains", function()
		local b = WorldMapView.bounds()
		for _, land in Lands.list do
			local inside = land.x - land.hx - 300 >= b.x0
				and land.x + land.hx + 300 <= b.x1
				and land.z - land.hz - 300 >= b.z0
				and land.z + land.hz + 300 <= b.z1
			T.expect({ land.id, inside }).toEqual({ land.id, true })
		end
	end)

	T.it("shows only the tiles the view touches, from the middle zoom on", function()
		local far, farCity = WorldMapView.tiles(0, 0, 0.08, 1120, 700)
		T.expect(next(far)).toBe(nil)
		T.expect(farCity).toBe(false)
		-- the city from close by: one tile (the frame's second column, third row) and the city's own
		local near, nearCity = WorldMapView.tiles(100, -700, 1, 800, 600)
		T.expect(near[10]).toBe(true)
		local n = 0
		for _ in near do
			n += 1
		end
		T.expect(n).toBe(1)
		T.expect(nearCity).toBe(true)
		local _, away = WorldMapView.tiles(1608, 0, 1, 400, 400)
		T.expect(away).toBe(false)
		-- the whole frame: every tile
		local b = WorldMapView.bounds()
		local all = WorldMapView.tiles(b.cx, b.cz, 0.2, b.w, b.h)
		for i in WorldPicture.tiles do
			T.expect(all[i]).toBe(true)
		end
	end)

	T.it("zooms out to the whole world, a phone not past its limit", function()
		local b = WorldMapView.bounds()
		local pc = WorldMapView.farthest(1120, 700, false)
		T.expect(b.w * pc <= 1120 + 1e-6 and b.h * pc <= 700 + 1e-6).toBe(true)
		T.expect(WorldMapView.farthest(780, 330, true)).toBe(WorldMapView.PHONE_FARTHEST)
		T.expect(WorldMapView.fit(10, 10, 1120, 700)).toBe(WorldMapView.CLOSEST)
	end)

	T.it("keeps the point under the pointer when it zooms", function()
		local x, z = WorldMapView.zoomAt(100, -50, 0.3, 0.9, 200, -120)
		T.expect(math.abs((100 + 200 / 0.3) - (x + 200 / 0.9)) < 1e-6).toBe(true)
		T.expect(math.abs((-50 - 120 / 0.3) - (z - 120 / 0.9)) < 1e-6).toBe(true)
	end)

	T.it("does not let the world slide out of the view", function()
		local b = WorldMapView.bounds()
		-- wider than the world: its middle; closer: up to SLACK past the edge
		local x, z = WorldMapView.clampMiddle(1e6, 1e6, 0.07, 1120, 700)
		T.expect(x).toBe(b.cx)
		T.expect(z < b.z1).toBe(true)
		x = WorldMapView.clampMiddle(-1e6, 0, 1, 1000, 700)
		T.expect(x).toBe(b.x0 + 1000 * (0.5 - WorldMapView.SLACK))
		x, z = WorldMapView.clampMiddle(10, 20, 1, 1000, 700)
		T.expect(x).toBe(10)
		T.expect(z).toBe(20)
	end)

	T.it("dots a route evenly over its bends, inside the view only", function()
		local line = { { 0, 0 }, { 25, 0 }, { 25, 25 } }
		local dots = WorldMapView.dots(line, 10, -100, -100, 100, 100, 50)
		T.expect(#dots).toBe(4)
		T.expect(dots[1][1]).toBe(10)
		T.expect(dots[3][1]).toBe(25)
		T.expect(math.abs(dots[3][2] - 5) < 1e-6).toBe(true)
		T.expect(#WorldMapView.dots(line, 10, -100, -100, 100, 10, 50)).toBe(3)
		T.expect(#WorldMapView.dots(line, 1, -100, -100, 100, 100, 7)).toBe(7)
	end)
end)
