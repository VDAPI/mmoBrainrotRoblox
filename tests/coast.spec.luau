--!strict
-- Wybrzeże Mgieł (2026-12-22, docs/zespol/swiat/PLAN.md §2): the coast's square in the one world (touching Mill
-- Vale's south edge, no other square or land under it), the open sea to the south edge, pass 8 Nadmorski Trakt walked
-- from Mill Vale down to the port with no level limit, the Meadows' river through the north hills to its mouth under
-- the cove road's bridge, Port Mgieł (its two model files, the placeholder, the outpost and wagon quest, the captain
-- with the voyages "Wkrótce", the Master Angler), the two hunting grounds (10-16, 14-20) on dry land and the budget.

local Ambience = require("../src/shared/Data/Ambience")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local CoastGen = require("../src/shared/Logic/CoastGen")
local Horizons = require("../src/shared/Data/Horizons")
local ItemValue = require("../src/shared/Logic/ItemValue")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local Monsters = require("../src/shared/Data/Monsters")
local MusicPick = require("../src/shared/Logic/MusicPick")
local Npcs = require("../src/shared/Data/Npcs")
local Outposts = require("../src/shared/Data/Outposts")
local PortalShop = require("../src/shared/Data/PortalShop")
local Quests = require("../src/shared/Data/Quests")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local ShopStock = require("../src/shared/Logic/ShopStock")
local Shops = require("../src/shared/Data/Shops")
local Shapes = require("../src/shared/Data/Terrain")
local Test = require("./Test")
local Voyages = require("../src/shared/Data/Voyages")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")
local WorldModelsData = require("../src/shared/Data/WorldModels")
local WorldRegions = require("../src/shared/Logic/WorldRegions")
local WorldWays = require("../src/shared/Data/WorldWays")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local describe, it, expect = Test.describe, Test.it, Test.expect

local T = assert(RegionTerrain.get("coast"), "coast terrain")
local MAP = assert(Maps.get("coast"), "coast map")
local DATA = Areas.byMap.coast
local SITES = assert(DATA.sites, "coast sites")
local O = assert(WorldLayout.offset("coast", true), "coast offset")
local HALF = MAP.size.x / 2
local SEA = assert(Shapes.byMap.coast.lakeLevel, "coast lakeLevel")
local MILL = assert(Lands.get("millvale"), "millvale")
local MILL_T = assert(LandTerrain.get("millvale"), "millvale terrain")

local function wayById(id: string): any
	for _, way in WorldWays do
		if way.id == id then
			return way
		end
	end
	return nil
end

-- The ground under a world point on the trakt: Mill Vale's (its seam included) or the coast's.
local function ground(x: number, z: number): number
	if Lands.at(x, z, true) then
		return MILL_T.worldHeight(x, z)
	end
	return T.height(x - O.x, z - O.z) + (O.y or 0)
end

local function wet(x: number, z: number): boolean
	if Lands.at(x, z, true) then
		return MILL_T.isWater(x - MILL.x, z - MILL.z)
	end
	return T.isWater(x - O.x, z - O.z)
end

