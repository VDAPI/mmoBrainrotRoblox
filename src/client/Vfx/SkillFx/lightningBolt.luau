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

-- The course the weapon's tip really takes over the last `before` seconds of the cast (any weapon, any variant): sampled
-- while it moves and drawn on the release's frame, so its newest end is at the tip.
local function course(ctx: Fx.Ctx, before: number, draw: (path: (u: number) -> Vector3) -> ())
	local tip = Fx.point(ctx, "tip")
	local points: { Vector3 } = {}
	Fx.beat(ctx, before, function()
		SgKit.over(before + 0.015, function(): boolean?
			local p = tip()
			if not p then
				return false
			end
			local last = points[#points]
			if not last or (p - last).Magnitude > 0.5 then
				table.insert(points, p)
			end
			return nil
		end, function()
			if #points > 2 and not Fx.cut(ctx) then
				draw(SgKit.curve(points))
			end
		end)
	end)
end

local HOP = 0.055 -- seconds between two leaps of the bolt
local rng = SgKit.rng

-- A broken line a -> b of `n` straight pieces, each thrown to the other side by `jag`.
local function zigzag(
	a: Vector3,
	b: Vector3,
	n: number,
	jag: number,
	width: number,
	seconds: number,
	color: Color3,
	tapered: boolean?
)
	local dir = b - a
	if dir.Magnitude < 0.5 then
		return
	end
	local side = dir:Cross(UP)
	side = if side.Magnitude > 1e-3 then side.Unit else Vector3.xAxis
	local sign = if rng:NextNumber() < 0.5 then -1 else 1
	local from = a
	for i = 1, n do
		local to = b
		if i < n then
			local off = (side + UP * rng:NextNumber(-0.3, 0.9)) * jag * sign * rng:NextNumber(0.8, 1.2)
			to = a + dir * (i / n + rng:NextNumber(-0.06, 0.06)) + off
			sign = -sign
		end
		SgKit.beam(from, to, "trailSoft", color, {
			core = true,
			width = width * (1.15 - 0.4 * (i - 1) / n),
			width1 = if tapered and i == n then 0.08 else width * (1.15 - 0.4 * i / n),
			seconds = seconds,
			hold = 0.55,
			brightness = 1.15,
			emission = 0.65,
		})
		from = to
	end
end

pieces.lightningBolt_scrape = function(ctx: Fx.Ctx)
	Fx.stream(ctx, Fx.follow(ctx, "tip"), "spark", c.STORM_VIOLET, 24, ctx.seconds, {
		speed = { 3, 8 },
		life = { 0.06, 0.12 },
		size = { 0.5, 0 },
		parallel = true,
	})
	course(ctx, 0.06, function(path)
		SgKit.ribbon(path, 0.05, c.STORM_VIOLET, {
			width = 0.5,
			life = 0.11,
			to = c.STORM_DEEP,
			white = 0.4,
			emission = 0.8,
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
	Fx.pop(ctx, at, "hitStar", c.STORM_WHITE, 2.8, 0.07)
	Fx.sparks(ctx, at, c.STORM_VIOLET, 9, 22, { size = { 0.45, 0 }, life = { 0.15, 0.35 } })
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
			local to = f.Position + f.LookVector * math.min(5, 90 * (seconds - t))
			local pieces = if simple then 2 else 3
			zigzag(from, to, pieces, 1.1, 0.5, HOP * 0.75, c.STORM_VIOLET)
			from = to
			return nil
		end)
	end,
})

pieces.lightningBolt_crack = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at, "hitStar", c.STORM_WHITE, 4, 0.08)
	Fx.light(ctx, at, c.STORM_DEEP, 13, 2, 0.22)
end

pieces.lightningBolt_fork = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local right = look:Cross(UP)
	local mirror = if (tonumber(ctx.data.n) or 1) % 2 == 0 then -1 else 1
	local function prongs(reach: number, width: number, seconds: number, color: Color3)
		for i, p in { { -0.85, 0.35 }, { 0.12, 0.75 }, { 0.95, 0.1 } } do
			if ctx.simple and i == 2 then
				continue
			end
			local to = at + (look + right * p[1] * mirror + UP * p[2]).Unit * reach * (if i == 2 then 1.15 else 1)
			zigzag(at, to, 2, reach * 0.16, width, seconds, color, true)
		end
	end
	prongs(4.6, 0.7, 0.08, c.STORM_DEEP:Lerp(c.STORM_VIOLET, 0.5))
	-- dark for a moment, then harder
	SgKit.after(0.12, function()
		prongs(6, 0.95, 0.14, c.STORM_VIOLET)
	end)
	Fx.sparks(ctx, at, c.STORM_VIOLET, 12, 30, {
		dir = look + UP * 0.2,
		spread = 40,
		size = { 0.5, 0 },
		life = { 0.2, 0.45 },
	})
end

pieces.lightningBolt_static = function(ctx: Fx.Ctx)
	local centre = SgKit.centreOf(ctx.target)
	local at = ctx.at
	for _, wait in { 0.38, 0.55 } do
		SgKit.after(wait, function()
			local p = if ctx.target then centre() else at
			if not p then
				return
			end
			local a = rng:NextNumber(0, math.pi * 2)
			local off = V(math.cos(a) * 1.3, 1.4, math.sin(a) * 1.3)
			zigzag(p + off, p - off, 2, 0.7, 0.3, 0.09, c.STORM_VIOLET)
			Fx.sparks(ctx, p + off * 0.6, c.STORM_VIOLET, 4, 14, { size = { 0.4, 0 }, life = { 0.12, 0.25 } })
		end)
	end
end

return { pieces = pieces, flights = flights }
