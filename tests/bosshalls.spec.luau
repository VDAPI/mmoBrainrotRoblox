--!strict
-- bossy-R06: the boss halls' Blender models (tools/kit/boss_halls.py, Data/CaveModels) keep the arena contract
-- (docs/zespol/bossy/KARTA.md), its budget, the ways the fight needs and the names the boss scripts light up.

local Bosses = require("../src/shared/Data/Bosses")
local BossTuning = require("../src/shared/Data/BossTuning")
local Config = require("../src/shared/Config")
local CaveModels = require("../src/shared/Logic/CaveModels")
local CaveShapes = require("../src/shared/Data/CaveShapes")
local CaveTerrain = require("../src/shared/Logic/CaveTerrain")
local Data = require("../src/shared/Data/CaveModels")
local MonsterAssets = require("../src/shared/Data/MonsterAssets")
local Pursuit = require("../src/shared/Logic/Pursuit")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local CX, CZ = 0, -10
local HALLS = { "dungeon_meadows", "dungeon_duskwood", "dungeon_ashen", "dungeon_frostpeak" }
local BOSS = {
	dungeon_meadows = "grimrok",
	dungeon_duskwood = "morvane",
	dungeon_ashen = "azgor",
	dungeon_frostpeak = "vaelgrath",
}
-- Vaelgrath's four braziers stand on the floor of the fight by design (the storm's fires)
local BRAZIER = "vaelgrath_kosz"

-- The card's budget (an object = one placed model of the pack; parts = its meshes after the cut by material)
local OBJECTS, PARTS, LIGHTS, COLLIDERS = 24, 300, 12, 130

-- A mesh of a placement as a box seen from above (its frame turned by the placement).
local function box(place: Data.Place, mesh: Data.Mesh): (CaveModels.Box, number, number)
	local x, y, z = CaveModels.point(place, mesh.c)
	local sx, sy, sz = CaveModels.size(place, mesh)
	return { x = x, y = y, z = z, sx = sx, sy = sy, sz = sz, rot = place.rot, model = mesh.n }, y - sy / 2, y + sy / 2
end

local function free(id: string, x: number, z: number, room: number): boolean
	for _, b in CaveModels.solids(id) do
		if CaveModels.distance(b, x, z) < room then
			return false
		end
	end
	return true
end

describe("Boss halls: the arena contract", function()
	it("has nothing over the floor within 50 studs of the fight lower than 28, nothing in the entry lane", function()
		for _, id in HALLS do
			local bad = {}
			for _, place in Data.maps[id].place do
				for _, mesh in CaveModels.model(place.model).meshes do
					local b, low, high = box(place, mesh)
					-- (Morvane's pillar and its rib to the keystone, the ancestor's ribs from the floor to its spine are one
					-- mesh each: build.py checks their vertices)
					if
						high <= 0.11
						or low >= 28
						or string.find(mesh.n, "morvane_filar_01_kamien_j", 1, true)
						or string.find(mesh.n, "vaelgrath_zebro_01", 1, true)
						or place.sign == "brazier"
					then
						continue
					end
					if CaveModels.distance(b, CX, CZ) < 50 then
						table.insert(bad, `{mesh.n} within 50`)
					end
					for z = CZ, 78, 4 do
						for x = -12, 12, 6 do
							-- (the frame of the way in stands beside the lane: its two sides are one mesh)
							if
								CaveModels.distance(b, x, z) < 0.1 and not string.find(mesh.n, "kly_wejscia", 1, true)
							then
								table.insert(bad, `{mesh.n} in the lane at {x}, {z}`)
							end
						end
					end
				end
			end
			if #bad > 0 then
				error(`{id}: {table.concat(bad, "; ")}`)
			end
		end
	end)

	it("keeps the collision out of the ring of 50, the lane and the respawn point, only posts to 74", function()
		for _, id in HALLS do
			for _, b in CaveModels.solids(id) do
				if string.find(b.model, BRAZIER, 1, true) then
					continue
				end
				local d = CaveModels.distance(b, CX, CZ)
				if d < 50 or (d < 74 and math.max(b.sx, b.sz) > 5) then
					error(`{id}: {b.model} {d // 1} studs from the fight`)
				end
			end
			for z = CZ, 80, 3 do
				for x = -13, 13, 2 do
					if not free(id, x, z, 1) then
						error(`{id}: the lane is blocked at {x}, {z}`)
					end
				end
			end
		end
	end)

	it("closes the rock round the hall inside the written terrain", function()
		for _, id in HALLS do
			local T = assert(CaveTerrain.get(id))
			for k = -176, 176, 2 do
				for _, e in { -176, 176 } do
					expect(T.floor(k, e)).toBe(nil)
					expect(T.floor(e, k)).toBe(nil)
				end
			end
		end
	end)
end)

