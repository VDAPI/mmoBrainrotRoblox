--!strict
-- Packs and patrols that walk their hunting ground (docs/zespol/swiat/PLAN.md §11, owner 2026-12-15: "2-4 groups of
-- 4-8 per hunting ground, packs and patrols move along their routes"). Generic for every region map: the region's
-- data (Data/Packs/<map>) says how many packs an area has, of which kinds and sizes, how far and how fast they walk;
-- this module plans each pack's home and its looped route on the map's ground and gives MonsterService the pure
-- stepping along it (Data/Spawns appends the pack spawners). Pure (Lune), deterministic (seed = area id + pack
-- number).
--
--   * home: a point of the area where a group may stand (AreaSpawns' ground rules: off roads, water, streams, the
--     avoid circles, cave mouths and reserved places, on gentle dry ground; 2026-12-17: AreaArrival.GROUP_CLEARANCE
--     from every area's arrival point, as the area groups), `reach` / 2 from the other packs' homes,
--   * route: `points` rest points on a ring of 0.35-1 x `reach` round the home (the same ground rules, inside the
--     area), visited in angle order and closed into a loop; every leg is walked in samples (no water, stream or avoid
--     circle on the way, no rise steeper than LEG_SLOPE along or across it; roads may be crossed: a pack crossing the
--     road is the meeting on the way, §11),
--   * stepping (`advance`): `speed` studs per second along the loop, a rest of `pause` seconds at every rest point,
--   * formation (`slot`): the members round the pack's centre on a sunflower spiral `spacing` apart.

local AreaArrival = require("./AreaArrival")
local AreaSpawns = require("./AreaSpawns")
local AreaTypes = require("../Data/Areas/Types")
local Areas = require("../Data/Areas")
local MapTerrain = require("./MapTerrain")
local PackTypes = require("../Data/Packs/Types")
local Rng = require("./Rng")
local SpawnTypes = require("../Data/Spawns/Types")
local Steps = require("./Steps")

local FrostPacks = {}

export type PackDef = PackTypes.PackDef
export type RegionPacks = PackTypes.RegionPacks

export type Route = {
	home: { number }, -- { x, z } map-relative
	points: { { number } }, -- rest points { x, z }, map-relative, a closed loop (the last leads back to the first)
	length: number, -- studs round the loop
}

-- Where a walking pack is: `s` studs along its loop, resting until `wait` (seconds of the caller's clock).
export type State = { s: number, wait: number }

FrostPacks.LEG_STEP = 6 -- studs between the samples of a leg
FrostPacks.LEG_SLOPE = 0.6 -- the steepest rise per stud between two samples of a leg (about 31 degrees)
FrostPacks.HOME_TRIES = 400
FrostPacks.POINT_TRIES = 30

type Ground = {
	rest: (x: number, z: number) -> boolean,
	pass: (x: number, z: number) -> boolean,
	height: (x: number, z: number) -> number,
}

local function inCircles(circles: { AreaTypes.Circle }, x: number, z: number, extra: number): boolean
	for _, c in circles do
		if (x - c.x) ^ 2 + (z - c.z) ^ 2 < (c.r + extra) ^ 2 then
			return true
		end
	end
	return false
end

-- The ground rules of a map: `rest` = where a group may stand (AreaSpawns' rules for its generated groups), `pass` =
-- where a walking pack may tread (roads allowed; no cliff, water, stream, building or cave mouth).
function FrostPacks.ground(def: AreaTypes.MapAreas): Ground
	local caves: { AreaTypes.Circle } = {}
	for _, entrance in def.caves do
		table.insert(caves, { x = entrance.x, z = entrance.z, r = AreaSpawns.CAVE_CLEARANCE })
	end
	local reserved = AreaSpawns.reservedCircles(def)
	-- 2026-12-17 (the one world is the only layout): the packs stay clear of the arrivals like the area groups
	local arrivals: { AreaTypes.Circle } = {}
	for _, area in def.areas do
		local a = area.arrive
		if a then
			table.insert(arrivals, { x = a.x, z = a.z, r = AreaArrival.GROUP_CLEARANCE })
		end
	end
	local function common(x: number, z: number): boolean
		return not inCircles(def.lakes, x, z, AreaSpawns.WATER_CLEARANCE * 0.5)
			and not inCircles(def.avoid, x, z, 0)
			and not inCircles(def.peace or {}, x, z, 0)
			and not inCircles(caves, x, z, 0)
			and not inCircles(reserved, x, z, 0)
	end
	return {
		rest = function(x: number, z: number): boolean
			return common(x, z)
				and not inCircles(arrivals, x, z, 0)
				and not AreaSpawns.nearRoad(def.roads, x, z, AreaSpawns.ROAD_CLEARANCE)
				and not inCircles(def.lakes, x, z, AreaSpawns.WATER_CLEARANCE)
				and not AreaSpawns.nearStream(def.streams, x, z, AreaSpawns.STREAM_CLEARANCE)
				and MapTerrain.walkable(def.map, x, z, AreaSpawns.CLIFF_CLEARANCE)
		end,
		pass = function(x: number, z: number): boolean
			return common(x, z)
				and not AreaSpawns.nearStream(def.streams, x, z, 2)
				and MapTerrain.water(def.map, x, z) == nil
		end,
		height = function(x: number, z: number): number
			return MapTerrain.height(def.map, x, z) or 0
		end,
	}
end

-- Whether every sample of the leg from a to b may be walked: no sample on forbidden ground, no rise between two
-- samples (and across the leg at each) steeper than LEG_SLOPE.
local function legOk(g: Ground, ax: number, az: number, bx: number, bz: number): boolean
	local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	local n = math.max(1, math.ceil(len / FrostPacks.LEG_STEP))
	local step = len / n
	local limit = FrostPacks.LEG_SLOPE * step
	local ux, uz = if len > 0 then (bx - ax) / len else 0, if len > 0 then (bz - az) / len else 0
	local last = g.height(ax, az)
	for i = 1, n do
		local t = i / n
		local x, z = ax + (bx - ax) * t, az + (bz - az) * t
		if i < n and not g.pass(x, z) then
			return false
		end
		local h = g.height(x, z)
		if math.abs(h - last) > limit then
			return false
		end
		-- across the leg: a pack walks a few studs wide
		local side = FrostPacks.LEG_STEP * 0.5
		if math.abs(g.height(x - uz * side, z + ux * side) - g.height(x + uz * side, z - ux * side)) > limit then
			return false
		end
		last = h
	end
	return true
end

local function loopLength(points: { { number } }): number
	local total = 0
	for i, p in points do
		local q = points[i % #points + 1]
		total += math.sqrt((q[1] - p[1]) ^ 2 + (q[2] - p[2]) ^ 2)
	end
	return total
end

local function inRect(rect: { number }, x: number, z: number): boolean
	return x >= rect[1] and x <= rect[3] and z >= rect[2] and z <= rect[4]
end

-- The route of one pack: a home `reach` / 2 from `homes` (the earlier packs' homes) and a loop of rest points round
-- it (nil when the area has no room for a home). Up to HOME_PICKS homes are tried for a loop of 2+ points; the best
-- one wins (a home with no rest point round it is a loop of one point: the pack keeps to its home).
FrostPacks.HOME_PICKS = 6
function FrostPacks.route(seed: string, rect: { number }, pack: PackDef, g: Ground, homes: { { number } }): Route?
	local rng = Rng.new(Rng.seedOf(seed))
	local n = math.max(1, math.floor(pack.points))
	local best: Route? = nil
	-- 2026-12-25: a pack with a part of its own in a large ground (Data/Packs `part`) keeps to it
	local part = pack.part
	if part then
		rect = {
			math.max(rect[1], part[1]),
			math.max(rect[2], part[2]),
			math.min(rect[3], part[3]),
			math.min(rect[4], part[4]),
		}
	end
	for _ = 1, FrostPacks.HOME_PICKS do
		local hx, hz = nil :: number?, nil :: number?
		for _ = 1, FrostPacks.HOME_TRIES do
			Steps.pause()
			-- (whole studs, as the pack stands: 2026-12-25, rounded after the checks one stood off the ground's rules)
			local x = math.floor(rng:float(rect[1], rect[3]) + 0.5)
			local z = math.floor(rng:float(rect[2], rect[4]) + 0.5)
			local free = true
			for _, h in homes do
				if (x - h[1]) ^ 2 + (z - h[2]) ^ 2 < (pack.reach * 0.5) ^ 2 then
					free = false
					break
				end
			end
			if free and g.rest(x, z) then
				hx, hz = x, z
				break
			end
		end
		if not hx or not hz then
			break
		end
		local points: { { number } } = {}
		local start = rng:float(0, math.pi * 2)
		for k = 1, if n == 1 then 0 else n do
			for _ = 1, FrostPacks.POINT_TRIES do
				Steps.pause()
				local a = start + (k - 1) * 2 * math.pi / n + rng:float(-0.45, 0.45)
				local d = pack.reach * rng:float(0.35, 1)
				local x, z = math.floor(hx + math.cos(a) * d + 0.5), math.floor(hz + math.sin(a) * d + 0.5)
				local prev = points[#points]
				local fromX, fromZ = if prev then prev[1] else hx, if prev then prev[2] else hz
				if inRect(rect, x, z) and g.rest(x, z) and legOk(g, fromX, fromZ, x, z) then
					table.insert(points, { x, z })
					break
				end
			end
		end
		-- close the loop: drop rest points from the end until the last leg back to the first is walkable
		while #points > 1 do
			local last, first = points[#points], points[1]
			if legOk(g, last[1], last[2], first[1], first[2]) then
				break
			end
			table.remove(points)
		end
		if #points < 2 then
			points = { { hx, hz } }
		end
		local route = { home = { hx, hz }, points = points, length = loopLength(points) }
		if not best or #points > #best.points then
			best = route
		end
		if n == 1 or #points >= math.min(n, 3) then
			break
		end
	end
	return best
end

-- The point `s` studs along a route's loop (wrapped), and the index of the rest point the leg starts at.
function FrostPacks.at(route: Route, s: number): (number, number, number)
	local pts = route.points
	if #pts == 1 or route.length <= 0 then
		return pts[1][1], pts[1][2], 1
	end
	local left = s % route.length
	for i, p in pts do
		local q = pts[i % #pts + 1]
		local len = math.sqrt((q[1] - p[1]) ^ 2 + (q[2] - p[2]) ^ 2)
		if left <= len then
			local t = if len > 0 then left / len else 0
			return p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t, i
		end
		left -= len
	end
	return pts[1][1], pts[1][2], 1
end

-- Arc length of every rest point along the loop (the first at 0).
local function restMarks(route: Route): { number }
	local marks = { 0 }
	local pts = route.points
	local s = 0
	for i = 1, #pts - 1 do
		local p, q = pts[i], pts[i + 1]
		s += math.sqrt((q[1] - p[1]) ^ 2 + (q[2] - p[2]) ^ 2)
		table.insert(marks, s)
	end
	return marks
end

-- One step of a walking pack at clock `now`, `dt` seconds after the last: rests while `state.wait` lies ahead, else
-- walks `speed` x dt studs and stops on the next rest point it reaches, resting `pause` seconds there. Returns
-- whether it moved. A loop of one point never moves.
function FrostPacks.advance(route: Route, state: State, now: number, dt: number, speed: number, pause: number): boolean
	if #route.points < 2 or route.length <= 0 or now < state.wait then
		return false
	end
	local from = state.s % route.length
	local to = from + math.max(0, speed * dt)
	for _, mark in restMarks(route) do
		local m = if mark <= from then mark + route.length else mark
		if m > from and m <= to then
			state.s = m % route.length
			state.wait = now + pause
			return true
		end
	end
	state.s = to % route.length
	return to > from
end

-- Offset (x, z) of member `i` (1-based) of a pack round its centre: a sunflower spiral `spacing` studs apart.
function FrostPacks.slot(i: number, spacing: number): (number, number)
	if i <= 1 then
		return 0, 0
	end
	local a = (i - 1) * 2.39996
	local r = spacing * math.sqrt(i - 1)
	return math.cos(a) * r, math.sin(a) * r
end

-- Members of a fresh pack: a size in `size`, the first of `kinds` picked as the main kind, the others repeat it 65 %
-- of the time (like the area groups, AreaSpawns).
function FrostPacks.members(kinds: { string }, size: { number }, rng: Rng.Rng): { string }
	local count = rng:int(size[1], size[2])
	local main = rng:pick(kinds)
	local list = { main }
	for _ = 2, count do
		table.insert(list, if #kinds > 1 and not rng:chance(0.65) then rng:pick(kinds) else main)
	end
	return list
end

-- Routes of every pack of a region map, area by area in the data's area order (id `{areaId}_pack{k}`). Cached per
-- map data, pack data and size (Data/Spawns and the generator's homes read the same plan).
export type PlannedPack = { id: string, area: AreaTypes.Area, pack: PackDef, route: Route }
local routeCache: { [any]: { [any]: { [string]: { PlannedPack } } } } = {}
function FrostPacks.routes(def: AreaTypes.MapAreas, data: RegionPacks, size: { x: number, z: number }): { PlannedPack }
	local byData = routeCache[def]
	if not byData then
		byData = {}
		routeCache[def] = byData
	end
	local bySize = byData[data]
	if not bySize then
		bySize = {}
		byData[data] = bySize
	end
	local sizeKey = `{size.x}x{size.z}`
	local cached = bySize[sizeKey]
	if cached then
		return cached
	end
	-- 2026-12-25: a ground on a land of the map walks by the land's own roads and waters (Areas.groundOf)
	local grounds: { [AreaTypes.MapAreas]: Ground } = {}
	local out = {}
	local homes: { { number } } = {}
	for _, area in def.areas do
		local packs = data.areas[area.id]
		if not packs then
			continue
		end
		local record = Areas.groundOf(def, area)
		local g = grounds[record] or FrostPacks.ground(record)
		grounds[record] = g
		local rect = { AreaSpawns.frame(record, area, size) }
		for k, pack in packs do
			local id = `{area.id}_pack{k}`
			local route = FrostPacks.route(id, rect, pack, g, homes)
			if route then
				table.insert(homes, route.home)
				table.insert(out, { id = id, area = area, pack = pack, route = route })
			end
		end
	end
	bySize[sizeKey] = out
	return out
end

-- Spawners of every pack of a region map: one per pack, standing on its route's first rest point, its members a
-- deterministic first roll (MonsterService rolls fresh ones on every spawn), `herdRoute` and `herd` for MonsterService.
function FrostPacks.spawners(
	def: AreaTypes.MapAreas,
	data: RegionPacks,
	size: { x: number, z: number }
): { SpawnTypes.Spawner }
	local out: { SpawnTypes.Spawner } = {}
	for _, r in FrostPacks.routes(def, data, size) do
		local rng = Rng.new(Rng.seedOf(`{r.id}#members`))
		local kinds = FrostPacks.members(r.pack.kinds, r.pack.size, rng)
		local first = r.route.points[1]
		table.insert(out, {
			id = r.id,
			monster = kinds[1],
			members = kinds,
			variant = "normal",
			-- (2026-12-25: by the depth on a ground whose levels rise inwards, at the loop's first rest point)
			level = AreaSpawns.levelAt(def, r.area, r.pack.kinds, first[1], first[2]),
			position = {
				x = first[1],
				y = math.floor((MapTerrain.height(def.map, first[1], first[2]) or 0) + 0.5),
				z = first[2],
			},
			radius = math.ceil(data.spacing * 1.5),
			count = #kinds,
			respawn = { min = data.respawn[1], max = data.respawn[2] },
			areaId = r.area.id,
			herdRoute = r.route.points,
			herd = {
				kinds = r.pack.kinds,
				size = r.pack.size,
				speed = data.speed,
				pause = data.pause,
				spacing = data.spacing,
			},
		})
	end
	return out
end

-- 2026-12-25: studs between the place a pack starts at and every group that stands on the map already.
FrostPacks.START_GAP = 40

-- Where a pack's loop starts among `others` ({ x, z } of the groups already standing), so that one shout does not bring
-- two groups: the first rest point START_GAP off all of them, else the one farthest from its nearest. The same loop,
-- begun elsewhere; the first point again when it is far enough.
function FrostPacks.startAt(points: { { number } }, others: { { number } }): number
	local best, bestGap = 1, -1
	for i, p in points do
		local gap = math.huge
		for _, o in others do
			gap = math.min(gap, math.sqrt((p[1] - o[1]) ^ 2 + (p[2] - o[2]) ^ 2))
		end
		if gap >= FrostPacks.START_GAP then
			return i
		end
		if gap > bestGap then
			best, bestGap = i, gap
		end
	end
	return best
end

-- The spawner of a pack with its loop begun off `others` (see startAt); itself when nothing changes.
function FrostPacks.apart(
	def: AreaTypes.MapAreas,
	spawner: SpawnTypes.Spawner,
	others: { { number } }
): SpawnTypes.Spawner
	local points = spawner.herdRoute
	local area = Areas.areaById(spawner.areaId or "")
	local herd = spawner.herd
	if not points or not area or not herd then
		return spawner
	end
	local start = FrostPacks.startAt(points, others)
	if start == 1 then
		return spawner
	end
	local turned = {}
	for i = 0, #points - 1 do
		table.insert(turned, points[(start - 1 + i) % #points + 1])
	end
	local x, z = turned[1][1], turned[1][2]
	local out = table.clone(spawner)
	out.herdRoute = turned
	out.level = AreaSpawns.levelAt(def, area, herd.kinds, x, z)
	out.position = { x = x, y = math.floor((MapTerrain.height(def.map, x, z) or 0) + 0.5), z = z }
	return out
end

-- A route as MonsterService keeps it (from a spawner's `herdRoute` points).
function FrostPacks.fromPoints(points: { { number } }): Route
	return { home = points[1], points = points, length = loopLength(points) }
end

return FrostPacks
