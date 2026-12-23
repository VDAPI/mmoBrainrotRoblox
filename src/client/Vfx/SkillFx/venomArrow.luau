--!strict
-- Venom Arrow's pieces (Data/SkillFx/venomArrow). The motion: the bolt's head goes into the pouch at the right hip (0.13,
-- held to 0.175), sweeps low past the knee (0.25) and is shot at 0.36 from a low lunge, as if round a corner.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local PALE = Color3.fromHex("#C8FFDF")
local JADE = Color3.fromHex("#35D08C")
local TEAL = Color3.fromHex("#128060")
local MURK = Color3.fromHex("#0C3A2C")

-- Heavy wet lumps flung out and falling.
local function splash(ctx: Fx.Ctx, at: Vector3, n: number, dir: Vector3, spread: number, speed: number, size: number)
	Fx.spray(ctx, at, "glow", JADE, n, {
		dir = dir,
		spread = spread,
		colorSeq = Fx.cs(PALE, JADE, TEAL, 0.2),
		speed = { speed * 0.45, speed },
		life = { 0.4, 0.7 },
		size = { size, size * 0.5 },
		alpha = { 0, 0.4 },
		accel = V(0, -44, 0),
		parallel = true,
		squash = -0.5,
		emission = 0.35,
	})
end

pieces.venomArrow_dip = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local hip = (body * CFrame.new(1.5, -0.9, -0.5)).Position
	Fx.beat(ctx, 0.27, function()
		Fx.pop(ctx, hip, "glow", JADE, 5, 0.18, { emission = 0.6 })
		Fx.smoke(ctx, hip, TEAL, 7, 1.9, { speed = { 2, 5 }, life = { 0.4, 0.7 } })
		Fx.spray(ctx, hip, "poisonBubble", JADE, 12, {
			dir = UP,
			spread = 50,
			speed = { 4, 10 },
			life = { 0.3, 0.45 },
			size = { 1.5, 0.9 },
		})
	end)
	Fx.beat(ctx, 0.19, function()
		-- the wet head draws its low sweep, heavy drops fall off it
		Fx.stream(ctx, Fx.follow(ctx, "tip"), "glow", JADE, 60, 0.15, {
			normal = Enum.NormalId.Bottom,
			spread = 14,
			speed = { 1, 3 },
			life = { 0.25, 0.38 },
			size = { 1.3, 0.5 },
			alpha = { 0, 0.5 },
			accel = V(0, -36, 0),
			parallel = true,
			squash = -0.4,
			emission = 0.45,
		})
	end)
	Fx.course(ctx, 0.12, function(path)
		SgKit.ribbon(
			path,
			0.06,
			JADE,
			{ beams = 1, band = 0.15, width = 0.9, life = 0.2, to = MURK, emission = 0.3, pre = 0.05 }
		)
	end)
end

pieces.venomArrow_flick = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local body = Fx.body(ctx)
	Fx.pop(ctx, at + body.LookVector * 0.6, "hitStar", PALE, 3.6, 0.08)
	splash(ctx, at, 12, body.RightVector + body.LookVector * 0.6 + UP * 0.5, 28, 18, 1.1)
end

-- Round the corner: wide to the right and low, back onto the target.
local function corner(a: Vector3, b: Vector3): (u: number) -> Vector3?
	local flat = V(b.X - a.X, 0, b.Z - a.Z)
	local across = if flat.Magnitude > 1e-3 then flat.Unit:Cross(UP) else Vector3.xAxis
	local near = math.clamp(flat.Magnitude / 14, 0.25, 1)
	return function(u: number): Vector3?
		local k = math.sin(math.pi * u) * near
		return a:Lerp(b, u) + (across * 4.2 - UP * 0.9) * k
	end
end

flights.venomArrow_flight = function(from, target, color, o)
	local function goal(): Vector3
		return if typeof(target) == "Vector3" then target else SgKit.centre(target :: Model)
	end
	local seconds = math.clamp((goal() - from).Magnitude / o.speed, 0.05, o.maxTime)
	local function tail(
		width: number,
		tint: Color3,
		to: Color3,
		alpha: number,
		emission: number,
		life: number,
		under: number
	)
		SgKit.ribbon(
			function(u: number): Vector3?
				local p = corner(from, goal())(u)
				return if p then p - UP * under else nil
			end,
			seconds,
			tint,
			{
				beams = 2,
				band = alpha,
				width = width,
				life = life,
				to = to,
				emission = emission,
				brightness = 1.1,
				simple = o.simple,
			}
		)
	end
	if not o.simple then
		tail(1.5, TEAL, MURK, 0.1, 0, 0.34, 0.25)
	end
	tail(0.75, JADE:Lerp(PALE, 0.3), TEAL, 0, 0.45, 0.26, 0)
	SgKit.arrowFlight(corner, {
		color = JADE,
		ride = function(at: SgKit.Follow, time: number, _tint: Color3, _size: number, simple: boolean)
			SgKit.stream(at, "glow", JADE, 80, time, {
				normal = Enum.NormalId.Bottom,
				spread = 30,
				speed = { 1, 5 },
				life = { 0.35, 0.5 },
				size = { 1.1, 0.6 },
				alpha = { 0, 0.4 },
				accel = V(0, -34, 0),
				parallel = true,
				squash = -0.4,
				emission = 0.4,
				simple = simple,
			})
			if not simple then
				SgKit.stream(at, "smoke", TEAL, 50, time, {
					speed = { 0.5, 2 },
					life = { 0.4, 0.65 },
					size = { 1, 2.1 },
					alpha = { 0.35, 1 },
					rot = { 0, 360 },
					emission = 0.05,
				})
			end
		end,
	})(from, target, color, o)
