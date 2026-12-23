--!strict
-- Fire Bolt's pieces (Data/SkillFx/firebolt). The motion: the tip dips low behind the body until 0.09 and whips up from
-- below to the target at the release (0.16); with 10B a second bolt at 0.31, its tongue leaning the other way.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local CHAR = Color3.fromHex("#1A1410")

local function flame(color: Color3): ColorSequence
	return Fx.cs(color:Lerp(c.FIRE_HOT, 0.45), color, c.FIRE_DEEP, 0.35)
end

pieces.firebolt_strike = function(ctx: Fx.Ctx)
	Fx.stream(ctx, Fx.follow(ctx, "tip"), "fire", ctx.color, 70, ctx.seconds, {
		colorSeq = flame(ctx.color),
		speed = { 0.5, 2 },
		life = { 0.12, 0.2 },
		size = { 1.6, 0.5 },
		alpha = { 0.1, 1 },
		rot = { 0, 360 },
		emission = 0.6,
	})
	Fx.stream(ctx, Fx.follow(ctx, "tip"), "spark", c.HEAT, 50, ctx.seconds, {
		speed = { 4, 10 },
		life = { 0.2, 0.35 },
		size = { 1.2, 0.2 },
		accel = V(0, -24, 0),
		parallel = true,
	})
	Fx.course(ctx, 0.07, function(path)
		SgKit.ribbon(path, 0.06, ctx.color, {
			width = 0.9,
			life = 0.22,
			to = c.FIRE_DEEP,
			white = 0.3,
			emission = 0.7,
			brightness = 1.3,
			beams = 2,
			band = 0.1,
			pre = 0.05,
			simple = ctx.simple,
		})
	end)
end

pieces.firebolt_kindle = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	Fx.pop(ctx, at + UP * 0.5, "flame", c.FIRE_HOT, 4, 0.09, { rot = { -10, 10 } })
	Fx.light(ctx, at, ctx.color, 13, 1.8, 0.16)
	Fx.flames(ctx, at, ctx.color, 8, 2.2, { life = { 0.18, 0.34 }, speed = { 4, 10 }, dir = look + UP, spread = 40 })
	Fx.sparks(ctx, at, c.HEAT, 10, 24, { dir = look + UP * 0.6, spread = 40, size = { 1.2, 0.2 } })
end

local LENGTH = 6 -- studs of the flying tongue

flights.firebolt_flight = SgKit.flight(nil, {
	ride = function(at: SgKit.Follow, seconds: number, color: Color3, _size: number, simple: boolean)
		-- a comet: blunt ahead, drawn out behind; grows out of the tip instead of standing behind it
		local start = at()
		local function body(length: number): () -> (Vector3?, Vector3?)
			return function()
				local f = at()
				if not f or not start then
					return nil, nil
				end
				local flown = (f.Position - start.Position).Magnitude
				return f.Position, (f * CFrame.new(0, 0, math.clamp(flown, 0.3, length))).Position
			end
		end
		local function layer(width: number, length: number, tint: Color3, emission: number, alpha: number)
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", tint, {
				core = true,
				width = width,
				width1 = 0.05,
				seconds = seconds + 0.05,
				hold = 1,
				alpha = alpha,
				brightness = 1.2,
				emission = emission,
				follow = body(length),
			})
		end
		layer(1.4, LENGTH, c.FIRE_DEEP, 0.3, 0.2)
		layer(0.9, LENGTH * 0.75, color, 0.6, 0)
		-- the head and its ragged flames, torn off backwards
		SgKit.stream(at, "fire", color, 70, seconds, {
			colorSeq = flame(color),
			area = Vector3.one * 0.5,
			speed = { 0, 0.6 },
			life = { 0.12, 0.18 },
			size = { 2.3, 1.4 },
			alpha = { 0, 0.7 },
			rot = { 0, 360 },
			locked = true,
			emission = 0.65,
			simple = simple,
		})
		SgKit.stream(at, "fire", color, 110, seconds, {
			colorSeq = flame(color),
			area = Vector3.one * 0.6,
			speed = { 1, 4 },
			life = { 0.2, 0.36 },
			sizeSeq = ns(0, 1.9, 0.4, 1.5, 1, 0.2),
			alphaSeq = ns(0, 0.15, 0.6, 0.4, 1, 1),
			rot = { 0, 360 },
			emission = 0.5,
			simple = simple,
		})
		if not simple then
			SgKit.stream(at, "spark", c.HEAT, 60, seconds, {
				speed = { 5, 12 },
				life = { 0.3, 0.55 },
				size = { 1.2, 0.2 },
				accel = V(0, -26, 0),
				parallel = true,
			})
		end
	end,
})

