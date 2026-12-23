--!strict
-- Rebuke's pieces (Data/SkillFx/rebuke). The motion: the left fist crosses to the right of the chest until 0.11, opens from
-- 0.155, its back goes through the middle of the cone at the hit (0.20) and reaches the left edge at 0.27.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local NEAR = 2.6 -- studs out where the wall stands up
local RUN = 0.24 -- seconds it takes to the edge of the cone
local SWEEP = 0.13 -- seconds from the right edge to the left one...
local LIFE = 0.5
local TALL = 6.4

-- The share (0..1) of `seconds` that has passed since the call, read every frame.
local function clock(seconds: number): () -> number
	local now = 0
	SgKit.over(seconds, function(u: number): boolean?
		now = u
		return nil
	end)
	return function(): number
		return now
	end
end

pieces.rebuke_breath = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	local live = math.max(0.05, ctx.seconds - 0.07)
	-- the air is drawn in from the front to the fist
	Fx.gather(ctx, hand, "smoke", c.HOLY_CREAM, 4.5, 46, live, {
		life = { 0.13, 0.18 },
		size = { 1.9, 0.5 },
		alpha = { 0.8, 0.35 },
		rot = { 0, 360 },
		emission = 0.35,
	})
	Fx.gather(ctx, hand, "spark", c.HOLY_PALE, 4, 70, live, {
		life = { 0.12, 0.16 },
		size = { 1.2, 0.5 },
		squash = -0.4,
		parallel = true,
	})
	Fx.stream(ctx, hand, "glow", c.HOLY_PALE, 50, live, {
		speed = { 0, 0.2 },
		life = { 0.06, 0.09 },
		size = { 1.1, 1.7 },
		alpha = { 0.35, 1 },
		locked = true,
		emission = 0.7,
	})
end

pieces.rebuke_slam = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local at = (body * CFrame.new(0, 1.2, -NEAR)).Position
	Fx.pop(ctx, at, "hitStar", c.HOLY_CREAM, 4.6, 0.08)
	Fx.light(ctx, at + UP, c.HOLY_PALE, 18, 1.7, 0.35)
end

-- The gate: a curved wall of wind and light, drawn from the right to the left with the hand while it already runs out.
pieces.rebuke_gate = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local floor = SgKit.ground(frame.Position).Y - frame.Position.Y
	local run = clock(RUN)
	local function out(): number
		local u = run()
		return NEAR + (r - NEAR) * (1 - (1 - u) * (1 - u))
	end
	local function line(up: number, bulge: number, width: number, color: Color3, alpha: number, o: { [string]: any })
		local function fn(u: number): Vector3?
			return frame:PointToWorldSpace(Fx.polar(angle * (u - 0.5), out() + bulge, floor + up))
		end
		local look: any = {
			width = width,
			seconds = LIFE,
			hold = 0.45,
			alpha = alpha,
			brightness = 1.2,
			path = { fn = fn, u0 = 0, u1 = 1, grow = SWEEP * 0.6 },
		}
		for k, v in o do
			look[k] = v
		end
		SgKit.beam(Vector3.zero, Vector3.zero, o.key or "trailSoft", color, look)
	end
	-- the leaf of the gate, its foot, its middle and its upper edge
	line(TALL * 0.5, 0, TALL, c.HOLY, 0.3, { key = "beamHoly", emission = 0.45, speed = 3, length = 9 })
	line(TALL * 0.5, 0.1, TALL * 0.8, c.GOLD_DEEP, 0.62, { core = true, emission = 0.25 })
	line(TALL, -0.2, 0.42, c.HOLY_PALE:Lerp(c.HOLY_CREAM, 0.4), 0, { core = true, emission = 0.9 })
	line(0.5, 0.2, 0.5, c.HOLY_PALE, 0.05, { core = true, emission = 0.8 })
	-- bars of light standing in it, shooting up as it runs
	Fx.stream(
		ctx,
		function(): CFrame?
			local u = SgKit.rng:NextNumber(0, math.clamp(run() * RUN / (SWEEP * 0.6), 0.1, 1))
			return CFrame.new(
				frame:PointToWorldSpace(Fx.polar(angle * (u - 0.5), out() + 0.1, floor + SgKit.rng:NextNumber(1.6, 3)))
			)
		end,
		"spark",
		c.HOLY_PALE,
		170,
		0.32,
		{
			colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.35),
			speed = { 3, 7 },
			spread = 3,
			life = { 0.2, 0.34 },
			sizeSeq = ns(0, 2, 0.35, 5, 1, 2),
			alphaSeq = ns(0, 0.15, 0.5, 0.35, 1, 1),
			squash = -0.1,
			emission = 0.7,
		}
	)
