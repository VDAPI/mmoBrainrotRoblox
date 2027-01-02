--!strict
--!native
--!optimize 2
-- Owner 2026-12-25 ("Go to should walk along the paths, not take shortcuts and block on everything; leave the path only
-- when it has to; when the path is some 2.5 times longer, take the shortcut"): the one world's roads as a graph.
--
-- Everything comes from the data the ground is painted from, so a road added there is walked with no change here: the
-- city's streets, market aisles, bridges and gate roads (Data/Town), the roads of the regions (Data/Areas) and of the
-- lands (Data/Lands), the walked ways (Data/WorldWays). World studs.
--   * Roads that cross, or end on another one, meet there. A road painted along a walked way is that way (it knows where
--     the map changes). Points on one paved square are joined over it. What is left apart is joined by the shortest gap.
--   * Off the roads a stud counts OFF_ROAD studs. So the walk takes the nearest sensible path, leaves it where the target
--     is nearest, and goes straight across only when the paths are more than OFF_ROAD times longer. Water, cliffs and
--     buildings on the way to a road count BLOCKED times on top; a shortcut goes round them (`across`, a search on a
--     grid of CELL studs) or is none. Ground of monsters that threaten the character counts DANGER times.
--   * `field` is the cheapest walk from every road point to one goal (Dijkstra, cached per goal: goals stand still);
--     `route` only looks for the best place to step onto the roads, so asking again while walking costs little.
-- Pure (Lune). The walk between two points of a route is the client's pathfinding (Controllers/NavController).

local Areas = require("../Data/Areas")
local Lands = require("../Data/Lands")
local MapTerrain = require("./MapTerrain")
local Maps = require("../Data/Maps")
local MeadowsTerrain = require("./MeadowsTerrain")
local RegionTerrain = require("./RegionTerrain")
local Town = require("../Data/Town")
local TownGeom = require("./TownGeom")
local TownTerrain = require("./TownTerrain")
local WorldRegions = require("./WorldRegions")

local RoadNet = {}

-- a stud off the roads counts this many (how much longer a path may be than the shortcut). 2.2 before 2026-12-31 (owner:
-- "it does not have to keep to the path and goes all the way round"): 1224 studs of road were taken for 640 of meadow
RoadNet.OFF_ROAD = 1.6
RoadNet.BLOCKED = 12 -- ... through water, a cliff or a building this many times more
RoadNet.REACH = 450 -- studs: farther than this no road is walked onto
RoadNet.SHORTCUT = 1000 -- studs: the farthest target a shortcut across country is looked for
RoadNet.DANGER = 2 -- ... among monsters that threaten the character this many times more
RoadNet.ROUND = 6 -- a road this many times longer than the straight line: the ground the goal lies in is no danger
RoadNet.NEAR = 45 -- a goal this near with nothing in the way: straight to it

local STEEP = 0.65 -- the rise between two samples of a straight walk that is a cliff or a retaining wall
local WALL_ROOM = 8 -- studs kept from the invisible wall of a land's edge
local INSIDE = 45 -- studs from an end of a walk within which a building may be the one it starts or ends in
local INDOORS = 2 -- ... and what a stud there counts (the door's side is not known: round it when that is near)
local CELL = 10 -- studs of the grid the free ground is remembered on
local MERGE = 2 -- road points this near are one
local JOIN = 10 -- studs past both roads' half widths within which a road's end meets another road
local GOAL_ROADS = 8 -- the nearest road pieces a goal is reached from
local GATE = 40 -- studs: a gap this short between roads is a gate's passage, not open ground
local LOOSE = 130 -- studs: a street that ends on open ground is walked on to the roads this near
local SPREAD = 1.4 -- a way's loose end is led to the road points up to this many times as far as the nearest
local MAIN = 1000 -- studs of road that make a land's own network (a way's loose end is led to it)
local ENTRIES = 40 -- the most ways onto the roads looked at
local FIELDS = 12 -- goals remembered

type Line = { pts: { { number } }, half: number, way: string?, cum: { number }? }
export type Edge = {
	a: number, -- nodes
	b: number,
	half: number, -- half width of the road (0: over a square or a gap)
	length: number,
	cost: number, -- studs, times BLOCKED or OFF_ROAD for a gap between roads
	way: string?, -- the walked way it lies on, and the distance along that way at `a` and `b`
	sa: number,
	sb: number,
}
export type Net = {
	xs: { number },
	zs: { number },
	edges: { Edge },
	links: { { number } }, -- node -> its edges
	gaps: { { number } }, -- gaps bridged to keep the net whole: { x1, z1, x2, z2 } (tests)
}

-- One point of a route; `way` + `s`: it lies on that walked way, `s` studs along it.
export type Point = { x: number, z: number, way: string?, s: number? }
export type Options = {
	skip: ((way: string) -> number?)?, -- how many times a walked way counts (nil or 1 = as it is, math.huge = closed)
	key: string?, -- names `skip`'s answers (the cache of goals)
	level: number?, -- the character's level: grounds above it are dangerous
	-- a shortcut may bend round what stands in the way: looked for on a grid, calling this in between (it may yield);
	-- nil = only a shortcut that is free in a straight line
	pause: (() -> ())?,
}

local function dist(ax: number, az: number, bx: number, bz: number): number
	return math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
end

-- The nearest point of a - b to p: its distance and the fraction along.
local function project(px: number, pz: number, ax: number, az: number, bx: number, bz: number): (number, number)
	local dx, dz = bx - ax, bz - az
	local len2 = dx * dx + dz * dz
	local t = if len2 > 1e-9 then math.clamp(((px - ax) * dx + (pz - az) * dz) / len2, 0, 1) else 0
	return dist(px, pz, ax + dx * t, az + dz * t), t
end

-- ---------------------------------------------------------------------------------------------------------- the ground

-- Whether a world point lies on a road, a bridge or a walked way: free whatever the ground under it is (set once the net is built).
local cached: Net? = nil
function RoadNet.onRoad(x: number, z: number): boolean
	local net = cached
	if not net then
		return false
	end
	for _, edge in net.edges do
		if edge.half > 0 then
			local a, b = edge.a, edge.b
			if (project(x, z, net.xs[a], net.zs[a], net.xs[b], net.zs[b])) <= edge.half then
				return true
			end
		end
	end
	return false
end

-- The land or the map's square a world point lies in (nil: the mountains between them).
local function regionAt(x: number, z: number): string?
	local land = Lands.at(x, z)
	if land then
		return land.id
	end
	for _, square in WorldRegions.squares() do
		if math.abs(x - square.cx) <= square.hx and math.abs(z - square.cz) <= square.hz then
			return square.id
		end
	end
	return nil
end

local BLOCK = -1e6 -- (remembered: no standing here)
local WALL = -4e5 -- (remembered: under it, a building: its floor's height - 5e5; its people stand inside, see INSIDE)
local ROAD = 1e6 -- (remembered: a road, a bridge or a gate over ground of any height)

-- The ground's height at a world point where a character can stand, else nil (water, lava, a building, the mountains
-- between the maps). Steep ground is told by the heights along the line (offRoad): that costs a tenth of the slope.
local function onMap(mapId: string, x: number, z: number): number?
	if MapTerrain.water(mapId, x, z) then
		return nil
	end
	local region = RegionTerrain.get(mapId)
	if region and region.lavaDistance(x, z) < 0 then
		return nil
	end
	-- (bug 224) past the free edge's invisible wall: a tongue of its mountains was walked over as a shortcut
	local rim = if region then region.rim elseif mapId == "meadows" then MeadowsTerrain.rim else nil
	if rim and rim.signed(x, z) > rim.config.wall - WALL_ROOM then
		return nil
	end
	return MapTerrain.height(mapId, x, z)
end
local function standAt(x: number, z: number): number?
	local land = Lands.at(x, z)
	if land then
		local at = Maps.origin(land.map)
		return if at then onMap(land.map, x - at.x, z - at.z) else nil
	end
	for _, square in WorldRegions.squares() do
		local lx, lz = x - square.cx, z - square.cz
		if math.abs(lx) <= square.hx and math.abs(lz) <= square.hz then
			if square.id ~= "city" then
				return onMap(square.id, lx, lz)
			end
			local h = TownTerrain.heightAt(lx, lz)
			if TownTerrain.insideWalls(lx, lz) then
				return if TownTerrain.isOpen(lx, lz)
					then h
					elseif h > Town.city.terrain.river.water + 0.5 then h - 5e5
					else nil
			end
			return if h > Town.city.terrain.river.water + 0.5 then h else nil
		end
	end
	return nil
end

local cells: { [number]: number } = {}
local cellCount = 0

-- The height at a world point's cell, BLOCK or ROAD.
local function cellAt(x: number, z: number): number
	local cx, cz = math.round(x / CELL), math.round(z / CELL)
	local key = cx * 65536 + cz
	local known = cells[key]
	if known then
		return known
	end
	if cellCount > 20000 then
		table.clear(cells)
		cellCount = 0
	end
	local wx, wz = cx * CELL, cz * CELL
	local result = if RoadNet.onRoad(wx, wz) then ROAD else standAt(wx, wz) or BLOCK
	cells[key] = result
	cellCount += 1
	return result
end

-- The city's channels and retaining walls are thinner than a cell: whether one lies halfway between two of its cells
-- (`h`: the height at the first one).
local function thinEdge(x: number, z: number, h: number, step: number): boolean
	local at = Maps.origin("city")
	if
		not at
		or math.abs(x - at.x) > Town.city.size / 2
		or math.abs(z - at.z) > Town.city.size / 2
		or RoadNet.onRoad(x, z)
	then
		return false
	end
	local lx, lz = x - at.x, z - at.z
	return TownTerrain.water(lx, lz, 1) < 0 or math.abs(TownTerrain.heightAt(lx, lz) - h) > step * STEEP
end

-- The hunting grounds as world rectangles with their highest level.
type Ground = { x1: number, z1: number, x2: number, z2: number, level: number }
local groundCache: { Ground }? = nil
local function grounds(): { Ground }
	if groundCache then
		return groundCache
	end
	local list: { Ground } = {}
	local function add(areas: any, x: number, z: number)
		for _, area in (areas or {}) :: { any } do
			local r = area.rect
			table.insert(list, { x1 = x + r[1], z1 = z + r[2], x2 = x + r[3], z2 = z + r[4], level = area.lv[2] })
		end
	end
	for _, square in WorldRegions.squares() do
		local def = Areas.square[square.id]
		add(def and def.areas, square.cx, square.cz)
	end
	for _, land in Lands.list do
		add(RoadNet.landData(land.id).areas.areas, land.x, land.z)
	end
	groundCache = list
	return list
end

-- (required on first use: Logic/LandTerrain reads the city's and the Meadows' terrain itself)
function RoadNet.landData(id: string): any
	return (require :: any)("./LandTerrain").data(id)
end

-- `gx, gz` = a goal: the ground it lies in does not count (the walker goes there anyway).
local function danger(x: number, z: number, level: number?, gx: number?, gz: number?): number
	if level then
		for _, g in grounds() do
			if g.level > level and x >= g.x1 and x <= g.x2 and z >= g.z1 and z <= g.z2 then
				if gx and gz and gx >= g.x1 and gx <= g.x2 and gz >= g.z1 and gz <= g.z2 then
					continue
				end
				return RoadNet.DANGER
			end
		end
	end
	return 1
end

-- What the straight walk a - b off the roads counts, and whether nothing stands in the way.
local function offRoad(ax: number, az: number, bx: number, bz: number, level: number?): (number, boolean)
	local length = dist(ax, az, bx, bz)
	if length < 1 then
		return length * RoadNet.OFF_ROAD, true
	end
	local steps = math.max(1, math.ceil(length / CELL))
	local weight, clear = 0.0, true
	local before: number? = nil
	for i = 1, steps do
		local t = (i - 0.5) / steps
		local x, z = ax + (bx - ax) * t, az + (bz - az) * t
		local w = 1
		-- (the ends themselves: a target at a wall or an NPC in a doorway)
		if t * length > 6 and (1 - t) * length > 6 then
			local h = cellAt(x, z)
			local cliff = before ~= nil
				and h > WALL
				and h < ROAD
				and (
					math.abs(h - before) > CELL * STEEP
					or thinEdge(x - (bx - ax) / steps / 2, z - (bz - az) / steps / 2, before, CELL)
				)
			if h <= WALL or cliff then
				w = if h > BLOCK
						and h <= WALL
						and math.min(t, 1 - t) * length <= INSIDE
					then INDOORS
					else RoadNet.BLOCKED
				clear = false
			end
			before = if h > WALL and h < ROAD then h else nil
		end
		w *= danger(x, z, level)
		weight += w
	end
	return length * RoadNet.OFF_ROAD * weight / steps, clear
end

-- A binary heap of numbers by cost.
type Heap = { push: (node: number, cost: number) -> (), pop: () -> (number, number), size: () -> number }
local function newHeap(): Heap
	local heapNode: { number }, heapCost: { number } = {}, {}
	local function push(node: number, cost: number)
		local i = #heapNode + 1
		heapNode[i], heapCost[i] = node, cost
		while i > 1 do
			local up = i // 2
			if heapCost[up] <= cost then
				break
			end
			heapNode[i], heapCost[i] = heapNode[up], heapCost[up]
			i = up
		end
		heapNode[i], heapCost[i] = node, cost
	end
	local function pop(): (number, number)
		local node, cost = heapNode[1], heapCost[1]
		local count = #heapNode
		local lastNode, lastCost = heapNode[count], heapCost[count]
		heapNode[count], heapCost[count] = nil, nil
		count -= 1
		if count > 0 then
			local i = 1
			while true do
				local child = i * 2
				if child > count then
					break
				end
				if child < count and heapCost[child + 1] < heapCost[child] then
					child += 1
				end
				if heapCost[child] >= lastCost then
					break
				end
				heapNode[i], heapCost[i] = heapNode[child], heapCost[child]
				i = child
			end
			heapNode[i], heapCost[i] = lastNode, lastCost
		end
		return node, cost
	end
	return {
		push = push,
		pop = pop,
		size = function(): number
			return #heapNode
		end,
	}
end

local HASTE = 1.15 -- the search for a shortcut heads for the goal a little more than for the very shortest way
local SEARCH = 6000 -- grid cells a shortcut is looked for in at most

-- The cheapest walk a - b off the roads round water, cliffs and buildings (A* on the grid): its bends and what it
-- counts (studs, DANGER included); nil when there is none under `limit`.
local function across(
	ax: number,
	az: number,
	bx: number,
	bz: number,
	limit: number,
	level: number?,
	pause: () -> (),
	intoGoal: boolean
): ({ Point }?, number)
	local WIDE = 65536
	local function keyAt(x: number, z: number): number
		return math.round(x / CELL) * WIDE + math.round(z / CELL)
	end
	local function placeAt(key: number): (number, number)
		local cx = math.round(key / WIDE)
		return cx * CELL, (key - cx * WIDE) * CELL
	end
	local start, goal = keyAt(ax, az), keyAt(bx, bz)
	local cost: { [number]: number } = { [start] = 0 }
	local from: { [number]: number } = {}
	local done: { [number]: boolean } = {}
	local heap = newHeap()
	heap.push(start, 0)
	local visited = 0
	while heap.size() > 0 and not done[goal] do
		local key, guess = heap.pop()
		if guess > limit or visited > SEARCH then
			return nil, math.huge
		end
		if done[key] then
			continue
		end
		done[key] = true
		visited += 1
		if visited % 8 == 0 then
			pause()
		end
		local x, z = placeAt(key)
		local h = cellAt(x, z)
		for dx = -1, 1 do
			for dz = -1, 1 do
				local other = key + dx * WIDE + dz
				if (dx == 0 and dz == 0) or done[other] then
					continue
				end
				local ox, oz = x + dx * CELL, z + dz * CELL
				local step = CELL * math.sqrt(dx * dx + dz * dz)
				local oh = cellAt(ox, oz)
				if oh == BLOCK and other ~= goal then
					continue
				end
				local wall = oh > BLOCK and oh <= WALL
				if wall and dist(ox, oz, ax, az) > INSIDE and dist(ox, oz, bx, bz) > INSIDE then
					continue
				end
				if oh > BLOCK and oh < ROAD and h > BLOCK and h < ROAD then
					local rise = (if wall then oh + 5e5 else oh) - (if h <= WALL then h + 5e5 else h)
					if math.abs(rise) > step * STEEP then
						continue
					end
					if not wall and h > WALL and thinEdge(x + dx * CELL / 2, z + dz * CELL / 2, h, step) then
						continue
					end
				end
				local total = cost[key]
					+ step * danger(ox, oz, level, if intoGoal then bx else nil, bz) * (if wall then INDOORS else 1)
				if total < (cost[other] or math.huge) then
					cost[other] = total
					from[other] = key
					heap.push(other, total + HASTE * dist(ox, oz, bx, bz))
				end
			end
		end
	end
	if not done[goal] then
		return nil, math.huge
	end
	-- the bends: the cells back from the goal, those seen past in a straight free line left out
	local cellsBack: { { number } } = {}
	local key = goal
	while key ~= start do
		key = from[key]
		if key ~= start then
			local x, z = placeAt(key)
			table.insert(cellsBack, 1, { x, z })
		end
	end
	table.insert(cellsBack, { bx, bz })
	local out: { Point } = {}
	local px, pz = ax, az
	local i = 1
	while i <= #cellsBack do
		local far = i
		for k = math.min(#cellsBack, i + 12), i + 1, -1 do
			local _, clear = offRoad(px, pz, cellsBack[k][1], cellsBack[k][2])
			if clear then
				far = k
				break
			end
		end
		pause()
		px, pz = cellsBack[far][1], cellsBack[far][2]
		table.insert(out, { x = px, z = pz })
		i = far + 1
	end
	return out, cost[goal]
end

-- ----------------------------------------------------------------------------------------------------------- the graph

-- Pieces of a road off every walked way (a road painted along a way is the way).
local function offWays(line: Line, ways: { Line }): { Line }
	local out: { Line } = {}
	local run: { { number } } = {}
	local function close()
		if #run >= 2 then
			table.insert(out, { pts = run, half = line.half })
		end
		run = {}
	end
	local function onWay(x: number, z: number): boolean
		for _, way in ways do
			for i = 2, #way.pts do
				local a, b = way.pts[i - 1], way.pts[i]
				if (project(x, z, a[1], a[2], b[1], b[2])) <= way.half then
					return true
				end
			end
		end
		return false
	end
	for i = 2, #line.pts do
		local a, b = line.pts[i - 1], line.pts[i]
		local steps = math.max(1, math.ceil(dist(a[1], a[2], b[1], b[2]) / 16))
		for k = 1, steps do
			local t0, t1 = (k - 1) / steps, k / steps
			local x0, z0 = a[1] + (b[1] - a[1]) * t0, a[2] + (b[2] - a[2]) * t0
			local x1, z1 = a[1] + (b[1] - a[1]) * t1, a[2] + (b[2] - a[2]) * t1
			if onWay(x0, z0) and onWay(x1, z1) then
				close()
			else
				if #run == 0 then
					table.insert(run, { x0, z0 })
				end
				if k == steps or (onWay(x1, z1)) then
					table.insert(run, { x1, z1 })
				elseif onWay(x0, z0) and #run > 1 then
					table.insert(run, { x0, z0 })
				end
			end
		end
	end
	close()
	return out
end

-- 2026-12-25: the roundabout of the Rynek: the ring round the Founder's Monument (its paving ends at 22, the kerb lies
-- at 30) and the paved ways from the ring outwards.
local ROUND = 26
local function roundabout(city: any): { { pts: { any }, w: number } }
	local fx, fz = city.fountain[1], city.fountain[2]
	local ring = {}
	for k = 0, 16 do
		local a = k * math.pi / 8
		table.insert(ring, { fx + math.cos(a) * ROUND, fz + math.sin(a) * ROUND })
	end
	local out = { { pts = ring, w = 8 } }
	for _, walk in city.paving do
		if walk.mat ~= "Pavement" or not walk.pts then
			continue
		end
		local piece: { any } = {}
		local function done()
			if #piece >= 2 then
				table.insert(out, { pts = piece, w = walk.w })
			end
			piece = {}
		end
		for m, p in walk.pts do
			local from = walk.pts[m - 1]
			if from then
				-- where this stretch crosses the ring
				local dx, dz = p[1] - from[1], p[2] - from[2]
				local ox, oz = from[1] - fx, from[2] - fz
				local a, b, c = dx * dx + dz * dz, 2 * (ox * dx + oz * dz), ox * ox + oz * oz - ROUND * ROUND
				local root = b * b - 4 * a * c
				if a > 0 and root > 0 then
					for _, sign in { -1, 1 } do
						local t = (-b + sign * math.sqrt(root)) / (2 * a)
						if t > 0 and t < 1 then
							table.insert(piece, { from[1] + dx * t, from[2] + dz * t })
							if sign == -1 then
								done()
							end
						end
					end
				end
			end
			if dist(p[1], p[2], fx, fz) >= ROUND then
				table.insert(piece, p)
			end
		end
		done()
	end
	return out
end

local function collect(pause: () -> ()): ({ Line }, { { { number } } })
	local ways: { Line } = {}
	for _, geo in WorldRegions.ways() do
		table.insert(ways, { pts = geo.pts, half = geo.half, way = geo.id, cum = geo.cum })
	end
	local roads: { Line } = {}
	local function add(pts: { { number } }, width: number, x: number, z: number)
		local moved = {}
		for _, p in pts do
			table.insert(moved, { p[1] + x, p[2] + z })
		end
		if #moved >= 2 then
			table.insert(roads, { pts = moved, half = width / 2 })
		end
	end
	local function addFlat(list: any, x: number, z: number)
		for _, road in (list or {}) :: { any } do
			local pts = {}
			for i = 1, #road.points - 1, 2 do
				table.insert(pts, { road.points[i], road.points[i + 1] })
			end
			add(pts, road.width, x, z)
		end
	end
	local city = Town.city
	local at = Maps.origin("city") or { x = 0, z = 0 }
	for _, street in city.streets do
		add(street.pts, street.w, at.x, at.z)
	end
	for _, aisle in city.marketWays do
		add({ aisle.a, aisle.b }, aisle.w, at.x, at.z)
	end
	for _, bridge in city.bridges do
		local a = math.rad(bridge.rot)
		local dx, dz = math.sin(a) * bridge.len / 2, math.cos(a) * bridge.len / 2
		add({ { bridge.x - dx, bridge.z - dz }, { bridge.x + dx, bridge.z + dz } } :: any, bridge.w, at.x, at.z)
	end
	for _, road in city.outside.roads do
		add(road.pts, road.w, at.x, at.z)
	end
	for _, walk in roundabout(city) do
		add(walk.pts, walk.w, at.x, at.z)
	end
	for _, square in WorldRegions.squares() do
		local def = Areas.square[square.id]
		addFlat(def and def.roads, square.cx, square.cz)
	end
	for _, land in Lands.list do
		addFlat(RoadNet.landData(land.id).areas.roads, land.x, land.z)
	end
	local lines = table.clone(ways)
	for _, road in roads do
		pause()
		for _, piece in offWays(road, ways) do
			table.insert(lines, piece)
		end
	end
	local squares = {}
	for _, square in city.squares do
		local poly = {}
		for _, p in square.poly do
			table.insert(poly, { p[1] + at.x, p[2] + at.z })
		end
		table.insert(squares, poly)
	end
	return lines, squares
end

local function build(pause: () -> ()): Net
	local lines, squares = collect(pause)
	local net: Net = { xs = {}, zs = {}, edges = {}, links = {}, gaps = {} }
	local function node(x: number, z: number): number
		for i = 1, #net.xs do
			if math.abs(net.xs[i] - x) <= MERGE and math.abs(net.zs[i] - z) <= MERGE then
				return i
			end
		end
		table.insert(net.xs, x)
		table.insert(net.zs, z)
		table.insert(net.links, {})
		return #net.xs
	end
	local function link(a: number, b: number, weight: number, half: number, way: string?, sa: number?, sb: number?)
		if a == b then
			return
		end
		local length = dist(net.xs[a], net.zs[a], net.xs[b], net.zs[b])
		table.insert(net.edges, {
			a = a,
			b = b,
			half = half,
			length = length,
			cost = length * weight,
			way = way,
			sa = sa or 0,
			sb = sb or 0,
		})
		table.insert(net.links[a], #net.edges)
		table.insert(net.links[b], #net.edges)
	end
	pause()
	-- where every line is cut: { segment, fraction }
	local cuts: { { { number } } } = {}
	local bridges: { { number } } = {} -- short joins from a road's end to the road it meets
	for i in lines do
		cuts[i] = {}
	end
	for i, line in lines do
		pause()
		for j, other in lines do
			if i == j then
				continue
			end
			-- crossings
			if i < j then
				for m = 2, #line.pts do
					local a, b = line.pts[m - 1], line.pts[m]
					for n = 2, #other.pts do
						local c, d = other.pts[n - 1], other.pts[n]
						if
							math.max(a[1], b[1]) < math.min(c[1], d[1])
							or math.max(c[1], d[1]) < math.min(a[1], b[1])
							or math.max(a[2], b[2]) < math.min(c[2], d[2])
							or math.max(c[2], d[2]) < math.min(a[2], b[2])
						then
							continue
						end
						local rx, rz, sx, sz = b[1] - a[1], b[2] - a[2], d[1] - c[1], d[2] - c[2]
						local cross = rx * sz - rz * sx
						if math.abs(cross) > 1e-6 then
							local t = ((c[1] - a[1]) * sz - (c[2] - a[2]) * sx) / cross
							local u = ((c[1] - a[1]) * rz - (c[2] - a[2]) * rx) / cross
							if t >= 0 and t <= 1 and u >= 0 and u <= 1 then
								table.insert(cuts[i], { m, t })
								table.insert(cuts[j], { n, u })
							end
						end
					end
				end
			end
			-- this line's ends on the other one
			for _, p in { line.pts[1], line.pts[#line.pts] } do
				local best, seg, at = math.huge, 0, 0
				for n = 2, #other.pts do
					local c, d = other.pts[n - 1], other.pts[n]
					local far, t = project(p[1], p[2], c[1], c[2], d[1], d[2])
					if far < best then
						best, seg, at = far, n, t
					end
				end
				if best <= line.half + other.half + JOIN then
					table.insert(cuts[j], { seg, at })
					local c, d = other.pts[seg - 1], other.pts[seg]
					table.insert(bridges, { p[1], p[2], c[1] + (d[1] - c[1]) * at, c[2] + (d[2] - c[2]) * at })
				end
			end
		end
	end
	for i, line in lines do
		pause()
		table.sort(cuts[i], function(a, b)
			return if a[1] ~= b[1] then a[1] < b[1] else a[2] < b[2]
		end)
		local before = node(line.pts[1][1], line.pts[1][2])
		local sBefore = 0
		local next = 1
		for m = 2, #line.pts do
			local a, b = line.pts[m - 1], line.pts[m]
			local start = if line.cum then line.cum[m - 1] else 0
			local length = dist(a[1], a[2], b[1], b[2])
			local function to(t: number)
				local at = node(a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
				local s = start + length * t
				if at ~= before then
					link(before, at, 1, line.half, line.way, sBefore, s)
					before, sBefore = at, s
				end
			end
			while cuts[i][next] and cuts[i][next][1] == m do
				to(cuts[i][next][2])
				next += 1
			end
			to(1)
		end
	end
	for _, b in bridges do
		pause()
		link(node(b[1], b[2]), node(b[3], b[4]), 1, 0)
	end
	-- over the paved squares
	local city = Maps.origin("city") or { x = 0, z = 0 }
	local fx, fz = Town.city.fountain[1] + city.x, Town.city.fountain[2] + city.z
	for _, poly in squares do
		local on: { number } = {}
		for i = 1, #net.xs do
			local x, z = net.xs[i], net.zs[i]
			if TownGeom.inPoly(poly, x, z) or TownGeom.edgeDist(poly, x, z) <= 6 then
				table.insert(on, i)
			end
		end
		for i = 1, #on do
			for j = i + 1, #on do
				pause()
				local a, b = on[i], on[j]
				-- (not through the fountain: the roundabout's ring goes round it)
				local off = project(fx, fz, net.xs[a], net.zs[a], net.xs[b], net.zs[b])
				if off < ROUND - 5 then
					continue
				end
				local _, clear = offRoad(net.xs[a], net.zs[a], net.xs[b], net.zs[b])
				link(a, b, if clear then 1 else 1.5, 0)
			end
		end
	end
	-- a union-find over the nodes: over the roads alone (`roads`), or every link
	local function groups(roads: boolean): ((i: number) -> number, { number })
		local parent: { number } = {}
		for i = 1, #net.xs do
			parent[i] = i
		end
		local function top(i: number): number
			while parent[i] ~= i do
				parent[i] = parent[parent[i]]
				i = parent[i]
			end
			return i
		end
		for _, edge in net.edges do
			if not (roads and edge.way) then
				parent[top(edge.a)] = top(edge.b)
			end
		end
		return top, parent
	end
	local function gap(a: number, b: number)
		local length = dist(net.xs[a], net.zs[a], net.xs[b], net.zs[b])
		table.insert(net.gaps, { net.xs[a], net.zs[a], net.xs[b], net.zs[b] })
		link(a, b, if length <= GATE then 1 else RoadNet.OFF_ROAD, 0)
	end
	-- a walked way that ends off every road is led to the land's own roads
	local roadTop = groups(true)
	local sizes: { [number]: number } = {}
	for _, edge in net.edges do
		if not edge.way then
			sizes[roadTop(edge.a)] = (sizes[roadTop(edge.a)] or 0) + edge.length
		end
	end
	for i = 1, #net.xs do
		local only = if #net.links[i] == 1 then net.edges[net.links[i][1]] else nil
		if only and only.way then
			-- (every road point about as near as the nearest: the walk picks the one on its way)
			pause()
			local region = regionAt(net.xs[i], net.zs[i])
			local near: { { number } } = {}
			local best = math.huge
			for j = 1, #net.xs do
				if (sizes[roadTop(j)] or 0) >= MAIN and regionAt(net.xs[j], net.zs[j]) == region then
					local d = dist(net.xs[i], net.zs[i], net.xs[j], net.zs[j])
					table.insert(near, { d, j })
					best = math.min(best, d)
				end
			end
			for _, entry in near do
				if entry[1] <= best * SPREAD then
					gap(i, entry[2])
				end
			end
		end
	end
	-- a street of the city that ends on open ground (a yard before the cathedral) goes on to the roads round it in plain
	-- sight (not in the regions: looking there builds every region's terrain at once)
	local loose: { number } = {}
	for i = 1, #net.xs do
		local street = #net.links[i] == 1 and not net.edges[net.links[i][1]].way
		if street and regionAt(net.xs[i], net.zs[i]) == "city" then
			table.insert(loose, i)
		end
	end
	for _, i in loose do
		pause()
		for j = 1, #net.xs do
			local d = dist(net.xs[i], net.zs[i], net.xs[j], net.zs[j])
			if i ~= j and d <= LOOSE then
				pause()
				local _, clear = offRoad(net.xs[i], net.zs[i], net.xs[j], net.zs[j])
				if clear then
					link(i, j, 1.5, 0)
				end
			end
		end
	end
	-- the rest by the shortest gaps, until everything hangs together
	while true do
		pause()
		local top = groups(false)
		local best, from, onto = math.huge, 0, 0
		local first = top(1)
		for i = 1, #net.xs do
			if top(i) == first then
				pause()
				for j = 1, #net.xs do
					local d = (net.xs[i] - net.xs[j]) ^ 2 + (net.zs[i] - net.zs[j]) ^ 2
					if d < best and top(j) ~= first then
						best, from, onto = d, i, j
					end
				end
			end
		end
		if from == 0 then
			break
		end
		gap(from, onto)
	end
	return net
end

local function keep(net: Net)
	cached = net
	table.clear(cells) -- the bridges and gates are free from now on
	cellCount = 0
end

function RoadNet.get(): Net
	local known = cached
	if known then
		return known
	end
	local net = build(function() end)
	keep(net)
	return net
end

local preparing = false

-- Builds the net in pieces: `pause` is called between them and may yield (the client: no long frame).
function RoadNet.prepare(pause: () -> ())
	if cached or preparing then
		return
	end
	preparing = true
	local ok, net = pcall(build, pause)
	preparing = false
	if ok and not cached then
		keep(net)
	end
end

-- Whether the net is being prepared right now (a route asked for has to wait).
function RoadNet.busy(): boolean
	return preparing
end

-- ---------------------------------------------------------------------------------------------------------- the routes

-- Where a goal is reached from the roads: a point of an edge (studs from its `a`) and what the rest of the walk counts.
type Source = { edge: number, at: number, cost: number }
type Field = {
	x: number,
	z: number,
	cost: { number }, -- node -> the cheapest walk to the goal
	via: { number }, -- node -> the edge it leaves over (0: straight off the roads to the goal)
	leave: { Source }, -- node with via 0 -> the source it goes to
	sources: { [number]: { Source } }, -- by edge
}

local function weightOf(edge: Edge, options: Options): number
	local skip = options.skip
	local way = edge.way
	return if skip and way then edge.cost * (skip(way) or 1) else edge.cost
end

local function pointOf(net: Net, edge: Edge, at: number): Point
	local t = if edge.length > 0 then at / edge.length else 0
	local ax, az, bx, bz = net.xs[edge.a], net.zs[edge.a], net.xs[edge.b], net.zs[edge.b]
	return {
		x = ax + (bx - ax) * t,
		z = az + (bz - az) * t,
		way = edge.way,
		s = if edge.way then edge.sa + (edge.sb - edge.sa) * t else nil,
	}
end

-- Dijkstra from the goal over the roads (a binary heap of nodes by cost).
local function buildField(net: Net, x: number, z: number, options: Options): Field
	local field: Field = { x = x, z = z, cost = {}, via = {}, leave = {}, sources = {} }
	for i = 1, #net.xs do
		field.cost[i] = math.huge
		field.via[i] = 0
	end
	local heap = newHeap()
	local near: { { number } } = {} -- { distance, edge, at }
	for e, edge in net.edges do
		if weightOf(edge, options) < math.huge then
			local d, t = project(x, z, net.xs[edge.a], net.zs[edge.a], net.xs[edge.b], net.zs[edge.b])
			table.insert(near, { d, e, t * edge.length })
		end
	end
	table.sort(near, function(a, b)
		return if a[1] ~= b[1] then a[1] < b[1] else a[2] < b[2]
	end)
	for i = 1, math.min(GOAL_ROADS, #near) do
		local e, at = near[i][2], near[i][3]
		local edge = net.edges[e]
		local p = pointOf(net, edge, at)
		local source: Source = { edge = e, at = at, cost = (offRoad(p.x, p.z, x, z, options.level)) }
		local list = field.sources[e] or {}
		field.sources[e] = list
		table.insert(list, source)
		local per = if edge.length > 0 then weightOf(edge, options) / edge.length else 1
		for _, step in { { edge.a, at }, { edge.b, edge.length - at } } do
			local node, cost = step[1], source.cost + step[2] * per
			if cost < field.cost[node] then
				field.cost[node] = cost
				field.leave[node] = source
				heap.push(node, cost)
			end
		end
	end
	while heap.size() > 0 do
		local node, cost = heap.pop()
		if cost > field.cost[node] then
			continue
		end
		for _, e in net.links[node] do
			local edge = net.edges[e]
			local other = if edge.a == node then edge.b else edge.a
			local total = cost + weightOf(edge, options)
			if total < field.cost[other] then
				field.cost[other] = total
				field.via[other] = e
				heap.push(other, total)
			end
		end
	end
	return field
end

local fields: { { key: string, field: Field } } = {}
local function fieldTo(net: Net, x: number, z: number, options: Options): Field
	local key = `{math.round(x / 2)}:{math.round(z / 2)}:{options.level or ""}:{options.key or ""}`
	for i, entry in fields do
		if entry.key == key then
			if i > 1 then
				table.insert(fields, 1, table.remove(fields, i) :: any)
			end
			return entry.field
		end
	end
	local field = buildField(net, x, z, options)
	if not options.skip or options.key then
		table.insert(fields, 1, { key = key, field = field })
		fields[FIELDS + 1] = nil
	end
	return field
end

-- The walk from a to b in world studs: the points after the start, the goal last; nil when every way there is closed.
-- `direct`: it goes straight there, off the roads.
function RoadNet.route(ax: number, az: number, bx: number, bz: number, options: Options?): ({ Point }?, boolean)
	local opts: Options = options or {}
	local net = RoadNet.get()
	local goal: Point = { x = bx, z = bz }
	local straight = dist(ax, az, bx, bz)
	if straight <= RoadNet.NEAR then
		local _, clear = offRoad(ax, az, bx, bz)
		if clear then
			return { goal }, true
		end
	end
	local field = fieldTo(net, bx, bz, opts)
	-- every way onto the roads, by what it counts at least (its straight line free)
	-- (the nearest road when all are farther than REACH)
	local nearest = math.huge
	for _, edge in net.edges do
		if weightOf(edge, opts) < math.huge then
			local d = project(ax, az, net.xs[edge.a], net.zs[edge.a], net.xs[edge.b], net.zs[edge.b])
			nearest = math.min(nearest, d)
		end
	end
	local reach = math.max(RoadNet.REACH, nearest + 1)
	type Entry = { least: number, at: number, edge: number, node: number, source: Source?, off: number }
	local entries: { Entry } = {}
	-- stepping onto a road a little ahead instead of square to it
	local lead = 1 / math.sqrt(RoadNet.OFF_ROAD ^ 2 - 1)
	for e, edge in net.edges do
		local weight = weightOf(edge, opts)
		if weight == math.huge or field.cost[edge.a] == math.huge then
			continue
		end
		local x1, z1, x2, z2 = net.xs[edge.a], net.zs[edge.a], net.xs[edge.b], net.zs[edge.b]
		local d, t = project(ax, az, x1, z1, x2, z2)
		if d > reach then
			continue
		end
		local here = t * edge.length
		local per = if edge.length > 0 then weight / edge.length else 1
		local function enter(toward: number, node: number, source: Source?, rest: number)
			local shift = math.min(d * lead, math.abs(toward - here))
			if d <= edge.half then
				shift = 0
			end
			local at = here + (if toward > here then shift else -shift)
			local f = if edge.length > 0 then at / edge.length else 0
			local off = dist(ax, az, x1 + (x2 - x1) * f, z1 + (z2 - z1) * f)
			table.insert(entries, {
				least = off * (if d <= edge.half then 1 else RoadNet.OFF_ROAD) + math.abs(toward - at) * per + rest,
				at = at,
				edge = e,
				node = node,
				source = source,
				off = off,
			})
		end
		enter(0, edge.a, nil, field.cost[edge.a])
		enter(edge.length, edge.b, nil, field.cost[edge.b])
		for _, source in (field.sources[e] or {}) :: { Source } do
			enter(source.at, 0, source, source.cost)
		end
	end
	table.sort(entries, function(a, b)
		return if a.least ~= b.least then a.least < b.least else a.edge < b.edge
	end)
	local best: Entry? = nil
	local bestCost = math.huge
	for i, entry in entries do
		if entry.least >= bestCost or i > ENTRIES then
			break
		end
		local edge = net.edges[entry.edge]
		local cost = entry.least
		if entry.off > math.max(edge.half, 8) then
			local p = pointOf(net, edge, entry.at)
			cost += (offRoad(ax, az, p.x, p.z, opts.level)) - entry.off * RoadNet.OFF_ROAD
		end
		if cost < bestCost then
			best, bestCost = entry, cost
		end
	end
	if straight <= RoadNet.SHORTCUT and straight * RoadNet.OFF_ROAD <= bestCost then
		local cost, clear = offRoad(ax, az, bx, bz, opts.level)
		if clear and cost <= bestCost then
			return { goal }, true
		elseif opts.pause then
			-- 2026-12-28: the toads beside the fisherman were led to by 2400 studs of road instead of 700 along the shore
			local round = bestCost > straight * RoadNet.ROUND
			local bends, studs = across(ax, az, bx, bz, bestCost / RoadNet.OFF_ROAD, opts.level, opts.pause, round)
			if bends and studs * RoadNet.OFF_ROAD <= bestCost then
				return bends, true
			end
		end
	end
	if not best then
		return nil, false
	end
	local out: { Point } = {}
	local first = pointOf(net, net.edges[best.edge], best.at)
	table.insert(out, first)
	local function finish(source: Source)
		table.insert(out, pointOf(net, net.edges[source.edge], source.at))
		table.insert(out, goal)
	end
	if best.source then
		finish(best.source)
		return out, false
	end
	local node = best.node
	local edge = net.edges[best.edge]
	table.insert(out, pointOf(net, edge, if edge.a == node then 0 else edge.length))
	while true do
		local e = field.via[node]
		if e == 0 then
			finish(field.leave[node])
			break
		end
		edge = net.edges[e]
		-- (a corner between two ways carries both: the end of one, the start of the next)
		if edge.way then
			table.insert(out, pointOf(net, edge, if edge.a == node then 0 else edge.length))
		end
		node = if edge.a == node then edge.b else edge.a
		table.insert(out, pointOf(net, edge, if edge.a == node then 0 else edge.length))
	end
	return out, false
end

return RoadNet
