--!strict
-- S25: world map search (Logic/MapSearch) with the real Polish and English texts.

local Lands = require("../src/shared/Data/Lands")
local MapSearch = require("../src/shared/Logic/MapSearch")
local Maps = require("../src/shared/Data/Maps")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function translate(lang: { [string]: string }): MapSearch.Translate
	return function(key: string): string
		return lang[key] or ""
	end
end

local plIndex = MapSearch.build(translate(pl))
local enIndex = MapSearch.build(translate(en))

local function ids(index: MapSearch.Index, query: string): { [string]: boolean }
	local out = {}
	for _, result in MapSearch.search(index, query) do
		out[result.id] = true
	end
	return out
end

describe("MapSearch", function()
	it("normalize folds case and Polish letters", function()
		expect(MapSearch.normalize("Szepczące ŁĄKI")).toBe("szepczace laki")
		expect(MapSearch.normalize("  Żółć,  Źdźbło!  ")).toBe("zolc zdzblo")
		expect(MapSearch.normalize("")).toBe("")
	end)

	it("kowal finds the blacksmith first", function()
		local results = MapSearch.search(plIndex, "kowal")
		expect(results[1].kind).toBe("npc")
		expect(results[1].id).toBe("blacksmith")
		expect(ids(enIndex, "smith").blacksmith).toBe(true)
	end)

	it("laki without Polish letters finds the Whispering Meadows", function()
		local results = MapSearch.search(plIndex, "laki")
		expect(results[1].kind).toBe("map")
		expect(results[1].id).toBe("meadows")
	end)

	it("service words find their NPCs", function()
		expect(ids(plIndex, "poczta").auctioneer).toBe(true)
		expect(ids(plIndex, "sklep").merchant).toBe(true)
		expect(ids(plIndex, "alchemia").alchemist).toBe(true)
		expect(ids(enIndex, "bank").banker).toBe(true)
	end)

	-- shop audit 2026-12-15 (P1): a shop is found by what it really sells, never by words every shop had
	it("a shop is found by its own goods only", function()
		local armour = ids(plIndex, "zbroja")
		expect(armour.vendor_warrior).toBe(true)
		expect(armour.healer).toBeNil()
		expect(armour.fisher_wit).toBeNil()
		expect(armour.oblivion_monk).toBeNil()
		expect(ids(plIndex, "mikstury").healer).toBe(true)
		expect(ids(plIndex, "zwoj zapomnienia").oblivion_monk).toBe(true)
		expect(ids(plIndex, "zwoj zapomnienia").teacher).toBeNil()
		expect(ids(enIndex, "potions").healer).toBe(true)
		expect(ids(enIndex, "armor").healer).toBeNil()
	end)

	it("a word starting with the query ranks above a match inside a word", function()
		local index = MapSearch.build(function(key: string): string
			return key
		end, {
			{ kind = "node", id = "middle", map = "city", x = 0, z = 0, labelKey = "middle", texts = { "Nakowalnia" } },
			{
				kind = "node",
				id = "inside",
				map = "city",
				x = 0,
				z = 0,
				labelKey = "inside",
				texts = { "Stary kowal" },
			},
		})
		local order = {}
		for _, result in MapSearch.search(index, "kowal") do
			if result.id == "inside" or result.id == "middle" then
				table.insert(order, result.id)
			end
		end
		expect(order).toEqual({ "inside", "middle" })
	end)

	it("returns at most 12 results and nothing for an empty query", function()
		expect(#MapSearch.search(plIndex, "a")).toBe(MapSearch.LIMIT)
		expect(MapSearch.LIMIT).toBe(12)
		expect(#MapSearch.search(plIndex, "a", 3)).toBe(3)
		expect(MapSearch.search(plIndex, "")).toEqual({})
		expect(MapSearch.search(plIndex, "   ")).toEqual({})
	end)

	it("monsters are found by variant names and bosses by name", function()
		expect(#MapSearch.search(plIndex, "wilk") > 0).toBe(true)
		local boss = MapSearch.search(enIndex, "grimrok")
		expect(boss[1].kind).toBe("boss")
		expect(boss[1].map).toBe("meadows_cave")
	end)

	it("every entry points inside its map", function()
		local outside = {}
		for _, item in plIndex.entries do
			local entry = item.entry
			local map = Maps.get(entry.map)
			-- 2026-12-22: in its square, or on a land of the map (the Mill Village's wagoner; the world map shows it)
			local inSquare = map and math.abs(entry.x) <= map.size.x / 2 and math.abs(entry.z) <= map.size.z / 2
			local land = if map then Lands.at(map.offset.x + entry.x, map.offset.z + entry.z) else nil
			if not inSquare and not (land and WorldLayout.isOpen(entry.map) and land.map == entry.map) then
				table.insert(outside, entry.id)
			end
		end
		expect(outside).toEqual({})
	end)

	it("S127: the arena server map is never a search result", function()
		expect(ids(plIndex, "arena").arena_pit).toBeNil()
		expect(ids(enIndex, "arena").arena_pit).toBeNil()
	end)

	-- S134i: an Elite II hideout by its name and by its Elite II's name
	it("finds an Elite II hideout by its name and by its Elite II", function()
		local results = MapSearch.search(plIndex, "krag wisielcow")
		expect(results[1].kind).toBe("lair")
		expect(results[1].id).toBe("duskwood_hangedring")
		expect(ids(plIndex, "serce zgnilizny").duskwood_hangedring).toBe(true)
		expect(ids(enIndex, "bone pit").ashen_bonepit).toBe(true)
		local found = false
		for _, result in MapSearch.search(enIndex, "lair", 40) do
			found = found or result.kind == "lair"
		end
		expect(found).toBe(true)
	end)
end)

return nil
