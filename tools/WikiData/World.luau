--!strict
-- World files (S34): maps.json (Data/Maps without lighting and music), areas.json (Data/Areas: named areas with the
-- spawn totals of Data/Spawns, roads, lakes, streams, cave entrances, NPC spots and quest anchors; S134i: the Elite II
-- hideouts), caves.json,
-- portals.json, npcs.json, shops.json (prices in gold through ItemValue.buyPrice, key `gold`). World.mapsData() and
-- World.areasData() are plain functions so tools/wikimap.luau (S37) can reuse them.

local Areas = require("../../src/shared/Data/Areas")
local Classes = require("../../src/shared/Data/Classes")
local Clean = require("./Clean")
local ItemValue = require("../../src/shared/Logic/ItemValue")
local Json = require("./Json")
local LootTables = require("../../src/shared/Data/LootTables")
local Maps = require("../../src/shared/Data/Maps")
local Names = require("./Names")
local Npcs = require("../../src/shared/Data/Npcs")
local PathData = require("../../src/shared/Data/Paths")
local QuestData = require("../../src/shared/Data/Quests")
local Places = require("./Places")
local Portals = require("../../src/shared/Data/Portals")
local Rarities = require("../../src/shared/Data/Rarities")
local Schema = require("./Schema")
local Shops = require("../../src/shared/Data/Shops")
local Spawns = require("../../src/shared/Data/Spawns")
local Town = require("../../src/shared/Data/Town")
local Visibility = require("./Visibility")
local WanderingMerchant = require("../../src/shared/Data/WanderingMerchant")
local WorldWays = require("../../src/shared/Data/WorldWays")

local S = Schema
local arr, map, rec = S.arr, S.map, S.rec

local World = {}

local Point = rec("Point", { x = "number", z = "number" })
local Point3 = rec("Point3", { x = "number", y = "number", z = "number" })
local Range = rec("LevelRange", { min = "int", max = "int" })

S.file(
	"maps",
	rec("MapsFile", {
		maps = arr(rec("MapInfo", {
			id = "string",
			name = "name",
			zone = "string",
			minLevel = "int",
			maxLevel = "int",
			size = Point,
			spawn = Point3,
			offset = Point3,
			biome = "string",
			worldMap = rec("WorldMapPos", { x = "number", y = "number" }),
			links = arr("ref:maps"),
			["dungeonRegion?"] = "string",
			["dungeonEntrance?"] = Point3,
			kind = "string", -- city, region, cave, dungeon, other
			["route?"] = arr("ref:maps"), -- S37: MapRoute.path("city", id)
		})),
		-- the walked ways between the lands (Data/WorldWays); the name as on the world map
		ways = arr(rec("MapWay", {
			id = "string",
			from = "ref:maps",
			to = "ref:maps",
			minLevel = "int",
			["name?"] = "name",
			shortcut = "bool",
		})),
	})
)

local Area = rec("Area", {
	id = "string",
	map = "ref:maps",
	name = "name",
	levelMin = "int",
	levelMax = "int",
	kinds = arr("ref:monsters"),
	rect = arr("number"),
	groups = "int",
	monsters = "int",
	respawnMin = "number",
	respawnMax = "number",
	["landmark?"] = Point,
	["arrive?"] = Point,
	["decor?"] = "string",
	["profile?"] = "string",
})

