--!strict
-- Packs and patrols of the hunting grounds (docs/zespol/swiat/PLAN.md §10-§11, owner 2026-12-15: "every hunting
-- ground is the home of its monsters"; 2-4 groups of 4-8 per place, ~1.5-2x the monsters, packs and patrols move).
-- Generic for every region: a region generator plans its grounds' HOMES (a camp, a den, a nest: the place a pack
-- rests at, dressed by the generator) and PATROL ROUTES (loops through the homes), `WorldGen` hands the plan out
-- (`packPlan`), and MonsterService, with the open world layout on (Data/WorldLayout), runs an area's `packs`
-- (Data/Areas Area.packs: the balance numbers) as home packs and patrols instead of its roaming groups. Pure: no
-- Roblox API, randomness only through Logic/Rng.
--
--   * `loop`   : a planner's helper, a closed route through stop points (ordered round their middle, every leg
--                sampled by the planner's ground check, a detour or a dropped stop where a leg fails),
--   * `specs`  : the packs of an area from its numbers and the plan (home packs round-robin over the homes, patrols
--                spread over the routes and their waypoints),
--   * `roll`   : the members of one spawn of a pack (size in the area's range, the home's kind leads),
--   * `slot`, `path`, `nearest`: where a member walks in the column and which waypoint it joins at.

local AreaTypes = require("../Data/Areas/Types")
local Rng = require("./Rng")
local Steps = require("./Steps")

local AshenPatrol = {}

