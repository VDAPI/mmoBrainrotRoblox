--!strict
-- The ribbons of an aura (Data/CosmeticStyles `ribbons`, 2026-12-23): long tapering bands that crawl over the ground and
-- wind round the legs up to the knees. Pure: the one path behind the world (Util/RibbonLook: Beams), the wardrobe's
-- preview (Vfx/PreviewRibbons: small parts, a viewport draws no beams) and the review renders (tools/postac/aury), so the
-- three never drift apart. The frame of the character's root turned to its feet: x right, y up from the ground, z back
-- (the front is -z), studs; `t` in seconds, any start.
--
-- A ribbon is `SPANS` cubic curves through SPANS + 1 nodes: from its end on the ground (node 1) to its tip at the knee.
-- Every `every` seconds they clench: they come closer, climb to the knees and their rim widens, then let go.

local RibbonMotion = {}

export type Ribbon = {
	from: number, -- degrees round the character where its end lies on the ground (0 = right, 90 = behind)
	turn: number, -- degrees it winds from there to its tip (below 0: the other way)
	outer: number, -- studs from the axis at its end
	knee: number, -- height of its tip in a clench
}

export type Ribbons = {
	list: { Ribbon },
	inner: { number }, -- studs from the axis at the legs: let go, clenched
	low: number, -- share of `knee` its tip keeps when let go
	flat: number, -- how much narrower the coil is front to back (1 = a circle): a skirt is wider than deep
	width: number, -- studs at its widest
	rim: { number }, -- studs of the second band seen on each side: let go, clenched
	wave: number, -- studs the end on the ground sways by
	creep: number, -- degrees the whole of it goes round in a beat, most of it as it clenches
	every: number, -- the beat: seconds from one clench to the next, and how long they close, hold and open
	close: number,
	hold: number,
	open: number,
	drag: number, -- studs the end is left behind at a full run
	core: number, -- the band's colour (1 or 2, of the cosmetic) and the rim's
	edge: number,
}

-- `d` = the control arm of the curve there, `n` = the way the band's face looks (unit length), `width` without its rim.
export type Node = {
	x: number,
	y: number,
	z: number,
	dx: number,
	dy: number,
	dz: number,
	nx: number,
	ny: number,
	nz: number,
	width: number,
}

RibbonMotion.SPANS = 3
RibbonMotion.FORKS = 2 -- torn strands of every ribbon: one off its end on the ground, one off its tip
RibbonMotion.RUN = 16 -- studs per second at which `drag` is whole
RibbonMotion.LIE = 0.24 -- height of the band's middle over the ground: it lies aslant, its lower edge just over it
local WIDTHS = { 0, 0.9, 1, 0 } -- share of `width` at every node
local FORK_WIDTH = 0.55 -- of the band where a strand leaves it
local FORK_ANGLE, FORK_OUT, FORK_DOWN = math.rad(13), 0.5, 0.3 -- how far the end of a strand is from the ribbon's own
local COIL = 0.55 -- share of the length after which it is at the legs
local CLIMB = 0.25 -- share of the length lying on the ground
local LEAN = { math.rad(42), math.rad(50) } -- how far the band's face is from straight up: on the ground, at the knee
local STEP = 1e-3
local TAU = math.pi * 2

local function smooth(u: number): number
	local v = math.clamp(u, 0, 1)
	return v * v * (3 - 2 * v)
end

-- How clenched the ribbons are at `t` (0..1).
function RibbonMotion.clench(spec: Ribbons, t: number): number
	local u = t % spec.every
	if u < spec.close then
		return smooth(u / spec.close)
	end
	return 1 - smooth((u - spec.close - spec.hold) / spec.open)
end

-- The studs of rim on each side at a clench of `c`.
function RibbonMotion.rim(spec: Ribbons, c: number): number
	return spec.rim[1] + (spec.rim[2] - spec.rim[1]) * c
end

type Moment = { t: number, c: number, gone: number, x: number, z: number }

local function moment(spec: Ribbons, t: number, vx: number?, vz: number?): Moment
	local x, z = (vx or 0) / RibbonMotion.RUN, (vz or 0) / RibbonMotion.RUN
	local size = math.max(1, math.sqrt(x * x + z * z))
	-- how many beats they have crept: half of the way evenly, half while they close
	local beats = t / spec.every
	local gone = (beats + math.floor(beats) + smooth(t % spec.every / spec.close)) / 2
	return { t = t, c = RibbonMotion.clench(spec, t), gone = gone, x = x / size, z = z / size }
end

