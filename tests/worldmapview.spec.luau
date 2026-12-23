--!strict
-- S3 open world map (audit R01 mapa-okno P1, P3, P9): Logic/WorldMapView, the one-world view's geometry.

local Maps = require("../src/shared/Data/Maps")
local T = require("./Test")
local WorldLayout = require("../src/shared/Data/WorldLayout")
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

	T.it("fogs only unvisited regions well over the character's level", function()
		local frost = Maps.get("frostpeak") :: any
		T.expect(WorldMapView.fogged("frostpeak", {}, "city", 1)).toBe(true)
		T.expect(WorldMapView.fogged("frostpeak", { frostpeak = true }, "city", 1)).toBe(false)
		T.expect(WorldMapView.fogged("frostpeak", {}, "frostpeak", 1)).toBe(false)
		T.expect(WorldMapView.fogged("frostpeak", nil, "city", frost.minLevel + 10)).toBe(true)
		T.expect(WorldMapView.fogged("city", {}, "meadows", 1)).toBe(false)
	end)

	T.it("finds the region under a world point and shares canvases between the open maps", function()
		for _, r in WorldMapView.regions(true) do
			T.expect(WorldMapView.regionAt(r.cx, r.cz, true)).toBe(r.id)
		end
		T.expect(WorldMapView.shares(WorldMapView.WORLD, "meadows", true)).toBe(true)
		T.expect(WorldMapView.shares("city", "meadows", true)).toBe(true)
		T.expect(WorldMapView.shares("meadows", "meadows")).toBe(true)
		-- a cave keeps its own canvas
		T.expect(WorldMapView.shares("city", "ashen_cave")).toBe(false)
	end)

	T.it("puts a neighbour's name inside its square", function()
		local x, z = WorldMapView.labelSpot("city", "meadows", true)
		local m = WorldMapView.region("meadows", true) :: any
		T.expect(math.abs(x - m.cx) <= m.hx).toBe(true)
		T.expect(math.abs(z - m.cz) <= m.hz).toBe(true)
	end)

	T.it("picks zooms that keep the studs per pixel close across a switch", function()
		local zooms = { 0.45, 0.7, 1, 1.6, 2.5, 4 }
		-- zooming in from 0.17 px/stud onto a canvas of 0.377 px/stud: 0.7 (0.26) is the first clearly closer one
		T.expect(WorldMapView.pickZoom(zooms, 0.377, 0.17, 1)).toBe(2)
		-- zooming out from 0.17 onto a canvas of 0.168: 0.7 (0.118) is the first clearly farther one
		T.expect(WorldMapView.pickZoom(zooms, 0.168, 0.17, -1, 1, 3)).toBe(2)
		T.expect(WorldMapView.pickZoom(zooms, 0.168, 0.01, -1, 1, 3)).toBe(1)
		T.expect(WorldMapView.pickZoom(zooms, 0.377, 99, 1)).toBe(6)
		T.expect(WorldMapView.fitZoom(zooms, 1000, 1000, 800, 600, 3)).toBe(1)
		T.expect(WorldMapView.fitZoom(zooms, 800, 800, 800, 600, 3)).toBe(2)
		T.expect(WorldMapView.levelOf(WorldMapView.WORLD, 5, 3)).toBe("world")
		T.expect(WorldMapView.levelOf("meadows", 3, 3)).toBe("region")
		T.expect(WorldMapView.levelOf("meadows", 4, 3)).toBe("local")
	end)

	T.it("tells a place in a land behind the city (the Mill Village) from the map's own canvas", function()
		T.expect(WorldMapView.offCanvas("meadows", -2119, 1154)).toBe(true)
		T.expect(WorldMapView.offCanvas("meadows", -758, 35)).toBe(false)
		T.expect(WorldMapView.offCanvas("city", 0, 0)).toBe(false)
		T.expect(WorldMapView.offCanvas("meadows_cave", 5000, 0)).toBe(false)
		-- the world canvas has the place inside its bounds
		local wx, wz = WorldMapView.toWorld("meadows", -2119, 1154)
		local b = WorldMapView.bounds()
		T.expect(assert(wx, "wx")).toBeBetween(b.x0, b.x1)
		T.expect(assert(wz, "wz")).toBeBetween(b.z0, b.z1)
	end)
end)
