--!strict
-- Owner 2026-12-17 (docs/zespol/swiat/PLAN.md §14 "Straż pól"): the watch over the fields round the city
-- (Data/FieldWatch, Logic/FieldWatch). The sites stand on the farmland's wild edge by the roads that leave it, off the
-- crops and the roads; the patrols walk off the crops, the hedges and the walls on walkable ground; the guards are
-- city-watch figures; the walk is one rule of the server time; the sites sleep with no player near; the guards drive a
-- monster out of the belt only when no player is fighting it; no monster group lives within its leash of the fields.

local Combat = require("../src/shared/Data/Combat")
local Farmland = require("../src/shared/Logic/Farmland")
local FieldWatch = require("../src/shared/Logic/FieldWatch")
local Lands = require("../src/shared/Data/Lands")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Monsters = require("../src/shared/Data/Monsters")
local NpcLook = require("../src/shared/Logic/NpcLook")
local NpcStyles = require("../src/shared/Data/NpcStyles")
local Npcs = require("../src/shared/Data/Npcs")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local StonePlaces = require("../src/shared/Logic/StonePlaces")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGeom = require("../src/shared/Logic/TownGeom")
local WorldRegions = require("../src/shared/Logic/WorldRegions")
local WorldWays = require("../src/shared/Data/WorldWays")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local LandData: { [string]: any } = {
	millvale = require("../src/shared/Data/Lands/millvale"),
	sheepdowns = require("../src/shared/Data/Lands/sheepdowns"),
	foothills = require("../src/shared/Data/Lands/foothills"),
}

local RULES = FieldWatch.RULES

-- Every road near the fields in world studs: { pts, half width }.
local ROADS: { { pts: { { number } }, half: number } } = {}
for _, road in Town.city.outside.roads do
	table.insert(ROADS, { pts = road.pts, half = road.w / 2 })
end
for _, way in WorldWays do
	table.insert(ROADS, { pts = way.pts, half = way.half })
end
for _, land in Lands.list do
	local data = LandData[land.id]
	for _, road in (data and data.areas and data.areas.roads or {}) :: { any } do
		local pts = {}
		for i = 1, #road.points, 2 do
			table.insert(pts, { road.points[i] + land.x, road.points[i + 1] + land.z })
		end
		table.insert(ROADS, { pts = pts, half = road.width / 2 })
	end
end

-- The nearest road to a world point: the distance to its centreline less its half width (< 0 on the road).
local function roadGap(x: number, z: number): number
	local best = math.huge
	for _, road in ROADS do
		best = math.min(best, TownGeom.lineDist(road.pts :: any, x, z) - road.half)
	end
	return best
end

-- The walked ground's height at a world point (the map the point belongs to, a land's own terrain included).
local function groundAt(x: number, z: number): number
	local map = WorldRegions.mapAt(x, z, "city")
	local mx, mz = FieldWatch.toMap(map, x, z)
	return MapTerrain.height(map, mx, mz) or 0
end

-- The hedges, walls and fences of the fields (world segments).
local BOUNDS: { { number } } = {}
for _, b in Farmland.bounds("city") do
	table.insert(BOUNDS, { b.ax, b.az, b.bx, b.bz })
end
for _, land in Lands.list do
	for _, b in Farmland.bounds(land.id) do
		table.insert(BOUNDS, { b.ax + land.x, b.az + land.z, b.bx + land.x, b.bz + land.z })
	end
end
local function boundGap(x: number, z: number): number
	local best = math.huge
	for _, b in BOUNDS do
		best = math.min(best, TownGeom.lineDist({ { b[1], b[2] }, { b[3], b[4] } } :: any, x, z))
	end
	return best
end

