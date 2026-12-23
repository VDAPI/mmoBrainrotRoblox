--!strict
-- Ice Shard's pieces (Data/SkillFx/iceShard). The motion: the weapon snaps upright at 0.08, drops level at 0.16, dead still
-- until 0.20, thrust straight at the target at the release (0.26) and stopped there. Ice moves in clicks and stands still.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local STILL = 0.8 -- seconds the crystals stand in the target
local LIGHT = Color3.fromHex("#C4ECFF")
local SHADE = Color3.fromHex("#2F78C4")

pieces.iceShard_facets = function(ctx: Fx.Ctx)
	local look = Fx.look(ctx)
	local tip = Fx.point(ctx, "tip")
	local out = ctx.seconds - 0.01
	Fx.gather(ctx, Fx.follow(ctx, "tip"), "snowflake", c.ICE_WHITE, 3.6, 46, math.max(0.08, out - 0.08), {
		life = { 0.16, 0.24 },
		size = { 1, 0.5 },
		rot = { 0, 360 },
		emission = 0.5,
	})
	-- the bayonet clicks on in two steps, longer than the arm
	local function click(at: number, long: number, wide: number)
		SgKit.after(at, function()
			SgKit.spike(
				function(): Vector3?
					local p = tip()
					return if p then p - look * 0.8 else nil
				end,
				look + UP * 0.25,
				long,
				wide,
				LIGHT,
				{
					grow = 0.03,
					seconds = (if at < 0.12 then 0.14 else out) - at,
					shoulder = 0.3,
					hold = 1,
					emission = 0.45,
				}
			)
			local p = tip()
			if p then
				Fx.pop(ctx, p + look, "hitStar", c.ICE_WHITE, long * 0.9, 0.07)
			end
		end)
	end
	click(0.08, 2.6, 0.9)
	click(0.14, 4.4, 1.4)
end

pieces.iceShard_thrust = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	Fx.pop(ctx, at + look * 1.2, "rays", LIGHT, 5, 0.08)
	Fx.light(ctx, at, c.ICE, 13, 1.7, 0.15)
	Fx.spray(ctx, at + look * 1.2, "debris", LIGHT, 11, {
		dir = look + UP * 0.2,
		spread = 45,
		speed = { 14, 28 },
		drag = 4,
		life = { 0.3, 0.5 },
		size = { 1.2, 0.5 },
		accel = V(0, -24, 0),
		rot = { 0, 360 },
		alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
		emission = 0.3,
	})
end

flights.iceShard_flight = SgKit.flight(nil, {
	ride = function(at: SgKit.Follow, seconds: number, _color: Color3, _size: number, simple: boolean)
		local start = at()
		-- it slides out of the hands, never behind them: a light and a shaded facet, and its cold wake
		local function layer(
			u0: number,
			u1: number,
			w0: number,
			w1: number,
			tint: Color3,
			emission: number,
			alpha: number
		)
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", tint, {
				core = true,
				width = w0,
				width1 = w1,
				seconds = seconds + 0.05,
				hold = 1,
				alpha = alpha,
				brightness = 1.1,
				emission = emission,
				follow = function(): (Vector3?, Vector3?)
					local f = at()
					if not f or not start then
						return nil, nil
					end
					local l = math.clamp((f.Position - start.Position).Magnitude, 0.4, 5)
					return (f * CFrame.new(0, 0, u0 * l)).Position, (f * CFrame.new(0, 0, u1 * l)).Position
				end,
			})
		end
		layer(0, 0.35, 0.04, 1.4, LIGHT, 0.45, 0)
		layer(0.35, 1, 1.4, 0.1, SHADE, 0.3, 0)
		if not simple then
			layer(0.5, 2, 1.1, 0.05, c.MIST, 0.3, 0.5)
		end
		SgKit.stream(at, "smoke", c.MIST, 80, seconds, {
			speed = { 0.5, 2 },
			life = { 0.3, 0.5 },
			size = { 1, 2.2 },
			alpha = { 0.4, 1 },
			rot = { 0, 360 },
			emission = 0.2,
			simple = simple,
		})
		SgKit.stream(at, "snowflake", c.ICE_WHITE, 45, seconds, {
			speed = { 2, 6 },
			life = { 0.4, 0.6 },
			size = { 0.9, 0.5 },
			accel = V(0, -12, 0),
			rot = { 0, 360 },
			simple = simple,
		})
	end,
})

