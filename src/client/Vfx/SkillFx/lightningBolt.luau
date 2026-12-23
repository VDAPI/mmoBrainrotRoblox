--!strict
-- Lightning Bolt's pieces (Data/SkillFx/lightningBolt). The motion: hoisted high right at 0.09, one slanting stroke down
-- across the front stopped dead at the release (0.16); with 10B again at 0.31. Lightning never flows: it is there, dark,
-- there again brighter.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local rng = SgKit.rng

-- A lightning line a -> b with hard kinks, two to a beam: a beam of three straight segments bent like an S is a zigzag
-- (`throw`: studs each kink stands off the line). `kinks` are the joints between the beams, so two layers can share them.
local function joints(a: Vector3, b: Vector3, beams: number, throw: number): { Vector3 }
	local list = { a }
	for i = 1, beams - 1 do
		local p = a:Lerp(b, (i + rng:NextNumber(-0.15, 0.15)) / beams)
		table.insert(list, p + UP * throw * rng:NextNumber(0.4, 1) * (if i % 2 == 0 then -1 else 1))
	end
	table.insert(list, b)
	return list
end

local function lightning(
	points: { Vector3 },
	throw: number,
	width: number,
	seconds: number,
	color: Color3,
	o: { point: boolean?, emission: number?, hold: number?, under: number? }?
)
	local n = #points - 1
	local down = UP * -((o and o.under) or 0) -- (two layers in one plane would fight)
	for i = 1, n do
		local bend = throw / 0.222 * (if i % 2 == 0 then -0.8 else 1)
		SgKit.beam(points[i] + down, points[i + 1] + down, "trailSoft", color, {
			core = true,
			segments = 3,
			curve0 = bend,
			curve1 = bend,
			width = width,
			width1 = if o and o.point and i == n then 0.06 else width,
			seconds = seconds,
			hold = (o and o.hold) or 0.6,
			brightness = 1.2,
			emission = (o and o.emission) or 0.6,
		})
	end
end

local HOP = 0.055 -- seconds between two leaps of the bolt
local EDGE = Color3.fromHex("#6A3FE8") -- the cold violet rim
local HEART = Color3.fromHex("#F4F0FF")

-- Both layers of one stroke on the same joints: the violet rim, the white heart.
local function stroke(
	a: Vector3,
	b: Vector3,
	beams: number,
	throw: number,
	width: number,
	seconds: number,
	simple: boolean
)
	local points = joints(a, b, beams, throw)
	if not simple then
		lightning(points, throw, width, seconds, EDGE, { emission = 0.25, point = true, under = 0.25 })
	end
	lightning(points, throw, width * 0.45, seconds, HEART, { emission = 0.9, point = true })
end

pieces.lightningBolt_scrape = function(ctx: Fx.Ctx)
	Fx.gather(ctx, Fx.follow(ctx, "tip"), "spark", c.STORM_VIOLET, 3.4, 60, math.max(0.06, ctx.seconds - 0.04), {
		life = { 0.1, 0.16 },
		size = { 1.9, 0.6 },
		parallel = true,
		squash = -0.3,
	})
	Fx.course(ctx, 0.07, function(path)
		SgKit.ribbon(path, 0.05, c.STORM_VIOLET, {
			width = 1,
			life = 0.14,
			to = EDGE,
			white = 0.4,
			emission = 0.7,
			brightness = 1.3,
			beams = 2,
			band = 0.05,
			pre = 0.04,
			simple = ctx.simple,
		})
	end)
end

pieces.lightningBolt_spark = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at, "rays", c.STORM_WHITE, 6, 0.08)
	Fx.light(ctx, at, c.STORM_DEEP, 14, 2, 0.14)
	Fx.sparks(ctx, at, c.STORM_VIOLET, 14, 30, { size = { 1.4, 0.2 }, life = { 0.2, 0.4 } })
end

