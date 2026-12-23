--!strict
-- War Stomp's pieces (Data/SkillFx/warStomp). The motion: under the sword laid over the neck the right knee climbs to the
-- chest, and at the hit (0.30) the right foot comes down wide and ahead (1.3 right, 0.7 ahead) with the whole weight.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local RAYS = 7
local RUN = 0.13 -- seconds the cracks take to the edge
local DROP = 0.4 -- the stones land together

local function boot(ctx: Fx.Ctx): Vector3
	return SgKit.ground((Fx.body(ctx) * CFrame.new(1.3, 0, -0.7)).Position)
end

-- The ends of the cracks: on the skill's own circle round the Warrior, uneven steps between them.
local function endOf(ctx: Fx.Ctx, i: number): Vector3
	local a = (i + 0.28 * math.sin(i * 2.7)) / RAYS * math.pi * 2
	return SgKit.ground((Fx.body(ctx) * CFrame.new(math.sin(a) * ctx.radius, 0, -math.cos(a) * ctx.radius)).Position)
end

pieces.warStomp_lift = function(ctx: Fx.Ctx)
	-- pebbles creep in under the lifted foot
	Fx.beat(ctx, 0.2, function()
		local g = boot(ctx)
		SgKit.disc(g, "glow", 3, c.EMBER, { seconds = 0.15, from = 1.3, grow = 1, fadeIn = 0.05, alpha = 0.35 })
		Fx.gather(ctx, SgKit.fixedFrame(g + UP * 0.4), "debris", c.ROCK, 4.5, 130, 0.09, {
			life = { 0.1, 0.14 },
			size = { 0.7, 0.5 },
			rot = { 0, 360 },
			emission = 0,
		})
	end)
end

pieces.warStomp_heel = function(ctx: Fx.Ctx)
	local g = boot(ctx)
	Fx.pop(ctx, g + UP * 0.6, "rays", c.HOT, 6, 0.07)
	Fx.light(ctx, g + UP * 2.5, c.HEAT, 22, 2.6, 0.5)
	-- the print of the boot, the last thing that still glows
	local look = Fx.look(ctx)
	SgKit.standDisc(
		g + UP * 0.12 + look * 0.1,
		"petal", -- (broad at the toes, narrow at the heel)
		1.35,
		c.HEAT,
		{
			normal = UP,
			angle = math.deg(math.atan2(-look.X, -look.Z)),
			aspect = 1.5,
			seconds = 1.8,
			hold = 0.5,
			to = c.FIRE_DEEP,
		}
	)
end

pieces.warStomp_star = function(ctx: Fx.Ctx)
	local g, r = boot(ctx), ctx.radius
	SgKit.disc(
		Fx.feetOf(ctx),
		"cracks",
		r * 1.05,
		c.ASH,
		{ seconds = 2, from = 0.4, grow = 0.07, fadeIn = 0.02, alpha = 0.05 }
	)
	SgKit.disc(Fx.feetOf(ctx), "glow", r * 1.35, c.EMBER, {
		seconds = 1.1,
		from = 0.4,
		grow = 0.15,
		fadeIn = 0.02,
		alpha = 0.25,
		hold = 0.3,
		to = c.FIRE_DEEP,
	})
	for i = 1, RAYS do
		if ctx.simple and i % 2 == 0 then
			continue
		end
		local far = endOf(ctx, i)
		local side = (far - g):Cross(UP).Unit * (if i % 2 == 0 then 0.8 else -0.8)
		SgKit.beam(g, far, "trailSoft", c.EMBER, {
			core = true,
			width = 0.75,
			seconds = 1.5,
			emission = 0.75,
			brightness = 1.25,
			white = 0.25,
			path = {
				fn = function(u: number): Vector3?
					return g:Lerp(far, u) + side * math.sin(u * math.pi * 2) + UP * 0.14
				end,
				u0 = 0,
				u1 = 1,
				grow = RUN,
			},
			trail = 1.35,
			to = c.FIRE_DEEP,
			taper = 0.2,
			tip = 0.45,
		})
	end
	-- fire breaks out of every crack as it opens, highest at the foot
	local reach, n = 0, 0
	SgKit.over(RUN, function(u: number): boolean?
		reach = u
		return nil
	end)
	local function crack(): CFrame?
		n += 1
		local u = math.max(0.12, reach) * SgKit.rng:NextNumber(0.75, 1)
		return CFrame.new(g:Lerp(endOf(ctx, n % RAYS + 1), u) + UP * 0.3)
	end
	Fx.stream(ctx, crack, "fire", c.HEAT, 260, RUN + 0.05, {
		colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.28),
		spread = 7,
		speed = { 12, 28 },
		drag = 3.4,
		life = { 0.3, 0.55 },
		sizeSeq = ns(0, 1.2, 0.35, 2.7, 1, 0.5),
		alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
		rot = { -25, 25 },
		emission = 0.5,
	})
	Fx.stream(ctx, crack, "smoke", c.DUST_DARK, 170, RUN + 0.05, {
		spread = 24,
		speed = { 6, 16 },
		drag = 3.5,
		life = { 0.5, 0.9 },
		sizeSeq = ns(0, 1, 0.35, 2.2, 1, 3),
		alphaSeq = ns(0, 0.1, 0.4, 0.4, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
end

pieces.warStomp_jump = function(ctx: Fx.Ctx)
	local g, r = Fx.feetOf(ctx), ctx.radius
	-- everything loose on the field is thrown up at once and comes down at once
	Fx.spray(ctx, CFrame.new(g + UP * 0.2), "debris", c.ROCK, 30, {
		shape = "cylinder",
		area = V(r * 1.9, 0.2, r * 1.9),
		spread = 6,
		speed = { 15, 19 },
		life = { DROP + 0.2, DROP + 0.25 },
		size = { 1.4, 1.2 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = V(0, -56, 0),
		emission = 0,
	})
	Fx.ring(ctx, g + UP * 0.5, "smoke", c.DUST, 28, r * 4.6, {
		drag = 4.4,
		spread = 5,
		life = { 0.45, 0.8 },
		sizeSeq = ns(0, 2, 0.4, 3.8, 1, 4.8),
		alphaSeq = ns(0, 0, 0.4, 0.25, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	Fx.ring(ctx, boot(ctx) + UP * 0.6, "spark", c.SPARK, 24, r * 5, {
		colorSeq = Fx.cs(c.HOT, c.SPARK, c.EMBER, 0.3),
		drag = 4,
		spread = 7,
		life = { 0.26, 0.42 },
		sizeSeq = ns(0, 1.4, 0.3, 3, 1, 0.8),
		squash = -0.45,
		parallel = true,
	})
	SgKit.after(DROP + 0.2, function()
		Fx.dust(ctx, CFrame.new(g + UP * 0.3), c.DUST, 14, 1.6, {
			area = V(r * 1.5, 0.2, r * 1.5),
			spread = 75,
			speed = { 1, 4 },
		})
	end)
end

pieces.warStomp_smoulder = function(ctx: Fx.Ctx)
	local g, r = Fx.feetOf(ctx), ctx.radius
	SgKit.after(0.3, function()
		Fx.embers(ctx, g + UP * 0.5, c.HEAT, 18, r * 0.8, { size = { 0.7, 0.1 } })
	end)
end

return { pieces = pieces }
