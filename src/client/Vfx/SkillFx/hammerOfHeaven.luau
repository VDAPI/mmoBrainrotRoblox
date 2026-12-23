--!strict
-- Hammer of Heaven's pieces (Data/SkillFx/hammerOfHeaven). The motion: a leap (its top at 0.31), at 0.50 the mace strikes the
-- ground; 0.61 it is thrown back, 0.68 it drops again. The server's blow lands `ctx.seconds` (0.5) after the mace: the smith
-- strikes the anvil, and the sky answers with the same blow, a hundred times as large. The hammer lies on its side like a
-- real sledge at the blow (the haft out to the right), so it is no cross.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local LONG = 7.6 -- the head from face to face
local THICK = 3.9
local HAFT = 12 -- from the head's middle to the hand nobody sees
local HAND = 4 -- that hand's height over the ground
local READY = math.rad(28) -- the haft's angle while it hangs ...
local BACK = math.rad(52) -- ... and drawn back for the blow
local SWING = 0.15 -- seconds of the blow
local HUSH = 0.05 -- it stands still before that
local STAND = 0.25 -- it stays where it struck
local GONE = 0.4

-- Seconds since the call (up to `seconds`), read every frame.
local function timer(seconds: number): () -> number
	local now = 0
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	return function(): number
		return now
	end
end

type Pose = { head: Vector3, along: Vector3, haft: Vector3 }

-- The hammer with its haft lifted by `angle`: the head's middle, the way from its striking face up, the way of the haft.
local function pose(g: Vector3, side: Vector3, angle: number, lift: number): Pose
	local out = side * math.cos(angle) - UP * math.sin(angle)
	local hand = g + side * HAFT + UP * (HAND + lift)
	return { head = hand - out * HAFT, along = side * math.sin(angle) + UP * math.cos(angle), haft = out }
end

-- Which way the haft lies: to the right of the blow, a little toward the smith.
local function sideOf(ctx: Fx.Ctx): Vector3
	local look = Fx.look(ctx)
	return (look:Cross(UP) - look * 0.35).Unit
end

-- The hammer's beams (its body, both faces, the haft; the glow round it), `at` its pose now.
local function hammer(ctx: Fx.Ctx, at: () -> Pose?, seconds: number, hold: number, ghost: number)
	local function part(
		key: string,
		color: Color3,
		width: number,
		alpha: number,
		emission: number,
		from: (p: Pose) -> Vector3,
		to: (p: Pose) -> Vector3,
		width1: number?
	)
		SgKit.beam(Vector3.zero, Vector3.zero, key, color, {
			core = key == "trailSoft",
			width = width,
			width1 = width1,
			seconds = seconds,
			hold = hold,
			alpha = alpha + (1 - alpha) * ghost,
			brightness = 1.1,
			emission = emission,
			follow = function(): (Vector3?, Vector3?)
				local p = at()
				if not p then
					return nil, nil
				end
				return from(p), to(p)
			end,
		})
	end
	local half = LONG / 2
	-- narrow at the haft, wide at both faces
	for _, sign in { -1, 1 } do
		part("trailSoft", c.HOLY, THICK * 0.72, 0.08, 0.3, function(p)
			return p.head
		end, function(p)
			return p.head + p.along * sign * (half - 0.9)
		end, THICK * 1.08)
	end
	for _, sign in { -1, 1 } do
		part("trailSoft", c.HOLY_PALE, THICK * 1.36, 0.05, 0.4, function(p)
			return p.head + p.along * sign * (half - 1)
		end, function(p)
			return p.head + p.along * sign * half
		end)
	end
	part("trailSoft", c.GOLD_DEEP, 0.95, 0.05, 0.3, function(p)
		return p.head + p.haft * THICK * 0.5
	end, function(p)
		return p.head + p.haft * (HAFT - 1.5)
	end)
	if ctx.simple then
		return
	end
	part("glow", c.HOLY, 9, 0.45, 0.5, function(p)
		return p.head - p.along * (half + 2)
	end, function(p)
		return p.head + p.along * (half + 2)
	end)
end

