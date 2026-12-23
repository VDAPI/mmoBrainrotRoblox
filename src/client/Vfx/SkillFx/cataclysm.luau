--!strict
-- Cataclysm's pieces (Data/SkillFx/cataclysm). The motion: a leap with the arms flung over the whole circle (0.29-0.40), they
-- rake it together (0.545), both hands clench it at the hit (0.60) and the weapon is slammed down 0.2 s later.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local rng = SgKit.rng
local pieces: { [string]: Fx.Piece } = {}

local ARMS = 5
local QUIET = 0.08 -- seconds of nothing after the hit
local SLAM = 0.2 -- the first fang waits for the weapon
local SPIN = -5 -- rad/s of the whirlpool, the way the streams turn
local HOLE = Color3.fromHex("#15100F")

local function sizes(ctx: Fx.Ctx, at: Vector3?): (Vector3, number)
	return SgKit.ground(at or Vector3.zero), math.clamp(ctx.radius, 6, 20)
end

local function interval(ctx: Fx.Ctx): number
	return tonumber(ctx.skill.interval) or 0.6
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
	local m = Fx.school(ctx)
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
			{ seconds = left + 0.05, from = 0.2, grow = 1, fadeIn = 0.1, alpha = 0.25, hold = 0.95 }
		)
		SgKit.disc(g, "cracks", r * 1.05, m.body, {
			seconds = left + 0.05,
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

pieces.cataclysm_funnel = function(ctx: Fx.Ctx)
	local m = Fx.school(ctx)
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
	SgKit.disc(g, "glow", r * 0.85, HOLE, {
		seconds = seconds + 0.6,
		from = 0.5,
		grow = 0.08,
		fadeIn = 0.02,
		alpha = 0,
		hold = 0.8,
		lift = 0.35,
	})
	SgKit.after(QUIET, function()
		local left = seconds - QUIET
		for i = 1, ARMS do
			if ctx.simple and i % 2 == 0 then
				continue
			end
			local base = i / ARMS * math.pi * 2
			-- from the raised rim round and down into the hole; the last moment swallows its own tail
			local function arm(u: number): Vector3?
				local gone = math.clamp((now - seconds + 0.3) / 0.3, 0, 1)
				local v = gone + (1 - gone) * u
				local a = base + turned + math.rad(135) * v
				local far = (1 - v) ^ 1.25
				return g + V(math.cos(a) * (0.5 + r * far), 0.35 + 3 * far * far, math.sin(a) * (0.5 + r * far))
			end
			SgKit.beam(
				Vector3.zero,
				Vector3.zero,
				"trailSoft",
				if i % 2 == 0 then m.pale:Lerp(m.body, 0.45) else m.body,
				{
					core = true,
					width = 1.5,
					width1 = 0.35,
					seconds = left,
					alphaSeq = ns(0, 1, 0.3, 0.35, 0.8, 0.1, 1, 0.6),
					brightness = 1.2,
					emission = 0.55,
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
	local m = Fx.school(ctx)
	local g, r = sizes(ctx, ctx.at)
	local p = progress(ctx)
	local h = r * (0.7 + 0.8 * p) -- 8.4 -> 18 studs of a 12-stud circle
	local wide = h * 0.3
	local turn = rng:NextNumber(0, math.pi * 2)
	SgKit.after(if ctx.wave == 1 then SLAM else 0, function()
		if m.el == "lightning" then
			-- struck upwards, twice, the second brighter
			for k = 0, 1 do
				SgKit.after(k * 0.15, function()
					local top = g + UP * (h + 5) + V(rng:NextNumber(-3, 3), 0, rng:NextNumber(-3, 3))
					SgKit.zigzag(g, top, if k == 0 then m.body else m.pale, {
						pieces = 3,
						width = wide * 0.42,
						jag = h * 0.18,
						seconds = 0.13,
						brightness = 1.3,
						simple = ctx.simple,
					})
				end)
			end
		elseif m.el == "ice" then
			for i = 0, 2 do
				local a = turn + i * 2.1
				local dir = UP + V(math.cos(a), 0, math.sin(a)) * (if i == 0 then 0.06 else 0.5)
				SgKit.spike(
					g - UP * 0.5,
					dir,
					h * (if i == 0 then 1 else 0.72),
					wide * (if i == 0 then 1 else 0.75),
					if i == 0 then m.body else m.deep,
					{
						seconds = 0.5,
						grow = 0.06,
						shoulder = nil,
						emission = 0.3,
						alpha = 0.1,
					}
				)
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
					m.deep,
					{ trail = 0.42, seconds = 0.52 }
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
	local m = Fx.school(ctx)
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
	local m = Fx.school(ctx)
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
