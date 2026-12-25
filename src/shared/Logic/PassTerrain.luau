--!strict
--!native
--!optimize 2
-- Ground of a walked pass between two maps of the open world (S1 prototype, Data/WorldLayout; PLAN §3, §4): a
-- corridor along the way's polyline (Data/WorldWays, world studs) with a walkable floor, steep rock walls on both
-- sides and mountains behind them (shape: Data/Terrain/Passes). Pure, shared by:
--   * the neighbour maps' height functions, which take the pass over their own ground (`weight`, `height`): the
--     city's outside terrain (Logic/TownTerrain) and a region with a free edge (Logic/RegionTerrain, which also cuts
--     the pass's canyon through its rim: `canyon`, `calm`, drops its rim walls that the pass's own replace and puts
--     the pass's river into its water: `water`),
--   * the strip between the maps' terrains that only the pass writes (Logic/PassGap, World/PassWriter),
--   * the invisible walls on the gorge's rims (`walls`), the gap they need in a square's edge wall (`edgeGapAt`) and
--     the burnt bridge's timbers by a ford (`props`, World/PassWriter),
--   * the tests (tests/passterrain.spec, tests/regionpass.spec).
-- S2: a pass may join two regions (both ends canyons through their rims), climb in stairs, cross a shallow river and
-- change its look along the way (Data/Terrain/Passes `look`, `turn`, `stairs`, `river`, `ford`).
-- S5 (the mountain shortcuts): a deep river chasm crossed by a rope-and-plank bridge (`bridge`: its parts in `props`,
-- its walking surface in `deckAt`), ledges over a drop on one side (`ledges`), giant cairns and a mountain hut
-- (`cairns`, `hut`: parts in `props`).
--
-- Along the way: the floor height is interpolated between the way points' `floor` values; the floor is `half` wide
-- each side (the way's half-width, wider in a hollow, narrower at a narrowing) and dishes up `dish` studs to its
-- edge; past it a cliff climbs `cliff.h` (+- vary) studs over `cliff.width` studs, then the mountains climb on.
-- Boulders stand on the floor. A point takes the way position `s` of its nearest point on the polyline, blended
-- over the segments within a few studs of the nearest so the inside of a bend has no crease.

local Passes = require("../Data/Terrain/Passes")
local TerrainLayers = require("./TerrainLayers")
local TunnelWay = require("./TunnelWay")
local WorldModels = require("./WorldModels")
local WorldLayout = require("../Data/WorldLayout")
local WorldWays = require("../Data/WorldWays")

local PassTerrain = {}

local smoothstep = TerrainLayers.smoothstep
local smootherstep = TerrainLayers.smootherstep
local fbm = TerrainLayers.fbm

PassTerrain.WALKABLE_SLOPE = math.tan(math.rad(35))
-- every material `material` paints (and the river's water: the strip's writer needs it too)
PassTerrain.MATERIALS = { "Ground", "Mud", "Rock", "LeafyGrass", "Slate", "Basalt", "Snow", "Water", "Asphalt", "Salt" }

-- Wolf Gorge's look (the default): grey rock, brown ground, grass over the walls
local DEFAULT_LOOK: Passes.Look =
	{ floor = "Ground", patch = "Mud", rock = "Rock", scree = "Ground", top = "LeafyGrass" }

local BLEND = 14 -- studs: segments this much farther than the nearest still lend their position (bends)

export type Shape = Passes.Pass
export type Way = WorldWays.Way

export type Boulder = { x: number, z: number, s: number, r: number, h: number }
-- a timber of the burnt bridge: from a to b ({ x, y, z } world studs), `w` studs thick, `kind` "post" | "beam"
-- S5: a block of the rope bridge, a cairn or the hut: `w` studs wide (horizontal, across a -> b), `h` studs high
-- (default `w`); kinds "plank", "timber", "rope", "pier", "barrier" (an invisible rail), "stone", "log", "roof",
-- "chimney" (World/PassWriter gives each its look)
export type Prop = { kind: string, a: { number }, b: { number }, w: number, h: number? }

export type Pass = {
	id: string,
	way: Way,
	shape: Shape,
	line: TerrainLayers.Line,
	boulders: { Boulder },
	-- world box outside which the pass changes nothing (`weight` 0)
	box: { x1: number, z1: number, x2: number, z2: number },
	at: (pos: { number }) -> number,
	near: (x: number, z: number) -> (number, number),
	floorAt: (s: number) -> number,
	halfAt: (s: number) -> number,
	wallAt: (s: number) -> number,
	height: (x: number, z: number) -> number,
	weight: (x: number, z: number) -> number,
	-- whether the pass can weigh anywhere in a rectangle
	weighsIn: (x1: number, z1: number, x2: number, z2: number) -> boolean,
	material: (x: number, z: number, h: number, slope: number) -> string,
	-- the river's surface over ground `h` at (x, z), nil when dry (no river, or not on its bed)
	water: (x: number, z: number, h: number) -> number?,
	walls: () -> { { number } },
	edgeGap: (z: number) -> (number?, number?),
	edgeGapAt: (axis: string, value: number) -> (number?, number?),
	props: () -> { Prop },
	-- S5: the top of the bridge's deck at (x, z), nil off the deck (no bridge, or not over it)
	deckAt: (x: number, z: number) -> number?,
	-- S5: the side of the way (x, z) lies on (1 right of the direction of travel, -1 left) and its way position
	sideAt: (x: number, z: number) -> (number, number),
	canyon: (mapId: string, offset: { x: number, z: number }) -> { half: number, pts: { { number } } }?,
	calm: (mapId: string, offset: { x: number, z: number }) -> { { number } },
	-- the canyon's points in world studs (land first), for keeping trees and rocks off it (Logic/DuskwoodGen)
	canyonWorld: (mapId: string) -> { { number } },
}

local function wayById(id: string): Way?
	for _, way in WorldWays do
		if way.id == id then
			return way
		end
	end
	return nil
end

function PassTerrain.new(way: Way, shape: Shape): Pass
	assert(#shape.floor == #way.pts, `PassTerrain {way.id}: one floor height per way point`)
	local line = TerrainLayers.line(way.pts)
	local pts = line.pts
	local along = line.along
	local n = #pts
	local seed = shape.seed
	local baseHalf = way.half
	local cliff = shape.cliff
	local mtn = shape.mountains

	local function at(pos: { number }): number
		local i = math.clamp(math.floor(pos[1]), 1, n - 1)
		return along[i] + (along[i + 1] - along[i]) * math.clamp(pos[2], 0, 1)
	end

	-- point and unit direction at `s`
	local function pointAt(s: number): (number, number, number, number)
		return TerrainLayers.pointAt(line, s)
	end

	local enter0, enter1 = at(shape.enter[1]), at(shape.enter[2])
	local leave0, leave1 = at(shape.leave[1]), at(shape.leave[2])

	local hollows: { { number } } = {}
	local maxHalf = baseHalf
	for _, h in shape.hollows do
		table.insert(hollows, { at(h.at), h.half, h.len, h.flat or 0 })
		maxHalf = math.max(maxHalf, h.half)
	end
	local narrows: { { number } } = {}
	for _, h in shape.narrows do
		table.insert(narrows, { at(h.at), h.half, h.len })
	end

	local function pointsFloor(s: number): number
		s = math.clamp(s, 0, line.length)
		for i = 1, n - 1 do
			if s <= along[i + 1] or i == n - 1 then
				local seg = along[i + 1] - along[i]
				local t = if seg > 0 then (s - along[i]) / seg else 0
				return shape.floor[i] + (shape.floor[i + 1] - shape.floor[i]) * math.clamp(t, 0, 1)
			end
		end
		return shape.floor[n]
	end

	-- R12: the level stretches { s0, s1, y, ease }
	local levels: { { number } } = {}
	for _, lv in (shape.levels or {}) :: { any } do
		local c = at(lv.at)
		table.insert(levels, { c + lv.lo, c + lv.hi, lv.y, lv.ease })
	end

	local function linearFloor(s: number): number
		local f = pointsFloor(s)
		for _, lv in levels do
			local d = math.max(lv[1] - s, s - lv[2], 0)
			if d < lv[4] then
				f += (lv[3] - f) * (1 - smoothstep(d / lv[4]))
			end
		end
		return f
	end

	-- S2: stairs { s0, s1, f0, stair height (signed), count, riser }: the floor's height between s0 and s1 in whole
	-- stairs from f0, each a tread and then a riser over the last `riser` of its length
	local stairs: { { number } } = {}
	if shape.stairs then
		for _, st in shape.stairs do
			local s0, s1 = at(st.from), at(st.to)
			local f0, f1 = linearFloor(s0), linearFloor(s1)
			local count = math.max(1, math.floor(math.abs(f1 - f0) / st.step + 0.5))
			table.insert(stairs, { s0, s1, f0, (f1 - f0) / count, count, st.riser })
		end
	end

	local function floorAt(s: number): number
		local f = linearFloor(s)
		for _, st in stairs do
			if s > st[1] and s < st[2] and st[4] ~= 0 then
				local u = math.clamp((f - st[3]) / st[4], 0, st[5])
				local base = math.floor(u)
				local rise = smootherstep((u - base - (1 - st[6])) / st[6])
				return st[3] + st[4] * (base + rise)
			end
		end
		return f
	end

	local halfS, halfNow = math.huge, 0 -- (perf/teren2: a column's weight, height and material ask for the same one)
	local function halfAt(s: number): number
		if s == halfS then
			return halfNow
		end
		local half = baseHalf
		for _, h in hollows do
			local k = 1 - smoothstep(math.max(0, math.abs(s - h[1]) - h[4]) / h[3])
			if k > 0 then
				half = math.max(half, baseHalf + (h[2] - baseHalf) * k)
			end
		end
		for _, h in narrows do
			local k = 1 - smoothstep(math.abs(s - h[1]) / h[3])
			if k > 0 then
				half = math.min(half, baseHalf - (baseHalf - h[2]) * k)
			end
		end
		halfS, halfNow = s, half
		return half
	end

	local function wallAt(s: number): number
		return cliff.h + cliff.vary * (fbm(s, 31.7, cliff.scale, seed + 1, 2) - 0.5) * 2
	end

	local boulders: { Boulder } = {}
	for _, b in shape.boulders do
		local s = at(b.at)
		local x, z, dx, dz = pointAt(s)
		-- right of the direction of travel in the x-z plane (z south): (-dz, dx)
		table.insert(boulders, { x = x - dz * b.off, z = z + dx * b.off, s = s, r = b.r, h = b.h })
	end

	-- S2: the river across the floor: its line, its surface (the floor where it crosses the way, less `below`)
	local river = shape.river
	local riverLine: TerrainLayers.Line? = nil
	local riverLevel = -math.huge
	local riverCross = 0 -- way position of the crossing
	if river then
		local rl = TerrainLayers.line(river.pts)
		riverLine = rl
		local best = math.huge
		for k = 0, 40 do
			local x, z = TerrainLayers.pointAt(rl, rl.length * k / 40)
			local d, s = TerrainLayers.nearest(line, x, z)
			if d < best then
				best, riverCross = d, s
			end
		end
		riverLevel = floorAt(riverCross) - river.below
	end
	-- distance from the river's line (math.huge without one)
	local function riverDist(x: number, z: number): number
		if not riverLine then
			return math.huge
		end
		return (TerrainLayers.nearest(riverLine, x, z))
	end

	-- S5: ledges { s0, s1, side, drop, lip }: past the floor's edge on `side` a flat lip, then the drop
	local LEDGE_EASE = 30
	local ledges: { { number } } = {}
	local ledgeList = shape.ledges
	if ledgeList then
		for _, l in ledgeList do
			table.insert(ledges, { at(l.from), at(l.to), l.side, l.drop, l.lip })
		end
	end
	-- the side of (x, z) relative to the direction of travel at s (1 right, -1 left)
	local function sideOf(x: number, z: number, s: number): number
		local px, pz, dx, dz = pointAt(s)
		return if (x - px) * -dz + (z - pz) * dx >= 0 then 1 else -1
	end
	-- the ledge's weight at s on `side` (0 = none), its drop and lip
	local function ledgeAt(s: number, side: number): (number, number, number)
		for _, l in ledges do
			if l[3] == side and s > l[1] - LEDGE_EASE and s < l[2] + LEDGE_EASE then
				local k = smoothstep((s - l[1]) / LEDGE_EASE + 1) * (1 - smoothstep((s - l[2]) / LEDGE_EASE))
				return k, l[4], l[5]
			end
		end
		return 0, 0, 0
	end

	local reach = maxHalf + cliff.width + shape.reach.core + shape.reach.fade + 2
	local box = { x1 = math.huge, z1 = math.huge, x2 = -math.huge, z2 = -math.huge }
	for _, p in pts do
		box.x1, box.z1 = math.min(box.x1, p[1] - reach), math.min(box.z1, p[2] - reach)
		box.x2, box.z2 = math.max(box.x2, p[1] + reach), math.max(box.z2, p[2] + reach)
	end

	-- the segments { ax, az, vx, vz, length^2, the way position of a, the way's length to b }, b = a + v
	local segs: { { number } } = table.create(n - 1)
	for i = 1, n - 1 do
		local a, b = pts[i], pts[i + 1]
		local vx, vz = b[1] - a[1], b[2] - a[2]
		segs[i] = { a[1], a[2], vx, vz, vx * vx + vz * vz, along[i], along[i + 1] - along[i] }
	end
	-- 2026-12-24 (perf/teren2: every column of the box measured all of a way's segments): the squares of the box with the
	-- segments that can be the nearest to one of its points or lend it their position (`BLEND`), in the way's order, and
	-- whether any of its columns can weigh (a winding way fills little of its box)
	local SQUARE = 32
	local SPREAD = SQUARE * math.sqrt(2) + 1e-3 -- twice from a square's middle to its corner
	type Square = { segs: { { number } }, reached: boolean }
	local columns = math.ceil((box.x2 - box.x1) / SQUARE) + 1
	local squares: { [number]: Square } = {}
	local function segmentsBy(x: number, z: number, within: number): ({ { number } }, number)
		local list = table.create(n - 1, 0)
		local least = math.huge
		for i, s in segs do
			local d = TerrainLayers.segDist(s[1], s[2], s[1] + s[3], s[2] + s[4], x, z)
			list[i] = d
			least = math.min(least, d)
		end
		local out: { { number } } = {}
		for i, s in segs do
			if list[i] <= least + within then
				table.insert(out, s)
			end
		end
		return out, least
	end
	local function squareAt(x: number, z: number): Square
		local cx, cz = math.floor((x - box.x1) / SQUARE), math.floor((z - box.z1) / SQUARE)
		local k = cz * columns + cx
		local known = squares[k]
		if not known then
			local list, d = segmentsBy(box.x1 + (cx + 0.5) * SQUARE, box.z1 + (cz + 0.5) * SQUARE, SPREAD + BLEND)
			known = { segs = list, reached = d <= reach + SQUARE } -- (its middle is 0.71 of its side from its corners)
			squares[k] = known
		end
		return known
	end

	-- distance to the polyline and the (blended) way position there
	local ds: { number } = table.create(n - 1, 0) -- scratch of `near` (no yield inside, so one pair serves all calls)
	local ss: { number } = table.create(n - 1, 0)
	-- (2026-12-24: the weight, the height, the water and the material of a column ask for the same point one after another)
	local nearX, nearZ, nearD, nearS = math.huge, math.huge, 0, 0
	local function nearOf(list: { { number } }, x: number, z: number): (number, number)
		local dmin, smin = math.huge, 0
		local count = #list
		for i = 1, count do
			-- `segDist`, written out
			local seg = list[i]
			local ax, az, vx, vz, len2 = seg[1], seg[2], seg[3], seg[4], seg[5]
			local t = 0
			if len2 > 0 then
				t = math.clamp(((x - ax) * vx + (z - az) * vz) / len2, 0, 1)
			end
			local dx, dz = x - (ax + vx * t), z - (az + vz * t)
			local d = math.sqrt(dx * dx + dz * dz)
			local s = seg[6] + seg[7] * t
			ds[i], ss[i] = d, s
			if d < dmin then
				dmin, smin = d, s
			end
		end
		if count > 1 then
			local wsum, ssum = 0, 0
			for i = 1, count do
				local over = ds[i] - dmin
				if over < BLEND then
					local w = (1 - over / BLEND) ^ 2
					wsum += w
					ssum += w * ss[i]
				end
			end
			if wsum > 0 then
				smin = ssum / wsum
			end
		end
		nearX, nearZ, nearD, nearS = x, z, dmin, smin
		return dmin, smin
	end

	local function inBox(x: number, z: number): boolean
		return x >= box.x1 and x <= box.x2 and z >= box.z1 and z <= box.z2
	end

	local function near(x: number, z: number): (number, number)
		if x == nearX and z == nearZ then
			return nearD, nearS
		end
		return nearOf(if inBox(x, z) then squareAt(x, z).segs else segs, x, z)
	end

	local function boulderAt(x: number, z: number): number
		local top = -math.huge
		for _, b in boulders do
			local dx, dz = x - b.x, z - b.z
			local d2 = dx * dx + dz * dz
			if d2 < b.r * b.r then
				local k = math.sqrt(1 - d2 / (b.r * b.r))
				local lump = 0.85 + 0.3 * fbm(x, z, 7, seed + 9, 2)
				top = math.max(top, floorAt(b.s) + b.h * k * lump)
			end
		end
		return top
	end

	local function height(x: number, z: number): number
		local d, s = near(x, z)
		local fy = floorAt(s)
		local hw = halfAt(s)
		local h
		if d <= hw then
			local r = d / hw
			h = fy + shape.dish * r * r + 0.6 * (fbm(x, z, 12, seed + 2, 2) - 0.5)
		else
			local e = d - hw
			local ledge = 0.14 * (fbm(x, z, 10, seed + 3, 2) - 0.5)
			local c = smootherstep(math.clamp(e / cliff.width + ledge, 0, 1))
			-- the floor's noise fades into the cliff foot (no step at the floor's edge)
			local foot = 0.6 * (fbm(x, z, 12, seed + 2, 2) - 0.5) * (1 - smoothstep(e / 4))
			h = fy + shape.dish + foot + wallAt(s) * c
			if e > cliff.width then
				local over = e - cliff.width
				local ridge = 1 - math.abs(fbm(x, z, mtn.scale, seed + 4, 3) - 0.5) * 2
				h += math.min(mtn.max, over * mtn.rise) * (0.55 + 0.45 * ridge) + mtn.amp * (ridge - 0.5) * smoothstep(
					over / 24
				)
			end
			-- S5: a ledge on this side: the lip stays at the floor's edge, then the rock falls away `drop` studs (a
			-- cliff over drop x 0.6 studs), a scree floor below and far mountains rising again past it
			if #ledges > 0 then
				local k, drop, lip = ledgeAt(s, sideOf(x, z, s))
				if k > 0 then
					local run = drop * 0.6
					local fall = smootherstep(math.clamp((e - lip) / run, 0, 1))
					local below = math.max(0, e - lip - run - 16)
					local ledgeH = fy + shape.dish + foot - drop * fall + math.min(drop + cliff.h * 0.5, below * 0.8)
					h += (ledgeH - h) * k
				end
			end
		end
		if river then
			-- the channel: a smooth bed under the surface, steep banks up to the ground (a narrow cleft where it runs
			-- out of and into the rock)
			local rd = riverDist(x, z)
			if rd < river.half + 40 then
				h = math.min(h, riverLevel + math.max(0, rd - river.half) * 2.5)
				if rd < river.half then
					h = math.min(h, riverLevel - river.depth * (1 - smoothstep(rd / river.half)))
				end
			end
		end
		if #boulders > 0 then
			h = math.max(h, boulderAt(x, z))
		end
		return h
	end

	local function water(x: number, z: number, h: number): number?
		if not river or h >= riverLevel then
			return nil
		end
		return if riverDist(x, z) < river.half + 1 then riverLevel else nil
	end

	local function weigh(x: number, z: number): number
		if not inBox(x, z) then
			return 0
		end
		local square = squareAt(x, z)
		if not square.reached then
			return 0
		end
		local d, s = nearD, nearS
		if x ~= nearX or z ~= nearZ then
			d, s = nearOf(square.segs, x, z)
		end
		local a = smoothstep((s - enter0) / math.max(enter1 - enter0, 1))
			* (1 - smoothstep((s - leave0) / math.max(leave1 - leave0, 1)))
		if a <= 0 then
			return 0
		end
		local core = halfAt(s) + cliff.width + shape.reach.core
		if d <= core then
			return a
		end
		return a * (1 - smoothstep((d - core) / shape.reach.fade))
	end
	-- (the last point's: the height, the water and the material of a column ask one after another)
	local weighedX, weighedZ, weighed = math.huge, math.huge, 0
	local function weight(x: number, z: number): number
		if x ~= weighedX or z ~= weighedZ then
			weighedX, weighedZ, weighed = x, z, weigh(x, z)
		end
		return weighed
	end

	local function weighsIn(x1: number, z1: number, x2: number, z2: number): boolean
		if x1 > box.x2 or x2 < box.x1 or z1 > box.z2 or z2 < box.z1 then
			return false
		end
		-- (past `reach` it weighs nothing: from the middle no point is farther than half the diagonal)
		local d = nearOf(segs, (x1 + x2) / 2, (z1 + z2) / 2)
		return d <= reach + math.sqrt((x2 - x1) ^ 2 + (z2 - z1) ^ 2) / 2 + 1e-3
	end

	local STEEP = 0.9 -- about 42 degrees: bare rock
	local look = shape.look or DEFAULT_LOOK
	local turn = shape.turn
	-- the look at way position s: the second one dithered in between the turn's fractions of the length
	local function lookAt(x: number, z: number, s: number): Passes.Look
		if not turn then
			return look
		end
		local k = smoothstep((s / line.length - turn.from) / math.max(turn.to - turn.from, 1e-3))
		if k <= 0 then
			return look
		elseif k >= 1 then
			return turn.look
		end
		return if fbm(x, z, 9, seed + 6, 2) < k then turn.look else look
	end
	-- 2026-12-25: the stretches with a ground of their own, dithered into the pass's look at both ends
	local zones: { { s: number, zone: Passes.Zone } } = {}
	for _, zone in shape.zones or {} :: { Passes.Zone } do
		table.insert(zones, { s = at(zone.at), zone = zone })
	end
	local function zoneAt(x: number, z: number, s: number): Passes.Zone?
		for _, item in zones do
			local zone = item.zone
			local k = 1 - smoothstep((math.abs(s - item.s) - zone.flat) / zone.ease)
			if k >= 1 or (k > 0 and fbm(x, z, 9, seed + 7, 2) < k) then
				return zone
			end
		end
		return nil
	end
	local function material(x: number, z: number, h: number, slope: number): string
		local d, s = near(x, z)
		local zone = zoneAt(x, z, s)
		local L = if zone then zone.look else lookAt(x, z, s)
		for _, b in boulders do
			if (x - b.x) ^ 2 + (z - b.z) ^ 2 < (b.r * 0.95) ^ 2 and h > floorAt(b.s) + 1 then
				return L.rock
			end
		end
		if river and h < riverLevel + 0.3 and riverDist(x, z) < river.half + 1.5 then
			return if zone and zone.bed then zone.bed else "Mud" -- the river's bed
		end
		local noise = fbm(x, z, 18, seed + 5, 2)
		if zone and slope <= STEEP and d <= halfAt(s) + 1.5 then
			-- (their edges ragged by the noise)
			if zone.bank and river and riverDist(x, z) < river.half + (zone.bankWidth or 0) * (0.5 + noise) then
				return zone.bank
			end
			local trail = zone.trail
			if trail and d < trail.half * (0.6 + 0.8 * noise) then
				return trail.material
			end
		end
		if d <= halfAt(s) + 1.5 then
			return if noise > 0.7 then L.patch else L.floor
		end
		if slope > STEEP then
			return L.rock
		end
		if slope > 0.5 then
			return if noise > 0.42 then L.rock else L.scree
		end
		return if noise > 0.6 then L.scree else L.top
	end

	-- Invisible wall segments { ax, az, bx, bz, bottom } (world studs; `bottom` = the floor's y minus 10 there), `gap`
	-- studs past the floor's edge on both sides, from walls.from to walls.to. Directions are smoothed over +-24 studs
	-- so the walls round the bends; a piece that would come closer to the floor than half the gap is left out.
	local wallCache: { { number } }? = nil
	local function walls(): { { number } }
		if wallCache then
			return wallCache
		end
		local out: { { number } } = {}
		local s0, s1 = at(shape.walls.from), at(shape.walls.to)
		local gap = shape.walls.gap
		local STEP = 8
		local count = math.max(1, math.ceil((s1 - s0) / STEP))
		local function ok(x: number, z: number): boolean
			local d, s = near(x, z)
			return d >= halfAt(s) + gap * 0.5
		end
		local function edgeAt(s: number, side: number, half: number?): { number }
			local x, z = pointAt(s)
			local ax, az = pointAt(s - 24)
			local bx, bz = pointAt(s + 24)
			local dx, dz = bx - ax, bz - az
			local len = math.max(1e-6, math.sqrt(dx * dx + dz * dz))
			dx, dz = dx / len, dz / len
			local off = ((half or halfAt(s)) + gap) * side
			return { x - dz * off, z + dx * off, floorAt(s) - 10 }
		end
		local function add(a: { number }, b: { number }): boolean
			if ok(a[1], a[2]) and ok(b[1], b[2]) and ok((a[1] + b[1]) / 2, (a[2] + b[2]) / 2) then
				table.insert(out, { a[1], a[2], b[1], b[2], math.min(a[3], b[3]) })
				return true
			end
			return false
		end
		-- 2026-12-23: a hole in the wall where a hollow opens fast (the straight pieces there cut its corner, so none
		-- stands): closed in short pieces round the widest floor nearby; where they would still stand on the floor (the
		-- inside of a hairpin) the hole stays
		local function close(from: number, to: number, side: number, a: { number }, b: { number })
			if to - from > 8 * STEP then
				return
			end
			local last = a
			local n = math.max(1, math.ceil((to - from) / 2))
			for i = 1, n - 1 do
				local s = from + (to - from) * i / n
				local wide = halfAt(s)
				for ds = -14, 14, 2 do
					wide = math.max(wide, halfAt(math.clamp(s + ds, from, to)))
				end
				local p = edgeAt(s, side, wide)
				if add(last, p) then
					last = p
				end
			end
			add(last, b)
		end
		for _, side in { -1, 1 } do
			local prev: { number }? = nil
			local open: { number }? = nil -- where the wall has a hole: the last piece's end and its way position
			local openS = 0
			for k = 0, count do
				local s = s0 + (s1 - s0) * k / count
				local p = edgeAt(s, side)
				if prev then
					local ds = (s1 - s0) / count
					local a = prev
					if ok(a[1], a[2]) and ok(p[1], p[2]) and ok((a[1] + p[1]) / 2, (a[2] + p[2]) / 2) then
						if open then
							close(openS, s - ds, side, open, a)
							open = nil
						end
						add(a, p)
					elseif not open and k > 1 then
						open, openS = a, s - ds
					end
				end
				prev = p
			end
		end
		wallCache = out
		return out
	end

	-- The range between the two walls where they cross the line `axis` = `value` (axis "z": a square's north or south
	-- edge, the range along x; axis "x": an east or west edge, the range along z), or nil.
	local function edgeGapAt(axis: string, value: number): (number?, number?)
		local lo, hi = math.huge, -math.huge
		local across = if axis == "z" then 2 else 1 -- the coordinate the line fixes
		local along_ = if axis == "z" then 1 else 2
		for _, w in walls() do
			local a, b = w[across], w[across + 2]
			if (a - value) * (b - value) <= 0 and a ~= b then
				local t = (value - a) / (b - a)
				local c = w[along_] + (w[along_ + 2] - w[along_]) * t
				lo, hi = math.min(lo, c), math.max(hi, c)
			end
		end
		if lo > hi then
			return nil, nil
		end
		return lo, hi
	end

	-- The x range between the walls where they cross the line z = `zEdge` (the city's square edge), or nil.
	local function edgeGap(zEdge: number): (number?, number?)
		return edgeGapAt("z", zEdge)
	end

	local function canyonWorld(mapId: string): { { number } }
		local cfg = shape.canyons[mapId]
		local out: { { number } } = {}
		if not cfg then
			return out
		end
		local dir = if cfg.out >= cfg.land then 1 else -1
		for i = cfg.land, cfg.out, dir do
			table.insert(out, { pts[i][1], pts[i][2] })
		end
		return out
	end

	-- The burnt bridge beside the ford: two rows of charred posts on both banks and one in the water, a beam fallen
	-- from the near bank into the river, a beam still lying over the far bank's posts.
	local propCache: { Prop }? = nil
	local function props(): { Prop }
		if propCache then
			return propCache
		end
		local out: { Prop } = {}
		local ford = shape.ford
		if ford and river then
			local cx, cz, dx, dz = pointAt(riverCross)
			local rx, rz = -dz, dx -- right of the direction of travel
			local bank = river.half + 2
			local function spot(t: number, side: number): (number, number)
				local lat = ford.off + side * ford.width / 2
				return cx + rx * lat + dx * t, cz + rz * lat + dz * t
			end
			local floorY = floorAt(riverCross) + shape.dish
			-- { t along the way, side, height over the floor }
			for _, post in { { -bank, -1, 4.5 }, { -bank, 1, 2.5 }, { bank, -1, 3.5 }, { bank, 1, 5 }, { 1.5, 1, 1.8 } } do
				local x, z = spot(post[1], post[2])
				local foot = math.min(height(x, z), floorY) - 1.5
				-- a slight lean away from the river, the char eats the tops unevenly
				local lean = if post[1] < 0 then -0.6 else 0.6
				table.insert(out, {
					kind = "post",
					a = { x, foot, z },
					b = { x + dx * lean, floorY + post[3], z + dz * lean },
					w = 1.6,
				})
			end
			local ax, az = spot(-bank - 5, 0)
			local bx, bz = spot(-river.half * 0.3, 0.2)
			table.insert(out, {
				kind = "beam",
				a = { ax, floorY + 0.6, az },
				b = { bx, riverLevel - 0.6, bz },
				w = 1.4,
			})
			local ex, ez = spot(bank, -1)
			local fx, fz = spot(bank, 1)
			table.insert(out, {
				kind = "beam",
				a = { ex - rx * 1.5, floorY + 3.2, ez - rz * 1.5 },
				b = { fx + rx * 1.5, floorY + 4.4, fz + rz * 1.5 },
				w = 1.2,
			})
		end
		-- S5: the rope bridge, the giant cairns and the hut
		local bridge = shape.bridge
		if bridge then
			local s0, s1 = at(bridge.from), at(bridge.to)
			local y0, y1 = floorAt(s0) + 0.1, floorAt(s1) + 0.1
			local bh = bridge.half
			local function deckY(s: number): number
				local u = math.clamp((s - s0) / math.max(s1 - s0, 1e-6), 0, 1)
				return y0 + (y1 - y0) * u - bridge.sag * 4 * u * (1 - u)
			end
			local function across(s: number, lat: number, y: number): { number }
				local x, z, dx, dz = pointAt(s)
				return { x - dz * lat, y, z + dx * lat }
			end
			-- planks across the deck, 2 studs apart
			local count = math.max(1, math.floor((s1 - s0) / 2))
			for i = 0, count - 1 do
				local s = s0 + (s1 - s0) * (i + 0.5) / count
				local y = deckY(s) - 0.25
				table.insert(out, { kind = "plank", a = across(s, -bh, y), b = across(s, bh, y), w = 1.7, h = 0.5 })
			end
			-- two stringers under the planks, posts every ~8 studs with a rope rail at hand and knee height
			local posts = math.max(2, math.floor((s1 - s0) / 8 + 0.5))
			for side = -1, 1, 2 do
				local lat = side * (bh + 0.35)
				for i = 0, posts - 1 do
					local sa = s0 + (s1 - s0) * i / posts
					local sb = s0 + (s1 - s0) * (i + 1) / posts
					local ya, yb = deckY(sa), deckY(sb)
					table.insert(out, {
						kind = "timber",
						a = across(sa, side * (bh - 0.4), ya - 0.9),
						b = across(sb, side * (bh - 0.4), yb - 0.9),
						w = 0.8,
					})
					for _, up in { 3.4, 1.8 } do
						table.insert(out, {
							kind = "rope",
							a = across(sa, lat, ya + up),
							b = across(sb, lat, yb + up),
							w = 0.3,
						})
					end
				end
				for i = 0, posts do
					local sp = s0 + (s1 - s0) * i / posts
					local y = deckY(sp)
					-- the end posts stand taller (the ropes' anchors)
					local top = if i == 0 or i == posts then 5 else 3.8
					table.insert(out, {
						kind = "timber",
						a = across(sp, lat, y - 1.2),
						b = across(sp, lat, y + top),
						w = if i == 0 or i == posts then 1 else 0.6,
					})
				end
				-- an invisible rail outside the ropes, a little past both ends (its own kind: a Blender bridge brings its
				-- own rails and takes these away, Data/WorldModels `replaces`)
				table.insert(out, {
					kind = "rail",
					a = across(s0 - 2, side * (bh + 1.2), deckY(s0) + 4),
					b = across(s1 + 2, side * (bh + 1.2), deckY(s1) + 4),
					w = 1,
					h = 14,
				})
			end
			-- 2026-12-23: an invisible wall along both of the chasm's rims, from the rails to the pass's own walls: there
			-- is no way back up from the stream
			local r = shape.river
			if r then
				local rl = TerrainLayers.line(r.pts)
				local reach = r.half + (r.below or 0) / 2.5 + 2 -- the wall's slope over the water, and a step back
				local STEP = 6
				for side = -1, 1, 2 do
					local prev: { number }? = nil
					for k = 0, math.ceil(rl.length / STEP) do
						local rx, rz, rdx, rdz = TerrainLayers.pointAt(rl, math.min(k * STEP, rl.length))
						local x, z = rx - rdz * reach * side, rz + rdx * reach * side
						local d, s = near(x, z)
						local p: { number }? = nil
						if d <= halfAt(s) + shape.walls.gap + STEP then
							p = { x, floorAt(s) + 4, z }
						end
						if p and prev then
							local a, b = prev, p
							-- cut at the bridge: from the rail outwards
							local da, sa = near(a[1], a[3])
							local db, sb = near(b[1], b[3])
							local la, lb = da * sideOf(a[1], a[3], sa), db * sideOf(b[1], b[3], sb)
							local edge = bh + 1.2
							local function cut(from: number, to: number)
								if to - from > 0.02 then
									local function mix(i: number, t: number): number
										return a[i] + (b[i] - a[i]) * t
									end
									table.insert(out, {
										kind = "barrier",
										a = { mix(1, from), mix(2, from), mix(3, from) },
										b = { mix(1, to), mix(2, to), mix(3, to) },
										w = 1,
										h = 16,
									})
								end
							end
							-- where across the way (0..1 between the two points) the deck's edges lie
							local span = lb - la
							local t0 = if math.abs(span) < 1e-6 then 2 else (-edge - la) / span
							local t1 = if math.abs(span) < 1e-6 then 2 else (edge - la) / span
							if t0 > t1 then
								t0, t1 = t1, t0
							end
							if t1 <= 0 or t0 >= 1 then
								cut(0, 1)
							else
								cut(0, math.clamp(t0, 0, 1))
								cut(math.clamp(t1, 0, 1), 1)
							end
						end
						prev = p
					end
				end
			end
			-- a stone pier under each end, standing out of the chasm's wall below its lip
			for _, sp in { s0 + 10, s1 - 10 } do
				local top = deckY(sp) - 0.6
				table.insert(out, {
					kind = "pier",
					a = across(sp, -(bh + 1), top - 15),
					b = across(sp, bh + 1, top - 15),
					w = 4,
					h = 30,
				})
			end
		end
		for _, c in shape.cairns or ({} :: { { at: Passes.At, off: number, h: number } }) do
			local s = at(c.at)
			local x, z, dx, dz = pointAt(s)
			local cx, cz = x - dz * c.off, z + dx * c.off
			local r = c.h * 0.3
			-- the lowest ground under the heap (it leans on the wall's foot: the high side buries)
			local base = height(cx, cz)
			for _, q in { { r, 0 }, { -r, 0 }, { 0, r }, { 0, -r } } do
				base = math.min(base, height(cx + q[1], cz + q[2]))
			end
			base -= 0.6
			local layers = 5
			local y = base
			for i = 0, layers - 1 do
				local k = 1 - 0.16 * i
				local t = c.h / layers * (1.05 - 0.06 * i)
				local yaw = math.rad(37 * i + c.h * 11)
				local ux, uz = math.cos(yaw), math.sin(yaw)
				local len = 2 * r * k
				-- the stones sit a little off centre, as a heap stacked by giant hands
				local ox, oz = math.cos(yaw * 2.3) * r * 0.08, math.sin(yaw * 2.3) * r * 0.08
				table.insert(out, {
					kind = "stone",
					a = { cx + ox - ux * len / 2, y + t / 2, cz + oz - uz * len / 2 },
					b = { cx + ox + ux * len / 2, y + t / 2, cz + oz + uz * len / 2 },
					w = len * 0.85,
					h = t,
				})
				y += t * 0.92
			end
		end
		local hut = shape.hut
		if hut then
			local s = at(hut.at)
			local x, z, dx, dz = pointAt(s)
			local rx, rz = -dz, dx
			local cx, cz = x + rx * hut.off, z + rz * hut.off
			-- f: towards the way (the door's side), g: along the way
			local sgn = if hut.off >= 0 then 1 else -1
			local fx, fz = -rx * sgn, -rz * sgn
			local gx, gz = dx, dz
			-- 8 high: with 7 the lintel left 4.4 over the ground, a body needs 5 (2026-12-23 audit)
			local W, D, H = 12, 10, 8
			local y0 = math.huge
			for _, corner in { { 1, 1 }, { 1, -1 }, { -1, 1 }, { -1, -1 } } do
				local px = cx + gx * corner[1] * W / 2 + fx * corner[2] * D / 2
				local pz = cz + gz * corner[1] * W / 2 + fz * corner[2] * D / 2
				y0 = math.min(y0, height(px, pz))
			end
			y0 -= 0.5
			-- a point in the hut's frame: `g` along the way, `f` towards it
			local function hp(g: number, f: number, y: number): { number }
				return { cx + gx * g + fx * f, y, cz + gz * g + fz * f }
			end
			local wy = y0 + H / 2
			table.insert(out, { kind = "log", a = hp(-W / 2, -D / 2, wy), b = hp(W / 2, -D / 2, wy), w = 1, h = H })
			table.insert(out, { kind = "log", a = hp(-W / 2, -D / 2, wy), b = hp(-W / 2, D / 2, wy), w = 1, h = H })
			table.insert(out, { kind = "log", a = hp(W / 2, -D / 2, wy), b = hp(W / 2, D / 2, wy), w = 1, h = H })
			-- the front with its door (3 studs wide) and the lintel over it
			table.insert(out, { kind = "log", a = hp(-W / 2, D / 2, wy), b = hp(-1.5, D / 2, wy), w = 1, h = H })
			table.insert(out, { kind = "log", a = hp(1.5, D / 2, wy), b = hp(W / 2, D / 2, wy), w = 1, h = H })
			table.insert(out, {
				kind = "log",
				a = hp(-1.5, D / 2, y0 + H - 1),
				b = hp(1.5, D / 2, y0 + H - 1),
				w = 1,
				h = 2,
			})
			-- the gables and the roof's two slopes from the eaves to the ridge
			for _, g in { -W / 2, W / 2 } do
				table.insert(out, {
					kind = "log",
					a = hp(g, -D * 0.3, y0 + H + 1.2),
					b = hp(g, D * 0.3, y0 + H + 1.2),
					w = 1,
					h = 2.4,
				})
			end
			for _, f in { -1, 1 } do
				local eave = hp(0, f * (D / 2 + 1.2), y0 + H - 0.4)
				local ridge = hp(0, 0, y0 + H + 3.6)
				table.insert(out, { kind = "roof", a = eave, b = ridge, w = W + 2, h = 0.8 })
			end
			table.insert(out, {
				kind = "chimney",
				a = hp(2.2, -2, y0 + H + 3),
				b = hp(3.8, -2, y0 + H + 3),
				w = 1.6,
				h = 5,
			})
			-- a bench by the door
			table.insert(out, {
				kind = "plank",
				a = hp(-4.5, D / 2 + 1.6, y0 + 1.6),
				b = hp(-2, D / 2 + 1.6, y0 + 1.6),
				w = 1,
				h = 0.4,
			})
		end
		propCache = out
		return out
	end

	local function deckAt(x: number, z: number): number?
		local bridge = shape.bridge
		if not bridge then
			return nil
		end
		local s0, s1 = at(bridge.from), at(bridge.to)
		local d, s = near(x, z)
		if s < s0 or s > s1 or d > bridge.half then
			return nil
		end
		local u = (s - s0) / math.max(s1 - s0, 1e-6)
		local y0, y1 = floorAt(s0) + 0.1, floorAt(s1) + 0.1
		return y0 + (y1 - y0) * u - bridge.sag * 4 * u * (1 - u)
	end

	local function sideAt(x: number, z: number): (number, number)
		local _, s = near(x, z)
		return sideOf(x, z, s), s
	end

	local function canyon(mapId: string, offset: { x: number, z: number }): { half: number, pts: { { number } } }?
		local cfg = shape.canyons[mapId]
		if not cfg then
			return nil
		end
		local local_: { { number } } = {}
		for _, p in canyonWorld(mapId) do
			table.insert(local_, { p[1] - offset.x, p[2] - offset.z })
		end
		return { half = cfg.half, pts = local_ }
	end

	-- calm spots of the region's rim along its canyon (Logic/MapRim: no edge noise, no scree there)
	local function calm(mapId: string, offset: { x: number, z: number }): { { number } }
		local out: { { number } } = {}
		local c = canyon(mapId, offset)
		if c then
			for _, p in c.pts do
				table.insert(out, { p[1], p[2], 60 })
			end
		end
		return out
	end

	return {
		id = way.id,
		way = way,
		shape = shape,
		line = line,
		boulders = boulders,
		box = box,
		at = at,
		near = near,
		floorAt = floorAt,
		halfAt = halfAt,
		wallAt = wallAt,
		height = height,
		weight = weight,
		weighsIn = weighsIn,
		material = material,
		water = water,
		walls = walls,
		edgeGap = edgeGap,
		edgeGapAt = edgeGapAt,
		props = props,
		deckAt = deckAt,
		sideAt = sideAt,
		canyon = canyon,
		calm = calm,
		canyonWorld = canyonWorld,
	}
end

local cache: { [string]: Pass } = {}

-- The pass of a way (nil for a way without a shape in Data/Terrain/Passes), built once.
function PassTerrain.get(id: string): Pass?
	local cached = cache[id]
	if cached then
		return cached
	end
	local shape = Passes[id]
	local way = wayById(id)
	if not shape or not way then
		return nil
	end
	local pass = PassTerrain.new(way, shape)
	cache[id] = pass
	return pass
end

-- The passes that touch a map under the given layout (on = prototype; default: the place's switch): empty when the
-- map is not part of the open world.
function PassTerrain.forMap(mapId: string, _on: boolean?): { Pass }
	local out: { Pass } = {}
	if not WorldLayout.isOpen(mapId) then
		return out
	end
	for _, way in WorldWays do
		if way.from == mapId or way.to == mapId then
			local pass = PassTerrain.get(way.id)
			if pass then
				table.insert(out, pass)
			end
		end
	end
	return out
end

-- Whether (x, z) lies in the box of any of the passes (outside every box they change nothing).
function PassTerrain.touches(passes: { Pass }, x: number, z: number): boolean
	for _, pass in passes do
		local b = pass.box
		if x >= b.x1 and x <= b.x2 and z >= b.z1 and z <= b.z2 then
			return true
		end
	end
	return false
end

-- Whether (x, z) lies on a pass's floor or its rock walls (`margin` studs more) where the pass is laid over a map:
-- the neighbour map's generators keep their trees and props off it.
function PassTerrain.onCorridor(passes: { Pass }, x: number, z: number, margin: number): boolean
	for _, pass in passes do
		if pass.weight(x, z) > 0.05 then
			local d, s = pass.near(x, z)
			if d < pass.halfAt(s) + pass.shape.cliff.width + margin then
				return true
			end
		end
	end
	return false
end

-- The passes, in their order, that can weigh anywhere in the rectangle (`overlay` of a point in it asks only these).
function PassTerrain.weighing(passes: { Pass }, x1: number, z1: number, x2: number, z2: number): { Pass }
	local out: { Pass } = {}
	for _, pass in passes do
		if pass.weighsIn(x1, z1, x2, z2) then
			table.insert(out, pass)
		end
	end
	return out
end

-- The neighbour's ground `h` at world (x, z) with the passes over it (and the largest pass weight there).
function PassTerrain.overlay(passes: { Pass }, x: number, z: number, h: number, mask: number?): (number, number)
	local best = 0
	for _, pass in passes do
		local b = pass.box
		if x < b.x1 or x > b.x2 or z < b.z1 or z > b.z2 then
			continue -- (its weight is 0 there)
		end
		local w = pass.weight(x, z) * (mask or 1)
		if w > 0 then
			h = h + (pass.height(x, z) - h) * w
			best = math.max(best, w)
		end
	end
	return h, best
end

-- The material of the pass that weighs most at (x, z), when it weighs more than half; else nil.
function PassTerrain.materialOver(
	passes: { Pass },
	x: number,
	z: number,
	h: number,
	slope: number,
	mask: number?
): string?
	local best, pick = 0.5, nil :: Pass?
	for _, pass in passes do
		local w = pass.weight(x, z) * (mask or 1)
		if w > best then
			best, pick = w, pass
		end
	end
	return if pick then pick.material(x, z, h, slope) else nil
end

-- Clearings { x, z, r } (map-relative) along every pass of a map over the map's square (its way from the road, its
-- canyon and on through the rim to the square's margin): the generators keep trees, rocks and props off them
-- (Logic/DuskwoodGen, AshenGen, FrostpeakGen). Empty when the map is not part of the open world.
function PassTerrain.clearings(mapId: string, on: boolean?): { { number } }
	local out: { { number } } = {}
	local offset = WorldLayout.offset(mapId)
	if not offset then
		return out
	end
	local reach = 1072 -- the largest square's half (the Meadows' 1008) and a writer's margin (no Data/Maps: it needs us)
	for _, pass in PassTerrain.forMap(mapId, on) do
		-- the canyon from its land end (S1: the floor of the canyon through the rim)
		local pts = pass.canyonWorld(mapId)
		for i = 1, #pts - 1 do
			local a, b = pts[i], pts[i + 1]
			local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
			local steps = math.max(1, math.ceil(len / 12))
			for k = 0, steps do
				local wx, wz = a[1] + (b[1] - a[1]) * k / steps, a[2] + (b[2] - a[2]) * k / steps
				local _, s = pass.near(wx, wz)
				table.insert(out, { wx - offset.x, wz - offset.z, pass.halfAt(s) + 8 })
			end
		end
		-- S2: and the whole way over the map's square: from the road through the forest to the canyon's mouth (the
		-- pass's floor starts there), on through the rim to the margin
		local s = 0
		while s <= pass.line.length do
			local x, z = TerrainLayers.pointAt(pass.line, s)
			local lx, lz = x - offset.x, z - offset.z
			if math.abs(lx) <= reach and math.abs(lz) <= reach then
				table.insert(out, { lx, lz, pass.halfAt(s) + 8 })
			end
			s += 12
		end
	end
	-- S5: and the beaten paths to the tunnels' mouths and their fronts (Logic/TunnelWay)
	for _, c in TunnelWay.clearings(mapId, on) do
		table.insert(out, c)
	end
	-- 2026-12-17: and round the landmark models standing on the map (Data/WorldModels `clear`)
	for _, c in WorldModels.clearings(mapId, on) do
		table.insert(out, c)
	end
	return out
end

-- S2: the river's surface of the pass that weighs most at (x, z), when it weighs more than half; else nil.
function PassTerrain.waterOver(passes: { Pass }, x: number, z: number, h: number, mask: number?): number?
	local best, pick = 0.5, nil :: Pass?
	for _, pass in passes do
		if pass.shape.river then
			local w = pass.weight(x, z) * (mask or 1)
			if w > best then
				best, pick = w, pass
			end
		end
	end
	return if pick then pick.water(x, z, h) else nil
end

return PassTerrain
