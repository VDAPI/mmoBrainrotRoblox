--!strict
-- W30 (owner: "na mapie Niedźwiedzi Jar ... w aktualnym nie ma spadającej wody"): the waterfall of Bear Ravine
-- (MeadowsGen/Water) falls clear of the rock wall from the edge of the plateau into the pool (before, its sheets ran
-- from the lip to the foot of the wall and lay inside the rock), the middle sheet carries the client's falling water
-- ("waterfall"), foam lies on the pool, the wet rocks stay off the curtain and the client hangs its beams on it.
-- Studio review 2026-10-21: the curtain's foot and the foam lay on the pool's shallow rim, which the 4-stud voxels
-- write as dry ground; now they land in water the voxels show (the plunge pool of Data/Terrain/meadows) and the wall
-- round the fall is wet dark rock.

local fs = require("@lune/fs")

local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local Water = require("../src/shared/Logic/MeadowsGen/Water")
local WorldGen = require("../src/shared/Logic/WorldGen")

local describe, it, expect = Test.describe, Test.it, Test.expect

type Vec = { number }

local function ry(deg: number): { number }
	local r = math.rad(deg)
	local c, s = math.cos(r), math.sin(r)
	return { c, 0, s, 0, 1, 0, -s, 0, c }
end

local function apply(a: { number }, v: Vec): Vec
	return {
		a[1] * v[1] + a[2] * v[2] + a[3] * v[3],
		a[4] * v[1] + a[5] * v[2] + a[6] * v[3],
		a[7] * v[1] + a[8] * v[2] + a[9] * v[3],
	}
end

local function waterfall(): any
	local gen = assert(WorldGen.get("meadows"))
	for _, b in gen.all() do
		if b.name == "Waterfall" then
			return b
		end
	end
	error("no Waterfall build on the Meadows")
end

-- World point of the piece-local point `v` of piece `piece` of build `b`.
local function world(b: any, piece: any, v: Vec): Vec
	local frame = ry(b.at.rot)
	local inBuild = apply(piece.r, v)
	local p = apply(frame, { piece.p[1] + inBuild[1], piece.p[2] + inBuild[2], piece.p[3] + inBuild[3] })
	return { b.at.x + p[1], b.at.y + p[2], b.at.z + p[3] }
end

