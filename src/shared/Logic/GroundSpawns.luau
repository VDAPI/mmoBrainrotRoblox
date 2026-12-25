--!strict
-- Hunting grounds as their monsters' homes in the open world (docs/zespol/swiat/PLAN.md §10, §11; Data/WorldLayout):
-- a map with ground rules (Data/MeadowsGrounds for the Meadows) swaps the generated groups of each ruled area
-- (Logic/AreaSpawns.region) for the ground's own groups:
--   * camp: one group waiting at a site of the ground (a post: no fresh place on respawn, no wandering),
--     (`posts`: more such groups of the same place),
--   * packs: groups of one kind walking a closed loop over the ground (`route`; MonsterService moves them, `step`),
--     the first member in front (`slot`),
--   * ambush: pairs of posts on both sides of a road (`ambushPosts`); a fight with one pulls its `partner`,
--   * roaming groups on the generated points (they roll a fresh place each spawn, as before), sized by the ground.
-- Every group of a ruled area carries `role` and `sizes`, so MonsterService adds no AreaSpawns.EXTRA_GROUPS copies
-- (`groups` is the ground's whole count). Off (the live game) nothing changes: Data/Spawns calls `apply` only with
-- the open world on. Pure and deterministic (seeds from the area ids).

local AreaProfiles = require("../Data/AreaProfiles")
local AreaSpawns = require("./AreaSpawns")
local AreaTypes = require("../Data/Areas/Types")
local Areas = require("../Data/Areas")
local MapTerrain = require("./MapTerrain")
local MeadowsGrounds = require("../Data/MeadowsGrounds")
local Rng = require("./Rng")
local SpawnTypes = require("../Data/Spawns/Types")
local Steps = require("./Steps")

type Spawner = SpawnTypes.Spawner

local GroundSpawns = {}

export type Rules = typeof(MeadowsGrounds)
export type Post = { x: number, z: number, pair: number, side: number, dx: number, dz: number }
export type Walk = { x: number, z: number, index: number, wait: number }

-- Ground rules per map id.
GroundSpawns.RULES = table.freeze({ meadows = MeadowsGrounds }) :: { [string]: Rules }

-- Least distance of a pack's loop points from a road's edge and from water, and the step of the segment checks.
GroundSpawns.ROUTE_ROAD = 6
GroundSpawns.ROUTE_WATER = 5
GroundSpawns.ROUTE_STEP = 3
-- A camp's or an ambush's waiting circle; a pack's circle (the formation stands in it).
GroundSpawns.POST_RADIUS = 4
GroundSpawns.PACK_RADIUS = 6
-- Ambushes and packs keep this far from the area's arrival point (a map stone): nobody arrives into a fight.
GroundSpawns.ARRIVE_CLEARANCE = 70

function GroundSpawns.rules(mapId: string): Rules?
	return GroundSpawns.RULES[mapId]
end

local function inRect(area: AreaTypes.Area, x: number, z: number, margin: number): boolean
	local r = area.rect
	return x > r[1] + margin and x < r[3] - margin and z > r[2] + margin and z < r[4] - margin
end

local function inLakes(def: AreaTypes.MapAreas, x: number, z: number, extra: number): boolean
	for _, c in def.lakes do
		if (x - c.x) ^ 2 + (z - c.z) ^ 2 < (c.r + extra) ^ 2 then
			return true
		end
	end
	return false
end

-- 2026-12-25: the record round the area `areaId`: its land's when it lies on one (Areas.groundOf), so a ground rule's `road`
-- and `at` name the roads and sites of the file the area is written in.
local function groundOf(def: AreaTypes.MapAreas, areaId: string): AreaTypes.MapAreas
	for _, area in def.areas do
		if area.id == areaId then
			return Areas.groundOf(def, area)
		end
	end
	return def
end

-- Ambush posts ----------------------------------------------------------------------------------------------

local postCache: { [any]: { [string]: { Post } } } = {}
-- Every place of a road a pair may wait at: the posts on both sides and the studs along the road.
export type AmbushSpot = { x1: number, z1: number, x2: number, z2: number, along: number }
local ambushCache: { [any]: { [string]: { AmbushSpot } } } = {}

-- The ambush posts of a ruled area: `pairs` pairs along road `road` inside the area, each pair one post on either
-- side, AMBUSH.edge studs past the road's edge, on ground a group may stand on (AreaSpawns.placeOk with a clearance
-- just under that), the pairs AMBUSH.gap apart along the road and ARRIVE_CLEARANCE from the area's arrival point.
-- (dx, dz) = the unit direction from the post to its road (the waiting group faces it). Empty without the rule.
function GroundSpawns.ambushPosts(map: AreaTypes.MapAreas, areaId: string): { Post }
	local def = groundOf(map, areaId)
	local cache = postCache[def]
	if not cache then
		cache = {}
		postCache[def] = cache
	end
	local hit = cache[areaId]
	if hit then
		return hit
	end
	local out: { Post } = {}
	cache[areaId] = out
	local rules = GroundSpawns.rules(def.map)
	local ground = rules and rules.grounds[areaId]
	local ambush = ground and ground.ambush
	local area: AreaTypes.Area? = nil
	for _, a in def.areas do
		if a.id == areaId then
			area = a
		end
	end
	local road = ambush and def.roads[ambush.road]
	if not rules or not ambush or not area or not road then
		return out
	end
	local edge = road.width / 2 + rules.AMBUSH.edge
	local p = road.points
	local candidates: { { number } } = {} -- x, z of both posts, the along-road distance, the normal
	local along = 0
	for i = 1, #p - 3, 2 do
		local ax, az, bx, bz = p[i], p[i + 1], p[i + 2], p[i + 3]
		local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
		if len > 0 then
			local tx, tz = (bx - ax) / len, (bz - az) / len
			local nx, nz = -tz, tx
			local d = 6
			while d < len - 6 do
				local cx, cz = ax + tx * d, az + tz * d
				local x1, z1, x2, z2 = cx + nx * edge, cz + nz * edge, cx - nx * edge, cz - nz * edge
				local arrive = area.arrive
				local farArrive = arrive == nil
					or (cx - arrive.x) ^ 2 + (cz - arrive.z) ^ 2 > GroundSpawns.ARRIVE_CLEARANCE ^ 2
				if
					farArrive
					and inRect(area, x1, z1, 10)
					and inRect(area, x2, z2, 10)
					and AreaSpawns.placeOk(def, x1, z1, rules.AMBUSH.edge - 4)
					and AreaSpawns.placeOk(def, x2, z2, rules.AMBUSH.edge - 4)
				then
					table.insert(candidates, { x1, z1, x2, z2, along + d, nx, nz })
				end
				d += 8
			end
		end
		along += len
	end
	local spots: { AmbushSpot } = {}
	for _, c in candidates do
		table.insert(spots, { x1 = c[1], z1 = c[2], x2 = c[3], z2 = c[4], along = c[5] })
	end
	ambushCache[def] = ambushCache[def] or {}
	ambushCache[def][areaId] = spots
	-- spread the pairs: the first candidate, then each next one at least AMBUSH.gap further along the road; with more
	-- room than pairs the picks start at the middle candidate's side that leaves the most room
	local picked: { { number } } = {}
	for _, c in candidates do
		if #picked >= ambush.pairs then
			break
		end
		local last = picked[#picked]
		if last == nil or c[5] - last[5] >= rules.AMBUSH.gap then
			table.insert(picked, c)
		end
	end
	for n, c in picked do
		table.insert(out, { x = c[1], z = c[2], pair = n, side = 1, dx = -c[6], dz = -c[7] })
		table.insert(out, { x = c[3], z = c[4], pair = n, side = -1, dx = c[6], dz = c[7] })
	end
	return out
end

-- 2026-12-23: every place along the road where a pair of the area may wait (a pair rolls one each time it comes back).
function GroundSpawns.ambushSpots(map: AreaTypes.MapAreas, areaId: string): { AmbushSpot }
	local def = groundOf(map, areaId)
	GroundSpawns.ambushPosts(def, areaId)
	local byArea = ambushCache[def]
	return byArea and byArea[areaId] or {}
end

-- Pack routes ------------------------------------------------------------------------------------------------

-- Whether a pack may walk straight from a to b: every ROUTE_STEP studs inside the area, on walkable dry ground, off
-- roads, water, streams, the avoided places, the reserved ones and the area's arrival point.
local function legOk(def: AreaTypes.MapAreas, area: AreaTypes.Area, ax: number, az: number, bx: number, bz: number)
	local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	local n = math.max(1, math.ceil(len / GroundSpawns.ROUTE_STEP))
	for k = 0, n do
		local t = k / n
		local x, z = ax + (bx - ax) * t, az + (bz - az) * t
		local arrive = area.arrive
		if arrive and (x - arrive.x) ^ 2 + (z - arrive.z) ^ 2 < GroundSpawns.ARRIVE_CLEARANCE ^ 2 then
			return false
		end
		if
			not inRect(area, x, z, 8)
			or AreaSpawns.nearRoad(def.roads, x, z, GroundSpawns.ROUTE_ROAD)
			or inLakes(def, x, z, GroundSpawns.ROUTE_WATER)
			or AreaSpawns.nearStream(def.streams, x, z, GroundSpawns.ROUTE_WATER)
			or not MapTerrain.walkable(def.map, x, z, 3)
		then
			return false
		end
		for _, c in def.avoid do
			if (x - c.x) ^ 2 + (z - c.z) ^ 2 < c.r * c.r then
				return false
			end
		end
		for _, c in AreaSpawns.reservedCircles(def) do
			if (x - c.x) ^ 2 + (z - c.z) ^ 2 < c.r * c.r then
				return false
			end
		end
	end
	return true
end

local routeCache: { [any]: { [string]: { { { number } } } } } = {}

-- The loops of a ruled area's packs (map-relative { x, z } waypoints, closed: the last leads back to the first), one
-- per pack of the rule; a loop round a centre PACK_WALK.loop studs out, every waypoint a place a group may stand on
-- and every leg walkable (legOk), centres of two loops apart by the larger loop. A pack with no loop found has none
-- (its group roams like the others).
function GroundSpawns.packRoutes(map: AreaTypes.MapAreas, areaId: string): { { { number } } }
	local def = groundOf(map, areaId)
	local cache = routeCache[def]
	if not cache then
		cache = {}
		routeCache[def] = cache
	end
	local hit = cache[areaId]
	if hit then
		return hit
	end
	local out: { { { number } } } = {}
	local rules = GroundSpawns.rules(def.map)
	local ground = rules and rules.grounds[areaId]
	local packs = ground and ground.packs
	local area: AreaTypes.Area? = nil
	for _, a in def.areas do
		if a.id == areaId then
			area = a
		end
	end
	if not rules or not packs or not area then
		cache[areaId] = out
		return out
	end
	local walk = rules.PACK_WALK
	local rng = Rng.new(Rng.seedOf(`ground:{areaId}:packs`))
	local centres: { { number } } = {}
	local r = area.rect
	for _ = 1, packs.count do
		local found: { { number } }? = nil
		for _ = 1, 120 do
			Steps.pause()
			local radius = rng:float(walk.loop.min, walk.loop.max)
			local cx = rng:float(r[1] + radius * 0.5, r[3] - radius * 0.5)
			local cz = rng:float(r[2] + radius * 0.5, r[4] - radius * 0.5)
			local apart = true
			for _, c in centres do
				if (cx - c[1]) ^ 2 + (cz - c[2]) ^ 2 < (radius + c[3]) ^ 2 then
					apart = false
				end
			end
			if apart then
				local start = rng:float(0, math.pi * 2)
				local points: { { number } } = {}
				for k = 0, walk.waypoints - 1 do
					local a = start + k * 2 * math.pi / walk.waypoints + rng:float(-0.25, 0.25)
					local d = radius * rng:float(0.75, 1.1)
					local x, z = cx + math.cos(a) * d, cz + math.sin(a) * d
					if
						inRect(area, x, z, 12)
						and AreaSpawns.placeOk(def, x, z, GroundSpawns.ROUTE_ROAD)
						and legOk(def, area, x, z, x, z)
					then
						local last = points[#points]
						if last == nil or legOk(def, area, last[1], last[2], x, z) then
							table.insert(points, { math.floor(x + 0.5), math.floor(z + 0.5) })
						end
					end
				end
				-- close the loop: drop points from the end until the last leads back to the first
				while #points >= 3 do
					local a, b = points[#points], points[1]
					if legOk(def, area, a[1], a[2], b[1], b[2]) then
						break
					end
					table.remove(points)
				end
				if #points >= 3 then
					found = points
					table.insert(centres, { cx, cz, radius })
					break
				end
			end
		end
		if found then
			table.insert(out, found)
		end
	end
	cache[areaId] = out -- only when whole: the work pauses (Logic/Steps)
	return out
end

-- Walking ------------------------------------------------------------------------------------------------------

-- A pack's walk at the start of its loop, heading for the second waypoint.
function GroundSpawns.startWalk(route: { { number } }): Walk
	return { x = route[1][1], z = route[1][2], index = math.min(2, #route), wait = 0 }
end

-- Moves the walk `dt` seconds at `speed` studs per second toward its next waypoint; on arrival it rests `pause()`
-- seconds and then heads for the following one (the loop closes). Returns whether it moved.
function GroundSpawns.step(route: { { number } }, walk: Walk, dt: number, speed: number, pause: () -> number): boolean
	if walk.wait > 0 then
		walk.wait = math.max(0, walk.wait - dt)
		return false
	end
	local goal = route[walk.index] or route[1]
	local dx, dz = goal[1] - walk.x, goal[2] - walk.z
	local d = math.sqrt(dx * dx + dz * dz)
	local reach = speed * dt
	if d <= reach then
		walk.x, walk.z = goal[1], goal[2]
		walk.index = walk.index % #route + 1
		walk.wait = pause()
	else
		walk.x += dx / d * reach
		walk.z += dz / d * reach
	end
	return true
end

-- The unit direction a walk heads in (its next waypoint), (0, 1) on the spot.
function GroundSpawns.heading(route: { { number } }, walk: Walk): (number, number)
	local goal = route[walk.index] or route[1]
	local dx, dz = goal[1] - walk.x, goal[2] - walk.z
	local d = math.sqrt(dx * dx + dz * dz)
	if d < 0.01 then
		return 0, 1
	end
	return dx / d, dz / d
end

-- The closest two members of a pack of up to 8 stand this part of `slot`'s spacing apart (tests/spawnplaces.spec).
GroundSpawns.SLOT_NEAR = 0.8

-- Offset (x, z) of member `i` of a pack heading (hx, hz), `spacing` studs apart: the first in front, the others in
-- pairs behind it, left and right.
function GroundSpawns.slot(i: number, hx: number, hz: number, spacing: number): (number, number)
	if i <= 1 then
		return hx * spacing * 0.6, hz * spacing * 0.6
	end
	local row = (i // 2)
	local side = if i % 2 == 0 then 1 else -1
	local px, pz = -hz, hx
	local back = row * spacing * 0.8
	local wide = side * spacing * (0.5 + 0.15 * row)
	return -hx * back + px * wide, -hz * back + pz * wide
end

-- Spawners --------------------------------------------------------------------------------------------------

local function respawnOf(area: AreaTypes.Area): { min: number, max: number }
	local profile = AreaProfiles.get(area.profile)
	return if profile then profile.respawn else AreaSpawns.RESPAWN
end

local function at(def: AreaTypes.MapAreas, x: number, z: number): { x: number, y: number, z: number }
	return {
		x = math.floor(x + 0.5),
		y = math.floor((MapTerrain.height(def.map, x, z) or 0) + 0.5),
		z = math.floor(z + 0.5),
	}
end

-- The groups of one ruled area (camp, packs, ambush pairs, then the roaming ones on the generated points).
local function groundGroups(
	def: AreaTypes.MapAreas,
	area: AreaTypes.Area,
	ground: any,
	generated: { Spawner }
): { Spawner }
	local out: { Spawner } = {}
	local rng = Rng.new(Rng.seedOf(`ground:{area.id}`))
	local respawn = respawnOf(area)
	local function add(id: string, role: string, x: number, z: number, sizes: any, kind: string?, radius: number)
		local kinds = AreaSpawns.rollGroup(area, rng, nil, sizes, kind)
		local spawner: Spawner = {
			id = id,
			monster = kinds[1],
			members = kinds,
			variant = "normal",
			level = AreaSpawns.levelRange(area.lv, kinds),
			position = at(def, x, z),
			radius = radius,
			count = #kinds,
			respawn = respawn,
			areaId = area.id,
			role = role,
			sizes = sizes,
			kind = kind,
		}
		table.insert(out, spawner)
		return spawner
	end
	local camp = ground.camp
	local sites = def.sites
	if camp and sites and sites[camp.at] then
		local site = sites[camp.at]
		local s = add(`{area.id}_camp`, "camp", site.x + camp.dx, site.z + camp.dz, camp.sizes, camp.kind, 4)
		s.post = true
	end
	for i, post in ground.posts or {} do
		local site = assert(sites and sites[post.at], post.at)
		local s = add(`{area.id}_home{i}`, "camp", site.x + post.dx, site.z + post.dz, post.sizes, post.kind, 4)
		s.post = true
	end
	if ground.packs then
		for n, route in GroundSpawns.packRoutes(def, area.id) do
			local s = add(
				`{area.id}_pack{n}`,
				"pack",
				route[1][1],
				route[1][2],
				ground.packs.sizes,
				ground.packs.kind,
				GroundSpawns.PACK_RADIUS
			)
			s.route = route
		end
	end
	if ground.ambush then
		for i, post in GroundSpawns.ambushPosts(def, area.id) do
			local s = add(
				`{area.id}_ambush{i}`,
				"ambush",
				post.x,
				post.z,
				ground.ambush.sizes,
				ground.ambush.kind,
				GroundSpawns.POST_RADIUS
			)
			s.post = true
			s.side = post.side
			s.partner = `{area.id}_ambush{if post.side == 1 then i + 1 else i - 1}`
		end
	end
	local roam = ground.groups - #out
	for i = 1, roam do
		local source = generated[(i - 1) % math.max(1, #generated) + 1]
		if not source then
			break
		end
		local id = if i <= #generated then source.id else `{area.id}_r{i}`
		add(id, "roam", source.position.x, source.position.z, ground.sizes, nil, rng:int(5, 8))
	end
	return out
end

-- The spawners of a region map under its ground rules (`spawners` = AreaSpawns.region + lairs, in that order): each
-- ruled area's groups in place of its generated ones, everything else as it was. Without rules the list itself.
function GroundSpawns.apply(def: AreaTypes.MapAreas, spawners: { Spawner }): { Spawner }
	local rules = GroundSpawns.rules(def.map)
	if not rules then
		return spawners
	end
	local generated: { [string]: { Spawner } } = {}
	local rest: { Spawner } = {}
	for _, s in spawners do
		local ruled = s.areaId ~= nil and s.lair == nil and s.variant == "normal" and rules.grounds[s.areaId] ~= nil
		if ruled then
			local list = generated[s.areaId :: string] or {}
			generated[s.areaId :: string] = list
			table.insert(list, s)
		else
			table.insert(rest, s)
		end
	end
	local out: { Spawner } = {}
	for _, area in def.areas do
		local ground = rules.grounds[area.id]
		if ground then
			for _, s in groundGroups(Areas.groundOf(def, area), area, ground, generated[area.id] or {}) do
				table.insert(out, s)
			end
		end
	end
	-- unruled areas keep their place in the order (before the hideouts)
	for _, s in rest do
		table.insert(out, s)
	end
	return out
end

-- Mean group size of size weights.
function GroundSpawns.meanSize(sizes: { [number]: number }): number
	local total, sum = 0, 0
	for size, w in sizes do
		total += w
		sum += size * w
	end
	return if total > 0 then sum / total else 0
end

return GroundSpawns