-- Samples of a patrol's loop every `step` studs.
local function samples(points: { { number } }, step: number): { { number } }
	local out = {}
	for i = 1, #points do
		local a, b = points[i], points[i % #points + 1]
		local d = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		local n = math.max(1, math.ceil(d / step))
		for k = 0, n - 1 do
			table.insert(out, { a[1] + (b[1] - a[1]) * k / n, a[2] + (b[2] - a[2]) * k / n })
		end
	end
	return out
end

T.describe("Field watch sites (owner 2026-12-17)", function()
	T.it(
		"2-3 sites, each on the farmland's edge, by a road leaving it, its tower off the crops and the road",
		function()
			T.expect(#FieldWatch.SITES >= 2 and #FieldWatch.SITES <= 3).toBe(true)
			local ids: { [string]: boolean } = {}
			for _, site in FieldWatch.SITES do
				T.expect({ site.id, ids[site.id] }).toEqual({ site.id, nil })
				ids[site.id] = true
				local tx, tz = site.tower.x, site.tower.z
				-- the tower's map is the site's map
				T.expect({ site.id, WorldRegions.mapAt(tx, tz, "city") }).toEqual({ site.id, site.map })
				-- on the edge: the fields within reach, never under the tower's foot
				local gap = FieldWatch.beltDistance(tx, tz, 200)
				T.expect({ site.id, "edge", gap >= 12 and gap <= 70 }).toEqual({ site.id, "edge", true })
				-- the wild side: the fields lie on one side only (some point 120 studs out has no crops near it)
				local open = false
				for a = 0, 315, 45 do
					local r = math.rad(a)
					if FieldWatch.beltDistance(tx + math.cos(r) * 120, tz + math.sin(r) * 120, 200) >= 80 then
						open = true
					end
				end
				T.expect({ site.id, "wild side", open }).toEqual({ site.id, "wild side", true })
				-- by a road, off its floor
				local road = roadGap(tx, tz)
				T.expect({ site.id, "road", road >= 8 and road <= 45 }).toEqual({ site.id, "road", true })
				-- the watch point and the stone near the tower
				local w = site.watch
				T.expect({ site.id, math.sqrt((w[1] - tx) ^ 2 + (w[2] - tz) ^ 2) <= 50 }).toEqual({ site.id, true })
				local stone = site.stone
				if stone then
					T.expect({ site.id, math.sqrt((stone.x - tx) ^ 2 + (stone.z - tz) ^ 2) <= 30 })
						.toEqual({ site.id, true })
					T.expect({ site.id, FieldWatch.inBelt(stone.x, stone.z, 2) }).toEqual({ site.id, false })
				end
				T.expect({ site.id, pl[site.nameKey] ~= nil, en[site.nameKey] ~= nil }).toEqual({ site.id, true, true })
				T.expect(site.model).toBe("world_field_tower_01")
			end
		end
	)

	T.it(
		"guards stand off the crops by their tower; patrol loops stay off crops, hedges and walls, walkable",
		function()
			for _, site in FieldWatch.SITES do
				T.expect({ site.id, #site.posts >= 1, #site.patrols >= 1 }).toEqual({ site.id, true, true })
				for i, post in site.posts do
					local tag = `{site.id} post {i}`
					T.expect({ tag, FieldWatch.beltDistance(post.x, post.z, 50) >= 4 }).toEqual({ tag, true })
					local d = math.sqrt((post.x - site.tower.x) ^ 2 + (post.z - site.tower.z) ^ 2)
					T.expect({ tag, d <= 80 }).toEqual({ tag, true })
					T.expect({ tag, WorldRegions.mapAt(post.x, post.z, "city") }).toEqual({ tag, site.map })
				end
				for i, patrol in site.patrols do
					local tag = `{site.id} patrol {i}`
					T.expect({ tag, #patrol.points >= 2 }).toEqual({ tag, true })
					T.expect({ tag, #patrol.pauses, #patrol.looks }).toEqual({ tag, #patrol.points, #patrol.points })
					local resting = 0
					for _, p in patrol.pauses do
						if p > 0 then
							resting += 1
						end
					end
					T.expect({ tag, "pauses at posts", resting >= 1 }).toEqual({ tag, "pauses at posts", true })
					local route = samples(patrol.points, 2)
					local lastH: number? = nil
					for _, p in route do
						local x, z = p[1], p[2]
						local where = `{tag} at {math.floor(x)},{math.floor(z)}`
						T.expect({ where, "crops", FieldWatch.beltDistance(x, z, 50) >= 4 })
							.toEqual({ where, "crops", true })
						T.expect({ where, "hedge", boundGap(x, z) >= 2 }).toEqual({ where, "hedge", true })
						T.expect({ where, "map", WorldRegions.mapAt(x, z, "city") }).toEqual({ where, "map", site.map })
						T.expect({ where, "near", math.sqrt((x - site.tower.x) ^ 2 + (z - site.tower.z) ^ 2) <= 200 })
							.toEqual({
								where,
								"near",
								true,
							})
						-- walkable: no step steeper than 1 in 1 between two samples (a player climbs 45 degrees)
						local h = groundAt(x, z)
						if lastH then
							T.expect({ where, "slope", math.abs(h - lastH) <= 2 }).toEqual({ where, "slope", true })
						end
						lastH = h
					end
				end
			end
		end
	)

	T.it("every guard is a city-watch figure of Data/Npcs on its site's map, no dialog, dressed as a guard", function()
		local seen: { [string]: boolean } = {}
		for _, g in FieldWatch.guards() do
			T.expect({ g.id, seen[g.id] }).toEqual({ g.id, nil })
			seen[g.id] = true
			local def = Npcs.get(g.id)
			T.expect({ g.id, def ~= nil }).toEqual({ g.id, true })
			local site = FieldWatch.site(g.site) :: FieldWatch.Site
			local npc = def :: Npcs.NpcDef
			T.expect({ g.id, npc.map, npc.decoration, #npc.services }).toEqual({ g.id, site.map, true, 0 })
			local mx, mz = FieldWatch.toMap(site.map, g.x, g.z)
			T.expect({ g.id, npc.position.x, npc.position.z }).toEqual({ g.id, mx, mz })
			T.expect({ g.id, (NpcLook.entry(g.id) :: any).role }).toEqual({ g.id, "guard" })
			local style = NpcStyles.of(g.id, {}, nil)
			T.expect({ g.id, style.id, style.pace == nil }).toEqual({ g.id, "guard", g.kind == "patrol" })
			T.expect({ g.id, Monsters.byId and (Monsters.byId :: any)[g.id] }).toEqual({ g.id, nil })
		end
		T.expect(pl[FieldWatch.NAME_KEY] ~= nil and en[FieldWatch.NAME_KEY] ~= nil).toBe(true)
		for n = 1, FieldWatch.SHOUTS do
			local key = FieldWatch.shoutKey(n)
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
		end
		T.expect(FieldWatch.shoutKey(FieldWatch.SHOUTS + 1)).toBe(FieldWatch.shoutKey(1))
	end)

	T.it("a patrol walks its loop at the patrol speed, pauses at its posts and wraps; posts stand still", function()
		for _, g in FieldWatch.guards() do
			local patrol = g.patrol
			if not patrol then
				local x, z, facing, walking = FieldWatch.guardAt(g, 12345.6)
				T.expect({ x, z, facing, walking }).toEqual({ g.x, g.z, g.facing, false })
				continue
			end
			local cycle = FieldWatch.cycle(patrol, RULES.patrolSpeed)
			T.expect({ g.id, cycle > 0 }).toEqual({ g.id, true })
			-- the start of the loop is its first point, mid-pause
			local x0, z0, _, walking0 = FieldWatch.patrolAt(patrol, RULES.patrolSpeed, 0)
			T.expect({ x0, z0, walking0 }).toEqual({ patrol.points[1][1], patrol.points[1][2], patrol.pauses[1] == 0 })
			-- continuous, never faster than the speed, wrapping after a cycle
			local px, pz = FieldWatch.patrolAt(patrol, RULES.patrolSpeed, 0)
			local walked, stood = 0, 0
			for step = 1, math.ceil(cycle * 10) + 20 do
				local t = step / 10
				local x, z, _, walking = FieldWatch.patrolAt(patrol, RULES.patrolSpeed, t)
				local d = math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
				T.expect({ g.id, t, d <= RULES.patrolSpeed * 0.1 + 1e-6 }).toEqual({ g.id, t, true })
				if walking then
					walked += 1
				else
					stood += 1
				end
				px, pz = x, z
			end
			T.expect({ g.id, walked > 0, stood > 0 }).toEqual({ g.id, true, true })
			local ax, az = FieldWatch.patrolAt(patrol, RULES.patrolSpeed, 7.3)
			local bx, bz = FieldWatch.patrolAt(patrol, RULES.patrolSpeed, 7.3 + cycle * 3)
			T.expect(math.abs(ax - bx) + math.abs(az - bz) < 1e-6).toBe(true)
			-- at a resting point it ends the pause facing the way on
			local _, _, facing = FieldWatch.patrolAt(patrol, RULES.patrolSpeed, patrol.pauses[1] - 0.001)
			local on = FieldWatch.heading(patrol.points[1], patrol.points[2])
			T.expect(math.abs((facing - on + 180) % 360 - 180) < 1).toBe(true)
		end
		-- headings: 0 north (-z), 90 west, 180 south, 270 east
		T.expect(FieldWatch.heading({ 0, 0 }, { 0, -5 })).toBe(0)
		T.expect(FieldWatch.heading({ 0, 0 }, { -5, 0 })).toBe(90)
		T.expect(FieldWatch.heading({ 0, 0 }, { 0, 5 })).toBe(180)
		T.expect(FieldWatch.heading({ 0, 0 }, { 5, 0 })).toBe(270)
	end)

	T.it("the Merchant Road tower is a Map Stone place of the capital, named, open, facing the tower", function()
		local found = 0
		for _, site in FieldWatch.SITES do
			local stone = site.stone
			if not stone then
				continue
			end
			found += 1
			local place = StonePlaces.get(site.map, `watch:{site.id}`) :: StonePlaces.Place
			T.expect(place ~= nil).toBe(true)
			local mx, mz = FieldWatch.toMap(site.map, stone.x, stone.z)
			T.expect({ place.kind, place.ref, place.x, place.z, place.lock, place.nameKey }).toEqual({
				"watch",
				site.id,
				mx,
				mz,
				nil,
				site.nameKey,
			})
			T.expect(StonePlaces.refusal(site.map, place.id, 1)).toBe(nil)
			T.expect((StonePlaces.name(site.map, place.id) :: StonePlaces.Text).key).toBe(site.nameKey)
		end
		T.expect(found).toBe(1)
		T.expect(StonePlaces.get("city", "watch:kupiecka") ~= nil).toBe(true)
		T.expect(pl["teleport.section.watch"] ~= nil and en["teleport.section.watch"] ~= nil).toBe(true)
	end)
end)

T.describe("Field watch: sleep and protection (owner 2026-12-17)", function()
	T.it("a site wakes for a player near, keeps awake to sleepRadius and sleeps with nobody", function()
		T.expect(FieldWatch.awake(nil, true)).toBe(false)
		T.expect(FieldWatch.awake(nil, false)).toBe(false)
		T.expect(FieldWatch.awake(RULES.wakeRadius, false)).toBe(true)
		T.expect(FieldWatch.awake(RULES.wakeRadius + 1, false)).toBe(false)
		T.expect(FieldWatch.awake(RULES.wakeRadius + 1, true)).toBe(true)
		T.expect(FieldWatch.awake(RULES.sleepRadius + 1, true)).toBe(false)
		T.expect(RULES.sleepRadius > RULES.wakeRadius).toBe(true)
		-- the sites lie far enough apart that a player wakes one site at a time
		local sites = FieldWatch.SITES
		for i = 1, #sites do
			for j = i + 1, #sites do
				local a, b = sites[i].watch, sites[j].watch
				local d = math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2)
				T.expect({ sites[i].id, sites[j].id, d > RULES.wakeRadius }).toEqual({ sites[i].id, sites[j].id, true })
			end
		end
	end)

	T.it("the guards drive a monster out of the belt only near a guard and when no player is fighting it", function()
		local base: FieldWatch.Intruder = {
			inBelt = true,
			homeInBelt = false,
			guardDistance = 10,
			sinceHit = 60,
			boss = false,
			state = "chase",
		}
		local function with(change: { [string]: any }): FieldWatch.Intruder
			local m = table.clone(base) :: any
			for k, v in change do
				m[k] = v
			end
			return m
		end
		T.expect(FieldWatch.drives(base)).toBe(true)
		T.expect(FieldWatch.drives(with({ state = "idle" }))).toBe(true)
		T.expect(FieldWatch.drives(with({ inBelt = false }))).toBe(false)
		T.expect(FieldWatch.drives(with({ homeInBelt = true }))).toBe(false)
		T.expect(FieldWatch.drives(with({ boss = true }))).toBe(false)
		T.expect(FieldWatch.drives(with({ state = "return" }))).toBe(false)
		T.expect(FieldWatch.drives(with({ state = "dead" }))).toBe(false)
		T.expect(FieldWatch.drives(with({ guardDistance = RULES.driveRange + 1 }))).toBe(false)
		-- a player who hit it keeps the fight and the kill
		T.expect(FieldWatch.drives(with({ sinceHit = RULES.playerGrace - 0.5 }))).toBe(false)
		T.expect(FieldWatch.drives(with({ sinceHit = RULES.playerGrace }))).toBe(true)
		-- the alarm's rest
		T.expect(FieldWatch.alarmDue(nil, 0)).toBe(true)
		T.expect(FieldWatch.alarmDue(100, 100 + RULES.alarmCooldown - 1)).toBe(false)
		T.expect(FieldWatch.alarmDue(100, 100 + RULES.alarmCooldown)).toBe(true)
	end)

	T.it("the belt holds every crop strip and nothing far from them", function()
		local strips = FieldWatch.beltStrips()
		T.expect(#strips > 300).toBe(true)
		for i = 1, #strips, 7 do
			local s = strips[i]
			T.expect({ i, FieldWatch.inBelt(s.x, s.z) }).toEqual({ i, true })
		end
		T.expect(FieldWatch.inBelt(0, 0)).toBe(false) -- the city's centre
		T.expect(FieldWatch.inBelt(1600, 0)).toBe(false) -- the Meadows
		for _, site in FieldWatch.SITES do
			T.expect({ site.id, FieldWatch.inBelt(site.tower.x, site.tower.z, 4) }).toEqual({ site.id, false })
		end
	end)

	T.it("no monster group lives within its leash of the fields: monsters never stay inside them", function()
		-- every group's home (and a walking group's every route point) lies farther from the crops than the hard leash
		-- (Data/Combat.leashMax) and the group's wander, so a monster in the fields is one chasing someone; the leash
		-- (or the guards, near a site) sends it home
		local margin = Combat.leashMax + 20
		local checked = 0
		for _, e in SpawnerPlan.all(Spawns.byMap) do
			local pts: { { number } } = { { e.origin.x, e.origin.z } }
			local routes: { { { number } } } = {}
			if e.data.route then
				table.insert(routes, e.data.route)
			end
			if e.herdRoute then
				table.insert(routes, e.herdRoute.points)
			end
			if e.patrol and e.patrol.route then
				table.insert(routes, e.patrol.route.points)
			end
			for _, route in routes do
				for _, p in route do
					table.insert(pts, { p[1] + e.offset.x, p[2] + e.offset.z })
				end
			end
			for _, p in pts do
				checked += 1
				local d = FieldWatch.beltDistance(p[1], p[2], margin + 1)
				T.expect({ e.data.id, math.floor(p[1]), math.floor(p[2]), d > margin }).toEqual({
					e.data.id,
					math.floor(p[1]),
					math.floor(p[2]),
					true,
				})
			end
		end
		T.expect(checked > 500).toBe(true)
	end)

	T.it("the watch adds no monster: the groups and the monster budget far from players stay as they were", function()
		-- the guards are figures of Data/Npcs, never a spawner (the budget, Logic/MonsterBudget, counts spawners only)
		local ids: { [string]: boolean } = {}
		for _, g in FieldWatch.guards() do
			ids[g.id] = true
		end
		for mapId, list in Spawns.byMap do
			for _, spawner in list do
				T.expect({ mapId, spawner.id, ids[spawner.id] }).toEqual({ mapId, spawner.id, nil })
			end
		end
		-- far from every player every site sleeps (no server check, no client walk)
		for _, site in FieldWatch.SITES do
			T.expect({ site.id, FieldWatch.awake(RULES.sleepRadius + 500, true) }).toEqual({ site.id, false })
		end
	end)
end)
