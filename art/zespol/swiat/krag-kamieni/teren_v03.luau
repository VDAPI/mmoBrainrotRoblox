--!strict
-- The bare ground of the Whispering Circle's hill (Data/Lands/millvale, no model on it), in the art's studs over the
-- model's base, for build_v03.py (teren_v03.json: rows from y0 up, a point every `step`):
--   lune run art/zespol/swiat/krag-kamieni/teren_v03.luau > art/zespol/swiat/krag-kamieni/teren_v03.json
-- Run it again if the placement (Data/WorldModels whisper_circle) or the hill (Data/Lands/millvale) moves.
local LandTerrain = require("../../../../src/shared/Logic/LandTerrain")
local Lands = require("../../../../src/shared/Data/Lands")
local WorldModels = require("../../../../src/shared/Logic/WorldModels")

local land = assert(Lands.get("millvale"))
local terrain = assert(LandTerrain.get("millvale")).T
local place: any = nil
for _, entry in WorldModels.active(true) do
	if entry.placement.id == "whisper_circle" then
		place = entry.place
	end
end
local SCALE, BASE = 1.5, 5.4
local X0, X1, Y0, Y1, STEP = -81, 81, -129, 81, 3
local rows = {}
for y = Y0, Y1, STEP do
	local row = {}
	for x = X0, X1, STEP do
		local wx, wz = WorldModels.artPoint(place, x, y)
		table.insert(row, string.format("%.2f", (terrain.height(wx - land.x, wz - land.z) - BASE) / SCALE))
	end
	table.insert(rows, `[{table.concat(row, ",")}]`)
end
print(`\{"x0":{X0},"y0":{Y0},"step":{STEP},"rows":[\n{table.concat(rows, ",\n")}\n]}`)
