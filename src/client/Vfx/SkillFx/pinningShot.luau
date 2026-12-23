--!strict
-- Pinning Shot's pieces (Data/SkillFx/pinningShot). The motion: a dip (0.08), a hop off both feet (0.14), the arrow
-- loosed steeply down at the target's feet from the top of it (0.28), the landing wide on both feet (0.42).

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local PALE = c.WIND:Lerp(SgKit.WHITE, 0.3)
local SHADOW = Color3.fromHex("#10180F")
local EARTH = c.WOOD:Lerp(c.DUST, 0.35)
local PUFF = c.DUST:Lerp(c.WIND, 0.45)
local HOLD = 1.9 -- seconds the arrow stands (the root lasts 2)

-- Where the arrow goes in: the ground beside the target's right foot, a little on the hunter's side.
local function foot(centre: Vector3, look: Vector3): Vector3
	return SgKit.ground(centre + look:Cross(UP) * 1.3 - look * 0.8)
end

pieces.pinningShot_leap = function(ctx: Fx.Ctx)
	Fx.gather(ctx, Fx.follow(ctx, "l"), "spark", PALE, 3.4, 60, math.max(0.05, ctx.seconds - 0.06), {
		life = { 0.14, 0.2 },
		size = { 0.7, 0.15 },
		parallel = true,
		squash = -1,
	})
	Fx.beat(ctx, 0.16, function()
		local g = Fx.feetOf(ctx)
		Fx.ring(ctx, g + UP * 0.5, "smoke", PUFF, 18, 20, {
			drag = 5,
			life = { 0.35, 0.6 },
			sizeSeq = ns(0, 0.9, 0.4, 2.1, 1, 2.8),
			alphaSeq = ns(0, 0.3, 0.4, 0.5, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		-- the leaves go up with him and hang there
		Fx.spray(ctx, g + UP * 0.4, "leafOne", c.LEAF, 20, {
			area = V(3.4, 0.4, 3.4),
			dir = UP,
			spread = 30,
			speed = { 10, 22 },
			drag = 6,
			life = { 0.6, 1 },
			sizeSeq = ns(0, 0.5, 0.2, 1, 1, 0.8),
			alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
			accel = V(0, -6, 0),
			rot = { 0, 360 },
			rotSpeed = { -160, 160 },
			emission = 0.1,
		})
	end)
end

pieces.pinningShot_loose = function(ctx: Fx.Ctx)
	local at, aim = ctx.at, ctx.aim
	if not at or not aim then
		return
	end
	local down = foot(aim, Fx.look(ctx)) - at
	if down.Magnitude < 0.5 then
		return
	end
	down = down.Unit
	SgKit.standDisc(at + down * 1.6, "ring", 3, PALE, {
		normal = down,
		seconds = 0.22,
		from = 0.25,
		grow = 0.5,
		alpha = 0.1,
	})
	Fx.spray(ctx, at + down, "spark", PALE, 12, {
		dir = down,
		spread = 16,
		speed = { 30, 55 },
		drag = 4,
		life = { 0.12, 0.2 },
		size = { 0.9, 0.2 },
		parallel = true,
		squash = -1.4,
	})
end

-- Straight and steep, onto the foot instead of the chest.
local function steep(a: Vector3, b: Vector3): (u: number) -> Vector3?
	local flat = V(b.X - a.X, 0, b.Z - a.Z)
	local goal = if flat.Magnitude > 1e-3 then foot(b, flat.Unit) + UP * 0.6 else b
	return function(u: number): Vector3?
		return a:Lerp(goal, u)
	end
end

flights.pinningShot_flight = function(from, target, color, o)
	local function goal(): Vector3
		return if typeof(target) == "Vector3" then target else SgKit.centre(target :: Model)
	end
	local seconds = math.clamp((goal() - from).Magnitude / o.speed, 0.05, o.maxTime)
	local function tail(width: number, tint: Color3, band: number, life: number, emission: number)
		SgKit.ribbon(
			function(u: number): Vector3?
				return steep(from, goal())(u)
			end,
			seconds,
			tint,
			{
				beams = 1,
				band = band,
				width = width,
				life = life,
				white = 0.2,
				to = c.LEAF,
				emission = emission,
				brightness = 1.2,
				simple = o.simple,
			}
		)
	end
	tail(1.3, c.LEAF:Lerp(PALE, 0.25), 0.25, 0.18, 0.35)
	SgKit.arrowFlight(steep, {
		size = 1.7,
		ride = function(at: SgKit.Follow, time: number, _tint: Color3, _size: number, simple: boolean)
			SgKit.stream(at, "leafOne", c.LEAF, 70, time, {
				spread = 180,
				speed = { 2, 5 },
				drag = 3,
				life = { 0.4, 0.7 },
				size = { 0.8, 0.6 },
				alpha = { 0, 1 },
				rot = { 0, 360 },
				rotSpeed = { -300, 300 },
				accel = V(0, -8, 0),
				emission = 0.1,
				simple = simple,
			})
		end,
	})(from, target, color, o)
end

pieces.pinningShot_nail = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = foot(at, Fx.look(ctx))
	Fx.pop(ctx, g + UP * 0.9, "hitStar", PALE, 6, 0.1)
	Fx.light(ctx, g + UP * 2, c.LEAF, 16, 1.8, 0.35)
end

-- The arrow leans back toward the bow it came from.
local function lean(look: Vector3): Vector3
	return (UP * 2.1 - look + look:Cross(UP) * 0.35).Unit
end

pieces.pinningShot_shaft = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local g = foot(at, look)
	local up = lean(look)
	local length = 6.4
	-- the arrow itself: a shaft and two crossed vanes
	local shaft = Pool.part("Cylinder", c.WOOD, V(length, 0.36, 0.36), Enum.Material.Wood, 0)
	local vanes = {}
	for i = 1, if ctx.simple then 1 else 4 do
		vanes[i] = Pool.part("Wedge", c.LEAF:Lerp(PALE, 0.35), V(0.08, 0.8, 1.7), Enum.Material.SmoothPlastic, 0)
	end
	local base = CFrame.lookAt(g, g + up, look)
	local function put(angle: number)
		local f = base * CFrame.Angles(math.rad(angle), 0, 0)
		shaft.CFrame = f * CFrame.new(0, 0, -(length / 2 - 0.5)) * CFrame.Angles(0, math.pi / 2, 0)
		for i, vane in vanes do
			vane.CFrame = f
				* CFrame.new(0, 0, -(length - 1.4))
				* CFrame.Angles(0, 0, math.pi / 2 * i)
				* CFrame.new(0, 0.5, 0)
				* CFrame.Angles(0, math.pi, 0)
		end
	end
	SgKit.over(HOLD, function(_u: number, t: number)
		-- it hums after the strike
		put(if t < 0.4 then math.sin(t * 95) * 5 * (1 - t / 0.4) else 0)
		local fade = math.clamp((t - HOLD + 0.35) / 0.35, 0, 1)
		shaft.Transparency = fade
		for _, vane in vanes do
			vane.Transparency = fade
		end
		return nil
	end, function()
		Pool.release(shaft)
		for _, vane in vanes do
			Pool.release(vane)
		end
	end)
	-- the way down it came, still lit
	SgKit.beam(g, g + up * 15, "trailSoft", c.LEAF:Lerp(PALE, 0.3), {
		core = true,
		width = 2.4,
		width1 = 0.3,
		seconds = 0.45,
		hold = 0.1,
		alpha = 0.55,
		emission = 0.25,
		brightness = 1.1,
	})
	SgKit.beam(g, g + up * 13, "trailSoft", PALE, {
		core = true,
		width = 0.4,
		width1 = 0.08,
		seconds = 0.16,
		hold = 0.15,
		brightness = 1.2,
	})
	if ctx.simple then
		return
	end
	local target = ctx.target
	local side = look:Cross(UP)
	for i, high in { 2 } do
		local knot = g + up * high
		SgKit.beam(knot, at, "trailSoft", c.LEAF_DEEP, {
			core = true,
			width = 0.26,
			seconds = HOLD - 0.1,
			hold = 0.8,
			emission = 0.1,
			brightness = 1,
			follow = function(): (Vector3?, Vector3?)
				local p = if target and target.Parent then SgKit.centre(target) else at
				return knot, SgKit.ground(p) + UP * (0.5 + 0.5 * i) + side * (if i == 1 then 0.4 else -0.5)
			end,
		})
	end
end

pieces.pinningShot_shadow = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = foot(at, Fx.look(ctx))
	SgKit.disc(g, "glow", 6.5, SHADOW, {
		seconds = HOLD + 0.2,
		from = 1.6,
		grow = 0.09,
		fadeIn = 0.02,
		alpha = 0,
	})
	local n = if ctx.simple then 2 else 4
	for i = 1, n do
		local a = math.rad(360 / n * i + 38)
		-- a strip of shadow whipped in along the ground, held under the arrow
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", SHADOW, {
			core = true,
			width = 0.15,
			width1 = 1.1,
			seconds = HOLD,
			hold = 0.55,
			alpha = 0.15,
			emission = 0,
			brightness = 1,
			path = {
				fn = function(u: number): Vector3?
					local r = 7 * (1 - u) + 0.3
					local turn = a + (1 - u) * 0.9
					return g + V(math.cos(turn) * r, 0.14, math.sin(turn) * r)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0.13,
			},
		})
	end
end

pieces.pinningShot_ground = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local g = foot(at, look)
	Fx.spray(ctx, g + UP * 0.3, "debris", EARTH, 26, {
		dir = UP - look * 0.35,
		spread = 40,
		speed = { 18, 36 },
		drag = 1.2,
		life = { 0.55, 0.9 },
		size = { 1.5, 0.9 },
		alpha = { 0, 0.5 },
		accel = V(0, -52, 0),
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0,
	})
	Fx.ring(ctx, g + UP * 0.6, "smoke", PUFF, 26, 30, {
		drag = 5,
		life = { 0.45, 0.8 },
		sizeSeq = ns(0, 1.3, 0.35, 3, 1, 4),
		alphaSeq = ns(0, 0.1, 0.4, 0.35, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	-- leaves swept out flat over the grass, and they stay
	Fx.ring(ctx, g + UP * 0.35, "leafOne", c.LEAF, 26, 34, {
		drag = 6,
		speed = { 12, 42 },
		life = { 1, 1.7 },
		size = { 1.3, 1 },
		alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -60, 60 },
		emission = 0.1,
	})
	Fx.sparks(ctx, g + UP * 0.6, PALE, 16, 40, {
		dir = lean(look),
		spread = 38,
		life = { 0.25, 0.5 },
		size = { 0.6, 0.1 },
	})
	if ctx.simple then
		return
	end
	SgKit.after(0.25, function()
		Fx.spray(ctx, at + UP * 6, "leafOne", c.LEAF, 14, {
			area = V(7, 1.5, 7),
			dir = -UP,
			spread = 30,
			speed = { 1, 3 },
			accel = V(0, -4, 0),
			life = { 1, 1.5 },
			size = { 0.9, 0.7 },
			alphaSeq = ns(0, 1, 0.15, 0, 0.75, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
			emission = 0.1,
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + lean(look) * 1.5), "spark", c.LEAF, 16, 1.1, {
			area = V(1.6, 2, 1.6),
			spread = 25,
			speed = { 1, 3 },
			life = { 0.5, 0.8 },
			size = { 0.5, 0.1 },
		})
	end)
end

return { pieces = pieces, flights = flights }
