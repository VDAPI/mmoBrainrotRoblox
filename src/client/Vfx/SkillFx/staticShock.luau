--!strict
-- Static Shock's pieces (Data/SkillFx/staticShock). The motion: the left hand cocked behind the ear (0.10-0.18), stamped
-- forward side on at the hit (0.26), the weapon low behind (the earth). Held until 0.34, then three twitches: 0.40, 0.46,
-- 0.52. The net on the target jumps with them.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local rng = SgKit.rng

local TWITCHES = { 0.14, 0.2, 0.26 } -- after the hit

-- A broken line a -> b of straight pieces, thrown to one side and the other by `jag`; `wide` at a, `thin` at b.
local function zigzag(
	a: Vector3,
	b: Vector3,
	n: number,
	jag: number,
	wide: number,
	thin: number,
	seconds: number,
	color: Color3
)
	local dir = b - a
	if dir.Magnitude < 0.3 then
		return
	end
	local side = dir:Cross(if math.abs(dir.Unit.Y) > 0.9 then Vector3.xAxis else UP).Unit
	local up = side:Cross(dir.Unit)
	local sign = if rng:NextNumber() < 0.5 then -1 else 1
	local from = a
	for i = 1, n do
		local to = b
		if i < n then
			to = a
				+ dir * (i / n + rng:NextNumber(-0.08, 0.08))
				+ (side * sign + up * rng:NextNumber(-0.7, 0.7)) * jag * rng:NextNumber(0.7, 1.2)
			sign = -sign
		end
		SgKit.beam(from, to, "trailSoft", color, {
			core = true,
			width = wide + (thin - wide) * (i - 1) / n,
			width1 = wide + (thin - wide) * i / n,
			seconds = seconds,
			hold = 0.6,
			brightness = 1.2,
			emission = 0.7,
		})
		from = to
	end
end

-- The struck body's feet, live.
local function feet(ctx: Fx.Ctx): () -> Vector3?
	local centre = SgKit.centreOf(ctx.target)
	local at = ctx.at
	return function(): Vector3?
		local p = if ctx.target then centre() else at
		return if p then SgKit.ground(p) else nil
	end
end

pieces.staticShock_hairs = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	local still = ctx.seconds - 0.045 -- quiet just before the blow
	SgKit.after(0.06, function()
		Fx.stream(ctx, hand, "spark", c.STORM_VIOLET, 80, still - 0.06, {
			speed = { 6, 16 },
			life = { 0.07, 0.14 },
			size = { 1.6, 0.3 },
			parallel = true,
			squash = -0.5,
		})
		Fx.stream(ctx, hand, "glow", c.STORM_DEEP, 30, still - 0.06, {
			speed = { 0, 0 },
			life = { 0.08, 0.12 },
			size = { 1.6, 2.4 },
			alpha = { 0.45, 0.9 },
			locked = true,
			emission = 0.5,
		})
	end)
	for i, at in { 0.1, 0.15, 0.19 } do
		SgKit.after(at, function()
			local h = hand()
			if h then
				local off = rng:NextUnitVector()
				zigzag(
					h.Position,
					h.Position + (off + UP * 0.6).Unit * (0.9 + i * 0.6),
					2,
					0.4,
					0.28,
					0.05,
					0.05,
					c.STORM_VIOLET
				)
			end
		end)
	end
end

pieces.staticShock_snap = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at, "hitStar", c.STORM_WHITE, 5.5, 0.08)
	Fx.pop(ctx, at, "glow", c.STORM_DEEP, 9, 0.16, { emission = 0.5, zOffset = -2 })
	Fx.light(ctx, at, c.STORM_DEEP, 17, 2.2, 0.3)
end

