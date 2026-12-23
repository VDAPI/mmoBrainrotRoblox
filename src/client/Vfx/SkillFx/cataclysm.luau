--!strict
-- Cataclysm's pieces (Data/SkillFx/cataclysm). The motion: a leap with the arms flung over the whole circle (0.29-0.40), they
-- rake it together (0.545), both hands clench it at the hit (0.60) and the weapon is slammed down 0.2 s later.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)
local SkillBolt = require(script.Parent.Parent.SkillBolt)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local rng = SgKit.rng
local pieces: { [string]: Fx.Piece } = {}

local ARMS = 3
local PLATES = 10 -- slabs of the ground round the hole
local QUIET = 0.08 -- seconds of nothing after the hit
local SLAM = 0.2 -- the first fang waits for the weapon
local SPIN = -5 -- rad/s of the whirlpool, the way the streams turn
local HOLE = Color3.fromHex("#15100F")
local ICE_LIGHT = Color3.fromHex("#C4ECFF") -- the two faces of a fang of ice
local ICE_SHADE = Color3.fromHex("#2F78C4")

local function sizes(ctx: Fx.Ctx, at: Vector3?): (Vector3, number)
	return SgKit.ground(at or Vector3.zero), math.clamp(ctx.radius, 6, 20)
end

local function interval(ctx: Fx.Ctx): number
	return tonumber(ctx.skill.interval) or 0.6
end

-- The cast's school; its flames stay matter, not light: added to a blue sky they turn pink.
local function schoolOf(ctx: Fx.Ctx): Fx.School
	local m = table.clone(Fx.school(ctx))
	if m.el == "fire" then
		m.emission = 0.2
	end
	return m
end

-- How far the cast has come: 0 at its first wave, 1 at its last.
local function progress(ctx: Fx.Ctx): number
	return math.clamp((ctx.wave - 1) / math.max(1, ctx.waves - 1), 0, 1)
end

-- What slides to the middle over the ground from a ring of radius `r`.
local function slide(
	ctx: Fx.Ctx,
	g: Vector3,
	r: number,
	key: string,
	color: Color3,
	rate: number,
	seconds: number,
	o: any
)
	local life = o.life or 0.7
	o.life = { life * 0.8, life }
	o.shape = "cylinder"
	o.surface = true
	o.inward = true
	o.area = V(r * 2, 0.4, r * 2)
	o.spread = 8
	o.speed = { r / life * 0.75, r / life }
	return Fx.stream(ctx, SgKit.fixedFrame(g + UP * (o.up or 0.8)), key, color, rate, seconds, o)
end