-- Points every `step` studs along a flat list of points { x1, z1, x2, z2, ... } or a list of { x, z }.
local function along(pts: { any }, step: number): { { number } }
	local list: { { number } } = {}
	if type(pts[1]) == "number" then
		for i = 1, #pts - 1, 2 do
			table.insert(list, { pts[i], pts[i + 1] })
		end
	else
		for _, p in pts do
			table.insert(list, { p[1], p[2] })
		end
	end
	local out: { { number } } = {}
	for i = 1, #list - 1 do
		local a, b = list[i], list[i + 1]
		local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		local n = math.max(1, math.ceil(len / step))
		for k = 0, n - 1 do
			table.insert(out, { a[1] + (b[1] - a[1]) * k / n, a[2] + (b[2] - a[2]) * k / n })
		end
	end
	table.insert(out, list[#list])
	return out
end

local MAX_SLOPE = 30 -- degrees over 8 studs: a walked road

local function slopeProblem(samples: { { number } }, height: (x: number, z: number) -> number, what: string): string?
	for i = 1, #samples - 1 do
		local a, b = samples[i], samples[i + 1]
		local run = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		if run > 0.5 then
			local deg = math.deg(math.atan(math.abs(height(b[1], b[2]) - height(a[1], a[2])) / run))
			if deg > MAX_SLOPE then
				return `{what}: slope {math.floor(deg)} deg at ({math.floor(a[1])}, {math.floor(a[2])})`
			end
		end
	end
	return nil
end

describe("Wybrzeże Mgieł: the square in the one world", function()
	it("stands south of Mill Vale, touching its south edge, on no other square or land", function()
		expect(WorldLayout.isOpen("coast", true)).toBe(true)
		expect(O.x).toBe(-200)
		expect(O.z).toBe(2952)
		expect(MAP.size.x).toBe(T.HALF * 2)
		expect(MAP.size.z).toBe(MAP.size.x)
		-- Mill Vale's south edge is the square's north edge, their spans of x overlapping
		expect(O.z - HALF).toBe(MILL.z + MILL.hz)
		expect(O.x - HALF < MILL.x + MILL.hx and O.x + HALF > MILL.x - MILL.hx).toBe(true)
		for _, id in WorldLayout.PROTO_OPEN do
			if id ~= "coast" then
				local m = assert(Maps.get(id), id)
				local o = WorldLayout.offset(id, true) or { x = 0, z = 0 }
				local h = m.size.x / 2
				local overlap = math.abs(o.x - O.x) < h + HALF and math.abs(o.z - O.z) < h + HALF
				expect({ id, overlap }).toEqual({ id, false })
			end
		end
		for _, land in Lands.list do
			local overlap = math.abs(land.x - O.x) < land.hx + HALF and math.abs(land.z - O.z) < land.hz + HALF
			expect({ land.id, overlap }).toEqual({ land.id, false })
		end
		-- the levels of the brief and the region watcher's map for its middle
		expect(MAP.minLevel).toBe(10)
		expect(MAP.maxLevel).toBe(20)
		expect(WorldRegions.mapAt(O.x, O.z, "meadows")).toBe("coast")
		expect(table.find(MAP.links, "meadows") ~= nil).toBe(true)
	end)

	it("keeps the open sea along the whole south edge, a far sea on the horizon", function()
		for x = -HALF + 24, HALF - 24, 32 do
			expect({ x, T.isWater(x, HALF - 8) }).toEqual({ x, true })
			expect({ x, T.isWater(x, HALF - 120) }).toEqual({ x, true })
		end
		local sea = assert(T.water(0, HALF - 40), "sea level")
		expect(math.abs(sea - SEA) < 0.01).toBe(true)
		local horizon = assert(Horizons.get("coast"), "coast horizon")
		expect(horizon.groundY + 4 <= SEA).toBe(true)
		expect(horizon.ground[1] > HALF).toBe(true)
	end)

	it("falls from the uplands to the beach: hills in the north, the sea in the south", function()
		local north, south = 0, 0
		for x = -500, 500, 50 do
			north += T.height(x, -500)
			south += T.height(x, 380)
		end
		expect(north / 21 > south / 21 + 8).toBe(true)
		-- the dunes, the headland's cliffs, the cape stand over the water
		-- (R11: the terrain's table 42 studs north of the lighthouse model's origin; the model's own cape and cliffs
		-- stand on over the sea, Data/WorldModels cape_lighthouse)
		expect(T.height(SITES.lighthouse.x, SITES.lighthouse.z - 42) > SEA + 8).toBe(true)
	end)
end)

describe("Wybrzeże Mgieł: Nadmorski Trakt and the river", function()
	it("joins pass 8 as a walked way from Mill Vale's road down to the port, with no level limit", function()
		local way = assert(wayById("nadmorski_trakt"), "nadmorski_trakt")
		expect(way.from).toBe("meadows")
		expect(way.to).toBe("coast")
		expect(way.minLevel == nil or way.minLevel <= 1).toBe(true)
		local first, last = way.pts[1], way.pts[#way.pts]
		expect((assert(Lands.at(first[1], first[2], true), "starts on a land")).id).toBe("millvale")
		expect(WorldRegions.mapAt(last[1], last[2], "meadows")).toBe("coast")
		local ok = false
		for _, w in WorldLayout.PROTO_WAYS do
			ok = ok or (w.id == "nadmorski_trakt" and w.from == "meadows" and w.to == "coast")
		end
		expect(ok).toBe(true)
		-- the walked floor: gentle and dry from Mill Vale's road over the seam to the coast's road
		local samples = along(way.pts, 8)
		local problem = slopeProblem(samples, ground, "nadmorski_trakt")
		if problem then
			error(problem)
		end
		for _, p in samples do
			expect({ math.floor(p[1]), math.floor(p[2]), wet(p[1], p[2]) }).toEqual({
				math.floor(p[1]),
				math.floor(p[2]),
				false,
			})
		end
		-- the coast's own road on from the way's end to the port's town
		local road = DATA.roads[1].points
		local roadPts: { { number } } = {}
		for i = 1, #road - 1, 2 do
			table.insert(roadPts, { road[i] + O.x, road[i + 1] + O.z })
		end
		local rs = along(roadPts, 8)
		problem = slopeProblem(rs, ground, "the coast's road 1")
		if problem then
			error(problem)
		end
		local d = math.sqrt((roadPts[1][1] - last[1]) ^ 2 + (roadPts[1][2] - last[2]) ^ 2)
		local near = math.huge
		for _, p in rs do
			near = math.min(near, math.sqrt((p[1] - last[1]) ^ 2 + (p[2] - last[2]) ^ 2))
		end
		expect(near < way.half + 4 or d < 40).toBe(true)
	end)

	it(
		"carries the Meadows' river from Mill Vale's outflow to the sea, under a bridge where the cove road crosses",
		function()
			local river
			for _, s in DATA.streams do
				if s.id == "river" then
					river = s
				end
			end
			assert(river, "river")
			expect(river.into).toBe("lake")
			-- water at the seam on both sides: Mill Vale's outflow and the coast's gorge
			local wx, wz = river.points[1] + O.x, O.z - HALF
			local millWater = false
			for dx = -16, 16, 2 do
				millWater = millWater or MILL_T.isWater(wx + dx - MILL.x, wz - 6 - MILL.z)
			end
			expect(millWater).toBe(true)
			local coastWater = false
			for dx = -16, 16, 2 do
				coastWater = coastWater or T.isWater(river.points[1] + dx, -HALF + 24)
			end
			expect(coastWater).toBe(true)
			-- its mouth in the sea
			local n = #river.points
			local mx, mz = river.points[n - 1], river.points[n]
			expect(math.abs((T.water(mx, mz) or math.huge) - SEA) < 0.6).toBe(true)
			-- the stone bridge of the cove road
			local bridge = SITES.bridge
			local found = false
			for _, b in CoastGen.all() do
				if b.tag == "bridge" and math.abs(b.at.x - bridge.x) < 20 and math.abs(b.at.z - bridge.z) < 20 then
					found = true
				end
			end
			expect(found).toBe(true)
		end
	)
end)

describe("Wybrzeże Mgieł: Port Mgieł", function()
	it("stands the port's two model files on the shore at the sea's level, the placeholder in their place", function()
		local ids = {}
		for _, p in WorldModelsData.placements do
			-- (R11: the lighthouse's model is a landmark of its own on the cape, Data/WorldModels cape_lighthouse)
			if p.map == "coast" and p.role == "landmark" and p.id ~= "cape_lighthouse" then
				ids[p.id] = p
				expect(p.ground.y).toBe(SEA)
				expect(table.find(p.sites or {}, "port") ~= nil).toBe(true)
				local at = assert(p.at, "at")
				expect(at.x == SITES.port.x and at.z == SITES.port.z).toBe(true)
				expect(WorldModelsData.geo[p.model] ~= nil).toBe(true)
			end
		end
		expect(ids.port_mists ~= nil and ids.port_mists_town ~= nil).toBe(true)
		-- the piers over the sea, the town on the land behind the quay (40 studs north of the origin)
		expect(T.isWater(SITES.port.x, SITES.port.z + 20)).toBe(true)
		expect(T.isWater(SITES.port.x, SITES.port.z - 60)).toBe(false)
		expect(math.abs(T.height(SITES.port.x, SITES.port.z - 60) - (SEA + 3)) < 1.5).toBe(true)
		-- the placeholder's builds the files stand for, and the lighthouse on its cape
		local names: { [string]: boolean } = {}
		for _, b in CoastGen.all() do
			names[b.name] = true
		end
		for _, p in ids do
			for _, name in p.replacesBuilds or {} do
				expect({ name, names[name] == true }).toEqual({ name, true })
			end
		end
		expect(names.Lighthouse).toBe(true)
		-- the fishing places on the piers' decks over the water (R11: + the two on the lighthouse's jetty head, its
		-- deck lower over the sea)
		local deck = WorldModels.fishingSpots("coast", true)
		expect(#deck).toBe(4 + 2)
		for _, s in deck do
			if s.id == "cape_lighthouse" then
				expect(T.isWater(s.x, s.z)).toBe(true)
				expect(math.abs(s.y - (SEA + 2.25)) < 0.01).toBe(true)
				continue
			end
			expect(T.isWater(s.x, s.z)).toBe(true)
			expect(s.y).toBe(SEA + 3)
		end
	end)

	it("opens the port's outpost with its wagon quest (Krucze Pole, 8-15 kills), a respawn by the port", function()
		local outpost = assert(Outposts.byId.coast_port, "coast_port")
		expect(outpost.map).toBe("coast")
		expect(outpost.quest).toBe("wagon_coast")
		local quest = assert(Quests.Wagon.byId.wagon_coast, "wagon_coast")
		local kills = 0
		for _, o in quest.objectives do
			kills += o.n
		end
		expect(kills >= 8 and kills <= 15).toBe(true)
		local near = false
		for _, r in Shapes.byMap.coast.respawns do
			near = near or math.sqrt((r.x - SITES.port.x) ^ 2 + (r.z - SITES.port.z) ^ 2) < 200
		end
		expect(near).toBe(true)
	end)

	it("puts the captain (voyages, all 'Wkrótce') and the Master Angler on the quay", function()
		local captain = assert(Npcs.get("captain_maren"), "captain")
		expect(captain.map).toBe("coast")
		expect(table.find(captain.services, "voyage" :: any) ~= nil).toBe(true)
		local angler = assert(Npcs.get("angler_master"), "angler")
		expect(angler.map).toBe("coast")
		expect(table.find(angler.services, "angler" :: any) ~= nil).toBe(true)
		for _, npc in { captain, angler } do
			expect(T.isWater(npc.position.x, npc.position.z)).toBe(false)
		end
		expect(#Voyages.list >= 1).toBe(true)
		for _, v in Voyages.list do
			expect(v.open).toBe(false)
			expect((pl :: any)[v.nameKey] ~= nil and (en :: any)[v.nameKey] ~= nil).toBe(true)
		end
		expect((pl :: any)[Voyages.SOON_KEY]).toBe("Wkrótce")
		expect((pl :: any)["map.coast.name"]).toBe("Wybrzeże Mgieł")
	end)
end)

describe("Port Mgieł: the merchants", function()
	local FOLK = { "captain_maren", "angler_master", "trader_idris", "shipwright_gniewko", "fishmonger_dorota" }

	-- Whether a map-relative point keeps `gap` studs off every solid piece of the port's two files that stands over the
	-- decks (their tops are at 3 over the sea).
	local function free(x: number, z: number, gap: number): boolean
		for _, entry in WorldModels.active(true) do
			if entry.placement.id ~= "port_mists" and entry.placement.id ~= "port_mists_town" then
				continue
			end
			for _, piece in WorldModels.footprint(entry.geo, entry.place) do
				if piece.z[2] <= 3 then
					continue
				end
				-- the distance to a convex piece: samples of a ring round the point
				local pts = piece.pts
				local function inside(px: number, pz: number): boolean
					local sign = 0
					for i = 1, #pts do
						local a, b = pts[i], pts[i % #pts + 1]
						local cross = (b[1] - a[1]) * (pz - a[2]) - (b[2] - a[2]) * (px - a[1])
						if cross ~= 0 then
							local s = math.sign(cross)
							if sign ~= 0 and s ~= sign then
								return false
							end
							sign = s
						end
					end
					return true
				end
				for k = 0, 16 do
					local r = if k == 0 then 0 else gap
					if inside(x + O.x + r * math.cos(k * math.pi / 8), z + O.z + r * math.sin(k * math.pi / 8)) then
						return false
					end
				end
			end
		end
		return true
	end

	it("stands everyone on the town's level ground, off the model, with free ground where the player talks", function()
		for _, id in FOLK do
			local npc = assert(Npcs.get(id), id)
			expect({ id, npc.map }).toEqual({ id, "coast" })
			local x, z = npc.position.x, npc.position.z
			-- the spot, and the way up to it: 3 and 6 studs ahead of the figure (front = (-sin, -cos))
			local yaw = math.rad(npc.facing)
			-- (the angler's stop at 3: the market's first stall begins beside his path)
			for _, ahead in if id == "angler_master" then { 0, 3 } else { 0, 3, 6 } do
				local px, pz = x - math.sin(yaw) * ahead, z - math.cos(yaw) * ahead
				expect({ id, ahead, free(px, pz, if ahead == 0 then 2 else 1) }).toEqual({ id, ahead, true })
				expect({ id, ahead, T.isWater(px, pz) }).toEqual({ id, ahead, false })
				-- on the ground the town's file levels to the street's 3 over the sea (its pads' flat middles)
				local level = false
				for _, entry in WorldModels.active(true) do
					if entry.placement.id == "port_mists_town" then
						for _, pad in entry.placement.pads do
							local bx, by = WorldModels.toLocal(entry.place, px + O.x, pz + O.z)
							local d = math.sqrt((pad.x - bx) ^ 2 + (pad.y - by) ^ 2)
							level = level or (d <= pad.rIn and pad.h == 3)
						end
					end
				end
				expect({ id, ahead, level }).toEqual({ id, ahead, true })
			end
			for _, other in FOLK do
				local o = assert(Npcs.get(other), other)
				if other ~= id then
					expect(math.sqrt((o.position.x - x) ^ 2 + (o.position.z - z) ^ 2) > 10).toBe(true)
				end
			end
		end
	end)

	it("sells only what another NPC sells, at exactly that price, nothing to resell", function()
		for _, shopId in { "overseas", "fishmonger" } do
			local shop = assert(Shops.get(shopId), shopId)
			for _, entry in shop.entries do
				for _, level in { 1, 20, 100 } do
					local price = ItemValue.buyPrice(entry, shop, level)
					expect({ entry.item, price > ItemValue.entryValue(entry) }).toEqual({ entry.item, true })
					local elsewhere = 0
					for otherId, other in Shops.byId do
						if otherId ~= "overseas" and otherId ~= "fishmonger" then
							for _, e in other.entries do
								if e.item == entry.item then
									elsewhere += 1
									expect({ otherId, e.item, ItemValue.buyPrice(e, other, level) }).toEqual({
										otherId,
										e.item,
										price,
									})
								end
							end
						end
					end
					local stone = PortalShop.get(entry.item)
					if stone then
						elsewhere += 1
						expect({ entry.item, price }).toEqual({ entry.item, stone.gold })
					end
					expect({ entry.item, elsewhere > 0 }).toEqual({ entry.item, true })
				end
			end
		end
	end)

	it("changes the overseas trader's stock every week, the same for everyone in one week", function()
		local shop = assert(Shops.get("overseas"), "overseas")
		local count = assert(shop.weekly, "weekly").count
		local seen: { [string]: boolean } = {}
		local before: { [string]: boolean } = {}
		for week = 2900, 3000 do
			local stock = ShopStock.forWeek(shop, week)
			expect(#stock).toBe(count)
			expect(ShopStock.forWeek(shop, week)).toEqual(stock)
			local now: { [string]: boolean } = {}
			local new = 0
			for _, entry in stock do
				expect(table.find(shop.entries, entry) ~= nil).toBe(true)
				expect(now[entry.item]).toBeNil()
				now[entry.item] = true
				seen[entry.item] = true
				if not before[entry.item] then
					new += 1
				end
			end
			expect({ week, new >= 1 }).toEqual({ week, true })
			before = now
		end
		for _, entry in shop.entries do
			expect({ entry.item, seen[entry.item] }).toEqual({ entry.item, true })
		end
		-- Monday 2026-12-21 00:00 UTC: the change is at midnight, not before
		local monday = 1797811200
		expect(ShopStock.at(shop, monday)).toEqual(ShopStock.at(shop, monday + 6 * 86400))
		expect(ShopStock.at(shop, monday - 1)).toEqual(ShopStock.at(shop, monday - 86400))
		-- every other shop sells all it has
		local healer = assert(Shops.get("healer"), "healer")
		expect(ShopStock.at(healer, monday)).toEqual(healer.entries)
	end)

	it("has music of its own over the Meadows' and the sound of the sea at the port and in the cove", function()
		expect(MusicPick.mapPick("coast").track ~= MusicPick.mapPick("meadows").track).toBe(true)
		local heard = 0
		for _, p in Ambience.points.coast do
			if p.sound.id ~= "" and math.abs(p.x - SITES.port.x) < 50 and math.abs(p.z - SITES.port.z) < 50 then
				heard += 1
			end
		end
		expect(heard >= 1).toBe(true)
		local cove = assert(Ambience.moodOf("coast", "coast_crabcove"), "cove mood")
		for _, list in { cove.sounds.day, cove.sounds.night } do
			expect(list[1].id ~= "").toBe(true)
		end
	end)
end)

describe("Wybrzeże Mgieł: the hunting grounds", function()
	it("keeps Zatoka Krabów (10-16) and Wrak Przemytników (14-20) with existing kinds and their sites", function()
		local byId = {}
		for _, a in DATA.areas do
			byId[a.id] = a
			for _, kind in a.kinds do
				expect(Monsters.get(kind) ~= nil).toBe(true)
			end
		end
		local cove, wreck = assert(byId.coast_crabcove, "cove"), assert(byId.coast_wreck, "wreck")
		expect(cove.lv).toEqual({ 10, 16 })
		expect(wreck.lv).toEqual({ 14, 20 })
		-- the R10 models will stand on these sites (the names stay)
		expect(SITES.crabCove ~= nil and SITES.smugglerWreck ~= nil).toBe(true)
		expect((cove.landmark :: any).x).toBe(SITES.crabCove.x)
		expect((wreck.landmark :: any).x).toBe(SITES.smugglerWreck.x)
		local names: { [string]: boolean } = {}
		for _, b in CoastGen.all() do
			names[b.name] = true
		end
		expect(names.crabCove and names.smugglerWreck).toBe(true)
	end)

	it("stands every group on dry, walkable ground inside its area", function()
		local spawners = AreaSpawns.region(DATA, MAP.size)
		local count: { [string]: number } = {}
		for _, s in spawners do
			local x, z = s.position.x, s.position.z
			expect({ s.id, T.isWater(x, z) }).toEqual({ s.id, false })
			expect({ s.id, T.walkable(x, z, 4) }).toEqual({ s.id, true })
			local area = assert(s.areaId, s.id)
			count[area] = (count[area] or 0) + 1
		end
		for _, a in DATA.areas do
			expect(count[a.id]).toBe(a.groups)
		end
	end)

	it("stays light for phones: the generator's parts under the map's budget", function()
		local c = CoastGen.counts()
		expect(c.shell <= MAP.maxParts).toBe(true)
		expect(c.lights <= 12).toBe(true)
		expect(#CoastGen.nodes() >= 4).toBe(true)
	end)
end)
