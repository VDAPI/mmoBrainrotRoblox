--!strict
-- Immolate's pieces (Data/SkillFx/immolate). The motion: low, both hands on the weapon at the ground (0.09); the legs and the
-- back tear it up at the hit (0.16), higher still (0.21); it tips (0.29) and is slammed down (0.37-0.44).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local DROP = 0.2 -- seconds after the hit the pillar starts to fall
local LAND = 0.27 -- and hits the ground (the weapon comes down)

local function flame(color: Color3): ColorSequence
	return Fx.cs(color:Lerp(c.FIRE_HOT, 0.45), color, c.FIRE_DEEP, 0.35)
end

local function under(ctx: Fx.Ctx): Vector3
	return SgKit.ground(ctx.at or ctx.aim or Vector3.zero)
end

-- The pillar's height: a finisher's is taller.
local function height(ctx: Fx.Ctx): number
	return if ctx.data.fin then 16.5 else 12.5
end

pieces.immolate_slit = function(ctx: Fx.Ctx)
	local aim = ctx.aim
	if not aim then
		return
	end
	local g = SgKit.ground(aim)
	local live = ctx.seconds
	SgKit.after(math.max(0, live - 0.11), function()
		if Fx.cut(ctx) then
			return
		end
		local side = SgKit.viewRight(Vector3.xAxis)
		SgKit.furrow(g - side * 2.3, g + side * 2.3, c.HOT, {
			pieces = 3,
			width = 0.6,
			jag = 0.6,
			run = 0.06,
			seconds = 0.4,
			embers = 0,
			simple = ctx.simple,
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.3), "fire", ctx.color, 90, 0.1, {
			colorSeq = flame(ctx.color),
			area = V(3.6, 0.1, 1.2),
			speed = { 4, 9 },
			spread = 10,
			life = { 0.1, 0.18 },
			size = { 1.6, 0.4 },
			alpha = { 0.1, 1 },
			rot = { -20, 20 },
			emission = 0.6,
		})
	end)
	-- the weapon at the ground takes hold of the same fire
	Fx.stream(ctx, Fx.follow(ctx, "tip"), "fire", ctx.color, 75, live, {
		colorSeq = flame(ctx.color),
		area = Vector3.one * 0.5,
		speed = { 0, 2 },
		life = { 0.12, 0.2 },
		size = { 1.8, 0.6 },
		alpha = { 0.1, 0.9 },
		rot = { 0, 360 },
		emission = 0.6,
	})
	Fx.gather(ctx, SgKit.fixedFrame(g + UP * 0.6), "spark", c.HEAT, 4.5, 80, math.max(0.05, live - 0.04), {
		life = { 0.12, 0.16 },
		size = { 1.8, 0.6 },
		parallel = true,
	})
end

pieces.immolate_tear = function(ctx: Fx.Ctx)
	local g = under(ctx)
	Fx.pop(ctx, g + UP * 0.8, "rays", c.HOT, 7, 0.07)
	Fx.light(ctx, g + UP * 5, ctx.color, 26, 2.4, 0.5)
	Fx.spray(ctx, g + UP * 0.4, "debris", c.ROCK, 16, {
		area = V(2.4, 0.2, 2.4),
		spread = 32,
		speed = { 18, 34 },
		accel = V(0, -70, 0),
		life = { 0.5, 0.85 },
		size = { 1.3, 0.8 },
		rot = { 0, 360 },
		rotSpeed = { -320, 320 },
		emission = 0,
	})
end

