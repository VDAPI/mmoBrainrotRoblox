--!strict
-- Venom Arrow's pieces (Data/SkillFx/venomArrow). The motion: the bolt's head goes into the pouch at the right hip (0.13,
-- held to 0.175), sweeps low past the knee (0.25) and is shot at 0.36 from a low lunge, as if round a corner.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local JUICE = Color3.fromHex("#9BFF4A")
local MURK = c.POISON_DEEP

pieces.venomArrow_dip = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local hip = (body * CFrame.new(1.5, -0.9, -0.5)).Position
	Fx.beat(ctx, 0.27, function()
		Fx.pop(ctx, hip, "glow", c.VENOM, 2.6, 0.16, { emission = 0.7 })
		Fx.spray(ctx, hip, "poisonBubble", JUICE, 10, {
			dir = UP,
			spread = 40,
			speed = { 3, 7 },
			life = { 0.2, 0.32 },
			size = { 0.9, 0.5 },
		})
	end)
	Fx.beat(ctx, 0.19, function()
		-- heavy drops mark the low sweep of the wet head
		Fx.stream(ctx, Fx.follow(ctx, "tip"), "glow", c.VENOM, 34, 0.15, {
			normal = Enum.NormalId.Bottom,
			spread = 10,
			speed = { 1, 3 },
			life = { 0.22, 0.32 },
			size = { 0.6, 0.3 },
			alpha = { 0, 0.4 },
			accel = V(0, -40, 0),
			parallel = true,
			squash = -0.5,
			emission = 0.5,
		})
	end)
end

pieces.venomArrow_flick = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local body = Fx.body(ctx)
	Fx.spray(ctx, at, "glow", c.VENOM, 9, {
		dir = body.RightVector + body.LookVector * 0.6 + UP * 0.25,
		spread = 20,
		speed = { 9, 16 },
		life = { 0.22, 0.36 },
		size = { 0.6, 0.2 },
		alpha = { 0, 0.5 },
		accel = V(0, -40, 0),
		parallel = true,
		squash = -0.6,
		emission = 0.5,
	})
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
	SgKit.ribbon(
		function(u: number): Vector3?
			return corner(from, goal())(u)
		end,
		seconds,
		c.VENOM,
		{
			beams = 2,
			band = 0.1,
			width = 0.65,
			life = 0.3,
			to = MURK,
			emission = 0.35,
			brightness = 1.1,
			simple = o.simple,
		}
	)
	SgKit.arrowFlight(corner, {
		color = c.VENOM,
		ride = function(at: SgKit.Follow, time: number, _tint: Color3, _size: number, simple: boolean)
			SgKit.stream(at, "glow", c.VENOM, 60, time, {
				normal = Enum.NormalId.Bottom,
				spread = 25,
				speed = { 1, 4 },
				life = { 0.3, 0.42 },
				size = { 0.6, 0.35 },
				alpha = { 0, 0.4 },
				accel = V(0, -36, 0),
				parallel = true,
				squash = -0.5,
				emission = 0.5,
				simple = simple,
			})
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
	local back = side - look * 0.5
	Fx.pop(ctx, at - look * 0.8, "hitStar", JUICE, 2.8, 0.08)
	Fx.spray(ctx, at - look * 0.6, "glow", c.VENOM, 14, {
		dir = back + UP * 0.6,
		spread = 48,
		speed = { 9, 24 },
		life = { 0.35, 0.55 },
		size = { 0.7, 0.35 },
		alpha = { 0, 0.4 },
		accel = V(0, -48, 0),
		parallel = true,
		squash = -0.6,
		emission = 0.4,
	})
	Fx.light(ctx, at, c.VENOM, 9, 1.5, 0.25)
end

pieces.venomArrow_run = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local target = ctx.target
	local look = Fx.look(ctx)
	local side = look:Cross(UP).Unit
	local floor = SgKit.ground(at).Y + 0.1
	local runs = { { 0, 0.7, 0.55, 0 }, { -0.75, 0.25, 0.4, 0.05 }, { 0.7, 0.4, 0.42, 0.03 } }
	for i = 1, if ctx.simple then 1 else 3 do
		local x, y, width, wait = runs[i][1], runs[i][2], runs[i][3], runs[i][4]
		SgKit.after(wait, function()
			SgKit.ribbon(
				function(u: number): Vector3?
					local p = if target and target.Parent then SgKit.centre(target) else at
					local top = p.Y + y
					-- slow off the wound, faster as it hangs; it bulges off the body and wanders a little
					local k = u * u * 0.5 + u * 0.5
					local q = p + side * (x + math.sin(u * 5 + i) * 0.14) - look * (0.65 + 0.15 * math.sin(math.pi * u))
					return V(q.X, top + (floor - top) * k, q.Z)
				end,
				0.32,
				c.VENOM:Lerp(JUICE, 0.3),
				{
					beams = 1,
					band = 0.05,
					width = width,
					life = 0.6,
					to = MURK,
					emission = 0.12,
					brightness = 1.1,
					simple = ctx.simple,
				}
			)
		end)
	end
end

pieces.venomArrow_pool = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at - Fx.look(ctx) * 0.8)
	SgKit.after(0.22, function()
		-- (the body of the pool, dark, and the light turning on it)
		SgKit.disc(g, "glow", 3.7, MURK, {
			seconds = 1.8,
			from = 0.25,
			grow = 0.35,
			fadeIn = 0.05,
			alpha = 0.05,
		})
		SgKit.disc(g, "swirl", 2.6, JUICE, {
			lift = 0.16,
			seconds = 1.7,
			from = 0.25,
			grow = 0.35,
			fadeIn = 0.06,
			alpha = 0.25,
			spin = 0.8,
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.3), "poisonBubble", JUICE, 11, 1, {
			area = V(2.4, 0.1, 2.4),
			spread = 10,
			speed = { 0.8, 2 },
			life = { 0.4, 0.6 },
			size = { 0.5, 0.9 },
		})
	end)
end

return { pieces = pieces, flights = flights }
