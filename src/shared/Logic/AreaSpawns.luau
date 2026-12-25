--!strict
-- Monster groups from named areas (S19, DESIGN §3.5, §3.6, §15.1). Pure and deterministic (seed = area /
-- cave id), so the server, the tests and the map all see the same groups.
--   * region maps: `groups` groups of 1–4 per area (30 / 30 / 25 / 15 %), 45+ studs apart, away from
--     roads, water (lakes and, S26, streams), portals, spawn points and cave entrances, and on maps with a height
--     function (Logic/MapTerrain) only on dry, gentle ground with the spawner at the ground's height;
--     members mix the area's kinds; S33: an area with a profile (Data/AreaProfiles) gets its own group sizes and
--     respawn: the same roll read on the profile's size weights (a fast-EXP group is never smaller, a better-drop
--     group never bigger than without the profile), extra members from a second generator, so the group
--     positions (and the `arrive` points) never move;
--   * caves: normal groups in every room but the entrance (and the boss antechamber), 3–5 elite groups of
--     1–2 of the two elite kinds, two Elite II spawners (S134h): A in the deepest room, B in the fighting room
--     farthest from it (at least ELITE2_SEPARATION apart), each of its fixed kind with its own respawn;
--   * S134i: Elite II hideouts of the region maps (Data/Areas lairs, `AreaSpawns.lair`): the Elite II in the middle,
--     2-3 guard groups of 1-3 on a ring around it; the area groups keep LAIR_CLEARANCE studs off every hideout.
--   * S149b: the world boss's arena (Data/WorldBoss spots on its map) is a reserved place like a hideout
--     (`reservedCircles` / `reservedAt`): no area group, arrival point, event point or Auto Hunt ground in it.

local AreaProfiles = require("../Data/AreaProfiles")
local AreaTypes = require("../Data/Areas/Types")
local Areas = require("../Data/Areas")
local CavePlan = require("./CavePlan")
local Combat = require("../Data/Combat")
local GroupSpots = require("./GroupSpots")
local Lands = require("../Data/Lands")
local LevelCurves = require("./LevelCurves")
local MapTerrain = require("./MapTerrain")
local MonsterMind = require("./MonsterMind")
local Monsters = require("../Data/Monsters")
local PartyGrounds = require("../Data/PartyGrounds")
local Rng = require("./Rng")
local SpawnTypes = require("../Data/Spawns/Types")
local WorldBossData = require("../Data/WorldBoss")
local WorldLayout = require("../Data/WorldLayout")
local WorldModels = require("./WorldModels")
local Steps = require("./Steps")

type Spawner = SpawnTypes.Spawner

local AreaSpawns = {}

