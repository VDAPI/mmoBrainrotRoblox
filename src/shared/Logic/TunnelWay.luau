--!strict
-- The open world's tunnel ways (S5, docs/zespol/swiat/PLAN.md §1 passes 2 and 3, Data/Terrain/Tunnels): a walked way
-- whose middle runs under the rock between its two mouths, walked through with no loading. Pure (Lune): everything is
-- in world studs from the way's points (Data/WorldWays) and the tunnel's shape, so the server's carving
-- (World/TunnelWriter), the monsters (Data/Spawns), the traps (TunnelTrapService), the light and music of the dark
-- inside (WorldController, MusicController, AmbienceController) and the tests read the same tunnel.
--
--   * the passage: `w` wide, `h` from the floor to the roof, the floor linear between the way points' heights; halls
--     (round rooms on the way), side niches (stash alcoves, collapsed shafts) and a hidden dock (a pool in a hall);
--   * carving (`carve`): a lining of rock round all of it (blocks from the mouth's plane, so nothing bulges over the
--     threshold; balls on top round the roof where the mountain is low), then the air, then the floor written cell
--     by cell (`floorOf`, as World/Build.tunnel);
--   * dressing (`props`): style C, warm lanterns in the cool dark; "smugglers" crates, hammocks, the stash and the
--     dock's boat, "mine" timber sets, rails, carts and the rubble of fallen shafts; a frame at each mouth and a
--     signpost where the path leaves the road;
--   * `darkAt`: how deep inside a point is (0 at a mouth .. 1 past DARK_IN studs), for the cave look of the dark.
-- With the open world off (`on` false, Lune's default) the lists are empty.

local Config = require("../Config")
local TerrainLayers = require("./TerrainLayers")
local Tunnels = require("../Data/Terrain/Tunnels")
local WorldLayout = require("../Data/WorldLayout")
local WorldWays = require("../Data/WorldWays")

local TunnelWay = {}

TunnelWay.STEP = 4 -- studs between the carving's samples along the passage
TunnelWay.SHELL = 7 -- studs of rock lining past the walls
TunnelWay.ROOF = 9 -- studs of rock lining over the roof (the least cover anywhere: tests)
TunnelWay.BELOW = 6 -- studs of lining under the floor
TunnelWay.FLOOR_PAD = 3 -- the floor reaches this far past the passage's walls (under all its air)
TunnelWay.THRESHOLD = 3 -- studs of air past each mouth (an overhang of the cliff is cut back)
TunnelWay.DARK_IN = 26 -- studs inside a mouth where the dark of the rock is whole
TunnelWay.WALL_PAD = 6 -- a map's invisible wall within this of the passage stands on the rock over its roof
TunnelWay.MIN_H = 14 -- the least floor-to-roof height (tests)
TunnelWay.PATH_W = 10 -- width of the beaten path to a mouth

export type Way = WorldWays.Way

export type Hall = {
	x: number,
	z: number,
	y: number,
	r: number,
	h: number,
	s: number,
	-- 2026-12-23: the set that dresses it (Data/Terrain/Tunnels Hall.model) and the pits it cuts in the floor (world x, z)
	model: string?,
	shafts: { Tunnels.Shaft },
}
-- Whether a hall's model is in the place (Util/TownModels.present on the server; nil: none is)
export type Present = (model: string) -> boolean
export type Niche = {
	x: number,
	z: number, -- the niche's far end
	mx: number,
	mz: number, -- where it leaves the passage's wall
	dx: number,
	dz: number, -- into the niche (unit)
	y: number,
	w: number,
	h: number,
	len: number,
	fallen: boolean,
}
export type Dock = { x: number, z: number, y: number, r: number, depth: number }

export type Tunnel = {
	id: string,
	way: Way,
	shape: Tunnels.Tunnel,
	line: TerrainLayers.Line, -- the whole way
	s0: number, -- the first mouth, along the whole way
	s1: number, -- the second mouth
	length: number, -- s1 - s0
	w: number,
	h: number,
	halls: { Hall },
	niches: { Niche },
	dock: Dock?,
}

-- A box for the carving and the props: centre, size (z along the direction dx, dz), material.
export type Box = {
	x: number,
	y: number,
	z: number,
	dx: number,
	dz: number,
	sx: number,
	sy: number,
	sz: number,
}
export type Ball = { x: number, y: number, z: number, r: number }
export type Cylinder = { x: number, y: number, z: number, r: number, h: number } -- upright, centre at its middle
export type Carve = {
	shell: { Box },
	shellBalls: { Ball },
	shellCylinders: { Cylinder },
	air: { Box },
	airCylinders: { Cylinder },
	water: { Cylinder },
}

-- A dressing part (World/TunnelWriter builds it): a block (or a cylinder lying along its z, `shape` "Cylinder") with
-- its colour and terrain-free material; `light` a warm or cool PointLight in it; `collide` false for thin pieces.
export type Prop = Box & {
	kind: string,
	material: string,
	color: { number },
	shape: string?,
	light: { color: { number }, range: number, brightness: number }?,
	collide: boolean,
	pitch: number?, -- degrees the part leans forward (a fallen beam, a tipped cart)
	roll: number?,
	hidden: boolean?, -- an invisible wall (kind "barrier")
	ground: boolean?, -- `y` is over the ground under it (World/TunnelWriter finds it): the signpost by the road
}

export type Trap = {
	id: string,
	way: string,
	kind: string,
	x: number,
	y: number, -- the floor
	z: number,
	r: number,
	roof: number, -- y of the roof over it (the deadfall hangs, the rock falls from there)
	damage: number, -- share of the victim's max HP
	cooldown: number,
	warn: number,
}

local function use(on: boolean?): boolean
	return if on == nil then true else on
end

local function wayById(id: string): Way?
	for _, way in WorldWays do
		if way.id == id then
			return way
		end
	end
	return nil
end

local function lerp(a: number, b: number, t: number): number
	return a + (b - a) * t
end

-- Small deterministic noise for the dressing's jitter (-1..1 from an integer key).
local function jitter(k: number): number
	local v = math.sin(k * 12.9898 + 78.233) * 43758.5453
	return (v - math.floor(v)) * 2 - 1
end

local cache: { [string]: Tunnel } = {}

-- The tunnel of a way (nil when the way has no tunnel shape).
function TunnelWay.get(id: string): Tunnel?
	local cached = cache[id]
	if cached then
		return cached
	end
	local shape = Tunnels[id]
	local way = wayById(id)
	if not shape or not way then
		return nil
	end
	assert(
		#shape.floor == shape.leave - shape.enter + 1,
		`Tunnels {id}: one floor height per point from enter to leave`
	)
	local line = TerrainLayers.line(way.pts)
	local s0, s1 = line.along[shape.enter], line.along[shape.leave]
	local t: Tunnel = {
		id = id,
		way = way,
		shape = shape,
		line = line,
		s0 = s0,
		s1 = s1,
		length = s1 - s0,
		w = shape.w,
		h = shape.h,
		halls = {},
		niches = {},
		dock = nil,
	}
	for _, hall in shape.halls do
		local p = way.pts[hall.at]
		table.insert(t.halls, {
			x = p[1],
			z = p[2],
			y = shape.floor[hall.at - shape.enter + 1],
			r = hall.r,
			h = hall.h,
			s = line.along[hall.at] - s0,
			model = hall.model,
			shafts = {},
		})
		local pits: { Tunnels.Shaft } = hall.shafts or {}
		for _, pit in pits do
			table.insert(
				t.halls[#t.halls].shafts,
				{ x = p[1] + pit.x, z = p[2] + pit.z, hx = pit.hx, hz = pit.hz, depth = pit.depth }
			)
		end
	end
	cache[id] = t
	for _, n in shape.niches do
		local x, z, dx, dz = TerrainLayers.pointAt(line, s0 + n.s)
		-- right of the direction of travel: (-dz, dx)
		local nx, nz = -dz * n.side, dx * n.side
		local mx, mz = x + nx * t.w / 2, z + nz * t.w / 2
		table.insert(t.niches, {
			x = mx + nx * n.len,
			z = mz + nz * n.len,
			mx = mx,
			mz = mz,
			dx = nx,
			dz = nz,
			y = TunnelWay.floorAt(t, n.s),
			w = n.w,
			h = n.h,
			len = n.len,
			fallen = n.fallen,
		})
	end
	local dock = shape.dock
	if dock then
		local p = way.pts[dock.hall]
		local _, _, dx, dz = TerrainLayers.pointAt(line, line.along[dock.hall])
		t.dock = {
			x = p[1] - dz * dock.off + dx * dock.along,
			z = p[2] + dx * dock.off + dz * dock.along,
			y = shape.floor[dock.hall - shape.enter + 1],
			r = dock.r,
			depth = dock.depth,
		}
	end
	return t
end

-- Every tunnel of the layout (empty with the open world off), in the order of Data/WorldWays.
function TunnelWay.all(on: boolean?): { Tunnel }
	local out: { Tunnel } = {}
	if not use(on) then
		return out
	end
	for _, way in WorldWays do
		local t = TunnelWay.get(way.id)
		if t then
			table.insert(out, t)
		end
	end
	return out
end

-- The tunnels whose way touches a map (empty with the open world off).
function TunnelWay.forMap(mapId: string, on: boolean?): { Tunnel }
	local out: { Tunnel } = {}
	for _, t in TunnelWay.all(on) do
		if t.way.from == mapId or t.way.to == mapId then
			table.insert(out, t)
		end
	end
	return out
end

-- The floor's height `s` studs from the first mouth (clamped to the mouths: past them the maps' own ground).
function TunnelWay.floorAt(t: Tunnel, s: number): number
	local shape = t.shape
	local along = t.line.along
	local at = t.s0 + math.clamp(s, 0, t.length)
	for i = shape.enter, shape.leave - 1 do
		if at <= along[i + 1] or i == shape.leave - 1 then
			local seg = along[i + 1] - along[i]
			local f = if seg > 0 then math.clamp((at - along[i]) / seg, 0, 1) else 0
			return lerp(shape.floor[i - shape.enter + 1], shape.floor[i - shape.enter + 2], f)
		end
	end
	return shape.floor[1]
end

-- The point `s` studs from the first mouth: x, z and the unit direction of travel.
function TunnelWay.pointAt(t: Tunnel, s: number): (number, number, number, number)
	return TerrainLayers.pointAt(t.line, t.s0 + s)
end

-- Where (x, z) stands against the passage: the distance to its middle line and `s` (studs from the first mouth;
-- negative before it, past `length` after the second).
function TunnelWay.project(t: Tunnel, x: number, z: number): (number, number)
	local d, s = TerrainLayers.nearest(t.line, x, z)
	return d, s - t.s0
end

local function inHall(t: Tunnel, x: number, z: number, pad: number): Hall?
	for _, hall in t.halls do
		if (x - hall.x) ^ 2 + (z - hall.z) ^ 2 <= (hall.r + pad) ^ 2 then
			return hall
		end
	end
	return nil
end

local function dressed(hall: Hall, present: Present?): boolean
	return present ~= nil and hall.model ~= nil and present(hall.model)
end

-- 2026-12-23: how deep under its hall's floor the pit at (x, z) goes (0 outside every pit, and while the hall's model
-- is not in the place: then nothing is cut). `floorOf` stays the walked floor: the pits are fenced off.
function TunnelWay.shaftDepth(t: Tunnel, x: number, z: number, present: Present?): number
	local deep = 0
	for _, hall in t.halls do
		if #hall.shafts > 0 and dressed(hall, present) then
			for _, pit in hall.shafts do
				if math.abs(x - pit.x) <= pit.hx and math.abs(z - pit.z) <= pit.hz then
					deep = math.max(deep, pit.depth)
				end
			end
		end
	end
	return deep
