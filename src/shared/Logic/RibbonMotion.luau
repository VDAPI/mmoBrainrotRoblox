--!strict
-- The ribbons of an aura (Data/CosmeticStyles `ribbons`, 2026-12-23): long tapering bands that crawl over the ground and
-- wind round the legs up to the knees. Pure: the one path behind the world (Util/RibbonLook: Beams), the wardrobe's
-- preview (Vfx/PreviewRibbons: small parts, a viewport draws no beams) and the review renders (tools/postac/aury), so the
-- three never drift apart. The frame of the character's root turned to its feet: x right, y up from the ground, z back
-- (the front is -z), studs; `t` in seconds, any start.
--
-- A ribbon is two halves, each one cubic curve from its middle: to its end on the ground and to its tip at the knee.
-- Every `every` seconds they clench: they snap closer, climb to the knees and their rim lights up, then slowly let go.

local RibbonMotion = {}

export type Ribbon = {
	from: number, -- degrees round the character where its end lies on the ground (0 = right, 90 = behind)
	turn: number, -- degrees it winds from there to its tip (below 0: the other way)
	outer: number, -- studs from the axis at its end
	knee: number, -- height of its tip in a clench
}

export type Ribbons = {
	list: { Ribbon },
	inner: number, -- studs from the axis at its tip when let go
	shut: number, -- share of every distance from the axis that is left in a clench
	low: number, -- share of `knee` its tip keeps when let go
	flat: number, -- how much narrower the coil is front to back (1 = a circle): a skirt is wider than deep
	width: number, -- studs of the texture across its middle (the smoke takes about 0.6 of it)
	rim: { number }, -- how much of the rim is seen: let go, clenched (0..1)
	wave: number, -- studs the end on the ground sways by
	creep: number, -- degrees the whole of it goes round in a beat, half of it as it clenches
	every: number, -- the beat: seconds from one clench to the next, and how long they close, hold and open
	close: number,
	hold: number,
	open: number,
	drag: number, -- studs the end is left behind at a full run
	core: number, -- the band's colour (1 or 2, of the cosmetic) and the rim's
	edge: number,
}

-- `d` = the control arm of the curve there, `n` = the way the band's face looks (unit length).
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

RibbonMotion.NODES = 3 -- the end on the ground, the middle, the tip
RibbonMotion.RUN = 16 -- studs per second at which `drag` is whole
RibbonMotion.LIE = 0.2 -- height of the band's middle over the ground: it lies aslant, its lower edge just over it
local WIDTHS = { 0.7, 1, 0.6 } -- share of `width` at every node
local CLIMB = 0.12 -- share of the length lying on the ground
local LEAN = { math.rad(35), math.rad(55) } -- how far the band's face is from straight up: on the ground, at the knee
local OVERLAP = 0.01 -- studs either half starts before the middle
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

-- How much of the rim is seen at a clench of `c`.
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

-- The ribbon's middle line at `u` (0 = its end on the ground, 1 = its tip) and its angle there.
local function path(spec: Ribbons, index: number, u: number, m: Moment): (number, number, number, number)
	local r = spec.list[index]
	local free, c = 1 - u, m.c
	-- the end on the ground sways like a tail, the wave running towards the legs
	local sway = spec.wave * free * math.sin(TAU * (m.t / spec.every + index / 3 - 1.1 * u))
	local radius = (r.outer + (spec.inner - r.outer) * u) * (1 - (1 - spec.shut) * c)
	local angle = math.rad(r.from + r.turn * (u + 0.05 * c * u)) + sway / math.max(1, radius)
	angle += math.rad(spec.creep) * m.gone
	local lift = math.max(0, r.knee * (spec.low + (1 - spec.low) * c) - RibbonMotion.LIE)
	local y = RibbonMotion.LIE + lift * smooth((u - CLIMB) / (1 - CLIMB))
	local left = spec.drag * free * free
	return radius * math.cos(angle) - m.x * left,
		y,
		radius * math.sin(angle) * (1 + (spec.flat - 1) * u) - m.z * left,
		angle
