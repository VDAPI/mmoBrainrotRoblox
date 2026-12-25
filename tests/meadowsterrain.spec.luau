--!strict
-- S26: the Whispering Meadows height function (Logic/MeadowsTerrain): finite heights, gentle roads and NPC places,
-- dry portals, cave mouths and arrivals, a continuous brook from the waterfall to Toad Pond, a deep Bear Ravine,
-- determinism and the voxel blocks of the terrain writer.

local Areas = require("../src/shared/Data/Areas")
local MapLooks = require("../src/shared/Data/MapLooks")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local Portals = require("../src/shared/Data/Portals")
local Shape = require("../src/shared/Data/Terrain/meadows")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

local DATA = Areas.byMap.meadows
local MAX_SLOPE = math.tan(math.rad(15))

-- Steepest slope within `r` studs of a point (centre and a ring of 8).
local function slopeAround(x: number, z: number, r: number): number
	local worst = MeadowsTerrain.slope(x, z, 2)
	for i = 0, 7 do
		local a = i * math.pi / 4
		worst = math.max(worst, MeadowsTerrain.slope(x + math.cos(a) * r, z + math.sin(a) * r, 2))
	end
	return worst
end

local function nearCrossing(x: number, z: number, extra: number): boolean
	for _, c in MeadowsTerrain.crossings() do
		if math.sqrt((x - c.x) ^ 2 + (z - c.z) ^ 2) < c.span / 2 + extra then
			return true
		end
	end
	return false
end

