--!strict
-- How much of the caves' Blender models the drawn terrain hides (2026-12-24, after the game's screenshots): every mesh
-- of a placement is sampled on a 5 x 5 x 5 grid of its box against the rock Roblox draws (trilinear between the cells
-- of CaveTerrain.voxels, drawn up to the next cell's centre) and against the plan's own rooms (CaveTerrain.column).
-- `lune run tools/maps/cavebury.luau [map]`: the models hidden at least a fifth more than the plan hides them.

local process = require("@lune/process")

local CaveModels = require("../../src/shared/Logic/CaveModels")
local CaveTerrain = require("../../src/shared/Logic/CaveTerrain")
local Data = require("../../src/shared/Data/CaveModels")

local EDGE = 0.05 -- interpolated fill from which the rock is drawn

for id, map in Data.maps do
	if process.args[1] and process.args[1] ~= id then
		continue
	end
	local T = assert(CaveTerrain.get(id))
	local V = T.VOXEL
	local x0 = -math.ceil(T.HALF / V) * V
	local n, ny = -x0 * 2 // V, (T.TOP - T.BOTTOM) // V
	local vox = T.voxels(x0, x0, n, n, T.BOTTOM, ny)
	local function fill(i: number, j: number, k: number): number
		if i < 1 or k < 1 or i > n or k > n or j < 1 or j > ny then
			return 1
		end
		local m = vox.materials[i][j][k]
		return if m == "Air" or m == "Water" then 0 else vox.occupancy[i][j][k]
	end
	local function rock(x: number, y: number, z: number): boolean
		local fx, fy, fz = (x - x0) / V + 0.5, (y - T.BOTTOM) / V + 0.5, (z - x0) / V + 0.5
		local i, j, k = math.floor(fx), math.floor(fy), math.floor(fz)
		local a, b, c = fx - i, fy - j, fz - k
		local sum = 0
		for di = 0, 1 do
			for dj = 0, 1 do
				for dk = 0, 1 do
					sum += fill(i + di, j + dj, k + dk) * (if di == 1 then a else 1 - a) * (if dj == 1 then b else 1 - b) * (if dk
							== 1
						then c
						else 1 - c)
				end
			end
		end
		return sum > EDGE
	end
	local rows = {}
	local all, hidden, planned = 0, 0, 0
	for _, place in map.place do
		local total, drawn, plan = 0, 0, 0
		for _, mesh in CaveModels.model(place.model).meshes do
			for a = -2, 2 do
				for b = -2, 2 do
					for c = -2, 2 do
						local x, y, z = CaveModels.point(place, {
							mesh.c[1] + mesh.s[1] * a * 0.24,
							mesh.c[2] + mesh.s[2] * b * 0.24,
							mesh.c[3] + mesh.s[3] * c * 0.24,
						})
						total += 1
						if rock(x, y, z) then
							drawn += 1
						end
						local col = T.column(x, z)
						if not col.open or y < col.floor or y > col.ceiling then
							plan += 1
						end
					end
				end
			end
		end
		all += total
		hidden += drawn
		planned += plan
		local high = 0
		for _, mesh in CaveModels.model(place.model).meshes do
			high = math.max(high, (mesh.c[3] + mesh.s[3] / 2) * place.s[3])
		end
		-- (what lies flat is drawn on the floor: the interpolation is too coarse for it)
		if high > 3 and drawn / total - plan / total >= 0.2 then
			table.insert(rows, {
				d = drawn / total - plan / total,
				text = string.format(
					"  %-30s at %6.0f %5.0f %6.0f  hidden %3.0f %%, by plan %3.0f %%",
					place.model,
					place.p[1],
					place.p[2],
					place.p[3],
					drawn / total * 100,
					plan / total * 100
				),
			})
		end
	end
	table.sort(rows, function(a, b)
		return a.d > b.d
	end)
	print(
		string.format(
			"%s: hidden %.0f %%, by plan %.0f %%, %d models worse",
			id,
			hidden / all * 100,
			planned / all * 100,
			#rows
		)
	)
	for i = 1, math.min(#rows, 12) do
		print(rows[i].text)
	end
end
