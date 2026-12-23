--!strict
-- Frost Nova's pieces (Data/SkillFx/frostNova). The motion: hoisted in a hop (0.20-0.26), the weapon driven into the ground
-- on the right at the hit (0.34), then the left hand sweeps the ring open from the front to the left (0.47).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local STAND = 1.15 -- seconds the fangs stand
local BREAK = 0.28 -- and break in, one after another

local function sizes(ctx: Fx.Ctx): (Vector3, number)
	return SgKit.ground(ctx.at or Fx.feetOf(ctx)), math.clamp(ctx.radius, 4, 16)
end

-- Where the weapon stands in the ground.
local function stab(ctx: Fx.Ctx): Vector3
	local a, b = SgKit.point(ctx.caster, "tip"), SgKit.point(ctx.caster, "foot")
	local low = if a and b then (if a.Y < b.Y then a else b) else a or b
	return SgKit.ground(low or Fx.feetOf(ctx))
end

-- A fang of ice: it shoots out of the ground in two frames, stands dead still and is gone.
local function fang(base: Vector3, tip: Vector3, width: number, seconds: number, color: Color3)
	local t0 = 0
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		t0 = t
		return nil
	end)
	SgKit.beam(base, tip, "trailSoft", color, {
		core = true,
		width = width,
		width1 = 0.05,
		seconds = seconds,
		hold = 0.97,
		alpha = 0.04,
		brightness = 1.05,
		emission = 0.4,
		follow = function(): (Vector3?, Vector3?)
			return base, base:Lerp(tip, math.clamp(0.3 + t0 / 0.05 * 0.7, 0.3, 1))
		end,
	})
end

pieces.frostNova_rime = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	-- frost running down the shaft; still for the last moment
	SgKit.after(0.05, function()
		Fx.stream(ctx, tip, "snowflake", ctx.color:Lerp(c.ICE_WHITE, 0.4), 60, ctx.seconds - 0.12, {
			normal = Enum.NormalId.Bottom,
			spread = 30,
			speed = { 6, 13 },
			life = { 0.25, 0.4 },
			size = { 1.4, 0.6 },
			alpha = { 0.05, 0.9 },
			rot = { 0, 360 },
			emission = 0.6,
		})
		Fx.stream(ctx, tip, "smoke", c.MIST, 46, ctx.seconds - 0.12, {
			normal = Enum.NormalId.Bottom,
			spread = 12,
			speed = { 8, 14 },
			life = { 0.25, 0.4 },
			size = { 1.1, 3.2 },
			alpha = { 0.4, 1 },
			rot = { 0, 360 },
			emission = 0.25,
		})
	end)
end

