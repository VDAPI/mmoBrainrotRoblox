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
local LEAP = 0.34 -- seconds the line takes from there to the true edge
local RISE = 0.95 -- seconds the hoop climbs
local HIGH = 5.6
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

-- How far from the middle the wave is `t` seconds after it was let go.
local function reached(t: number, r: number): number
	local a = math.clamp(t / LEAP, 0, 1)
	return ARM + (r - ARM) * (1 - (1 - a) ^ 1.6)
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
		local b = math.clamp((now - LEAP * 0.85) / RISE, 0, 1)
		-- (a wave on its way out: a crest over the ground, which the edge throws up)
		return reached(now, r) - r * 0.06 * b,
			0.5 + 0.9 * math.sin(math.clamp(now / LEAP, 0, 1) * math.pi) + HIGH * b * (2 - b)
	end
	-- the hoop: a wide soft band and a bright line in it, a lifted cloth of light
	local function hoop(width: number, color: Color3, alpha: number, emission: number, under: number)
		for i = 0, 2 do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, {
				core = true,
				width = width,
				seconds = whole,
				hold = 0.55,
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
	hoop(0.5, PALE, 0, 0.7, 0)
	if not ctx.simple then
		hoop(1.7, GREEN, 0.3, 0.35, 0.8)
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
	-- the true edge glows as the wave gets there, then only the wave is left (the ground inside stays clear: a circle
	-- that is filled is Sanctuary's)
	SgKit.after(LEAP * 0.9, function()
		SgKit.disc(
			g,
			"ring",
			r,
			PALE,
			{ seconds = 0.7, from = 0.97, fadeIn = 0.04, alpha = 0.35, hold = 0.3, edge = true }
		)
	end)
	-- light wells up behind the wave, for a moment, wherever it has just gone by
	local now = clock(LEAP + 0.12)
	Fx.stream(
		ctx,
		function(): CFrame?
			local a = SgKit.rng:NextNumber(0, math.pi * 2)
			local d = math.max(2, reached(now() * (LEAP + 0.12), r) - SgKit.rng:NextNumber(0.3, 3.2))
			return CFrame.new(g + V(math.cos(a) * d, 0.5, math.sin(a) * d))
		end,
		"spark",
		GREEN,
		260,
		LEAP + 0.1,
		{
			colorSeq = Fx.cs(PALE, GREEN, GREEN, 0.4),
			dir = UP,
			spread = 8,
			speed = { 5, 11 },
			drag = 2,
			life = { 0.4, 0.75 },
			sizeSeq = ns(0, 1.2, 0.3, 2.8, 1, 0.6),
			alphaSeq = ns(0, 0.2, 0.5, 0.25, 1, 1),
			squash = -0.3,
			parallel = true,
			emission = 0.6,
		}
	)
end

return { pieces = pieces }