-- A pack's resting place: `theme` = the generator's dressing, `kind` = the monster kind that leads its pack (nil =
-- any of the area's kinds), `r` = the free middle the pack stands in (no dressing there).
-- R08 `door`: a monster camp's home (Data/WorldModels camp): its patrol stop, before the camp's gate
export type Home = {
	id: string,
	area: string,
	theme: string,
	kind: string?,
	x: number,
	z: number,
	r: number,
	door: { number }?,
}
-- A closed patrol loop (map-relative points { x, z }); `stops[i]` true = the patrol rests there (by a home).
export type Route = { area: string, points: { { number } }, stops: { boolean } }
export type Plan = { homes: { Home }, routes: { Route } }
-- One pack of an area: at a home, or walking a route from waypoint `start`.
export type Spec = { id: string, area: string, home: Home?, route: Route?, start: number }

AshenPatrol.PACK_RADIUS = 8 -- studs round its point a pack's members spawn in
AshenPatrol.LEG_MAX = 40 -- studs between two waypoints of a route
AshenPatrol.SAMPLE = 6 -- studs between the ground checks along a leg
AshenPatrol.DETOURS = { 25, -25, 50, -50 } -- sideways offsets of a detour's middle point, tried in this order
AshenPatrol.SLOT_RING = 3.5 -- studs from the leader of the members walking round it
AshenPatrol.REPEAT_MAIN = 0.65 -- chance that a member repeats the pack's leading kind (as Logic/AreaSpawns)

local function legOk(ax: number, az: number, bx: number, bz: number, ok: (x: number, z: number) -> boolean): boolean
	local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	local n = math.max(1, math.ceil(len / AshenPatrol.SAMPLE))
	for i = 1, n do
		local t = i / n
		if not ok(ax + (bx - ax) * t, az + (bz - az) * t) then
			return false
		end
	end
	return true
end

-- The waypoints of a leg from a (excluded) to b (included), LEG_MAX apart, through a detour point when the straight
-- leg fails the check; nil when no way passes.
local function leg(a: { number }, b: { number }, ok: (x: number, z: number) -> boolean): { { number } }?
	local function split(p: { number }, q: { number }, out: { { number } })
		local len = math.sqrt((q[1] - p[1]) ^ 2 + (q[2] - p[2]) ^ 2)
		local n = math.max(1, math.ceil(len / AshenPatrol.LEG_MAX))
		for i = 1, n do
			local t = i / n
			table.insert(out, { p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t })
		end
	end
	local out: { { number } } = {}
	if legOk(a[1], a[2], b[1], b[2], ok) then
		split(a, b, out)
		return out
	end
	local dx, dz = b[1] - a[1], b[2] - a[2]
	local len = math.sqrt(dx * dx + dz * dz)
	if len < 1 then
		return nil
	end
	local nx, nz = -dz / len, dx / len
	for _, off in AshenPatrol.DETOURS do
		local m = { (a[1] + b[1]) / 2 + nx * off, (a[2] + b[2]) / 2 + nz * off }
		if ok(m[1], m[2]) and legOk(a[1], a[2], m[1], m[2], ok) and legOk(m[1], m[2], b[1], b[2], ok) then
			split(a, m, out)
			split(m, b, out)
			return out
		end
	end
	-- a grid search (GRID studs, 8 neighbours, every step checked) round both ends, the found way thinned to the
	-- corners whose straight legs still pass
	local path = AshenPatrol.search(a, b, ok)
	if not path then
		return nil
	end
	local prev = a
	local i = 1
	while i <= #path do
		local far = i
		for j = #path, i, -1 do
			if legOk(prev[1], prev[2], path[j][1], path[j][2], ok) then
				far = j
				break
			end
		end
		split(prev, path[far], out)
		prev = path[far]
		i = far + 1
	end
	return out
end

AshenPatrol.GRID = 10 -- studs of the search grid
AshenPatrol.SEARCH_MARGIN = 80 -- studs the search box reaches past both ends, at least
AshenPatrol.SEARCH_WIDE = 0.6 -- 2026-12-25 (large grounds): and this share of the distance between them
AshenPatrol.SEARCH_NODES = 8000 -- most grid nodes a search expands

-- A* over a grid between a and b (both ends included in the box; b itself ends the path). nil when none is found.
function AshenPatrol.search(a: { number }, b: { number }, ok: (x: number, z: number) -> boolean): { { number } }?
	local g = AshenPatrol.GRID
	local far = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
	local m = math.max(AshenPatrol.SEARCH_MARGIN, far * AshenPatrol.SEARCH_WIDE)
	local x0, z0 = math.min(a[1], b[1]) - m, math.min(a[2], b[2]) - m
	local w = math.ceil((math.max(a[1], b[1]) + m - x0) / g)
	local h = math.ceil((math.max(a[2], b[2]) + m - z0) / g)
	local function key(i: number, j: number): number
		return j * (w + 1) + i
	end
	local function pos(i: number, j: number): (number, number)
		return x0 + i * g, z0 + j * g
	end
	local si, sj = math.floor((a[1] - x0) / g + 0.5), math.floor((a[2] - z0) / g + 0.5)
	local ti, tj = math.floor((b[1] - x0) / g + 0.5), math.floor((b[2] - z0) / g + 0.5)
	local open: { { number } } = { { si, sj } }
	local cost: { [number]: number } = { [key(si, sj)] = 0 }
	local from: { [number]: number } = {}
	local passable: { [number]: boolean } = {}
	local function free(i: number, j: number): boolean
		local k = key(i, j)
		local v = passable[k]
		if v == nil then
			local x, z = pos(i, j)
			v = ok(x, z)
			passable[k] = v
		end
		return v
	end
	local expanded = 0
	while #open > 0 and expanded < AshenPatrol.SEARCH_NODES do
		Steps.pause()
		-- the open node with the least cost + distance to the target
		local bi, best = 1, math.huge
		for n, node in open do
			local f = cost[key(node[1], node[2])] + math.sqrt((node[1] - ti) ^ 2 + (node[2] - tj) ^ 2)
			if f < best then
				bi, best = n, f
			end
		end
		local node = table.remove(open, bi) :: { number }
		expanded += 1
		local ci, cj = node[1], node[2]
		local ck = key(ci, cj)
		if math.abs(ci - ti) <= 1 and math.abs(cj - tj) <= 1 then
			local cx, cz = pos(ci, cj)
			if legOk(cx, cz, b[1], b[2], ok) then
				local path: { { number } } = { { b[1], b[2] } }
				local k: number? = ck
				while k and k ~= key(si, sj) do
					local i, j = k % (w + 1), k // (w + 1)
					local x, z = pos(i, j)
					table.insert(path, 1, { x, z })
					k = from[k]
				end
				return path
			end
		end
		for di = -1, 1 do
			for dj = -1, 1 do
				local ni, nj = ci + di, cj + dj
				if (di ~= 0 or dj ~= 0) and ni >= 0 and nj >= 0 and ni <= w and nj <= h and free(ni, nj) then
					local nk = key(ni, nj)
					local c = cost[ck] + math.sqrt(di * di + dj * dj)
					if cost[nk] == nil or c < cost[nk] then
						local ax, az = pos(ci, cj)
						local bx, bz = pos(ni, nj)
						if legOk(ax, az, bx, bz, ok) then
							if cost[nk] == nil then
								table.insert(open, { ni, nj })
							end
							cost[nk] = c
							from[nk] = ck
						end
					end
				end
			end
		end
	end
	return nil
end

-- A closed route through `stops` (points { x, z }, each passing `ok`), ordered by angle round their middle so the
-- loop does not cross itself. A stop whose legs fail the check (even with a detour) is left out; nil with fewer
-- than two stops left. The stop points carry stops[i] = true.
function AshenPatrol.loop(area: string, stops: { { number } }, ok: (x: number, z: number) -> boolean): Route?
	local list: { { number } } = {}
	for _, p in stops do
		if ok(p[1], p[2]) then
			table.insert(list, p)
		end
	end
	if #list < 2 then
		return nil
	end
	local cx, cz = 0, 0
	for _, p in list do
		cx += p[1] / #list
		cz += p[2] / #list
	end
	table.sort(list, function(a, b)
		return math.atan2(a[2] - cz, a[1] - cx) < math.atan2(b[2] - cz, b[1] - cx)
	end)
	-- drop stops until every leg of the loop passes (the first failing leg's far end goes); legs are found once
	local legs: { [{ number }]: { [{ number }]: { { number } } | false } } = {}
	local function legOf(p: { number }, q: { number }): { { number } }?
		local row = legs[p] or {}
		legs[p] = row
		local found = row[q]
		if found == nil then
			found = leg(p, q, ok) or false
			row[q] = found
		end
		return if found then found else nil
	end
	while #list >= 2 do
		local points: { { number } } = {}
		local marks: { boolean } = {}
		local failed: number? = nil
		for i, p in list do
			local q = list[i % #list + 1]
			local way = legOf(p, q)
			if not way then
				failed = i % #list + 1
				break
			end
			for k, w in way do
				table.insert(points, w)
				table.insert(marks, k == #way)
			end
		end
		if not failed then
			-- the loop starts at its first stop: rotate the last point (= the first stop) to the front
			table.insert(points, 1, table.remove(points) :: { number })
			table.insert(marks, 1, table.remove(marks) :: boolean)
			return { area = area, points = points, stops = marks }
		end
		table.remove(list, failed)
	end
	return nil
end

-- The packs of an area (Area.packs) from the plan: `homePacks` packs round-robin over the area's homes, `patrols`
-- packs over its routes, spread along each route. Without a route a patrol rests at a home; with no home either the
-- area gets no packs (MonsterService keeps its roaming groups).
function AshenPatrol.specs(area: AreaTypes.Area, plan: Plan): { Spec }
	local packs = area.packs
	if not packs then
		return {}
	end
	local homes: { Home } = {}
	for _, h in plan.homes do
		if h.area == area.id then
			table.insert(homes, h)
		end
	end
	local routes: { Route } = {}
	for _, r in plan.routes do
		if r.area == area.id then
			table.insert(routes, r)
		end
	end
	local out: { Spec } = {}
	if #homes == 0 then
		return out
	end
	for i = 1, packs.homePacks do
		table.insert(out, {
			id = `{area.id}_pack_{i}`,
			area = area.id,
			home = homes[(i - 1) % #homes + 1],
			start = 1,
		})
	end
	for i = 1, packs.patrols do
		local n = packs.homePacks + i
		if #routes == 0 then
			table.insert(
				out,
				{ id = `{area.id}_pack_{n}`, area = area.id, home = homes[(n - 1) % #homes + 1], start = 1 }
			)
		else
			local route = routes[(i - 1) % #routes + 1]
			local onRoute = math.ceil(packs.patrols / #routes)
			local k = (i - 1) // #routes
			local start = (k * math.max(1, #route.points // onRoute)) % #route.points + 1
			table.insert(out, { id = `{area.id}_pack_{n}`, area = area.id, route = route, start = start })
		end
	end
	return out
end

-- Members of one spawn of a pack: a size in `size` ({ min, max }), the leading kind (the home's kind when the area
-- has it, else a pick by `weights` or an even pick), every other member repeats it REPEAT_MAIN of the time.
function AshenPatrol.roll(
	size: { number },
	kinds: { string },
	lead: string?,
	rng: Rng.Rng,
	weights: { [string]: number }?
): { string }
	local function pick(): string
		return if weights then rng:weighted(weights) else rng:pick(kinds)
	end
	local count = rng:int(size[1], size[2])
	local main = if lead and table.find(kinds, lead) then lead else pick()
	local list = { main }
	for _ = 2, count do
		table.insert(list, if #kinds > 1 and not rng:chance(AshenPatrol.REPEAT_MAIN) then pick() else main)
	end
	return list
end

-- Offset of member `i` from the pack's line: the first walks on it, the next eight on a ring round it, any more on
-- a wider ring. 2026-12-24 `spacing`: the least studs between two members (Logic/GroupSpots.spacing): six on a ring that
-- wide, so no two bodies meet.
function AshenPatrol.slot(i: number, spacing: number?): (number, number)
	if i <= 1 then
		return 0, 0
	end
	if spacing then
		local a, r = (i - 2) * math.pi / 3 + 0.3, spacing * (1 + (i - 2) // 6)
		return math.cos(a) * r, math.sin(a) * r
	end
	local a = (i - 2) * 2 * math.pi / 8 + 0.3
	local r = AshenPatrol.SLOT_RING * (1 + (i - 2) // 8)
	return math.cos(a) * r, math.sin(a) * r
end

-- A route's points from waypoint `start` on (wrapping), shifted by (dx, dz), with their stop marks.
function AshenPatrol.path(route: Route, start: number, dx: number, dz: number): ({ { number } }, { boolean })
	local points: { { number } } = {}
	local stops: { boolean } = {}
	local n = #route.points
	for k = 0, n - 1 do
		local i = (start - 1 + k) % n + 1
		local p = route.points[i]
		table.insert(points, { p[1] + dx, p[2] + dz })
		table.insert(stops, route.stops[i])
	end
	return points, stops
end

-- Index of the point nearest to (x, z).
function AshenPatrol.nearest(points: { { number } }, x: number, z: number): number
	local best, bestD = 1, math.huge
	for i, p in points do
		local d = (p[1] - x) ^ 2 + (p[2] - z) ^ 2
		if d < bestD then
			best, bestD = i, d
		end
	end
	return best
end

return AshenPatrol