pieces.cataclysm_crumble = function(ctx: Fx.Ctx)
	if not ctx.aim then
		return
	end
	local m = schoolOf(ctx)
	local g, r = sizes(ctx, ctx.aim)
	local start = math.min(0.24, ctx.seconds * 0.4)
	local left = ctx.seconds - start
	SgKit.after(start, function()
		if Fx.cut(ctx) then
			return
		end
		local function live(): Vector3?
			return if Fx.cut(ctx) then nil else g
		end
		SgKit.disc(
			g,
			"glow",
			r * 0.75,
			HOLE,
			{ seconds = left, from = 0.2, grow = 1, fadeIn = 0.1, alpha = 0.25, hold = 0.95 }
		)
		SgKit.disc(g, "cracks", r * 1.05, m.body, {
			seconds = left,
			from = 1.25,
			grow = 0.7,
			fadeIn = 0.05,
			alpha = 0.1,
			hold = 0.9,
			follow = live,
		})
		-- the rim is torn up all round...
		Fx.dust(ctx, CFrame.new(g + UP * 0.4), c.DUST, 40, 4.2, {
			shape = "cylinder",
			surface = true,
			inward = true,
			area = V(r * 2, 0.2, r * 2),
			spread = 40,
			speed = { 3, 9 },
			accel = V(0, 6, 0),
		})
		-- ...and the stones start to slide
		slide(ctx, g, r, "debris", c.ROCK, 80, left - 0.12, {
			life = 0.5,
			sizeSeq = ns(0, 2.1, 0.8, 1.3, 1, 0),
			alpha = { 0, 0 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0,
		})
		slide(ctx, g, r, m.key, m.body, 46, left - 0.12, {
			life = 0.4,
			colorSeq = m.seq,
			sizeSeq = ns(0, 0.8, 0.4, 2.4 * m.size, 1, 0.4),
			alpha = { 0.1, 0.6 },
			rot = m.rot,
			emission = m.emission,
		})
	end)
end

-- The ground round the hole, broken into slabs that lean in and slip a step down with every wave; the last wave throws them
-- out again.
local function plates(ctx: Fx.Ctx, g: Vector3, r: number, seconds: number)
	type Plate = { a: number, far: number, tall: number, wide: number, twist: number, parts: { BasePart } }
	local step = interval(ctx)
	local list: { Plate } = {}
	local n = if ctx.simple then PLATES // 2 else PLATES
	for i = 1, n do
		local tint = c.DUST_DARK:Lerp(c.ROCK, rng:NextNumber(0, 0.7))
		list[i] = {
			a = (i + rng:NextNumber(-0.2, 0.2)) / n * math.pi * 2,
			far = r * (if i % 2 == 0 then 0.98 else 0.8),
			tall = rng:NextNumber(1.9, 2.9) * r / 12,
			wide = rng:NextNumber(3, 4.4) * r / 12,
			twist = rng:NextNumber(-0.35, 0.35),
			parts = {
				Pool.part("Block", tint, Vector3.one, Enum.Material.Slate, 0),
				Pool.part("Wedge", tint:Lerp(c.ASH, 0.3), Vector3.one, Enum.Material.Slate, 0),
			},
		}
	end
	local last = (ctx.waves - 1) * step
	local flight = 0.75
	SgKit.over(math.max(seconds, last + flight), function(_u: number, t: number): boolean?
		-- waves slipped so far, each a quick jerk
		local k = math.min(math.floor(t / step), ctx.waves - 1)
		local slip = math.clamp((t - k * step) / 0.22, 0, 1)
		local down = (k + slip * slip * (3 - 2 * slip)) / ctx.waves
		local fly = if ctx.waves > 1 then math.clamp((t - last) / flight, 0, 1) else 0
		for i, p in list do
			local a = p.a - down * 0.9 -- (round with the whirlpool)
			local out = V(math.cos(a), 0, math.sin(a))
			local far = p.far * (1 - 0.6 * down)
			local lean = -(0.25 + 0.75 * down)
			local high = p.tall * (-0.12 - 0.25 * down)
			if fly > 0 then
				local s = fly * flight
				far += (9 + i % 3 * 4) * s * r / 12
				high += (17 + i % 4 * 3) * s - 34 * s * s
				lean += (5 + i % 3 * 2) * s
			end
			local at = g + out * far
			local f = CFrame.lookAt(at, at + out)
				* CFrame.Angles(0, p.twist, 0)
				* CFrame.new(0, high, 0)
				* CFrame.Angles(-lean, 0, 0)
			local split = 0.56 + 0.14 * math.sin(i * 1.3)
			for h, part in p.parts do
				local side = if h == 1 then 1 else -1
				local w = p.wide * (if h == 1 then split else 1 - split)
				part.Size = V(0.8, p.tall * (if h == 1 then 1 else 0.84), w)
				part.CFrame = f
					* CFrame.new(side * w / 2, part.Size.Y / 2, 0)
					* CFrame.Angles(0, -side * math.pi / 2, 0)
				part.Transparency = math.clamp((fly - 0.75) / 0.25, 0, 1)
			end
		end
		return nil
	end, function()
		for _, p in list do
			for _, part in p.parts do
				Pool.release(part)
			end
		end
	end)
end

pieces.cataclysm_funnel = function(ctx: Fx.Ctx)
	local m = schoolOf(ctx)
	local g, r = sizes(ctx, ctx.at)
	local seconds = ctx.waves * interval(ctx) + 0.25
	local now, turned = 0, 0
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		-- it turns faster and faster
		turned += (t - now) * (2.5 + 3 * t / seconds)
		now = t
		return nil
	end)
	-- a whirlpool in the ground, winding inwards, and the hole in its middle
	SgKit.disc(g, "swirl", r * 1.12, m.body:Lerp(m.deep, 0.25), {
		seconds = seconds + 0.6,
		from = 1.2,
		grow = 0.1,
		fadeIn = 0.05,
		alpha = 0.02,
		spin = SPIN,
		hold = 0.8,
		to = m.deep,
	})
	SgKit.disc(g, "glow", r * 0.8, HOLE, {
		seconds = seconds + 0.5,
		from = 0.4,
		grow = 0.08,
		fadeIn = 0.02,
		alpha = 0,
		hold = 0.85,
		lift = 0.45,
	})
	plates(ctx, g, r, seconds)
	-- the dark in it: something thick and black turning under the edge
	Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.2), "smoke", HOLE, 38, seconds - 0.2, {
		area = V(r * 0.62, 0.2, r * 0.62),
		shape = "disc",
		speed = { 0, 0.3 },
		life = { 0.5, 0.7 },
		sizeSeq = ns(0, r * 0.2, 1, r * 0.34),
		alphaSeq = ns(0, 1, 0.2, 0.05, 0.7, 0.15, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { 60, 160 },
		emission = 0,
		zOffset = -1.5,
	})
	SgKit.after(QUIET, function()
		local left = seconds - QUIET
		for i = 1, ARMS do
			if ctx.simple and i == 2 then
				continue
			end
			local base = i / ARMS * math.pi * 2
			-- from the raised rim round and down into the hole; the last moment swallows its own tail
			local function arm(u: number): Vector3?
				local gone = math.clamp((now - seconds + 0.3) / 0.3, 0, 1)
				local v = gone + (1 - gone) * u
				local a = base + turned + math.rad(135) * v
				local far = (1 - v) ^ 1.25
				local at = 2.2 + (r - 2.2) * far -- (into the dark, not across it)
				return g + V(math.cos(a) * at, 0.45 + 2.6 * far * far, math.sin(a) * at)
			end
			SgKit.beam(
				Vector3.zero,
				Vector3.zero,
				"trailSoft",
				if i % 2 == 0 then m.pale:Lerp(m.body, 0.45) else m.body,
				{
					core = true,
					width = 1.6,
					width1 = 0.3,
					seconds = left,
					alphaSeq = ns(0, 1, 0.3, 0.35, 0.75, 0.1, 1, 1),
					brightness = 1.2,
					emission = if m.el == "fire" then 0.3 else 0.55,
					path = { fn = arm, u0 = 0, u1 = 1, grow = 0.16 },
				}
			)
		end
		slide(ctx, g, r, "smoke", c.DUST, 46, left - 0.4, {
			life = 0.75,
			sizeSeq = ns(0, 2, 0.4, 3.4, 1, 1),
			alphaSeq = ns(0, 1, 0.2, 0.5, 0.8, 0.5, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { 60, 160 },
			emission = 0,
			up = 1,
		})
		slide(ctx, g, r, "debris", c.ROCK, 34, left - 0.4, {
			life = 0.7,
			sizeSeq = ns(0, 0.6, 0.15, 1.9, 0.8, 1.2, 1, 0),
			alpha = { 0, 0 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0,
			up = 1.6,
		})
		slide(ctx, g, r * 0.95, m.key, m.body, 60, left - 0.4, {
			life = 0.6,
			colorSeq = m.seq,
			sizeSeq = ns(0, 0.5, 0.35, 2.3 * m.size, 1, 0.5),
			alphaSeq = ns(0, 0.6, 0.2, 0.1, 0.5, 0.2, 0.72, 1, 1, 1),
			rot = m.rot,
			rotSpeed = { -90, 90 },
			emission = m.emission,
			up = 1.2,
		})
	end)
end

-- A whole bolt a -> b: `parts` pieces of the common lightning (3 straight runs each) and `twigs` forks off its kinks,
-- running out to nothing. Beams: 2 a piece and 1 a fork.
local function forked(
	ctx: Fx.Ctx,
	a: Vector3,
	b: Vector3,
	parts: number,
	twigs: number,
	width: number,
	seconds: number,
	reach: number, -- studs of a fork
	tip: number? -- its width at b, a share
)
	local way = b - a
	if way.Magnitude < 1 then
		return
	end
	local side = SkillBolt.sideOf(a, b)
	local sign = if rng:NextNumber() < 0.5 then -1 else 1
	local throw = math.clamp(way.Magnitude * 0.09, 0.5, 2.2)
	local last = tip or 0.6
	local from = a
	for i = 1, parts do
		local to = if i == parts then b else a + way * (i / parts + rng:NextNumber(-0.06, 0.06)) + side * sign * throw
		local w = width * (1 - (1 - last) * (i - 1) / parts)
		SkillBolt.stroke(from, to, 1, throw * 0.6, w, seconds, ctx.simple, 1 - (1 - last) / parts, 0.7)
		if i <= twigs and not ctx.simple then
			local root = if i == parts then from:Lerp(to, 0.4) else to
			local dir = (way.Unit * 0.8 + side * sign).Unit
			local long = reach * rng:NextNumber(0.8, 1.15)
			SkillBolt.shard(
				root,
				root + dir * long,
				side,
				long * 0.14,
				w * 0.5,
				0.04,
				seconds,
				c.STORM_VIOLET,
				0.75,
				0,
				0.6
			)
		end
		from = to
		sign = -sign
	end
end

-- A tongue out of the hole that bends round as it climbs.
local function tongue(g: Vector3, h: number, width: number, a: number, lean: number, color: Color3, to: Color3, o: any)
	local out = V(math.cos(a), 0, math.sin(a))
	local side = out:Cross(UP)
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, {
		core = true,
		width = width,
		width1 = 0.08,
		seconds = o.seconds or 0.5,
		hold = o.hold or 0.55,
		alpha = o.alpha or 0.12,
		brightness = 1.1,
		emission = o.emission or 0.5,
		to = to,
		trail = o.trail,
		path = {
			fn = SgKit.curve({
				g - UP * 0.4 + out * lean * 0.1,
				g + UP * h * 0.4 + out * lean * 0.45 + side * lean * (o.bend or 0.4),
				g + UP * h * 0.75 + out * lean * 0.8 + side * lean * (o.bend or 0.4) * 0.6,
				g + UP * h + out * lean * 1.25 - side * lean * (o.bend or 0.4) * 0.5,
			}),
			u0 = 0,
			u1 = 1,
			grow = o.grow or 0.09,
		},
	})
end

pieces.cataclysm_fang = function(ctx: Fx.Ctx)
	local m = schoolOf(ctx)
	local g, r = sizes(ctx, ctx.at)
	local p = progress(ctx)
	local h = (5 + 8 * p) * r / 12 -- 5, 7, 9, 11, 13 studs of a 12-stud circle
	local wide = 1.6 + h * 0.24
	local turn = rng:NextNumber(0, math.pi * 2)
	SgKit.after(if ctx.wave == 1 then SLAM else 0, function()
		if m.el == "lightning" then
			-- struck upwards, twice from the same root: a forked trunk, taller than the other fangs
			for k = 0, 1 do
				SgKit.after(k * 0.16, function()
					local top = g + UP * (h * 1.35 + 2) + V(rng:NextNumber(-3, 3), 0, rng:NextNumber(-3, 3))
					local thick = if k == 0 then 1.7 + 0.8 * p else 1.2
					forked(ctx, g, top, 2, 1, thick, 0.14, h * 0.4, 0.06)
				end)
			end
		elseif m.el == "ice" then
			-- a sheaf of fangs with a lit face and a shaded one
			for i = 0, if ctx.simple then 0 else 2 do
				local a = turn + i * 2.1
				local out = V(math.cos(a), 0, math.sin(a))
				local dir = (UP + out * (if i == 0 then 0.1 else 0.55)).Unit
				local long = h * (if i == 0 then 1.1 else 0.7)
				local w = wide * (if i == 0 then 1 else 0.7)
				local across = SgKit.viewRight(Vector3.xAxis)
				across = (across - dir * across:Dot(dir)).Unit
				local faces: { number } = if i == 2 then { 1 } else { -1, 1 }
				for _, side in faces do
					SgKit.spike(
						g + out * (if i == 0 then 0 else 1) - UP * 0.5 + across * side * w * 0.22,
						dir - across * side * w * 0.22 / long,
						long,
						w * 0.62,
						if side < 0 then ICE_LIGHT else ICE_SHADE,
						{ seconds = 0.5, grow = 0.06, hold = 0.95, emission = if side < 0 then 0.4 else 0.2 }
					)
				end
			end
		elseif m.el == "arcane" then
			for i = 0, 2 do
				local a = turn + i * 2.1
				local w = wide * 0.45
				local x = V(math.cos(a), 0, math.sin(a)) * (if i == 0 then 0 else w)
				SgKit.beam(
					g + x - UP * h * 0.2,
					g + x + UP * h * (1.2 - i * 0.14),
					"trailSoft",
					if i == 0 then m.body else m.pale,
					{
						core = true,
						width = if i == 0 then w * 2 else 0.5,
						width1 = if i == 0 then w * 1.3 else 0.3,
						seconds = 0.5,
						hold = 0.5,
						ends = 0.35, -- no flat end: it thins out into the sky (and into the hole)
						alpha = if i == 0 then 0.25 else 0.05,
						emission = 0.6,
					}
				)
			end
		else
			for i = 0, 2 do
				tongue(
					g,
					h * (1 - i * 0.18),
					wide * (1.15 - i * 0.2),
					turn + i * 2.1,
					if i == 0 then h * 0.12 else h * 0.32,
					if i == 0 then m.pale else m.body,
					m.body,
					{ trail = 0.55, seconds = 0.5, alpha = 0.02, emission = if m.el == "fire" then 0.15 else 0.45 }
				)
			end
		end
		-- the element itself, thrown up the length of the fang
		Fx.spray(ctx, g + UP * 0.6, m.key, m.body, 26, {
			colorSeq = m.seq,
			area = V(wide * 0.9, 0.6, wide * 0.9),
			dir = UP,
			spread = 7,
			speed = { h * 0.3, h * 3 },
			drag = 2.6,
			accel = V(0, m.rise - 4, 0),
			life = { 0.35, 0.58 },
			sizeSeq = ns(0, wide * 0.4 * m.size, 0.3, wide * 0.95 * m.size, 1, wide * 0.2),
			alphaSeq = ns(0, 0.1, 0.6, 0.3, 1, 1),
			rot = m.rot,
			rotSpeed = { -80, 80 },
			emission = m.emission,
		})
		Fx.spray(ctx, g + UP, "spark", m.pale, 20, {
			dir = UP,
			spread = 26,
			speed = { h * 2, h * 4.2 },
			life = { 0.4, 0.75 },
			size = { 1.5, 0.3 },
			to = m.body,
			parallel = true,
			squash = -0.4,
			accel = V(0, -50, 0),
		})
	end)
end

pieces.cataclysm_burst = function(ctx: Fx.Ctx)
	local m = schoolOf(ctx)
	local g, r = sizes(ctx, ctx.at)
	local p = progress(ctx)
	local last = ctx.wave >= ctx.waves and ctx.waves > 1
	Fx.pop(ctx, g + UP * 1.2, "rays", m.pale, r * (0.6 + 0.5 * p), 0.08)
	Fx.light(ctx, g + UP * 3, ctx.color, r * (1.6 + p), 1.6 + p, 0.4)
	Fx.spray(ctx, g + UP * 0.8, "debris", c.ROCK, if last then 26 else 12, {
		area = V(2, 0.5, 2),
		dir = UP,
		spread = if last then 52 else 34,
		speed = { 16 + 10 * p, 30 + 16 * p },
		life = { 0.55, if last then 1.1 else 0.75 },
		size = { if last then 2.4 else 1.6, 1 },
		alphaSeq = ns(0, 0, 0.85, 0, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = V(0, -62, 0),
		emission = 0,
	})
	if last then
		-- the whole circle is thrown out again
		Fx.ring(ctx, g + UP * 0.8, m.key, m.body, 34, r * 3.2, {
			colorSeq = m.seq,
			spread = 14,
			life = { 0.45, 0.7 },
			sizeSeq = ns(0, 1.4 * m.size, 0.35, 3.8 * m.size, 1, 0.8),
			alphaSeq = ns(0, 0.05, 0.6, 0.3, 1, 1),
			rot = m.rot,
			emission = m.emission,
		})
		Fx.dust(ctx, CFrame.new(g + UP * 0.6), c.DUST, 34, 5, {
			shape = "cylinder",
			surface = true,
			area = V(r, 0.2, r),
			spread = 24,
			speed = { r * 1.2, r * 2.2 },
			life = { 0.8, 1.4 },
			drag = 3,
		})
	else
		Fx.dust(ctx, CFrame.new(g + UP * 0.5), c.DUST_DARK, 10, 3, {
			shape = "cylinder",
			surface = true,
			area = V(3, 0.2, 3),
			spread = 30,
			speed = { 8, 15 },
			life = { 0.35, 0.55 },
		})
	end
end

pieces.cataclysm_scar = function(ctx: Fx.Ctx)
	local m = schoolOf(ctx)
	local g, r = sizes(ctx, ctx.at)
	-- (this piece starts with the slam; the hole closes after the last wave)
	SgKit.after((ctx.waves - 1) * interval(ctx) + 0.25, function()
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.6), "smoke", c.DUST_DARK, 12, 0.8, {
			area = V(r * 0.8, 0.4, r * 0.8),
			spread = 20,
			speed = { 1, 3 },
			life = { 0.9, 1.4 },
			sizeSeq = ns(0, 2, 1, 5),
			alphaSeq = ns(0, 0.9, 0.25, 0.45, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -25, 25 },
			emission = 0,
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.4), m.key, m.body, 26, 1, {
			colorSeq = Fx.cs(m.body, m.body, m.deep),
			area = V(r * 1.1, 0.2, r * 1.1),
			spread = 14,
			speed = { 1, 2 + m.rise },
			life = { 0.4, 0.8 },
			sizeSeq = ns(0, 0.4, 0.3, 1.4 * m.size, 1, 0.2),
			alphaSeq = ns(0, 0.2, 0.6, 0.4, 1, 1),
			rot = m.rot,
			emission = m.emission,
		})
	end)
end

return { pieces = pieces }
