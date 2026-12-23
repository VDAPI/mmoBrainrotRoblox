--!strict
-- Storm Arrow's pieces (Data/SkillFx/stormArrow). The motion: the bow thrown up to the sky (0.2), the wait (0.27 the bolt
-- strikes the bow hand), the knees buckle (0.31), the storm driven into one long lunge (0.5), the release at 0.58.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local PALE = c.STORM_WHITE
local VIOLET = c.STORM_VIOLET
local DEEP = c.STORM_DEEP
local CLOUD = Color3.fromHex("#2B2740")
local MIST = Color3.fromHex("#8F86B8")
local CAUGHT = 0.31 -- seconds before the release at which the sky strikes the bow
local HIGH = 26

-- One stroke of real lightning: a wide violet body with a pale heart in it, the same broken line. Costs 2 x (points - 1).
local function stroke(points: { Vector3 }, width: number, seconds: number, simple: boolean)
	for i = 1, #points - 1 do
		local last = i == #points - 1
		local function layer(color: Color3, w: number, alpha: number, emission: number)
			SgKit.beam(points[i], points[i + 1], "trailSoft", color, {
				core = true,
				width = w,
				width1 = if last then w * 0.35 else w * 0.9,
				seconds = seconds,
				hold = 0.5,
				alpha = alpha,
				emission = emission,
				brightness = 1.25,
			})
		end
		layer(
			if simple then VIOLET:Lerp(PALE, 0.35) else DEEP,
			width,
			if simple then 0 else 0.3,
			if simple then 0.75 else 0.5
		)
		if not simple then
			layer(PALE, width * 0.38, 0, 1)
		end
	end
end

-- A broken line down from the sky to `to`.
local function skyLine(to: Vector3, height: number, pieces_: number, jag: number): { Vector3 }
	local from = to + V(SgKit.rng:NextNumber(-3, 3), height, SgKit.rng:NextNumber(-3, 3))
	local points = { from }
	local side = SgKit.viewRight(Vector3.xAxis)
	local sign = if SgKit.rng:NextNumber() < 0.5 then -1 else 1
	for i = 1, pieces_ - 1 do
		sign = -sign
		points[i + 1] = from:Lerp(to, i / pieces_ + SgKit.rng:NextNumber(-0.07, 0.07))
			+ side * sign * jag * SgKit.rng:NextNumber(0.7, 1.2)
	end
	points[pieces_ + 1] = to
	return points
end

local function cloud(ctx: Fx.Ctx, at: Vector3, r: number, rate: number, seconds: number)
	Fx.stream(ctx, SgKit.fixedFrame(at), "smoke", CLOUD, rate, seconds, {
		area = V(r * 1.5, r * 0.18, r * 1.5),
		speed = { 0.5, 2 },
		life = { 0.45, 0.75 },
		sizeSeq = ns(0, r * 0.8, 1, r * 1.5),
		alphaSeq = ns(0, 1, 0.25, 0.35, 0.65, 0.45, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -40, 40 },
		emission = 0,
	})
end

pieces.stormArrow_call = function(ctx: Fx.Ctx)
	local g = Fx.feetOf(ctx)
	local before = math.max(0.1, ctx.seconds - CAUGHT)
	cloud(ctx, g + UP * 12.5, 6, 60, before + 0.1)
	-- the hair stands up: sparks climb out of the grass
	Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.4), "spark", VIOLET, 90, before, {
		area = V(6, 0.2, 6),
		spread = 6,
		speed = { 8, 20 },
		life = { 0.2, 0.4 },
		size = { 1.5, 0.3 },
		parallel = true,
		squash = -1.2,
	})
	Fx.beat(ctx, CAUGHT, function()
		local hand = SgKit.point(ctx.caster, "l")
		if not hand then
			return
		end
		stroke(skyLine(hand, 17, 2, 2.4), 1.7, 0.1, ctx.simple)
		SgKit.after(0.1, function()
			local again = SgKit.point(ctx.caster, "l")
			if again and not Fx.cut(ctx) then
				stroke(skyLine(again, 17, 2, 2), 0.7, 0.08, true)
			end
		end)
		Fx.pop(ctx, hand, "hitStar", PALE, 6, 0.09)
		Fx.light(ctx, hand, VIOLET, 22, 2.2, 0.3)
		-- it goes through him into the ground
		SgKit.disc(g, "cracks", 4.6, VIOLET, { seconds = 0.5, from = 0.3, grow = 0.15, fadeIn = 0.02, alpha = 0.05 })
		Fx.ring(ctx, g + UP * 0.5, "spark", VIOLET, 22, 26, {
			drag = 3,
			life = { 0.2, 0.38 },
			size = { 1.5, 0.3 },
			parallel = true,
			squash = -1,
		})
		Fx.ring(ctx, g + UP * 0.6, "smoke", MIST, 16, 20, {
			drag = 4,
			life = { 0.35, 0.6 },
			sizeSeq = ns(0, 1, 0.4, 2.4, 1, 3),
			alphaSeq = ns(0, 0.35, 0.4, 0.55, 1, 1),
			rot = { 0, 360 },
			emission = 0.1,
		})
	end)
