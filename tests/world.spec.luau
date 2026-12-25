--!strict
-- S08: world data consistency (maps, links, spawns per map, NPC positions). S19: monster groups from named
-- areas, three caves per region.

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local FieldWatch = require("../src/shared/Logic/FieldWatch")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local Monsters = require("../src/shared/Data/Monsters")
local Npcs = require("../src/shared/Data/Npcs")
local Spawns = require("../src/shared/Data/Spawns")
local Town = require("../src/shared/Data/Town")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownModels = require("../src/shared/Logic/TownModels")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local WorldRegions = require("../src/shared/Logic/WorldRegions")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- 2026-12-17 (one world): the groups the open world adds on the ways (tunnel and pass guards, `post`) and the packs of
-- the hunting grounds (`herd`, the Meadows' `role`) have their own rules (tests/tunnelway, przelecze_gorne, regionpass,
-- frostpeak_homes, meadowsgrounds)
local function wayOrPack(spawner: any): boolean
	return spawner.post == true or spawner.herd ~= nil or spawner.role ~= nil
end

-- 2026-12-25: the groups on a map's lands (Data/Lands: the Duskwood's Stary Bór) stand outside its square, inside one of
-- its own lands, in larger packs (Logic/HuntPacks: up to 8); how many a land's ground has: tests/oldwood, landgrounds
local function onLand(mapId: string, spawner: any): boolean
	local map = assert(Maps.get(mapId), mapId)
	local land = Lands.at(spawner.position.x + map.offset.x, spawner.position.z + map.offset.z)
	return land ~= nil and land.map == mapId
end

