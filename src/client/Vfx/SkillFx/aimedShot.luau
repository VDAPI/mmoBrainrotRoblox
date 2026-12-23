--!strict
-- Aimed Shot's pieces (Data/SkillFx/aimedShot). The motion: coiled low on the right foot at 0.27, the front foot stamps
-- and the bow swings onto the line at 0.38, a held full draw, the release at 0.58.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local PALE = c.WIND:Lerp(SgKit.WHITE, 0.3)

pieces.aimedShot_draw = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local look = Fx.look(ctx)
	local foot = SgKit.ground((body * CFrame.new(-0.4, 0, -1.8)).Position) + UP * 0.4
	Fx.stream(ctx, Fx.follow(ctx, "l"), "leafOne", c.WIND:Lerp(c.LEAF, 0.35), 46, math.max(0, ctx.seconds - 0.31), {
		area = V(3, 1.4, 3),
		-- (a stream takes its frame from the moving point: `normal`, not `dir`, aims it)
		normal = Enum.NormalId.Bottom,
		spread = 14,
		speed = { 5, 8 },
		life = { 0.25, 0.38 },
		size = { 0.8, 0.5 },
		rot = { 0, 360 },
		rotSpeed = { -200, 200 },
	})
	Fx.beat(ctx, 0.2, function()
		-- the stamp
		Fx.dust(ctx, foot, c.DUST, 10, 2, {
			dir = look + UP * 0.12,
			yawSpread = 32,
			spread = 5,
			speed = { 9, 15 },
			life = { 0.28, 0.45 },
		})
		-- light creeps along the drawn arrow; quiet just before the shot
		local bow, string = Fx.follow(ctx, "l"), Fx.follow(ctx, "r")
		local seconds = 0.15
		local head = 0
		SgKit.over(seconds, function(u: number)
			head = u
			return nil
		end)
		SgKit.beam(Vector3.zero, UP, "trailSoft", PALE, {
			core = true,
			width = 0.08,
			width1 = 0.24,
			seconds = seconds,
			hold = 0.8,
			follow = function(): (Vector3?, Vector3?)
				local l, r = bow(), string()
				if not l or not r then
					return nil, nil
				end
				return r.Position, r.Position:Lerp(l.Position + look * 1.2, math.max(0.1, head))
			end,
		})
	end)
end

pieces.aimedShot_loose = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	SgKit.standDisc(at + look * 1.4, "ring", 2, PALE, {
		normal = look,
		seconds = 0.2,
		from = 0.25,
		grow = 0.5,
		alpha = 0.15,
	})
	SgKit.beam(at - UP * 2.2, at + UP * 2.2, "trailSoft", PALE, {
		core = true,
		width = 0.2,
		seconds = 0.09,
		ends = 0.45,
	})
end

flights.aimedShot_flight = function(from, target, color, o)
	local function goal(): Vector3
		return if typeof(target) == "Vector3" then target else SgKit.centre(target :: Model)
	end
	local seconds = math.clamp((goal() - from).Magnitude / o.speed, 0.05, o.maxTime)
	SgKit.ribbon(
		function(u: number): Vector3?
			return from:Lerp(goal(), u)
		end,
		seconds,
		c.WIND,
		{
			beams = 1,
			band = 0.05,
			width = 0.32,
			life = 0.16,
			white = 0.5,
			to = c.LEAF,
			emission = 0.8,
			brightness = 1.3,
			simple = o.simple,
		}
	)
	SgKit.arrowFlight()(from, target, color, o)
end

-- The way the arrow goes through the target.
local function through(ctx: Fx.Ctx): (Vector3?, CFrame)
	local at = ctx.at
	local look = Fx.look(ctx)
	return at, CFrame.lookAt(at or Vector3.zero, (at or Vector3.zero) + look)
end

pieces.aimedShot_point = function(ctx: Fx.Ctx)
	local at, frame = through(ctx)
	if not at then
		return
	end
	Fx.pop(ctx, at - frame.LookVector * 0.8, "hitStar", PALE, 3.2, 0.08)
	Fx.light(ctx, at, c.WIND, 10, 1.4, 0.15)
end

pieces.aimedShot_exit = function(ctx: Fx.Ctx)
	local at, frame = through(ctx)
	if not at then
		return
	end
	local look = frame.LookVector
	-- the needle goes on
	local function out(x: number, y: number, far: number, width: number, seconds: number, life: number)
		SgKit.ribbon(
			function(u: number): Vector3?
				-- (it flares: narrow at the wound, wide at the end)
				local k = u * u * 0.6 + u * 0.4
				return frame:PointToWorldSpace(V(x * k, y * k, -0.4 - far * u))
			end,
			seconds,
			PALE,
			{
				beams = 1,
				band = 0.05,
				width = width,
				life = life,
				to = c.LEAF,
				emission = 0.45,
				brightness = 1.1,
				pre = 0.045,
				simple = ctx.simple,
			}
		)
	end
	out(0, 0, 8.5, 0.45, 0.1, 0.16)
	local n = if ctx.simple then 2 else 4
	for i = 1, n do
		local a = math.rad(45 + 360 / n * i + SgKit.rng:NextNumber(-14, 14))
		out(math.cos(a) * 3.6, math.sin(a) * 2.6, 5.2, 0.6, 0.1, 0.24)
	end
	Fx.spray(ctx, at + look * 0.5, "spark", PALE, 14, {
		dir = look,
		spread = 22,
		speed = { 40, 60 },
		drag = 5,
		life = { 0.14, 0.24 },
		size = { 0.8, 0.2 },
		parallel = true,
		squash = -1.4,
	})
	Fx.spray(ctx, at + look * 0.6, "debris", c.WOOD:Lerp(c.DUST, 0.5), 14, {
		dir = look + UP * 0.12,
		spread = 30,
		speed = { 16, 28 },
		drag = 2,
		life = { 0.45, 0.7 },
		size = { 0.95, 0.6 },
		alpha = { 0, 0.6 },
		accel = V(0, -40, 0),
		rot = { 0, 360 },
		rotSpeed = { -500, 500 },
		emission = 0,
	})
end

pieces.aimedShot_wake = function(ctx: Fx.Ctx)
	local at, frame = through(ctx)
	if not at then
		return
	end
	local g = SgKit.ground(at + frame.LookVector * 2.4) + UP * 0.45
	Fx.dust(ctx, CFrame.lookAt(g, g + frame.LookVector), c.DUST, 11, 2.3, {
		normal = Enum.NormalId.Front,
		area = V(0.8, 0.2, 4),
		spread = 8,
		speed = { 5, 11 },
		life = { 0.5, 0.75 },
	})
end

return { pieces = pieces, flights = flights }
