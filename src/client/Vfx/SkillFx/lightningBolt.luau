--!strict
-- Lightning Bolt's pieces (Data/SkillFx/lightningBolt). The motion: hoisted high right at 0.09, one slanting stroke down
-- across the front stopped dead at the release (0.16); with 10B again at 0.31. Lightning never flows: it is there, dark,
-- there again brighter.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)
local SkillBolt = require(script.Parent.Parent.SkillBolt)

local c = Fx.colors
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local rng = SgKit.rng

local HOP = 0.055 -- seconds between two leaps of the bolt
local EDGE = Color3.fromHex("#6A3FE8") -- the cold violet rim
local HEART = Color3.fromHex("#F4F0FF")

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
				SkillBolt.stroke(from, to, 2, 1, 1.3, HOP * 0.9, simple)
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
	-- the whole way of the bolt burns in the air for a moment, from the hand into the body...
	local hand = SgKit.point(ctx.caster, "r")
	if hand and (hand - at).Magnitude > 3 then
		SkillBolt.stroke(hand, at, 3, 1.6, 1.4, 0.09, ctx.simple, 0.6)
	end
	local function prongs(list: { { number } }, length: number, width: number, seconds: number, bare: boolean)
		for i, p in list do
			if ctx.simple and i > 2 then
				return
			end
			local dir = (look * p[3] + right * p[1] * mirror + UP * p[2]).Unit
			SkillBolt.stroke(at + dir * 0.4, at + dir * length, 1, 0.7, width, seconds, bare, 0)
		end
	end
	-- ...and on the same frame it bursts through him in branches that run out to nothing
	SgKit.standDisc(at - look * 0.6, "cracks", 5.2, c.STORM_VIOLET, {
		angle = 20,
		seconds = 0.15,
		from = 0.6,
		grow = 0.3,
		hold = 0.6,
		alpha = 0,
		mirror = mirror < 0,
	})
	prongs({ { -1, 0.75, 0.3 }, { 1, 0.45, 0.3 } }, 5.6, 1.5, 0.1, true)
	-- dark for a moment, then once more, weaker, other ways
	SgKit.after(0.17, function()
		prongs({ { 0.35, 1, 0.3 }, { -0.9, -0.1, 0.4 }, { 0.9, 0.05, 0.3 }, { -0.5, 0.9, 0.5 } }, 5, 1.1, 0.13, false)
		Fx.pop(ctx, at, "hitStar", c.STORM_VIOLET, 3.6, 0.08)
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
			Fx.pop(ctx, p + off * 0.3, "cracks", c.STORM_WHITE, 3.8 - i * 0.4, 0.13)
			Fx.sparks(ctx, p + off * 0.6, c.STORM_VIOLET, 7, 20, { size = { 1.2, 0.2 }, life = { 0.2, 0.4 } })
		end)
	end
end

return { pieces = pieces, flights = flights }