end

local function inNiche(n: Niche, x: number, z: number, pad: number): boolean
	local rx, rz = x - n.mx, z - n.mz
	local along = rx * n.dx + rz * n.dz
	local across = math.abs(rx * -n.dz + rz * n.dx)
	return along >= -pad - 2 and along <= n.len + pad and across <= n.w / 2 + pad
end

-- The floor under (x, z) when it lies on the passage (within `pad` past its walls, default FLOOR_PAD), a hall or a
-- niche; the dock's pool bed is `depth` lower. nil elsewhere (the maps' own ground). Between the mouths only, and
-- THRESHOLD + pad studs past them (the floor meets the ground at the mouths: tests/tunnelway.spec).
function TunnelWay.floorOf(t: Tunnel, x: number, z: number, pad: number?): number?
	local p = pad or TunnelWay.FLOOR_PAD
	local d, s = TunnelWay.project(t, x, z)
	local y: number? = nil
	local reach = TunnelWay.THRESHOLD + p
	if d <= t.w / 2 + p and s >= -reach and s <= t.length + reach then
		y = TunnelWay.floorAt(t, s)
	end
	local hall = inHall(t, x, z, p)
	if hall then
		y = hall.y
	end
	if y == nil then
		for _, n in t.niches do
			if inNiche(n, x, z, p) then
				y = n.y
				break
			end
		end
	end
	local dock = t.dock
	if y and dock then
		local e = math.sqrt((x - dock.x) ^ 2 + (z - dock.z) ^ 2)
		if e < dock.r then
			-- a bowl: full depth in the middle, the rim at the floor
			local f = math.clamp((dock.r - e) / 3, 0, 1)
			y = dock.y - dock.depth * f
		end
	end
	return y
end

-- The roof over (x, z) when it lies under the tunnel (its passage, a hall, a niche: within `pad` studs past them, s
-- between the mouths), else nil.
function TunnelWay.roofOf(t: Tunnel, x: number, z: number, pad: number?): number?
	local p = pad or 0
	local best: number? = nil
	local d, s = TunnelWay.project(t, x, z)
	if d <= t.w / 2 + p and s >= -p and s <= t.length + p then
		best = TunnelWay.floorAt(t, s) + t.h
	end
	local hall = inHall(t, x, z, p)
	if hall then
		best = math.max(best or -math.huge, hall.y + hall.h)
	end
	for _, n in t.niches do
		if inNiche(n, x, z, p) then
			best = math.max(best or -math.huge, n.y + n.h)
		end
	end
	return best
end

