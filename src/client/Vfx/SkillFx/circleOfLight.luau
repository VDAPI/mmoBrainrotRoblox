--!strict
-- Circle of Light's pieces (Data/SkillFx/circleOfLight). The motion: the right leg is the arm of a compass: from 0.25 one
-- full turn to the left over the ground, closed at the hit (0.50) with the left hand on high.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local ARM = 4 -- studs the foot draws at
local DRAW = 0.25 -- seconds the turn takes
local LEAP = 0.16 -- seconds the line takes from there to the true edge
local RISE = 0.95 -- seconds the hoop climbs
local HIGH = 6.5
local LAP = 0.02 -- share of the hoop its pieces overlap by, each way

local GREEN = c.HEAL
local PALE = c.HEAL:Lerp(c.HOLY_CREAM, 0.6)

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

pieces.circleOfLight_compass = function(ctx: Fx.Ctx)
	local live = Fx.follow(ctx, "feet")
	local body = Fx.body(ctx)
	local g = SgKit.ground(body.Position) + UP * 0.35
	Fx.beat(ctx, DRAW, function()
		-- (its angle from the right side, turning left, as the foot does)
		local now = clock(DRAW - 0.045) -- (then the hoop takes the line over)
		local function on(u: number): Vector3?
			if now() >= 1 or not live() then
				return nil
			end
			local p = body:VectorToWorldSpace(Fx.polar(-90 + 350 * u, ARM))
			return g + p
		end
		SgKit.ribbon(on, DRAW - 0.03, PALE, {
			width = 0.65,
			life = DRAW * 1.6,
			to = GREEN,
			beams = 3,
			coreOnly = true,
			white = 0,
			brightness = 1.2,
			simple = ctx.simple,
		})
		local function head(): CFrame?
			local p = on(now())
			return if p then CFrame.new(p + UP * 0.2) else nil
		end
		Fx.stream(ctx, head, "glow", PALE, 70, DRAW - 0.02, {
			speed = { 0, 0.3 },
			life = { 0.08, 0.12 },
			size = { 2, 0.8 },
			alpha = { 0.15, 1 },
			emission = 0.8,
		})
		Fx.stream(ctx, head, "spark", c.HOLY_PALE, 130, DRAW, {
			dir = UP,
			spread = 40,
			speed = { 5, 11 },
			life = { 0.25, 0.45 },
			size = { 0.8, 0.1 },
			accel = V(0, -20, 0),
			parallel = true,
		})
	end)
end

pieces.circleOfLight_close = function(ctx: Fx.Ctx)
	local at = ctx.at or Fx.feetOf(ctx)
	local g = SgKit.ground(at)
	Fx.pop(ctx, g + UP * 0.8 + Fx.body(ctx).RightVector * ARM, "rays", PALE, 4.4, 0.09)
	Fx.light(ctx, g + UP * 4, PALE, 26, 1.5, 0.8)
	-- the healer himself lights up as the hoop leaves
	Fx.spray(ctx, g + UP * 2.8, "glow", GREEN, 1, {
		speed = { 0, 0 },
		life = { 0.6, 0.6 },
		sizeSeq = ns(0, 5, 0.4, 7, 1, 7.5),
		alphaSeq = ns(0, 0.45, 0.4, 0.55, 1, 1),
		exact = true,
		emission = 0.5,
	})
end

pieces.circleOfLight_hoop = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	local whole = LEAP + RISE
	local now = 0
	SgKit.over(whole, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	local function size(): (number, number)
		local a = math.clamp(now / LEAP, 0, 1)
		local b = math.clamp((now - LEAP * 0.8) / RISE, 0, 1)
		return ARM + (r - ARM) * (1 - (1 - a) * (1 - a)) - r * 0.08 * b, 0.4 + HIGH * b * (2 - b)
	end
	-- the hoop: a wide soft band and a bright line in it, a lifted cloth of light
	local function hoop(width: number, color: Color3, alpha: number, emission: number, under: number)
		for i = 0, 2 do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, {
				core = true,
				width = width,
				seconds = whole,
				hold = 0.45,
				ends = 2 * LAP / (1 / 3 + 2 * LAP), -- (each fades out over the next: no seam)
				alpha = alpha,
				brightness = 1.2,
				emission = emission,
				path = {
					fn = function(u: number): Vector3?
						local out, up = size()
						local a = u * math.pi * 2
						return g + V(math.cos(a) * out, math.max(0.3, up - under), math.sin(a) * out)
					end,
					u0 = i / 3 - LAP,
					u1 = (i + 1) / 3 + LAP,
					grow = 0,
				},
			})
		end
	end
	hoop(0.42, PALE, 0, 0.8, 0)
	if not ctx.simple then
		hoop(2, GREEN, 0.45, 0.4, 0.9)
	end
	-- threads of the cloth hanging from it down to the ground
	SgKit.after(LEAP * 0.8, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local out, up = size()
				local a = SgKit.rng:NextNumber(0, math.pi * 2)
				return CFrame.new(g + V(math.cos(a) * out, math.max(1.2, up * 0.55), math.sin(a) * out))
			end,
			"spark",
			GREEN,
			230,
			whole * 0.7,
			{
				colorSeq = Fx.cs(PALE, GREEN, GREEN, 0.4),
				speed = { 3, 5 },
				spread = 3,
				life = { 0.35, 0.55 },
				sizeSeq = ns(0, 2.6, 0.4, 4.6, 1, 3),
				alphaSeq = ns(0, 0.6, 0.25, 0.2, 1, 1),
				squash = -0.2,
				emission = 0.7,
			}
		)
	end)
	Fx.stream(
		ctx,
		function(): CFrame?
			local out, up = size()
			local a = SgKit.rng:NextNumber(0, math.pi * 2)
			return CFrame.new(g + V(math.cos(a) * out, up, math.sin(a) * out))
		end,
		"spark",
		c.HOLY_PALE,
		110,
		whole * 0.8,
		{
			speed = { 0.5, 3 },
			life = { 0.5, 0.9 },
			size = { 0.8, 0.1 },
			accel = V(0, -4, 0),
		}
	)
end

pieces.circleOfLight_spring = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	-- the true edge stays on the ground
	SgKit.disc(
		g,
		"ring",
		r * 1.04,
		PALE,
		{ seconds = 1.6, from = ARM / r, grow = LEAP / 1.6, fadeIn = 0.02, alpha = 0.3 }
	)
	SgKit.disc(
		g,
		"glow",
		r * 1.25,
		GREEN,
		{ seconds = 1.3, from = 0.4, grow = 0.2, fadeIn = 0.03, alpha = 0.5, lift = 0.1 }
	)
	-- light wells up under everybody in it
	SgKit.after(LEAP * 0.6, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local a = SgKit.rng:NextNumber(0, math.pi * 2)
				local d = r * 0.92 * math.sqrt(SgKit.rng:NextNumber(0.03, 1))
				return CFrame.new(g + V(math.cos(a) * d, 0.6, math.sin(a) * d))
			end,
			"glow",
			GREEN,
			70,
			0.8,
			{
				colorSeq = Fx.cs(PALE, GREEN, GREEN, 0.4),
				speed = { 4, 8 },
				spread = 5,
				life = { 0.6, 1 },
				size = { 1.3, 0.2 },
				alpha = { 0.1, 0.9 },
				emission = 0.7,
			}
		)
	end)
end

return { pieces = pieces }