end

pieces.venomArrow_splat = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	-- (it came in from the right)
	local side = look:Cross(UP).Unit
	Fx.pop(ctx, at - look * 0.9, "rays", PALE, 6.5, 0.1)
	splash(ctx, at - look * 0.6, 22, side * 0.7 + UP, 75, 30, 1.7)
	-- the burst itself: a thick jade cloud, whole at once
	Fx.spray(ctx, at - look * 0.4, "smoke", JADE, 12, {
		colorSeq = Fx.cs(JADE, TEAL, MURK, 0.25),
		speed = { 8, 17 },
		drag = 6,
		life = { 0.4, 0.65 },
		sizeSeq = ns(0, 1.6, 0.25, 3, 1, 3.6),
		alphaSeq = ns(0, 0.1, 0.4, 0.4, 1, 1),
		rot = { 0, 360 },
		emission = 0.15,
	})
	Fx.light(ctx, at, JADE, 15, 2, 0.35)
end

pieces.venomArrow_fangs = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local frame = CFrame.lookAt(SgKit.ground(at), SgKit.ground(at) + look)
	-- jaws of poisoned thorn shut on the target out of the ground, one side after the other
	local n = if ctx.simple then 3 else 6
	for i = 1, n do
		local a = 360 / n * (i - 0.5)
		local tall = if i % 2 == 0 then 6.6 else 4.8
		-- a claw: out of the ground, bowed outwards, its point hooked in over the target
		local claw = SgKit.curve({
			frame:PointToWorldSpace(Fx.polar(a, 2, -0.2)),
			frame:PointToWorldSpace(Fx.polar(a, 3.7, tall * 0.45)),
			frame:PointToWorldSpace(Fx.polar(a, 0.7, tall)),
		})
		SgKit.after(0.03 + 0.02 * (i % 3), function()
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if i % 2 == 0 then TEAL else JADE, {
				core = true,
				width = 1.05,
				width1 = 0.04,
				seconds = 0.85,
				hold = 0.7,
				emission = if i % 2 == 0 then 0 else 0.2,
				brightness = 1.05,
				path = { fn = claw, u0 = 0, u1 = 1, grow = 0.08 },
			})
		end)
	end
	Fx.ring(ctx, frame.Position + UP * 0.5, "debris", MURK, 12, 13, {
		dir = UP,
		spread = 40,
		life = { 0.4, 0.7 },
		size = { 1.1, 0.7 },
		accel = V(0, -36, 0),
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0,
	})
end

pieces.venomArrow_pool = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	-- (the body of the pool with its dark edge, and the light turning on it)
	SgKit.disc(
		g,
		"dustRing",
		3.6,
		MURK,
		{ seconds = 2, from = 0.3, grow = 0.12, fadeIn = 0.03, alpha = 0, spin = -0.3 }
	)
	SgKit.disc(g, "swirl", 3.2, JADE, {
		lift = 0.16,
		seconds = 1.9,
		from = 0.25,
		grow = 0.14,
		fadeIn = 0.04,
		alpha = 0.15,
		spin = 1.2,
		to = TEAL,
	})
	Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.4), "poisonBubble", PALE, 22, 1.4, {
		area = V(4.2, 0.1, 4.2),
		spread = 12,
		speed = { 3, 7 },
		life = { 0.6, 0.9 },
		size = { 1.2, 2.2 },
		zOffset = 1.5,
	})
	SgKit.after(0.12, function()
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.8), "smoke", JADE, 28, 1.3, {
			colorSeq = Fx.cs(PALE, JADE, TEAL, 0.25),
			area = V(3.6, 0.2, 3.6),
			spread = 14,
			speed = { 2, 4.5 },
			life = { 0.7, 1.1 },
			size = { 1.6, 3.6 },
			alphaSeq = ns(0, 1, 0.12, 0.15, 0.5, 0.35, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -40, 40 },
			emission = 0.3,
			zOffset = 1,
		})
	end)
end

return { pieces = pieces, flights = flights }
