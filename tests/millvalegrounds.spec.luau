--!strict
-- 2026-12-25 (owner: the Meadows' monsters all round the city, not crowded in the east): the Wolf Hills and the Crows' Field
-- live on Mill Vale (Data/Lands/millvale), and nothing points to where they were: the eastern square's data, generator,
-- models, monsters and quest places. Also that people keep their peace there, and how far the new way to them is.

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local Farmland = require("../src/shared/Logic/Farmland")
local LandGen = require("../src/shared/Logic/LandGen")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local MeadowsGen = require("../src/shared/Logic/MeadowsGen")
local QuestPlace = require("../src/shared/Logic/QuestPlace")
local Quests = require("../src/shared/Data/Quests")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

local GROUNDS = { "meadows_wolfhills", "meadows_crowfield" }
local SITES = { "stonecircle", "wolfTor", "crowOak" }
local MODELS = { "whisper_circle", "wolf_den", "crow_field", "crow_field_grain" }
-- where they stood until 2026-12-25 (meadows-relative)
local OLD = { { -340, -150 }, { -365, 190 }, { 6, -16 }, { 40, -150 } }

local square = Areas.square.meadows
local own = Areas.lands.millvale
local land = assert(Lands.get("millvale"))
local offset = assert(WorldLayout.offset("meadows"))

local function onLand(x: number, z: number): boolean
	local at = Lands.at(x + offset.x, z + offset.z)
	return at ~= nil and at.id == "millvale"
end

describe("Mill Vale's hunting grounds: moved from the eastern square", function()
	it("the square's data has none of their areas, sites and anchors, the land has them all", function()
		for _, id in GROUNDS do
			for _, area in square.areas do
				expect(area.id ~= id).toBe(true)
			end
			local area, map = Areas.areaById(id)
			expect({ id, map, (area :: any).land }).toEqual({ id, "meadows", "millvale" })
		end
		for _, name in { "stonecircle", "wolfTor", "crowOak", "mill" } do
			expect({ name, (square.sites :: any)[name] == nil }).toEqual({ name, true })
		end
		for _, name in SITES do
			local s = (Areas.byMap.meadows.sites :: any)[name]
			expect({ name, onLand(s.x, s.z) }).toEqual({ name, true })
		end
		for _, a in square.questAnchors or {} do
			expect(a.id ~= "mill_ruin").toBe(true)
		end
		local ruin = assert(Areas.anchorById("mill_ruin"))
		expect(onLand(ruin.x, ruin.z)).toBe(true)
	end)

	it("the square's generator builds none of their things, the land's does", function()
		local words = { "StoneCircle", "CircleLintel", "WolfDen", "WolfTrail", "BurntMill", "WitheredField" }
		for _, word in { "CrowStubble", "CrowField", "AbandonedCart", "wolfhills", "crowfield" } do
			table.insert(words, word)
		end
		for _, b in MeadowsGen.all() do
			for _, word in words do
				expect({ b.name, string.find(b.name, word, 1, true) }).toEqual({ b.name, nil })
			end
		end
		local built: { [string]: boolean } = {}
		for _, b in assert(LandGen.get("millvale")).builds do
			built[b.name] = true
		end
		for _, name in { "StoneCircle", "WolfDen", "CrowField", "BurntMill", "CrowStubble", "AbandonedCart" } do
			expect({ name, built[name] == true }).toEqual({ name, true })
		end
	end)

	it("their models stand on the land, at the sites they stand for", function()
		for _, id in MODELS do
			local n = 0
			for _, entry in WorldModels.active(true) do
				if entry.placement.id == id then
					n += 1
					expect({ id, entry.placement.land }).toEqual({ id, "millvale" })
					for _, name in entry.placement.sites or {} do
						local s = (own.sites :: any)[name]
						local d = math.sqrt((s.x + offset.x - entry.place.x) ^ 2 + (s.z + offset.z - entry.place.z) ^ 2)
						expect({ id, name, d < 1 }).toEqual({ id, name, true })
					end
				end
			end
			expect({ id, n }).toEqual({ id, 1 })
		end
	end)

	it("every monster of theirs lives on the land", function()
		local n = 0
		for _, s in Spawns.byMap.meadows do
			if s.areaId and table.find(GROUNDS, s.areaId) then
				n += 1
				expect({ s.id, onLand(s.position.x, s.position.z) }).toEqual({ s.id, true })
				for _, p in s.route or {} do
					expect({ s.id, onLand(p[1], p[2]) }).toEqual({ s.id, true })
				end
			end
		end
		expect(n >= 50).toBe(true)
	end)

	it("no quest that names them leads to where they were", function()
		local circle = assert(QuestPlace.get("meadows.stonecircle"))
		expect(onLand(circle.x, circle.z)).toBe(true)
		local n = 0
		local function check(id: string, list: { any })
			for _, objective in list do
				local theirs = objective.area and table.find(GROUNDS, objective.area) ~= nil
				if not theirs then
					continue
				end
				n += 1
				if objective.x and objective.z then
					for _, old in OLD do
						local d = math.sqrt((objective.x - old[1]) ^ 2 + (objective.z - old[2]) ^ 2)
						expect({ id, d > 200 }).toEqual({ id, true })
					end
				end
			end
		end
		for _, list in { Quests.list, Quests.npcList } :: { { any } } do
			for _, quest in list do
				check(quest.id, quest.objectives or {})
			end
		end
		expect(n >= 4).toBe(true) -- wolfAlpha, side_stoneCircle, side_mill, the wagons
	end)
end)

describe("Mill Vale's hunting grounds: people keep their peace", function()
	it("no group finds a place within 170 studs of the crops, by the village or on a road", function()
		local L = assert(LandTerrain.get("millvale"))
		local strips = Farmland.strips("millvale", true)
		local data = LandTerrain.data("millvale")
		local village = data.sites.village
		for _, id in GROUNDS do
			local area: any = nil
			for _, a in own.areas do
				area = if a.id == id then a else area
			end
			local r = area.rect
			local places = 0
			for x = r[1] + 12, r[3] - 12, 18 do
				for z = r[2] + 12, r[4] - 12, 18 do
					if not AreaSpawns.placeOk(Areas.byMap.meadows, x, z) then
						continue
					end
					places += 1
					local lx, lz = x + offset.x - land.x, z + offset.z - land.z
					expect(L.T.roadDistance(lx, lz) > 6).toBe(true)
					expect((lx - village.x) ^ 2 + (lz - village.z) ^ 2 > 200 ^ 2).toBe(true)
					for _, strip in strips do
						if Farmland.onStrip(strip, lx, lz, 168) then
							error(`{id}: a place at {lx}, {lz} by the crops`)
						end
					end
				end
			end
			expect({ id, places > 400 }).toEqual({ id, true })
		end
	end)
end)
