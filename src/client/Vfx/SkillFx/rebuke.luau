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

local NEAR = 3 -- studs out where the wall stands up
local RUN = 0.14 -- seconds it takes to the edge of the cone
local SWEEP = 0.04 -- seconds from the right edge to the left one...
local LIFE = 0.5
local TALL = 5
local MIDDLE = 1.9 -- studs more in the middle, over the heads of those it pushes
local BARS = 7

pieces.rebuke_breath = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	local live = math.max(0.05, ctx.seconds - 0.07)
	-- the air is drawn in from the front to the fist
	Fx.gather(ctx, hand, "smoke", c.HOLY_CREAM, 4.5, 46, live, {
		spread = 0,
		life = { 0.13, 0.18 },
		size = { 1.9, 0.5 },
		alpha = { 0.8, 0.35 },
		rot = { 0, 360 },
		emission = 0.35,
	})
	Fx.gather(ctx, hand, "spark", c.HOLY_PALE, 4, 70, live, {
		spread = 0,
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

-- The gate: bars of light standing in a row, drawn from the right to the left with the hand while they already run out,
-- and the line of light at their foot, thinned to nothing at both ends.
pieces.rebuke_gate = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local floor = SgKit.ground(frame.Position).Y - frame.Position.Y
	local now = 0
	SgKit.over(LIFE, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	local function out(late: number): number
		local u = math.clamp((now - late) / RUN, 0, 1)
		return NEAR + (r - NEAR) * (1 - (1 - u) ^ 1.6)
	end
	local n = if ctx.simple then 5 else BARS
	for i = 1, n do
		local u = (i - 0.5) / n
		local late = SWEEP * u
		local tall = (TALL * (1 - 0.22 * (2 * u - 1) ^ 2) + MIDDLE * math.max(0, 1 - (2 * u - 1) ^ 2 * 2))
			* (if i % 2 == 0 then 1 else 0.92)
		SgKit.after(late, function()
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.HOLY_PALE:Lerp(c.HOLY_CREAM, 0.25), {
				width = 3.1,
				width1 = 2.3,
				seconds = LIFE - late - 0.06,
				hold = 0.6,
				alpha = 0,
				ends = 0.14,
				emission = 0.6,
				brightness = 1.25,
				speed = 3,
				follow = function(): (Vector3?, Vector3?)
					local at = Fx.polar(angle * (0.94 * u - 0.47), out(late), floor - 0.3)
					local p = frame:PointToWorldSpace(at)
					-- they lean forward as they are pushed, and stand up where they stop
					local lean = frame:VectorToWorldSpace(V(at.X, 0, at.Z).Unit)
						* (0.9 * math.max(0, 1 - (now - late) / RUN))
					local g = math.clamp((now - late) / 0.04, 0.3, 1)
					return p, p + UP * tall * g - lean
				end,
			})
		end)
	end
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.HOLY_PALE, {
		core = true,
		width = 0.6,
		seconds = LIFE,
		hold = 0.4,
		ends = 0.3,
		emission = 0.7,
		brightness = 1.2,
		segments = 20,
		path = {
			fn = function(u: number): Vector3?
				return frame:PointToWorldSpace(Fx.polar(angle * (u - 0.5), out(SWEEP * u) + 0.2, floor + 0.4))
			end,
			u0 = 0,
			u1 = 1,
			grow = 0,
		},
	})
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
	local ground = SgKit.ground(frame.Position).Y
	-- where it stops, on the true edge, a low bank of dust stands and lies down slowly, light sinking into it
	local n = 0
	local function edge(up: number): CFrame
		n += 1
		local u = (n * 0.618) % 1 -- (evenly over the whole arc)
		local p = frame:PointToWorldSpace(Fx.polar(angle * (u - 0.5), r))
		local at = V(p.X, ground + up, p.Z)
		return CFrame.lookAt(at, at + V(p.X - frame.X, 0, p.Z - frame.Z))
	end
	SgKit.after(RUN, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				return edge(0.65)
			end,
			"smoke",
			c.HOLY_CREAM:Lerp(c.DUST, 0.55),
			260,
			0.1,
			{
				normal = Enum.NormalId.Front,
				spread = 14,
				speed = { 1, 3 },
				drag = 3,
				life = { 0.6, 0.75 },
				sizeSeq = ns(0, 1.6, 0.3, 2.7, 1, 3.2),
				alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -30, 30 },
				emission = 0.2,
			}
		)
		Fx.stream(
			ctx,
			function(): CFrame?
				return edge(SgKit.rng:NextNumber(1, TALL * 0.8))
			end,
			"spark",
			c.HOLY_PALE,
			110,
			0.22,
			{
				speed = { 1, 4 },
				life = { 0.4, 0.7 },
				size = { 0.9, 0.2 },
				accel = V(0, -7, 0),
			}
		)
	end)
end

return { pieces = pieces }