AreaSpawns.GROUP_SIZE_WEIGHTS = { [1] = 30, [2] = 30, [3] = 25, [4] = 15 }
AreaSpawns.MIN_GROUP_DISTANCE = 45
-- 2026-12-09 (owner: too few monsters): the server runs this many times more groups than the generated ones (the
-- generated points stay as they are: the map, contracts and scenery read them; every group rolls its place anyway)
-- 2026-12-23: 0.6 -> 1, with the longer respawn (Combat.respawn) a ground hunted by a few players stays full
AreaSpawns.EXTRA_GROUPS = 1
-- 2026-12-11 (owner: the server rolls members by the generated mix, so contracts and prey hunts match): every kind of
-- an area keeps at least this part of an even share (1 / #kinds), so no kind a quest needs disappears.
AreaSpawns.MIN_EVEN_SHARE = 0.5
AreaSpawns.MIN_CAVE_GROUP_DISTANCE = 16
AreaSpawns.ROAD_CLEARANCE = 14
AreaSpawns.WATER_CLEARANCE = 16
AreaSpawns.CAVE_CLEARANCE = 45
AreaSpawns.STREAM_CLEARANCE = 12 -- from a stream's water edge (S26)
AreaSpawns.CLIFF_CLEARANCE = 10 -- radius of gentle, dry ground around a group (S26, maps with a height function)
AreaSpawns.EDGE = 40
AreaSpawns.RESPAWN = Combat.respawn
AreaSpawns.ELITE_RESPAWN = Combat.eliteRespawn
AreaSpawns.THREE_GROUPS_RADIUS = 70 -- S134h: rooms this big (after the cave's scale) hold three normal groups
-- 2026-12-24: at least this many studs between a tunnel's mouth into a room and the ground its Elite (II) rushes from
AreaSpawns.DOOR_MARGIN = 10
AreaSpawns.ELITE2_SEPARATION = 140 -- S134h: least distance between the two Elite IIs of a cave (tests)
AreaSpawns.LAIR_CLEARANCE = 30 -- S134i: area groups (and the events' points) stay this far outside a hideout's circle
AreaSpawns.LAIR_GUARD_WEIGHTS = { [1] = 30, [2] = 30, [3] = 25 } -- S134i: guard group sizes (GROUP_SIZE_WEIGHTS to 3)
AreaSpawns.LAIR_GUARD_GAP = 12 -- S134i: least distance of a guard group from the Elite II and from another guard group

-- Elite II respawn window (seconds) in a cave whose top level is `level` (FIX 2026-10-09: longer for higher levels).
-- S134i: `mul` stretches it (a hideout's Elite II: Combat.lairElite2RespawnMul).
function AreaSpawns.elite2Respawn(level: number, mul: number?): { min: number, max: number }
	local mid = (Combat.elite2RespawnBase + Combat.elite2RespawnPerLevel * math.max(1, level)) * (mul or 1)
	return {
		min = math.floor(mid * (1 - Combat.elite2RespawnSpread)),
		max = math.floor(mid * (1 + Combat.elite2RespawnSpread)),
	}
end

local function seedOf(text: string): number
	local seed = 7
	for i = 1, #text do
		seed = (seed * 31 + string.byte(text, i)) % 2147483647
	end
	return seed
end

-- Distance from a point to a segment.
local function segmentDistance(px: number, pz: number, ax: number, az: number, bx: number, bz: number): number
	local dx, dz = bx - ax, bz - az
	local lengthSq = dx * dx + dz * dz
	local t = if lengthSq > 0 then math.clamp(((px - ax) * dx + (pz - az) * dz) / lengthSq, 0, 1) else 0
	local cx, cz = ax + dx * t, az + dz * t
	return math.sqrt((px - cx) ^ 2 + (pz - cz) ^ 2)
end

function AreaSpawns.nearRoad(roads: { AreaTypes.Road }, x: number, z: number, clearance: number): boolean
	for _, road in roads do
		local p = road.points
		for i = 1, #p - 3, 2 do
			if segmentDistance(x, z, p[i], p[i + 1], p[i + 2], p[i + 3]) < road.width / 2 + clearance then
				return true
			end
		end
	end
	return false
end

-- Within `clearance` studs of a stream's water (S26); the widest width of a segment counts.
function AreaSpawns.nearStream(streams: { AreaTypes.Stream }?, x: number, z: number, clearance: number): boolean
	for _, stream in (streams or {}) :: { AreaTypes.Stream } do
		local p, widths = stream.points, stream.widths
		for i = 1, #p - 3, 2 do
			local k = (i + 1) // 2
			local half = math.max(widths[k] or 0, widths[k + 1] or 0) / 2
			if segmentDistance(x, z, p[i], p[i + 1], p[i + 2], p[i + 3]) < half + clearance then
				return true
			end
		end
	end
	return false
end

local function inCircles(circles: { AreaTypes.Circle }, x: number, z: number, extra: number): boolean
	for _, c in circles do
		if (x - c.x) ^ 2 + (z - c.z) ^ 2 < (c.r + extra) ^ 2 then
			return true
		end
	end
	return false
end

-- 2026-12-24: a point may carry its own least distance (p[3], Logic/SpawnPlaces.apart), used when it is the larger one.
local function farFrom(points: { { number } }, x: number, z: number, distance: number): boolean
	for _, p in points do
		local d = math.max(distance, p[3] or 0)
		if (x - p[1]) ^ 2 + (z - p[2]) ^ 2 < d * d then
			return false
		end
	end
	return true
end

-- Key of { [key] = weight } at quantile `u` (0..1), in the order Rng.weighted uses (Rng.weighted = this with
-- rng:next()).
local function weightedAt<K>(weights: { [K]: number }, u: number): K
	local keys: { K } = {}
	local total = 0
	for key, weight in weights do
		if weight > 0 then
			table.insert(keys, key)
			total += weight
		end
	end
	table.sort(keys, function(a: any, b: any)
		return tostring(a) < tostring(b)
	end)
	local roll = u * total
	for _, key in keys do
		roll -= weights[key]
		if roll < 0 then
			return key
		end
	end
	return keys[#keys]
end

-- Members: the first kind is the group's main kind; the others repeat it 65 % of the time. With `weights` (live
-- rolls, AreaSpawns.liveWeights) every pick follows them, so each member's kind has exactly those shares in the long
-- run; without them (the generator) the picks stay even and the generated sequence is unchanged.
local function members(kinds: { string }, count: number, rng: Rng.Rng, weights: { [string]: number }?): { string }
	local function pick(): string
		return if weights then rng:weighted(weights) else rng:pick(kinds)
	end
	local main = pick()
	local list = { main }
	for _ = 2, count do
		table.insert(list, if #kinds > 1 and not rng:chance(0.65) then pick() else main)
	end
	return list
end

-- 2026-12-11: the weights the server rolls an area's (or cave's) members by: the generated mix (`shares`,
-- AreaSpawns.kindShares, the same numbers ContractGen and Logic/Prey size their kill counts on), each kind raised to at
-- least MIN_EVEN_SHARE of 1 / #kinds, then normalised. Nil when there is nothing to weigh (one kind, no shares).
function AreaSpawns.liveWeights(kinds: { string }, shares: { [string]: number }): { [string]: number }?
	if #kinds < 2 or next(shares) == nil then
		return nil
	end
	local floor = AreaSpawns.MIN_EVEN_SHARE / #kinds
	local out: { [string]: number } = {}
	local total = 0
	for _, kind in kinds do
		local w = math.max(shares[kind] or 0, floor)
		out[kind] = w
		total += w
	end
	for kind, w in out do
		out[kind] = w / total
	end
	return out
end

-- Level range of a group: the area range narrowed to what its members naturally have (when they overlap).
local function levelRange(range: { number }, kinds: { string }): { min: number, max: number }
	local low, high = math.huge, -math.huge
	for _, id in kinds do
		local def = Monsters.get(id)
		if def then
			low = math.min(low, def.levels.min)
			high = math.max(high, def.levels.max)
		end
	end
	local min, max = math.max(range[1], low), math.min(range[2], high)
	if min > max then
		return { min = range[1], max = range[2] }
	end
	return { min = min, max = max }
end

-- The level range of a group of `kinds` in an area (or cave) of level range `range`: MonsterService asks it again for
-- the members it rolls on every spawn, so a group's levels follow the kinds it holds now, not its first roll.
AreaSpawns.levelRange = levelRange

-- 2026-12-25: a large ground whose levels rise inwards (Areas.Area `inward`): by the road a group rolls the lower
-- INWARD.band of the range, INWARD.reach studs off it and farther the upper one, between them the band slides.
AreaSpawns.INWARD = table.freeze({ band = 0.6, reach = 220 })

-- Studs from a point to the nearest road's middle line (math.huge without one).
function AreaSpawns.roadDistance(roads: { AreaTypes.Road }, x: number, z: number): number
	local best = math.huge
	for _, road in roads do
		local p = road.points
		for i = 1, #p - 3, 2 do
			best = math.min(best, segmentDistance(x, z, p[i], p[i + 1], p[i + 2], p[i + 3]))
		end
	end
	return best
end

-- The level range of a group of `kinds` standing at a map-relative point of `area` (levelRange, narrowed by the depth on
-- an `inward` ground). `map` = the ground's map record (Data/Areas.byMap).
function AreaSpawns.levelAt(
	map: AreaTypes.MapAreas,
	area: AreaTypes.Area,
	kinds: { string },
	x: number,
	z: number
): { min: number, max: number }
	local whole = levelRange(area.lv, kinds)
	if not area.inward then
		return whole
	end
	local rules = AreaSpawns.INWARD
	local from = AreaSpawns.ROAD_CLEARANCE
	local d = AreaSpawns.roadDistance(Areas.groundOf(map, area).roads, x, z)
	local t = math.clamp((d - from) / (rules.reach - from), 0, 1)
	-- (of the kinds' own part of the range, so a kind of the upper levels alone rises too)
	local span = whole.max - whole.min
	local width = math.floor(span * rules.band + 0.5)
	local low = whole.min + math.floor((span - width) * t + 0.5)
	return { min = low, max = low + width }
end

-- Whether a map-relative point is a place for an area group: off roads, water, streams, the `avoid` circles, cave
-- entrances (`caves`) and reserved places (`lairs`), on gentle dry ground; and off the `peace` beside low-level roads.
-- (`def`: the record round the point, Areas.groundOf: a land's ground has the land's roads and waters)
local function groundOk(
	def: AreaTypes.MapAreas,
	caves: { AreaTypes.Circle },
	lairs: { AreaTypes.Circle },
	x: number,
	z: number
): boolean
	return not AreaSpawns.nearRoad(def.roads, x, z, AreaSpawns.ROAD_CLEARANCE)
		and not inCircles(def.lakes, x, z, AreaSpawns.WATER_CLEARANCE)
		and not inCircles(def.avoid, x, z, 0)
		and not inCircles(def.peace or {}, x, z, 0)
		and not inCircles(caves, x, z, 0)
		and not inCircles(lairs, x, z, 0)
		and not AreaSpawns.nearStream(def.streams, x, z, AreaSpawns.STREAM_CLEARANCE)
		and MapTerrain.walkable(def.map, x, z, AreaSpawns.CLIFF_CLEARANCE)
end

local function caveCircles(def: AreaTypes.MapAreas): { AreaTypes.Circle }
	local caves: { AreaTypes.Circle } = {}
	for _, entrance in def.caves do
		table.insert(caves, { x = entrance.x, z = entrance.z, r = AreaSpawns.CAVE_CLEARANCE })
	end
	return caves
end

local CIRCLES: { [any]: { { AreaTypes.Circle } } } = {}
local function circlesOf(def: AreaTypes.MapAreas): { { AreaTypes.Circle } }
	local circles = CIRCLES[def]
	if not circles then
		circles = { caveCircles(def), AreaSpawns.reservedCircles(def) }
		CIRCLES[def] = circles
	end
	return circles
end

-- 2026-12-25: the part of an area's rectangle its groups are rolled in (x1, z1, x2, z2): off the edge of the map's square
-- (its `spawnFrame`); a ground on a land (Data/Lands) off the land's edge, where the neighbour's ground begins.
AreaSpawns.LAND_EDGE = 12
function AreaSpawns.frame(
	def: AreaTypes.MapAreas,
	area: AreaTypes.Area,
	size: { x: number, z: number }
): (number, number, number, number)
	local r = area.rect
	local land = if area.land then Lands.get(area.land) else nil
	local origin = if land then WorldLayout.offset(land.map) else nil
	if land and origin then
		local cx, cz = land.x - origin.x, land.z - origin.z
		local hx, hz = land.hx - AreaSpawns.LAND_EDGE, land.hz - AreaSpawns.LAND_EDGE
		return math.max(r[1], cx - hx), math.max(r[2], cz - hz), math.min(r[3], cx + hx), math.min(r[4], cz + hz)
	end
	local fx, fz = def.spawnFrame or size.x, def.spawnFrame or size.z
	local hx, hz = fx / 2 - AreaSpawns.EDGE, fz / 2 - AreaSpawns.EDGE
	return math.max(r[1], -hx), math.max(r[2], -hz), math.min(r[3], hx), math.min(r[4], hz)
end

-- Open world (Logic/GroundSpawns): `groundOk` for any point of a region map, with its own road clearance (studs past
-- a road's edge; an ambush waits close to its road).
function AreaSpawns.placeOk(map: AreaTypes.MapAreas, x: number, z: number, road: number?): boolean
	local def = Areas.groundAt(map, x, z)
	return not AreaSpawns.nearRoad(def.roads, x, z, road or AreaSpawns.ROAD_CLEARANCE)
		and not inCircles(def.lakes, x, z, AreaSpawns.WATER_CLEARANCE)
		and not inCircles(def.avoid, x, z, 0)
		and not inCircles(def.peace or {}, x, z, 0)
		and not inCircles(caveCircles(def), x, z, 0)
		and not inCircles(AreaSpawns.reservedCircles(def), x, z, 0)
		and not AreaSpawns.nearStream(def.streams, x, z, AreaSpawns.STREAM_CLEARANCE)
		and MapTerrain.walkable(def.map, x, z, AreaSpawns.CLIFF_CLEARANCE)
end

-- 2026-12-09 (owner: groups always come back on the same spots with the same sizes): every time a group of an area
-- spawns, the server rolls a fresh place anywhere in its area (the same ground rules as the generated points, at least
-- `gap` studs from the points in `taken`), a fresh size (the area profile's weights) and fresh members. The generated
-- point stays the fallback (and what the map, contracts and events read). nil when no place was found in `tries`.
function AreaSpawns.randomSpot(
	map: AreaTypes.MapAreas,
	area: AreaTypes.Area,
	size: { x: number, z: number },
	rng: Rng.Rng,
	taken: { { number } },
	gap: number,
	tries: number?,
	box: { number }? -- the rolled part of the area (x1, z1, x2, z2); nil = all of it
): (number?, number?)
	local def = Areas.groundOf(map, area)
	local circles = circlesOf(def)
	local x1, z1, x2, z2 = AreaSpawns.frame(def, area, size)
	if box then
		x1, z1, x2, z2 = math.max(x1, box[1]), math.max(z1, box[2]), math.min(x2, box[3]), math.min(z2, box[4])
	end
	if x1 >= x2 or z1 >= z2 then
		return nil, nil
	end
	for _ = 1, tries or 30 do
		local x, z = rng:float(x1, x2), rng:float(z1, z2)
		if farFrom(taken, x, z, gap) and groundOk(def, circles[1], circles[2], x, z) then
			return x, z
		end
	end
	return nil, nil
end

-- exp-bor (2026-12-17, Logic/PackMove): whether a moving pack of the area may walk through a map-relative point: the
-- group rules without the roads (a patrol crosses them: a fight on the way, PLAN §11), on dry walkable ground.
function AreaSpawns.patrolOk(map: AreaTypes.MapAreas, x: number, z: number): boolean
	local def = Areas.groundAt(map, x, z)
	local circles = circlesOf(def)
	return not inCircles(def.lakes, x, z, AreaSpawns.WATER_CLEARANCE)
		and not inCircles(def.avoid, x, z, 0)
		and not inCircles(def.peace or {}, x, z, 0)
		and not inCircles(circles[1], x, z, 0)
		and not inCircles(circles[2], x, z, 0)
		and not AreaSpawns.nearStream(def.streams, x, z, AreaSpawns.STREAM_CLEARANCE / 2)
		and MapTerrain.walkable(def.map, x, z, 4)
end

-- A fresh group of an area: its size from the profile's weights (GROUP_SIZE_WEIGHTS without one) and its members
-- mixed from the area's kinds (the first is the main kind, the others repeat it 65 % of the time).
-- Open world (Logic/GroundSpawns): `sizes` replaces the profile's size weights, `kind` makes every member that kind.
function AreaSpawns.rollGroup(
	area: AreaTypes.Area,
	rng: Rng.Rng,
	weights: { [string]: number }?,
	sizes: { [number]: number }?,
	kind: string?
): { string }
	local profile = AreaProfiles.get(area.profile)
	local count =
		rng:weighted(sizes or if profile then profile.sizeWeights else AreaSpawns.GROUP_SIZE_WEIGHTS) :: number
	if kind then
		return table.create(count, kind)
	end
	return members(area.kinds, count, rng, weights)
end

-- 2026-12-09: the extra groups the server adds to `count` generated ones (AreaSpawns.EXTRA_GROUPS, rounded up).
function AreaSpawns.extraGroups(count: number): number
	return math.ceil(count * AreaSpawns.EXTRA_GROUPS)
end

-- A fresh roll of a cave group's members (same size weights, the cave's normal kinds).
function AreaSpawns.rollCaveGroup(kinds: { string }, rng: Rng.Rng, weights: { [string]: number }?): { string }
	return members(kinds, rng:weighted(AreaSpawns.GROUP_SIZE_WEIGHTS), rng, weights)
end

-- Groups of a region map.
function AreaSpawns.region(def: AreaTypes.MapAreas, size: { x: number, z: number }): { Spawner }
	local spawners: { Spawner } = {}
	local placed: { { number } } = {}
	for _, area in def.areas do
		if area.party then
			continue -- 2026-12-25: AreaSpawns.partyGround places its groups
		end
		local seed = if area.roll then `{area.id}#{area.roll}` else area.id
		local rng = Rng.new(seedOf(seed))
		local profile = AreaProfiles.get(area.profile)
		local profileRng = Rng.new(seedOf(`{seed}#profile`))
		local ground = Areas.groundOf(def, area)
		local caves, lairs = circlesOf(ground)[1], circlesOf(ground)[2] -- S149b: hideouts and the world boss's arena
		local x1, z1, x2, z2 = AreaSpawns.frame(ground, area, size)
		local made = 0
		local tries = 0
		while made < area.groups and tries < area.groups * 60 do
			tries += 1
			Steps.pause()
			local x, z = rng:float(x1, x2), rng:float(z1, z2)
			local ok = farFrom(placed, x, z, AreaSpawns.MIN_GROUP_DISTANCE) and groundOk(ground, caves, lairs, x, z)
			if ok then
				made += 1
				local u = rng:next()
				local count = weightedAt(AreaSpawns.GROUP_SIZE_WEIGHTS, u)
				local kinds = members(area.kinds, count, rng)
				if profile then
					-- The layout generator keeps its sequence: the profile reads the same roll on its weights,
					-- drops members from the end or adds some from its own generator.
					count = weightedAt(profile.sizeWeights, u)
					local main = kinds[1]
					while #kinds > count do
						table.remove(kinds)
					end
					while #kinds < count do
						local more = #area.kinds > 1 and not profileRng:chance(0.65)
						table.insert(kinds, if more then profileRng:pick(area.kinds) else main)
					end
				end
				table.insert(placed, { x, z })
				table.insert(spawners, {
					id = `{area.id}_{made}`,
					monster = kinds[1],
					members = kinds,
					variant = "normal",
					level = AreaSpawns.levelAt(def, area, kinds, x, z),
					position = {
						x = math.floor(x + 0.5),
						y = math.floor((MapTerrain.height(def.map, x, z) or 0) + 0.5),
						z = math.floor(z + 0.5),
					},
					radius = rng:int(5, 8),
					count = count,
					respawn = if profile then profile.respawn else AreaSpawns.RESPAWN,
					areaId = area.id,
				})
			end
		end
	end
	return spawners
end

-- S134i: the circles the area groups (and the events' points, arrivals) keep out of: every hideout of the map, its
-- radius plus LAIR_CLEARANCE.
function AreaSpawns.lairCircles(def: AreaTypes.MapAreas): { AreaTypes.Circle }
	local out: { AreaTypes.Circle } = {}
	for _, lair in (def.lairs or {}) :: { AreaTypes.Lair } do
		table.insert(out, { x = lair.x, z = lair.z, r = lair.r + AreaSpawns.LAIR_CLEARANCE })
	end
	return out
end

-- S149b: the reserved places of a map: its hideouts (lairCircles) and the world boss's arena when the boss wakes on
-- this map (the spot's radius plus LAIR_CLEARANCE). The one list the area groups, the arrivals (Logic/AreaArrival),
-- the events' points (they are area spawner points) and Auto Hunt (reservedAt) keep out of.
function AreaSpawns.reservedCircles(def: AreaTypes.MapAreas): { AreaTypes.Circle }
	local out = AreaSpawns.lairCircles(def)
	if def.map == WorldBossData.map then
		for _, spot in WorldBossData.spots do
			table.insert(out, { x = spot.x, z = spot.z, r = spot.r + AreaSpawns.LAIR_CLEARANCE })
		end
	end
	-- 2026-12-25: the courtyards of the party grounds
	for _, area in def.areas do
		for _, c in (if area.party then area.party.courtyards else {}) :: { AreaTypes.Courtyard } do
			table.insert(out, { x = c.x, z = c.z, r = c.r + AreaSpawns.LAIR_CLEARANCE })
		end
	end
	-- 2026-12-23: the elites' places in the camps: their free circle alone (the camp's own groups stand beside it)
	for _, place in WorldModels.elites(def.map) do
		if place.variant == "elite" then
			table.insert(out, { x = place.x, z = place.z, r = place.r })
		end
	end
	return out
end

-- 2026-12-23: the Elites with a place of their own in a monster camp (Data/WorldModels camp.elite, variant "elite"), one
-- per camp: `{placement}_elite`, one Elite of the camp's kind standing at its post, at the top of its area's levels, back
-- like every Elite (Combat.eliteRespawn). Its Elite II
-- ("elite2") is the area's hideout (AreaSpawns.lair), not a spawner more.
function AreaSpawns.placeElites(def: AreaTypes.MapAreas): { Spawner }
	local out: { Spawner } = {}
	for _, place in WorldModels.elites(def.map) do
		if place.variant ~= "elite" then
			continue
		end
		for _, area in def.areas do
			if area.id == place.area then
				local top = levelRange(area.lv, { place.kind }).max
				local x, z = math.floor(place.x + 0.5), math.floor(place.z + 0.5)
				table.insert(out, {
					id = `{place.placement}_elite`,
					monster = place.kind,
					members = { place.kind },
					variant = "elite",
					level = { min = top, max = top },
					position = { x = x, y = math.floor((MapTerrain.height(def.map, x, z) or 0) + 0.5), z = z },
					radius = 3,
					count = 1,
					respawn = AreaSpawns.ELITE_RESPAWN,
					areaId = area.id,
					post = true,
				})
			end
		end
	end
	return out
end

-- S149b: whether a map-relative point lies in a reserved place of the map (a hideout's own circle, or the world boss's
-- arena as in reservedCircles: the spot's radius plus LAIR_CLEARANCE; both grown by `extra` studs).
function AreaSpawns.reservedAt(def: AreaTypes.MapAreas?, x: number, z: number, extra: number?): boolean
	if AreaSpawns.lairAt(def, x, z, extra) then
		return true
	end
	if def and def.map == WorldBossData.map then
		for _, spot in WorldBossData.spots do
			local r = spot.r + AreaSpawns.LAIR_CLEARANCE + (extra or 0)
			if (x - spot.x) ^ 2 + (z - spot.z) ^ 2 < r * r then
				return true
			end
		end
	end
	return false
end

-- S134i: whether a map-relative point lies in a hideout of the map (its circle grown by `extra` studs).
function AreaSpawns.lairAt(def: AreaTypes.MapAreas?, x: number, z: number, extra: number?): AreaTypes.Lair?
	for _, lair in (if def then def.lairs or {} else {}) :: { AreaTypes.Lair } do
		local r = lair.r + (extra or 0)
		if (x - lair.x) ^ 2 + (z - lair.z) ^ 2 < r * r then
			return lair
		end
	end
	return nil
end

-- S134i: spawners of one Elite II hideout (seed = its id): the Elite II in the middle (`{id}_elite2`, no `choices`,
-- one level: the top of `lv` within its kind's range, respawn elite2Respawn(lv[2]) x Combat.lairElite2RespawnMul), then `guardGroups` groups of 1-3 of the guard kinds
-- (`{id}_guard_{n}`) on a ring 0.55-0.9 r around it, LAIR_GUARD_GAP from the Elite II and from each other, with the
-- area respawn. Levels from `lv` as the area groups (levelRange); every spawner carries `areaId` = `lair` = the id.
function AreaSpawns.lair(mapId: string, lair: AreaTypes.Lair): { Spawner }
	local rng = Rng.new(seedOf(lair.id))
	local range = { lair.lv[1], lair.lv[2] }
	local spawners: { Spawner } = {}
	-- the Elite II on one level: the top of `lv` narrowed to its kind's range (the guards take the whole range)
	local top = levelRange(range, { lair.elite2 }).max
	local function at(x: number, z: number): { x: number, y: number, z: number }
		return {
			x = math.floor(x + 0.5),
			y = math.floor((MapTerrain.height(mapId, x, z) or 0) + 0.5),
			z = math.floor(z + 0.5),
		}
	end
	table.insert(spawners, {
		id = `{lair.id}_elite2`,
		monster = lair.elite2,
		members = { lair.elite2 },
		variant = "elite2",
		level = { min = top, max = top },
		position = at(lair.x, lair.z),
		radius = 3,
		count = 1,
		respawn = AreaSpawns.elite2Respawn(range[2], Combat.lairElite2RespawnMul),
		areaId = lair.id,
		lair = lair.id,
	})
	local placed: { { number } } = { { lair.x, lair.z } }
	local start = rng:float(0, math.pi * 2)
	local inner = math.max(0.55 * lair.r, AreaSpawns.LAIR_GUARD_GAP)
	local outer = math.max(inner, 0.9 * lair.r)
	for n = 1, lair.guardGroups do
		-- the first try apart from the others on gentle, dry ground (as the area groups, CLIFF_CLEARANCE), else the
		-- first one apart from the others
		local x, z, fallback = lair.x, lair.z, nil :: { number }?
		for _ = 1, 40 do
			local angle = start + (n - 1) * 2 * math.pi / lair.guardGroups + rng:float(-0.35, 0.35)
			local d = rng:float(inner, outer)
			local px, pz = lair.x + math.cos(angle) * d, lair.z + math.sin(angle) * d
			if farFrom(placed, px, pz, AreaSpawns.LAIR_GUARD_GAP) then
				fallback = fallback or { px, pz }
				if MapTerrain.walkable(mapId, px, pz, AreaSpawns.CLIFF_CLEARANCE) then
					fallback = { px, pz }
					break
				end
			end
		end
		if fallback then
			x, z = fallback[1], fallback[2]
		end
		table.insert(placed, { x, z })
		local count = rng:weighted(AreaSpawns.LAIR_GUARD_WEIGHTS)
		local kinds = members(lair.guards, count, rng)
		table.insert(spawners, {
			id = `{lair.id}_guard_{n}`,
			monster = kinds[1],
			members = kinds,
			variant = "normal",
			level = levelRange(range, kinds),
			position = at(x, z),
			radius = 3,
			count = count,
			respawn = AreaSpawns.RESPAWN,
			areaId = lair.id,
			lair = lair.id,
		})
	end
	return spawners
end

-- S134i: the spawners of every hideout of a region map, in data order.
function AreaSpawns.lairs(def: AreaTypes.MapAreas): { Spawner }
	local out: { Spawner } = {}
	for _, lair in (def.lairs or {}) :: { AreaTypes.Lair } do
		for _, s in AreaSpawns.lair(def.map, lair) do
			table.insert(out, s)
		end
	end
	return out
end

-- 2026-12-25: the spawners of a party hunting ground (Areas.Party), empty for any other area: the groups of every
-- courtyard (`{area}_c{courtyard}_{n}`, whole and fixed: `lair` keeps the server from rolling, copying or dividing them),
-- one in its middle or several on a ring PartyGrounds.GAP apart, turned until all stand on walkable ground; then the
-- Elite (`{area}_elite`, court 0) on the area's top level, whose coming Logic/PartyGround decides.
function AreaSpawns.partyGround(mapId: string, area: AreaTypes.Area): { Spawner }
	local party = area.party
	local out: { Spawner } = {}
	if not party then
		return out
	end
	local profile = AreaProfiles.PARTY
	local function add(id: string, kinds: { string }, court: number, x: number, z: number, floor: number?)
		local elite = court == 0
		local level = levelRange(area.lv, kinds)
		table.insert(out, {
			id = id,
			monster = kinds[1],
			members = kinds,
			variant = if elite then "elite" else "normal",
			level = if elite then { min = level.max, max = level.max } else level,
			position = {
				x = math.floor(x + 0.5),
				y = math.floor((floor or MapTerrain.height(mapId, x, z) or 0) + 0.5),
				z = math.floor(z + 0.5),
			},
			under = if floor then true else nil, -- off the map's height function (MonsterService asks the floor itself)
			radius = 3,
			count = #kinds,
			respawn = if elite then { min = 0, max = 0 } else profile.respawn,
			areaId = area.id,
			lair = area.id,
			court = court,
			healer = if elite then nil else party.roles.healer,
		})
	end
	local rng = Rng.new(seedOf(area.id))
	local placed: { { number } } = {} -- the earlier courtyards' groups
	for index, yard in party.courtyards do
		local ring = if yard.groups > 1 then PartyGrounds.GAP / (2 * math.sin(math.pi / yard.groups)) else 0
		local function at(n: number, turn: number): (number, number)
			local angle = turn + n * 2 * math.pi / yard.groups
			return yard.x + math.cos(angle) * ring, yard.z + math.sin(angle) * ring
		end
		local turn = rng:float(0, math.pi * 2)
		for try = 0, 23 do
			local ok = true
			for n = 1, yard.groups do
				local x, z = at(n, turn + try * math.pi / 12)
				ok = ok
					and farFrom(placed, x, z, PartyGrounds.GAP)
					and MapTerrain.walkable(mapId, x, z, AreaSpawns.CLIFF_CLEARANCE)
			end
			if ok then
				turn += try * math.pi / 12
				break
			end
		end
		for n = 1, yard.groups do
			local kinds: { string } = {}
			for _, role in PartyGrounds.GROUPS[#out % #PartyGrounds.GROUPS + 1] do
				table.insert(kinds, (party.roles :: any)[role])
			end
			local x, z = at(n, turn)
			add(`{area.id}_c{index}_{n}`, kinds, index, x, z)
		end
		for n = 1, yard.groups do
			table.insert(placed, { at(n, turn) })
		end
	end
	add(`{area.id}_elite`, { party.elite.kind }, 0, party.elite.x, party.elite.z, party.elite.floor)
	return out
end

-- 2026-12-25: the spawners of every party hunting ground of a region map, in data order.
function AreaSpawns.partyGrounds(def: AreaTypes.MapAreas): { Spawner }
	local out: { Spawner } = {}
	for _, area in def.areas do
		for _, s in AreaSpawns.partyGround(def.map, area) do
			table.insert(out, s)
		end
	end
	return out
end

-- Room plan of a cave: listed rooms (boss caves) or the generated plan, as drawn (S134h: Logic/CavePlan, scaled).
function AreaSpawns.caveRooms(cave: AreaTypes.Cave): { AreaTypes.Room }
	return CavePlan.rooms(cave)
end

-- Rooms that hold monsters: all but the entrance (and the boss antechamber).
local function fightRooms(cave: AreaTypes.Cave): { AreaTypes.Room }
	local rooms = AreaSpawns.caveRooms(cave)
	local list = {}
	local last = if cave.boss then #rooms - 1 else #rooms
	for i = 2, last do
		table.insert(list, rooms[i])
	end
	return list
end

-- S134h: the rooms of a cave's two Elite IIs: A in the deepest (easternmost) fighting room, B in the fighting room
-- farthest from A (nil with a single fighting room). The map and the minimap mark them ★★ (Logic/CaveRooms): fixed
-- places from the data, never whether the Elite II lives.
function AreaSpawns.elite2Rooms(cave: AreaTypes.Cave): (AreaTypes.Room, AreaTypes.Room?)
	local rooms = fightRooms(cave)
	local deepest = rooms[1]
	for _, room in rooms do
		if room.x > deepest.x then
			deepest = room
		end
	end
	local far, farD = nil :: AreaTypes.Room?, -1
	for _, room in rooms do
		local d = (room.x - deepest.x) ^ 2 + (room.z - deepest.z) ^ 2
		if room ~= deepest and d > farD then
			far, farD = room, d
		end
	end
	return deepest, far
end

-- 2026-12-09: a fresh place for a normal group of a cave: a random fighting room, anywhere in its spawn area (0.65 r,
-- as the generated groups), `gap` studs from the points in `taken`. nil when none was found.
function AreaSpawns.randomCaveSpot(
	cave: AreaTypes.Cave,
	rng: Rng.Rng,
	taken: { { number } },
	gap: number
): (number?, number?)
	local rooms = fightRooms(cave)
	if #rooms == 0 then
		return nil, nil
	end
	for _ = 1, 30 do
		local room = rooms[rng:int(1, #rooms)]
		local angle = rng:float(0, math.pi * 2)
		local distance = math.sqrt(rng:next()) * room.r * 0.65
		local x, z = room.x + math.cos(angle) * distance, room.z + math.sin(angle) * distance
		if farFrom(taken, x, z, gap) and MapTerrain.height(cave.id, x, z) ~= nil then
			return x, z
		end
	end
	return nil, nil
end

-- 2026-12-24: studs an Elite (II) group of a cave keeps from every tunnel's mouth: how far its members stand and stroll
-- from its middle, how far they rush a player from, and DOOR_MARGIN.
function AreaSpawns.doorDistance(spawner: Spawner): number
	local variant = spawner.variant or "normal"
	local kinds: { string } = spawner.members or { spawner.monster }
	local rush = 0
	for _, kind in kinds do
		local def = Monsters.get(kind)
		if def then
			local base = (Combat.variants :: any)[variant].aggroRange
			rush = math.max(rush, MonsterMind.aggroRange(kind, def.family, spawner.level.max, variant, base))
		end
	end
	local spacing = GroupSpots.spacing(GroupSpots.largest(kinds, variant))
	return GroupSpots.radius(#kinds, spacing) + GroupSpots.WANDER + rush + AreaSpawns.DOOR_MARGIN
end

-- Moves an Elite (II) group that would rush a player on the threshold of its room to the nearest place of the room far
-- enough from every mouth (doorDistance) and from the other groups; it stays when the room has none.
local function clearDoors(cave: AreaTypes.Cave, room: AreaTypes.Room, spawner: Spawner, taken: { { number } })
	local doors = CavePlan.doors(cave, room)
	local need = AreaSpawns.doorDistance(spawner)
	local at = spawner.position
	if farFrom(doors, at.x, at.z, need) then
		return
	end
	local reach = math.floor(room.r * 0.65)
	local bestX, bestZ, best = nil :: number?, nil :: number?, math.huge
	for dx = -reach, reach do
		for dz = -reach, reach do
			local x, z = math.floor(room.x + 0.5) + dx, math.floor(room.z + 0.5) + dz
			local d = (x - at.x) ^ 2 + (z - at.z) ^ 2
			if
				d < best
				and dx * dx + dz * dz <= reach * reach
				and farFrom(doors, x, z, need)
				and farFrom(taken, x, z, AreaSpawns.MIN_CAVE_GROUP_DISTANCE)
				and MapTerrain.walkable(cave.id, x, z, 4)
			then
				bestX, bestZ, best = x, z, d
			end
		end
	end
	if bestX and bestZ then
		local y = math.floor((MapTerrain.height(cave.id, bestX, bestZ) or at.y) + 0.5)
		spawner.position = { x = bestX, y = y, z = bestZ }
	end
end

-- `opts.pairChance` (tests only) replaces the region's chance that an Elite group is a pair.
function AreaSpawns.cave(cave: AreaTypes.Cave, opts: { pairChance: number? }?): { Spawner }
	local rng = Rng.new(seedOf(cave.id))
	-- S87 (balance plan D5): pair chance per region (LevelCurves.elitePairChance; 0.5 everywhere until S91-S94)
	local pairChance = if opts and opts.pairChance then opts.pairChance else LevelCurves.elitePairChance(cave.region)
	local spawners: { Spawner } = {}
	local placed: { { number } } = {}
	local homes: { [string]: AreaTypes.Room } = {}
	local rooms = fightRooms(cave)
	local range = { cave.levels[1], cave.levels[2] }

	local function pointIn(room: AreaTypes.Room): (number?, number?)
		for _ = 1, 40 do
			local angle = rng:float(0, math.pi * 2)
			local distance = math.sqrt(rng:next()) * room.r * 0.65
			local x, z = room.x + math.cos(angle) * distance, room.z + math.sin(angle) * distance
			if farFrom(placed, x, z, AreaSpawns.MIN_CAVE_GROUP_DISTANCE) then
				return x, z
			end
		end
		return nil, nil
	end

	local function add(id: string, variant: any, kinds: { string }, room: AreaTypes.Room, respawn: any)
		local x, z = pointIn(room)
		if not x or not z then
			return
		end
		table.insert(placed, { x, z })
		local spawner: Spawner = {
			id = `{cave.id}_{id}`,
			monster = kinds[1],
			members = kinds,
			variant = variant,
			level = levelRange(range, kinds),
			-- S48: on the cave engine the floor under the spawner (x/z unchanged)
			position = {
				x = math.floor(x + 0.5),
				y = math.floor((MapTerrain.height(cave.id, math.floor(x + 0.5), math.floor(z + 0.5)) or 0) + 0.5),
				z = math.floor(z + 0.5),
			},
			radius = if variant == "elite2" then 4 else rng:int(5, 7),
			count = #kinds,
			respawn = respawn,
			areaId = cave.id,
		}
		table.insert(spawners, spawner)
		homes[spawner.id] = room
	end

	-- Elite II A in the deepest (easternmost) room (S134h: a fixed kind, no `choices`).
	local deepest, far = AreaSpawns.elite2Rooms(cave)
	local elite2Respawn = AreaSpawns.elite2Respawn(range[2])
	add("elite2", "elite2", { cave.elite2[1] }, deepest, elite2Respawn)

	-- Elite groups, alternating the two kinds, spread over the rooms.
	for i = 1, cave.eliteGroups do
		local kind = cave.elites[(i - 1) % #cave.elites + 1]
		local count = if rng:chance(pairChance) then 2 else 1
		local kinds = table.create(count, kind)
		add(`elite_{i}`, "elite", kinds, rooms[(i - 1) % #rooms + 1], AreaSpawns.ELITE_RESPAWN)
	end

	-- Normal groups: two per room (one in small rooms; S134h: three in the big rooms of the bigger caves).
	local n = 0
	for _, room in rooms do
		local per = if room.r >= AreaSpawns.THREE_GROUPS_RADIUS then 3 elseif room.r >= 45 then 2 else 1
		for _ = 1, per do
			n += 1
			local count = rng:weighted(AreaSpawns.GROUP_SIZE_WEIGHTS)
			add(`group_{n}`, "normal", members(cave.normal, count, rng), room, AreaSpawns.RESPAWN)
		end
	end

	-- S134h: Elite II B (the cave's second kind) in the fighting room farthest from A, on its own spawner and respawn;
	-- placed last so that its rolls never move the other spawners.
	if cave.elite2[2] and far then
		add("elite2b", "elite2", { cave.elite2[2] }, far, elite2Respawn)
	end
	-- Audit "Jaskinie" P5 (2026-12-15): `extraGroups` more normal groups in the thinnest caves (about 0.35-0.45 normal
	-- monsters per 1000 studs² of fighting rooms everywhere), one per room from the biggest; placed after everything
	-- else so that no other spawner moves. A negative value takes the last normal groups away (the densest cave).
	local cut = -math.min(0, cave.extraGroups or 0)
	for i = #spawners, 1, -1 do
		if cut == 0 then
			break
		end
		if spawners[i].variant == "normal" then
			table.remove(spawners, i)
			cut -= 1
		end
	end
	if (cave.extraGroups or 0) > 0 then
		local bySize = table.clone(rooms)
		table.sort(bySize, function(a, b)
			return a.r > b.r
		end)
		for i = 1, cave.extraGroups :: number do
			n += 1
			local count = rng:weighted(AreaSpawns.GROUP_SIZE_WEIGHTS)
			local room = bySize[(i - 1) % #bySize + 1]
			add(`group_{n}`, "normal", members(cave.normal, count, rng), room, AreaSpawns.RESPAWN)
		end
	end
	-- 2026-12-24: last, so that no roll changes: Elites off the rooms' doors
	for _, spawner in spawners do
		if spawner.variant == "elite" or spawner.variant == "elite2" then
			local taken: { { number } } = {}
			for _, other in spawners do
				if other ~= spawner then
					table.insert(taken, { other.position.x, other.position.z })
				end
			end
			clearDoors(cave, homes[spawner.id], spawner, taken)
		end
	end
	return spawners
end

-- S134k: the share of every monster kind among the normal members of an area's groups (the spawners of `spawners`
-- with `areaId` and variant "normal"; hideout groups carry the hideout id). Empty when the area has no group.
-- (2026-12-25: an area with `mix` has those shares.)
function AreaSpawns.kindShares(spawners: { Spawner }, areaId: string): { [string]: number }
	local own = Areas.areaById(areaId)
	if own and own.mix then
		return own.mix
	end
	local counts: { [string]: number } = {}
	local total = 0
	for _, spawner in spawners do
		if spawner.areaId == areaId and spawner.variant == "normal" then
			for i = 1, spawner.count do
				local kind = if spawner.members then spawner.members[i] or spawner.monster else spawner.monster
				counts[kind] = (counts[kind] or 0) + 1
				total += 1
			end
		end
	end
	local out: { [string]: number } = {}
	for kind, n in counts do
		out[kind] = n / total
	end
	return out
end

return AreaSpawns
