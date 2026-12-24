-- Heights of the Frost Peaks round the world boss's place (v4: the middle at 680, 304), a 6-stud grid, with the South
-- Ridge's east end slimmed as WPISY.md proposes (its peak behind the Hold keeps its 116). Run it in a checkout of the
-- newest game (the Hold and its ridge are there): lune run teren.luau > teren.csv
local RegionTerrain = require("../../../../src/shared/Logic/RegionTerrain")
local S = require("../../../../src/shared/Data/Terrain/frostpeak") :: any
local A = require("../../../../src/shared/Data/Areas/frostpeak")

local SLIM = { -- x of today's point -> the new point
	[210] = { 210, 310, 84, 66 },
	[266] = { 262, 314, 116, 64 },
	[322] = { 316, 306, 60, 48 },
	[372] = { 352, 292, 20, 40 },
	[404] = { 378, 282, 6, 36 },
}
local shape = table.clone(S)
local ridges = {}
for i, ridge in S.ridges do
	local r = table.clone(ridge)
	if i == 2 then -- the South Ridge
		local pts = {}
		for _, p in ridge.pts do
			table.insert(pts, SLIM[p[1]] or p)
		end
		r.pts = pts
	end
	ridges[i] = r
end
shape.ridges = ridges

local T = RegionTerrain.new(shape, A)
for z = -100, 760, 6 do
	local r = {}
	for x = -80, 940, 6 do
		table.insert(r, string.format("%.1f", T.height(x, z)))
	end
	print(table.concat(r, ","))
end
