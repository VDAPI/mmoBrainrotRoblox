--!strict
-- Heavy Bolt's pieces (Data/SkillFx/heavyBolt). The motion: the butt slammed into the shoulder at 0.27, the whole body
-- leaning into the stock from 0.30, the release at 0.42, and only at 0.46 the kick, the right heel stamped down.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local IRON = Color3.fromHex("#4A443E")
local RUT = Color3.fromHex("#332A20")
local PALE = c.DUST:Lerp(c.HOT, 0.6)

pieces.heavyBolt_brace = function(ctx: Fx.Ctx)
	local look = Fx.look(ctx)
	Fx.beat(ctx, 0.15, function()
		local hand = Fx.point(ctx, "l")
		local at = hand()
		if at then
			Fx.pop(ctx, at + UP * 0.2, "hitStar", c.STEEL, 2.4, 0.09)
		end
		SgKit.standDisc(
			function(): Vector3?
				local p = hand()
				return if p then p + look * 1.6 else nil
			end,
			"dustRing",
			1.1,
			PALE,
			{
				normal = look,
				seconds = 0.15,
				from = 3,
				grow = 0.95,
				fadeIn = 0.03,
				alpha = 0.05,
				roll = 6,
			}
		)
	end)
end

pieces.heavyBolt_kick = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local body = Fx.body(ctx)
	Fx.sparks(ctx, at - UP * 0.2, c.SPARK, 10, 15, {
		dir = -UP + body.RightVector * 0.7,
		spread = 35,
		life = { 0.2, 0.35 },
		size = { 0.6, 0.1 },
	})
	SgKit.after(0.04, function()
		local heel = SgKit.ground((body * CFrame.new(0.7, 0, 1.6)).Position) + UP * 0.5
		Fx.dust(ctx, heel, c.DUST, 11, 2.2, {
			dir = -body.LookVector + UP * 0.2,
			yawSpread = 30,
			spread = 7,
			speed = { 8, 15 },
			life = { 0.35, 0.6 },
		})
	end)
end

local function sag(a: Vector3, b: Vector3): (u: number) -> Vector3?
	return SgKit.arc(a, b, math.min(0.8, (b - a).Magnitude * 0.05))
end

flights.heavyBolt_flight = function(from, target, _color, o)
	local function goal(): Vector3
		return if typeof(target) == "Vector3" then target else SgKit.centre(target :: Model)
	end
	local seconds = math.clamp((goal() - from).Magnitude / o.speed, 0.05, o.maxTime)
	SgKit.ribbon(
		function(u: number): Vector3?
			return sag(from, goal())(u)
		end,
		seconds,
		IRON,
		{
			beams = 1,
			band = 0.05,
			width = 0.85,
			life = 0.22,
			to = c.DUST_DARK,
			emission = 0,
			brightness = 1,
			simple = o.simple,
		}
	)
	SgKit.arrowFlight(sag, { color = IRON, size = 1.3 })(from, target, IRON, o)
end

pieces.heavyBolt_blow = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at - Fx.look(ctx) * 0.8, "hitStar", c.HOT, 4.6, 0.09)
	Fx.light(ctx, at, c.HOT, 11, 1.5, 0.16)
end

pieces.heavyBolt_press = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local face = at - look * 0.9
	SgKit.standDisc(face, "dustRing", 3.4, PALE, {
		normal = look,
		seconds = 0.34,
		from = 0.4,
		grow = 0.35,
		alpha = 0.05,
	})
	-- the pressed air itself, a filled shield for a moment
	SgKit.standDisc(face, "glow", 4, PALE, {
		normal = look,
		seconds = 0.18,
		from = 0.45,
		grow = 0.5,
		alpha = 0.3,
	})
	-- thrown out in the disc's own plane (the frame's up = the shot)
	local plane = CFrame.fromMatrix(face, look:Cross(UP).Unit, look)
	Fx.spray(ctx, plane, "smoke", c.DUST:Lerp(c.HOT, 0.3), 26, {
		normal = Enum.NormalId.Front,
		yawSpread = 180,
		spread = 4,
		speed = { 22, 27 },
		drag = 8,
		life = { 0.35, 0.55 },
		sizeSeq = ns(0, 0.8, 0.3, 1.7, 1, 2.3),
		alphaSeq = ns(0, 0.25, 0.4, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	Fx.spray(ctx, plane, "debris", IRON, 12, {
		normal = Enum.NormalId.Front,
		yawSpread = 180,
		spread = 8,
		speed = { 20, 30 },
		drag = 3,
		life = { 0.4, 0.65 },
		size = { 0.85, 0.6 },
		alpha = { 0, 0.5 },
		accel = V(0, -35, 0),
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0,
	})
end

pieces.heavyBolt_ruts = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local side = look:Cross(UP).Unit
	for _, x in { -0.65, 0.65 } do
		local a = SgKit.ground(at + side * x - look * 0.6) + UP * 0.1
		local b = SgKit.ground(at + side * x * 1.25 + look * 3.8) + UP * 0.1
		SgKit.ribbon(
			function(u: number): Vector3?
				return a:Lerp(b, u)
			end,
			0.14,
			RUT,
			{
				beams = 1,
				band = 0.1,
				width = 0.85,
				life = 0.95,
				to = RUT,
				emission = 0,
				brightness = 1,
				simple = ctx.simple,
			}
		)
	end
	local g = SgKit.ground(at + look * 1.8) + UP * 0.5
	Fx.dust(
		ctx,
		g,
		c.DUST,
		8,
		1.6,
		{ dir = look + UP * 0.15, yawSpread = 25, spread = 8, speed = { 6, 12 }, life = { 0.5, 0.8 } }
	)
end

return { pieces = pieces, flights = flights }