pieces.staticShock_bridge = function(ctx: Fx.Ctx)
	local hand, centre = SgKit.follow(ctx.caster, "l"), SgKit.centreOf(ctx.target)
	local at = ctx.at
	-- one line from the finger, held and shivering in place: hard kinks, a thin white heart
	local seconds = 0.13
	local n = if ctx.simple then 3 else 4
	local across = SgKit.viewRight(Vector3.xAxis)
	local knees: { Vector3 } = {}
	local function jolt()
		local sign = if rng:NextNumber() < 0.5 then -1 else 1
		for i = 1, n - 1 do
			knees[i] = (across * sign * 0.8 + UP * sign * rng:NextNumber(0.5, 0.8)) * rng:NextNumber(0.8, 1.2)
			sign = -sign
		end
	end
	jolt()
	local nextAt = 0.045
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		if t >= nextAt then
			nextAt = t + 0.045
			jolt()
		end
		return nil
	end)
	local function point(i: number): Vector3?
		local h = hand()
		local to = if ctx.target then centre() else at
		if not h or not to then
			return nil
		end
		return h.Position:Lerp(to, i / n) + (knees[i] or Vector3.zero)
	end
	for i = 0, n - 1 do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.STORM_WHITE, {
			core = true,
			width = if ctx.simple then 0.5 else 0.34,
			seconds = seconds,
			hold = 0.8,
			brightness = 1.4,
			emission = 0.9,
			follow = function(): (Vector3?, Vector3?)
				return point(i), point(i + 1)
			end,
		})
	end
	-- the violet haze round it
	local a, b = point(0), point(n)
	if a and b and (b - a).Magnitude > 1 then
		Fx.spray(ctx, CFrame.lookAt((a + b) / 2, b), "glow", c.STORM_DEEP, 40, {
			area = V(0.4, 0.7, (b - a).Magnitude),
			speed = { 0, 0 },
			life = { 0.11, 0.13 },
			size = { 1.9, 1.5 },
			alpha = { 0.3, 0.8 },
			emission = 0.5,
			zOffset = -0.5,
		})
	end
	-- the earth: out of the low weapon into the ground behind
	local tip = SgKit.point(ctx.caster, "tip")
	if tip and not ctx.simple then
		Fx.sparks(
			ctx,
			SgKit.ground(tip - Fx.look(ctx) * 1.6) + UP * 0.2,
			c.STORM_VIOLET,
			12,
			16,
			{ area = V(1.4, 0.1, 1.4), spread = 180, size = { 1.3, 0.2 } }
		)
	end
end

pieces.staticShock_net = function(ctx: Fx.Ctx)
	local base = feet(ctx)
	-- hoops from the ground over the whole body and down again, every one two strands of the net: thrown wide and drawn
	-- tight in `pull` seconds
	local function net(wide: number, tight: number, tall: number, pull: number, seconds: number, heavy: number)
		local turn = rng:NextNumber(0, math.pi)
		local n = if ctx.simple then 2 else 4
		local now = 0
		SgKit.over(seconds, function(_u: number, t: number): boolean?
			now = t
			return nil
		end)
		for i = 1, n do
			local a = turn + i / n * math.pi
			local out = V(math.cos(a), 0, math.sin(a))
			local lean = V(-out.Z, 0, out.X) * rng:NextNumber(-0.9, 0.9)
			SgKit.beam(
				Vector3.zero,
				Vector3.zero,
				"beamLightning",
				if i % 2 == 0 then c.STORM_WHITE else c.STORM_VIOLET,
				{
					width = heavy,
					seconds = seconds,
					hold = 0.75,
					brightness = 1.4,
					emission = 0.85,
					path = {
						fn = function(u: number): Vector3?
							local g = base()
							if not g then
								return nil
							end
							local k = math.clamp(now / pull, 0, 1)
							local r = wide + (tight - wide) * k * k
							local h = tall * (1 - 0.18 * k * k)
							local t = math.rad(-8 + 196 * u)
							return g + out * math.cos(t) * r + lean * math.sin(t) + UP * (0.5 + math.sin(t) * h)
						end,
						u0 = 0.05,
						u1 = 0.95,
						grow = 0,
					},
				}
			)
		end
	end
	local function star(radius: number, seconds: number, alpha: number)
		-- branching discharge standing over the whole body
		SgKit.standDisc(
			function(): Vector3?
				local g = base()
				return if g then g + UP * 3 else nil
			end,
			"cracks",
			radius,
			c.STORM_VIOLET,
			{ seconds = seconds, angle = rng:NextNumber(0, 360), from = 0.6, alpha = alpha }
		)
	end
	net(4.2, 2.6, 9, 0.08, 0.13, 2)
	star(5, 0.12, 0.1)
	for i, wait in TWITCHES do
		SgKit.after(wait, function()
			net(3 - i * 0.2, 2.4 - i * 0.2, 8 - i * 0.4, 0.04, 0.055, 1.8)
			star(5.4 - i * 0.4, 0.055, 0)
			local g = base()
			if g then
				Fx.sparks(
					ctx,
					g + UP * 3,
					c.STORM_VIOLET,
					12,
					26,
					{ area = V(2, 4, 2), size = { 2, 0.4 }, life = { 0.2, 0.4 } }
				)
			end
		end)
	end
	local g = base()
	if g then
		Fx.spray(ctx, g + UP * 3, "spark", c.STORM_VIOLET, 26, {
			area = V(2, 4, 2),
			speed = { 16, 34 },
			drag = 3,
			accel = V(0, -36, 0),
			life = { 0.25, 0.55 },
			size = { 2.4, 0.5 },
			parallel = true,
			squash = -0.6,
		})
		Fx.dust(ctx, CFrame.new(g + UP * 0.4), c.STORM_DEEP:Lerp(c.DUST_DARK, 0.6), 10, 2.2, {
			area = V(2, 0.2, 2),
			spreadXY = Vector2.new(80, 80),
		})
	end