-- The carving of a tunnel (World/TunnelWriter, in this order: shell, shell balls and cylinders, air, air cylinders,
-- floor cells, water). `present`: which halls' models are in the place (their pits are cut).
function TunnelWay.carve(t: Tunnel, present: Present?): Carve
	local out: Carve = { shell = {}, shellBalls = {}, shellCylinders = {}, air = {}, airCylinders = {}, water = {} }
	local step = TunnelWay.STEP
	local n = math.ceil(t.length / step)
	local ballR = t.w / 2 + TunnelWay.SHELL * 0.6
	for i = 0, n - 1 do
		local a = i * step
		local b = math.min(t.length, a + step)
		local mid = (a + b) / 2
		local x, z, dx, dz = TunnelWay.pointAt(t, mid)
		local y = TunnelWay.floorAt(t, mid)
		local len = b - a + 1.5 -- a little overlap at the bends
		-- the lining: from BELOW under the floor to ROOF over the roof, SHELL past each wall
		local bottom, top = y - TunnelWay.BELOW, y + t.h + TunnelWay.ROOF
		table.insert(out.shell, {
			x = x,
			y = (bottom + top) / 2,
			z = z,
			dx = dx,
			dz = dz,
			sx = t.w + 2 * TunnelWay.SHELL,
			sy = top - bottom,
			sz = len,
		})
		-- a rounded back over the roof (only where it cannot bulge past a mouth)
		if mid > ballR + 2 and mid < t.length - ballR - 2 and i % 2 == 0 then
			table.insert(out.shellBalls, { x = x, y = y + t.h + TunnelWay.ROOF - ballR * 0.55, z = z, r = ballR })
		end
		-- the air: from under the floor (the floor cells refill it) to the roof
		table.insert(out.air, {
			x = x,
			y = (y - 4 + y + t.h) / 2,
			z = z,
			dx = dx,
			dz = dz,
			sx = t.w,
			sy = t.h + 4,
			sz = len,
		})
	end
	-- the thresholds: air a little past both mouths (an overhang of the cliff cut back), from a stud over the floor
	for _, edge in { { 0, -1 }, { t.length, 1 } } do
		local s, sign = edge[1], edge[2]
		local x, z, dx, dz = TunnelWay.pointAt(t, s)
		local y = TunnelWay.floorAt(t, s)
		table.insert(out.air, {
			x = x + dx * sign * TunnelWay.THRESHOLD / 2,
			y = y + 1 + (t.h - 1) / 2,
			z = z + dz * sign * TunnelWay.THRESHOLD / 2,
			dx = dx,
			dz = dz,
			sx = t.w,
			sy = t.h - 1,
			sz = TunnelWay.THRESHOLD + 1,
		})
	end
	for _, hall in t.halls do
		local bottom, top = hall.y - TunnelWay.BELOW, hall.y + hall.h + TunnelWay.ROOF
		table.insert(out.shellCylinders, {
			x = hall.x,
			y = (bottom + top) / 2,
			z = hall.z,
			r = hall.r + TunnelWay.SHELL,
			h = top - bottom,
		})
		table.insert(
			out.airCylinders,
			{ x = hall.x, y = (hall.y - 4 + hall.y + hall.h) / 2, z = hall.z, r = hall.r, h = hall.h + 4 }
		)
		-- the pits: rock round and under them, then the air down to their bottom (the floor cells refill the last of it)
		local pits: { Tunnels.Shaft } = if dressed(hall, present) then hall.shafts else {}
		for _, pit in pits do
			local low = hall.y - pit.depth
			table.insert(out.shell, {
				x = pit.x,
				y = (low - TunnelWay.BELOW - 4 + hall.y - 2) / 2,
				z = pit.z,
				dx = 0,
				dz = 1,
				sx = 2 * (pit.hx + TunnelWay.SHELL),
				sy = pit.depth + TunnelWay.BELOW + 2,
				sz = 2 * (pit.hz + TunnelWay.SHELL),
			})
			table.insert(out.air, {
				x = pit.x,
				y = (low - 4 + hall.y + 2) / 2,
				z = pit.z,
				dx = 0,
				dz = 1,
				sx = 2 * pit.hx,
				sy = pit.depth + 6,
				sz = 2 * pit.hz,
			})
		end
	end
	for _, niche in t.niches do
		local cx, cz = (niche.mx + niche.x) / 2, (niche.mz + niche.z) / 2
		local bottom, top = niche.y - TunnelWay.BELOW, niche.y + niche.h + TunnelWay.ROOF
		table.insert(out.shell, {
			x = cx,
			y = (bottom + top) / 2,
			z = cz,
			dx = niche.dx,
			dz = niche.dz,
			sx = niche.w + 2 * TunnelWay.SHELL,
			sy = top - bottom,
			sz = niche.len + TunnelWay.SHELL,
		})
		table.insert(out.air, {
			x = cx - niche.dx * 2,
			y = niche.y - 4 + (niche.h + 4) / 2,
			z = cz - niche.dz * 2,
			dx = niche.dx,
			dz = niche.dz,
			sx = niche.w,
			sy = niche.h + 4,
			sz = niche.len + 4,
		})
	end
	local dock = t.dock
	if dock then
		-- the pool's water: from its bed to a stud under the floor
		local bottom, top = dock.y - dock.depth, dock.y - 1
		table.insert(out.water, { x = dock.x, y = (bottom + top) / 2, z = dock.z, r = dock.r - 1, h = top - bottom })
	end
	return out
end

-- The least rock over the roof anywhere along the passage, from the carving alone (tests: the lining covers the air).
function TunnelWay.cover(t: Tunnel): number
	local c = TunnelWay.carve(t)
	local least = math.huge
	for i, box in c.shell do
		local air = c.air[i]
		if air and i <= math.ceil(t.length / TunnelWay.STEP) then
			least = math.min(least, (box.y + box.sy / 2) - (air.y + air.sy / 2))
		end
	end
	return least
end

-- Dressing ---------------------------------------------------------------------------------------------------------

local WOOD = { 96, 68, 46 }
local WOOD_DARK = { 62, 44, 32 }
local WOOD_PALE = { 140, 108, 74 }
local IRON = { 78, 78, 84 }
local ROPE = { 168, 142, 100 }
local CLOTH = { 120, 98, 78 }
local CLOTH_RED = { 128, 52, 44 }
local STONE = { 92, 90, 96 }
local ORE = { 110, 96, 88 }
local GOLD = { 196, 160, 72 }
local WARM = { 255, 172, 96 } -- the lanterns (style C: warm light in the cool dark)
local COOL = { 120, 170, 255 } -- the ore crystals' glow

type PropOpts = {
	material: string?,
	color: { number }?,
	shape: string?,
	collide: boolean?,
	light: { color: { number }, range: number, brightness: number }?,
	pitch: number?,
	roll: number?,
	ground: boolean?,
	hidden: boolean?,
}

local function prop(
	out: { Prop },
	kind: string,
	x: number,
	y: number,
	z: number,
	dx: number,
	dz: number,
	sx: number,
	sy: number,
	sz: number,
	o: PropOpts?
)
	local opts: PropOpts = o or {}
	table.insert(out, {
		kind = kind,
		x = x,
		y = y,
		z = z,
		dx = dx,
		dz = dz,
		sx = sx,
		sy = sy,
		sz = sz,
		material = opts.material or "Wood",
		color = opts.color or WOOD,
		shape = opts.shape,
		collide = opts.collide ~= false,
		light = opts.light,
		pitch = opts.pitch,
		roll = opts.roll,
		ground = opts.ground,
		hidden = opts.hidden,
	})
end

-- The frame: at `s` along the passage, `off` studs right of the middle (negative: left), `up` over the floor.
local function at(t: Tunnel, s: number, off: number, up: number): (number, number, number, number, number)
	local x, z, dx, dz = TunnelWay.pointAt(t, s)
	return x - dz * off, TunnelWay.floorAt(t, s) + up, z + dx * off, dx, dz
end

