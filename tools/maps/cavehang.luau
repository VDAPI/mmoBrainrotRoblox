--!strict
-- Models of the caves that hang (nothing of them near the floor) without touching the rock Roblox draws (2026-12-24,
-- after the game's screenshots: stalactites and roots stood in the air under the ceiling).
-- `lune run tools/maps/cavehang.luau [map]`: every such placement with the gap in studs over its highest mesh.

local process = require("@lune/process")

local CaveModels = require("../../src/shared/Logic/CaveModels")
local CaveTerrain = require("../../src/shared/Logic/CaveTerrain")
local Data = require("../../src/shared/Data/CaveModels")

local OFF_FLOOR = 7 -- studs over the floor from which a model hangs
local LOOSE = 0.5 -- a gap that shows

for id, map in Data.maps do
	if process.args[1] and process.args[1] ~= id then
		continue
	end
	local T = assert(CaveTerrain.get(id))
	for _, place in map.place do
		local low, gap = math.huge, math.huge
		for _, mesh in CaveModels.model(place.model).meshes do
			for a = -1, 1 do
				for b = -1, 1 do
					local x, y, z = CaveModels.point(place, {
						mesh.c[1] + mesh.s[1] * a * 0.4,
						mesh.c[2] + mesh.s[2] * b * 0.4,
						mesh.c[3] + mesh.s[3] / 2,
					})
					local c = T.column(x, z)
					if c.open then
						low = math.min(low, y - mesh.s[3] * place.s[3] - c.floor)
						gap = math.min(gap, c.ceiling - y)
					else
						gap = math.min(gap, 0)
					end
				end
			end
		end
		if low > OFF_FLOOR and gap > LOOSE and gap < 200 then
			print(
				string.format(
					"%-18s %-32s at %6.0f %5.1f %6.0f  gap %.1f",
					id,
					place.model,
					place.p[1],
					place.p[2],
					place.p[3],
					gap
				)
			)
		end
	end
end
