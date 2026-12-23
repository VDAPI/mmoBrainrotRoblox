--!strict
-- Combustion's pieces (Data/SkillFx/combustion). The motion: the open left hand finds the fire on the target (0.055-0.195),
-- crushes it in the fist at the hit (0.26), squeezes (0.32) and is thrown open at 0.40: it bursts then.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local OPEN = 0.1 -- seconds from the crush to the first jet: full (0.04 later) as the hand is thrown open

local function flame(color: Color3): ColorSequence
	return Fx.cs(color:Lerp(c.FIRE_HOT, 0.45), color, c.FIRE_DEEP, 0.3)
end

-- The middle of the burning body: live, else where the blow landed.
local function heart(ctx: Fx.Ctx): () -> Vector3?
	local live = if ctx.target then SgKit.centreOf(ctx.target) else nil
	local at = ctx.at or ctx.aim
	return function(): Vector3?
		return (if live then live() else nil) or at
	end
end

-- One stiff jet: a tongue of fire along `dir` round a hot thorn of light.
local function jet(ctx: Fx.Ctx, from: Vector3, dir: Vector3, long: number, thick: number, bare: boolean?)
	local d = dir.Unit
	SgKit.spike(from + d * 0.5, d, long, thick, c.HEAT, {
		seconds = 0.24,
		grow = 0.03,
		hold = 0.7,
		alpha = 0.1,
		emission = 0.5,
		brightness = 1.35,
	})
	if bare then
		return
	end
	Fx.spray(ctx, from + d * 0.6, "fire", ctx.color, 11, {
		colorSeq = flame(ctx.color),
		dir = d,
		spread = 4,
		speed = { long * 4, long * 12 },
		drag = 10,
		life = { 0.24, 0.44 },
		-- (full on the frame the hand opens, not when the jet is already dying)
		sizeSeq = ns(0, thick * 2, 0.12, thick * 2.6, 0.5, thick * 2.2, 1, thick * 0.4),
		alphaSeq = ns(0, 0.05, 0.75, 0.2, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -160, 160 },
		accel = V(0, 5, 0),
		emission = 0.3, -- (more turns pink against the sky)
	})
end

pieces.combustion_threads = function(ctx: Fx.Ctx)
	local hand = Fx.point(ctx, "l")
	local body = heart(ctx)
	local live = ctx.seconds
	-- the cracks of the body light up
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = body()
			return if p and not Fx.cut(ctx) then CFrame.new(p) else nil
		end,
		"fire",
		ctx.color,
		75,
		live - 0.03,
		{
			colorSeq = flame(ctx.color),
			area = V(2.2, 4, 2.2),
			speed = { 2, 5 },
			spread = 10,
			life = { 0.18, 0.32 },
			sizeSeq = ns(0, 0.8, 0.4, 2, 1, 0.4),
			alpha = { 0.1, 1 },
			rot = { -20, 20 },
			emission = 0.55,
		}
	)
	SgKit.after(0.055, function()
		for i = 1, 3 do
			-- each leaves another place of the body and sways into the palm
			local off = V((i - 2) * 1.1, (i - 2) * 1.3, 0)
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if i == 2 then c.HOT else c.HEAT, {
				core = true,
				width = 0.5,
				width1 = 0.14,
				seconds = math.max(0.06, live - 0.055),
				hold = 0.85,
				alpha = 0.1,
				brightness = 1.25,
				path = {
					fn = function(u: number): Vector3?
						local a, b = body(), hand()
						if not a or not b then
							return nil
						end
						local from = a + off
						return from:Lerp(b, u) + (UP * 1.3 + off * 0.8) * math.sin(u * math.pi) * 0.8
					end,
					u0 = 0,
					u1 = 1,
					grow = 0.07,
				},
			})
		end
		Fx.gather(ctx, Fx.follow(ctx, "l"), "fire", ctx.color, 2.6, 70, live - 0.09, {
			colorSeq = flame(ctx.color),
			life = { 0.12, 0.18 },
			size = { 1.3, 0.5 },
			alpha = { 0.3, 0 },
			rot = { 0, 360 },
		})
		Fx.stream(ctx, Fx.follow(ctx, "l"), "glow", c.HEAT, 24, live - 0.07, {
			speed = { 0, 0 },
			life = { 0.08, 0.12 },
			size = { 1.6, 2.2 },
			alpha = { 0.3, 0.9 },
			locked = true,
			emission = 0.7,
		})
	end)
end

pieces.combustion_crush = function(ctx: Fx.Ctx)
	local at = heart(ctx)()
	if not at then
		return
	end
	-- pulled inside in 0.08 s: then it is dark until the hand opens
	Fx.spray(ctx, at, "fire", ctx.color, 26, {
		colorSeq = Fx.cs(c.FIRE_DEEP, ctx.color, c.HOT),
		shape = "sphere",
		surface = true,
		inward = true,
		spread = 0,
		area = Vector3.one * 7,
		speed = { 32, 38 },
		life = { 0.08, 0.1 },
		size = { 2.2, 0.8 },
		alpha = { 0.3, 0 },
		rot = { 0, 360 },
		emission = 0.6,
	})
	local fist = Fx.point(ctx, "l")()
	if fist then
		Fx.pop(ctx, fist, "hitStar", c.HOT, 2.6, 0.12)
		Fx.light(ctx, fist, ctx.color, 9, 1.6, 0.14)
	end