describe("World maps", function()
	it("lists every map from DESIGN §3.2", function()
		for _, id in
			{
				"city",
				"meadows",
				"meadows_cave",
				"duskwood",
				"duskwood_cave",
				"ashen",
				"ashen_cave",
				"frostpeak",
				"frostpeak_cave",
				"dungeon_meadows",
				"dungeon_duskwood",
				"dungeon_ashen",
				"dungeon_frostpeak",
			}
		do
			expect(Maps.get(id) ~= nil).toBe(true)
		end
	end)

	it("links only existing maps, both ways", function()
		for id, map in Maps.byId do
			for _, link in map.links do
				local other = Maps.get(link)
				if not other then
					error(`{id}: unknown link {link}`)
				end
				if not table.find(other.links, id) then
					error(`{id} -> {link} has no way back`)
				end
			end
		end
	end)

	it("caves are red; boss caves have their dungeon entrance inside", function()
		for id, map in Maps.byId do
			if map.biome == "cave" or map.biome == "crypt" then
				expect(map.zone).toBe("red")
				local cave = Areas.caves.get(id)
				if not cave then
					error(`{id}: cave without Data/Areas/Caves entry`)
				end
				expect(map.dungeonRegion ~= nil).toBe(cave.boss)
				if cave.boss then
					local e = map.dungeonEntrance
					if not e then
						error(`{id}: missing dungeon entrance`)
					end
					expect(math.abs(e.x) < map.size.x / 2 and math.abs(e.z) < map.size.z / 2).toBe(true)
				end
			end
		end
	end)

	it("every region has three caves with an entrance on the region map, away from the border", function()
		for regionId, data in Areas.byMap do
			if regionId == "coast" then
				expect(#data.caves).toBe(0) -- Wybrzeże Mgieł: a small side region, no caves yet (PLAN, TODO)
				continue
			end
			local map = Maps.get(regionId) :: Maps.MapDef
			expect(#data.caves).toBe(3)
			local bosses = 0
			for _, entrance in data.caves do
				local cave = Areas.caves.get(entrance.cave)
				if not cave or cave.region ~= regionId then
					error(`{regionId}: entrance to unknown cave {entrance.cave}`)
				end
				if cave.boss then
					bosses += 1
				end
				expect(Maps.get(entrance.cave) ~= nil).toBe(true)
				expect(table.find(map.links, entrance.cave) ~= nil).toBe(true)
				-- Border mountains sit fully outside the map since S19; keep 50 studs for the cave mouth.
				expect(math.abs(entrance.x) <= map.size.x / 2 - 50 and math.abs(entrance.z) <= map.size.z / 2 - 50).toBe(
					true
				)
			end
			expect(bosses).toBe(1)
		end
	end)

	it("has lighting values in range", function()
		for _, map in Maps.byId do
			for _, l in { map.lighting, map.nightLighting } :: { Maps.Lighting? } do
				if l then
					expect(l.clockTime >= 0 and l.clockTime <= 24).toBe(true)
					expect(l.fogEnd > 50).toBe(true)
					expect(l.brightness >= 0 and l.brightness <= 5).toBe(true)
					expect(l.atmosphere.density >= 0 and l.atmosphere.density <= 1).toBe(true)
				end
			end
			-- Day and night needs both presets (S21).
			if map.dayNight then
				expect(map.nightLighting ~= nil).toBe(true)
			end
		end
	end)

	it("builds the city from the plan (S21)", function()
		local city = assert(Maps.get("city"))
		expect(city.size.x).toBe(Town.city.size)
		expect(city.size.z).toBe(Town.city.size)
		expect(city.spawn.x).toBe(Town.city.spawn.x)
		expect(city.spawn.z).toBe(Town.city.spawn.z)
		expect(TownTerrain.isOpen(city.spawn.x, city.spawn.z)).toBe(true)
		expect(city.spawn.y).toBeNear(TownTerrain.heightAt(city.spawn.x, city.spawn.z) + 4, 0.001)
		expect(city.dayNight).toBe(true)
		-- every region portal back to the city lands at the gate of that region, on open ground
		for _, region in { "meadows", "duskwood", "ashen", "frostpeak" } do
			local gate = assert(Town.gate(region), region)
			expect(TownTerrain.isOpen(gate.arrive[1], gate.arrive[2])).toBe(true)
			expect(table.find(city.links, region) ~= nil).toBe(true)
		end
		-- the arena exit and the duel start points stand on open ground, the start points on the sand
		local arena = Town.city.arena
		expect(TownTerrain.isOpen(arena.exit[1], arena.exit[2])).toBe(true)
		expect(math.abs(arena.exit[1] - arena.x) > arena.half or math.abs(arena.exit[2] - arena.z) > arena.half).toBe(
			true
		)
		for _, p in arena.duel do
			expect(math.abs(p[1] - arena.x) < arena.half and math.abs(p[2] - arena.z) < arena.half).toBe(true)
		end
	end)
end)

describe("World spawns", function()
	local function regionOf(mapId: string): string
		local cave = Areas.caves.get(mapId)
		return if cave then cave.region else mapId
	end
	-- (Wybrzeże Mgieł, levels 10-20, takes the Meadows' monsters until its own crabs and smugglers exist)
	local REGION_NUMBER = { meadows = 1, duskwood = 2, ashen = 3, frostpeak = 4, coast = 1 }

	it("cover every region map and cave", function()
		for regionId, data in Areas.byMap do
			expect(#(Spawns.byMap[regionId] or {}) > 0).toBe(true)
			for _, entrance in data.caves do
				expect(#(Spawns.byMap[entrance.cave] or {}) > 0).toBe(true)
			end
		end
	end)

	it("stay inside their map", function()
		for mapId, list in Spawns.byMap do
			local map = Maps.get(mapId)
			assert(map, mapId)
			for _, spawner in list do
				if wayOrPack(spawner) then
					continue
				end
				if onLand(mapId, spawner) then
					continue
				end
				local x, z = spawner.position.x, spawner.position.z
				if math.abs(x) + spawner.radius > map.size.x / 2 or math.abs(z) + spawner.radius > map.size.z / 2 then
					error(`{spawner.id} lies outside {mapId}`)
				end
			end
		end
	end)

	it("are groups of 1-4 (elites 1-2, one Elite II) with one kind per member", function()
		for mapId, list in Spawns.byMap do
			for _, spawner in list do
				if wayOrPack(spawner) then
					continue
				end
				local members = spawner.members or {}
				expect(#members).toBe(spawner.count)
				if spawner.variant == "normal" then
					expect(spawner.count).toBeBetween(1, if onLand(mapId, spawner) then 8 else 4)
				elseif spawner.variant == "elite" then
					expect(spawner.count).toBeBetween(1, 2)
				else
					expect(spawner.count).toBe(1)
				end
				expect(members[1]).toBe(spawner.monster)
			end
		end
	end)

	it("put elites only in red zones", function()
		for mapId, list in Spawns.byMap do
			local map = Maps.get(mapId)
			assert(map, mapId)
			for _, spawner in list do
				-- S134i: an Elite II hideout keeps the zone of its map (no new red zone)
				if
					spawner.variant ~= "normal"
					and map.zone ~= "red"
					and spawner.lair == nil
					and not wayOrPack(spawner)
				then
					error(`{spawner.id}: elite outside a red zone`)
				end
			end
		end
	end)

	it("use monsters of the map's region within the map's levels", function()
		for mapId, list in Spawns.byMap do
			local map = Maps.get(mapId)
			assert(map, mapId)
			for _, spawner in list do
				if wayOrPack(spawner) then
					continue
				end
				for _, kind in spawner.members or { spawner.monster } do
					local def = Monsters.get(kind)
					if not def then
						error(`{spawner.id}: unknown monster {kind}`)
					end
					-- (2026-12-25: a party's ground may keep a guest of another region: the cult's envoy mends the orcs)
					local area = Areas.areaById(spawner.areaId or "")
					if not (area and area.party) then
						expect(def.region).toBe(REGION_NUMBER[regionOf(mapId)])
					end
				end
				if spawner.level.min < map.minLevel or spawner.level.max > map.maxLevel then
					error(`{spawner.id}: levels {spawner.level.min}-{spawner.level.max} outside {mapId}`)
				end
			end
		end
	end)

	it("give region maps 45-80 groups, 8-10 kinds and 2-3 kinds per area, spread out and off the roads", function()
		for mapId, data in Areas.byMap do
			if mapId == "coast" then
				continue -- Wybrzeże Mgieł: two hunting grounds of a small side region (tests/coast.spec)
			end
			-- S134i: the area groups only (the hideouts' Elite II and guards: tests/lairs.spec)
			local list = {}
			for _, spawner in Spawns.byMap[mapId] do
				if
					spawner.lair == nil
					and spawner.post ~= true
					and spawner.herd == nil
					and (spawner.role ~= nil or not onLand(mapId, spawner))
				then
					table.insert(list, spawner)
				end
			end
			-- (2026-12-17: the Meadows' ruled grounds place their own counts, tests/meadowsgrounds)
			local ruled = list[1] ~= nil and list[1].role ~= nil
			-- (2026-12-25: up to 70 on the larger Duskwood)
			if not ruled and (#list < 45 or #list > 70) then
				error(`{mapId}: {#list} groups`)
			end
			local kinds = {}
			for _, area in data.areas do
				expect(#area.kinds).toBeBetween(2, 3)
				for _, kind in area.kinds do
					kinds[kind] = true
				end
			end
			local n = 0
			for _ in kinds do
				n += 1
			end
			-- (2026-12-25: a map with lands of its own holds more grounds, so up to 14 kinds)
			expect(n).toBeBetween(8, if data == Areas.square[mapId] then 11 else 14)
			for i, a in if ruled then {} else list do
				expect(AreaSpawns.nearRoad(data.roads, a.position.x, a.position.z, 10)).toBe(false)
				for j = i + 1, #list do
					local b = list[j]
					local d = math.sqrt((a.position.x - b.position.x) ^ 2 + (a.position.z - b.position.z) ^ 2)
					if d < AreaSpawns.MIN_GROUP_DISTANCE then
						error(`{a.id} and {b.id} are {d} apart`)
					end
				end
			end
		end
	end)

	-- S134h: two Elite IIs of different fixed kinds (no `choices`) and two more ore veins
	it("give every cave 2-3 normal kinds, 2 elite kinds and two Elite IIs", function()
		for _, cave in Areas.caves.list do
			expect(#cave.normal).toBeBetween(2, 3)
			expect(#cave.elites).toBe(2)
			expect(cave.elites[1] ~= cave.elites[2]).toBe(true)
			expect(#cave.elite2).toBe(2) -- S134h: two Elite IIs
			expect(cave.elite2[1] ~= cave.elite2[2]).toBe(true)
			expect(cave.eliteGroups).toBeBetween(3, 5)
			expect(cave.oreCount).toBeBetween(8, 12) -- S134h: +2
			local elites, elite2 = {}, 0
			for _, spawner in Spawns.byMap[cave.id] do
				if spawner.variant == "elite" then
					elites[spawner.monster] = true
				elseif spawner.variant == "elite2" then
					elite2 += 1
					expect(spawner.choices == nil).toBe(true) -- S134h: fixed kind
				end
			end
			local n = 0
			for _ in elites do
				n += 1
			end
			expect(n).toBe(2)
			expect(elite2).toBe(2) -- S134h
		end
	end)

	it("respawn Elite II later in higher caves (FIX 2026-10-09)", function()
		local low, high = AreaSpawns.elite2Respawn(10), AreaSpawns.elite2Respawn(90)
		expect(low.min < low.max).toBe(true)
		expect(high.min > low.max).toBe(true)
		-- S134e: shorter (owner 2026-10-15): the 66th level cave about 8 min (was about 21), level 100 at most 12 min
		local mid = AreaSpawns.elite2Respawn(66)
		expect((mid.min + mid.max) / 2 >= 7 * 60 and (mid.min + mid.max) / 2 <= 9 * 60).toBe(true)
		expect(AreaSpawns.elite2Respawn(100).max <= 12 * 60).toBe(true)
		for _, cave in Areas.caves.list do
			for _, spawner in Spawns.byMap[cave.id] do
				if spawner.variant == "elite2" then
					expect(spawner.respawn).toEqual(AreaSpawns.elite2Respawn(cave.levels[2]))
				end
			end
		end
	end)

	it("leave no level without normal monsters (within 2 levels)", function()
		for level = 1, 100 do
			local found = false
			for _, list in Spawns.byMap do
				for _, spawner in list do
					if
						spawner.variant == "normal"
						and level >= spawner.level.min - 2
						and level <= spawner.level.max + 2
					then
						found = true
					end
				end
			end
			if not found then
				error(`no normal monsters around level {level}`)
			end
		end
	end)
end)

describe("Monster areas (S20)", function()
	local pl = require("../src/shared/Data/Localization/pl") :: any
	local en = require("../src/shared/Data/Localization/en") :: any

	it("have names, valid levels and kinds, and stay inside their map without overlapping", function()
		for mapId, data in Areas.byMap do
			local map = Maps.get(mapId) :: Maps.MapDef
			for i, area in data.areas do
				expect(pl[area.nameKey] ~= nil and en[area.nameKey] ~= nil).toBe(true)
				expect(area.lv[1] <= area.lv[2]).toBe(true)
				expect(area.lv[1] >= map.minLevel and area.lv[2] <= map.maxLevel).toBe(true)
				for _, kind in area.kinds do
					expect(Monsters.get(kind) ~= nil).toBe(true)
				end
				local r = area.rect
				expect(r[1] < r[3] and r[2] < r[4]).toBe(true)
				-- (2026-12-25: a ground on a land round the city lies on its land, tests/landgrounds.spec)
				if not area.land then
					expect(math.abs(r[1]) <= map.size.x / 2 and math.abs(r[3]) <= map.size.x / 2).toBe(true)
					expect(math.abs(r[2]) <= map.size.z / 2 and math.abs(r[4]) <= map.size.z / 2).toBe(true)
				end
				for j = i + 1, #data.areas do
					local o = data.areas[j].rect
					local overlap = r[1] < o[3] and o[1] < r[3] and r[2] < o[4] and o[2] < r[4]
					if overlap then
						error(`{area.id} overlaps {data.areas[j].id}`)
					end
				end
			end
		end
	end)

	it("find the area at a point", function()
		local area = Areas.areaAt("meadows", -600, 0)
		expect(area and area.id).toBe("meadows_rabbitfields")
		-- 2026-12-25 (bigger Meadows): the toads' ground covers the old corner (-790, 790); the merchant road's belt is no one's
		expect(Areas.areaAt("meadows", -190, 150)).toBeNil()
	end)
end)

describe("NPCs", function()
	it("use a known body", function()
		for _, npc in Npcs.list do
			expect(npc.body == nil or npc.body == "board").toBe(true)
		end
		expect(assert(Npcs.get("questboard")).body).toBe("board")
	end)

	it("stand inside the city walls or inside their map", function()
		for _, npc in Npcs.list do
			local map = Maps.get(npc.map)
			assert(map, npc.map)
			if FieldWatch.guard(npc.id) then
				-- owner 2026-12-17 (PLAN §14): the field watch stands out on the farmland's edge, on its map's ground (the
				-- city's ring outside the walls, a land of the Meadows); tests/fieldwatch.spec checks the places
				local wx, wz = npc.position.x + map.offset.x, npc.position.z + map.offset.z
				expect(WorldRegions.mapAt(wx, wz, npc.map)).toBe(npc.map)
			elseif npc.map == "city" then
				-- S21: inside the walls of the plan, at the plan's spot, on open ground
				expect(TownGeom.inPoly(Town.city.wall, npc.position.x, npc.position.z)).toBe(true)
				local spot = assert(Town.npcSpot(npc.id), npc.id)
				expect(npc.position.x).toBe(spot.x)
				expect(npc.position.z).toBe(spot.z)
				expect(npc.facing).toBe(spot.facing)
				-- 2026-12-16: an NPC of a whole Blender building stands inside it (its hall, its arcade)
				if spot.at and Town.model(spot.at) then
					expect(TownModels.inCore(npc.position.x, npc.position.z)).toBe(true)
				else
					expect(TownTerrain.isOpen(npc.position.x, npc.position.z)).toBe(true)
				end
			else
				-- 2026-12-22: or on a land of the map (the Mill Village's wagoner; tests/outposts.spec checks the place)
				local land = Lands.at(npc.position.x + map.offset.x, npc.position.z + map.offset.z)
				local inSquare = math.abs(npc.position.x) < map.size.x / 2 and math.abs(npc.position.z) < map.size.z / 2
				expect(inSquare or (land ~= nil and land.map == npc.map)).toBe(true)
			end
		end
	end)
end)