-- The ribbon's middle at `u` (0 = its end on the ground, 1 = its tip) and its angle there. `fork` = how much of it is a
-- strand's own way: 1 = the strand at the ground end, 2 = at the tip, 0 = the ribbon itself.
local function path(spec: Ribbons, index: number, u: number, m: Moment, fork: number): (number, number, number, number)
	local r = spec.list[index]
	local free, c = 1 - u, m.c
	-- the end on the ground sways like a tail, the wave running towards the legs
	local sway = spec.wave * free * math.sin(TAU * (m.t / spec.every + index / 3 - 1.1 * u))
	local reach = smooth(u / COIL)
	local inner = spec.inner[1] + (spec.inner[2] - spec.inner[1]) * c
	local radius = r.outer * (1 - 0.14 * c) * (1 - reach) + inner * reach
	local angle = math.rad(r.from + r.turn * (u + 0.05 * c * u)) + sway / math.max(1, radius)
	angle += math.rad(spec.creep) * m.gone
	local lift = math.max(0, r.knee * (spec.low + (1 - spec.low) * c) - RibbonMotion.LIE)
	local y = RibbonMotion.LIE + lift * smooth((u - CLIMB) / (1 - CLIMB))
	if fork > 0 then
		local away = if fork == 1 then 1 - RibbonMotion.SPANS * u else 1 - RibbonMotion.SPANS * free
		away = math.clamp(away, 0, 1) ^ 2
		if fork == 1 then
			radius += FORK_OUT * away
			angle += math.sign(r.turn) * FORK_ANGLE * away
		else
			y -= math.min(FORK_DOWN, 0.6 * lift) * away
			angle -= math.sign(r.turn) * FORK_ANGLE * away
		end
	end
	local left = spec.drag * free * free
	return radius * math.cos(angle) - m.x * left,
		y,
		radius * math.sin(angle) * (1 + (spec.flat - 1) * reach) - m.z * left,
		angle
end

local function node(spec: Ribbons, index: number, u: number, m: Moment, fork: number, width: number): Node
	local a, b = math.max(0, u - STEP), math.min(1, u + STEP)
	local ax, ay, az = path(spec, index, a, m, fork)
	local bx, by, bz = path(spec, index, b, m, fork)
	local px, py, pz, angle = path(spec, index, u, m, fork)
	local arm = 1 / RibbonMotion.SPANS / 3 / (b - a)
	local dx, dy, dz = (bx - ax) * arm, (by - ay) * arm, (bz - az) * arm
	-- the face: aslant between up and away from the character, made square to the band's way
	local lean = LEAN[1] + (LEAN[2] - LEAN[1]) * smooth((u - CLIMB) / (1 - CLIMB))
	local nx, ny, nz = math.sin(lean) * math.cos(angle), math.cos(lean), math.sin(lean) * math.sin(angle)
	local along = (nx * dx + ny * dy + nz * dz) / math.max(1e-9, dx * dx + dy * dy + dz * dz)
	nx, ny, nz = nx - along * dx, ny - along * dy, nz - along * dz
	local size = math.max(1e-6, math.sqrt(nx * nx + ny * ny + nz * nz))
	return {
		x = px,
		y = py,
		z = pz,
		dx = dx,
		dy = dy,
		dz = dz,
		nx = nx / size,
		ny = ny / size,
		nz = nz / size,
		width = spec.width * width,
	}
end

-- The nodes of ribbon `index` at `t` on a character running with `vx`, `vz` (its own frame, studs per second).
function RibbonMotion.nodes(spec: Ribbons, index: number, t: number, vx: number?, vz: number?): { Node }
	local m = moment(spec, t, vx, vz)
	local out: { Node } = {}
	for k = 0, RibbonMotion.SPANS do
		out[k + 1] = node(spec, index, k / RibbonMotion.SPANS, m, 0, WIDTHS[k + 1])
	end
	return out
end

-- The two torn strands of ribbon `index`: each one curve, from its own end on the ground to the ribbon's second node, and
-- from the last but one to its own tip.
function RibbonMotion.forks(spec: Ribbons, index: number, t: number, vx: number?, vz: number?): { { Node } }
	local m = moment(spec, t, vx, vz)
	local n = RibbonMotion.SPANS
	return {
		{ node(spec, index, 0, m, 1, 0), node(spec, index, 1 / n, m, 1, WIDTHS[2] * FORK_WIDTH) },
		{ node(spec, index, 1 - 1 / n, m, 2, WIDTHS[n] * FORK_WIDTH), node(spec, index, 1, m, 2, 0) },
	}
end

-- The point at `s` (0..1) of the curve between two nodes, and the band's width there: what a Beam draws.
function RibbonMotion.between(a: Node, b: Node, s: number): (number, number, number, number)
	local n = 1 - s
	local p0, p1, p2, p3 = n * n * n, 3 * n * n * s, 3 * n * s * s, s * s * s
	return p0 * a.x + p1 * (a.x + a.dx) + p2 * (b.x - b.dx) + p3 * b.x,
		p0 * a.y + p1 * (a.y + a.dy) + p2 * (b.y - b.dy) + p3 * b.y,
		p0 * a.z + p1 * (a.z + a.dz) + p2 * (b.z - b.dz) + p3 * b.z,
		a.width + (b.width - a.width) * s
end

return RibbonMotion
