--!strict
-- Builds of the farmland round the city (owner 2026-12-17: "grain fields, small cottages, polished"): the crop strips,
-- hedges, dry-stone walls and fences of Logic/Farmland per furlong, and its hamlets and farmsteads. Pure and
-- deterministic; Logic/TownGen/Outside places the city's ring (its server builds the shell, the client the detail),
-- Logic/LandGen places Mill Vale's (World/LandWriter builds shell and detail on the server, so `lean` draws less).
--
-- Style C (docs/zespol/styl/WZORZEC.md): chunky readable shapes. A standing crop is one slab per 20 studs of its strip
-- following the ground (shell, in the city "far": the patchwork reads from the walls and from afar) with lighter row tops on it (detail);
-- the stubble's stooks stand in rows on straw-painted ground, the mown hay has round bales, the ploughed earth its
-- furrows. Hedges are dark green banks with hedgerow oaks, walls grey dry stone. A hamlet is three to five thatched
-- cottages facing a green with a well and a lantern, each with a fenced garden behind it, and an apple orchard.

local Blueprint = require("./TownGen/Blueprint")
local Farmland = require("./Farmland")
local LowCover = require("./LowCover")
local LowCoverData = require("../Data/LowCover")
local Houses = require("./TownGen/Houses")
local KitSeat = require("./KitSeat")
local Palette = require("./TownGen/Palette")
local Parts = require("./TownGen/Parts")
local Props = require("./TownGen/Props")
local Scarecrow = require("./Scarecrow")

local FarmBuild = {}

type BP = Blueprint.Blueprint
export type Ground = (x: number, z: number) -> number
export type Build = { name: string, bp: BP, at: { x: number, y: number, z: number, rot: number }, tag: string }
export type Options = {
	tags: { field: string, home: string, yard: string },
	lean: boolean?, -- every piece is a server part: fewer rows, no furrows, no hedge tops
	free: ((x: number, z: number) -> boolean)?, -- where a cottage, a tree or a prop may stand (off roads and water)
	-- lean: the strips that still get their rows (seen up close: by the roads and the hamlets)
	rows: ((x: number, z: number) -> boolean)?,
	crossings: { Crossing }?, -- the gates and stiles in the bounds (Data/Town/crossings)
}
type Crossing = { kind: string, x: number, z: number }

local function opt(c: string, m: string, lod: Blueprint.Lod, jitter: number?): Blueprint.Options
	return { c = c, m = m, lod = lod, col = false, q = false, jitter = jitter }
end

-- 2026-12-23 (miasto-plynnosc): a ridge under a stud over the bed or the ground it lies on, over 2000 of them round
-- the city: it casts no shadow (the bed does).
local function ridge(c: string, m: string, jitter: number): Blueprint.Options
	local o = opt(c, m, "detail", jitter)
	o.shadow = false
	return o
end

local HEDGE = "#3B552E"
local HEDGE_TOP = "#4A6A37"
local STONE = "#77716A"
local STONE_CAP = "#8A847A"
local STOOK = "#C9A85C"
local BALE = "#B39B58"
local FURROW = "#5A4532"
local CABBAGE = "#5E8A4A"

-- miasto R24 (2026-12-23, art/zespol/miasto/pola-uprawy and pola-granice v3): the city's fields. Each slab of a strip, each piece
-- of a hedge or a wall is a kit slot (Data/Kit "field:*") laid on the ground: the slab ("far") is the furlong from afar,
-- the Blender module with the rows of ears stands on the client's detail level instead of it, never both
-- (Controllers/TownDetailController). The lean set keeps the slabs and draws no slots.
FarmBuild.FIELD = 25 -- longest module of a strip (made 20 long)
FarmBuild.BOUND = 28 -- longest module of a hedge or a wall (made 24 long)
FarmBuild.GATE = 6.8 -- the opening a gate's posts stand in
local ROOT = { grain = 1, green = 0.3, furrows = 0.4, bound = 0.8 } -- studs of a module under its foot

