--!strict
-- Open world S2: the outposts' wagons (Data/Outposts, Logic/Wagon, Data/Quests/Wagon). Fares by world distance in the
-- prototype's layout, the unlock rules, the spots on their maps' land, the wagon quests and the prototype switch.

local Areas = require("../src/shared/Data/Areas")
local Exp = require("../src/shared/Logic/Exp")
local LandGen = require("../src/shared/Logic/LandGen")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Maps = require("../src/shared/Data/Maps")
local Npcs = require("../src/shared/Data/Npcs")
local Outposts = require("../src/shared/Data/Outposts")
local QuestBudget = require("../src/shared/Logic/QuestBudget")
local QuestBudgetData = require("../src/shared/Data/QuestBudget")
local Quests = require("../src/shared/Data/Quests")
local Spawns = require("../src/shared/Data/Spawns")
local T = require("./Test")
local Wagon = require("../src/shared/Logic/Wagon")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local function hasKey(key: string): boolean
	return (pl :: any)[key] ~= nil and (en :: any)[key] ~= nil
end

-- character.quests with these side quests handed in
local function done(ids: { string }): any
	local out: { [string]: boolean } = {}
	for _, id in ids do
		out[id] = true
	end
	return { side = { active = {}, done = out } }
end

local ALL_QUESTS = {
	"wagon_meadows",
	"wagon_haven",
	"wagon_mill",
	"wagon_duskwood",
	"wagon_ashen",
	"wagon_frostpeak",
	"wagon_coast",
	"wagon_canyon",
	"wagon_lumber",
	"wagon_ember",
	"wagon_hunters",
}

T.describe("Outposts: fares (open world S2)", function()
	T.it("costs 10 gold near and 60 far, rising with the distance", function()
		local p = Outposts.PRICE
		T.expect({ p.min, p.max }).toEqual({ 10, 60 })
		T.expect(Wagon.priceFor(0)).toBe(10)
		T.expect(Wagon.priceFor(p.near)).toBe(10)
		T.expect(Wagon.priceFor(p.far)).toBe(60)
		T.expect(Wagon.priceFor(100000)).toBe(60)
		local last = 0
		for d = 0, 6000, 50 do
			local price = Wagon.priceFor(d)
			T.expect(price >= last).toBe(true)
			last = price
		end
	end)

	T.it("prices every pair of the S2 layout within 10-60, the same both ways, the far pairs dearer", function()
		for _, a in Outposts.list do
			for _, b in Outposts.list do
				if a.id ~= b.id then
					local price = assert(Wagon.price(a.id, b.id, true))
					T.expect({ a.id, b.id, price >= 10 and price <= 60 }).toEqual({ a.id, b.id, true })
					T.expect(Wagon.price(b.id, a.id, true)).toBe(price)
				end
			end
		end
		local near = assert(Wagon.price("city_stable", "meadows_post", true))
		local far = assert(Wagon.price("meadows_post", "frostpeak_camp", true))
		T.expect(near <= 15).toBe(true)
		T.expect(far >= 50).toBe(true)
		-- the one world's layout: the Meadows lie next to the city (4000 studs away before 2026-12-17)
		T.expect(assert(Wagon.distance("city_stable", "meadows_post")) < 800).toBe(true)
	end)

	T.it("fades for 3 seconds", function()
		T.expect(Outposts.FADE_SECONDS).toBe(3)
	end)
end)