pieces.hammerOfHeaven_gather = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	local live = math.max(0.05, ctx.seconds - 0.05)
	Fx.stream(ctx, tip, "glow", c.HOLY, 45, live, {
		speed = { 0, 0.2 },
		life = { 0.1, 0.14 },
		size = { 2.4, 1 },
		alpha = { 0.35, 1 },
		locked = true,
		emission = 0.7,
	})
	Fx.gather(ctx, tip, "spark", c.HOLY_PALE, 4, 60, live * 0.7, {
		life = { 0.14, 0.2 },
		size = { 1.4, 0.5 },
		squash = -0.4,
		parallel = true,
	})
	local aim = ctx.aim
	if not aim then
		return
	end
	-- over the circle the light of the hammer draws together
	local ready = pose(SgKit.ground(aim), sideOf(ctx), READY, 0)
	local function there(): CFrame?
		return if Fx.cut(ctx) then nil else CFrame.lookAt(ready.head, ready.head + ready.along)
	end
	Fx.gather(ctx, there, "spark", c.HOLY_PALE, 8, 90, live * 0.9, {
		life = { 0.2, 0.3 },
		size = { 2.4, 0.8 },
		squash = -0.45,
		parallel = true,
	})
	SgKit.after(math.max(0, ctx.seconds - 0.2), function()
		hammer(ctx, function(): Pose?
			return if Fx.cut(ctx) then nil else ready
		end, 0.18, 1, 0.55)
	end)
end

pieces.hammerOfHeaven_anvil = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local tip = SgKit.point(ctx.caster, "tip") or Fx.feetOf(ctx) + Fx.look(ctx) * 3
	local from = SgKit.ground(tip) + UP * 0.4
	local g = SgKit.ground(at) + UP * 0.4
	Fx.pop(ctx, from + UP * 0.5, "rays", c.HOLY_PALE, 6, 0.1)
	local sparks: SgKit.EmitOpts = {
		dir = UP,
		spread = 50,
		speed = { 12, 24 },
		life = { 0.3, 0.55 },
		sizeSeq = ns(0, 1, 0.3, 1.9, 1, 0.3),
		squash = -0.45,
		accel = V(0, -44, 0),
		parallel = true,
	}
	Fx.spray(ctx, from, "spark", c.HOLY_PALE, 16, sparks)
	Fx.ring(ctx, from, "smoke", c.DUST, 14, 16, {
		life = { 0.35, 0.6 },
		sizeSeq = ns(0, 0.8, 1, 2.4),
		alphaSeq = ns(0, 0.35, 0.5, 0.6, 1, 1),
		drag = 4.5,
		rot = { 0, 360 },
		emission = 0,
	})
	-- the second, smaller ring of the mace
	SgKit.after(0.18, function()
		Fx.spray(ctx, from, "spark", c.HOLY, 8, sparks)
	end)
	-- the blow runs over the ground to the circle
	local run = 0.15
	local gone = timer(run)
	Fx.stream(
		ctx,
		function(): CFrame?
			return CFrame.new(from:Lerp(g, math.clamp(gone() / run, 0, 1)))
		end,
		"glow",
		c.HOLY_PALE,
		170,
		run,
		{
			area = V(0.5, 0.2, 0.5),
			dir = UP,
			spread = 30,
			speed = { 1, 6 },
			life = { 0.22, 0.38 },
			size = { 2.6, 0.6 },
			alpha = { 0.1, 1 },
			colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.3),
			emission = 0.65,
		}
	)
	SgKit.after(run, function()
		local r = ctx.radius
		-- and lights it: the place the hammer will strike
		SgKit.disc(g, "ring", r, c.HOLY, {
			seconds = math.max(0.1, ctx.seconds - run - 0.04),
			from = 0.25,
			grow = 0.35,
			fadeIn = 0.03,
			alpha = 0.15,
			hold = 0.9,
			edge = true,
		})
		Fx.ring(ctx, g, "glow", c.HOLY, 18, r * 2.6, {
			drag = 3,
			life = { 0.2, 0.3 },
			size = { 1.3, 0.4 },
			emission = 0.6,
		})
	end)
end

pieces.hammerOfHeaven_hammer = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local d = math.max(0.3, ctx.seconds)
	local whole = d + STAND + GONE
	local now = timer(whole)
	local g = SgKit.ground(at)
	local side = sideOf(ctx)
	local still = d - SWING - HUSH
	local function current(): Pose
		local t = now()
		if t < d then
			local back = math.clamp((t - 0.04) / math.max(0.05, still - 0.04), 0, 1)
			local swing = math.clamp((t - still - HUSH) / SWING, 0, 1)
			local angle = READY + (BACK - READY) * back * back * (3 - 2 * back)
			return pose(g, side, angle * (1 - swing * swing), 0)
		end
		-- the ground throws it back
		local u = math.clamp((t - d - STAND) / GONE, 0, 1)
		return pose(g, side, math.rad(9) * u * (2 - u), 1.6 * u)
	end
	hammer(ctx, current, whole, (d + STAND) / whole, 0)
	-- light drips off it until the hush, then a trail behind the falling head
	local function head(): CFrame?
		local p = current()
		return CFrame.lookAt(p.head, p.head + p.along)
	end
	Fx.stream(ctx, head, "spark", c.HOLY_PALE, 60, math.max(0.05, still - 0.05), {
		area = V(3, 3, LONG),
		speed = { 1, 4 },
		life = { 0.25, 0.4 },
		size = { 1.2, 0.2 },
		accel = V(0, -22, 0),
	})
	SgKit.after(still + HUSH + 0.06, function()
		Fx.stream(ctx, head, "glow", c.HOLY, 220, SWING - 0.06, {
			area = V(1.5, 1.5, LONG * 0.8),
			speed = { 0, 1 },
			life = { 0.06, 0.1 },
			size = { 4.4, 1.6 },
			alpha = { 0.5, 1 },
			emission = 0.5,
		})
	end)
