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
	-- one line from the finger, held and shivering in place
	local seconds = 0.12
	local knees: { Vector3 } = { rng:NextUnitVector() * 0.9, rng:NextUnitVector() * 0.9 }
	local nextAt = 0.035
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		if t >= nextAt then
			nextAt = t + 0.035
			for i = 1, 2 do
				knees[i] = rng:NextUnitVector() * 0.9
			end
		end
		return nil
	end)
	local function point(i: number): Vector3?
		local h = hand()
		local to = if ctx.target then centre() else at
		if not h or not to then
			return nil
		end
		return h.Position:Lerp(to, i / 3) + (if i == 1 or i == 2 then knees[i] else Vector3.zero)
	end
	for i = 0, 2 do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.STORM_WHITE:Lerp(c.STORM_VIOLET, 0.35), {
			core = true,
			width = 0.42,
			seconds = seconds,
			hold = 0.75,
			brightness = 1.35,
			emission = 0.9,
			follow = function(): (Vector3?, Vector3?)
				return point(i), point(i + 1)
			end,
		})
	end
	-- the earth: out of the low weapon into the ground behind
	local tip = SgKit.point(ctx.caster, "tip")
	if tip and not ctx.simple then
		local g = SgKit.ground(tip - Fx.look(ctx) * 1.6)
		zigzag(tip, g, 1, 0, 0.35, 0.1, 0.1, c.STORM_VIOLET)
		Fx.sparks(
			ctx,
			g + UP * 0.2,
			c.STORM_VIOLET,
			12,
			16,
			{ area = V(1.4, 0.1, 1.4), spread = 180, size = { 1.3, 0.2 } }
		)
	end
end

pieces.staticShock_net = function(ctx: Fx.Ctx)
	local base = feet(ctx)
	-- strands from the ground over the body and down, drawn tighter with every jump
	local function net(wide: number, strands: number, seconds: number, color: Color3, width: number)
		local g = base()
		if not g then
			return
		end
		local turn = rng:NextNumber(0, math.pi)
		for i = 1, if ctx.simple then 1 else strands do
			local a = turn + i / strands * math.pi
			local out = V(math.cos(a), 0, math.sin(a)) * wide
			local across = V(-math.sin(a), 0, math.cos(a)) * wide * 0.35
			local from = g + out + UP * 0.2
			local top = g + UP * rng:NextNumber(5.4, 6.8) + across
			zigzag(from, top, 2, 1.7, width, width * 0.8, seconds, color)
			zigzag(top, g - out * 0.9 + UP * rng:NextNumber(0.2, 1.4), 2, 1.5, width * 0.8, 0.06, seconds, color)
		end
	end
	local function star(radius: number, color: Color3, seconds: number, alpha: number)
		-- branching discharge standing over the whole body
		SgKit.standDisc(function(): Vector3?
			local g = base()
			return if g then g + UP * 2.8 else nil
		end, "cracks", radius, color, { seconds = seconds, angle = rng:NextNumber(0, 360), from = 0.6, alpha = alpha })
	end
	net(2.8, 1, 0.11, c.STORM_VIOLET, 0.34)
	star(5, c.STORM_VIOLET, 0.12, 0.05)
	for i, wait in TWITCHES do
		SgKit.after(wait, function()
			net(2.7 - i * 0.3, 1, 0.05, if i == 1 then c.STORM_WHITE else c.STORM_VIOLET, 0.34 - i * 0.03)
			star(5.2 - i * 0.5, c.STORM_VIOLET, 0.055, 0)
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
	for wait = 0.4, stun - 0.05, 0.13 do
		SgKit.after(wait + rng:NextNumber(0, 0.04), function()
			SgKit.standDisc(
				function(): Vector3?
					local f = body()
					return if f then f.Position else nil
				end,
				"cracks",
				rng:NextNumber(2.8, 3.8),
				c.STORM_VIOLET,
				{
					seconds = 0.1,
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
