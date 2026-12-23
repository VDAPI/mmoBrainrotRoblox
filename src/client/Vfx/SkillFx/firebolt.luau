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

local function flame(color: Color3): ColorSequence
	return Fx.cs(color:Lerp(c.FIRE_HOT, 0.45), color, c.FIRE_DEEP, 0.35)
end

pieces.firebolt_strike = function(ctx: Fx.Ctx)
	Fx.stream(ctx, Fx.follow(ctx, "tip"), "spark", c.HEAT, 34, ctx.seconds, {
		speed = { 2, 6 },
		life = { 0.12, 0.22 },
		size = { 0.4, 0 },
		accel = V(0, -20, 0),
		parallel = true,
	})
	course(ctx, 0.07, function(path)
		SgKit.ribbon(path, 0.06, ctx.color, {
			width = 0.55,
			life = 0.2,
			to = c.FIRE_DEEP,
			white = 0.25,
			emission = 0.8,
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
	Fx.pop(ctx, at + UP * 0.5, "flame", c.FIRE_HOT, 2, 0.09, { rot = { -10, 10 } })
	Fx.flames(ctx, at, ctx.color, 4, 1.4, { life = { 0.15, 0.28 }, dir = Fx.look(ctx) + UP, spread = 25 })
end

local LENGTH = 3.4 -- studs of the flying tongue

flights.firebolt_flight = SgKit.flight(nil, {
	ride = function(at: SgKit.Follow, seconds: number, color: Color3, _size: number, simple: boolean)
		-- a teardrop: blunt ahead, drawn out behind; grows out of the tip instead of standing behind it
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
		local function layer(width: number, length: number, tint: Color3, emission: number)
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", tint, {
				core = true,
				width = width,
				width1 = 0.05,
				seconds = seconds + 0.05,
				hold = 1,
				brightness = 1.3,
				emission = emission,
				follow = body(length),
			})
		end
		layer(1, LENGTH, color, 0.6)
		layer(0.45, LENGTH * 0.6, c.FIRE_HOT, 0.9)
		SgKit.stream(at, "fire", color, 70, seconds, {
			colorSeq = flame(color),
			speed = { 0, 1.5 },
			life = { 0.14, 0.24 },
			size = { 1.5, 0.3 },
			alpha = { 0.15, 1 },
			rot = { 0, 360 },
			emission = 0.6,
			simple = simple,
		})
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
	Fx.pop(ctx, at + dir * 0.9, "flame", c.FIRE_HOT, 3.4, 0.09, { rot = { roll, roll }, zOffset = 1.5 })
	Fx.light(ctx, at + UP, ctx.color, 12, 1.8, 0.25)
end

pieces.firebolt_tongue = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local dir, roll = lean(ctx)
	Fx.spray(ctx, at + dir * 0.9, "fire", ctx.color, 2, {
		colorSeq = flame(ctx.color),
		dir = dir,
		spread = 0,
		speed = { 7, 11 },
		drag = 7,
		life = { 0.24, 0.3 },
		sizeSeq = ns(0, 4.2, 0.25, 6, 1, 3.4),
		alphaSeq = ns(0, 0, 0.55, 0.15, 1, 1),
		rot = { roll - 4, roll + 4 },
		emission = 0.55,
		zOffset = 1,
		exact = true,
	})
	-- licks thrown off its flanks, sparks flying on with the shot
	Fx.flames(ctx, at, ctx.color, 7, 1.9, {
		dir = dir,
		spread = 34,
		speed = { 7, 15 },
		drag = 4,
		life = { 0.2, 0.38 },
		rot = { roll - 25, roll + 25 },
	})
	Fx.sparks(ctx, at, c.HEAT, 10, 24, {
		dir = Fx.look(ctx) + UP * 0.35,
		spread = 24,
		size = { 0.45, 0 },
		life = { 0.3, 0.55 },
	})
end

pieces.firebolt_ember = function(ctx: Fx.Ctx)
	local centre = SgKit.centreOf(ctx.target)
	local at = ctx.at
	SgKit.after(0.16, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local p = if ctx.target then centre() else at
				return if p then CFrame.new(p) else nil
			end,
			"fire",
			ctx.color,
			16,
			0.45,
			{
				colorSeq = flame(ctx.color),
				area = V(1.1, 1.2, 1.1),
				speed = { 1.5, 3.5 },
				spread = 10,
				life = { 0.25, 0.45 },
				sizeSeq = ns(0, 0.5, 0.3, 1.2, 1, 0.2),
				alphaSeq = ns(0, 0.2, 0.6, 0.4, 1, 1),
				emission = 0.6,
			}
		)
	end)
end

return { pieces = pieces, flights = flights }