type GroundY = (number, number) -> number

-- Opens the slot `key` of a module from (ax, az) to (bx, bz): on the mean ground of its ends, tilted along itself and, with
-- `half` (half its width), rolled across; lower where the ground falls away under it deeper than its `root`. Returns the
-- foot of its middle.
local function lay(
	bp: BP,
	key: string,
	ax: number,
	az: number,
	bx: number,
	bz: number,
	gy: GroundY,
	root: number,
	half: number?,
	high: number?,
	wide: number?
): number
	local dx, dz = bx - ax, bz - az
	local flat = math.sqrt(dx * dx + dz * dz)
	local vx, vz = -dz / flat, dx / flat
	local across = half or 1
	local function g(t: number, v: number): number
		return gy(ax + dx * t + vx * v, az + dz * t + vz * v)
	end
	local a0, a1, a2 = g(0, -across), g(0, 0), g(0, across)
	local b0, b1, b2 = g(1, -across), g(1, 0), g(1, across)
	local ya, yb = if half then (a0 + a1 + a2) / 3 else a1, if half then (b0 + b1 + b2) / 3 else b1
	local slope = if half then (a2 + b2 - a0 - b0) / (4 * across) else 0
	-- how high the plane stands over the ground
	local gap = 0
	for i = 0, 4 do
		for j = -1, 1 do
			gap = math.max(gap, ya + (yb - ya) * i / 4 + slope * j * across - g(i / 4, j * across))
		end
	end
	local drop = math.max(0, gap - root * (high or 1) + 0.05)
	local rise = yb - ya
	local y = (ya + yb) / 2 - drop
	bp:beginKit(
		key,
		(ax + bx) / 2,
		y,
		(az + bz) / 2,
		1,
		"detail",
		math.sqrt(flat * flat + rise * rise),
		nil,
		math.deg(math.atan2(rise, flat))
	)
	local slot = bp.kits[#bp.kits]
	slot.ry = math.deg(math.atan2(-dz, dx))
	slot.roll = -math.deg(math.atan(slope))
	slot.high = high
	slot.wide = wide
	return y
end

-- 2026-12-25 (owner: what grows hides the monsters): a strip of standing grain that reaches into a hunting ground
-- (Logic/LowCover) is green and low; the fields nobody fights in keep theirs. By a road alone it stays tall: a field's
-- edge is a road's width off and a rider is taller.
function FarmBuild.pressed(land: string, s: Farmland.Strip): boolean
	local crop = Farmland.CROPS[s.crop]
	if not crop or crop.h <= LowCoverData.UNDER then
		return false
	end
	local n = math.ceil(s.l / 8)
	for k = 0, n do
		local t = s.l * (k / n - 0.5)
		for side = -1, 1 do
			local v = side * s.w / 2
			if LowCover.hunted(land, s.x + s.ux * t - s.uz * v, s.z + s.uz * t + s.ux * v) then
				return true
			end
		end
	end
	return false
end

FarmBuild.lay = lay -- (the Crows' Field's stubble, Logic/MeadowsGen/Landmarks)

-- One strip into the furlong's Blueprint (local = land - at, `gy` the local ground).
local function strip(
	bp: BP,
	land: string,
	s: Farmland.Strip,
	ox: number,
	oz: number,
	gy: (number, number) -> number,
	lean: boolean,
	withRows: boolean
)
	local crop = Farmland.CROPS[s.crop]
	if not crop then
		return
	end
	if FarmBuild.pressed(land, s) then
		s = table.clone(s)
		s.crop = "green"
		crop = Farmland.CROPS.green
	end
	local cx, cz = s.x - ox, s.z - oz
	local ux, uz = s.ux, s.uz
	local vx, vz = -uz, ux
	local n = math.max(1, math.ceil(if lean then s.l / 30 else (s.l - 1.2) / FarmBuild.FIELD))
	local inner = s.w - 1.6
	local function at(t: number, v: number): (number, number)
		return cx + ux * t + vx * v, cz + uz * t + vz * v
	end
	-- every other strip lies the other way round, so the ears of two neighbours lean apart
	local function module(key: string, t0: number, t1: number, root: number, half: number, high: number?, wide: number)
		if s.seed % 4 < 2 then
			t0, t1 = t1, t0
		end
		local ax, az = at(t0, 0)
		local bx, bz = at(t1, 0)
		lay(bp, key, ax, az, bx, bz, gy, root, half, high, wide)
	end
	if crop.h > 0 then
		-- the standing crop: slabs over the ground's lowest point across the strip, rows on top
		local tops: { number } = {}
		local bottoms: { number } = {}
		for k = 0, n do
			local t = -s.l / 2 + 0.6 + (s.l - 1.2) * k / n
			local lo, sum = math.huge, 0
			for _, v in { -inner / 2, 0, inner / 2 } do
				local x, z = at(t, v)
				local g = gy(x, z)
				lo = math.min(lo, g)
				sum += g
			end
			-- with rows the slab stops lower and the row tops stand up out of it (a ridged top, not a board)
			tops[k] = sum / 3 + crop.h - (if withRows then 0.6 else 0)
			bottoms[k] = lo - 0.5
		end
		local rows = math.max(2, math.floor(inner / (if lean then 4 else 3)))
		for k = 0, n - 1 do
			local t0 = -s.l / 2 + 0.6 + (s.l - 1.2) * k / n
			local t1 = -s.l / 2 + 0.6 + (s.l - 1.2) * (k + 1) / n
			local thick = math.max(tops[k] - bottoms[k], tops[k + 1] - bottoms[k + 1])
			local ax, az = at(t0, 0)
			local bx, bz = at(t1, 0)
			if not lean then
				if s.crop == "green" then
					module("field:green", t0, t1, ROOT.green, inner / 2, nil, s.w * 0.98 / 10.86)
				else
					local key = `field:{s.crop}{if (k + s.seed) % 2 == 1 then "B" else ""}`
					module(key, t0, t1, ROOT.grain, inner / 2, crop.h / 2.4, s.w * 0.98 / 11.5)
				end
			end
			bp:beam(
				ax,
				tops[k] - thick / 2,
				az,
				bx,
				tops[k + 1] - thick / 2,
				bz,
				inner,
				opt(crop.c, "Grass", if lean then "shell" else "far", 0.05),
				thick
			)
			-- the rows' tops: a lighter ridge every 3 studs (the lean set: every 4, only where seen up close)
			if withRows then
				for r = 0, rows - 1 do
					local v = -inner / 2 + inner * (r + 0.5) / rows
					local rax, raz = at(t0 + 0.4, v)
					local rbx, rbz = at(t1 - 0.4, v)
					bp:beam(
						rax,
						tops[k] + 0.3,
						raz,
						rbx,
						tops[k + 1] + 0.3,
						rbz,
						1.3,
						ridge(crop.top, "Grass", 0.06),
						1
					)
				end
			end
			if not lean then
				bp:endKit()
			end
		end
		-- now and then a scarecrow among the grain, looking along the strip (the lean set: half as many, the land's budget)
		local every = if lean then 12 else 6
		if s.seed % every == 0 and crop.h >= 2 then
			local x, z = at(s.l * 0.15, 0)
			local yaw = math.deg(math.atan2(-ux, -uz))
			local look = { yaw = yaw, simple = true, mirror = s.seed % (every * 2) == 0 }
			if lean then
				Scarecrow.draw(bp, x, gy(x, z), z, look)
			else
				Scarecrow.place(bp, x, gy(x, z), z, look)
			end
		end
	elseif crop.stooks then
		-- harvested: stooks of sheaves in rows across the stubble
		local step = if lean then 8 else 6.5
		local across: { number } = if lean then { 0 } else { -s.w / 4, s.w / 4 }
		local k = 0
		local t = -s.l / 2 + 3
		while t <= s.l / 2 - 3 do
			for _, v0 in across do
				local v = if lean then (k % 2 - 0.5) * s.w / 2.5 else v0
				local x, z = at(t + (if lean then 0 else (k % 2) * step / 2), v)
				local y = gy(x, z)
				if not lean then
					bp:beginKit("field:stook", x, y, z, 1, "detail")
				end
				bp:add("ball", 1.9, 2.7, 1.9, x, y + 1.05, z, 0, 0, 0, opt(STOOK, "Grass", "detail", 0.08))
				if not lean then
					bp:endKit()
				end
			end
			k += 1
			t += step
		end
	elseif crop.bales then
		-- mown hay: round bales lying about, a haystack at one end
		local rng = bp.rng
		local t = -s.l / 2 + rng:float(4, 9)
		while t <= s.l / 2 - 4 do
			local x, z = at(t, rng:float(-s.w / 2 + 2.5, s.w / 2 - 2.5))
			local y = gy(x, z)
			if not lean then
				bp:beginKit("field:bale", x, y, z, 1, "detail")
			end
			bp:add("cyl", 2.3, 2.7, 2.7, x, y + 1.2, z, 0, rng:float(0, 180), 0, opt(BALE, "Grass", "detail", 0.07))
			if not lean then
				bp:endKit()
			end
			t += rng:float(9, 15)
		end
		local hx, hz = at(-s.l / 2 + 4, 0)
		Parts.haystack(bp, hx, gy(hx, hz), hz, 2.1, "detail")
	elseif crop.furrows and not lean then
		-- ploughed: the furrows' ridges (the earth itself is the terrain's, Logic/Farmland.paint)
		local ridges = math.max(2, math.floor((s.w - 1) / 2.4))
		for k = 0, n - 1 do
			local t0 = -s.l / 2 + 1 + (s.l - 2) * k / n
			local t1 = -s.l / 2 + 1 + (s.l - 2) * (k + 1) / n
			module("field:furrows", t0, t1, ROOT.furrows, (s.w - 1) / 2, nil, (s.w - 0.6) / 12.54)
			for r = 0, ridges - 1 do
				local v = -(s.w - 1) / 2 + (s.w - 1) * (r + 0.5) / ridges
				local ax, az = at(t0, v)
				local bx, bz = at(t1, v)
				bp:beam(ax, gy(ax, az) + 0.1, az, bx, gy(bx, bz) + 0.1, bz, 1, ridge(FURROW, "Ground", 0.05), 0.6)
			end
			bp:endKit()
		end
	end
end

-- A hedge, a dry-stone wall or a fence along a bound, with its trees.
local function bound(
	bp: BP,
	b: Farmland.Bound,
	ox: number,
	oz: number,
	gy: (number, number) -> number,
	lean: boolean,
	free: ((x: number, z: number) -> boolean)?,
	crossings: { Crossing }?
)
	local ax, az, bx, bz = b.ax - ox, b.az - oz, b.bx - ox, b.bz - oz
	local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	local lod: Blueprint.Lod = if lean then "shell" else "far"
	-- the plain look of the bound between two points of it
	local function plain(x0: number, z0: number, x1: number, z1: number)
		local g0, g1 = gy(x0, z0), gy(x1, z1)
		if b.kind == "hedge" then
			bp:beam(x0, g0 + 1, z0, x1, g1 + 1, z1, 2.5, opt(HEDGE, "LeafyGrass", lod, 0.08), 2.8)
			if not lean then
				local top = opt(HEDGE_TOP, "LeafyGrass", "detail", 0.1)
				local y = (g0 + g1) / 2 + 2.5
				bp:add("ball", 3.4, 2.2, 3.4, (x0 + x1) / 2, y, (z0 + z1) / 2, 0, bp.rng:float(0, 90), 0, top)
			end
		else
			bp:beam(x0, g0 + 0.55, z0, x1, g1 + 0.55, z1, 1.5, opt(STONE, "Cobblestone", lod, 0.06), 2)
			if not lean then
				bp:beam(x0, g0 + 1.6, z0, x1, g1 + 1.6, z1, 1.8, opt(STONE_CAP, "Slate", "detail", 0.06), 0.35)
			end
		end
	end
	local function point(t: number): (number, number)
		return ax + (bx - ax) * t / len, az + (bz - az) * t / len
	end
	-- the studs along the bound of the crossings of `kind` on it
	local function crossed(kind: string): { number }
		local out: { number } = {}
		local all: { Crossing } = crossings or {}
		for _, c in all do
			local px, pz = c.x - ox - ax, c.z - oz - az
			local t = (px * (bx - ax) + pz * (bz - az)) / len
			local off = math.abs(px * (bz - az) - pz * (bx - ax)) / len
			if c.kind == kind and off < 1 and t > 0 and t < len then
				table.insert(out, t)
			end
		end
		table.sort(out)
		return out
	end
	-- the modules from `t0` to `t1`, the stiles over their middles
	local stiles: { number } = if b.kind == "wall" then crossed("stile") else {}
	local index = 0
	local function run(t0: number, t1: number)
		local n = math.max(1, math.ceil((t1 - t0) / FarmBuild.BOUND))
		for k = 0, n - 1 do
			local from, to = t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n
			local x0, z0 = point(from)
			local x1, z1 = point(to)
			local y = 0
			if not lean then
				index += 1
				local key = `field:{b.kind}{if index % 2 == 0 then "B" else ""}`
				y = lay(bp, key, x0, z0, x1, z1, gy, ROOT.bound)
			end
			plain(x0, z0, x1, z1)
			if not lean then
				bp:endKit()
			end
			for _, t in stiles do
				if t >= from and t < to then
					bp:beginKit("field:stile", (x0 + x1) / 2, y, (z0 + z1) / 2, 1, "detail")
					bp.kits[#bp.kits].ry = math.deg(math.atan2(-(bz - az), bx - ax))
					bp:endKit()
				end
			end
		end
	end
	if b.kind == "fence" then
		Parts.fence(bp, ax, gy(ax, az), az, bx, gy(bx, bz), bz, "rail")
	else
		local t = 0
		local gates: { number } = if b.kind == "hedge" then crossed("gate") else {}
		for _, gate in gates do
			run(t, gate - FarmBuild.GATE / 2)
			t = gate + FarmBuild.GATE / 2
			local x0, z0 = point(gate - FarmBuild.GATE / 2)
			local x1, z1 = point(t)
			lay(bp, "field:gate", x0, z0, x1, z1, gy, ROOT.bound)
			bp.kits[#bp.kits].x = nil -- never stretched
			plain(x0, z0, x1, z1) -- a whole hedge from afar and without the model
			bp:endKit()
		end
		run(t, len)
	end
	local trees: { { number } } = b.trees or {}
	for _, t in trees do
		local x, z = t[1] - ox, t[2] - oz
		if not free or free(t[1], t[2]) then
			Parts.tree(bp, x, gy(x, z) - 0.3, z, "oak", bp.rng:float(0.95, 1.3), "shell")
		end
	end
end

-- A lantern on a post (warm light: dim by day, glowing at dusk), the kit's lantern where it has one.
local function lantern(bp: BP, x: number, y: number, z: number)
	local h = 6
	local wood = Palette.timber[1].c
	bp:beginProp("prop:lantern", x + 0.65, y, z, 1, "detail")
	bp:box(0.4, h, 0.4, x, y + h / 2, z, opt(wood, "Wood", "detail"))
	bp:box(1.4, 0.3, 0.3, x + 0.5, y + h - 0.2, z, opt(wood, "Wood", "detail"))
	bp:box(0.8, 1, 0.8, x + 1.1, y + h - 1, z, {
		c = "#FFC46E",
		m = "Neon",
		lod = "detail",
		col = false,
		tag = "lamp",
		jitter = 0,
		fxColor = "#FFC46E",
	})
	bp:endKit()
	bp:light(x + 1.1, y + h - 1, z, "#FFC46E", 16, 1, "lamp")
end

local function toWorld(x: number, z: number, rot: number, lx: number, lz: number): (number, number)
	local r = math.rad(rot)
	local c, sn = math.cos(r), math.sin(r)
	return x + c * lx + sn * lz, z - sn * lx + c * lz
end

-- A thatched cottage of the city generator, front (-Z) facing `rot`. `slot` (2026-12-23): one kit slot, the whole Blender
-- house of the city's lots (Data/Kit "house:cottage:<floors>").
local function cottage(
	name: string,
	x: number,
	z: number,
	rot: number,
	w: number,
	d: number,
	floors: number,
	style: string,
	seed: number,
	ground: Ground,
	tag: string,
	slot: boolean?
): Build
	local bp, at = Houses.build(
		{
			id = name,
			kind = style,
			style = style,
			x = x,
			z = z,
			w = w,
			d = d,
			rot = rot,
			floors = floors,
			seed = seed,
		} :: any,
		ground,
		slot
	)
	return { name = name, bp = bp, at = at, tag = tag }
end

-- A garden behind a cottage (its local frame: front -Z): a picket fence on three sides, cabbage rows, an apple tree.
local function garden(bp: BP, w: number, d: number, gy: (number, number) -> number, lean: boolean)
	local z0, z1 = d / 2 + 1, d / 2 + 9
	local x0, x1 = -w / 2 - 0.5, w / 2 + 0.5
	if not lean then
		Parts.fence(bp, x0, gy(x0, z0), z0, x0, gy(x0, z1), z1, "picket")
		Parts.fence(bp, x0, gy(x0, z1), z1, x1, gy(x1, z1), z1, "picket")
		Parts.fence(bp, x1, gy(x1, z1), z1, x1, gy(x1, z0), z0, "picket")
	end
	for r = 0, if lean then 1 else 2 do
		local z = z0 + 2 + r * 2.2
		bp:beam(
			x0 + 2,
			gy(x0 + 2, z) + 0.3,
			z,
			x1 - 4.5,
			gy(x1 - 4.5, z) + 0.3,
			z,
			1.2,
			opt(CABBAGE, "LeafyGrass", "detail", 0.1),
			0.8
		)
	end
	Parts.tree(bp, x1 - 2.2, gy(x1 - 2.2, z1 - 2.5) - 0.2, z1 - 2.5, "apple", 0.9, "shell")
end

-- A hamlet: `n` cottages round a green facing its middle, the green open towards `rot` (the road), a well, a lantern,
-- a cart, a haystack and a woodpile on the green, an orchard behind.
local function hamlet(site: Farmland.Site, ground: Ground, o: Options, out: { Build })
	local lean = o.lean == true
	local free = o.free
	local rng = Blueprint.new(site.seed).rng
	local n = site.n
	local R = if n <= 3 then 21 else 25
	local front = site.rot -- the green opens this way (front vector (-sin, -cos))
	for i = 1, n do
		local a = front + 70 + (i - 1) * (220 / math.max(1, n - 1))
		if n == 1 then
			a = front + 180
		end
		local x, z = site.x, site.z
		local ok = false
		for _, da in { 0, 12, -12, 24, -24 } do
			local ar = math.rad(a + da)
			x, z = site.x - math.sin(ar) * R, site.z - math.cos(ar) * R
			if not free or (free(x, z) and free(toWorld(x, z, a + da + 180, 0, 9))) then
				a += da
				ok = true
				break
			end
		end
		if not ok then
			continue
		end
		local w = 10 + (i % 3) * 1.2
		local d = 8 + (i % 2)
		if not lean then
			-- the plan of the city's Blender cottage (8 x 12, its gable to the green), at its own size
			w, d = 9.4 + (i % 3) * 0.4, 12.6 + (i % 2) * 0.6
		end
		local rot = a + 180 -- facing the green
		local b = cottage(
			`{site.id}_Cottage{i}`,
			x,
			z,
			rot,
			w,
			d,
			if i == 2 and n >= 4 then 2 else 1,
			"cottage",
			site.seed + i * 13,
			ground,
			o.tags.home,
			not lean
		)
		local y0 = b.at.y
		local function gy(lx: number, lz: number): number
			return ground(toWorld(b.at.x, b.at.z, b.at.rot, lx, lz)) - y0
		end
		garden(b.bp, w, d, gy, lean)
		table.insert(out, b)
	end
	-- the green
	local y0 = ground(site.x, site.z)
	local bp = Blueprint.new(site.seed + 7)
	local function gy(lx: number, lz: number): number
		return ground(toWorld(site.x, site.z, site.rot, lx, lz)) - y0
	end
	-- the well on the drawn ground (Logic/KitSeat; the city levels its spot, Logic/TownTerrain.propBases)
	Props.well(bp, 0, KitSeat.seat(ground, site.x, site.z, KitSeat.WELL) - y0, 0, rng:float(0, 90))
	lantern(bp, 4.5, gy(4.5, -3), -3)
	Parts.cart(bp, -7, gy(-7, -6), -6, rng:float(0, 360))
	Parts.haystack(bp, 8, gy(8, 7), 7, 2, "detail")
	Parts.woodpile(bp, -9, gy(-9, 6), 6, 30, 4)
	Parts.bench(bp, 3.5, gy(3.5, 4.5), 4.5, 15, 4)
	-- the orchard behind the hamlet: apple trees in rows
	local ox, oz = 0, R + 20
	for r = 0, if lean then 0 else 1 do
		for c = -2, 2 do
			local lx, lz = ox + c * 8 + (r % 2) * 4, oz + r * 8
			local wx, wz = toWorld(site.x, site.z, site.rot, lx, lz)
			if not free or free(wx, wz) then
				Parts.tree(bp, lx, gy(lx, lz) - 0.2, lz, "apple", rng:float(0.95, 1.15), "shell")
			end
		end
	end
	table.insert(out, {
		name = `{site.id}_Green`,
		bp = bp,
		at = { x = site.x, y = y0, z = site.z, rot = site.rot },
		tag = o.tags.yard,
	})
end

-- A farmstead: the farmhouse and the barn either side of a fenced yard opening towards `rot`, haystacks, a cart, a
-- well, a woodpile, a lantern by the gate, a few apple trees.
local function farmstead(site: Farmland.Site, ground: Ground, o: Options, out: { Build })
	local rot = site.rot
	local hx, hz = toWorld(site.x, site.z, rot, -11, 2)
	table.insert(
		out,
		cottage(`{site.id}_House`, hx, hz, rot + 90, 13, 10, 2, "cottage", site.seed + 1, ground, o.tags.home)
	)
	local bx, bz = toWorld(site.x, site.z, rot, 12, 2)
	table.insert(
		out,
		cottage(`{site.id}_Barn`, bx, bz, rot - 90, 15, 10, 1, "craft", site.seed + 2, ground, o.tags.home)
	)
	local y0 = ground(site.x, site.z)
	local bp = Blueprint.new(site.seed + 3)
	local function gy(lx: number, lz: number): number
		return ground(toWorld(site.x, site.z, rot, lx, lz)) - y0
	end
	-- the yard's fence, open at the front (local -Z)
	local c = { { -20, -12 }, { 20, -12 }, { 20, 14 }, { -20, 14 } }
	Parts.fence(bp, -20, gy(-20, -12), -12, -3, gy(-3, -12), -12, "rail")
	Parts.fence(bp, 3, gy(3, -12), -12, 20, gy(20, -12), -12, "rail")
	for k = 2, 4 do
		local a, b = c[k], c[k % 4 + 1]
		Parts.fence(bp, a[1], gy(a[1], a[2]), a[2], b[1], gy(b[1], b[2]), b[2], "rail")
	end
	local wx, wz = toWorld(site.x, site.z, rot, 0, 6)
	Props.well(bp, 0, KitSeat.seat(ground, wx, wz, KitSeat.WELL) - y0, 6, 20)
	Parts.haystack(bp, 15, gy(15, 10), 10, 2.3, "shell")
	Parts.haystack(bp, 10.5, gy(10.5, 11), 11, 1.8, "detail")
	Parts.cart(bp, -3, gy(-3, -5), -5, 200)
	Parts.woodpile(bp, -12, gy(-12, 11), 11, 0, 5)
	lantern(bp, 3.6, gy(3.6, -13), -13)
	for _, p in { { -26, 18 }, { -18, 22 }, { -10, 20 }, { 26, 20 } } do
		local wx, wz = toWorld(site.x, site.z, rot, p[1], p[2])
		if not o.free or o.free(wx, wz) then
			Parts.tree(bp, p[1], gy(p[1], p[2]) - 0.2, p[2], "apple", 1.05, "shell")
		end
	end
	table.insert(
		out,
		{ name = `{site.id}_Yard`, bp = bp, at = { x = site.x, y = y0, z = site.z, rot = rot }, tag = o.tags.yard }
	)
end

-- Every Build of a land's farmland under the layout (land-relative; `ground` the land's ground).
function FarmBuild.all(land: string, ground: Ground, on: boolean?, o: Options): { Build }
	local out: { Build } = {}
	local lean = o.lean == true
	-- furlongs: their strips and bounds in one Build each
	local groups: { [number]: { strips: { Farmland.Strip }, bounds: { Farmland.Bound } } } = {}
	local order: { number } = {}
	local function group(f: number)
		local g = groups[f]
		if not g then
			g = { strips = {}, bounds = {} }
			groups[f] = g
			table.insert(order, f)
		end
		return g
	end
	for _, s in Farmland.strips(land, on) do
		table.insert(group(s.f).strips, s)
	end
	for _, b in Farmland.bounds(land, on) do
		table.insert(group(b.f).bounds, b)
	end
	table.sort(order)
	for _, f in order do
		local g = groups[f]
		local sx, sz, k = 0, 0, 0
		for _, s in g.strips do
			sx += s.x
			sz += s.z
			k += 1
		end
		for _, b in g.bounds do
			sx += (b.ax + b.bx) / 2
			sz += (b.az + b.bz) / 2
			k += 1
		end
		local cx, cz = sx / k, sz / k
		local y0 = ground(cx, cz)
		local bp = Blueprint.new(f * 131 + 7)
		-- a module, its plain slab and its neighbour ask for the same points
		local known: { [number]: number } = {}
		local function gy(x: number, z: number): number
			local key = math.floor(x * 100 + 0.5) * 1e6 + math.floor(z * 100 + 0.5)
			local y = known[key]
			if not y then
				y = ground(cx + x, cz + z) - y0
				known[key] = y
			end
			return y
		end
		for _, s in g.strips do
			strip(bp, land, s, cx, cz, gy, lean, not lean or (o.rows ~= nil and o.rows(s.x, s.z)))
		end
		for _, b in g.bounds do
			bound(bp, b, cx, cz, gy, lean, o.free, o.crossings)
		end
		table.insert(
			out,
			{ name = `Furlong_{land}_{f}`, bp = bp, at = { x = cx, y = y0, z = cz, rot = 0 }, tag = o.tags.field }
		)
	end
	for _, site in Farmland.sites(land, on) do
		if site.kind == "hamlet" then
			hamlet(site, ground, o, out)
		else
			farmstead(site, ground, o, out)
		end
	end
	return out
end

return FarmBuild