end

pieces.stormArrow_charge = function(ctx: Fx.Ctx)
	local live = CAUGHT - 0.08
	Fx.beat(ctx, CAUGHT - 0.03, function()
		local hand = Fx.follow(ctx, "l")
		Fx.stream(ctx, hand, "hitStar", VIOLET, 46, live, {
			area = V(0.6, 0.6, 0.6),
			speed = { 0, 1 },
			life = { 0.06, 0.1 },
			size = { 3, 1.6 },
			rot = { 0, 360 },
			locked = true,
			emission = 0.7,
		})
		Fx.gather(ctx, hand, "spark", PALE, 3.6, 80, live, {
			life = { 0.12, 0.18 },
			size = { 1.3, 0.3 },
			parallel = true,
			squash = -1.2,
		})
	end)
	-- arcs jump over the body from the raised hand to the drawing one
	for i = 0, 2 do
		Fx.beat(ctx, CAUGHT - 0.05 - i * 0.07, function()
			local a, b = SgKit.point(ctx.caster, "l"), SgKit.point(ctx.caster, if i == 1 then "r" else "chest")
			if a and b then
				SgKit.zigzag(a, b, PALE, { pieces = 2, jag = 0.8, width = 0.4, seconds = 0.07, simple = ctx.simple })
			end
		end)
	end
end

pieces.stormArrow_loose = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	SgKit.standDisc(at + look, "ring", 3.6, VIOLET, {
		normal = look,
		seconds = 0.22,
		from = 0.15,
		grow = 0.6,
		alpha = 0.05,
	})
	Fx.pop(ctx, at + look, "hitStar", PALE, 6.5, 0.09)
	Fx.light(ctx, at + look * 2, VIOLET, 18, 2, 0.18)
	Fx.spray(ctx, at, "spark", VIOLET, 18, {
		dir = look,
		spread = 35,
		speed = { 20, 50 },
		drag = 2,
		life = { 0.15, 0.3 },
		size = { 1.8, 0.4 },
		parallel = true,
		squash = -1.4,
	})
end

-- Four short jumps to and fro, each smaller, onto the target.
local KINKS = { { 0, 0 }, { 0.22, 1.5 }, { 0.46, -1.2 }, { 0.68, 0.8 }, { 0.86, -0.4 }, { 1, 0 } }
local function broken(a: Vector3, b: Vector3): (u: number) -> Vector3?
	local dir = b - a
	local side = dir:Cross(UP)
	side = if side.Magnitude > 1e-3 then side.Unit else Vector3.xAxis
	local near = math.clamp(dir.Magnitude / 14, 0.2, 1)
	return function(u: number): Vector3?
		for i = 1, #KINKS - 1 do
			local p, q = KINKS[i], KINKS[i + 1]
			if u <= q[1] or i == #KINKS - 1 then
				local k = math.clamp((u - p[1]) / (q[1] - p[1]), 0, 1)
				local off = (p[2] + (q[2] - p[2]) * k) * near
				return a:Lerp(b, u) + (side + UP * 0.45) * off
			end
		end
		return b
	end
end

flights.stormArrow_flight = SgKit.arrowFlight(broken, {
	size = 1.7,
	color = VIOLET,
	ride = function(at, seconds, _color, _size, simple, shot)
		SgKit.stream(at, "hitStar", VIOLET, 70, seconds, {
			speed = { 0, 1 },
			life = { 0.05, 0.09 },
			size = { 3.6, 2 },
			rot = { 0, 360 },
			locked = true,
			emission = 0.7,
			simple = simple,
		})
		SgKit.stream(at, "spark", PALE, 90, seconds, {
			spread = 180,
			speed = { 6, 18 },
			life = { 0.12, 0.26 },
			size = { 1.2, 0.2 },
			parallel = true,
			squash = -1,
			simple = simple,
		})
		-- its bolt: every leg of the line lit as the arrow has passed it
		for i = 1, #KINKS - 1 do
			local p, q = KINKS[i][1], KINKS[i + 1][1]
			SgKit.after(p * seconds, function()
				SgKit.beam(shot.path(p), shot.path(q), "trailSoft", VIOLET, {
					core = true,
					width = 0.8,
					width1 = 0.55,
					seconds = 0.09,
					hold = 0.4,
					alpha = 0.05,
					emission = 0.7,
					brightness = 1.25,
				})
			end)
		end
	end,
})