end

pieces.staticShock_static = function(ctx: Fx.Ctx)
	local base = feet(ctx)
	local def = ctx.skill.effects and ctx.skill.effects[1]
	local stun = math.clamp(tonumber(def and def.duration) or 0.8, 0.5, 2)
	local function body(): CFrame?
		local g = base()
		return if g then CFrame.new(g + UP * 2.8) else nil
	end
	-- it scores the ground round the feet
	local ground = base()
	if ground then
		SgKit.disc(ground, "cracks", 3.8, c.STORM_VIOLET, {
			seconds = math.max(0.9, stun + 0.1),
			from = 0.5,
			grow = 0.08,
			fadeIn = 0.02,
			alpha = 0,
			hold = 0.6,
		})
	end
	-- the current crawls over the body until the stun ends
	Fx.stream(ctx, body, "spark", c.STORM_VIOLET, 46, stun, {
		area = V(3, 5.4, 3),
		speed = { 2, 9 },
		life = { 0.08, 0.18 },
		size = { 2.4, 0.6 },
		parallel = true,
		squash = -0.5,
	})
	Fx.stream(ctx, body, "glow", c.STORM_DEEP, 16, stun * 0.8, {
		area = V(1, 3, 1),
		speed = { 0, 0 },
		life = { 0.15, 0.25 },
		size = { 4, 5 },
		alpha = { 0.72, 1 },
		emission = 0.5,
	})
	for wait = 0.4, stun - 0.05, 0.18 do
		SgKit.after(wait + rng:NextNumber(0, 0.04), function()
			SgKit.standDisc(
				function(): Vector3?
					local f = body()
					return if f then f.Position else nil
				end,
				"cracks",
				rng:NextNumber(3.6, 4.6),
				c.STORM_VIOLET,
				{
					seconds = 0.12,
					angle = rng:NextNumber(0, 360),
					alpha = 0.05,
				}
			)
		end)
	end
	-- the last sparks fall off the burnt fingers
	local hand = SgKit.follow(ctx.caster, "l")
	SgKit.after(0.14, function()
		Fx.stream(ctx, hand, "spark", c.STORM_VIOLET, 26, 0.22, {
			normal = Enum.NormalId.Bottom,
			spread = 30,
			speed = { 1, 5 },
			accel = V(0, -24, 0),
			life = { 0.3, 0.5 },
			size = { 1.1, 0.2 },
			parallel = true,
		})
	end)
end

return { pieces = pieces }
