--!strict
-- Owner 2026-12-09 ("the map stone should not take you to a map, but to a concrete place on it", Logic/StonePlaces):
-- every Map Stone map has its places (region maps: every monster area at its arrival, every cave mouth, the people who
-- stand there for everyone; the capital: the fountain square and the buildings with a service; a cave: its entrance);
-- a place in a monster area opens at the area's level; every place has a name in pl and en; the Everlasting Map Stone
-- keeps its place (`pl`) or its owner's own spot (`sp`), a stone set to a map before picks its place there once; the
-- tooltip names the place; the server measures "here" itself and never takes a spot from the client.

local fs = require("@lune/fs")

local Areas = require("../src/shared/Data/Areas")
local ItemRoll = require("../src/shared/Logic/ItemRoll")
local Items = require("../src/shared/Data/Items")
local Locale = require("../src/shared/Util/Locale")
local Lands = require("../src/shared/Data/Lands")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Maps = require("../src/shared/Data/Maps")
local Npcs = require("../src/shared/Data/Npcs")
local StonePlaces = require("../src/shared/Logic/StonePlaces")
local TeleportStone = require("../src/shared/Logic/TeleportStone")
local TooltipModel = require("../src/shared/Logic/TooltipModel")
local TownPlaces = require("../src/shared/Logic/TownPlaces")
local TownSpots = require("../src/shared/Logic/TownSpots")
local T = require("./Test")

local REGIONS = { "meadows", "duskwood", "ashen", "frostpeak" }

local function stoneMaps(): { string }
	local out: { string } = {}
	for id, map in Maps.byId do
		if map.biome ~= "dungeon" and map.serverModes == nil then
			table.insert(out, id)
		end
	end
	table.sort(out)
	return out
end

local function render(text: StonePlaces.Text?, lang: string): string
	if not text then
		return ""
	end
	return StonePlaces.render(text, function(key: string, args: { [string]: any }?): string
		return Locale.T(key, args, lang)
	end)
end

-- A rendered name holds no raw key and no unfilled placeholder.
local function clean(text: string): boolean
	return text ~= "" and string.find(text, "{", 1, true) == nil and string.find(text, "%l%.%l") == nil
end

local function stone(id: string): any
	return ItemRoll.makeStack(id, 1, id)
end

