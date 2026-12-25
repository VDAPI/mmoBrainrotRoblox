--!strict
-- The Meadows' ground south of the circle, in the art's studs over the model's base, for the path of build.py
-- (teren.json: rows from y0 up, a point every `step`):
--   lune run art/zespol/swiat/krag-kamieni/teren.luau > art/zespol/swiat/krag-kamieni/teren.json
-- Run it again if the placement (Data/WorldModels whisper_circle: at, scale) or the ridge (Data/Terrain/meadows) moves.
local MapTerrain = require("../../../../src/shared/Logic/MapTerrain")
local AT, SCALE, BASE = { -345, -150 }, 1.5, 11.97
local X0, X1, Y0, Y1, STEP = -20, 20, -116, -28, 2
local rows = {}
for y = Y0, Y1, STEP do
	local row = {}
	for x = X0, X1, STEP do
		local h = assert(MapTerrain.height("meadows", AT[1] + x * SCALE, AT[2] - y * SCALE))
		table.insert(row, string.format("%.2f", (h - BASE) / SCALE))
	end
	table.insert(rows, `[{table.concat(row, ",")}]`)
end
print(`\{"x0":{X0},"y0":{Y0},"step":{STEP},"rows":[\n{table.concat(rows, ",\n")}\n]}`)