local function lantern(out: { Prop }, t: Tunnel, s: number, side: number, up: number?)
	local off = side * (t.w / 2 - 1.4)
	local x, y, z, dx, dz = at(t, s, off, up or 10)
	-- an iron bracket from the wall and the lantern hanging from it
	local bx, _, bz = at(t, s, side * (t.w / 2 - 0.5), 0)
	prop(
		out,
		"lanternBracket",
		(x + bx) / 2,
		y + 1.2,
		(z + bz) / 2,
		dx,
		dz,
		0.25,
		0.25,
		1,
		{ material = "Metal", color = IRON, collide = false }
	)
	prop(out, "lantern", x, y, z, dx, dz, 0.9, 1.3, 0.9, {
		material = "Neon",
		color = WARM,
		collide = false,
		light = { color = WARM, range = 22, brightness = 1.6 },
	})
	prop(
		out,
		"lanternCap",
		x,
		y + 0.85,
		z,
		dx,
		dz,
		1.2,
		0.3,
		1.2,
		{ material = "Metal", color = IRON, collide = false }
	)
end

local function crate(out: { Prop }, x: number, y: number, z: number, dx: number, dz: number, size: number, k: number)
	local tint = if k % 3 == 0 then WOOD_PALE else WOOD
	prop(out, "crate", x, y + size / 2, z, dx, dz, size, size, size, { color = tint })
end

local function barrel(out: { Prop }, x: number, y: number, z: number, dx: number, dz: number)
	-- an upright cylinder: a Cylinder part lies along its x, so it is stood up by the roll
	prop(out, "barrel", x, y + 1.6, z, dx, dz, 3.2, 2.6, 2.6, { shape = "Cylinder", color = WOOD_DARK, roll = 90 })
end

-- A stack of contraband against a wall at `s` (side -1 / +1).
local function stack(out: { Prop }, t: Tunnel, s: number, side: number, k: number)
	local off = side * (t.w / 2 - 2.4)
	local x, y, z, dx, dz = at(t, s, off, 0)
	crate(out, x, y, z, dx, dz, 3, k)
	local x2, _, z2 = at(t, s + 3.4, off, 0)
	crate(out, x2, y, z2, dx, dz, 2.6, k + 1)
	crate(out, x, y + 3, z, dx, dz, 2.4, k + 2)
	local x3, _, z3 = at(t, s - 3.2, side * (t.w / 2 - 2), 0)
	barrel(out, x3, y, z3, dx, dz)
	-- a sack slumped by the pile
	local x4, _, z4 = at(t, s + 6.2, side * (t.w / 2 - 2), 0)
	prop(out, "sack", x4, y + 0.9, z4, dx, dz, 2, 1.8, 1.6, { material = "Fabric", color = CLOTH, collide = false })
end

-- A timber set of the mine: two props by the walls and a cap over them.
local function timberSet(out: { Prop }, t: Tunnel, s: number, cracked: boolean)
	for _, side in { -1, 1 } do
		local x, y, z, dx, dz = at(t, s, side * (t.w / 2 - 0.9), 0)
		prop(out, "timberProp", x, y + (t.h - 1.2) / 2, z, dx, dz, 1.3, t.h - 1.2, 1.3, { color = WOOD })
	end
	local x, y, z, dx, dz = at(t, s, 0, t.h - 1.2)
	prop(out, if cracked then "crackedCap" else "timberCap", x, y, z, dx, dz, t.w, 1.3, 1.4, {
		color = if cracked then WOOD_DARK else WOOD,
		roll = if cracked then 5 else nil,
	})
end

-- Rails of the mine along the passage's middle, sleepers every 4 studs (thin: no collision).
local function rails(out: { Prop }, t: Tunnel, from: number, to: number)
	local s = from
	while s < to do
		local b = math.min(to, s + 12)
		local mid = (s + b) / 2
		for _, side in { -1, 1 } do
			local x, y, z, dx, dz = at(t, mid, side * 2.2, 0.2)
			prop(
				out,
				"rail",
				x,
				y,
				z,
				dx,
				dz,
				0.35,
				0.35,
				b - s + 0.4,
				{ material = "Metal", color = IRON, collide = false }
			)
		end
		s = b
	end
	s = from + 2
	while s < to do
		local x, y, z, dx, dz = at(t, s, 0, 0.05)
		prop(out, "sleeper", x, y, z, dx, dz, 6, 0.3, 1, { color = WOOD_DARK, collide = false })
		s += 4
	end
end

local function cart(out: { Prop }, x: number, y: number, z: number, dx: number, dz: number, tipped: boolean)
	local roll = if tipped then 70 else nil
	prop(out, "cart", x, y + 2.6, z, dx, dz, 4.4, 3, 6.4, { material = "Metal", color = IRON, roll = roll })
	prop(
		out,
		"cartOre",
		x,
		y + 4.2,
		z,
		dx,
		dz,
		3.8,
		0.8,
		5.6,
		{ material = "Slate", color = ORE, roll = roll, collide = false }
	)
	if not tipped then
		for _, w in { { -1, -1 }, { 1, -1 }, { -1, 1 }, { 1, 1 } } do
			-- a wheel: a cylinder along the axle (across the rails)
			local wx, wz = x - dz * w[1] * 2.2 + dx * w[2] * 2.2, z + dx * w[1] * 2.2 + dz * w[2] * 2.2
			prop(
				out,
				"wheel",
				wx,
				y + 0.9,
				wz,
				-dz,
				dx,
				0.5,
				1.8,
				1.8,
				{ shape = "Cylinder", material = "Metal", color = IRON, collide = false, roll = 0 }
			)
		end
	end
end

-- The rubble and broken beams at the far end of a collapsed shaft (or a stash in an alcove).
local function nicheDress(out: { Prop }, n: Niche, k: number)
	local function p(along: number, across: number): (number, number)
		return n.mx + n.dx * along - n.dz * across, n.mz + n.dz * along + n.dx * across
	end
	if n.fallen then
		for i = 0, 4 do
			local ax, az = p(n.len - 2 - i * 1.4, jitter(k + i) * (n.w / 2 - 2))
			local size = 4.5 - i * 0.6
			prop(out, "rubble", ax, n.y + size * 0.4, az, n.dx, n.dz, size, size * 0.8, size, {
				material = "Slate",
				color = STONE,
				roll = jitter(k + i + 9) * 25,
				pitch = jitter(k + i + 17) * 20,
			})
		end
		local bx, bz = p(n.len * 0.55, 0)
		prop(
			out,
			"fallenBeam",
			bx,
			n.y + n.h * 0.45,
			bz,
			-n.dz,
			n.dx,
			1.2,
			1.2,
			n.w + 1,
			{ color = WOOD_DARK, roll = 32 }
		)
		local cx, cz = p(1.2, 0)
		-- the shaft's last standing set at its mouth
		for _, side in { -1, 1 } do
			local sx, sz = p(1.2, side * (n.w / 2 - 0.8))
			prop(out, "timberProp", sx, n.y + (n.h - 1) / 2, sz, n.dx, n.dz, 1.1, n.h - 1, 1.1, { color = WOOD })
		end
		prop(out, "timberCap", cx, n.y + n.h - 1, cz, -n.dz, n.dx, 1.2, 1.2, n.w, { color = WOOD })
	else
		-- the stash: a chest, crates and a lantern
		local cx, cz = p(n.len - 2.5, 0)
		prop(out, "chest", cx, n.y + 1.2, cz, -n.dx, -n.dz, 3.6, 2.4, 2.4, { color = WOOD_DARK })
		prop(
			out,
			"chestBand",
			cx,
			n.y + 1.3,
			cz,
			-n.dx,
			-n.dz,
			3.7,
			0.4,
			2.5,
			{ material = "Metal", color = GOLD, collide = false }
		)
		for i = 0, 2 do
			local ax, az = p(n.len - 4 - i * 0.5, (i - 1) * 3.2)
			if i ~= 1 then
				crate(out, ax, n.y, az, n.dx, n.dz, 2.6, k + i)
			end
		end
		local lx, lz = p(n.len - 1, n.w / 2 - 1.2)
		prop(out, "lantern", lx, n.y + 6, lz, n.dx, n.dz, 0.8, 1.2, 0.8, {
			material = "Neon",
			color = WARM,
			collide = false,
			light = { color = WARM, range = 14, brightness = 1.2 },
		})
	end