end

-- A curve of a quarter turn and more needs a longer arm than a third of its way, or it cuts the bend.
local function armOf(turn: number): number
	local a = math.abs(math.rad(turn)) / (RibbonMotion.NODES - 1)
	return 4 / 3 * math.tan(a / 4) / a / (RibbonMotion.NODES - 1)
end

local function node(spec: Ribbons, index: number, u: number, m: Moment, width: number): Node
	local a, b = math.max(0, u - STEP), math.min(1, u + STEP)
	local ax, ay, az = path(spec, index, a, m)
	local bx, by, bz = path(spec, index, b, m)
	local px, py, pz, angle = path(spec, index, u, m)
	local arm = armOf(spec.list[index].turn) / (b - a)
	local dx, dy, dz = (bx - ax) * arm, (by - ay) * arm, (bz - az) * arm
	-- the face: aslant between up and away from the character, made square to the band's way
	local lean = LEAN[1] + (LEAN[2] - LEAN[1]) * smooth(u)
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
	for k = 1, RibbonMotion.NODES do
		out[k] = node(spec, index, (k - 1) / (RibbonMotion.NODES - 1), m, WIDTHS[k])
	end
	return out
end

-- The two halves of a ribbon as they are drawn, each from its middle: to the end on the ground, to the tip. The first
-- goes against the ribbon's own way, so its nodes are turned round; `side` = 1 where the outer edge of the band (away
-- from the character) is on the side of way x face, -1 on the other. They overlap by a hair, so no seam shows.
function RibbonMotion.halves(nodes: { Node }): { { a: Node, b: Node, side: number } }
	local function back(n: Node): Node
		local out = table.clone(n)
		out.dx, out.dy, out.dz = -n.dx, -n.dy, -n.dz
		return out
	end
	local function side(n: Node): number
		-- way x face, against the way out from the axis
		local x, z = n.dy * n.nz - n.dz * n.ny, n.dx * n.ny - n.dy * n.nx
		return if x * n.x + z * n.z >= 0 then 1 else -1
	end
	local function early(n: Node): Node
		local by = OVERLAP / math.max(1e-6, math.sqrt(n.dx * n.dx + n.dy * n.dy + n.dz * n.dz))
		n.x, n.y, n.z = n.x - n.dx * by, n.y - n.dy * by, n.z - n.dz * by
		return n
	end
	local down, up = early(back(nodes[2])), early(table.clone(nodes[2]))
	return {
		{ a = down, b = back(nodes[1]), side = side(down) },
		{ a = up, b = nodes[3], side = side(up) },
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

-- A soft stroke of the wardrobe's preview: an oval glow lying along the ribbon, `long` x `wide` studs, `x`..`nz` as a
-- node's; `tone` = 0 the dark smoke, 1 the violet, between them the wisps; `seen` = 0..1.
export type Stroke = {
	x: number,
	y: number,
	z: number,
	dx: number,
	dy: number,
	dz: number,
	nx: number,
	ny: number,
	nz: number,
	long: number,
	wide: number,
	tone: number,
	seen: number,
}

RibbonMotion.PREVIEW_TONE = 0.3 -- how violet the smoke is in the preview: a window is as dark as the smoke itself
-- Of a half: where along it, how far across (share of `width`, outwards), long (share of the half), wide (share of `width`), tone,
-- how much is seen. The smoke first, then its torn strands, the wisps in it and the broken rim (`tone` 1).
local STROKES: { { number } } = {
	{ 0, 0, 0.3, 1.1, 0, 0.75 },
	{ 0.11, 0, 0.3, 1.1, 0, 0.75 },
	{ 0.22, 0, 0.3, 1.05, 0, 0.75 },
	{ 0.33, 0.01, 0.3, 1, 0, 0.75 },
	{ 0.44, 0.02, 0.3, 0.95, 0, 0.75 },
	{ 0.55, 0.06, 0.28, 0.8, 0, 0.75 },
	{ 0.66, 0.15, 0.28, 0.55, 0, 0.75 },
	{ 0.78, 0.24, 0.27, 0.4, 0, 0.6 },
	{ 0.9, 0.31, 0.22, 0.22, 0, 0.55 },
	{ 0.62, -0.2, 0.3, 0.42, 0, 0.55 },
	{ 0.76, -0.26, 0.26, 0.24, 0, 0.5 },
	{ 0.12, -0.12, 0.26, 0.22, 0.6, 0.4 },
	{ 0.38, 0.05, 0.28, 0.2, 0.6, 0.45 },
	{ 0.6, -0.04, 0.22, 0.15, 0.6, 0.4 },
	{ 0, 0.31, 0.24, 0.16, 1, 0.6 },
	{ 0.07, 0.31, 0.24, 0.22, 1, 0.75 },
	{ 0.14, 0.31, 0.24, 0.26, 1, 0.8 },
	{ 0.21, 0.31, 0.24, 0.24, 1, 0.75 },
	{ 0.28, 0.32, 0.22, 0.18, 1, 0.6 },
	{ 0.44, 0.33, 0.22, 0.18, 1, 0.75 },
	{ 0.51, 0.33, 0.24, 0.2, 1, 0.8 },
	{ 0.58, 0.33, 0.22, 0.16, 1, 0.7 },
	{ 0.75, 0.34, 0.22, 0.13, 1, 0.75 },
	{ 0.85, 0.35, 0.22, 0.11, 1, 0.65 },
}

-- The strokes of ribbon `index` at `t` (a viewport draws no beams, Vfx/PreviewRibbons): always as many, in one order.
function RibbonMotion.strokes(spec: Ribbons, index: number, t: number): { Stroke }
	local rim = RibbonMotion.rim(spec, RibbonMotion.clench(spec, t))
	local out: { Stroke } = {}
	for _, half in RibbonMotion.halves(RibbonMotion.nodes(spec, index, t)) do
		local a, b = half.a, half.b
		for _, stroke in STROKES do
			local s, tone = stroke[1], stroke[5]
			local x, y, z = RibbonMotion.between(a, b, s)
			local x0, y0, z0 = RibbonMotion.between(a, b, math.max(0, s - 0.02))
			local x1, y1, z1 = RibbonMotion.between(a, b, math.min(1, s + 0.02))
			local dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
			local size = math.max(1e-6, math.sqrt(dx * dx + dy * dy + dz * dz))
			dx, dy, dz = dx / size, dy / size, dz / size
			local pace = size / (math.min(1, s + 0.02) - math.max(0, s - 0.02)) -- studs of the whole half, as it is here
			local nx, ny, nz = a.nx + (b.nx - a.nx) * s, a.ny + (b.ny - a.ny) * s, a.nz + (b.nz - a.nz) * s
			local along = nx * dx + ny * dy + nz * dz
			nx, ny, nz = nx - along * dx, ny - along * dy, nz - along * dz
			size = math.max(1e-6, math.sqrt(nx * nx + ny * ny + nz * nz))
			nx, ny, nz = nx / size, ny / size, nz / size
			local off = stroke[2] * spec.width * half.side
			table.insert(out, {
				x = x + (dy * nz - dz * ny) * off,
				y = y + (dz * nx - dx * nz) * off,
				z = z + (dx * ny - dy * nx) * off,
				dx = dx,
				dy = dy,
				dz = dz,
				nx = nx,
				ny = ny,
				nz = nz,
				long = stroke[3] * pace,
				wide = stroke[4] * spec.width,
				tone = if tone == 0 then RibbonMotion.PREVIEW_TONE else tone,
				seen = stroke[6] * (if tone == 1 then rim else 1),
			})
		end
	end
	return out
end

return RibbonMotion
