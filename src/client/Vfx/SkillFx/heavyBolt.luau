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
	local hand = Fx.point(ctx, "l")
	local function nose(): Vector3?
		local p = hand()
		return if p then p + look * 1.6 else nil
	end
	Fx.gather(
		ctx,
		function(): CFrame?
			local p = nose()
			return if p then CFrame.new(p) else nil
		end,
		"spark",
		c.HEAT,
		3.6,
		46,
		math.max(0.1, ctx.seconds - 0.08),
		{
			life = { 0.18, 0.28 },
			size = { 1.8, 0.6 },
			parallel = true,
			squash = -0.3,
		}
	)
	-- the air packed before the crossbow, tighter and tighter
	SgKit.standDisc(nose, "dustRing", 3.2, PALE, {
		normal = look,
		seconds = math.max(0.1, ctx.seconds - 0.04),
		fadeIn = 0.12,
		alpha = 0.2,
		roll = 7,
		hold = 0.9,
	})
	Fx.beat(ctx, 0.15, function()
		local at = hand()
		if at then
			Fx.pop(ctx, at + UP * 0.2, "hitStar", c.HOT, 3.4, 0.09)
			Fx.dust(ctx, Fx.feetOf(ctx) + UP * 0.5, c.DUST, 14, 2.2, {
				dir = look,
				yawSpread = 180,
				spread = 5,
				speed = { 8, 14 },
				life = { 0.3, 0.5 },
			})
		end
	end)
end

