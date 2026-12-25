--!strict
-- 2026-12-25 (bigger Meadows): the Meadows' own square after three grounds left it for the lands round the city: six
-- hunting grounds, larger and side by side, the first one of a new player from the timber gate; the merchant road's
-- levels on the way to the waystation; the Bears' Dell with a way out at both ends; the paths to the seats; no crow
-- field or burnt mill left in the ground where the Old Forest grows now.

local Areas = require("../src/shared/Data/Areas")
local MeadowsGen = require("../src/shared/Logic/MeadowsGen")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local Shape = require("../src/shared/Data/Terrain/meadows")
local Spawns = require("../src/shared/Data/Spawns")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local DATA = Areas.byMap.meadows
local GROUNDS = {
	"meadows_rabbitfields",
	"meadows_toadmire",
	"meadows_oldforest",
	"meadows_diggings",
	"meadows_goblincamp",
	"meadows_bearridge",
}
local byId: { [string]: any } = {}
for _, area in DATA.areas do
	byId[area.id] = area
end

local function inside(r: { number }, x: number, z: number): boolean
	return x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4]
end

-- The own ground at a point (the three grounds that moved away are not asked).
local function groundAt(x: number, z: number): any
	for _, id in GROUNDS do
		if inside(byId[id].rect, x, z) then
			return byId[id]
		end
	end
	return nil
end

describe("the Meadows' own square (bigger Meadows)", function()
	it("holds six grounds side by side, none over another", function()
		for i, a in GROUNDS do
			for k = i + 1, #GROUNDS do
				local p, q = byId[a].rect, byId[GROUNDS[k]].rect
				local over = p[1] < q[3] and q[1] < p[3] and p[2] < q[4] and q[2] < p[4]
				expect(`{a} {GROUNDS[k]} {over}`).toBe(`{a} {GROUNDS[k]} false`)
			end
		end
	end)

	it("leaves little walkable land without a ground: the trade road's belt, the edge", function()
		local free, all = 0, 0
		for x = -780, 780, 20 do
			for z = -780, 780, 20 do
				if MeadowsTerrain.walkable(x, z) then
					all += 1
					if not groundAt(x, z) then
						free += 1
					end
				end
			end
		end
		expect(all > 3000).toBe(true)
		expect(free / all < 0.1).toBe(true)
	end)

	it("meets only levels 1-4 for 400 studs from the timber gate and none over 12 before the waystation", function()
		local gate = assert(DATA.sites, "sites").gate
		local line = MeadowsTerrain.roadLine(1)
		local waystation = assert(DATA.sites, "sites").waystation
		local s = 0
		while s < line.length do
			local x, z = TerrainLayers.pointAt(line, s)
			if (x - waystation.x) ^ 2 + (z - waystation.z) ^ 2 < 70 * 70 then
				break
			end
			local area = groundAt(x, z)
			if area and x >= gate.x and x <= gate.x + 400 then
				expect(area.lv[2] <= 4).toBe(true)
			end
			expect(area == nil or area.lv[2] <= 12).toBe(true)
			s += 8
		end
		for _, spawner in Spawns.byMap.meadows do
			local area = byId[spawner.areaId or ""]
			local p = spawner.position
			if area and table.find(GROUNDS, area.id) then
				local d = math.sqrt((p.x - gate.x) ^ 2 + (p.z - gate.z) ^ 2)
				if d < 400 and spawner.level.min > 4 and spawner.lair == nil then
					error(`{spawner.id}: level {spawner.level.min} {math.floor(d)} studs from the gate`)
				end
			end
		end
	end)

	it("cuts the Bears' Dell into the bears' land with a gentle way out at both ends", function()
		for _, gully in Shape.gullies do
			local pts = {}
			for _, p in gully.pts do
				table.insert(pts, { p.x, p.z })
			end
			expect(gully.pts[1].depth).toBe(0)
			expect(gully.pts[#gully.pts].depth).toBe(0)
			local line = TerrainLayers.line(pts)
			local s = 0
			while s <= line.length do
				local x, z = TerrainLayers.pointAt(line, s)
				if not MeadowsTerrain.walkable(x, z) then
					error(`the dell's floor is not walkable at {math.floor(x)}, {math.floor(z)}`)
				end
				expect(groundAt(x, z).id).toBe("meadows_bearridge")
				s += 6
			end
			-- its walls stand over the floor half-way
			local mid = gully.pts[3]
			local floor = MeadowsTerrain.height(mid.x, mid.z)
			local out = mid.half + gully.wall + 6
			expect(MeadowsTerrain.height(mid.x, mid.z - out) - floor > 8).toBe(true)
			expect(MeadowsTerrain.height(mid.x, mid.z + out) - floor > 8).toBe(true)
		end
	end)

	it("leads a path to every seat's ground: each has a road inside it", function()
		for _, id in GROUNDS do
			local r = byId[id].rect
			local found = false
			for _, road in DATA.roads do
				for i = 1, #road.points - 1, 2 do
					found = found or inside(r, road.points[i], road.points[i + 1])
				end
			end
			expect(`{id} {found}`).toBe(`{id} true`)
		end
	end)

	it("grows the Old Forest over the old crow field: no ploughed soil, no hills' or fields' theme", function()
		for x = -170, 250, 20 do
			for z = -320, 40, 20 do
				local theme = MeadowsTerrain.themeAt(x, z)
				expect(theme == "forest" or theme == "grove" or theme == "road").toBe(true)
			end
		end
		local trees = 0
		for _, t in MeadowsGen.trees() do
			if inside(byId.meadows_oldforest.rect, t.x, t.z) then
				trees += 1
			end
		end
		expect(trees > 250).toBe(true)
	end)
end)
