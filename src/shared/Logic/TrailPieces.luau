--!strict
-- A trail with a shape of its own (Logic/TrailWalk) as a list of flat pieces, with nothing left to work out: for the
-- wardrobe's preview (Vfx/PreviewTrail) and the review renders (tools/postac/slady). The world draws the same things from
-- the same functions with Beams, Trails and small parts (Vfx/TrailFx). Pure.

local TrailWalk = require("./TrailWalk")

local TrailPieces = {}

type Point = { x: number, y: number, z: number }

-- What the sheets need to turn a sail to their own camera (TrailWalk.sail).
export type Sail = { band: TrailWalk.Band, foot: Point, right: Point, share: number }

-- kind: ground = a picture lying round its middle `at`, `ax`..`az` = its side along U (whole), `bx`..`bz` = along V, `n` =
-- the ground's normal; wall = the same standing upright; line = a band from `from` to `to` turned to the camera, `width`
-- wide; stand = a picture upright on `b`, `width` wide, turned about its own height to the camera, its +U on the
-- side `a` points to; star = a square turned to the camera, `width` wide.
export type Piece = {
	kind: "ground" | "wall" | "line" | "stand" | "star",
	texture: string?, -- none: a plain line
	soft: boolean?, -- a line that fades to its edges and is one of a splinter's tail
	x: number,
	y: number,
	z: number,
	a: Point?, -- along U, or the line's start
	b: Point?, -- along V (down), or the line's end
	n: Point?,
	u: { number }?, -- the span of its picture along U
	width: number,
	color: { number }, -- 0..1
	seen: number, -- 0..1
	light: number,
	bright: number,
	shard: boolean?, -- a line: a splinter, its picture's +U towards `b`
	drawn: boolean?, -- a line that has a picture too, but is no splinter
	tip: number?, -- a line: the share of its width and light at `b`
	taper: number?, -- a strip on the ground: the share of its width at its end (a sail keeps its foot down there)
	tilt: number?, -- a stand: radians it leans to its +U, round its foot
	influence: number?, -- LightInfluence
	front: number?, -- studs nearer to the camera it is drawn
	-- along U: it thins out over these shares of its length at its start and its end, to these shares of what is seen
	rims: { number }?,
	sail: Sail?,
	over: { number }?, -- how much of `seen` is left at its start and its end
}

-- Where the curtains ran: a point a frame, the oldest first.
export type Path = { { x: number, y: number, z: number, at: number, run: number } }

local SPARK_TAIL = 8 -- pieces of a splinter's tail at least
local GAP = 0.15 -- studs between two points of a curtain at least
local GLOW = 0.55 -- how much of a star's glow is seen
TrailPieces.GLOW = GLOW
TrailPieces.LEAD = 0.35 -- how far ahead of a splinter's middle its tail starts, share of its length
TrailPieces.STAR_NEAR = 0.5 -- studs a star is drawn nearer to the camera: the ground does not cut its glow
TrailPieces.VEIL_UP = 0.33 -- a veil's middle over its line, share of its height: its hem lies on the line
TrailPieces.ENDS = { 0.12, 0.2 } -- a veil thins out by its stars: over that share of its length, to that much of it
TrailPieces.EDGE = 0.5 -- studs over which the end of a veil still on its way goes out to nothing
TrailPieces.BRANCH = 0.6 -- a star aside is that much smaller

local parsed: { [string]: { number } } = {}
local function rgb(hex: string): { number }
	local known = parsed[hex]
	if known then
		return known
	end
	local out: { number } = {}
	for i = 0, 2 do
		out[i + 1] = (tonumber(string.sub(hex, 2 + 2 * i, 3 + 2 * i), 16) or 0) / 255
	end
	parsed[hex] = out
	return out
end