describe("Boss halls: the budget", function()
	it("keeps the flat floors under the danger areas", function()
		-- the lowest layer of a telegraph: a band 0.12 thick at Config.Telegraph.lift (Vfx/GroundTelegraph)
		local under = Config.Telegraph.lift - 0.06
		for _, id in HALLS do
			for _, place in Data.maps[id].place do
				local top = -math.huge
				for _, mesh in CaveModels.model(place.model).meshes do
					top = math.max(top, place.p[2] + (mesh.c[3] + mesh.s[3] / 2) * place.s[3])
				end
				if top > under and top < 1.2 and math.sqrt(place.p[1] ^ 2 + (place.p[3] + 10) ^ 2) < 74 then
					error(`{id}: {place.model} at {top} hides the danger areas`)
				end
			end
		end
	end)

	it("holds the card's numbers of objects, parts, lights and collision boxes", function()
		for _, id in HALLS do
			local kinds, objects, parts, lights = {}, 0, 0, 0
			for _, place in Data.maps[id].place do
				if not kinds[place.model] then
					kinds[place.model] = true
					objects += 1
				end
				parts += #CaveModels.model(place.model).meshes
				lights += #(place.lights or {})
			end
			local boxes = #CaveModels.solids(id)
			if objects > OBJECTS or parts > PARTS or lights > LIGHTS or boxes > COLLIDERS then
				error(`{id}: {objects} objects, {parts} parts, {lights} lights, {boxes} boxes`)
			end
			expect(lights > 0 and boxes > 0).toBe(true)
		end
	end)
end)

describe("Boss halls: the fight", function()
	it("lets every helper rise and a fighter reach Grimrok's drums", function()
		for _, id in HALLS do
			local T = assert(CaveTerrain.get(id))
			local def = assert(Bosses.get((BOSS :: any)[id]))
			for _, summon in def.summons or {} :: { any } do
				for _, a in summon.anchors or {} :: { { number } } do
					local k = math.max(0, 1 - 16 / math.max(1, math.sqrt(a[1] ^ 2 + a[2] ^ 2)))
					local x, z = CX + a[1] * k, CZ + a[2] * k
					expect(free(id, x, z, 3)).toBe(true)
					expect(T.walkable(x, z, 3)).toBe(true)
				end
			end
		end
		for _, side in { -1, 1 } do
			-- the inner half of the golden ring at the gallery's foot
			expect(free("dungeon_meadows", side * (BossTuning.drums.out - 4), CZ, 2)).toBe(true)
		end
	end)

	it(
		"stands Vaelgrath's braziers where the storm looks for them, their flames to freeze, a fire's lamp each",
		function()
			local lit = 0
			for _, spot in assert(CaveShapes.byMap.dungeon_frostpeak.braziers, "braziers") do
				local parts, lamps, flames = {}, 0, 0
				for _, place in Data.maps.dungeon_frostpeak.place do
					if
						place.sign == "brazier"
						and math.sqrt((place.p[1] - spot[1]) ^ 2 + (place.p[3] - spot[2]) ^ 2) <= 4
					then
						local model = CaveModels.model(place.model)
						for _, mesh in model.meshes do
							parts[mesh.part] = true
						end
						lamps += #(place.lights or {})
						flames += #(model.fires or {})
					end
				end
				expect(parts.ogien and parts.ogien_j and parts.mokra).toBe(true)
				expect(lamps).toBe(1)
				expect(flames > 0).toBe(true)
				lit += 1
			end
			expect(lit).toBe(4)
			for _, b in CaveModels.solids("dungeon_frostpeak") do
				if string.find(b.model, BRAZIER, 1, true) then
					-- low enough for the dragon's root to pass over (Logic/Pursuit.stepHeight of its hip)
					local hip = MonsterAssets.vaelgrath.hipHeight * assert(Bosses.get("vaelgrath")).look.size
					expect(b.y + b.sy / 2 <= Pursuit.stepHeight(hip)).toBe(true)
				end
			end
			-- no embers and no steam of the dressing over a frozen fire
			local kinds = {}
			for _, point in
				CaveModels.life("dungeon_frostpeak", { { kind = "embers" }, { kind = "steam" }, { kind = "mist" } })
			do
				table.insert(kinds, point.kind)
			end
			expect(kinds).toEqual({ "mist" })
		end
	)

	it("finds what the boss scripts light up, with the parts they name", function()
		local function near(id: string, sign: string, x: number, z: number, r: number, parts: { string }): number
			local n = 0
			for _, place in Data.maps[id].place do
				if place.sign == sign and math.sqrt((place.p[1] - x) ^ 2 + (place.p[3] - z) ^ 2) <= r then
					for _, mesh in CaveModels.model(place.model).meshes do
						if table.find(parts, mesh.part) then
							n += 1
						end
					end
				end
			end
			return n
		end
		for _, s in { -1, 1 } do
			expect(near("dungeon_meadows", "drum", s * BossTuning.drums.out, CZ, 30, { "skora" })).toBe(3)
			local at = assert(assert(Bosses.get("morvane")).summons)[1].anchors :: any
			local a = at[if s > 0 then 1 else 2]
			expect(near("dungeon_duskwood", "grave", CX + a[1], CZ + a[2], 16, { "krol", "blask" })).toBe(2)
		end
		expect(near("dungeon_ashen", "lava", CX, CZ, 160, { "lawa", "zar" })).toBe(3)
		expect(near("dungeon_ashen", "runes", CX, CZ, 160, { "runa" }) >= 3).toBe(true)
	end)
end)