pieces.stormArrow_answer = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	Fx.pop(ctx, at, "hitStar", PALE, 6, 0.06)
	SgKit.after(0.07, function()
		stroke(skyLine(g, HIGH * 0.85, 3, 2.8), 2.8, 0.12, ctx.simple)
		Fx.pop(ctx, g + UP * 1.6, "rays", PALE, 9, 0.1, { emission = 0.8 })
		Fx.light(ctx, g + UP * 5, VIOLET, 30, 2.4, 0.5)
	end)
	SgKit.after(0.52, function()
		stroke(skyLine(g, HIGH * 0.85, 3, 2.8), 1.3, 0.1, true)
	end)
	local r = ctx.radius
	-- the sky answers round the whole edge: one bolt after another, clockwise and back
	local n = if ctx.simple then 3 else 6
	local turn = SgKit.rng:NextNumber(0, math.pi * 2)
	local struck = g
	for i = 1, n do
		SgKit.after(0.19 + (i - 1) * 0.05, function()
			local a = turn + (if i % 2 == 0 then i else i + n / 2) / n * math.pi * 2
			local foot = SgKit.ground(g + V(math.cos(a) * r * 0.92, 0, math.sin(a) * r * 0.92))
			struck = foot
			stroke(skyLine(foot, 15, 3, 1.7), 0.75, 0.09, true)
		end)
	end
	SgKit.after(0.19, function()
		local live = n * 0.05 + 0.03
		Fx.stream(
			ctx,
			function(): CFrame?
				return CFrame.new(struck + UP * 0.8)
			end,
			"hitStar",
			PALE,
			60,
			live,
			{
				speed = { 0, 0 },
				life = { 0.07, 0.11 },
				size = { 3.6, 4.4 },
				rot = { 0, 360 },
				emission = 0.8,
			}
		)
		Fx.stream(
			ctx,
			function(): CFrame?
				return CFrame.new(struck + UP * 0.4)
			end,
			"spark",
			VIOLET,
			170,
			live,
			{
				spread = 55,
				speed = { 14, 34 },
				life = { 0.25, 0.5 },
				size = { 1.5, 0.3 },
				accel = V(0, -50, 0),
				parallel = true,
				squash = -1.2,
			}
		)
	end)
end

pieces.stormArrow_crown = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	SgKit.after(0.06, function()
		SgKit.disc(g, "cracks", r, PALE, {
			seconds = 1.5,
			from = 0.2,
			grow = 0.07,
			fadeIn = 0.02,
			alpha = 0,
			hold = 0.15,
			to = DEEP,
		})
		SgKit.disc(g, "glow", r * 1.15, DEEP, { seconds = 0.5, from = 0.4, grow = 0.2, fadeIn = 0.02, alpha = 0.3 })
	end)
end

pieces.stormArrow_cloud = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local top = SgKit.ground(at) + UP * 13
	local r = ctx.radius
	cloud(ctx, top, r * 0.9, 70, 0.8)
	-- lit from inside
	Fx.stream(ctx, SgKit.fixedFrame(top - UP * 0.6), "glow", VIOLET, 26, 0.75, {
		area = V(r * 1.2, 1, r * 1.2),
		speed = { 0, 0 },
		life = { 0.07, 0.14 },
		size = { r * 0.5, r * 0.8 },
		alpha = { 0.35, 1 },
		emission = 0.7,
		zOffset = 1,
	})
end

pieces.stormArrow_scorch = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	SgKit.after(0.06, function()
		-- (drag 3: about speed x 0.3 in this time) dies at the true edge
		Fx.ring(ctx, g + UP * 0.8, "smoke", MIST, 34, r * 3.8, {
			drag = 3,
			spread = 3,
			life = { 0.4, 0.6 },
			sizeSeq = ns(0, 1.4, 0.5, 3, 1, 3.8),
			alphaSeq = ns(0, 0.1, 0.5, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0.15,
		})
		Fx.spray(ctx, g + UP * 0.6, "debris", c.ROCK, 22, {
			area = V(3, 0.2, 3),
			dir = UP,
			spread = 45,
			speed = { 16, 38 },
			life = { 0.5, 0.9 },
			size = { 1.5, 0.9 },
			accel = V(0, -52, 0),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0,
		})
	end)
	SgKit.after(0.7, function()
		-- the last crackling: short hops over the scorched ground
		for i = 0, if ctx.simple then 1 else 4 do
			SgKit.after(i * 0.2, function()
				local a = SgKit.rng:NextNumber(0, math.pi * 2)
				local d = r * SgKit.rng:NextNumber(0.2, 0.7)
				local p = g + V(math.cos(a) * d, 0.3, math.sin(a) * d)
				local q = p + V(SgKit.rng:NextNumber(-1, 1), 0.3, SgKit.rng:NextNumber(-1, 1)) * 3.4
				SgKit.zigzag(p, q, VIOLET, { pieces = 2, jag = 0.9, width = 0.4, seconds = 0.09, simple = ctx.simple })
			end)
		end
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.4), "smoke", MIST:Lerp(CLOUD, 0.4), 16, 0.8, {
			area = V(r, 0.2, r),
			spread = 20,
			speed = { 1, 4 },
			life = { 0.7, 1.1 },
			sizeSeq = ns(0, 1.2, 1, 3.2),
			alphaSeq = ns(0, 1, 0.2, 0.5, 1, 1),
			rot = { 0, 360 },
			accel = V(0, 3, 0),
			emission = 0.05,
		})
	end)
end

pieces.stormArrow_twitch = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.4), "spark", VIOLET, 60, 0.9, {
		area = V(r * 1.4, 0.2, r * 1.4),
		spread = 22,
		speed = { 7, 18 },
		life = { 0.18, 0.34 },
		size = { 1.4, 0.3 },
		parallel = true,
		squash = -1.2,
	})
end

return { pieces = pieces, flights = flights }