describe("Meadows terrain", function()
	it("has a finite height everywhere, inside the writer's range", function()
		-- 2026-12-08: the land under 48 (the writer's base top), the mountains of the edge under the block tops
		local half = MeadowsTerrain.HALF + 64
		for x = -half, half, 20 do
			for z = -half, half, 20 do
				local h = MeadowsTerrain.height(x, z)
				expect(h == h and h > -24).toBe(true)
				if MeadowsTerrain.rim.inside(x, z) then
					expect(h < 48).toBe(true)
				end
			end
		end
		for bx = -half, half - 64, 64 do
			for bz = -half, half - 64, 64 do
				local top = MeadowsTerrain.blockTop(bx, bz, 64)
				for i = 0, 64, 8 do
					for k = 0, 64, 8 do
						expect(MeadowsTerrain.height(bx + i, bz + k) < top - 4).toBe(true)
					end
				end
			end
		end
	end)

	it("keeps the roads gentle (< 15 degrees; bridges and the ford carry the road over the water)", function()
		local worst, at = 0, ""
		for ri, road in DATA.roads do
			local line = MeadowsTerrain.roadLine(ri)
			local s = 0
			while s <= line.length do
				local x, z, dx, dz = TerrainLayers.pointAt(line, s)
				if not nearCrossing(x, z, 4) then
					for _, side in { -1, 0, 1 } do
						local off = side * (road.width / 2 - 1.5)
						local px, pz = x - dz * off, z + dx * off
						local slope = MeadowsTerrain.slope(px, pz, 2)
						if slope > worst then
							worst, at = slope, `road {ri} at {math.floor(px)}, {math.floor(pz)}`
						end
					end
				end
				s += 6
			end
		end
		if worst >= MAX_SLOPE then
			error(`steepest road {math.deg(math.atan(worst))} deg at {at}`)
		end
	end)

	it("gives the NPC places of S27 flat, dry ground within 10 studs", function()
		-- R09: a place inside a model (Data/WorldModels `spots`: the Fisher's Haven's porch and jetty root) stands on
		-- the ground its pads level (inside a pad's flat circle)
		local levelled: { [string]: boolean } = {}
		for _, entry in WorldModels.active(true) do
			local p = entry.placement
			if p.map ~= "meadows" then
				continue
			end
			local offset = assert(WorldLayout.offset("meadows"))
			for _, name in p.spots or {} do
				local spot = (DATA.npcSpots :: any)[name]
				for _, pad in p.pads do
					local x, z = WorldModels.point(entry.place, pad.x, pad.y)
					if spot and math.sqrt((spot.x + offset.x - x) ^ 2 + (spot.z + offset.z - z) ^ 2) < pad.rIn then
						levelled[name] = true
					end
				end
			end
		end
		for name, spot in assert(DATA.npcSpots, "npc spots") do
			if levelled[name] or Areas.groundAt(DATA, spot.x, spot.z) ~= DATA then
				continue -- (2026-12-25: or on a land of the Meadows: tests/banditlands.spec)
			end
			local slope = slopeAround(spot.x, spot.z, 10)
			if slope >= MAX_SLOPE or MeadowsTerrain.isWater(spot.x, spot.z) then
				error(`npc spot {name}: slope {math.deg(math.atan(slope))} deg`)
			end
		end
	end)

	it("puts portals, cave mouths and area arrivals on dry ground off the ravine walls", function()
		for _, portal in Portals.onMap("meadows") do
			local x, z = portal.x, portal.z
			if portal.kind == "cave" then
				local a = assert(Areas.arrivalOf(portal.target), portal.target)
				x, z = a.x, a.z
			end
			expect(MeadowsTerrain.walkable(x, z)).toBe(true)
		end
		for _, area in Areas.square.meadows.areas do
			local a = assert(area.arrive, area.id)
			-- (2026-12-25: a ground on a land has its arrival on that land's ground)
			expect({ area.id, MapTerrain.walkable("meadows", a.x, a.z) }).toEqual({ area.id, true })
		end
	end)

	it("runs the brook from the waterfall to Toad Pond without a gap, always downhill", function()
		for si, stream in assert(DATA.streams, "streams") do
			local line = MeadowsTerrain.streamLine(si)
			local last = math.huge
			local s = 0
			while s <= line.length do
				local x, z = TerrainLayers.pointAt(line, s)
				local level = MeadowsTerrain.streamLevel(si, s)
				expect(level <= last + 1e-6).toBe(true)
				last = level
				-- the centre line is under water (above the waterfall the stream ends at the cliff)
				if stream.into ~= "fall" or s < line.length - 8 then
					if not MeadowsTerrain.isWater(x, z) then
						error(`{stream.id}: no water at {math.floor(x)}, {math.floor(z)}`)
					end
				end
				s += 4
			end
			if stream.into == "lake" then
				expect(last).toBeNear(MeadowsTerrain.LAKE_LEVEL, 0.01)
			end
		end
		-- the brook starts in the pool under the waterfall and the upper brook ends on the cliff above it
		local brook = MeadowsTerrain.streamLine(1)
		local upper = MeadowsTerrain.streamLine(3)
		local top = MeadowsTerrain.streamLevel(3, upper.length)
		expect(top - MeadowsTerrain.streamLevel(1, 0) > 12).toBe(true)
		local lip = upper.pts[#upper.pts]
		local pool = brook.pts[1]
		expect(math.sqrt((lip[1] - pool[1]) ^ 2 + (lip[2] - pool[2]) ^ 2) < 40).toBe(true)
	end)

	it("cuts Bear Ravine at least 12 studs under its rims", function()
		local pts = Shape.ravine.pts
		for i = 2, #pts do
			local p = pts[i]
			if p.x >= 560 then
				local floor = MeadowsTerrain.height(p.x, p.z)
				local rimN = MeadowsTerrain.height(p.x, p.z - p.half - Shape.ravine.wall - 8)
				local rimS = MeadowsTerrain.height(p.x, p.z + p.half + Shape.ravine.wall + 8)
				-- the path down from the hunter's camp lowers the south rim in places
				expect(math.max(rimN, rimS) - floor >= 12).toBe(true)
				expect(math.min(rimN, rimS) - floor >= 2).toBe(true)
			end
		end
	end)

	it("keeps the ford shallow and the bridges over the water", function()
		local kinds: { [string]: number } = {}
		for _, c in MeadowsTerrain.crossings() do
			kinds[c.kind] = (kinds[c.kind] or 0) + 1
			if c.kind == "ford" then
				local h = MeadowsTerrain.height(c.x, c.z)
				expect(c.water - h <= 1.3).toBe(true)
			else
				expect(c.deck - c.water >= 1.5).toBe(true)
			end
		end
		expect((kinds.stone or 0) + (kinds.wood or 0) >= 3).toBe(true)
		expect(kinds.stone or 0).toBe(1)
		expect(kinds.ford or 0).toBe(1)
	end)

	it("is deterministic", function()
		for _, p in { { -700, 0 }, { 10, 161 }, { 560, -120 }, { 718, 300 }, { -480, 530 }, { 123.4, -567.8 } } do
			local a = MeadowsTerrain.height(p[1], p[2])
			local b = MeadowsTerrain.height(p[1], p[2])
			expect(a).toBe(b)
			expect(MeadowsTerrain.material(p[1], p[2])).toBe(MeadowsTerrain.material(p[1], p[2]))
		end
	end)

	it("uses only materials Roblox terrain accepts (Pebble is part-only: WorldService.Init failed in S26)", function()
		-- Enum.Material values valid for Terrain:WriteVoxels / SetMaterialColor (plus Air and Water).
		local terrain: { [string]: boolean } = {}
		for _, name in
			{
				"Air",
				"Water",
				"Asphalt",
				"Basalt",
				"Brick",
				"Cobblestone",
				"Concrete",
				"CrackedLava",
				"Glacier",
				"Grass",
				"Ground",
				"Ice",
				"LeafyGrass",
				"Limestone",
				"Mud",
				"Pavement",
				"Rock",
				"Salt",
				"Sand",
				"Sandstone",
				"Slate",
				"Snow",
				"WoodPlanks",
			}
		do
			terrain[name] = true
		end
		for _, list in { MeadowsTerrain.MATERIALS, TownTerrain.MATERIALS } do
			for _, name in list do
				if not terrain[name] then
					error(`{name} is not a terrain material`)
				end
			end
		end
	end)

	it("keeps decoration grass PATH_CLEAR studs off every road", function()
		local clear = TerrainLayers.PATH_CLEAR
		local checked, grass = 0, 0
		for _, road in DATA.roads do
			local pts = road.points
			for i = 1, #pts - 3, 2 do
				local ax, az, bx, bz = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
				local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
				if len > 0 then
					local nx, nz = -(bz - az) / len, (bx - ax) / len
					for _, t in { 0.25, 0.5, 0.75 } do
						local cx, cz = ax + (bx - ax) * t, az + (bz - az) * t
						for _, side in { -1, 1 } do
							for d = 0, 30, 1 do
								local x, z = cx + nx * d * side, cz + nz * d * side
								local rd = MeadowsTerrain.roadDistance(x, z)
								if rd >= 0 and rd < clear and math.abs(x) < 790 and math.abs(z) < 790 then
									checked += 1
									if MeadowsTerrain.material(x, z) == "Grass" then
										error(`decoration grass {rd} studs off a road at {x},{z}`)
									end
								end
							end
						end
					end
				end
			end
		end
		expect(checked > 200).toBe(true)
		-- the open meadow away from the roads keeps its grass
		for x = -780, 780, 40 do
			for z = -780, 780, 40 do
				if MeadowsTerrain.material(x, z) == "Grass" then
					grass += 1
				end
			end
		end
		expect(grass > 50).toBe(true)
	end)

	it("swaps Grass for the plain grass only near a road or ramp", function()
		local clear = TerrainLayers.PATH_CLEAR
		expect(TerrainLayers.clearPaths("Grass", clear - 0.5)).toBe(TerrainLayers.NO_DECOR_GRASS)
		expect(TerrainLayers.clearPaths("Grass", 40, clear - 1)).toBe(TerrainLayers.NO_DECOR_GRASS)
		expect(TerrainLayers.clearPaths("Grass", -3)).toBe(TerrainLayers.NO_DECOR_GRASS)
		expect(TerrainLayers.clearPaths("Grass", clear + 0.5, clear + 2)).toBe("Grass")
		expect(TerrainLayers.clearPaths("Mud", 0)).toBe("Mud")
		expect(TerrainLayers.NO_DECOR_GRASS ~= "Grass").toBe(true)
		expect(TerrainLayers.clearPaths("Grass", 0, nil, "Limestone")).toBe("Limestone")
		expect(TerrainLayers.clearPaths("LeafyGrass", 0, nil, "Limestone")).toBe("LeafyGrass")
	end)

	it("audit 2026-10-21: the strip beside the roads has the colour of the grass next to it", function()
		-- the Meadows paint LeafyGrass on purpose (darker forest floor and patches): the strip is another material
		local verge = MeadowsTerrain.VERGE
		expect(verge ~= "Grass" and verge ~= "LeafyGrass").toBe(true)
		expect(table.find(MeadowsTerrain.MATERIALS, verge) ~= nil).toBe(true)
		local colors = MapLooks.terrainColorsOf("meadows")
		expect(colors[verge]).toBe(colors.Grass)
		expect(colors.LeafyGrass ~= colors.Grass).toBe(true) -- the darker patches stay
		-- the strip is the only place of the verge material: it lies by a road or ramp (W31: or round a portal,
		-- TerrainLayers.PORTAL_CLEAR), and there is one
		local function nearPortal(x: number, z: number): boolean
			for _, p in Portals.onMap("meadows") do
				if (x - p.x) ^ 2 + (z - p.z) ^ 2 < TerrainLayers.PORTAL_CLEAR ^ 2 then
					return true
				end
			end
			return false
		end
		local strips, other = 0, 0
		for x = -780, 780, 10 do
			for z = -780, 780, 10 do
				if MeadowsTerrain.material(x, z) == verge then
					local _, info = MeadowsTerrain.sample(x, z)
					if
						info.road < TerrainLayers.PATH_CLEAR
						or (info.rampD or math.huge) < TerrainLayers.PATH_CLEAR
						or nearPortal(x, z)
					then
						strips += 1
					else
						other += 1
					end
				end
			end
		end
		expect(strips > 50).toBe(true)
		expect(other).toBe(0)
		-- the city keeps its LeafyGrass lawns tinted like grass (W30)
		local city = MapLooks.terrainColorsOf("city")
		expect(city.LeafyGrass).toBe(MapLooks.TERRAIN_COLORS.Grass)
	end)

	it(
		"studio review 2026-10-21: voxelWater says where the written voxels show water (2026-10-31: the rim too)",
		function()
			-- a block over the pool under the waterfall, its shallow rim and the plunge pool at the foot of the wall
			local x0, z0, n, ny = 704, 248, 16, 18 -- (the writer: bottom -24, top 48)
			local block = MeadowsTerrain.voxels(x0, z0, n, n, -24, ny)
			local shown = 0
			for i = 1, n do
				for k = 1, n do
					-- the top filled cell of the column and the one under it: water shows when the top cell is
					-- water of at least an eighth, or a film over a full water cell
					local top, occ, under = "Air", 0, 0
					for j = ny, 1, -1 do
						if block.materials[i][j][k] ~= "Air" then
							top, occ = block.materials[i][j][k], block.occupancy[i][j][k]
							if j > 1 and block.materials[i][j - 1][k] == "Water" then
								under = block.occupancy[i][j - 1][k]
							end
							break
						end
					end
					local x, z = x0 + 4 * (i - 0.5), z0 + 4 * (k - 0.5)
					local level =
						TerrainLayers.voxelWater(MeadowsTerrain.height, MeadowsTerrain.water, x + 1.3, z - 1.1)
					expect(level ~= nil).toBe(top == "Water" and (occ >= 0.125 or under >= 1))
					if level then
						shown += 1
					end
				end
			end
			expect(shown > 40).toBe(true)
		end
	)

	it("cuts the plunge pool under the waterfall without touching the wall above it", function()
		local P = Shape.plunge
		local pool = MeadowsTerrain.streamLevel(1, 0)
		expect(MeadowsTerrain.water(P.x, P.z)).toBe(pool)
		expect(MeadowsTerrain.height(P.x, P.z) < pool - 2).toBe(true)
		-- the plateau's edge and the upper wall keep their height
		for _, p in { { 750, 258 }, { 746, 262 }, { 754, 270 } } do
			expect(MeadowsTerrain.height(p[1], p[2]) > pool + 6).toBe(true)
		end
	end)

	-- the steepest slope round a point, as the voxels see it (4-stud steps)
	local function slope4(x: number, z: number): number
		local sx = (MeadowsTerrain.height(x + 2, z) - MeadowsTerrain.height(x - 2, z)) / 4
		local sz = (MeadowsTerrain.height(x, z + 2) - MeadowsTerrain.height(x, z - 2)) / 4
		return math.sqrt(sx * sx + sz * sz)
	end

	it("owner 2026-12-08: digs a round pond under the waterfall, deep in the middle, with a sandy shore", function()
		local P = Shape.pond
		local pool = MeadowsTerrain.streamLevel(1, 0)
		expect(MeadowsTerrain.water(P.x, P.z)).toBe(pool)
		expect(MeadowsTerrain.height(P.x, P.z) < pool - 4).toBe(true)
		local sand = 0
		for a = 0, 15 do
			local t = a * math.pi / 8
			-- the voxels show its water all the way round, not a thin strip by the wall
			for _, f in { 0.3, 0.6, 0.85 } do
				local x, z = P.x + math.cos(t) * P.r * f, P.z + math.sin(t) * P.r * f
				-- (one level: the brook that runs through it shows its own, lower surface only past its outlet)
				expect(TerrainLayers.voxelWater(MeadowsTerrain.height, MeadowsTerrain.water, x, z)).toBe(pool)
			end
			local x, z = P.x + math.cos(t) * P.r * 1.15, P.z + math.sin(t) * P.r * 1.15
			local h, info = MeadowsTerrain.sample(x, z)
			if MeadowsTerrain.materialAt(x, z, h, slope4(x, z), info) == "Sand" then
				sand += 1
			end
		end
		expect(sand >= 6).toBe(true)
	end)

	it("owner 2026-12-08: draws Bear Ravine's steep walls as rock, never as a smooth sheet of slate", function()
		local rock, slate = 0, 0
		for x = 700, 800, 4 do
			for z = 200, 330, 4 do
				local h, info = MeadowsTerrain.sample(x, z)
				local s = slope4(x, z)
				if info.ravine and s > 1.2 then
					local m = MeadowsTerrain.materialAt(x, z, h, s, info)
					if m == "Rock" then
						rock += 1
					elseif m == "Slate" then
						slate += 1
					end
				end
			end
		end
		expect(slate).toBe(0)
		expect(rock > 20).toBe(true)
	end)

	it("fills voxel blocks with known materials and water in the pond", function()
		local known: { [string]: boolean } = {}
		for _, name in MeadowsTerrain.MATERIALS do
			known[name] = true
		end
		local block = MeadowsTerrain.voxels(-500, 500, 4, 4, -24, 18)
		local hasWater = false
		for i = 1, 4 do
			for j = 1, 18 do
				for k = 1, 4 do
					local m = block.materials[i][j][k]
					expect(known[m]).toBe(true)
					local o = block.occupancy[i][j][k]
					expect(o >= 0 and o <= 1).toBe(true)
					if m == "Water" then
						hasWater = true
					end
				end
			end
		end
		expect(hasWater).toBe(true)
		for x = -780, 780, 60 do
			for z = -780, 780, 60 do
				expect(known[MeadowsTerrain.material(x, z)]).toBe(true)
			end
		end
	end)
end)