end

pieces.rebuke_gust = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local g = SgKit.ground(frame.Position)
	local low = CFrame.lookAt(g + UP * 0.6, g + UP * 0.6 + frame.LookVector)
	-- dust rolling before the gate
	Fx.dust(ctx, low, c.DUST:Lerp(c.HOLY_CREAM, 0.45), 44, 2.9, {
		dir = frame.LookVector,
		yawSpread = angle / 2,
		spread = 5,
		speed = { r * 3.4, r * 4.6 },
		drag = 4,
		life = { 0.5, 0.95 },
	})
	-- streaks of wind on the wall's whole height
	Fx.spray(ctx, frame * CFrame.new(0, 0.4, 0), "spark", c.HOLY_PALE, 26, {
		dir = frame.LookVector,
		yawSpread = angle / 2,
		spread = 9,
		area = V(1.5, 4, 1.5),
		speed = { r * 3.6, r * 5.4 },
		drag = 4,
		life = { 0.22, 0.4 },
		sizeSeq = ns(0, 1.4, 0.3, 3, 1, 0.6),
		alphaSeq = ns(0, 0.1, 0.5, 0.3, 1, 1),
		colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.35),
		squash = -0.5,
		parallel = true,
	})
	-- pebbles and turf thrown along
	Fx.spray(ctx, low, "debris", c.ROCK, 16, {
		dir = frame.LookVector + UP * 0.45,
		yawSpread = angle / 2,
		spread = 12,
		speed = { 10, 24 },
		life = { 0.5, 0.85 },
		size = { 0.6, 0.3 },
		accel = V(0, -42, 0),
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0,
	})
end

pieces.rebuke_wake = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local ground = SgKit.ground(frame.Position).Y + 0.7
	local run = clock(RUN)
	-- a bank of glowing dust rides at its foot and lies down slowly at the true edge
	SgKit.after(0.03, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local u = run()
				local out = NEAR + (r - 0.6 - NEAR) * (1 - (1 - u) * (1 - u))
				local p = frame:PointToWorldSpace(Fx.polar(angle * SgKit.rng:NextNumber(-0.5, 0.5), out))
				local at = V(p.X, ground, p.Z)
				return CFrame.lookAt(at, at + V(p.X - frame.X, 1.5, p.Z - frame.Z))
			end,
			"smoke",
			c.HOLY_PALE:Lerp(c.DUST, 0.45),
			170,
			0.34,
			{
				normal = Enum.NormalId.Front,
				spread = 25,
				speed = { 2, 5 },
				drag = 3,
				life = { 0.6, 1 },
				sizeSeq = ns(0, 1.4, 0.4, 2.8, 1, 3.4),
				alphaSeq = ns(0, 0.2, 0.45, 0.4, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -30, 30 },
				emission = 0.25,
			}
		)
		Fx.stream(
			ctx,
			function(): CFrame?
				local p = frame:PointToWorldSpace(Fx.polar(angle * SgKit.rng:NextNumber(-0.5, 0.5), r - 0.3))
				return CFrame.new(p.X, ground + SgKit.rng:NextNumber(0, TALL * 0.8), p.Z)
			end,
			"spark",
			c.HOLY_PALE,
			110,
			0.4,
			{
				speed = { 1, 4 },
				life = { 0.5, 0.9 },
				size = { 0.6, 0.1 },
				accel = V(0, -7, 0),
			}
		)
	end)
end

return { pieces = pieces }