S.file(
	"areas",
	rec("AreasFile", {
		areas = arr(Area),
		maps = map(rec("MapFeatures", {
			roads = arr(rec("Road", { points = arr("number"), width = "number", material = "string" })),
			lakes = arr(rec("Lake", { x = "number", z = "number", r = "number" })),
			streams = arr(
				rec("StreamInfo", { id = "string", points = arr("number"), widths = arr("number"), into = "string" })
			),
			caves = arr(rec("CaveEntranceInfo", { cave = "ref:caves", x = "number", z = "number", rot = "number" })),
			npcSpots = map(rec("NpcSpotInfo", { x = "number", z = "number", facing = "number" })),
			questAnchors = arr(rec("QuestAnchorInfo", { id = "string", x = "number", z = "number" })),
		})),
		groups = map(arr(Places.Group)), -- S37: monster groups of every region and cave map (Data/Spawns)
		-- S134i: the Elite II hideouts of the region maps (Data/Areas lairs, their spawners from Data/Spawns)
		lairs = arr(rec("Lair", {
			id = "string",
			map = "ref:maps",
			area = "ref:areas",
			name = "name",
			levelMin = "int",
			levelMax = "int",
			x = "number",
			z = "number",
			r = "number",
			elite2 = "ref:monsters",
			elite2Level = "int",
			slots = arr("name"), -- the Elite II's own slot groups (LootTables.elite2Groups, names of slot.*)
			respawnMin = "number", -- the Elite II's respawn window (s)
			respawnMax = "number",
			guards = arr("ref:monsters"),
			guardGroups = "int",
			nodes = arr("string"),
		})),
	})
)

S.file(
	"caves",
	rec("CavesFile", {
		caves = arr(rec("Cave", {
			id = "string",
			name = "name",
			region = "ref:maps",
			levelMin = "int",
			levelMax = "int",
			normal = arr("ref:monsters"),
			elites = arr("ref:monsters"),
			elite2 = arr("ref:monsters"),
			-- S134h: each Elite II of the cave with its own slot groups (LootTables.elite2Groups, names of slot.*)
			elite2Loot = arr(rec("CaveElite2Loot", { kind = "ref:monsters", slots = arr("name") })),
			eliteGroups = "int",
			ores = arr("string"),
			oreCount = "int",
			boss = "bool",
			groups = "int",
			monsters = "int",
			["entrance?"] = rec("CaveEntrance", { x = "number", z = "number", rot = "number" }),
			["arrival?"] = Point,
			["profile?"] = "string",
		})),
	})
)

S.file(
	"portals",
	rec("PortalsFile", {
		portals = arr(rec("PortalInfo", {
			id = "string",
			map = "ref:maps",
			target = "ref:maps",
			kind = "string",
			x = "number",
			z = "number",
			rot = "number",
			["arrive?"] = Point,
		})),
	})
)

S.file(
	"npcs",
	rec("NpcsFile", {
		npcs = arr(rec("Npc", {
			id = "string",
			name = "name",
			["greeting?"] = "name",
			["role?"] = "name", -- S37: npc.<id>.role
			["building?"] = "string", -- S43: Town.npcSpot(id).at (city NPCs)
			["buildingName?"] = "name", -- S43: town.sign.<at>
			map = "ref:maps",
			x = "number",
			z = "number",
			facing = "number",
			services = arr("string"),
			["shop?"] = "ref:shops",
			icon = "string",
			colors = rec("NpcColors", { body = "color", accent = "color" }),
			decoration = "bool",
		})),
		services = map("name"), -- S37: npc.service.<id> of every service an NPC offers
	})
)