end

-- The frame of a mouth: two posts and a lintel at the threshold, lanterns on both posts.
local function mouth(out: { Prop }, t: Tunnel, s: number, inward: number)
	local beam = if t.shape.theme == "mine" then WOOD else WOOD_DARK
	local post = 1.6
	for _, side in { -1, 1 } do
		local x, y, z, dx, dz = at(t, s + inward * 0.8, side * (t.w / 2 + 0.2), 0)
		prop(out, "mouthPost", x, y + (t.h + 1) / 2 - 0.5, z, dx, dz, post, t.h + 1, post, { color = beam })
		local lx, ly, lz = at(t, s - inward * 1.2, side * (t.w / 2 - 0.6), 9)
		prop(out, "lantern", lx, ly, lz, dx, dz, 1, 1.4, 1, {
			material = "Neon",
			color = WARM,
			collide = false,
			light = { color = WARM, range = 24, brightness = 1.8 },
		})
		prop(
			out,
			"lanternCap",
			lx,
			ly + 0.9,
			lz,
			dx,
			dz,
			1.3,
			0.3,
			1.3,
			{ material = "Metal", color = IRON, collide = false }
		)
	end
	local x, y, z, dx, dz = at(t, s + inward * 0.8, 0, t.h + 0.4)
	prop(out, "mouthLintel", x, y, z, dx, dz, t.w + 4, 1.8, 2, { color = beam })
	-- a plank over the lintel: the mark of the way (no words: the map names the pass)
	local px, py, pz = at(t, s - inward * 0.4, 0, t.h - 1.6)
	prop(out, "mouthBoard", px, py, pz, dx, dz, 7, 1.6, 0.3, { color = WOOD_PALE, collide = false })
	if t.shape.theme == "mine" then
		-- a second set a little in, and a tipped cart with a spoil heap outside
		timberSet(out, t, s + inward * 6, false)
		local cx, cy, cz = at(t, s - inward * 7, t.w / 2 + 3, 0)
		cart(out, cx, cy, cz, dx, dz, true)
		local hx, hy, hz = at(t, s - inward * 9, -(t.w / 2 + 5), 0)
		prop(out, "spoil", hx, hy + 1.2, hz, dx, dz, 7, 3, 6, { material = "Slate", color = ORE, roll = 8, pitch = 6 })
		prop(
			out,
			"spoil",
			hx + dx * 3,
			hy + 0.8,
			hz + dz * 3,
			dx,
			dz,
			4.5,
			2,
			4,
			{ material = "Slate", color = ORE, roll = -10 }
		)
	else
		-- a net hung half across the opening, crates left outside
		local nx, ny, nz = at(t, s + inward * 0.2, -(t.w / 4), t.h - 5)
		prop(
			out,
			"net",
			nx,
			ny,
			nz,
			dx,
			dz,
			t.w / 2 - 1,
			8,
			0.2,
			{ material = "Fabric", color = ROPE, collide = false }
		)
		local cx, cy, cz = at(t, s - inward * 5, t.w / 2 + 2, 0)
		crate(out, cx, cy, cz, dx, dz, 3, 5)
		crate(out, cx + dx * 3.4, cy, cz + dz * 3.4, dx, dz, 2.6, 6)
		barrel(out, cx - dx * 3.2, cy, cz - dz * 3.2, dx, dz)
	end
end

local SIGN_OUT = 16 -- studs along the path: off the road it leaves

-- The signpost where the path leaves the road: a post, two arm boards toward the mouth, a lantern on top.
local function signpost(out: { Prop }, t: Tunnel)
	local i = t.shape.sign
	local p, q = t.way.pts[i], t.way.pts[i + 1]
	local dx, dz = q[1] - p[1], q[2] - p[2]
	local len = math.max(1e-6, math.sqrt(dx * dx + dz * dz))
	dx, dz = dx / len, dz / len
	-- beside the path's start, off its left edge
	-- (2027-01-01: the path starts in the middle of a road; the post stood there and riders ran through it)
	local side = TunnelWay.PATH_W / 2 + 3
	local x, z = p[1] + dx * SIGN_OUT + dz * side, p[2] + dz * SIGN_OUT - dx * side
	prop(out, "signPost", x, 4, z, dx, dz, 0.8, 8, 0.8, { color = WOOD_DARK, ground = true })
	prop(
		out,
		"signArm",
		x + dx * 1.8,
		6.4,
		z + dz * 1.8,
		-dz,
		dx,
		0.25,
		1.1,
		4,
		{ color = WOOD_PALE, collide = false, ground = true }
	)
	prop(
		out,
		"signArm",
		x + dx * 1.6,
		5.1,
		z + dz * 1.6,
		-dz,
		dx,
		0.25,
		1,
		3.4,
		{ color = WOOD_PALE, collide = false, ground = true }
	)
	prop(out, "lantern", x, 8.6, z, dx, dz, 0.9, 1.3, 0.9, {
		material = "Neon",
		color = WARM,
		collide = false,
		light = { color = WARM, range = 18, brightness = 1.4 },
		ground = true,
	})
end