-- The colour of a list at `u` of a life.
function TrailPieces.tint(colors: { string }, u: number): { number }
	local i, j, f = TrailWalk.tint(#colors, u)
	local a, b = rgb(colors[i]), rgb(colors[j])
	return { a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, a[3] + (b[3] - a[3]) * f }
end

-- The sides of a mark on the ground of `step`: along the run and across it, both in the ground, 1 stud long, turned by
-- the step's own turn and `spin` degrees more (outwards).
function TrailPieces.lay(step: TrailWalk.Step, spin: number?): (Point, Point)
	local dot = step.dx * step.nx + step.dz * step.nz
	local ax, ay, az = step.dx - step.nx * dot, -step.ny * dot, step.dz - step.nz * dot
	local size = math.max(1e-6, math.sqrt(ax * ax + ay * ay + az * az))
	ax, ay, az = ax / size, ay / size, az / size
	-- along x normal: to the right of the run
	local bx, by, bz = ay * step.nz - az * step.ny, az * step.nx - ax * step.nz, ax * step.ny - ay * step.nx
	local turn = step.turn + math.rad(spin or 0) * step.side
	local c, s = math.cos(turn), math.sin(turn)
	return { x = ax * c + bx * s, y = ay * c + by * s, z = az * c + bz * s }, {
		x = bx * c - ax * s,
		y = by * c - ay * s,
		z = bz * c - az * s,
	}
end

-- How a veil `long` studs long thins out at its two ends (Piece.rims); `thin` = TrailWalk.tie's.
function TrailPieces.rims(long: number, thin: number): { number }
	local near, left = TrailPieces.ENDS[1], TrailPieces.ENDS[2]
	return { near, math.clamp(TrailPieces.EDGE / math.max(long, 0.01), near, 0.85), left, left * (thin - 0.12) / 0.88 }
end

-- The same of a band to a step `way` studs from the one before, `long` of them drawn now with its new end `tip` wide
-- (TrailWalk.reach): soft over `edge` while it is on its way, then over the piece it shares with the next one.
function TrailPieces.ends(band: TrailWalk.Band, way: number, long: number, tip: number): { number }
	local come = (tip - band.tip) / (1 - band.tip)
	local out = band.edge + (band.ends * way - band.edge) * come
	local far = math.clamp(out / math.max(long, 0.01), 0.02, 0.8)
	return { math.clamp(band.ends * way / 2 / math.max(long, 0.01), 0.02, 1 - far), far, 0, 0 }
end

-- How much of a piece's `seen` is left at `t` (0..1) of its length.
function TrailPieces.along(piece: Piece, t: number): number
	local much = 1
	local over, rims = piece.over, piece.rims
	if over then
		much = over[1] + (over[2] - over[1]) * t
	end
	if rims then
		much *= rims[3] + (1 - rims[3]) * math.min(1, t / rims[1])
		much *= rims[4] + (1 - rims[4]) * math.min(1, (1 - t) / rims[2])
	end
	return much
end

-- A piece that is not evenly seen along its length, cut into `n` that are (a viewport's picture has one transparency).
function TrailPieces.cut(piece: Piece, n: number): { Piece }
	local a, u = piece.a, piece.u
	if not a or not u or not (piece.over or piece.rims) then
		return { piece }
	end
	local out: { Piece } = {}
	for i = 1, n do
		local t = (i - 0.5) / n
		local part = table.clone(piece)
		part.x, part.y, part.z = piece.x + a.x * (t - 0.5), piece.y + a.y * (t - 0.5), piece.z + a.z * (t - 0.5)
		part.a = { x = a.x / n, y = a.y / n, z = a.z / n }
		part.u = { u[1] + (u[2] - u[1]) * (i - 1) / n, u[1] + (u[2] - u[1]) * i / n }
		part.seen = piece.seen * TrailPieces.along(piece, t)
		local b = piece.b
		if piece.taper and b then
			local wide = 1 + (piece.taper - 1) * t
			part.b = { x = b.x * wide, y = b.y * wide, z = b.z * wide }
			if piece.sail then
				local down = (1 - wide) / 2
				part.x, part.y, part.z = part.x + b.x * down, part.y + b.y * down, part.z + b.z * down
			end
		end
		part.over, part.rims, part.taper = nil, nil, nil
		out[i] = part
	end
	return out
end

-- Whether `mark` is left by `step`.
function TrailPieces.leaves(mark: TrailWalk.Mark, step: TrailWalk.Step, low: boolean): boolean
	return not (mark.soft and (low or step.runner > 0))
end

local function marks(out: { Piece }, state: TrailWalk.State, step: TrailWalk.Step)
	local spec = state.spec
	local age = state.clock - step.born
	for _, mark in spec.marks do
		if not TrailPieces.leaves(mark, step, state.low) then
			continue
		end
		local a, b = TrailPieces.lay(step, (mark.spin or 0) * age / spec.life)
		local size, seen, bright = TrailWalk.mark(mark, spec.life, age)
		local wide, long = size * step.size, size * step.size * (mark.long or 1)
		table.insert(out, {
			kind = "ground" :: any,
			texture = mark.texture,
			x = step.x + step.nx * mark.lift,
			y = step.y + step.ny * mark.lift,
			z = step.z + step.nz * mark.lift,
			a = { x = a.x * long, y = a.y * long, z = a.z * long },
			b = { x = b.x * wide, y = b.y * wide, z = b.z * wide },
			n = { x = step.nx, y = step.ny, z = step.nz },
			width = wide,
			color = TrailPieces.tint(mark.colors, age / spec.life),
			seen = seen * step.seen,
			light = mark.light,
			bright = bright * step.dull,
			influence = mark.influence,
			front = TrailWalk.front(mark, age),
		})
	end
end

-- The strips of ground from the step before to this one.
local function bands(out: { Piece }, state: TrailWalk.State, step: TrailWalk.Step, eye: Point?)
	local spec, before = state.spec, step.before
	if not before then
		return
	end
	local age, old = state.clock - step.born, state.clock - before.born
	for _, band in spec.bands do
		local s0, s1 = TrailWalk.lies(band, spec.life, old), TrailWalk.lies(band, spec.life, age)
		local reach, open, tip = TrailWalk.reach(band, age)
		local most = math.max(s0, s1)
		if most * open <= 0.02 or reach <= 0.02 or (band.soft and state.low) then
			continue
		end
		local x0, y0, z0 = TrailWalk.middle(spec, before)
		local x1, y1, z1 = TrailWalk.middle(spec, step)
		local way = math.sqrt((x1 - x0) ^ 2 + (y1 - y0) ^ 2 + (z1 - z0) ^ 2)
		reach *= 1 + band.ends
		local ax, ay, az = (x1 - x0) * reach, (y1 - y0) * reach, (z1 - z0) * reach
		local nx, ny, nz = (step.nx + before.nx) / 2, (step.ny + before.ny) / 2, (step.nz + before.nz) / 2
		local x, y, z = x0 + ax / 2 + nx * band.lift, y0 + ay / 2 + ny * band.lift, z0 + az / 2 + nz * band.lift
		-- along x normal: to the right of the run, which is down the picture of a strip on the ground
		local bx, by, bz = ay * nz - az * ny, az * nx - ax * nz, ax * ny - ay * nx
		local size, wide = 1 / math.max(1e-6, math.sqrt(bx * bx + by * by + bz * bz)), band.width
		bx, by, bz = bx * size, by * size, bz * size
		local sail: Sail? = nil
		local from, to = 1, tip
		if band.lean then
			local foot = band.foot or 0
			x, y, z = x + bx * foot, y + by * foot, z + bz * foot
			local aside, up = 0, 1
			if eye then
				local ex, ey, ez = eye.x - x, eye.y - y, eye.z - z
				aside, up = ex * bx + ey * by + ez * bz, ex * nx + ey * ny + ez * nz
			end
			from, to = TrailWalk.swells(spec.life, old, age, reach)
			sail = { band = band, foot = { x = x, y = y, z = z }, right = { x = bx, y = by, z = bz }, share = from }
			local lean
			lean, wide = TrailWalk.sail(band, aside, up)
			wide *= from
			local c, s = math.cos(lean), math.sin(lean)
			local ux, uy, uz = bx * c + nx * s, by * c + ny * s, bz * c + nz * s
			x, y, z = x + ux * wide / 2, y + uy * wide / 2, z + uz * wide / 2
			bx, by, bz = -ux, -uy, -uz
		end
		local begin = TrailWalk.start(band, step, state.clock)
		table.insert(out, {
			kind = "ground" :: any,
			sail = sail,
			texture = band.texture,
			x = x,
			y = y,
			z = z,
			a = { x = ax, y = ay, z = az },
			b = { x = bx * wide, y = by * wide, z = bz * wide },
			n = { x = nx, y = ny, z = nz },
			u = { begin, begin + reach / (band.tile or 1) },
			width = wide,
			over = { s0 / most, s1 / most },
			rims = TrailPieces.ends(band, way, way * reach, tip),
			taper = to / from,
			front = if sail and age > TrailWalk.SAIL_FRONT[1] then TrailWalk.SAIL_FRONT[2] else nil,
			influence = band.influence,
			color = TrailPieces.tint(band.colors, (age + old) / 2 / spec.life),
			seen = most * open,
			light = band.light,
			bright = 1,
		})
	end
end

local function stands(out: { Piece }, state: TrailWalk.State, step: TrailWalk.Step)
	local life = state.spec.life
	local age = state.clock - step.born
	for _, stand in state.spec.stands do
		if not TrailWalk.stands(stand, step, state.low) then
			continue
		end
		local tall, wide, seen, float = TrailWalk.stand(stand, life, age)
		if tall <= 0.02 then
			continue
		end
		local size, tilt = TrailWalk.built(stand, step)
		local x, y, z, ux, uz = TrailWalk.place(stand, life, step, age)
		tall *= stand.height * size
		wide *= stand.width * size
		table.insert(out, {
			kind = "stand" :: any,
			texture = stand.texture,
			x = x,
			y = y + float + tall / 2,
			z = z,
			a = { x = ux * wide, y = 0, z = uz * wide },
			b = { x = 0, y = -tall, z = 0 },
			width = wide,
			color = TrailPieces.tint(stand.colors, age / life),
			seen = seen,
			light = stand.light,
			bright = 1,
			tilt = tilt,
			influence = stand.influence,
		})
	end
end

local function star(out: { Piece }, links: TrailWalk.Links, at: Point, share: number, seen: number)
	for _, part in
		{
			{ "glow", links.star.glow, links.star.glowColor, GLOW },
			{ "star", links.star.size, links.star.color, 1 },
		} :: { { any } }
	do
		table.insert(out, {
			kind = "star" :: any,
			texture = part[1],
			x = at.x,
			y = at.y,
			z = at.z,
			width = part[2] * share,
			color = rgb(part[3]),
			seen = seen * part[4],
			light = 1,
			bright = 1,
		})
	end
end

local function tie(
	out: { Piece },
	links: TrailWalk.Links,
	from: Point,
	to: Point,
	reach: number,
	much: number,
	thin: number
): Point
	local tip = {
		x = from.x + (to.x - from.x) * reach,
		y = from.y + (to.y - from.y) * reach,
		z = from.z + (to.z - from.z) * reach,
	}
	table.insert(out, {
		kind = "line" :: any,
		drawn = true,
		texture = links.line.texture,
		x = (from.x + tip.x) / 2,
		y = (from.y + tip.y) / 2,
		z = (from.z + tip.z) / 2,
		a = from,
		b = tip,
		width = links.line.width,
		color = rgb(links.line.color),
		seen = (1 - links.line.alpha) * much,
		tip = thin,
		light = links.line.light,
		bright = 1,
	})
	return tip
end

local function constellation(out: { Piece }, state: TrailWalk.State, step: TrailWalk.Step)
	local spec = state.spec
	local links, at = spec.links, step.star
	if not links or not at then
		return
	end
	local age = state.clock - step.born
	local grow, seen = TrailWalk.star(spec.life, age)
	star(out, links, at, grow * TrailWalk.sized(links, step, false), seen)
	if step.branch and not state.low then
		star(out, links, step.branch, grow * TrailPieces.BRANCH * TrailWalk.sized(links, step, true), seen)
		tie(out, links, at, step.branch, TrailWalk.tie(links, spec.life, age, age))
	end
	local before = step.tied
	local old = if before then state.clock - before.born else 0
	if not before or not before.star or old >= spec.life then
		return
	end
	local reach, much, thin = TrailWalk.tie(links, spec.life, age, old)
	local from = before.star :: Point
	local tip = tie(out, links, from, at, reach, much, thin)
	local veil = links.veil
	if veil then
		local long = math.sqrt((tip.x - from.x) ^ 2 + (tip.z - from.z) ^ 2)
		table.insert(out, {
			kind = "wall" :: any,
			texture = veil.texture,
			x = (from.x + tip.x) / 2,
			y = (from.y + tip.y) / 2 + veil.height * TrailPieces.VEIL_UP,
			z = (from.z + tip.z) / 2,
			a = { x = tip.x - from.x, y = tip.y - from.y, z = tip.z - from.z },
			b = { x = 0, y = -veil.height, z = 0 },
			u = { 0, long / veil.tile },
			width = veil.height,
			rims = TrailPieces.rims(long, thin),
			color = rgb(veil.color),
			seen = (1 - veil.alpha) * much,
			light = veil.light,
			bright = veil.bright,
		})
	end
end

local function splinters(out: { Piece }, state: TrailWalk.State, spec: TrailWalk.Sparks, fine: number)
	for _, spark in state.sparks do
		local age = state.clock - spark.born
		local x, y, z, vx, vy, vz, left, flare = TrailWalk.fly(spec, spark, age)
		local px, py, pz = x, y, z
		for k = 1, fine do
			local back = k / fine * spec.tail.life
			if back > age then
				break
			end
			local qx, qy, qz = TrailWalk.fly(spec, spark, age - back)
			local u = (k - 0.5) / fine
			table.insert(out, {
				kind = "line" :: any,
				soft = true,
				x = (px + qx) / 2,
				y = (py + qy) / 2,
				z = (pz + qz) / 2,
				a = { x = px, y = py, z = pz },
				b = { x = qx, y = qy, z = qz },
				width = spec.tail.width * (1 - u),
				color = rgb(spec.tail.color),
				seen = (1 - spec.tail.alpha) * (1 - u) * left,
				light = 1,
				bright = 1,
			})
			px, py, pz = qx, qy, qz
		end
		if left > 0.02 then
			local before = 1 - 2 * TrailPieces.LEAD
			local behind = 2 - before
			local half = spec.size[2] / 2 / math.max(0.1, math.sqrt(vx * vx + vy * vy + vz * vz))
			table.insert(out, {
				kind = "line" :: any,
				shard = true,
				texture = spec.texture,
				x = x - vx * half * (1 - before),
				y = y - vy * half * (1 - before),
				z = z - vz * half * (1 - before),
				-- it hangs back in its tail (LEAD), so the two make one drop
				a = { x = x - vx * half * behind, y = y - vy * half * behind, z = z - vz * half * behind },
				b = { x = x + vx * half * before, y = y + vy * half * before, z = z + vz * half * before },
				width = spec.size[1] * flare,
				color = TrailPieces.tint(spec.colors, age / spark.life),
				seen = left,
				light = 0.8, -- by day too it is brighter than the grass
				bright = 1,
			})
		end
	end
end

-- Remembers where the curtains of a character at x, z (running dx, dz) are now; `hem` = the height of the ground.
function TrailPieces.track(
	state: TrailWalk.State,
	paths: { Path },
	x: number,
	hem: number,
	z: number,
	dx: number,
	dz: number
)
	for i, curtain in state.spec.curtains do
		local path = paths[i]
		if not path then
			path = {}
			paths[i] = path
		end
		while path[1] and state.clock - path[1].at > curtain.life do
			table.remove(path, 1)
		end
		local side = TrailWalk.sway(curtain, state.run)
		local before = if #path > 1 then path[#path - 1] else nil
		if before and state.run - before.run < GAP then
			table.remove(path) -- the last point goes along until it is far enough
		end
		table.insert(path, {
			x = x - dz * side - dx * curtain.behind,
			y = hem + curtain.low + curtain.height / 2,
			z = z + dx * side - dz * curtain.behind,
			at = state.clock,
			run = state.run,
		})
	end
end

local function curtains(out: { Piece }, state: TrailWalk.State, paths: { Path })
	for i, curtain in state.spec.curtains do
		local path = paths[i]
		if not path or (curtain.soft and state.low) then
			continue
		end
		for k = 2, #path do
			local a, b = path[k - 1], path[k]
			local u = (state.clock - (a.at + b.at) / 2) / curtain.life
			if u >= 1 then
				continue
			end
			local tall, seen = TrailWalk.fold(curtain, math.max(0, u))
			-- its hem climbs where the band opens: along the piece, not in steps from one to the next
			local late = TrailWalk.fold(curtain, math.clamp((state.clock - a.at) / curtain.life, 0, 1))
			local soon = TrailWalk.fold(curtain, math.clamp((state.clock - b.at) / curtain.life, 0, 1))
			table.insert(out, {
				kind = "wall" :: any,
				texture = curtain.texture,
				x = (a.x + b.x) / 2,
				y = (a.y + b.y) / 2,
				z = (a.z + b.z) / 2,
				a = { x = b.x - a.x, y = b.y - a.y + curtain.height * (late - soon) / 2, z = b.z - a.z },
				b = { x = 0, y = -curtain.height * tall, z = 0 },
				u = { a.run / curtain.tile, b.run / curtain.tile },
				width = curtain.height * tall,
				color = TrailPieces.tint(curtain.colors, u),
				seen = seen,
				light = curtain.light,
				bright = 1,
			})
		end
	end
end

-- Everything that is there now, but the particles; `fine` = the pieces of a splinter's tail, `eye` = the camera in the
-- run's own coordinates (none: right behind the runner).
function TrailPieces.list(state: TrailWalk.State, paths: { Path }, fine: number?, eye: Point?): { Piece }
	local out: { Piece } = {}
	for _, step in state.steps do
		bands(out, state, step, eye)
		marks(out, state, step)
		stands(out, state, step)
		constellation(out, state, step)
	end
	if state.spec.sparks then
		splinters(out, state, state.spec.sparks, fine or SPARK_TAIL)
	end
	curtains(out, state, paths)
	return out
end

return TrailPieces