S.file(
	"shops",
	rec("ShopsFile", {
		shops = arr(rec("Shop", {
			id = "string",
			npcs = arr("ref:npcs"),
			classTabs = "bool",
			["weekly?"] = "int", -- the shop sells only this many of its entries, others every week (Logic/ShopStock)
			entries = arr(rec("ShopEntry", {
				item = "ref:items",
				gold = "int",
				["goldPerLevel?"] = "int",
				["ilvl?"] = "int",
				rarity = "string",
				["el?"] = "string",
				["level?"] = "int",
				["classes?"] = arr("string"),
				["key?"] = "string",
			})),
		})),
		weaponsmithTiers = arr("int"),
		-- WIKI-3 (S159w): the wandering merchant (Data/WanderingMerchant): when, where and what he may bring, with
		-- prices in gold or Hunter's Marks (never Robux or Dragon Shards; the price keys are `gold` / `marks`)
		["wanderer?"] = rec("Wanderer", {
			name = "name",
			utc = arr("string"), -- arrival times, UTC
			plWinter = arr("string"), -- the same in Polish winter time (UTC+1)
			plSummer = arr("string"), -- and summer time (UTC+2)
			everyHours = "number",
			stayMin = "number",
			warnMin = arr("number"),
			leavingMin = "number",
			spots = arr(
				rec("WandererSpot", { id = "string", name = "name", map = "ref:maps", x = "number", z = "number" })
			),
			maps = arr(rec("WandererMap", { map = "ref:maps", chance = "number", min = "int", max = "int" })),
			gear = rec("WandererGear", {
				count = "int",
				limit = "int",
				rarities = arr(rec("WandererGearRarity", {
					rarity = "string",
					chance = "number",
					["goldPerLevel?"] = "int",
					["marks?"] = "int",
				})),
			}),
			materialCount = "int",
			consumableCount = "int",
			offers = arr(rec("WandererOffer", {
				key = "string",
				group = "string", -- material, consumable, local (one a visit at a camp of `map`) or rare (one a visit)
				["map?"] = "ref:maps",
				kind = "string",
				["item?"] = "ref:items",
				n = "int",
				["gold?"] = "int",
				["goldPerLevel?"] = "int",
				["goldShare?"] = "number", -- potions: share of the alchemist's price
				["marks?"] = "int",
				minLevel = "int",
				limit = "int",
				chance = "number", -- weight share within its pool
			})),
			rareLegendary = "number", -- chance that the rarity's gear is Legendary
			dyes = arr(rec("WandererDye", { name = "name", color = "color", color2 = "color" })),
			dyeGold = "int",
		}),
	})
)

function World.mapKind(map: any): string
	if map.id == "city" then
		return "city"
	elseif Areas.byMap[map.id] then
		return "region"
	elseif Areas.caves.get(map.id) then
		return "cave"
	elseif map.dungeonRegion or string.sub(map.id, 1, 8) == "dungeon_" then
		return "dungeon"
	end
	return "other"
end

function World.mapsData(hidden: { [string]: boolean }): { any }
	local list = {}
	for _, id in Clean.keys(Maps.byId) do
		local m = Maps.byId[id]
		if not hidden[id] then
			table.insert(list, {
				id = id,
				name = Names.of(m.nameKey),
				zone = m.zone,
				minLevel = m.minLevel,
				maxLevel = m.maxLevel,
				size = { x = m.size.x, z = m.size.z },
				spawn = Clean.clean(m.spawn),
				offset = Clean.clean(m.offset),
				biome = m.biome,
				worldMap = Clean.clean(m.worldMap),
				links = Clean.dropRefs(Clean.clean(m.links), hidden),
				dungeonRegion = m.dungeonRegion,
				dungeonEntrance = if m.dungeonEntrance then Clean.clean(m.dungeonEntrance) else nil,
				kind = World.mapKind(m),
				route = Places.route(id),
			})
		end
	end
	return list
end

function World.maps(ctx: any): any
	local ways = {}
	for _, way in WorldWays do
		if not ctx.hidden[way.from] and not ctx.hidden[way.to] then
			local key = `worldmap.pass.{way.id}`
			table.insert(ways, {
				id = way.id,
				from = way.from,
				to = way.to,
				minLevel = way.minLevel,
				name = if Names.has(key) then Names.of(key) else nil,
				shortcut = way.shortcut == true,
			})
		end
	end
	return { maps = World.mapsData(ctx.hidden), ways = ways }
end