describe("Bear Ravine waterfall (W30)", function()
	it("starts at the edge of the brook's water and ends in the pool", function()
		local g = Water.fallGeometry()
		expect(MeadowsTerrain.water(g.x, g.z) ~= nil).toBe(true)
		expect(MeadowsTerrain.water(g.x + g.dx * g.horiz, g.z + g.dz * g.horiz) ~= nil).toBe(true)
		expect(g.top - g.pool > 12).toBe(true)
		expect(g.horiz > 3 and g.horiz < 20).toBe(true)
	end)

	it("keeps every sheet of falling water out of the rock wall", function()
		local b = waterfall()
		local top = Water.fallGeometry().top
		local sheets = 0
		for _, piece in b.bp.pieces do
			if piece.m == "Glass" then
				sheets += 1
				local w, len, d = piece.size[1], piece.size[2], piece.size[3]
				-- along the sheet (local y) from its top to just above the pool, across its width, on its back face
				for t = -0.5, 0.5, 0.05 do
					for u = -0.5, 0.5, 0.25 do
						local p = world(b, piece, { u * w, t * len, d / 2 })
						local ground = MeadowsTerrain.height(p[1], p[3])
						-- (the top 1.5 studs pour over the edge's bank, the bottom 0.8 go into the pool)
						if p[2] > b.at.y + 0.8 and p[2] < top - 1.5 and p[2] < ground + 0.3 then
							error(
								string.format(
									"sheet in the rock at %.1f, %.1f, %.1f (ground %.1f)",
									p[1],
									p[2],
									p[3],
									ground
								)
							)
						end
					end
				end
			end
		end
		expect(sheets).toBe(3)
	end)

	it("lands in water the voxels show, a stud and more past the foot of the wall", function()
		local g = Water.fallGeometry()
		for _, back in { 0, 1 } do
			local t = g.horiz - back
			local x, z = g.x + g.dx * t, g.z + g.dz * t
			if TerrainLayers.voxelWater(MeadowsTerrain.height, MeadowsTerrain.water, x, z) == nil then
				error(string.format("the foot of the fall on dry voxels at %.1f, %.1f", x, z))
			end
		end
	end)

	it("lays the foam on the water, never on a dry bank (where it shows over the ground)", function()
		local b = waterfall()
		local foams = 0
		for _, piece in b.bp.pieces do
			if piece.s == "ball" and piece.m == "SmoothPlastic" then
				foams += 1
				local sx, sz = piece.size[1], piece.size[3]
				for u = -0.45, 0.45, 0.05 do
					for v = -0.45, 0.45, 0.05 do
						if u * u + v * v <= 0.2 then
							local p = world(b, piece, { u * sx, 0, v * sz })
							if
								MeadowsTerrain.height(p[1], p[3]) < p[2]
								and TerrainLayers.voxelWater(
										MeadowsTerrain.height,
										MeadowsTerrain.water,
										p[1],
										p[3]
									)
									== nil
							then
								error(string.format("foam on dry ground at %.1f, %.1f, %.1f", p[1], p[2], p[3]))
							end
						end
					end
				end
			end
		end
		expect(foams).toBe(2)
	end)

	it("turns the wall beside the fall to wet dark rock and leaves the rest of the ravine as it was", function()
		local g = Water.fallGeometry()
		local wall = 0
		for t = 0.5, 4, 0.5 do
			for _, u in { -9, -6, 6, 9 } do
				local x, z = g.x + g.dx * t - g.dz * u, g.z + g.dz * t + g.dx * u
				local h = MeadowsTerrain.height(x, z)
				if MeadowsTerrain.water(x, z) == nil and h < g.top - 2 then
					wall += 1
					expect(MeadowsTerrain.material(x, z)).toBe("Basalt")
				end
			end
		end
		expect(wall > 10).toBe(true)
		for _, p in { { 690, 296 }, { 640, 270 }, { 560, 282 }, { 718, 330 } } do
			expect(MeadowsTerrain.material(p[1], p[2]) ~= "Basalt").toBe(true)
		end
	end)

	it("tags the middle sheet for the falling water and the pool for foam", function()
		local b = waterfall()
		local tags: { [string]: number } = {}
		for _, piece in b.bp.pieces do
			if piece.tag then
				tags[piece.tag] = (tags[piece.tag] or 0) + 1
			end
		end
		expect(tags.waterfall).toBe(1)
		expect(tags.foam).toBe(1)
	end)

	it("keeps the wet rocks off the curtain", function()
		local b = waterfall()
		local F = Water.FALL
		local reach = F.sideAt + F.side / 2
		local foot = -Water.fallGeometry().horiz
		for _, slot in b.bp.kits do
			-- beside the curtain (the stones further out in the pool lie past its foot)
			if slot.key == "rock" and slot.p[3] > foot - 3 then
				-- a rock is at most 1.5 x its size wide (Kit.rock)
				expect(math.abs(slot.p[1]) - slot.s * 0.75 >= reach - 0.01).toBe(true)
			end
		end
	end)

	it("hangs curved falling-water beams with scrolling streaks on the client, fewer on low graphics", function()
		local fx = fs.readFile("src/client/Controllers/TownFxController.luau")
		expect(string.find(fx, "addFallBeams(part)", 1, true) ~= nil).toBe(true)
		expect(string.find(fx, "TextureMode = Enum.TextureMode.Wrap", 1, true) ~= nil).toBe(true)
		expect(string.find(fx, "FALL_STREAKS * quality.particles", 1, true) ~= nil).toBe(true)
	end)
end)

-- Owner 2026-12-08 (the pond under the waterfall "pobugowane"): the voxel water at the lip of the fall stood over the
-- drop as a sheer wall of water. The lip of a drop is written as the drop's ground (TerrainLayers.voxels, lipLow).
describe("the lip of a drop (2026-12-08)", function()
	it("hangs no water over the waterfall's drop", function()
		local x0, z0, n, ny, yb = 728, 240, 12, 18, -24
		local v = MeadowsTerrain.voxels(x0, z0, n, n, yb, ny)
		local M, O = v.materials, v.occupancy
		local hanging = {}
		for i = 1, n do
			for j = 1, ny do
				for k = 1, n do
					if M[i][j][k] == "Water" and O[i][j][k] >= 0.125 then
						for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
							local a, c = i + d[1], k + d[2]
							if a >= 1 and a <= n and c >= 1 and c <= n and O[a][j][c] == 0 then
								table.insert(hanging, `{x0 + 4 * (i - 1)},{yb + 4 * (j - 1)},{z0 + 4 * (k - 1)}`)
							end
						end
					end
				end
			end
		end
		expect(table.concat(hanging, " ")).toBe("")
	end)

	it("ends a pool on a ledge at a sill of the drop's ground, and voxelWater agrees", function()
		-- a pool on a ledge (ground 10, water 12) over a cliff from x = 8 down to -10
		local function height(x: number, _z: number): number
			return if x < 8 then 10 else -10
		end
		local function water(x: number, z: number): number?
			return if height(x, z) > 0 then 12 else nil
		end
		local v = TerrainLayers.voxels(function(x: number, z: number): (number, any)
			return height(x, z), nil
		end, function(_x: number, _z: number, h: number): string
			return if h > 0 then "Sand" else "Rock"
		end, function(x: number, z: number): number?
			return water(x, z)
		end, -8, 0, 4, 1, -12, 8)
		-- cells x -8..-4, -4..0, 0..4 (the pool) and 4..8 (the lip), past 8 the cliff; y 8..12 holds the water
		local j = 6
		for i = 1, 3 do
			expect(v.materials[i][j][1]).toBe("Water")
		end
		expect(v.materials[4][j][1]).toBe("Rock")
		expect(v.occupancy[4][j][1]).toBe(v.occupancy[3][j][1])
		expect(v.occupancy[4][j][1] > 0.4).toBe(true)
		expect(TerrainLayers.voxelWater(height, water, -2, 2)).toBe(12)
		expect(TerrainLayers.voxelWater(height, water, 6, 2)).toBe(nil)
	end)
end)