-- Which way the tongue leans: on with the shot, up, and to the side the weapon was whipped (the second bolt of 10B: the
-- other side); and its roll on the screen.
local function lean(ctx: Fx.Ctx): (Vector3, number)
	local look = Fx.look(ctx)
	local right = look:Cross(UP)
	local side = if (tonumber(ctx.data.n) or 1) % 2 == 0 then 1 else -1
	local dir = (UP + look * 0.45 + right * 0.6 * side).Unit
	return dir, math.deg(math.atan2(dir:Dot(SgKit.viewRight(right)), dir.Y))
end

pieces.firebolt_catch = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local dir, roll = lean(ctx)
	Fx.pop(ctx, at + dir * 0.9, "flame", c.FIRE_HOT, 5, 0.09, { rot = { roll, roll }, zOffset = 1.5 })
	Fx.light(ctx, at + UP, ctx.color, 17, 2.2, 0.4)
end

pieces.firebolt_tongue = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local dir, roll = lean(ctx)
	Fx.spray(ctx, at + dir * 1.2, "fire", ctx.color, 2, {
		colorSeq = flame(ctx.color),
		dir = dir,
		spread = 0,
		speed = { 7, 11 },
		drag = 6,
		life = { 0.26, 0.34 },
		sizeSeq = ns(0, 5, 0.25, 7.2, 1, 4),
		alphaSeq = ns(0, 0, 0.5, 0.2, 1, 1),
		rot = { roll - 5, roll + 5 },
		emission = 0.5,
		zOffset = 1,
		exact = true,
	})
	-- the torn edge: long licks running off its flanks, outlasting it
	Fx.flames(ctx, at, ctx.color, 15, 2.9, {
		area = V(1.4, 1.4, 1.4),
		dir = dir,
		spread = 48,
		speed = { 9, 24 },
		drag = 3.5,
		life = { 0.3, 0.6 },
		rot = { roll - 35, roll + 35 },
	})
	-- a skirt of flame thrown over the ground
	Fx.ring(ctx, SgKit.ground(at) + UP * 0.7, "fire", ctx.color, 14, 15, {
		colorSeq = flame(ctx.color),
		drag = 5,
		spread = 8,
		life = { 0.25, 0.45 },
		sizeSeq = ns(0, 0.8, 0.4, 1.9, 1, 0.3),
		alphaSeq = ns(0, 0.15, 0.6, 0.4, 1, 1),
		rot = { -20, 20 },
		emission = 0.5,
	})
	Fx.sparks(ctx, at, c.HEAT, 20, 38, {
		dir = Fx.look(ctx) + UP * 0.8,
		spread = 60,
		size = { 1.6, 0.25 },
		life = { 0.4, 0.8 },
	})
end

pieces.firebolt_ember = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.disc(g, "glow", 6, CHAR, { seconds = 1.7, from = 0.5, grow = 0.08, fadeIn = 0.03, alpha = 0.05 })
	SgKit.disc(g, "cracks", 3.2, c.EMBER, {
		lift = 0.16,
		seconds = 1.5,
		from = 0.4,
		grow = 0.08,
		fadeIn = 0.03,
		alpha = 0.1,
		hold = 0.4,
		to = c.FIRE_DEEP,
	})
	SgKit.after(0.16, function()
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.6), "fire", ctx.color, 24, 0.8, {
			colorSeq = flame(ctx.color),
			area = V(2.6, 0.2, 2.6),
			speed = { 2, 5 },
			spread = 8,
			life = { 0.3, 0.5 },
			sizeSeq = ns(0, 0.7, 0.3, 1.7, 1, 0.2),
			alphaSeq = ns(0, 0.2, 0.6, 0.4, 1, 1),
			emission = 0.55,
		})
		Fx.smoke(ctx, CFrame.new(at + UP * 1.5), c.SMOKE, 9, 2.1, {
			area = V(1.6, 1, 1.6),
			speed = { 2, 5 },
			alphaSeq = ns(0, 1, 0.15, 0.4, 0.5, 0.55, 1, 1),
			life = { 0.7, 1.1 },
		})
	end)
end

return { pieces = pieces, flights = flights }