end

pieces.combustion_jets = function(ctx: Fx.Ctx)
	local body = heart(ctx)
	SgKit.after(OPEN, function()
		local at = body()
		if not at then
			return
		end
		Fx.pop(ctx, at, "rays", c.HOT, 11, 0.09)
		Fx.light(ctx, at + UP, ctx.color, 24, 2.4, 0.4)
		-- a crown of stiff jets, up and to all sides, none of them alike
		local side = SgKit.viewRight(Vector3.xAxis)
		local back = UP:Cross(side)
		for i, j in
			{
				{ 8, 1, 8.5 },
				{ 52, -0.7, 7 },
				{ -47, 0.8, 7.5 },
				{ 88, 0.6, 7.5 },
				{ -84, -0.9, 7 },
				{ 126, 1, 5 },
				{ -128, 0.5, 5 },
			}
		do
			if ctx.simple and i > 5 then
				break
			end
			local a = math.rad(j[1] + SgKit.rng:NextNumber(-7, 7))
			local d = side * math.sin(a) + UP * math.cos(a) + back * j[2] * 0.45
			jet(ctx, at, d, j[3], if i == 1 then 1.5 else 1.15, i == 7)
		end
		Fx.spray(ctx, at, "spark", c.HEAT, 34, {
			spread = 180,
			speed = { 22, 46 },
			drag = 1.8,
			life = { 0.45, 0.95 },
			size = { 2, 0.4 },
			accel = V(0, -42, 0),
			parallel = true,
			squash = -0.5,
		})
		SgKit.disc(SgKit.ground(at), "cracks", 5, c.EMBER, {
			seconds = 1.5,
			from = 0.3,
			grow = 0.06,
			fadeIn = 0.02,
			alpha = 0.2,
			hold = 0.4,
			to = c.FIRE_DEEP,
		})
	end)
end

pieces.combustion_vent = function(ctx: Fx.Ctx)
	local body = heart(ctx)
	local function around(): CFrame?
		local p = body()
		return if p then CFrame.new(p + UP * 0.6) else nil
	end
	SgKit.after(OPEN + 0.14, function()
		Fx.stream(ctx, around, "smoke", c.SMOKE, 15, 1, {
			area = V(1.8, 3.4, 1.8),
			speed = { 2, 5 },
			spread = 30,
			accel = V(0, 4, 0),
			life = { 0.6, 1 },
			sizeSeq = ns(0, 0.9, 1, 3),
			alphaSeq = ns(0, 0.45, 0.4, 0.5, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.stream(ctx, around, "fire", ctx.color, 34, 0.8, {
			colorSeq = flame(ctx.color),
			area = V(2, 4, 2),
			speed = { 2, 5 },
			spread = 12,
			life = { 0.25, 0.45 },
			sizeSeq = ns(0, 0.5, 0.35, 1.5, 1, 0.2),
			alpha = { 0.15, 1 },
			rot = { -25, 25 },
			emission = 0.55,
		})
		local p = body()
		if p then
			Fx.embers(ctx, p, c.HEAT, 16, 4, { size = { 0.8, 0.1 }, life = { 0.7, 1.3 } })
		end
	end)
end

pieces.combustion_stacks = function(ctx: Fx.Ctx)
	local body = heart(ctx)
	local n = math.clamp(math.floor(tonumber(ctx.data.n) or 1), 1, 5)
	SgKit.after(OPEN, function()
		local at = body()
		if not at then
			return
		end
		local r = math.clamp(ctx.radius, 3, 10)
		local side = SgKit.viewRight(Vector3.xAxis)
		for i = 1, n do
			-- between the others, longer
			local a = math.rad((i - (n + 1) / 2) * 34 + 24)
			jet(ctx, at, side * math.sin(a) + UP * math.cos(a), 9 + n * 0.7, 1.5)
		end
		Fx.light(ctx, at + UP * 2, c.HOT, 18 + 3 * n, 1.8, 0.25)
		-- what it reaches: a low wave of flame dying at the true edge
		Fx.ring(ctx, SgKit.ground(at) + UP * 0.7, "fire", ctx.color, 18 + 4 * n, r * 3.9, {
			colorSeq = flame(ctx.color),
			drag = 3,
			spread = 3,
			speed = { r * 3.7, r * 4 },
			life = { 0.3, 0.36 },
			sizeSeq = ns(0, 0.9, 0.5, 2.2, 1, 0.7),
			alphaSeq = ns(0, 0.15, 0.6, 0.35, 1, 1),
			rot = { -20, 20 },
			emission = 0.5,
		})
	end)
end

return { pieces = pieces }