pieces.frostNova_stab = function(ctx: Fx.Ctx)
	local p = stab(ctx)
	local _, r = sizes(ctx)
	Fx.pop(ctx, p + UP * 0.6, "hitStar", c.ICE_WHITE, 5, 0.07)
	Fx.spray(ctx, p + UP * 0.4, "debris", ctx.color:Lerp(c.ICE_WHITE, 0.35), 16, {
		dir = UP,
		spread = 50,
		speed = { 12, 26 },
		accel = V(0, -60, 0),
		life = { 0.4, 0.7 },
		size = { 1.1, 0.5 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0.35,
	})
	Fx.light(ctx, p + UP * 3, ctx.color, r * 2, 1.8, 0.5)
end

pieces.frostNova_seal = function(ctx: Fx.Ctx)
	local g, r = sizes(ctx)
	local yaw = math.atan2(-Fx.look(ctx).X, -Fx.look(ctx).Z)
	-- the seal bites the whole circle at once, then lies still
	SgKit.disc(g, "snowflake", r, ctx.color:Lerp(c.ICE_DEEP, 0.25), {
		seconds = 2,
		from = 0.35,
		grow = 0.04,
		fadeIn = 0.02,
		alpha = 0.22,
		tilt = CFrame.Angles(0, yaw, 0),
	})
	SgKit.disc(g, "cracks", r * 1.02, c.ICE_WHITE, {
		seconds = 1.8,
		from = 0.5,
		grow = 0.03,
		fadeIn = 0.02,
		alpha = 0.3,
		lift = 0.1,
		tilt = CFrame.Angles(0, yaw + 0.5, 0),
	})
	Fx.ring(ctx, g + UP * 0.7, "smoke", c.MIST, 26, r * 3, {
		drag = 3,
		life = { 0.5, 0.9 },
		sizeSeq = ns(0, r * 0.14, 1, r * 0.42),
		alphaSeq = ns(0, 0.45, 0.5, 0.65, 1, 1),
		rot = { 0, 360 },
		emission = 0.2,
	})
end

pieces.frostNova_fangs = function(ctx: Fx.Ctx)
	local g, r = sizes(ctx)
	local look = Fx.look(ctx)
	local body = CFrame.lookAt(g, g + look)
	local n = if ctx.simple then 4 else 7
	for i = 1, n do
		-- from the right through the front to the left, with the hand
		local u = (i - 1) / (n - 1)
		SgKit.after(0.02 + u * 0.12, function()
			local deg = -112 + 224 * u + SgKit.rng:NextNumber(-5, 5)
			local base = SgKit.ground(body:PointToWorldSpace(Fx.polar(deg, r * 0.93))) - UP * 0.3
			local out = (body:VectorToWorldSpace(Fx.polar(deg + SgKit.rng:NextNumber(-20, 20), 1))).Unit
			local tall = r * (if i % 2 == 0 then 0.62 else 0.44)
			fang(
				base,
				base + (UP + out * 0.42).Unit * tall,
				r * 0.17,
				STAND + u * BREAK,
				if i % 2 == 0 then ctx.color:Lerp(c.ICE_WHITE, 0.45) else ctx.color
			)
		end)
	end
	SgKit.after(0.05, function()
		-- the wreath between and behind them
		local function wreath(count: number, size: number, share: number)
			Fx.spray(ctx, CFrame.new(g + UP * size * 0.36), "iceShard", ctx.color, count, {
				colorSeq = ColorSequence.new(ctx.color:Lerp(c.ICE_WHITE, 0.5), ctx.color),
				area = V(r * 2 * share, 0.2, r * 2 * share),
				shape = "disc",
				surface = true,
				speed = { 0, 0.05 },
				life = { STAND, STAND + BREAK },
				sizeSeq = ns(0, size * 0.2, 0.04, size, 0.96, size, 1, 0),
				alphaSeq = ns(0, 0, 0.95, 0.05, 1, 1),
				rot = { -28, 28 },
				emission = 0.35,
			})
		end
		wreath(26, r * 0.3, 0.95)
		wreath(18, r * 0.18, 0.8)
	end)
end

pieces.frostNova_thaw = function(ctx: Fx.Ctx)
	local g, r = sizes(ctx)
	-- glitter hanging in the cold air
	Fx.spray(ctx, CFrame.new(g + UP * 1.5), "snowflake", c.ICE_WHITE, 26, {
		area = V(r * 1.6, 2, r * 1.6),
		speed = { 0.5, 2 },
		accel = V(0, -1.5, 0),
		life = { 0.9, 1.7 },
		sizeSeq = ns(0, 0, 0.15, 0.8, 1, 0.4),
		alphaSeq = ns(0, 0.1, 0.6, 0.3, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -60, 60 },
		emission = 0.6,
	})
	SgKit.after(STAND + BREAK * 0.4, function()
		-- the wreath breaks
		Fx.spray(ctx, CFrame.new(g + UP * 1.6), "debris", ctx.color:Lerp(c.ICE_WHITE, 0.4), 40, {
			area = V(r * 1.9, 1, r * 1.9),
			shape = "disc",
			surface = true,
			speed = { 3, 9 },
			accel = V(0, -40, 0),
			life = { 0.35, 0.6 },
			size = { 1.2, 0.3 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0.35,
		})
		Fx.spray(ctx, CFrame.new(g + UP * 0.6), "smoke", c.MIST, 16, {
			area = V(r * 1.9, 0.4, r * 1.9),
			shape = "disc",
			surface = true,
			speed = { 1, 2 },
			life = { 0.5, 0.9 },
			size = { r * 0.2, r * 0.38 },
			alpha = { 0.6, 1 },
			rot = { 0, 360 },
			emission = 0.2,
		})
	end)
end

return { pieces = pieces }