-- Where along the way a hall starts and ends (its wall crosses the passage's middle).
local function hallSpan(t: Tunnel, hall: Hall): (number, number)
	local from, to = hall.s, hall.s
	local function within(s: number): boolean
		local x, z = TunnelWay.pointAt(t, s)
		return (x - hall.x) ^ 2 + (z - hall.z) ^ 2 < hall.r * hall.r
	end
	while from > 0 and within(from) do
		from -= 1
	end
	while to < t.length and within(to) do
		to += 1
	end
	return from, to
end

-- The hidden dock's pool may reach past its hall's wall (the water runs in under the rock): an invisible wall along the
-- hall's edge from the pool's bed to over the floor, so nobody swims in under it.
local function dockWall(out: { Prop }, t: Tunnel)
	local dock = t.dock
	if not dock then
		return
	end
	local hall = inHall(t, dock.x, dock.z, 0)
	if not hall then
		return
	end
	local r = hall.r - 0.5
	local STEPS = 90
	local len = 2 * math.pi * r / STEPS
	for i = 0, STEPS - 1 do
		local a = (i + 0.5) / STEPS * 2 * math.pi
		local ux, uz = math.cos(a), math.sin(a)
		local x, z = hall.x + ux * r, hall.z + uz * r
		if (x - dock.x) ^ 2 + (z - dock.z) ^ 2 < (dock.r + 1) ^ 2 then
			local low, high = dock.y - dock.depth - 1, dock.y + 1
			-- across the way out (its length along z)
			prop(out, "barrier", x, (low + high) / 2, z, -uz, ux, 1, high - low, len + 0.4, { hidden = true })
		end
	end
end

-- The dressing of a tunnel (world studs; a prop with `ground` stands `y` over the ground: World/TunnelWriter).
-- `present`: which halls' models are in the place: those halls keep only what the model does not bring.
function TunnelWay.props(t: Tunnel, present: Present?): { Prop }
	local out: { Prop } = {}
	local theme = t.shape.theme
	local L = t.length
	-- lanterns on alternate walls, not in the halls (they get their own)
	local side, k = 1, 0
	local s = t.shape.lanternStep / 2
	while s < L - 8 do
		local x, z = TunnelWay.pointAt(t, s)
		if not inHall(t, x, z, 2) then
			lantern(out, t, s, side, nil)
			side = -side
		end
		s += t.shape.lanternStep
	end
	mouth(out, t, 0, 1)
	mouth(out, t, L, -1)
	if theme == "mine" then
		-- timber sets every 16 studs (some cracked: the rockfalls are under them), rails all the way, three carts
		s = 12
		while s < L - 10 do
			local x, z = TunnelWay.pointAt(t, s)
			if not inHall(t, x, z, 4) then
				local cracked = false
				for _, trap in t.shape.traps do
					if math.abs(trap.s - s) < 8 then
						cracked = true
					end
				end
				timberSet(out, t, s, cracked)
			end
			s += 16
		end
		-- the rails all the way, but for the halls whose model lays its own on the same line
		local from = -18
		for _, hall in t.halls do
			if dressed(hall, present) then
				local a, b = hallSpan(t, hall)
				rails(out, t, from, a)
				from = b
			end
		end
		rails(out, t, from, L + 18)
		for i, cs in { 58, 176, 250 } do
			-- never on the open floor of a hall: past it instead
			for _, hall in t.halls do
				local a, b = hallSpan(t, hall)
				if cs > a - 4 and cs < b + 4 then
					cs = b + 27
				end
			end
			local x, y, z, dx, dz = at(t, cs, 0, 0)
			cart(out, x, y, z, dx, dz, i == 2)
		end
		-- the ore's cool glow in the walls (style C: the cool of the rock against the warm lanterns)
		s = 30
		k = 0
		while s < L - 20 do
			k += 1
			local sd = if k % 2 == 0 then 1 else -1
			local x, y, z, dx, dz = at(t, s, sd * (t.w / 2 - 0.3), 3 + (k % 3) * 2.5)
			-- (in a hall the passage's wall is open air: the hall's own are in hallProps)
			if not inHall(t, x, z, 0) then
				prop(out, "crystal", x, y, z, dx, dz, 0.9, 2.6, 0.9, {
					material = "Neon",
					color = COOL,
					collide = false,
					roll = sd * 25,
					light = if k % 2 == 0 then { color = COOL, range = 10, brightness = 0.8 } else nil,
				})
			end
			s += 37
		end
	else
		-- contraband against the walls every 70 studs or so, ropes and pegs
		s = 40
		k = 0
		while s < L - 30 do
			k += 1
			local x, z = TunnelWay.pointAt(t, s)
			if not inHall(t, x, z, 6) then
				stack(out, t, s, if k % 2 == 0 then 1 else -1, k * 7)
			end
			s += 68
		end
	end
	for i, n in t.niches do
		nicheDress(out, n, i * 31)
	end
	for _, hall in t.halls do
		if not dressed(hall, present) then
			TunnelWay.hallProps(out, t, hall)
		end
	end
	dockWall(out, t)
	-- the traps' looks: a tripwire and the net of crates over it, or a cracked prop with rubble under it
	for i, trap in t.shape.traps do
		local x, y, z, dx, dz = at(t, trap.s, trap.side, 0)
		if trap.kind == "deadfall" then
			prop(
				out,
				"tripwire",
				x,
				y + 0.7,
				z,
				-dz,
				dx,
				0.12,
				0.12,
				t.w - 1,
				{ material = "Fabric", color = ROPE, collide = false }
			)
			for _, sd in { -1, 1 } do
				local px, _, pz = at(t, trap.s, trap.side + sd * (t.w / 2 - 0.6), 0)
				prop(out, "peg", px, y + 0.6, pz, dx, dz, 0.4, 1.2, 0.4, { color = WOOD_DARK, collide = false })
			end
			local hx, hy, hz = at(t, trap.s, trap.side, t.h - 3)
			prop(
				out,
				"deadfallNet",
				hx,
				hy,
				hz,
				dx,
				dz,
				8,
				2.6,
				6,
				{ material = "Fabric", color = ROPE, collide = false }
			)
			crate(out, hx, hy - 1, hz, dx, dz, 2.2, i)
			prop(
				out,
				"deadfallLog",
				hx,
				hy + 1.2,
				hz,
				-dz,
				dx,
				1.4,
				1.4,
				t.w - 2,
				{ color = WOOD_DARK, shape = "Cylinder", collide = false, roll = 0 }
			)
		else
			for j = 0, 2 do
				local rx, ry, rz = at(t, trap.s + (j - 1) * 2.4, trap.side + jitter(i * 5 + j) * 4, 0)
				prop(
					out,
					"rubble",
					rx,
					ry + 0.5,
					rz,
					dx,
					dz,
					1.8,
					1,
					1.6,
					{ material = "Slate", color = STONE, collide = false, roll = jitter(i + j) * 30 }
				)
			end
		end
	end
	signpost(out, t)
	return out
end

-- A hall's dressing: the smugglers' den (hammocks, the table, the stash, the dock's jetty and boat) or the mine's
-- winch hall (the winch over a fallen shaft, sacks of ore, a tool rack); lanterns round its wall.
function TunnelWay.hallProps(out: { Prop }, t: Tunnel, hall: Hall)
	local _, _, dx, dz = TerrainLayers.pointAt(t.line, t.s0 + hall.s)
	local function p(along: number, across: number): (number, number)
		return hall.x + dx * along - dz * across, hall.z + dz * along + dx * across
	end
	local y = hall.y
	-- 2026-12-23: a big hall (over 36) takes more lanterns round its wall, and four on posts off the way
	local around = math.max(6, math.floor(hall.r / 5))
	for i = 0, around - 1 do
		local a = (i + 0.5) / around * math.pi * 2
		local lx, lz = hall.x + math.cos(a) * (hall.r - 1.5), hall.z + math.sin(a) * (hall.r - 1.5)
		prop(out, "lantern", lx, y + 11, lz, dx, dz, 1, 1.4, 1, {
			material = "Neon",
			color = WARM,
			collide = false,
			light = { color = WARM, range = 24, brightness = 1.6 },
		})
	end
	local dock = t.dock
	if hall.r > 36 then
		for _, q in { { -1, -1 }, { -1, 1 }, { 1, -1 }, { 1, 1 } } do
			local lx, lz = p(q[1] * hall.r * 0.4, q[2] * hall.r * 0.42)
			if dock and (lx - dock.x) ^ 2 + (lz - dock.z) ^ 2 < (dock.r + 2) ^ 2 then
				continue
			end
			prop(out, "lanternPost", lx, y + 4, lz, dx, dz, 0.8, 8, 0.8, { color = WOOD_DARK })
			prop(out, "lantern", lx, y + 8.6, lz, dx, dz, 1, 1.4, 1, {
				material = "Neon",
				color = WARM,
				collide = false,
				light = { color = WARM, range = 26, brightness = 1.6 },
			})
		end
	end
	if t.shape.theme == "smugglers" then
		-- hammocks between posts along the far wall (left of the way)
		for i = 0, 3 do
			local along = -12 + i * 8
			local ax, az = p(along, -(hall.r - 7))
			local bx, bz = p(along, -(hall.r - 1.5))
			for _, q in { { ax, az }, { bx, bz } } do
				prop(out, "hammockPost", q[1], y + 3.5, q[2], dx, dz, 0.7, 7, 0.7, { color = WOOD_DARK })
			end
			prop(out, "hammock", (ax + bx) / 2, y + 3.2, (az + bz) / 2, -dz, dx, 2.4, 0.4, 5.4, {
				material = "Fabric",
				color = if i % 2 == 0 then CLOTH else CLOTH_RED,
				collide = false,
				pitch = 4,
			})
		end
		-- the table with a lantern and stools, off the way's line
		local tx, tz = p(-6, -10)
		prop(out, "table", tx, y + 2.6, tz, dx, dz, 6, 0.5, 3.6, { color = WOOD_PALE })
		prop(out, "tableLeg", tx, y + 1.2, tz, dx, dz, 4.6, 2.4, 2.2, { color = WOOD_DARK })
		prop(out, "lantern", tx + dx * 1.5, y + 3.5, tz + dz * 1.5, dx, dz, 0.7, 1, 0.7, {
			material = "Neon",
			color = WARM,
			collide = false,
			light = { color = WARM, range = 14, brightness = 1.2 },
		})
		for _, o in { { -4.5, 0 }, { 4.5, 0 } } do
			local sx, sz = tx + dx * o[1], tz + dz * o[1]
			prop(out, "stool", sx, y + 0.9, sz, dx, dz, 1.6, 1.8, 1.6, { color = WOOD })
		end
		-- the stash: crates and barrels along the right wall, before the dock (none over its water); two chests
		local a0 = -20
		if dock and hall.r > 36 then
			a0 = -hall.r * 0.78 -- a wider pool: the stash further before it
		end
		for i = 0, 5 do
			local a = a0 + i * 3.6
			local cx, cz = p(a, math.sqrt((hall.r - 4) ^ 2 - a * a) - (i % 2) * 2.5)
			if dock and (cx - dock.x) ^ 2 + (cz - dock.z) ^ 2 < (dock.r + 1.5) ^ 2 then
				continue
			end
			if i % 3 == 2 then
				barrel(out, cx, y, cz, dx, dz)
			else
				crate(out, cx, y, cz, dx, dz, 3, i + 11)
			end
		end
		for i, o in { { -18, hall.r - 9 }, { 16, -(hall.r - 9) } } do
			local cx, cz = p(o[1], o[2])
			prop(out, "chest", cx, y + 1.2, cz, dx, dz, 3.6, 2.4, 2.4, { color = WOOD_DARK })
			prop(
				out,
				"chestBand",
				cx,
				y + 1.3,
				cz,
				dx,
				dz,
				3.7,
				0.4,
				2.5,
				{ material = "Metal", color = GOLD, collide = false }
			)
			if i == 1 then
				prop(
					out,
					"coins",
					cx + dz * 2.4,
					y + 0.2,
					cz - dx * 2.4,
					dx,
					dz,
					1.6,
					0.3,
					1.2,
					{ material = "Metal", color = GOLD, collide = false }
				)
			end
		end
		if dock then
			-- the jetty from the pool's edge out over it and the boat moored to it
			local ux, uz = dock.x - hall.x, dock.z - hall.z
			local ul = math.max(1e-6, math.sqrt(ux * ux + uz * uz))
			ux, uz = ux / ul, uz / ul
			local shore, head = math.max(5, ul - dock.r - 4), ul + 3
			local jm = (shore + head) / 2
			prop(
				out,
				"jetty",
				hall.x + ux * jm,
				y + 0.4,
				hall.z + uz * jm,
				ux,
				uz,
				4,
				0.5,
				head - shore,
				{ color = WOOD_PALE }
			)
			for _, sd in { -1, 1 } do
				local px, pz = dock.x - ux * 3 - uz * sd * 1.8, dock.z - uz * 3 + ux * sd * 1.8
				prop(out, "jettyPile", px, y - 1.5, pz, ux, uz, 0.8, 4.6, 0.8, { color = WOOD_DARK })
			end
			local bx, bz = dock.x + uz * 3, dock.z - ux * 3
			prop(out, "boat", bx, y - 0.6, bz, ux, uz, 3.4, 1.4, 9, { color = WOOD_DARK })
			prop(out, "boatSeat", bx, y - 0.1, bz, ux, uz, 3, 0.3, 1, { color = WOOD_PALE, collide = false })
			prop(
				out,
				"rope",
				(bx + dock.x - ux * 3) / 2,
				y + 0.2,
				(bz + dock.z - uz * 3) / 2,
				uz,
				-ux,
				0.2,
				0.2,
				3.4,
				{ material = "Fabric", color = ROPE, collide = false }
			)
		end
	else
		-- the winch over a fallen shaft on the left: a drum on two trestles, rubble round the shaft's mouth
		local wx, wz = p(2, -(hall.r - 8))
		for _, sd in { -1, 1 } do
			prop(out, "winchTrestle", wx + dx * sd * 3, y + 3, wz + dz * sd * 3, dx, dz, 1, 6, 4, { color = WOOD })
		end
		prop(
			out,
			"winchDrum",
			wx,
			y + 5.4,
			wz,
			dx,
			dz,
			6,
			2.4,
			2.4,
			{ shape = "Cylinder", color = WOOD_DARK, roll = 0 }
		)
		prop(
			out,
			"winchRope",
			wx,
			y + 2.4,
			wz - 0,
			dx,
			dz,
			0.25,
			5,
			0.25,
			{ material = "Fabric", color = ROPE, collide = false }
		)
		for i = 0, 5 do
			local a = i / 6 * math.pi * 2
			local rx, rz = wx + math.cos(a) * 4.5 - dz * 6, wz + math.sin(a) * 4.5 + dx * 6
			prop(
				out,
				"rubble",
				rx,
				y + 1,
				rz,
				dx,
				dz,
				3,
				2,
				2.6,
				{ material = "Slate", color = STONE, roll = jitter(i * 3) * 30 }
			)
		end
		-- sacks of ore and a tool rack on the right
		for i = 0, 4 do
			local sx, sz = p(-10 + i * 3, hall.r - 5 - (i % 2) * 2)
			prop(
				out,
				"oreSack",
				sx,
				y + 1,
				sz,
				dx,
				dz,
				2.2,
				2,
				1.8,
				{ material = "Fabric", color = CLOTH, collide = false }
			)
		end
		local rx, rz = p(10, hall.r - 3)
		prop(out, "toolRack", rx, y + 3, rz, dx, dz, 6, 6, 0.6, { color = WOOD })
		for i = 0, 2 do
			prop(
				out,
				"pick",
				rx + dx * (i - 1) * 1.8,
				y + 3,
				rz + dz * (i - 1) * 1.8,
				dx,
				dz,
				0.3,
				4.4,
				0.3,
				{ material = "Metal", color = IRON, collide = false, roll = 12 }
			)
		end
		-- a timber ring round the roof
		for i = 0, 5 do
			local a = i / 6 * math.pi * 2
			local px, pz = hall.x + math.cos(a) * (hall.r - 1), hall.z + math.sin(a) * (hall.r - 1)
			local thick = math.max(1.4, hall.h / 18)
			prop(out, "timberProp", px, y + (hall.h - 1) / 2, pz, dx, dz, thick, hall.h - 1, thick, { color = WOOD })
		end
		-- the ore's cool glow in the hall's wall between the props
		for i = 0, 2 do
			local a = (i + 0.25) / 3 * math.pi * 2
			local cx, cz = hall.x + math.cos(a) * (hall.r - 0.3), hall.z + math.sin(a) * (hall.r - 0.3)
			prop(out, "crystal", cx, y + 3 + i * 2.5, cz, dx, dz, 1.2, 3.4, 1.2, {
				material = "Neon",
				color = COOL,
				collide = false,
				roll = 25,
				light = { color = COOL, range = 14, brightness = 0.8 },
			})
		end
	end
end

-- The beaten paths: from the way's first point (on the road) to the first mouth and from the second mouth to the way's
-- end, as world polylines with their map.
export type Path = { map: string, pts: { { number } }, width: number, material: string }
function TunnelWay.paths(t: Tunnel): { Path }
	local before, after = {}, {}
	for i = 1, t.shape.enter do
		table.insert(before, t.way.pts[i])
	end
	for i = t.shape.leave, #t.way.pts do
		table.insert(after, t.way.pts[i])
	end
	return {
		{ map = t.way.from, pts = before, width = TunnelWay.PATH_W, material = t.shape.path },
		{ map = t.way.to, pts = after, width = TunnelWay.PATH_W, material = t.shape.path },
	}
end

-- 2026-12-26: the ground (world studs) World/TunnelWriter may write or read for every tunnel: squares along
-- its way (the paths to the mouths, the passage) as wide as the largest hall or side passage reaches.
function TunnelWay.grounds(on: boolean?): { { x1: number, z1: number, x2: number, z2: number } }
	local out = {}
	for _, t in TunnelWay.all(on) do
		local wide = t.w + 48
		for _, hall in t.halls do
			wide = math.max(wide, hall.r + 48)
		end
		for _, niche in t.shape.niches do
			wide = math.max(wide, t.w + niche.len + 48)
		end
		-- the paths outside are only painted, a few studs wide; the passage's floor and rock reach past its halls
		local mouths = wide + 24
		local s, step = 0, 24
		while s <= t.line.length + step do
			local x, z = TerrainLayers.pointAt(t.line, math.min(s, t.line.length))
			local inside = s > t.s0 - mouths and s < t.s1 + mouths
			local r = if inside then wide else TunnelWay.PATH_W / 2 + step
			table.insert(out, { x1 = x - r, z1 = z - r, x2 = x + r, z2 = z + r })
			s += step
		end
	end
	return out
end

-- Places a map's generators keep their trees, rocks and props off (map-relative { x, z, r }): the paths to the mouths,
-- the mouths' fronts and the signpost.
function TunnelWay.clearings(mapId: string, on: boolean?): { { number } }
	local out: { { number } } = {}
	local offset = WorldLayout.offset(mapId)
	if not offset then
		return out
	end
	for _, t in TunnelWay.forMap(mapId, on) do
		for _, path in TunnelWay.paths(t) do
			if path.map ~= mapId then
				continue
			end
			local line = TerrainLayers.line(path.pts)
			local s = 0
			while s <= line.length do
				local x, z = TerrainLayers.pointAt(line, s)
				table.insert(out, { x - offset.x, z - offset.z, path.width / 2 + 6 })
				s += 10
			end
		end
		for i, side in { t.way.from, t.way.to } do
			if side == mapId then
				local x, z = TunnelWay.pointAt(t, if i == 1 then 0 else t.length)
				table.insert(out, { x - offset.x, z - offset.z, t.w / 2 + 14 })
			end
		end
	end
	return out
end

-- How deep inside a tunnel the world point is: (weight 0..1, the look's cave map, the way id); 0 off every tunnel. A
-- point counts when it lies on the passage, a hall or a niche (and under its roof, when `y` is given).
function TunnelWay.darkAt(x: number, z: number, y: number?, on: boolean?): (number, string?, string?)
	for _, t in TunnelWay.all(on) do
		local roof = TunnelWay.roofOf(t, x, z, 2)
		if roof and (y == nil or y < roof + 4) then
			local _, s = TunnelWay.project(t, x, z)
			local depth = math.min(s, t.length - s)
			local w = TerrainLayers.smoothstep(depth / TunnelWay.DARK_IN)
			return w, t.shape.look, t.id
		end
	end
	return 0, nil, nil
end

-- Monsters ---------------------------------------------------------------------------------------------------------

-- The monster groups of the tunnels on a map (Data/Spawns types; map-relative), empty with the open world off. They
-- wait at their places (`post`) on the floor (`under`: MonsterService stands them by a short ray, not the map's
-- height function, which is the mountain over the tunnel).
function TunnelWay.spawners(mapId: string, on: boolean?): { any }
	local out: { any } = {}
	local layout = use(on)
	local offset = WorldLayout.offset(mapId)
	if not offset then
		return out
	end
	for _, t in TunnelWay.forMap(mapId, layout) do
		local cfg = (Config.Tunnels :: any)[t.id]
		for i, g in t.shape.groups do
			if not cfg or g.map ~= mapId then
				continue
			end
			local x, y, z = at(t, g.s, g.side, 1)
			local hall = inHall(t, x, z, 0)
			if hall then
				y = hall.y + 1
			end
			local elite = g.elite == true
			local count = if elite then 1 else cfg.size
			local members = table.create(count, g.kinds[1])
			for k = 2, count do
				members[k] = g.kinds[(k - 1) % #g.kinds + 1]
			end
			local level = if elite then cfg.eliteLevel else cfg.level
			local back = if elite then cfg.eliteRespawn else cfg.respawn
			table.insert(out, {
				id = `{t.id}_{i}`,
				monster = g.kinds[1],
				members = members,
				variant = if elite then "elite" else "normal",
				level = { min = level[1], max = level[2] },
				position = { x = x - offset.x, y = y, z = z - offset.z },
				radius = g.radius or 6,
				count = count,
				respawn = { min = back[1], max = back[2] },
				post = true,
				under = true,
				tunnel = t.id,
			})
		end
	end
	return out
end

-- The traps of every tunnel (empty with the open world off).
function TunnelWay.traps(on: boolean?): { Trap }
	local out: { Trap } = {}
	for _, t in TunnelWay.all(on) do
		local cfg = (Config.Tunnels :: any)[t.id]
		for i, trap in t.shape.traps do
			local x, y, z = at(t, trap.s, trap.side, 0)
			table.insert(out, {
				id = `{t.id}_trap{i}`,
				way = t.id,
				kind = trap.kind,
				x = x,
				y = y,
				z = z,
				r = trap.r,
				roof = y + t.h,
				damage = if cfg then cfg.trapDamage else 0,
				cooldown = if cfg then cfg.trapCooldown else 10,
				warn = if cfg then cfg.trapWarn else 1,
			})
		end
	end
	return out
end

-- Whether a world point stands in a trap's reach (on its floor: within the trap's radius and a body's height over it).
function TunnelWay.inTrap(trap: Trap, x: number, y: number, z: number): boolean
	return (x - trap.x) ^ 2 + (z - trap.z) ^ 2 <= trap.r * trap.r and y >= trap.y - 2 and y <= trap.y + 8
end

return table.freeze(TunnelWay)
