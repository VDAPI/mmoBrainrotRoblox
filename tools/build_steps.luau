--!strict
-- 2026-12-24 (perf/budowa): the world build's pure work outside the terrain blocks (tools/terrain_perf.luau measures
-- those): the generators, the walls' and the sketch's contours, the filler, the passes, the lands, the tunnels. Each
-- step is run as World/WorldBuilder runs it (Logic/Steps) and timed: its seconds, and the longest stretch of it without a
-- pause, which is what the server stands still for at worst. Steps over 20 ms are printed, then the worst stretches.
--   LUNE_LUAU_JIT=false lune run tools/build_steps.luau          (the interpreter, as in Studio)

local Steps = require("../src/shared/Logic/Steps")
require("../src/shared/Data/Spawns") -- (as on the server: the services loaded it, and with it the terrains, before the build)
local total = 0
local worst: { { name: string, ms: number } } = {}
local function t(name: string, f: () -> any): any
	local stretch, work = 0, 0
	local at = os.clock()
	local function lap()
		local d = os.clock() - at
		stretch = math.max(stretch, d)
		work += d
		at = os.clock()
	end
	local r = Steps.run(f, lap)
	lap()
	total += work
	table.insert(worst, { name = name, ms = stretch * 1000 })
	if work > 0.02 then
		print(string.format("%-38s %7.3f s, longest stretch %6.1f ms", name, work, stretch * 1000))
	end
	return r
end
local CaveTunnel = require("../src/shared/Logic/CaveTunnel")
local MT = require("../src/shared/Logic/MeadowsTerrain")
local RT = require("../src/shared/Logic/RegionTerrain")
local TT = require("../src/shared/Logic/TownTerrain")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownSketch = require("../src/shared/Logic/TownSketch")
local LT = require("../src/shared/Logic/LandTerrain")
local LandGen = require("../src/shared/Logic/LandGen")
local Lands = require("../src/shared/Data/Lands")
local WorldGen = require("../src/shared/Logic/WorldGen")
local WorldSeam = require("../src/shared/Logic/WorldSeam")
local FT = require("../src/shared/Logic/FillerTerrain")
local WF = require("../src/shared/Logic/WorldFiller")
local PassTerrain = require("../src/shared/Logic/PassTerrain")
local PassGap = require("../src/shared/Logic/PassGap")
local TunnelWay = require("../src/shared/Logic/TunnelWay")
local CaveTerrain = require("../src/shared/Logic/CaveTerrain")
local WorldWays = require("../src/shared/Data/WorldWays")
local function region(id: string, T: any)
	local rim = T.rim
	t(id .. " blockClip", function()
		return WorldSeam.blockClip(id)
	end)
	if rim then
		local segs = t(id .. " rim.walls", function()
			return rim.walls()
		end)
		if T.passCut then
			t(id .. " passCut", function()
				return T.passCut(segs)
			end)
		end
		t(id .. " clipWalls", function()
			return WorldSeam.clipWalls(id, segs)
		end)
	end
	local gen = WorldGen.get(id) :: any
	t(id .. " gen.all", gen.all)
	t(id .. " gen.trees", gen.trees)
	t(id .. " gen.nodes", gen.nodes)
	if rim then
		for _, b in { 50, 140, 230, 320 } do
			t(`{id} contour {b}`, function()
				local l = rim.contour(b, 16)
				return l
			end)
		end
	end
	t(id .. " gen.sketch", gen.sketch)
end
t("city gen", function()
	return TownGen.all(Town.city, TT.heightAt)
end)
t("city sketch", function()
	return TownSketch.shapes()
end)
region("meadows", MT)
for _, id in WorldGen.maps() do
	if CaveTerrain.has(id) then
		local C = t(id .. " terrain get", function()
			return CaveTerrain.get(id)
		end)
		local g = WorldGen.get(id) :: any
		t(id .. " all", g.all)
		t(id .. " nodes", g.nodes)
		t(id .. " sketch", g.sketch)
		t(id .. " outline", function()
			return C.outline(8)
		end)
	end
end
local filler = t("filler get", function()
	return FT.get()
end)
t("filler walls", function()
	return filler.walls()
end)
t("passgap all", function()
	return PassGap.all()
end)
for _, way in WorldWays do
	local pass = t("pass get " .. way.id, function()
		return PassTerrain.get(way.id)
	end)
	if pass then
		t("pass walls " .. way.id, function()
			return WorldSeam.clipOffLands(pass.walls())
		end)
		t("pass props " .. way.id, function()
			return pass.props()
		end)
	end
end
for _, land in Lands.active() do
	local L = t(land.id .. " land get", function()
		return LT.get(land.id)
	end)
	t(land.id .. " clip", function()
		return WorldSeam.blockClip(land.id)
	end)
	if L.T.rim then
		t(land.id .. " walls", function()
			return WorldSeam.clipWalls(land.id, L.T.rim.walls())
		end)
	end
	t(land.id .. " gen", function()
		return LandGen.get(land.id)
	end)
end
for _, id in { "ashen", "coast", "duskwood", "frostpeak" } do
	local T = t(id .. " terrain get", function()
		return RT.get(id)
	end)
	region(id, T)
end
for _, w in TunnelWay.all() do
	t("tunnel carve " .. w.id, function()
		return TunnelWay.carve(w, function()
			return true
		end)
	end)
	t("tunnel paths " .. w.id, function()
		return TunnelWay.paths(w)
	end)
	t("tunnel props " .. w.id, function()
		return TunnelWay.props(w, function()
			return true
		end)
	end)
end
table.sort(worst, function(a, b)
	return a.ms > b.ms
end)
print(string.format("together %.2f s; the longest stretches:", total))
for i = 1, 12 do
	print(string.format("  %6.1f ms  %s", worst[i].ms, worst[i].name))
end
