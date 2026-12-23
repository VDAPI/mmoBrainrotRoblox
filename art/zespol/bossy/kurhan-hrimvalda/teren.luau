-- Heights of the Frost Peaks round the world boss's spot (490, 360), a 6-stud grid: lune run teren.luau > teren.csv
local RegionTerrain = require("../../../../src/shared/Logic/RegionTerrain")
local S = require("../../../../src/shared/Data/Terrain/frostpeak")
local A = require("../../../../src/shared/Data/Areas/frostpeak")
local T = RegionTerrain.new(S, A)
for z = 60, 660, 6 do
	local r = {}
	for x = -50, 850, 6 do
		table.insert(r, string.format("%.1f", T.height(x, z)))
	end
	print(table.concat(r, ","))
end
