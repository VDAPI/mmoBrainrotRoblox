--!strict
-- Fireball's pieces (Data/SkillFx/fireball). The motion: a ball kindles over the left palm at 0.10, drags the hand behind
-- the left hip until 0.28 and is heaved up and out from below at the release (0.38).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

-- The look of the ball: tongues round a burning heart under a dark crust (`share` of its full size).
local function flame(color: Color3): ColorSequence
	return Fx.cs(color:Lerp(c.FIRE_HOT, 0.4), color, c.FIRE_DEEP, 0.3)
end

pieces.fireball_forge = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	local live = ctx.seconds
	-- three sizes: a spark, a coal, a heavy ball
	for i, step in { { 0.08, 0.1, 0.7 }, { 0.18, 0.1, 1.3 }, { 0.28, 0.1, 2 } } do
		SgKit.after(step[1], function()
			Fx.stream(ctx, hand, "fire", ctx.color, 60, live - step[1] - (if i < 3 then live - 0.28 else 0) + 0.02, {
				colorSeq = flame(ctx.color),
				speed = { 0, 0.6 },
				spread = 180,
				area = Vector3.one * step[3] * 0.35,
				life = { 0.12, 0.2 },
				size = { step[3], step[3] * 0.4 },
				alpha = { 0.15, 0.9 },
				rot = { 0, 360 },
				locked = true,
				emission = 0.6,
			})
		end)
	end
	SgKit.after(0.14, function()
		-- it drips
		Fx.stream(ctx, hand, "spark", c.HEAT, 26, live - 0.14, {
			dir = -UP,
			spread = 14,
			speed = { 1, 3 },
			life = { 0.35, 0.5 },
			size = { 0.42, 0.1 },
			accel = V(0, -26, 0),
			parallel = true,
		})
	end)
	SgKit.after(0.26, function()
		-- the crust darkens before the heave
		Fx.stream(ctx, hand, "smoke", c.SMOKE, 40, live - 0.28, {
			speed = { 0, 0.5 },
			life = { 0.14, 0.22 },
			size = { 1.1, 1.7 },
			alpha = { 0.35, 1 },
			locked = true,
			emission = 0,
			zOffset = 0.5,
		})
	end)
end

pieces.fireball_heave = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at, "rays", c.HOT, 4.2, 0.08)
	Fx.light(ctx, at, ctx.color, 14, 2, 0.2)
	-- a jet of embers up along the hand's course, from the hip
	Fx.sparks(ctx, at - UP * 1.2, c.HEAT, 22, 26, {
		dir = Fx.look(ctx) + UP * 1.2,
		spread = 16,
		life = { 0.25, 0.5 },
		size = { 0.4, 0 },
	})
end

flights.fireball_flight = SgKit.flight(function(a: Vector3, b: Vector3)
	-- heavy: a low lob
	return SgKit.arc(a, b, math.min(2.2, (b - a).Magnitude * 0.09))
end, {
	ride = function(at: SgKit.Follow, seconds: number, color: Color3, _size: number, simple: boolean)
		-- the flames and the burning heart travel with the ball, the tail stays behind, the drops fall
		SgKit.stream(at, "fire", color, 70, seconds, {
			colorSeq = flame(color),
			area = Vector3.one * 0.9,
			speed = { 0, 0.8 },
			life = { 0.14, 0.22 },
			size = { 2.5, 1.3 },
			alpha = { 0.1, 0.8 },
			rot = { 0, 360 },
			locked = true,
			emission = 0.6,
			simple = simple,
		})
		SgKit.stream(at, "fire", color, 90, seconds, {
			colorSeq = flame(color),
			area = Vector3.one * 0.7,
			speed = { 0.5, 2 },
			life = { 0.2, 0.3 },
			sizeSeq = ns(0, 2, 0.4, 1.5, 1, 0.2),
			alphaSeq = ns(0, 0.25, 0.6, 0.5, 1, 1),
			rot = { 0, 360 },
			emission = 0.5,
			simple = simple,
		})
		if simple then
			return
		end
		SgKit.stream(at, "glow", c.FIRE_HOT:Lerp(color, 0.35), 16, seconds, {
			speed = { 0, 0 },
			life = { 0.16, 0.2 },
			size = { 3, 3.4 },
			alpha = { 0.25, 0.7 },
			locked = true,
			emission = 0.8,
		})
		SgKit.stream(at, "spark", c.HEAT, 36, seconds, {
			dir = -UP,
			spread = 20,
			speed = { 1, 4 },
			life = { 0.35, 0.55 },
			size = { 0.42, 0.1 },
			accel = V(0, -30, 0),
			parallel = true,
		})
	end,
})

-- The mushroom's sizes from the blast's true radius.
local function sizes(ctx: Fx.Ctx): (Vector3, number)
	local at = SgKit.ground(ctx.at or Vector3.zero)
	return at, math.clamp(ctx.radius, 4, 14)
end