pieces.heavyBolt_kick = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local body = Fx.body(ctx)
	local look = body.LookVector
	Fx.pop(ctx, at + look * 1.2, "flame", c.HEAT, 4.6, 0.09, { rot = { -20, 20 } })
	Fx.light(ctx, at, c.HEAT, 14, 1.8, 0.16)
	Fx.sparks(ctx, at, c.SPARK, 16, 26, {
		dir = body.RightVector * 0.7 + UP * 0.4,
		spread = 50,
		life = { 0.25, 0.45 },
		size = { 1.4, 0.2 },
	})
	SgKit.after(0.04, function()
		local heel = SgKit.ground((body * CFrame.new(0.7, 0, 1.6)).Position) + UP * 0.5
		Fx.dust(ctx, heel, c.DUST, 15, 2.9, {
			dir = -look + UP * 0.25,
			yawSpread = 45,
			spread = 7,
			speed = { 10, 20 },
			life = { 0.4, 0.7 },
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
	local function tail(width: number, tint: Color3, to: Color3, alpha: number, emission: number, life: number)
		SgKit.ribbon(
			function(u: number): Vector3?
				return sag(from, goal())(u)
			end,
			seconds,
			tint,
			{
				beams = 1,
				band = alpha,
				width = width,
				life = life,
				to = to,
				emission = emission,
				brightness = 1.2,
				simple = o.simple,
			}
		)
	end
	if not o.simple then
		tail(1.7, IRON, RUT, 0.25, 0, 0.26)
	end
	tail(1, c.HEAT, c.FIRE_DEEP, 0, 0.6, 0.18)
	SgKit.arrowFlight(sag, {
		color = IRON,
		size = 1.5,
		ride = function(at: SgKit.Follow, time: number, _tint: Color3, _size: number, simple: boolean)
			local dir = (goal() - from).Unit
			-- the shield of air it shoves ahead, swelling all the way
			SgKit.standDisc(
				function(): Vector3?
					local f = at()
					return if f then f.Position + dir * 0.6 else nil
				end,
				"dustRing",
				3,
				PALE,
				{
					normal = dir,
					seconds = time + 0.05,
					from = 0.3,
					grow = 0.9,
					alpha = 0.05,
					hold = 1,
					roll = 10,
				}
			)
			-- the glowing head
			SgKit.stream(at, "glow", c.HEAT, 40, time, {
				speed = { 0, 0 },
				life = { 0.1, 0.14 },
				size = { 2.2, 1.6 },
				alpha = { 0.1, 0.6 },
				locked = true,
				emission = 0.8,
				simple = simple,
			})
			SgKit.stream(at, "smoke", c.DUST, 60, time, {
				speed = { 1, 3 },
				life = { 0.35, 0.55 },
				size = { 1, 2 },
				alpha = { 0.4, 1 },
				rot = { 0, 360 },
				emission = 0,
				simple = simple,
			})
		end,
	})(from, target, IRON, o)
end

pieces.heavyBolt_blow = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at - Fx.look(ctx) * 0.8, "rays", c.HOT, 8, 0.1)
	Fx.light(ctx, at, c.HOT, 17, 2.2, 0.25)
end

pieces.heavyBolt_press = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local face = at - look * 0.9
	local frame = CFrame.lookAt(face, face + look)
	-- the shield of air breaks: a ring of sharp uneven splinters standing across the shot, flying apart
	local out = 0
	SgKit.over(0.34, function(u: number)
		out = 1 - (1 - u) ^ 3
		return nil
	end)
	local n = if ctx.simple then 3 else 6
	for i = 1, n do
		local a = 360 / n * i + SgKit.rng:NextNumber(-10, 10)
		local wide = 360 / n * SgKit.rng:NextNumber(0.7, 1.05)
		local reach = SgKit.rng:NextNumber(3.3, 4.3)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if i % 2 == 0 then c.HEAT else c.HOT, {
			core = true,
			width = 0.85,
			width1 = 0.05,
			seconds = 0.34,
			hold = 0.45,
			emission = 0.5,
			brightness = 1.15,
			follow = function(): (Vector3?, Vector3?)
				local r = reach * (0.45 + 0.6 * out)
				local p = Fx.polar(a, r)
				local q = Fx.polar(a + wide, r * 1.22)
				return frame:PointToWorldSpace(V(p.X, p.Z, 0)), frame:PointToWorldSpace(V(q.X, q.Z, 0))
			end,
		})
	end
	-- dust pressed out in the ring's own plane (the frame's up = the shot)
	local plane = CFrame.fromMatrix(face, look:Cross(UP).Unit, look)
	Fx.spray(ctx, plane, "smoke", c.DUST:Lerp(c.HOT, 0.3), 26, {
		normal = Enum.NormalId.Front,
		yawSpread = 180,
		spread = 5,
		speed = { 26, 34 },
		drag = 7,
		life = { 0.45, 0.75 },
		sizeSeq = ns(0, 1, 0.3, 2.3, 1, 3.2),
		alphaSeq = ns(0, 0.2, 0.4, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	-- iron thrown on past the target
	Fx.spray(ctx, at + look * 0.8, "debris", IRON, 11, {
		dir = look + UP * 0.6,
		spread = 46,
		speed = { 16, 28 },
		drag = 1.5,
		life = { 0.7, 1.1 },
		size = { 1.8, 1.2 },
		alphaSeq = ns(0, 0, 0.8, 0.1, 1, 1),
		accel = V(0, -42, 0),
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0,
	})
	Fx.sparks(ctx, at, c.SPARK, 18, 40, {
		dir = look + UP * 0.5,
		spread = 60,
		life = { 0.3, 0.6 },
		size = { 1.7, 0.3 },
	})
end

pieces.heavyBolt_ruts = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local g = SgKit.ground(at - look * 0.4)
	-- a crooked gash: one beam of a few straight segments per layer, the ember lying in the dark; both ends run out
	local function gash(width: number, tint: Color3, seconds: number, emission: number, up: number, ends: number)
		SgKit.beam(g - look * 1.4 + UP * up, g + look * 6.8 + UP * up, "trailSoft", tint, {
			core = true,
			segments = 5,
			curve0 = 2.4,
			curve1 = 2.4,
			width = width,
			width1 = 0.1,
			seconds = seconds,
			hold = 0.45,
			ends = ends,
			emission = emission,
			brightness = 1.2,
		})
	end
	if not ctx.simple then
		gash(1.9, RUT, 1.4, 0, 0.1, 0.3)
	end
	gash(0.85, c.EMBER, 1.1, 0.7, 0.2, 0.35)
	Fx.embers(ctx, g + look * 3 + UP * 0.4, c.HEAT, 14, 4.5, { life = { 0.7, 1.2 }, size = { 0.7, 0.1 } })
	Fx.dust(ctx, g + look * 1.5 + UP * 0.5, c.DUST, 16, 3, {
		dir = look + UP * 0.35,
		yawSpread = 50,
		spread = 9,
		speed = { 10, 22 },
		life = { 0.7, 1.2 },
	})
	SgKit.after(0.1, function()
		Fx.smoke(ctx, CFrame.new(g + look * 3 + UP * 0.6), c.DUST_DARK, 7, 2.2, {
			area = V(2, 0.3, 2),
			life = { 0.8, 1.3 },
		})
	end)
end

return { pieces = pieces, flights = flights }