flights.lightningBolt_flight = SgKit.flight(nil, {
	ride = function(at: SgKit.Follow, seconds: number, _color: Color3, _size: number, simple: boolean)
		local first = at()
		if not first then
			return
		end
		-- from where it was to where it is, a little ahead: one leap at a time
		local from = first.Position
		local nextAt = 0
		SgKit.over(seconds, function(_u: number, t: number): boolean?
			local f = at()
			if not f then
				return false
			end
			if t < nextAt then
				return nil
			end
			nextAt = t + HOP
			if seconds - t < 0.03 and t > 0 then
				return nil -- dark before the hit
			end
			local to = f.Position + f.LookVector * math.min(6, 90 * (seconds - t))
			if (to - from).Magnitude > 0.5 then
				stroke(from, to, 2, 0.8, 1.1, HOP * 0.9, simple)
			end
			from = to
			return nil
		end)
		SgKit.stream(at, "spark", c.STORM_VIOLET, 90, seconds, {
			speed = { 6, 14 },
			life = { 0.15, 0.3 },
			size = { 1.3, 0.2 },
			parallel = true,
			accel = V(0, -30, 0),
			simple = simple,
		})
	end,
})

pieces.lightningBolt_crack = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at, "rays", HEART, 8.5, 0.09)
	Fx.light(ctx, at, c.STORM_DEEP, 19, 2.6, 0.32)
end

pieces.lightningBolt_fork = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local right = look:Cross(UP)
	local mirror = if (tonumber(ctx.data.n) or 1) % 2 == 0 then -1 else 1
	-- the whole way of the bolt stands in the air for a moment, from the hand into the body
	local hand = SgKit.point(ctx.caster, "r")
	if hand and (hand - at).Magnitude > 3 then
		stroke(hand, at, 3, 1.3, 1.35, 0.11, ctx.simple)
	end
	-- a net of fine branches bursts out of the body...
	local function net(size: number, angle: number, seconds: number, color: Color3)
		SgKit.standDisc(at - look * 0.6, "cracks", size, color, {
			angle = angle,
			seconds = seconds,
			from = 0.55,
			grow = 0.35,
			hold = 0.5,
			alpha = 0,
			mirror = mirror < 0,
		})
	end
	net(4.8, 20, 0.12, c.STORM_VIOLET)
	-- ...dark for a moment, then harder: three thick prongs, longer than the target is tall
	SgKit.after(0.13, function()
		net(6, 75, 0.16, HEART)
		for i, p in { { -0.95, 0.4 }, { 0.15, 1 }, { 1, 0.15 } } do
			if ctx.simple and i == 2 then
				continue
			end
			local to = at + (look * 0.35 + right * p[1] * mirror + UP * p[2]).Unit * (if i == 2 then 6.8 else 6)
			stroke(at, to, 1, 0.8, 1.3, 0.15, ctx.simple)
		end
		Fx.pop(ctx, at, "hitStar", HEART, 5.5, 0.08)
	end)
	Fx.sparks(ctx, at, c.STORM_VIOLET, 22, 42, {
		dir = look + UP * 0.5,
		spread = 80,
		size = { 1.9, 0.3 },
		life = { 0.35, 0.7 },
	})
end

pieces.lightningBolt_static = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	-- the forked burn on the ground, its light dying
	SgKit.disc(g, "cracks", 4.4, c.STORM_VIOLET, {
		seconds = 1.2,
		from = 0.4,
		grow = 0.06,
		fadeIn = 0.02,
		alpha = 0,
		hold = 0.6,
		to = EDGE,
	})
	Fx.smoke(ctx, CFrame.new(g + UP * 0.6), Color3.fromHex("#4A4260"), 8, 2.2, {
		area = V(3, 0.3, 3),
		life = { 0.7, 1.1 },
	})
	local centre = SgKit.centreOf(ctx.target)
	for i, wait in { 0.34, 0.54, 0.72 } do
		SgKit.after(wait, function()
			local p = if ctx.target then centre() else at
			if not p then
				return
			end
			local a = rng:NextNumber(0, math.pi * 2)
			local off = V(math.cos(a) * 1.8, 2, math.sin(a) * 1.8)
			SgKit.standDisc(
				p + off * 0.3,
				"cracks",
				3.6 - i * 0.4,
				c.STORM_WHITE,
				{ angle = i * 80, seconds = 0.13, hold = 0.6, alpha = 0 }
			)
			Fx.sparks(ctx, p + off * 0.6, c.STORM_VIOLET, 7, 20, { size = { 1.2, 0.2 }, life = { 0.2, 0.4 } })
		end)
	end
end

return { pieces = pieces, flights = flights }