T.describe("Map Stone places (owner 2026-12-09)", function()
	T.it("every Map Stone map has places; dungeons and server-mode maps none", function()
		for id, map in Maps.byId do
			local places = StonePlaces.list(id)
			local wanted = map.biome ~= "dungeon" and map.serverModes == nil
			T.expect({ id, #places > 0 }).toEqual({ id, wanted })
		end
		T.expect(#stoneMaps() >= 17).toBe(true)
	end)

	T.it("a region map lists every monster area, every cave mouth and its people", function()
		for _, mapId in REGIONS do
			local data = Areas.byMap[mapId]
			local count: { [string]: number } = { area = 0, cave = 0, npc = 0 }
			for _, place in StonePlaces.list(mapId) do
				count[place.kind] = (count[place.kind] or 0) + 1
			end
			T.expect({ mapId, count.area }).toEqual({ mapId, #data.areas })
			T.expect({ mapId, count.cave }).toEqual({ mapId, #data.caves })
			local people = 0
			for _, npc in Npcs.list do
				if npc.map == mapId and not npc.decoration and npc.showFrom == nil and npc.body == nil then
					people += 1
				end
			end
			T.expect({ mapId, count.npc }).toEqual({ mapId, people })
			T.expect(people >= 5).toBe(true)
		end
	end)

	T.it(
		"areas land on their arrival and open at their level; mouths in front of the cave; people in front of them",
		function()
			for _, mapId in REGIONS do
				for _, area in Areas.byMap[mapId].areas do
					local place = StonePlaces.get(mapId, `area:{area.id}`) :: StonePlaces.Place
					T.expect({ area.id, place ~= nil }).toEqual({ area.id, true })
					local arrive = area.arrive
					T.expect({ area.id, arrive ~= nil }).toEqual({ area.id, true }) -- every area has its road arrival (S22)
					local a = arrive :: { x: number, z: number }
					T.expect({ area.id, place.x, place.z, place.lock }).toEqual({ area.id, a.x, a.z, area.lv[1] })
				end
				for _, entrance in Areas.byMap[mapId].caves do
					local place = StonePlaces.get(mapId, `cave:{entrance.cave}`) :: StonePlaces.Place
					local arrival = Areas.arrivalOf(entrance.cave) :: { x: number, z: number }
					T.expect({ entrance.cave, place.x, place.z }).toEqual({ entrance.cave, arrival.x, arrival.z })
					T.expect({ entrance.cave, place.lookX, place.lookZ })
						.toEqual({ entrance.cave, entrance.x, entrance.z })
				end
				for _, place in StonePlaces.list(mapId) do
					if place.kind == "npc" then
						local npc = Npcs.get(place.ref) :: Npcs.NpcDef
						local d = math.sqrt((npc.position.x - place.x) ^ 2 + (npc.position.z - place.z) ^ 2)
						T.expect({ place.id, math.abs(d - StonePlaces.NPC_FRONT) < 1e-6 }).toEqual({ place.id, true })
						T.expect({ place.id, place.lock })
							.toEqual({ place.id, StonePlaces.lockAt(mapId, place.x, place.z) })
					end
					local map = Maps.get(mapId) :: Maps.MapDef
					local inside = math.abs(place.x) <= map.size.x / 2 and math.abs(place.z) <= map.size.z / 2
					-- 2026-12-22: or on a land of the map (Data/Lands: the Mill Village's wagoner), dry and walkable
					local land = Lands.at(map.offset.x + place.x, map.offset.z + place.z)
					if not inside and land and land.map == mapId then
						inside = MapTerrain.walkable(mapId, place.x, place.z)
					end
					T.expect({ place.id, inside }).toEqual({ place.id, true })
				end
			end
		end
	)

	T.it("people shown only from a quest on stay off the list", function()
		for _, npc in Npcs.list do
			if npc.showFrom ~= nil and npc.map ~= "city" then
				T.expect({ npc.id, StonePlaces.get(npc.map, `npc:{npc.id}`) }).toEqual({ npc.id, nil })
			end
		end
	end)

	T.it("the capital lists its square and the buildings with a service; each finds a free spot", function()
		local places = StonePlaces.list("city")
		-- owner 2026-12-17 (PLAN §14): the field watch towers with a stone come after the capital's own places
		local towns: { StonePlaces.Place } = {}
		for _, place in places do
			if place.kind == "town" then
				table.insert(towns, place)
			else
				T.expect({ place.id, place.kind, #towns }).toEqual({ place.id, "watch", #StonePlaces.CITY })
			end
		end
		T.expect(#towns).toBe(#StonePlaces.CITY)
		T.expect(places[1].id).toBe("town:rynek")
		for _, place in towns do
			T.expect({ place.id, place.kind, place.lock }).toEqual({ place.id, "town", nil })
			local x, z = TownSpots.start(place.ref)
			T.expect({ place.id, place.x, place.z }).toEqual({ place.id, x, z })
			T.expect({ place.id, TownPlaces.resolve(place.ref) ~= nil }).toEqual({ place.id, true })
		end
		-- the split start points are the same as the city's own (dev panel, /town tp)
		for _, entry in TownPlaces.list() do
			T.expect({ entry.id, TownPlaces.start(entry.id) }).toEqual({ entry.id, TownSpots.start(entry.id) })
		end
	end)

	-- owner 2026-12-15 (audit R01 teleporty P2): a boss cave also has the place in front of its dungeon (the old
	-- dungeon stones' landing)
	T.it("a cave or a crypt has its entrance; a boss cave also its dungeon's", function()
		local dungeons = 0
		for _, id in stoneMaps() do
			if id ~= "city" and not Areas.byMap[id] then
				local places = StonePlaces.list(id)
				local map = Maps.get(id) :: Maps.MapDef
				local door = map.dungeonEntrance
				T.expect({ id, #places, places[1].id, places[1].x, places[1].z }).toEqual({
					id,
					if door then 2 else 1,
					"entry",
					map.spawn.x,
					map.spawn.z,
				})
				if door then
					dungeons += 1
					local place = places[2]
					T.expect({ id, place.id, place.kind, place.ref, place.x, place.y, place.z }).toEqual({
						id,
						StonePlaces.DUNGEON,
						"dungeon",
						map.dungeonRegion,
						door.x,
						door.y,
						door.z,
					})
					T.expect(StonePlaces.refusal(id, StonePlaces.DUNGEON, 1)).toBeNil()
				end
			end
		end
		T.expect(dungeons).toBe(4)
	end)

	T.it("every place of every map has one id and a clean name in pl and en", function()
		for _, mapId in stoneMaps() do
			local seen: { [string]: boolean } = {}
			for _, place in StonePlaces.list(mapId) do
				T.expect({ mapId, place.id, seen[place.id] }).toEqual({ mapId, place.id, nil })
				seen[place.id] = true
				T.expect(StonePlaces.get(mapId, place.id)).toBe(place)
				local prefix = if place.kind == "entry" or place.kind == "dungeon"
					then place.kind
					else `{place.kind}:{place.ref}`
				T.expect(place.id).toBe(prefix)
				for _, lang in { "pl", "en" } do
					T.expect({ lang, place.nameKey, Locale.has(place.nameKey, lang) })
						.toEqual({ lang, place.nameKey, true })
					local full = render(StonePlaces.fullName(mapId, place.id, nil), lang)
					T.expect({ lang, place.id, full, clean(full) }).toEqual({ lang, place.id, full, true })
					local mapName = Locale.T((Maps.get(mapId) :: Maps.MapDef).nameKey, nil, lang)
					T.expect({ place.id, string.sub(full, 1, #mapName) }).toEqual({ place.id, mapName })
				end
			end
		end
	end)

	T.it("a place opens at its level; an unknown place or 'here' is never a picked place", function()
		local low = StonePlaces.get("meadows", "area:meadows_rabbitfields") :: StonePlaces.Place
		T.expect(StonePlaces.refusal("meadows", low.id, 1)).toBeNil()
		local locked: StonePlaces.Place? = nil
		for _, place in StonePlaces.list("frostpeak") do
			if place.kind == "area" and (place.lock or 0) > 1 then
				locked = place
			end
		end
		local high = locked :: StonePlaces.Place
		T.expect(StonePlaces.locked(high, 1)).toBe(true)
		T.expect(StonePlaces.refusal("frostpeak", high.id, 1)).toBe("portal.areaLocked")
		T.expect(StonePlaces.refusal("frostpeak", high.id, high.lock :: number)).toBeNil()
		T.expect(StonePlaces.refusal("meadows", "area:nowhere", 100)).toBe("error.badRequest")
		T.expect(StonePlaces.refusal("meadows", StonePlaces.HERE, 100)).toBe("error.badRequest")
		T.expect(StonePlaces.refusal("dungeon_meadows", "entry", 100)).toBe("error.badRequest")
		T.expect(StonePlaces.refusal("meadows", "area:duskwood_ruins", 100)).toBe("error.badRequest")
	end)

	T.it("an own spot is named by the nearest person, else its area, else 'your spot'", function()
		local npc = Npcs.get("fisher_wit") :: Npcs.NpcDef
		local near = StonePlaces.spotName("meadows", npc.position.x + 10, npc.position.z)
		T.expect(near.key).toBe("teleport.place.hereNear")
		T.expect(render(near, "pl")).toBe(`Twoje miejsce przy: {Locale.T(npc.nameKey, nil, "pl")}`)
		-- a corner of an area far from every person
		local found = 0
		for _, area in Areas.byMap.meadows.areas do
			local r = area.rect
			for _, corner in
				{ { r[1] + 5, r[2] + 5 }, { r[3] - 5, r[4] - 5 }, { r[1] + 5, r[4] - 5 }, { r[3] - 5, r[2] + 5 } }
			do
				local text = StonePlaces.spotName("meadows", corner[1], corner[2])
				if text.key == "teleport.place.hereIn" then
					found += 1
					T.expect(render(text, "pl")).toBe(`Twoje miejsce: {Locale.T(area.nameKey, nil, "pl")}`)
				end
			end
		end
		T.expect(found > 0).toBe(true)
		T.expect(StonePlaces.spotName("meadows_cave", 0, 0).key).toBe("teleport.place.here")
		for _, lang in { "pl", "en" } do
			local here = render(StonePlaces.fullName("meadows", StonePlaces.HERE, StonePlaces.spot(0, 0, 0, 0)), lang)
			T.expect({ lang, clean(here) }).toEqual({ lang, true })
		end
	end)

	T.it("an own spot is kept rounded, its yaw as the stone turns", function()
		local spot = StonePlaces.spot(12.345, -3.21, 400.06, 359.7)
		T.expect(spot).toEqual({ x = 12.3, y = -3.2, z = 400.1, r = 0 })
		for _, yaw in { 0, 45, 90, 180, 271 } do
			local r = math.rad(yaw)
			T.expect({ yaw, math.floor(StonePlaces.yawOf(-math.sin(r), -math.cos(r)) + 0.5) % 360 })
				.toEqual({ yaw, yaw })
		end
		T.expect(StonePlaces.isSpot(spot)).toBe(true)
		T.expect(StonePlaces.isSpot(nil)).toBe(false)
		T.expect(StonePlaces.isSpot("here")).toBe(false)
		T.expect(StonePlaces.isSpot({ x = 1, y = 2, z = 3 })).toBe(false)
		T.expect(StonePlaces.isSpot({ x = 0 / 0, y = 2, z = 3, r = 0 })).toBe(false)
		T.expect(StonePlaces.isSpot({ x = 1e9, y = 2, z = 3, r = 0 })).toBe(false)
	end)
end)

T.describe("The Everlasting Map Stone keeps its place (owner 2026-12-09)", function()
	local def = Items.get("stone_map_perm")

	T.it("set to a map only (before the places), it picks its place on that map once", function()
		local fresh = stone("stone_map_perm")
		T.expect({ TeleportStone.isSet(fresh, def), TeleportStone.needsPlace(fresh, def) }).toEqual({ false, false })
		local old = table.clone(fresh)
		old.at = "meadows"
		T.expect({ TeleportStone.isSet(old, def), TeleportStone.needsPlace(old, def) }).toEqual({ false, true })
		local seen = { meadows = true, duskwood = true }
		T.expect(TeleportStone.setRefusal(old, def, "meadows", seen)).toBeNil()
		T.expect(TeleportStone.setRefusal(old, def, "duskwood", seen)).toBe("teleport.bound")
		local full = table.clone(old)
		full.pl = "area:meadows_wolfhills"
		T.expect({ TeleportStone.isSet(full, def), TeleportStone.needsPlace(full, def) }).toEqual({ true, false })
		T.expect(TeleportStone.setRefusal(full, def, "meadows", seen)).toBe("teleport.bound")
	end)

	T.it("an own spot needs the spot itself; a place gone from the map is picked again", function()
		local here = stone("stone_map_perm")
		here.at, here.pl = "meadows", StonePlaces.HERE
		T.expect(TeleportStone.needsPlace(here, def)).toBe(true)
		here.sp = StonePlaces.spot(10, 2, 20, 90)
		T.expect({ TeleportStone.isSet(here, def), TeleportStone.needsPlace(here, def) }).toEqual({ true, false })
		local gone = stone("stone_map_perm")
		gone.at, gone.pl = "meadows", "npc:nobody"
		T.expect({ TeleportStone.isSet(gone, def), TeleportStone.needsPlace(gone, def) }).toEqual({ false, true })
		-- set before a boss dungeon (an old everlasting dungeon stone): whole; a single-use stone never keeps a place
		local dungeon = stone("stone_map_perm")
		dungeon.at, dungeon.pl = "ashen_cave", StonePlaces.DUNGEON
		T.expect({ TeleportStone.isSet(dungeon, def), TeleportStone.needsPlace(dungeon, def) }).toEqual({ true, false })
		local single = stone("stone_map")
		single.at, single.pl = "meadows", "area:meadows_wolfhills"
		T.expect(TeleportStone.isSet(single, Items.get("stone_map"))).toBe(false)
	end)

	T.it("the tooltip names the place, the own spot, or asks for the place", function()
		local function texts(item: any): string
			local out = {}
			for _, line in TooltipModel.build(item, nil, { lang = "pl", view = "compact" }).lines do
				table.insert(out, `{line.role}={line.text}`)
			end
			return table.concat(out, "\n")
		end
		local map = Locale.T((Maps.get("meadows") :: Maps.MapDef).nameKey, nil, "pl")
		local area = Locale.T("area.meadows_wolfhills", nil, "pl")
		local full = stone("stone_map_perm")
		full.at, full.pl = "meadows", "area:meadows_wolfhills"
		local wanted = Locale.T("tooltip.stoneAt", { map = `{map} · {area}` }, "pl")
		T.expect(string.find(texts(full), wanted, 1, true) ~= nil).toBe(true)
		T.expect(string.find(texts(full), "stonePick=", 1, true)).toBeNil()
		local npc = Npcs.get("fisher_wit") :: Npcs.NpcDef
		local own = stone("stone_map_perm")
		own.at, own.pl = "meadows", StonePlaces.HERE
		own.sp = StonePlaces.spot(npc.position.x + 4, 1, npc.position.z, 0)
		local person = Locale.T(npc.nameKey, nil, "pl")
		T.expect(string.find(texts(own), `Twoje miejsce przy: {person}`, 1, true) ~= nil).toBe(true)
		local old = stone("stone_map_perm")
		old.at = "meadows"
		local oldText = texts(old)
		T.expect(string.find(oldText, Locale.T("tooltip.stoneAt", { map = map }, "pl"), 1, true) ~= nil).toBe(true)
		T.expect(string.find(oldText, `stonePick={Locale.T("tooltip.stonePick", nil, "pl")}`, 1, true) ~= nil)
			.toBe(true)
	end)

	T.it("the server measures 'here' itself and checks every place before it sets the stone", function()
		local travel = fs.readFile("src/server/Services/TravelService.luau")
		for _, needle in
			{
				"local function useMapStone(player: Player, index: number, target: string, placeId: string?)",
				"spotHere(player, target, char.level or 1)",
				"StonePlaces.refusal(mapId, placeId, level)",
				"local _, err = mapTrip(player, target, placeId, nil)",
				"toMap(player, nil, item.at, item.pl, keptUid, item.sp)",
				"TeleportStone.isSet(item, def)",
			}
		do
			T.expect({ needle, string.find(travel, needle, 1, true) ~= nil }).toEqual({ needle, true })
		end
		-- the remote takes (index, map, place) and nothing else: no position from the client
		local defs = fs.readFile("src/shared/Net/Definitions.luau")
		local line = string.match(defs, "UseMapStone = {[^\n]*")
		T.expect(line ~= nil and string.find(line :: string, '{ "integer", "string", "string?" }', 1, true) ~= nil)
			.toBe(true)
		local items = fs.readFile("src/client/Controllers/ItemController.luau")
		T.expect(string.find(items, "TeleportStone.needsPlace(item, def)", 1, true) ~= nil).toBe(true)
		for _, lang in { "pl", "en" } do
			for _, key in
				{
					"teleport.alreadyHere",
					"teleport.spotBad",
					"teleport.hereRow",
					"teleport.backToMaps",
					"teleport.pickPlace",
					"teleport.section.area",
					"teleport.section.cave",
					"teleport.section.npc",
					"teleport.place.caveDetail",
					"tooltip.stonePick",
				}
			do
				T.expect({ lang, key, Locale.has(key, lang) }).toEqual({ lang, key, true })
			end
		end
	end)
end)

-- Owner 2026-12-15 (audit R01 teleporty P2): every old dungeon stone becomes the new stone 1:1 (Logic/StoneRenames).
T.describe("Old dungeon stones turn into the Stone of Travel (owner 2026-12-15)", function()
	local StoneRenames = require("../src/shared/Logic/StoneRenames")
	local AccountSchema = require("../src/shared/Logic/AccountSchema")
	local Inventory = require("../src/shared/Logic/Inventory")
	local Mail = require("../src/shared/Logic/Mail")

	local function old(id: string, extra: { [string]: any }?): any
		local item: any = { id = id, uid = `u-{id}`, n = 3, rarity = 1, up = 0, bound = true, locked = true }
		for k, v in extra or {} do
			item[k] = v
		end
		return item
	end

	T.it("single stones become Stones of Travel, keeping count, uid, binding and lock", function()
		for _, id in { "stone_dungeon", "stone_dungeon_meadows", "stone_dungeon_frostpeak" } do
			local item = old(id)
			T.expect(StoneRenames.apply(item)).toBe(true)
			T.expect({ id, item.id, item.n, item.uid, item.bound, item.locked, item.at })
				.toEqual({ id, "stone_map", 3, `u-{id}`, true, true, nil })
		end
	end)

	T.it("everlasting ones keep their dungeon as a set place and their rest", function()
		local fixed = old("stone_dungeon_duskwood_perm", { n = 1, cd = 123 })
		StoneRenames.apply(fixed)
		T.expect({ fixed.id, fixed.at, fixed.pl, fixed.cd }).toEqual({
			"stone_map_perm",
			"duskwood_cave",
			StonePlaces.DUNGEON,
			123,
		})
		T.expect(TeleportStone.isSet(fixed, Items.get("stone_map_perm"))).toBe(true)
		local set = old("stone_dungeon_perm", { n = 1, at = "ashen" })
		StoneRenames.apply(set)
		T.expect({ set.id, set.at, set.pl }).toEqual({ "stone_map_perm", "ashen_cave", StonePlaces.DUNGEON })
		local unset = old("stone_dungeon_perm", { n = 1 })
		StoneRenames.apply(unset)
		T.expect({ unset.id, unset.at, unset.pl }).toEqual({ "stone_map_perm", nil, nil })
		-- idempotent, other items untouched
		T.expect(StoneRenames.apply(set)).toBe(false)
		T.expect(StoneRenames.apply(old("stone_map"))).toBe(false)
		T.expect(StoneRenames.apply(old("stone_return_perm"))).toBe(false)
	end)

	T.it(
		"every load renames the backpack, the deposit and quest choices; a single stone's cave counts as visited",
		function()
			local data: any = AccountSchema.accountTemplate()
			local char: any = AccountSchema.characterTemplate()
			char.inventory =
				{ ["1"] = old("stone_dungeon_ashen"), ["2"] = old("stone_dungeon_meadows_perm", { n = 1 }) }
			char.visitedMaps = { city = true }
			data.characters = { c1 = char }
			data.deposit.items = { ["1"] = old("stone_dungeon_perm", { n = 1, at = "frostpeak" }) }
			AccountSchema.migrate(data)
			T.expect({ char.inventory["1"].id, char.inventory["2"].id, char.inventory["2"].at })
				.toEqual({ "stone_map", "stone_map_perm", "meadows_cave" })
			T.expect({ char.visitedMaps.ashen_cave, char.visitedMaps.meadows_cave }).toEqual({ true, nil })
			T.expect({ data.deposit.items["1"].id, data.deposit.items["1"].at })
				.toEqual({ "stone_map_perm", "frostpeak_cave" })
		end
	)

	T.it("anything coming into a backpack or read from the mail comes renamed", function()
		local inv: Inventory.Inventory = {}
		local incoming = old("stone_dungeon_ashen", { locked = nil })
		Inventory.add(inv, 10, incoming, function(): string
			return "x"
		end)
		T.expect(inv["1"].id).toBe("stone_map")
		T.expect(incoming.id).toBe("stone_dungeon_ashen") -- the caller's table is untouched
		local box = Mail.box({ parcels = { p = { items = { old("stone_dungeon_meadows") } } } })
		T.expect(box.parcels.p.items[1].id).toBe("stone_map")
	end)
end)