end

pieces.hammerOfHeaven_blow = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at)
	Fx.pop(ctx, g + UP * 2, "hitStar", c.HOLY_CREAM, r * 2, 0.1)
	Fx.light(ctx, g + UP * 5, c.HOLY_PALE, 42, 2.6, 0.8)
	-- the smith's sparks: high, and down again
	Fx.spray(ctx, g + UP * 0.6, "spark", c.HOLY_PALE, 46, {
		dir = UP,
		spread = 48,
		speed = { 30, 62 },
		drag = 1.4,
		life = { 0.6, 1.2 },
		sizeSeq = ns(0, 2.6, 0.25, 5.4, 1, 0.6),
		colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.3),
		squash = -0.5,
		accel = V(0, -72, 0),
		parallel = true,
	})
	-- spears of light over the ground to the true edge
	Fx.ring(ctx, g + UP * 0.9, "spark", c.HOLY_PALE, 32, r * 6.5, {
		drag = 6,
		spread = 4,
		life = { 0.24, 0.34 },
		sizeSeq = ns(0, 3, 0.4, 6, 1, 2),
		colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.35),
		squash = -0.35,
		parallel = true,
	})
	Fx.spray(ctx, g + UP * 0.6, "debris", c.ROCK, 22, {
		dir = UP,
		spread = 55,
		speed = { 18, 40 },
		life = { 0.7, 1.15 },
		size = { 1.3, 0.7 },
		accel = V(0, -66, 0),
		rot = { 0, 360 },
		rotSpeed = { -320, 320 },
		emission = 0,
	})
	Fx.ring(ctx, g + UP * 0.8, "smoke", c.DUST:Lerp(c.HOLY_PALE, 0.25), 34, r * 5, {
		life = { 0.7, 1.3 },
		sizeSeq = ns(0, 2, 0.4, 4.6, 1, 6),
		alphaSeq = ns(0, 0.15, 0.4, 0.35, 1, 1),
		drag = 4.5,
		rot = { 0, 360 },
		emission = 0.1,
	})
	SgKit.disc(g, "dustRing", r * 1.12, c.HOLY_PALE, {
		seconds = 0.5,
		from = 0.15,
		grow = 0.32,
		fadeIn = 0.02,
		alpha = 0.05,
		lift = 0.2,
	})
end

pieces.hammerOfHeaven_forge = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at)
	-- the ground glows like metal and cools
	SgKit.disc(g, "glow", r * 1.25, c.HOLY, {
		seconds = 1.8,
		from = 0.4,
		grow = 0.09,
		fadeIn = 0.02,
		alpha = 0.12,
		hold = 0.25,
		to = c.EMBER,
		lift = 0.1,
	})
	SgKit.disc(g, "cracks", r * 1.05, c.HOLY_PALE, {
		seconds = 1.9,
		from = 0.3,
		grow = 0.07,
		fadeIn = 0.02,
		alpha = 0.02,
		hold = 0.35,
		to = c.EMBER,
		lift = 0.14,
	})
	SgKit.after(0.08, function()
		Fx.flames(ctx, g + UP * 0.5, c.HOLY, 14, 2.6, {
			area = V(r, 0.2, r),
			dir = UP,
			spread = 12,
			speed = { 3, 7 },
			life = { 0.4, 0.8 },
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.4), "spark", c.HOLY, 30, 1, {
			area = V(r * 1.3, 0.2, r * 1.3),
			colorSeq = Fx.cs(c.HOLY_PALE, c.HOLY, c.EMBER, 0.4),
			speed = { 3, 8 },
			spread = 14,
			life = { 0.7, 1.2 },
			size = { 1, 0.1 },
		})
	end)
end

return { pieces = pieces }