pieces.fireball_flash = function(ctx: Fx.Ctx)
	local g, r = sizes(ctx)
	Fx.pop(ctx, g + UP * 1.2, "rays", c.HOT, r * 1.5, 0.1)
	Fx.pop(ctx, g + UP * 0.9, "glow", ctx.color, r * 1.5, 0.16, { emission = 0.8 })
	Fx.light(ctx, g + UP * 3, ctx.color, r * 2.2, 2.2, 0.45)
end

pieces.fireball_mushroom = function(ctx: Fx.Ctx)
	local g, r = sizes(ctx)
	local cap = g + UP * r * 0.62
	SgKit.after(0.04, function()
		-- the stem punches up
		Fx.flames(ctx, CFrame.new(g + UP * 0.6), ctx.color, 24, r * 0.42, {
			area = V(r * 0.16, 0.5, r * 0.16),
			spread = 7,
			speed = { r * 2.2, r * 3.4 },
			drag = 4.5,
			life = { 0.4, 0.6 },
		})
	end)
	SgKit.after(0.12, function()
		-- the cap opens: flame rolling outwards under, smoke over it
		Fx.ring(ctx, cap, "fire", ctx.color, 28, r * 2.4, {
			colorSeq = flame(ctx.color),
			drag = 5.5,
			spread = 14,
			life = { 0.4, 0.62 },
			sizeSeq = ns(0, r * 0.24, 0.35, r * 0.46, 1, r * 0.16),
			alphaSeq = ns(0, 0.1, 0.55, 0.35, 1, 1),
			accel = V(0, 5, 0),
			rot = { 0, 360 },
			rotSpeed = { -90, 90 },
			emission = 0.55,
		})
		Fx.flames(ctx, CFrame.new(cap + UP * r * 0.08), ctx.color, 14, r * 0.5, {
			area = V(r * 0.5, r * 0.1, r * 0.5),
			speed = { 1, 4 },
			rot = { 0, 360 },
			life = { 0.4, 0.6 },
		})
		Fx.smoke(ctx, CFrame.new(cap + UP * r * 0.2), c.SMOKE, 14, r * 0.34, {
			area = V(r * 0.75, r * 0.1, r * 0.75),
			speed = { 1, 3 },
			alphaSeq = ns(0, 1, 0.12, 0.3, 0.5, 0.5, 1, 1),
			life = { 0.8, 1.3 },
			zOffset = 0.5,
		})
	end)
end

pieces.fireball_wave = function(ctx: Fx.Ctx)
	local g, r = sizes(ctx)
	local life = 0.34
	-- (drag 3: a particle covers about speed x 0.3 in this time) it dies at the true edge
	Fx.ring(ctx, g + UP * 0.7, "fire", ctx.color, 34, r * 3.9, {
		colorSeq = flame(ctx.color),
		drag = 3,
		spread = 3,
		speed = { r * 3.7, r * 4 },
		life = { life * 0.9, life },
		sizeSeq = ns(0, 0.8, 0.5, 1.9, 1, 0.7),
		alphaSeq = ns(0, 0.2, 0.6, 0.4, 1, 1),
		rot = { -20, 20 },
		emission = 0.5,
	})
	SgKit.disc(g, "cracks", r * 0.62, c.EMBER, {
		seconds = 1.7,
		from = 0.3,
		grow = 0.08,
		fadeIn = 0.02,
		alpha = 0.35,
	})
end

pieces.fireball_ashes = function(ctx: Fx.Ctx)
	local g, r = sizes(ctx)
	SgKit.after(0.4, function()
		Fx.smoke(ctx, CFrame.new(g + UP * r * 0.8), c.SMOKE, 9, r * 0.36, {
			area = V(r * 0.7, r * 0.12, r * 0.7),
			alphaSeq = ns(0, 1, 0.2, 0.5, 1, 1),
			life = { 1, 1.5 },
			speed = { 0.5, 2 },
		})
		Fx.embers(ctx, g + UP * 0.5, c.HEAT, 18, r * 1.1, { life = { 0.7, 1.3 } })
	end)
	-- five small hearths: one emitter jumping between them
	local places = {}
	for i = 1, 5 do
		local a = i / 5 * math.pi * 2 + SgKit.rng:NextNumber(-0.4, 0.4)
		local d = r * SgKit.rng:NextNumber(0.3, 0.7)
		places[i] = SgKit.ground(g + V(math.cos(a) * d, 0, math.sin(a) * d)) + UP * 0.45
	end
	local i = 0
	SgKit.after(0.2, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				i += 1
				return CFrame.new(places[i % 5 + 1])
			end,
			"fire",
			ctx.color,
			40,
			1.1,
			{
				colorSeq = flame(ctx.color),
				area = V(0.7, 0.1, 0.7),
				speed = { 1, 2.5 },
				spread = 8,
				life = { 0.25, 0.4 },
				sizeSeq = ns(0, 0.5, 0.3, 1.1, 1, 0.2),
				alpha = { 0.2, 1 },
				emission = 0.55,
			}
		)
	end)
end

return { pieces = pieces, flights = flights }
