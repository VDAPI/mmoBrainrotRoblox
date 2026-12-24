--!strict
local T = require("./Test")
local PassTerrain = require("../src/shared/Logic/PassTerrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownModels = require("../src/shared/Logic/TownModels")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local TownWays = require("../src/shared/Logic/TownWays")
local Town = require("../src/shared/Data/Town")
local vectors = require("./fixtures/cityHeights")

local PASSES = PassTerrain.forMap("city")
local CUTS = TownWays.cuts()
local function openWorldGround(x: number, z: number): boolean
	if TownGeom.inPoly(Town.city.wall, x, z) then
		return false
	end
	local dWall = TownGeom.edgeDist(Town.city.wall, x, z)
	for _, cut in CUTS do
		local _, w = TownWays.apply(cut, x, z, 0, dWall, 0)
		if w > 0 then
			return true
		end
	end
	local _, w = PassTerrain.overlay(PASSES, x, z, 0)
	if w > 0 or math.abs(z) > 480 or math.abs(x) > 480 then
		return true
	end
	-- owner 2026-12-17 (Szepczące Łąki round the city): every side opens onto the lands and the Meadows (no outer rim)
	-- and the northern ridge sinks to TownTerrain.OPEN_RIDGE_Y; plan.py keeps the rim and the high ridge
	for _, plateau in Town.city.terrain.plateaus do
		if plateau.id == "ridge" then
			local inRidge = TownGeom.inPoly(plateau.poly, x, z)
			if inRidge or TownGeom.edgeDist(plateau.poly, x, z) < TownTerrain.OPEN_RIDGE_BLEND then
				return true
			end
		end
	end
	return false
end

T.describe("TownTerrain", function()
	T.it("matches the Python reference heights", function()
		local worst, at = 0, ""
		for _, v in vectors do
			-- 2026-12-16: the whole Blender buildings shape their own ground (Logic/TownModels, not in plan.py)
			if TownModels.ground(v[1], v[2], 0) ~= nil then
				continue
			end
			-- 2026-12-17 (one world): outside the walls the open world's ways reshape the plan's ground (the gates'
			-- cuttings, Logic/TownWays; Wolf Gorge, Logic/PassTerrain; the open edges and the low ridge), plan.py not
			if openWorldGround(v[1], v[2]) then
				continue
			end
			local h = TownTerrain.planHeight(v[1], v[2])
			local diff = math.abs(h - v[3])
			if diff > worst then
				worst, at = diff, `{v[1]},{v[2]} lua {h} py {v[3]}`
			end
		end
		if worst > 1e-3 then
			error(`worst {worst} at {at}`)
		end
	end)
	T.it("paints the surface materials from the plan", function()
		local city = Town.city
		local function at(x: number, z: number): string
			return TownTerrain.materialAt(x, z, TownTerrain.heightAt(x, z), 0)
		end
		-- miasto R26: the walks across the Rynek are flagstones, its quarters cobbles
		T.expect(at(city.spawn.x, city.spawn.z)).toBe("Pavement")
		T.expect(at(230, 80)).toBe("Cobblestone")
		T.expect(at(city.arena.x, city.arena.z)).toBe("Sand")
		local known = {}
		for _, name in TownTerrain.MATERIALS do
			known[name] = true
		end
		for _, street in city.streets do
			local a, b = street.pts[1], street.pts[2]
			local m = at((a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
			T.expect(known[m]).toBe(true)
		end
		local river = city.terrain.river.pts[2]
		T.expect(at(river[1], river[2])).toBe("Mud")
		for x = -400, 400, 40 do
			for z = -400, 400, 40 do
				T.expect(known[at(x, z)]).toBe(true)
			end
		end
	end)

	T.it("grows no decoration grass anywhere in the city (lawns are LeafyGrass)", function()
		T.expect(table.find(TownTerrain.MATERIALS, "Grass")).toBe(nil)
		T.expect(TownTerrain.LAWN).toBe("LeafyGrass")
		local lawns = 0
		for x = -440, 440, 8 do
			for z = -440, 440, 8 do
				local m = TownTerrain.materialAt(x, z, TownTerrain.heightAt(x, z), 0)
				if m == "Grass" then
					error(`decoration grass at {x},{z}`)
				elseif m == TownTerrain.LAWN then
					lawns += 1
				end
			end
		end
		T.expect(lawns > 100).toBe(true)
	end)

	T.it("fills voxel blocks for WriteVoxels", function()
		local spawn = Town.city.spawn
		local x0 = math.floor(spawn.x / 4) * 4
		local z0 = math.floor(spawn.z / 4) * 4
		local block = TownTerrain.voxels(x0, z0, 2, 3, -12, 10)
		T.expect(#block.materials).toBe(2)
		T.expect(#block.materials[1]).toBe(10)
		T.expect(#block.materials[1][1]).toBe(3)
		-- 2026-10-31: the cells are filled half a voxel under the height (Roblox draws the surface that much higher)
		local top = TownTerrain.heightAt(x0 + 2, z0 + 2) - TerrainLayers.LIFT
		local drawn = nil
		for j = 1, 10 do
			local y = -12 + 4 * (j - 1)
			local o = block.occupancy[1][j][1]
			T.expect(o >= 0 and o <= 1).toBe(true)
			if y + 4 <= top then
				T.expect(o).toBe(1)
			elseif y >= top then
				T.expect(o).toBe(0)
				T.expect(block.materials[1][j][1]).toBe("Air")
			end
			if o > 0 then
				drawn = y + 2 + 4 * o -- the top filled cell's centre plus its occupancy
			end
		end
		T.expect(math.abs((drawn :: number) - TownTerrain.heightAt(x0 + 2, z0 + 2)) < 1e-6).toBe(true)
		-- the river is water up to the water level
		local p = Town.city.terrain.river.pts[2]
		local rx, rz = math.floor(p[1] / 4) * 4, math.floor(p[2] / 4) * 4
		local wet = TownTerrain.voxels(rx, rz, 1, 1, -12, 4)
		local hasWater = false
		for j = 1, 4 do
			if wet.materials[1][j][1] == "Water" then
				hasWater = true
			end
		end
		T.expect(hasWater).toBe(true)
	end)

	T.it("keeps the cobbled approaches to the gates and stairs clear", function()
		local city = Town.city
		for i, way in city.paving :: { any } do
			if way.mat ~= "Cobblestone" or not way.pts then
				continue
			end
			local function free(kind: string, x: number, z: number, r: number)
				if TownGeom.lineDist(way.pts, x, z) < way.w / 2 - r then
					T.expect(`{kind} {x}, {z} on paving {i}`).toBe("clear")
				end
			end
			for _, lamp in city.lamps do
				free("lamp", lamp.x, lamp.z, 1.5)
			end
			for _, lot in city.lots do
				free("lot", lot.x, lot.z, 0)
			end
			for _, piece in city.furniture :: { any } do
				free(piece.kind, piece.x, piece.z, 1)
			end
		end
	end)

	T.it("knows open ground for placing characters", function()
		local city = Town.city
		T.expect(TownTerrain.isOpen(city.spawn.x, city.spawn.z)).toBe(true)
		for _, gate in city.gates do
			T.expect(TownTerrain.isOpen(gate.arrive[1], gate.arrive[2])).toBe(true)
		end
		for _, lot in city.lots do
			T.expect(TownTerrain.isOpen(lot.x, lot.z)).toBe(false)
		end
		T.expect(TownTerrain.isOpen(0, 560)).toBe(false) -- outside the walls
	end)
end)