T.describe("Outposts: unlock rules (open world S2)", function()
	T.it("opens the city stable from the start and every other outpost only with its wagon quest handed in", function()
		local none = done({})
		for _, outpost in Outposts.list do
			T.expect({ outpost.id, Wagon.unlocked(outpost, none) }).toEqual({ outpost.id, outpost.quest == nil })
			T.expect({ outpost.id, Wagon.unlocked(outpost, done(ALL_QUESTS)) }).toEqual({ outpost.id, true })
		end
		T.expect(Outposts.byId.city_stable.quest).toBeNil()
		-- an accepted, unfinished quest opens nothing, and neither does standing there (no state but the quest)
		local active = { side = { active = { wagon_meadows = { progress = { 8 }, used = {} } }, done = {} } }
		T.expect(Wagon.unlocked(Outposts.byId.meadows_post, active)).toBe(false)
		T.expect(Wagon.unlocked(Outposts.byId.meadows_post, nil)).toBe(false)
	end)

	T.it("checks both ends, the place and the gold", function()
		local meadows = done({ "wagon_meadows" })
		local fare = assert(Wagon.price("city_stable", "meadows_post"))
		T.expect({ Wagon.check("city_stable", "meadows_post", meadows, fare) }).toEqual({ true, nil, fare })
		T.expect({ Wagon.check("city_stable", "meadows_post", meadows, fare - 1) }).toEqual({
			false,
			"shop.error.gold",
			fare,
		})
		T.expect((select(2, Wagon.check("city_stable", "meadows_post", done({}), 999)))).toBe("wagon.error.locked")
		T.expect((select(2, Wagon.check("duskwood_settlement", "city_stable", meadows, 999))))
			.toBe("wagon.error.closedHere")
		T.expect((select(2, Wagon.check("city_stable", "city_stable", meadows, 999)))).toBe("wagon.error.same")
		T.expect((select(2, Wagon.check("city_stable", "nowhere", meadows, 999)))).toBe("wagon.error.unknown")
		-- the list for the window: every other outpost, the open one takeable, the closed ones not
		local offers = Wagon.offers("city_stable", meadows, 999)
		T.expect(#offers).toBe(#Outposts.list - 1)
		for _, offer in offers do
			T.expect({ offer.id, offer.ok, offer.open }).toEqual({
				offer.id,
				offer.id == "meadows_post",
				offer.id == "meadows_post",
			})
			T.expect(hasKey(offer.err or "wagon.ride")).toBe(true)
		end
	end)
end)

T.describe("Outposts: places (open world S2)", function()
	T.it("stands an outpost on every map of the open world, on its map's land, clear of monsters and water", function()
		local maps: { [string]: boolean } = {}
		for _, outpost in Outposts.list do
			-- (a map may have several: the Meadows' merchant post and Fisher's Haven, 2026-12-22); never two at one place
			for _, other in Outposts.list do
				if other ~= outpost and other.map == outpost.map then
					local d = math.sqrt((other.spot.x - outpost.spot.x) ^ 2 + (other.spot.z - outpost.spot.z) ^ 2)
					T.expect({ outpost.id, other.id, d > 200 }).toEqual({ outpost.id, other.id, true })
				end
			end
			maps[outpost.map] = true
			T.expect(hasKey(outpost.nameKey)).toBe(true)
			local map = assert(Maps.get(outpost.map))
			local points: { { x: number, z: number } } = { outpost.spot, outpost.land }
			local wagon = outpost.wagon
			if wagon then
				table.insert(points, wagon)
				local dx, dz = wagon.x - outpost.spot.x, wagon.z - outpost.spot.z
				-- the wagon stands by its wagoner, off his figure
				local d = math.sqrt(dx * dx + dz * dz)
				T.expect({ outpost.id, d > 8 and d < Outposts.WAGON_RANGE * 2 }).toEqual({ outpost.id, true })
			end
			local areas = Areas.byMap[outpost.map]
			-- 2026-12-22: an outpost in a land of the map (the Mill Village) stands on the land's own ground
			local ax, az = map.offset.x + outpost.spot.x, map.offset.z + outpost.spot.z
			local land = Lands.at(ax, az)
			for _, p in points do
				if land then
					T.expect({ outpost.id, land.map }).toEqual({ outpost.id, outpost.map })
					local L = assert(LandTerrain.get(land.id), land.id)
					local lx, lz = map.offset.x + p.x - land.x, map.offset.z + p.z - land.z
					T.expect({ outpost.id, math.abs(lx) < land.hx - 150 and math.abs(lz) < land.hz - 150 }).toEqual({
						outpost.id,
						true,
					})
					-- off its roads, far from its streams and lakes, no hunting ground on it
					T.expect({ outpost.id, L.T.roadDistance(lx, lz) > 2 }).toEqual({ outpost.id, true })
					T.expect({ outpost.id, L.T.streamDistance(lx, lz) > 40 }).toEqual({ outpost.id, true })
					T.expect({ outpost.id, L.T.lakeDistance(lx, lz) > 40 }).toEqual({ outpost.id, true })
					for _, area in LandTerrain.data(land.id).areas.areas do
						local r = area.rect
						local on = lx > r[1] - 40 and lx < r[3] + 40 and lz > r[2] - 40 and lz < r[4] + 40
						-- (2026-12-25: or as deep in a circle its groups keep off: the hamlet within the canyon's ground)
						local kept = false
						for _, c in LandTerrain.data(land.id).areas.avoid do
							kept = kept or math.sqrt((lx - c.x) ^ 2 + (lz - c.z) ^ 2) <= c.r - 40
						end
						T.expect({ outpost.id, area.id, on and not kept }).toEqual({ outpost.id, area.id, false })
					end
				else
					-- inside the map's square, well off its rim
					local half = math.min(map.size.x, map.size.z) / 2 - 150
					T.expect({ outpost.id, math.abs(p.x) < half and math.abs(p.z) < half }).toEqual({
						outpost.id,
						true,
					})
				end
				if areas and not land then
					-- inside an avoid circle (no monster group, no gathering node moves) and out of every lake
					local clear = false
					for _, c in areas.avoid do
						if (p.x - c.x) ^ 2 + (p.z - c.z) ^ 2 <= c.r * c.r then
							clear = true
						end
					end
					T.expect({ outpost.id, p.x, p.z, clear }).toEqual({ outpost.id, p.x, p.z, true })
					for _, lake in areas.lakes do
						local d = math.sqrt((p.x - lake.x) ^ 2 + (p.z - lake.z) ^ 2)
						T.expect({ outpost.id, d > lake.r + 10 }).toEqual({ outpost.id, true })
					end
				end
				-- on dry, walkable ground of the map's height function, nearly flat round the point
				if MapTerrain.has(outpost.map) and outpost.map ~= "city" then
					T.expect({ outpost.id, p.x, p.z, MapTerrain.water(outpost.map, p.x, p.z) }).toEqual({
						outpost.id,
						p.x,
						p.z,
						nil,
					})
					T.expect({ outpost.id, p.x, p.z, MapTerrain.walkable(outpost.map, p.x, p.z, 6) }).toEqual({
						outpost.id,
						p.x,
						p.z,
						true,
					})
					local lo, hi = math.huge, -math.huge
					for i = 0, 7 do
						local a = i * math.pi / 4
						local h = assert(MapTerrain.height(outpost.map, p.x + math.cos(a) * 6, p.z + math.sin(a) * 6))
						lo, hi = math.min(lo, h), math.max(hi, h)
					end
					T.expect({ outpost.id, p.x, p.z, hi - lo < 4 }).toEqual({ outpost.id, p.x, p.z, true })
				end
			end
		end
		for _, mapId in WorldLayout.PROTO_OPEN do
			T.expect({ mapId, maps[mapId] }).toEqual({ mapId, true })
		end
	end)

	T.it("finds the nearest open outpost of a map with several (the guide's wagon offer)", function()
		local post, haven = Outposts.byId.meadows_post, assert(Outposts.byId.fisher_haven, "fisher_haven")
		local both = done({ "wagon_meadows", "wagon_haven" })
		T.expect(Wagon.nearestOn("meadows", both, post.spot.x + 50, post.spot.z)).toBe(post)
		T.expect(Wagon.nearestOn("meadows", both, haven.spot.x + 50, haven.spot.z)).toBe(haven)
		-- only the open ones count
		T.expect(Wagon.nearestOn("meadows", done({ "wagon_meadows" }), haven.spot.x, haven.spot.z)).toBe(post)
		T.expect(Wagon.nearestOn("meadows", done({}), haven.spot.x, haven.spot.z)).toBeNil()
		T.expect(Wagon.nearestOn("duskwood", both, 0, 0)).toBeNil()
		-- the Mill Village's wagon stands behind the city: only for a place in Mill Vale, where no other one counts
		local mill = assert(Outposts.byId.mill_village, "mill_village")
		local all = done(ALL_QUESTS)
		T.expect(Wagon.nearestOn("meadows", all, mill.spot.x + 300, mill.spot.z)).toBe(mill)
		T.expect(Wagon.nearestOn("meadows", both, mill.spot.x, mill.spot.z)).toBeNil()
		T.expect(Wagon.nearestOn("meadows", done({ "wagon_mill" }), post.spot.x, post.spot.z)).toBeNil()
	end)

	T.it("keeps a level, clear spot for the Mill Village's wagon beside its road, off the houses and trees", function()
		local mill = assert(Outposts.byId.mill_village, "mill_village")
		local wagon = assert(mill.wagon, "wagon")
		local map = assert(Maps.get("meadows"), "meadows")
		local land = assert(Lands.get("millvale"), "millvale")
		local L = assert(LandTerrain.get("millvale"), "millvale")
		local gen = assert(LandGen.get("millvale"), "millvale")
		local lx, lz = map.offset.x + wagon.x - land.x, map.offset.z + wagon.z - land.z
		local village = LandTerrain.data("millvale").sites.village
		T.expect(math.sqrt((lx - village.x) ^ 2 + (lz - village.z) ^ 2)).toBeBetween(60, 120)
		T.expect(L.T.roadDistance(lx, lz)).toBeBetween(6, 14)
		local lo, hi = math.huge, -math.huge
		for dx = -8, 8, 2 do
			for dz = -8, 8, 2 do
				local h = L.height(lx + dx, lz + dz)
				lo, hi = math.min(lo, h), math.max(hi, h)
			end
		end
		T.expect(hi - lo < 1.2).toBe(true)
		for _, b in gen.builds do
			if b.tag == "home" or b.tag == "village" or b.tag == "craft" or b.tag == "bridge" or b.tag == "field" then
				local d = math.sqrt((b.at.x - lx) ^ 2 + (b.at.z - lz) ^ 2)
				T.expect({ b.name, d > 26 }).toEqual({ b.name, true })
			end
		end
		for _, tree in gen.trees do
			T.expect(math.sqrt((tree.x - lx) ^ 2 + (tree.z - lz) ^ 2) > 16).toBe(true)
		end
	end)

	T.it("keeps the settlements' stops of 2026-12-25 level, clear, by their road, their people beside them", function()
		local STOPS = {
			{
				id = "canyon_hamlet",
				land = "banditlands",
				site = "wagonStop",
				folk = { "settler_tomira", "wheelwright_bolko" },
			},
			{
				id = "lumber_hamlet",
				land = "oldwood",
				site = "woodWagon",
				folk = { "forewoman_gniewka", "sawyer_mscislaw" },
			},
			{
				id = "ember_caravanserai",
				land = "emberlands",
				site = "emberWagon",
				folk = { "caravaneer_zahra", "waterseller_harun" },
			},
			{
				id = "hunters_camp",
				land = "rimewilds",
				site = "peakWagon",
				folk = { "huntsman_hakon", "furrier_solveig" },
			},
		}
		-- studs from (x, z) at chest height to the nearest solid piece of a Build
		local function solid(gen: any, x: number, y: number, z: number): number
			local best = math.huge
			for _, b in gen.builds do
				local r = math.rad(b.at.rot)
				local c, s = math.cos(r), math.sin(r)
				local dx, dz = x - b.at.x, z - b.at.z
				local lx, lz = c * dx - s * dz, s * dx + c * dz
				for _, p in b.bp.pieces do
					if p.col ~= false then
						local ex, ey, ez = lx - p.p[1], y - b.at.y - p.p[2], lz - p.p[3]
						local sum = 0
						for i = 1, 3 do
							local q = p.r[i] * ex + p.r[i + 3] * ey + p.r[i + 6] * ez
							sum += math.max(0, math.abs(q) - p.size[i] / 2) ^ 2
						end
						best = math.min(best, math.sqrt(sum))
					end
				end
			end
			return best
		end
		for _, stop in STOPS do
			local outpost = assert(Outposts.byId[stop.id], stop.id)
			local wagon = assert(outpost.wagon, stop.id)
			local map = assert(Maps.get(outpost.map), outpost.map)
			local land = assert(Lands.get(stop.land), stop.land)
			local L = assert(LandTerrain.get(stop.land), stop.land)
			local gen = assert(LandGen.get(stop.land), stop.land)
			local dx, dz = map.offset.x - land.x, map.offset.z - land.z
			-- on the ground the land keeps for it
			local site = assert(LandTerrain.data(stop.land).sites[stop.site], stop.site)
			local wx, wz = wagon.x + dx, wagon.z + dz
			T.expect({ stop.id, math.sqrt((wx - site.x) ^ 2 + (wz - site.z) ^ 2) < 20 }).toEqual({ stop.id, true })
			local lo, hi = math.huge, -math.huge
			for ox = -8, 8, 2 do
				for oz = -8, 8, 2 do
					local h = L.height(wx + ox, wz + oz)
					lo, hi = math.min(lo, h), math.max(hi, h)
				end
			end
			T.expect({ stop.id, hi - lo < 1.2 }).toEqual({ stop.id, true })
			T.expect({ stop.id, L.T.roadDistance(wx, wz) < 40 }).toEqual({ stop.id, true })
			-- the wagoner faces the road: 6 studs before the figure it is nearer
			local yaw = math.rad(outpost.spot.facing)
			local nx, nz = outpost.spot.x + dx, outpost.spot.z + dz
			T.expect({
				stop.id,
				L.T.roadDistance(nx - math.sin(yaw) * 6, nz - math.cos(yaw) * 6) < L.T.roadDistance(nx, nz) - 4,
			}).toEqual({ stop.id, true })
			local points = {
				{ wx, wz, 14 },
				{ nx, nz, 6 },
				{ outpost.land.x + dx, outpost.land.z + dz, 6 },
			}
			-- the settlement's people: on their map, dry, off the road and every solid piece, lines in both languages
			for _, id in stop.folk do
				local def = assert(Npcs.get(id), id)
				T.expect({ id, def.map }).toEqual({ id, outpost.map })
				T.expect({ id, L.isWater(def.position.x + dx, def.position.z + dz) }).toEqual({ id, false })
				T.expect({ id, L.T.roadDistance(def.position.x + dx, def.position.z + dz) > 2 }).toEqual({ id, true })
				table.insert(points, { def.position.x + dx, def.position.z + dz, 3 })
				for _, key in { "name", "role", "greeting", "line1", "line2", "line3", "where" } do
					T.expect({ id, key, hasKey(`npc.{id}.{key}`) }).toEqual({ id, key, true })
				end
			end
			for _, p in points do
				local d = solid(gen, p[1], L.height(p[1], p[2]) + 2.5, p[2])
				T.expect({ stop.id, p[1], p[2], d > p[3] }).toEqual({ stop.id, p[1], p[2], true })
				for _, tree in gen.trees do
					T.expect(math.sqrt((tree.x - p[1]) ^ 2 + (tree.z - p[2]) ^ 2) > p[3]).toBe(true)
				end
				-- no monster within 60 studs
				for _, s in Spawns.byMap[outpost.map] do
					local far = (s.position.x + dx - p[1]) ^ 2 + (s.position.z + dz - p[2]) ^ 2 > 60 * 60
					T.expect({ stop.id, s.id, far }).toEqual({ stop.id, s.id, true })
				end
			end
		end
	end)

	T.it("has a wagoner at every outpost who offers the wagon", function()
		for _, outpost in Outposts.list do
			local def = assert(Npcs.get(outpost.npc), outpost.npc)
			T.expect({ outpost.id, def.map }).toEqual({ outpost.id, outpost.map })
			if outpost.id ~= "city_stable" then
				T.expect({ outpost.id, table.find(def.services, "wagon") ~= nil }).toEqual({ outpost.id, true })
				T.expect({ def.position.x, def.position.z }).toEqual({ outpost.spot.x, outpost.spot.z })
			end
			T.expect(Wagon.atNpc(outpost.npc)).toBe(outpost)
		end
		for _, def in Npcs.OUTPOST_NPCS do
			for _, key in { "name", "role", "greeting", "line1", "line2", "line3", "where" } do
				T.expect({ def.id, key, hasKey(`npc.{def.id}.{key}`) }).toEqual({ def.id, key, true })
			end
		end
	end)
end)

T.describe("Outposts: wagon quests (open world S2)", function()
	T.it(
		"gives every outpost but the city a quest of its wagoner: 8-15 kills on its road, at the road's level",
		function()
			local count = 0
			for _, outpost in Outposts.list do
				local id = outpost.quest
				if not id then
					continue
				end
				count += 1
				local quest = assert(Quests.Wagon.byId[id], id)
				T.expect({ quest.giver, quest.turnIn }).toEqual({ outpost.npc, outpost.npc })
				local kills = 0
				for _, objective in quest.objectives do
					T.expect(objective.type).toBe("kill")
					local area =
						assert(Areas.areaById(assert(objective.area, "objective.area missing")), objective.area)
					-- the quest's level is the road's: within its hunting grounds' levels (2 over at most)
					T.expect({ id, quest.level >= area.lv[1] and quest.level <= area.lv[2] + 2 }).toEqual({ id, true })
					kills += objective.n
				end
				T.expect({ id, kills >= 8 and kills <= 15 }).toEqual({ id, true })
				-- its share of the level's EXP, or right under the band's cap where that share would pass it
				local share = math.floor(Exp.expToNext(quest.level) * Quests.Wagon.EXP_SHARE)
				local cap = QuestBudget.bandExp(quest.level) * QuestBudgetData.TARGET.side * 0.05
				T.expect({ id, quest.reward.exp }).toEqual({ id, if share < cap then share else math.ceil(cap) - 1 })
				T.expect(quest.reward.gold > 0).toBe(true)
				for _, key in { "title", "p1", "p2", "progress", "done", "goal" } do
					T.expect({ id, key, hasKey(`quest.{id}.{key}`) }).toEqual({ id, key, true })
				end
				T.expect(utf8.len((pl :: any)[`quest.{id}.goal`]) :: number <= 60).toBe(true)
				T.expect(utf8.len((en :: any)[`quest.{id}.goal`]) :: number <= 60).toBe(true)
			end
			T.expect(count).toBe(#Quests.Wagon.list)
			T.expect(hasKey("quest.arc.wagon")).toBe(true)
		end
	)

	T.it("pays a little: the wagon quests stay under 5% of their bands' side budget", function()
		for _, quest in Quests.Wagon.list do
			local budget = QuestBudget.bandExp(quest.level) * QuestBudgetData.TARGET.side
			T.expect({ quest.id, quest.reward.exp < budget * 0.05 }).toEqual({ quest.id, true })
		end
	end)

	T.it("is part of the game (one world, 2026-12-17): wagon quests, wagoners and the wagon button", function()
		for _, id in ALL_QUESTS do
			T.expect(Quests.npcQuest(id) ~= nil).toBe(true)
			local listed = false
			for _, quest in Quests.npcList do
				if quest.id == id then
					listed = true
				end
			end
			T.expect({ id, listed }).toEqual({ id, true })
		end
		for _, def in Npcs.OUTPOST_NPCS do
			T.expect(Npcs.get(def.id) ~= nil).toBe(true)
		end
		local wagon = 0
		for _, def in Npcs.list do
			if table.find(def.services, "wagon") then
				wagon += 1
			end
		end
		T.expect(wagon > 0).toBe(true)
	end)
end)

return nil