pieces.immolate_pillar = function(ctx: Fx.Ctx)
	local g = under(ctx)
	local h = height(ctx)
	-- the hard heart of it: the middle thorn and the ragged crown; it drops back in 0.07 s
	local down = 0
	SgKit.over(LAND, function(_u: number, t: number): boolean?
		down = math.clamp((t - DROP) / (LAND - DROP), 0, 1)
		return nil
	end)
	local side = SgKit.viewRight(Vector3.xAxis)
	local function root(): Vector3?
		return g - UP * down * down * h * 0.95
	end
	for i, t in { { 0, 0, 1, 3.4 }, { 0.8, 0.13, 0.76, 2.4 }, { -0.85, -0.17, 0.64, 2.3 }, { 0.1, -0.03, 0.88, 1 } } do
		if ctx.simple and i > 2 then
			break
		end
		SgKit.spike(
			function(): Vector3?
				local p = root()
				return if p then p + side * t[1] else nil
			end,
			UP + side * t[2],
			h * t[3],
			t[4],
			if i == 4 then c.HOT else ctx.color:Lerp(c.HEAT, 0.4),
			{
				seconds = LAND,
				grow = 0.06,
				hold = 0.98,
				alpha = if i == 4 then 0.1 else 0.25,
				emission = if i == 4 then 0.8 else 0.5,
				brightness = 1.15,
			}
		)
	end
	Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.5), "fire", ctx.color, 170, DROP, {
		colorSeq = flame(ctx.color),
		area = V(2.8, 0.4, 2.8),
		spread = 5,
		speed = { h * 2.6, h * 4.6 },
		drag = 2.4,
		life = { 0.2, 0.28 },
		sizeSeq = ns(0, 2.8, 0.4, 4.6, 1, 2),
		alphaSeq = ns(0, 0.05, 0.7, 0.2, 1, 1),
		rot = { -14, 14 },
		rotSpeed = { -40, 40 },
		emission = 0.55,
	})
	Fx.spray(ctx, g + UP, "spark", c.HEAT, 26, {
		area = V(1.6, 1, 1.6),
		spread = 9,
		speed = { h * 2.4, h * 5 },
		drag = 1.6,
		life = { 0.5, 1 },
		size = { 2.2, 0.5 },
		accel = V(0, -34, 0),
		parallel = true,
		squash = -0.5,
	})
	-- sooty smoke torn up along it
	Fx.spray(ctx, g + UP * 2, "smoke", c.SMOKE, 12, {
		area = V(3.4, 2, 3.4),
		spread = 7,
		speed = { h * 1.6, h * 3.2 },
		drag = 2.6,
		life = { 0.5, 0.9 },
		sizeSeq = ns(0, 1.4, 1, 4),
		alphaSeq = ns(0, 0.5, 0.4, 0.45, 1, 1),
		rot = { 0, 360 },
		emission = 0,
		zOffset = -1,
	})
	-- the weapon carries it up and down
	Fx.stream(ctx, Fx.follow(ctx, "tip"), "fire", ctx.color, 95, LAND + 0.03, {
		colorSeq = flame(ctx.color),
		area = Vector3.one * 0.6,
		speed = { 0, 2 },
		life = { 0.14, 0.24 },
		size = { 2.2, 0.7 },
		alpha = { 0.1, 0.9 },
		rot = { 0, 360 },
		emission = 0.55,
	})
end

pieces.immolate_slam = function(ctx: Fx.Ctx)
	local g = under(ctx)
	local h = height(ctx)
	SgKit.after(DROP, function()
		-- the whole pillar comes down
		Fx.spray(ctx, g + UP * h * 0.62, "fire", ctx.color, 26, {
			colorSeq = flame(ctx.color),
			area = V(2.4, 2.4, h * 0.7), -- (the frame looks down: its Z stands)
			dir = -UP,
			spread = 2,
			speed = { h * 7, h * 9 },
			life = { 0.06, 0.09 },
			size = { 3.4, 2.6 },
			alpha = { 0.1, 0.3 },
			rot = { 150, 210 },
			emission = 0.55,
		})
	end)
	SgKit.after(LAND, function()
		Fx.pop(ctx, g + UP * 0.9, "glow", c.HEAT, 9, 0.12, { emission = 0.7 })
		Fx.light(ctx, g + UP * 2, c.HEAT, 22, 2, 0.35)
		-- it spills: tongues running out over the ground, leaning outwards
		Fx.ring(ctx, g + UP * 0.8, "fire", ctx.color, 32, 26, {
			colorSeq = flame(ctx.color),
			drag = 5,
			spread = 10,
			speed = { 17, 30 },
			life = { 0.35, 0.62 },
			sizeSeq = ns(0, 1.6, 0.35, 3.4, 1, 0.8),
			alphaSeq = ns(0, 0.05, 0.55, 0.3, 1, 1),
			accel = V(0, 7, 0),
			rot = { -25, 25 },
			emission = 0.55,
		})
		Fx.ring(ctx, g + UP * 0.5, "smoke", c.DUST_DARK, 16, 22, {
			drag = 4,
			spread = 6,
			life = { 0.5, 0.8 },
			sizeSeq = ns(0, 1.4, 0.4, 3, 1, 4),
			alphaSeq = ns(0, 0.2, 0.4, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		SgKit.disc(g, "cracks", 5.5, c.HOT, {
			seconds = 1.6,
			from = 0.3,
			grow = 0.05,
			fadeIn = 0.02,
			alpha = 0.1,
			hold = 0.35,
			to = c.FIRE_DEEP,
		})
	end)
end

pieces.immolate_chimney = function(ctx: Fx.Ctx)
	local g = under(ctx)
	SgKit.after(LAND + 0.12, function()
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.3), "fire", ctx.color, 48, 0.8, {
			colorSeq = flame(ctx.color),
			area = V(1.2, 0.1, 1.2),
			spread = 5,
			speed = { 5, 10 },
			drag = 1.5,
			life = { 0.3, 0.5 },
			sizeSeq = ns(0, 1.6, 0.3, 1.9, 1, 0.3),
			alpha = { 0.1, 1 },
			rot = { -20, 20 },
			emission = 0.55,
		})
		Fx.embers(ctx, g + UP, c.HEAT, 20, 6, { size = { 0.9, 0.1 }, speed = { 4, 9 }, life = { 0.8, 1.4 } })
		Fx.smoke(ctx, g + UP * 3, c.SMOKE, 8, 2.2, { area = V(1.5, 3, 1.5), speed = { 2, 5 }, life = { 0.8, 1.3 } })
	end)
end

return { pieces = pieces }