-- Spawn totals of an area / cave id over every map: groups, monsters, respawn range.
local function spawnTotals(): { [string]: any }
	local out: { [string]: any } = {}
	for _, mapId in Clean.keys(Spawns.byMap) do
		for _, s in Spawns.byMap[mapId] do
			-- (2026-12-23: a camp's own Elite, AreaSpawns.placeElites, is no group of the area with its respawn)
			if s.areaId and not (s.variant == "elite" and s.post) then
				local t = out[s.areaId]
				if not t then
					t = { groups = 0, monsters = 0, respawnMin = s.respawn.min, respawnMax = s.respawn.max }
					out[s.areaId] = t
				end
				t.groups += 1
				t.monsters += s.count
				t.respawnMin = math.min(t.respawnMin, s.respawn.min)
				t.respawnMax = math.max(t.respawnMax, s.respawn.max)
			end
		end
	end
	return out
end

-- S96: quest anchors that only side quests hidden from the wiki use (the stable arc until S97) stay off the map.
local function hiddenAnchors(): { [string]: boolean }
	local hidden = Visibility.collect()
	local usedHidden: { [string]: boolean } = {}
	local usedShown: { [string]: boolean } = {}
	for _, quest in QuestData.Side.list do
		for _, objective in quest.objectives do
			local ids: { string } = objective.anchors or (if objective.anchor then { objective.anchor } else {})
			for _, id in ids do
				if hidden[quest.id] then
					usedHidden[id] = true
				else
					usedShown[id] = true
				end
			end
		end
	end
	local out: { [string]: boolean } = {}
	for id in usedHidden do
		if not usedShown[id] then
			out[id] = true
		end
	end
	return out
end

function World.areasData(): any
	local totals = spawnTotals()
	local secretAnchors = hiddenAnchors()
	local areas = {}
	local features = {}
	for _, mapId in Clean.keys(Areas.byMap) do
		local data = Areas.byMap[mapId]
		for _, a in data.areas do
			local t = totals[a.id] or { groups = 0, monsters = 0, respawnMin = 0, respawnMax = 0 }
			table.insert(areas, {
				id = a.id,
				map = mapId,
				name = Names.of(a.nameKey),
				levelMin = a.lv[1],
				levelMax = a.lv[2],
				kinds = Clean.clean(a.kinds),
				rect = Clean.clean(a.rect),
				groups = t.groups,
				monsters = t.monsters,
				respawnMin = t.respawnMin,
				respawnMax = t.respawnMax,
				landmark = if a.landmark then { x = a.landmark.x, z = a.landmark.z } else nil,
				arrive = if a.arrive then { x = a.arrive.x, z = a.arrive.z } else nil,
				decor = a.decor,
				profile = (a :: any).profile,
			})
		end
		local streams = {}
		for _, st in data.streams or {} do
			table.insert(
				streams,
				{ id = st.id, points = Clean.clean(st.points), widths = Clean.clean(st.widths), into = st.into }
			)
		end
		local anchors = {}
		for _, q in data.questAnchors or {} do
			-- S102: an anchor with wiki = false (none since S109) stays off the map too
			if not secretAnchors[q.id] and (q :: any).wiki ~= false then
				table.insert(anchors, { id = q.id, x = q.x, z = q.z })
			end
		end
		local spots = Json.object({})
		for _, key in Clean.keys(data.npcSpots or {}) do
			local spot = (data.npcSpots :: any)[key]
			-- S103: unpublished NPC places (wiki = false; none since S109)
			if spot.wiki ~= false then
				spots[key] = { x = spot.x, z = spot.z, facing = spot.facing }
			end
		end
		-- (the place of an entrance's signpost, `sign`, is the game's own)
		local caves = {}
		for _, c in data.caves do
			table.insert(caves, { cave = c.cave, x = c.x, z = c.z, rot = c.rot })
		end
		local roads = {}
		for _, r in data.roads do
			table.insert(roads, { points = Clean.clean(r.points), width = r.width, material = r.material })
		end
		features[mapId] = {
			roads = roads,
			lakes = Clean.clean(data.lakes),
			streams = streams,
			caves = caves,
			npcSpots = spots,
			questAnchors = anchors,
		}
	end
	-- S134i: the Elite II hideouts with their Elite II's level, loot and respawn (one function with the game)
	local lairs = {}
	for _, mapId in Clean.keys(Areas.byMap) do
		for _, lair in (Areas.byMap[mapId].lairs or {}) :: { any } do
			local spawners = assert(Spawns.byMap[mapId], mapId)
			local spawner: any = nil
			for _, s in spawners do
				if s.lair == lair.id and s.variant == "elite2" then
					spawner = s
				end
			end
			-- the guards that really stand there: the fixed groups of the hideout, not the pool they were drawn from
			local guards: { string } = {}
			for _, s in spawners do
				if s.lair == lair.id and s.variant == "normal" then
					for _, kind in s.members or { s.monster } do
						if not table.find(guards, kind) then
							table.insert(guards, kind)
						end
					end
				end
			end
			local slots = {}
			for _, group in LootTables.elite2Groups(lair.elite2) do
				table.insert(slots, Names.of(LootTables.slotKey(group)))
			end
			table.insert(lairs, {
				id = lair.id,
				map = mapId,
				area = lair.area,
				name = Names.of(lair.nameKey),
				levelMin = lair.lv[1],
				levelMax = lair.lv[2],
				x = lair.x,
				z = lair.z,
				r = lair.r,
				elite2 = lair.elite2,
				elite2Level = if spawner then spawner.level.max else lair.lv[2],
				slots = slots,
				respawnMin = if spawner then spawner.respawn.min else 0,
				respawnMax = if spawner then spawner.respawn.max else 0,
				guards = guards,
				guardGroups = lair.guardGroups,
				nodes = Clean.clean(lair.nodes),
			})
		end
	end
	return { areas = areas, maps = features, groups = Places.groups(), lairs = lairs }
end

function World.areas(_ctx: any): any
	return World.areasData()
end

-- S134h: the loot of each Elite II of a cave: its slot groups by name (Data/LootTables, one function with the game).
local function elite2Loot(kinds: { string }): { any }
	local out = {}
	for _, kind in kinds do
		local slots = {}
		for _, group in LootTables.elite2Groups(kind) do
			table.insert(slots, Names.of(LootTables.slotKey(group)))
		end
		table.insert(out, { kind = kind, slots = slots })
	end
	return out
end

function World.caves(_ctx: any): any
	local totals = spawnTotals()
	local list = {}
	for _, cave in Areas.caves.list do
		local t = totals[cave.id] or { groups = 0, monsters = 0 }
		local entrance = Areas.entranceOf(cave.id)
		table.insert(list, {
			id = cave.id,
			name = Names.of(cave.nameKey),
			region = cave.region,
			levelMin = cave.levels[1],
			levelMax = cave.levels[2],
			normal = Clean.clean(cave.normal),
			elites = Clean.clean(cave.elites),
			elite2 = Clean.clean(cave.elite2),
			elite2Loot = elite2Loot(cave.elite2),
			eliteGroups = cave.eliteGroups,
			ores = Clean.clean(cave.ores),
			oreCount = cave.oreCount,
			boss = cave.boss,
			groups = t.groups,
			monsters = t.monsters,
			entrance = if entrance then { x = entrance.x, z = entrance.z, rot = entrance.rot } else nil,
			arrival = Areas.arrivalOf(cave.id),
			profile = (cave :: any).profile,
		})
	end
	return { caves = list }
end

function World.portals(ctx: any): any
	local list = {}
	for _, p in Portals.list do
		if not ctx.hidden[p.map] and not ctx.hidden[p.target] then
			table.insert(list, {
				id = p.id,
				map = p.map,
				target = p.target,
				kind = p.kind,
				x = p.x,
				z = p.z,
				rot = p.rot,
				arrive = if p.arrive then { x = p.arrive.x, z = p.arrive.z } else nil,
			})
		end
	end
	return { portals = list }
end

-- S43: the city building an NPC stands at (Town.npcSpot(id).at), nil outside the city plan.
function World.buildingOf(id: string): string?
	local spot = Town.npcSpot(id)
	return spot and (spot :: any).at or nil
end

function World.npcs(ctx: any): any
	local list = {}
	for _, n in Npcs.list do
		if not ctx.hidden[n.id] then
			table.insert(list, {
				id = n.id,
				name = Names.of(n.nameKey),
				greeting = Names.opt(n.greetingKey),
				role = Names.opt(`npc.{n.id}.role`),
				building = World.buildingOf(n.id),
				buildingName = World.buildingOf(n.id)
					and (
						Names.opt(`town.sign.{World.buildingOf(n.id)}`) or Names.opt(`map.building.{World.buildingOf(n.id)}`)
					),
				map = n.map,
				x = n.position.x,
				z = n.position.z,
				facing = n.facing,
				services = Clean.clean(n.services),
				shop = n.shop,
				icon = n.icon,
				colors = { body = n.colors.body, accent = n.colors.accent },
				decoration = n.decoration == true,
			})
		end
	end
	local services = Json.object({})
	local seen = {}
	for _, n in list do
		for _, service in n.services do
			if not seen[service] then
				seen[service] = true
				services[service] = Names.opt(`npc.service.{service}`) or { pl = service, en = service }
			end
		end
	end
	return { npcs = list, services = services }
end

function World.shops(ctx: any): any
	local npcsOf: { [string]: { string } } = {}
	for _, n in Npcs.list do
		if n.shop and not ctx.hidden[n.id] then
			npcsOf[n.shop] = npcsOf[n.shop] or {}
			table.insert(npcsOf[n.shop], n.id)
		end
	end
	-- S57: entries sold only to classes with paths (needsPaths) go out with the classes whose paths are published
	-- (wiki ~= false); with no such class, not at all (as in the game).
	local pathClasses: { string } = {}
	for _, classId in Classes.order do
		for _, path in PathData.byClass[classId] or {} do
			if path.wiki ~= false then
				table.insert(pathClasses, classId)
				break
			end
		end
	end
	local list = {}
	ctx.shopItems = {}
	for _, id in Clean.keys(Shops.byId) do
		local shop = Shops.byId[id]
		local entries = {}
		for _, e in shop.entries do
			local classes = e.classes
			if e.needsPaths then
				classes = pathClasses
			end
			if not ctx.hidden[e.item] and not (e.needsPaths and #pathClasses == 0) then
				local item = ItemValue.entryItem(e)
				local entry = {
					item = e.item,
					gold = ItemValue.buyPrice(e, shop, 1),
					goldPerLevel = e.pricePerLevel,
					ilvl = e.ilvl,
					rarity = Rarities.get(item.rarity).key,
					el = e.el,
					level = e.level,
					classes = if classes then Clean.clean(classes) else nil,
					key = e.key,
				}
				table.insert(entries, entry)
				ctx.shopItems[e.item] = ctx.shopItems[e.item] or {}
				table.insert(ctx.shopItems[e.item], { shop = id, gold = entry.gold, ilvl = e.ilvl })
			end
		end
		-- S95: class vendors (key kept for the wiki shape)
		table.insert(list, {
			id = id,
			npcs = npcsOf[id] or {},
			classTabs = shop.class ~= nil,
			weekly = if shop.weekly then shop.weekly.count else nil,
			entries = entries,
		})
	end
	return {
		shops = list,
		weaponsmithTiers = Clean.clean(Shops.WEAPONSMITH_TIERS),
		wanderer = if ctx.hidden.wanderer then nil else World.wanderer(ctx),
	}
end

-- The chance that every entry of a pool is among `count` weighted draws without repeats (Logic/WanderingMerchant
-- `draw`), for a character who may buy the whole pool. Exact: walks every order of draws (pools of a few entries).
local function drawChances(pool: { any }, count: number): { number }
	local out = table.create(#pool, 0)
	local taken: { [number]: boolean } = {}
	local function step(left: number, p: number)
		if left == 0 then
			return
		end
		local total = 0
		for i, e in pool do
			total += if taken[i] then 0 else e.weight
		end
		if total <= 0 then
			return
		end
		for i, e in pool do
			if not taken[i] then
				local q = p * e.weight / total
				out[i] += q
				taken[i] = true
				step(left - 1, q)
				taken[i] = nil :: any
			end
		end
	end
	step(count, 1)
	return out
end

local function clock(seconds: number): string
	local m = math.floor(seconds / 60 + 0.5) % (24 * 60)
	return string.format("%02d:%02d", m // 60, m % 60)
end

-- WIKI-3 (S159w): the wandering merchant's schedule, places and possible stock (Data/WanderingMerchant).
function World.wanderer(ctx: any): any
	local W = WanderingMerchant
	local sch = W.schedule
	local utc, winter, summer = {}, {}, {}
	local t = sch.offset
	while t < 24 * 3600 do
		table.insert(utc, clock(t))
		table.insert(winter, clock(t + 3600))
		table.insert(summer, clock(t + 7200))
		t += sch.interval
	end
	local spots = {}
	for _, sp in W.spots do
		table.insert(spots, {
			id = sp.id,
			name = Names.of(`wanderer.spot.{sp.id}`),
			map = sp.map,
			x = sp.x,
			z = sp.z,
		})
	end
	local weightTotal = 0
	for _, w in W.mapWeights do
		weightTotal += w
	end
	local maps = {}
	for _, mapId in Clean.keys(W.mapWeights) do
		local band = W.bands[mapId]
		table.insert(maps, { map = mapId, chance = W.mapWeights[mapId] / weightTotal, min = band[1], max = band[2] })
	end
	table.sort(maps, function(a, b)
		return a.min < b.min or (a.min == b.min and a.map < b.map)
	end)
	local rarityTotal = 0
	for _, w in W.gear.rarity do
		rarityTotal += w
	end
	local rarities = {}
	for _, r in Clean.keys(W.gear.rarity) do
		local price = W.gear.price[r]
		table.insert(rarities, {
			rarity = Rarities.get(r).key,
			chance = W.gear.rarity[r] / rarityTotal,
			goldPerLevel = if price.currency == "gold" then price.perLevel else nil,
			marks = if price.currency == "marks" then price.price else nil,
		})
	end
	local offers = {}
	local function addPool(pool: { any }, group: string, count: number, mapId: string?)
		local chances = drawChances(pool, count)
		for i, e in pool do
			local itemId = if e.kind == "item" then e.id else nil
			if not (itemId and ctx.hidden[itemId]) then
				local gold = e.currency == "gold" and e.kind ~= "potion" and e.price or nil
				table.insert(offers, {
					key = e.key,
					group = group,
					map = mapId,
					kind = e.kind,
					item = itemId,
					n = e.n,
					gold = if gold then math.floor(gold + 0.5) else nil,
					goldPerLevel = if e.currency == "gold" then e.perLevel else nil,
					goldShare = if e.kind == "potion" then e.price else nil,
					marks = if e.currency == "marks" then e.price else nil,
					minLevel = e.minLevel,
					limit = e.limit,
					chance = chances[i],
				})
			end
		end
	end
	addPool(W.materials, "material", W.materialCount)
	addPool(W.consumables, "consumable", W.consumableCount)
	for _, map in maps do
		if W.localMaterials[map.map] then
			addPool(W.localMaterials[map.map], "local", 1, map.map)
		end
	end
	addPool(W.rare, "rare", 1)
	local rareTotal = 0
	for _, w in W.gear.rareRarity do
		rareTotal += w
	end
	local Cosmetics = (require :: any)("../../src/shared/Data/Cosmetics")
	local dyes = {}
	for _, id in W.dyes do
		local c = Cosmetics.get(id)
		if c then
			table.insert(dyes, {
				name = Names.of(`cosmetic.{id}`),
				color = c.dye and c.dye.main or c.color,
				color2 = c.dye and c.dye.second or c.color2 or c.color,
			})
		end
	end
	local warn = {}
	for _, w in sch.warn do
		table.insert(warn, w / 60)
	end
	return {
		name = Names.of("npc.wanderer.name"),
		utc = utc,
		plWinter = winter,
		plSummer = summer,
		everyHours = sch.interval / 3600,
		stayMin = sch.duration / 60,
		warnMin = warn,
		leavingMin = sch.leaving / 60,
		spots = spots,
		maps = maps,
		gear = { count = W.gear.count, limit = W.gear.limit, rarities = rarities },
		materialCount = W.materialCount,
		consumableCount = W.consumableCount,
		offers = offers,
		dyes = dyes,
		dyeGold = W.dyePrice,
		rareLegendary = W.gear.rareRarity[4] / rareTotal,
	}
end

return World