pieces.iceShard_glint = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at - Fx.look(ctx) * 0.8, "rays", c.ICE_WHITE, 7.5, 0.09)
	Fx.light(ctx, at, ctx.color, 16, 2, 0.35)
end

pieces.iceShard_stuck = function(ctx: Fx.Ctx)
	local centre = SgKit.centreOf(ctx.target)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local right = look:Cross(UP).Unit
	local function wound(): Vector3?
		return if ctx.target then centre() else at
	end
	-- uneven crystals shoot out through the body and stand dead still; each has a light and a shaded face
	-- { lean from straight up in degrees (+ right), along the blow, length, width }
	for i, s in { { -50, 0.3, 4.6, 1.5 }, { -12, 0.5, 5.8, 1.9 }, { 32, -0.1, 4.1, 1.5 }, { 74, 0.3, 5, 1.4 } } do
		if ctx.simple and i % 2 == 1 then
			continue
		end
		local a = math.rad(s[1])
		local out = (UP * math.cos(a) + right * math.sin(a) + look * s[2]).Unit
		local across = (right * math.cos(a) - UP * math.sin(a)).Unit
		for _, face in { -1, 1 } do
			SgKit.spike(
				function(): Vector3?
					local p = wound()
					return if p then p - UP * 1.2 + across * face * s[4] * 0.2 else nil
				end,
				out - across * face * s[4] * 0.2 / s[3],
				s[3] + 1.2,
				s[4] * 0.62,
				if face < 0 then LIGHT else SHADE,
				{
					grow = 0.08,
					seconds = STILL,
					hold = 0.97,
					emission = if face < 0 then 0.4 else 0.2,
				}
			)
		end
	end
	-- smaller ones round its feet
	Fx.spray(ctx, SgKit.ground(at) + UP * 0.9, "iceShard", LIGHT, 9, {
		area = V(4, 0.2, 4),
		dir = UP,
		spread = 32,
		speed = { 0.4, 0.5 },
		life = { STILL - 0.06, STILL },
		sizeSeq = ns(0, 0.4, 0.09, 2.9, 1, 2.9),
		alphaSeq = ns(0, 0, 0.95, 0.05, 1, 1),
		parallel = true,
		emission = 0.2,
	})
end

pieces.iceShard_break = function(ctx: Fx.Ctx)
	local centre = SgKit.centreOf(ctx.target)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.disc(g, "glow", 4.6, c.MIST, { seconds = 1.8, from = 0.3, grow = 0.08, fadeIn = 0.03, alpha = 0.3 })
	SgKit.disc(
		g,
		"snowflake",
		3.2,
		c.ICE,
		{ lift = 0.16, seconds = 1.7, from = 0.3, grow = 0.08, fadeIn = 0.03, alpha = 0.1 }
	)
	Fx.ring(ctx, g + UP * 0.5, "smoke", c.MIST, 16, 16, {
		drag = 4,
		spread = 5,
		life = { 0.4, 0.7 },
		size = { 1.2, 2.6 },
		alphaSeq = ns(0, 0.4, 0.5, 0.6, 1, 1),
		rot = { 0, 360 },
		emission = 0.2,
	})
	SgKit.after(STILL - 0.02, function()
		local p = (if ctx.target then centre() else at) or at
		Fx.pop(ctx, p, "hitStar", c.ICE_WHITE, 5.5, 0.07)
		Fx.spray(ctx, p + UP * 0.8, "iceShard", LIGHT, 18, {
			area = V(2.6, 3, 2.6),
			spread = 180,
			speed = { 14, 30 },
			drag = 2,
			life = { 0.5, 0.85 },
			emission = 0.3,
			sizeSeq = ns(0, 2.3, 0.6, 1.7, 1, 0.8),
			alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -360, 360 },
			accel = V(0, -36, 0),
		})
		Fx.smoke(ctx, p, c.MIST, 8, 2.6, { life = { 0.6, 1 }, speed = { 3, 7 }, accel = V(0, -2, 0), emission = 0.2 })
	end)
end

return { pieces = pieces, flights = flights }
