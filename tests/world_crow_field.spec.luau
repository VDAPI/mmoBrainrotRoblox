--!strict
-- 2026-12-23 (owner 100/100): the Crows' Field of the Meadows (Data/WorldModels crow_field and its plants
-- crow_field_grain): a landscape over the map's own ground. The common rules of a camp are checked by
-- tests/worldmodels.spec, its Elite's place by tests/biggerplaces.spec.

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local DrawnGround = require("./DrawnGround")
local LandGen = require("../src/shared/Logic/LandGen")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local ModelFloor = require("./ModelFloor")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldGen = require("../src/shared/Logic/WorldGen")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("the Crows' Field (world_crow_field_01, world_crow_field_grain_01)", function()
	local entry, grain = ModelFloor.entry("crow_field"), ModelFloor.entry("crow_field_grain")
	local geo, camp = entry.geo, entry.placement.camp
	local offset = assert(WorldLayout.offset("meadows"), "the Meadows' place")
	local _, drawn = DrawnGround.of(entry, offset.x, offset.z)
	-- 2026-12-25: it stands on Mill Vale (Data/Lands/millvale)
	local L = assert(LandTerrain.get("millvale"), "Mill Vale")
	local own = Areas.lands.millvale

	-- Map-relative point of a Blender point.
	local function map(x: number, y: number): (number, number)
		local wx, wz = WorldModels.point(entry.place, x, y)
		return wx - offset.x, wz - offset.z
	end

	-- Walks `points` over the drawn ground and the collision, a step up at most ModelFloor.STEP: the height reached.
	local function walk(points: { { number } }): (number?, string)
		local feet = drawn(points[1][1], points[1][2])
		for i = 1, #points - 1 do
			local a, b = points[i], points[i + 1]
			local n = math.ceil(math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2) / 0.5)
			for k = 0, n do
				local x, y = a[1] + (b[1] - a[1]) * k / n, a[2] + (b[2] - a[2]) * k / n
				local now = ModelFloor.step(geo, x, y, feet, drawn(x, y))
				if not now or now < feet - 4 then
					return nil, string.format("stopped at %.1f, %.1f from %.1f", x, y, feet)
				end
				feet = now
			end
		end
		return feet, "walked"
	end

	it("stands as one place: both files at the same point, the plants without collision or shadow", function()
		expect(grain.place.x == entry.place.x and grain.place.z == entry.place.z).toBe(true)
		expect(grain.place.rot).toBe(entry.place.rot)
		-- (2026-12-25: the plants that stay stand 1.3 deeper, so they do not hide the crows)
		expect(math.round((entry.placement.ground.y - grain.placement.ground.y) * 100)).toBe(130)
		expect(#grain.geo.collide).toBe(0)
		for name in grain.geo.colors do
			expect(`{name} {table.find(grain.geo.shadowless, name) ~= nil}`).toBe(`{name} true`)
		end
	end)

	it("lets a player walk its tracks: from the road to the oak, the tower, the barn, behind the oak, north", function()
		for _, way in
			{
				{ { -101, -2 }, { -89, -1 }, { -60, 2 }, { -30, 4 } },
				{ { -30, 4 }, { -22, -12 }, { -10, -38 }, { 0, -56 }, { 3, -68 } },
				{ { -10, -38 }, { 14, -42 }, { 36, -44 }, { 52, -46 }, { 78, -50 } },
				{ { 52, -46 }, { 54, -35 }, { 68, -22 }, { 75, -4 }, { 74, 20 }, { 78, 44 } },
				{ { -30, 4 }, { -40, 22 }, { -50, 42 }, { -58, 60 }, { -66, 76 } },
				-- through the standing grain
				{ { -30, 4 }, { -40, -40 }, { -76, -60 } },
			}
		do
			local _, why = walk(way)
			expect(why).toBe("walked")
		end
	end)

	it("carries a player up the rock's ramp to the oak", function()
		local feet, why = walk({
			{ 2, 44 },
			{ 9.6, 38.7 },
			{ 9, 33.7 },
			{ 8.9, 28.9 },
			{ 11.9, 19.6 },
			{ 18.1, 13.4 },
			{ 25.5, 11.2 },
			{ 31.9, 13.1 },
			{ 36.1, 17.4 },
		})
		expect(why).toBe("walked")
		expect((assert(feet, "the rock's top")) > 12).toBe(true)
	end)

	it("gives a fight room: 24 studs free round the flock's ground, 20 round the Elite's, the others open", function()
		local discs = table.clone(camp.plaza)
		table.insert(discs, { camp.elite.x, camp.elite.y, camp.elite.r })
		expect(camp.plaza[1][3] >= 24 and camp.elite.r >= 18).toBe(true)
		for _, disc in discs do
			for dx = -disc[3], disc[3] do
				for dy = -disc[3], disc[3] do
					if dx * dx + dy * dy <= disc[3] * disc[3] then
						local x, y = disc[1] + dx, disc[2] + dy
						local ground = drawn(x, y)
						local feet = ModelFloor.step(geo, x, y, ground, ground)
						local free = feet ~= nil and feet - ground < 0.5
						expect(`{disc[1]} {disc[2]}: {free}`).toBe(`{disc[1]} {disc[2]}: true`)
					end
				end
			end
		end
	end)

	it("keeps every solid thing off the forest path (the art's tree stood on it)", function()
		for _, piece in WorldModels.footprint(geo, entry.place) do
			for _, pt in piece.pts do
				expect(L.T.roadDistance(pt[1] - L.land.x, pt[2] - L.land.z) > 2).toBe(true)
			end
		end
	end)

	it("has bare soil painted under its fields, tracks and trodden ground", function()
		local soil, all = 0, 0
		for _, c in
			{
				{ -65, -40, 16 },
				{ -16, 62, 14 },
				{ 50, -45, 22 },
				{ 108, 4, 16 },
				{ -84, 42, 14 },
				{ 102, 80, 13 },
				{ -30, 4, 18 },
			}
		do
			for k = 0, 40 do
				local a, r = k * 2.4, c[3] * math.sqrt(k / 40)
				local x, z = map(c[1] + r * math.cos(a), c[2] + r * math.sin(a))
				local m = L.T.material(x + offset.x - L.land.x, z + offset.z - L.land.z)
				all += 1
				soil += if m == "Ground" or m == "Mud" then 1 else 0
			end
		end
		expect(soil / all > 0.97).toBe(true)
	end)

	it("has no still crows on it (owner 2026-11-01), only the monsters' own", function()
		for _, colors in { geo.colors, grain.geo.colors } do
			for name in colors do
				expect(string.find(name, "wron", 1, true) or string.find(name, "dziob", 1, true)).toBeNil()
			end
		end
	end)

	it("keeps the burnt mill, the stubble and the cart round it, none of them left in the east", function()
		local names = {}
		for _, b in assert(LandGen.get("millvale"), "Mill Vale").builds do
			names[b.name] = true
		end
		for _, name in { "BurntMill", "CrowStubble", "AbandonedCart" } do
			expect(`{name} {names[name] == true}`).toBe(`{name} true`)
		end
		for _, b in assert(WorldGen.get("meadows"), "the Meadows' generator").all() do
			for _, word in { "BurntMill", "CrowStubble", "AbandonedCart", "WitheredField" } do
				expect({ b.name, string.find(b.name, word, 1, true) }).toEqual({ b.name, nil })
			end
		end
		for _, a in assert(own.questAnchors, "quest anchors") do
			if a.id == "mill_ruin" then
				for _, c in WorldModels.keepOff("crow_field") do
					expect(math.sqrt((a.x - c.x) ^ 2 + (a.z - c.z) ^ 2) > c.r + 8).toBe(true)
				end
			end
		end
	end)

	it(
		"is full of its monsters: the flock, boars, bandits, the Elite crow, all in the ground that counts them",
		function()
			local area: any
			for _, a in own.areas do
				if a.id == "meadows_crowfield" then
					area = a
				end
			end
			local r = area.rect
			local first, homes, kinds, elites = nil, 0, {}, 0
			for _, s in Spawns.byMap.meadows do
				if s.areaId == "meadows_crowfield" then
					first = first or s
					local p = s.position
					expect(`{s.id} {p.x > r[1] and p.x < r[3] and p.z > r[2] and p.z < r[4]}`).toBe(`{s.id} true`)
					if s.role == "camp" then
						homes += 1
						-- on one of the place's open spots
						local bx, by = WorldModels.toLocal(entry.place, p.x + offset.x, p.z + offset.z)
						local found = false
						for _, q in camp.plaza do
							found = found or math.sqrt((q[1] - bx) ^ 2 + (q[2] - by) ^ 2) + s.radius <= q[3]
						end
						expect(`{s.id} {found}`).toBe(`{s.id} true`)
					end
					elites += if s.variant == "elite" then 1 else 0
					for _, kind in assert(s.members, s.id) do
						kinds[kind] = (kinds[kind] or 0) + 1
					end
				end
			end
			expect(assert(first, "no group").kind).toBe("carrionCrow")
			expect(homes).toBe(#camp.plaza)
			expect(elites).toBe(1)
			for _, kind in area.kinds do
				expect(`{kind} {(kinds[kind] or 0) >= 4}`).toBe(`{kind} true`)
			end
		end
	)

	it("lets the groups roam its fields, only its solid things kept free", function()
		local inside = 0
		for x = -150, 150, 10 do
			for y = -110, 110, 10 do
				local mx, mz = map(x, y)
				inside += if AreaSpawns.placeOk(own, mx, mz) then 1 else 0
			end
		end
		expect(inside > 200).toBe(true)
	end)
end)
