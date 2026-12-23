--!strict
-- Dive's pieces (Data/SkillFx/falconDive). The motion: both arms open wide and high like wings (0.10-0.18), a held breath
-- (0.23), then he tips over and at 0.35 (the hit) is one slanted line; the wings flare and brake at 0.56.
-- The blow comes with the bird's event (also from dives without a cast: the Royal Falcon's), so the strike draws a quick
-- fall itself when no cast has just drawn one.

local Clock = require(script.Parent.Parent.Clock)
local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local AMBER = Color3.fromHex("#F0B24A")
local GOLDEN = Color3.fromHex("#FFE2A0")
local AIR = c.WIND:Lerp(GOLDEN, 0.25)
local PUFF = c.DUST:Lerp(GOLDEN, 0.35)
local SHADE = Color3.fromHex("#141810")
local FALL = 0.1 -- seconds of the fall, ending with the hit

-- When each hunter's last cast drew its fall (weak: gone with the model).
local fell: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any

-- Which way the bird comes down: over the Hunter's shoulder.
local function course(ctx: Fx.Ctx, at: Vector3): Vector3
	local root = SgKit.root(ctx.caster)
	local way = if root then V(at.X - root.Position.X, 0, at.Z - root.Position.Z) else Vector3.zero
	return if way.Magnitude > 1 then way.Unit else Fx.look(ctx)
end

-- The falling teardrop, 20 studs out of the sky in `seconds`: round at the head, drawn out thin behind it.
local function tear(ctx: Fx.Ctx, goal: () -> Vector3, seconds: number)
	local look = course(ctx, goal())
	local started = Clock.now()
	local function along(k: number): Vector3
		local g = SgKit.ground(goal())
		return (g + UP * 19 - look * 10):Lerp(g + UP * 0.6, k)
	end
	local function head(): number
		return math.clamp((Clock.now() - started) / seconds, 0, 1)
	end
	local function layer(width: number, color: Color3, long: number, life: number, alpha: number, emission: number)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, {
			core = true,
			width = 0.1,
			width1 = width,
			seconds = life,
			hold = math.min(0.9, seconds * 0.85 / life),
			alpha = alpha,
			emission = emission,
			brightness = 1.2,
			path = {
				fn = function(u: number): Vector3?
					local h = head()
					return along(math.max(-0.1, h - long) * (1 - u) + h * u)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
	layer(2.2, AMBER, 0.85, seconds + 0.12, 0.15, 0.4)
	if ctx.simple then
		return
	end
	layer(0.9, GOLDEN, 0.6, seconds * 0.85, 0.05, 0.8)
	Fx.stream(
		ctx,
		function(): CFrame?
			return CFrame.new(along(head()))
		end,
		"glow",
		GOLDEN,
		90,
		seconds,
		{
			speed = { 0, 0 },
			life = { 0.05, 0.08 },
			size = { 5.2, 4 },
			alpha = { 0.1, 0.6 },
			emission = 0.6,
		}
	)
end

pieces.falconDive_spread = function(ctx: Fx.Ctx)
	local caster = ctx.caster
	local open = math.max(0, ctx.seconds - 0.27)
	local live = 0.24
	SgKit.after(open, function()
		if Fx.cut(ctx) then
			return
		end
		local clock = 0
		SgKit.over(live, function(_u: number, t: number)
			clock = t
			return nil
		end)
		-- the leading edge and the pinions under it, folding back at the end like a stooping bird's
		local edges = {
			{
				points = { V(0.5, 1.1, 0.5), V(2.6, 3.2, 0.7), V(5.4, 3.6, 1), V(7.4, 1.8, 1.6) },
				w = 1.1,
				color = AMBER,
			},
			{
				points = { V(0.5, 0.7, 0.6), V(2.4, 1.7, 0.9), V(4.6, 1.4, 1.3), V(6, -0.4, 1.8) },
				w = 1.9,
				color = AIR,
			},
		}
		for _, s in { -1, 1 } do
			for i, edge in edges do
				if ctx.simple and i > 1 then
					break
				end
				local curve = SgKit.curve(edge.points)
				SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", edge.color, {
					core = true,
					width = edge.w,
					width1 = 0.15,
					seconds = live,
					hold = 0.65,
					alpha = if i == 1 then 0.15 else 0.4,
					emission = 0.4,
					brightness = 1.2,
					path = {
						fn = function(u: number): Vector3?
							local root = SgKit.root(caster)
							if not root or Fx.cut(ctx) then
								return nil
							end
							local fold = math.clamp((clock - 0.13) / 0.1, 0, 1)
							local p = curve(u)
							return root.CFrame:PointToWorldSpace(
								V(p.X * s * (1 - 0.8 * fold), p.Y * (1 - 0.5 * fold), p.Z + p.X * 0.9 * fold)
							)
						end,
						u0 = 0,
						u1 = 1,
						grow = 0.08,
					},
				})
			end
		end
		local body = Fx.body(ctx)
		Fx.spray(ctx, body * CFrame.new(0, 2.2, 0.8), "feather", GOLDEN, 14, {
			area = V(10, 1, 0.6),
			dir = UP,
			spread = 40,
			speed = { 3, 8 },
			drag = 4,
			life = { 0.6, 1 },
			sizeSeq = ns(0, 0.9, 0.2, 1.6, 1, 1.2),
			alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
			accel = V(0, -6, 0),
			rot = { 0, 360 },
			rotSpeed = { -120, 120 },
			emission = 0.2,
		})
	end)
	-- the wind streams off his back as he goes down
	Fx.beat(ctx, 0.1, function()
		Fx.stream(ctx, Fx.follow(ctx, "chest"), "spark", AIR, 110, 0.12, {
			area = V(3, 1.6, 1),
			spread = 8,
			speed = { 8, 16 },
			life = { 0.14, 0.24 },
			size = { 1, 0.2 },
			parallel = true,
			squash = -1.6,
		})
	end)
end

pieces.falconDive_stoop = function(ctx: Fx.Ctx)
	local target = ctx.target
	local aim = ctx.aim
	if not aim then
		return
	end
	local function goal(): Vector3
		return if target and target.Parent then SgKit.centre(target) else aim
	end
	-- the bird passes over the sun
	Fx.beat(ctx, 0.24, function()
		SgKit.disc(SgKit.ground(goal()), "glow", 3.6, SHADE, {
			seconds = 0.3,
			from = 0.2,
			grow = 0.8,
			fadeIn = 0.06,
			alpha = 0.1,
			follow = goal,
		})
	end)
	Fx.beat(ctx, FALL, function()
		local caster = ctx.caster
		if caster then
			fell[caster] = Clock.now()
		end
		tear(ctx, goal, FALL)
		local started = Clock.now()
		local look = course(ctx, goal())
		Fx.stream(
			ctx,
			function(): CFrame?
				local u = math.clamp((Clock.now() - started) / FALL, 0, 1)
				return CFrame.new((goal() + UP * 19 - look * 10):Lerp(goal(), u))
			end,
			"feather",
			GOLDEN,
			160,
			FALL,
			{
				area = V(1.5, 1.5, 1.5),
				speed = { 2, 5 },
				drag = 3,
				life = { 0.7, 1.2 },
				size = { 1.6, 1.2 },
				alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
				accel = V(0, -5, 0),
				rot = { 0, 360 },
				rotSpeed = { -200, 200 },
				emission = 0.2,
			}
		)
	end)
end

pieces.falconDive_strike = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local caster = ctx.caster
	local last = if caster then fell[caster] else nil
	if not last or Clock.now() - last > 0.6 then
		tear(ctx, function()
			return at
		end, 0.05)
	end
	Fx.pop(ctx, g + UP * 1.4, "hitStar", GOLDEN, 7, 0.1)
	Fx.pop(ctx, g + UP * 1.2, "glow", AMBER, 7, 0.2, { emission = 0.4 })
	Fx.light(ctx, g + UP * 3, AMBER, 18, 2, 0.35)
end

pieces.falconDive_wings = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at) + UP * 0.2
	local look = course(ctx, at)
	local side = look:Cross(UP)
	-- (each: how far out, how high its tip, how far on along the dive, its width)
	local pinions = { { 8.4, 5.6, 0.6, 1.5 }, { 8, 3, 2.2, 1.7 }, { 6.4, 1.2, 3.6, 1.5 } }
	for _, s in { -1, 1 } do
		for i, p in pinions do
			if ctx.simple and i ~= 2 then
				continue
			end
			local curve = SgKit.curve({
				g,
				g + side * s * p[1] * 0.42 + UP * p[2] * 0.75 + look * p[3] * 0.2,
				g + side * s * p[1] * 0.8 + UP * p[2] * 1.05 + look * p[3] * 0.6,
				g + side * s * p[1] + UP * p[2] * 0.8 + look * p[3],
			})
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if i == 1 then AMBER else AIR, {
				core = true,
				width = p[4],
				width1 = 0.2,
				seconds = 0.5,
				hold = 0.25,
				alpha = if i == 1 then 0.1 else 0.3,
				emission = 0.4,
				brightness = 1.2,
				path = { fn = curve, u0 = 0, u1 = 1, grow = 0.09 },
			})
		end
		-- dust only to the two sides
		Fx.spray(ctx, g + UP * 0.6 + side * s, "smoke", PUFF, 16, {
			dir = side * s + UP * 0.35 + look * 0.2,
			spread = 18,
			speed = { 14, 38 },
			drag = 4,
			life = { 0.5, 0.85 },
			sizeSeq = ns(0, 1.2, 0.35, 2.9, 1, 3.8),
			alphaSeq = ns(0, 0.1, 0.4, 0.35, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -50, 50 },
			emission = 0,
		})
	end
	Fx.spray(ctx, g + UP * 1.2, "feather", GOLDEN, 22, {
		dir = UP,
		spreadXY = Vector2.new(75, 75),
		speed = { 14, 34 },
		drag = 4,
		life = { 0.9, 1.6 },
		sizeSeq = ns(0, 1.1, 0.15, 2, 1, 1.5),
		alphaSeq = ns(0, 0, 0.65, 0.1, 1, 1),
		accel = V(0, -7, 0),
		rot = { 0, 360 },
		rotSpeed = { -180, 180 },
		emission = 0.2,
	})
end

pieces.falconDive_scar = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local look = course(ctx, at)
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.WOOD:Lerp(SHADE, 0.6), {
		core = true,
		width = 0.9,
		width1 = 0.15,
		seconds = 1.5,
		hold = 0.5,
		alpha = 0.1,
		emission = 0,
		brightness = 1,
		path = {
			fn = function(u: number): Vector3?
				return SgKit.ground(g + look * (-1.6 + 7 * u)) + UP * 0.12
			end,
			u0 = 0,
			u1 = 1,
			grow = 0.1,
		},
	})
	Fx.spray(ctx, g + UP * 0.4, "debris", c.WOOD:Lerp(c.DUST, 0.4), 20, {
		dir = look + UP * 1.1,
		spread = 32,
		speed = { 16, 34 },
		drag = 1.2,
		life = { 0.5, 0.9 },
		size = { 1.4, 0.8 },
		alpha = { 0, 0.5 },
		accel = V(0, -52, 0),
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0,
	})
	Fx.sparks(ctx, g + UP * 0.8, AMBER, 16, 40, { dir = UP, spread = 70, size = { 0.7, 0.1 }, life = { 0.25, 0.5 } })
	Fx.stream(ctx, SgKit.fixedFrame(g + look * 2 + UP * 0.4), "smoke", PUFF, 12, 0.6, {
		area = V(2, 0.2, 5),
		spread = 20,
		speed = { 0.5, 2 },
		life = { 0.6, 1 },
		size = { 1.2, 2.2 },
		alpha = { 0.55, 1 },
		rot = { 0, 360 },
		emission = 0,
	})
	-- the wings flare open: the Hunter brakes
	local caster = ctx.caster
	if caster and fell[caster] and Clock.now() - fell[caster] < 0.6 then
		SgKit.after(0.2, function()
			if not caster.Parent then
				return
			end
			local body = Fx.body(ctx)
			local feet = SgKit.ground(body.Position) + UP * 0.5
			Fx.dust(ctx, CFrame.lookAt(feet, feet + body.LookVector), PUFF, 14, 2.2, {
				normal = Enum.NormalId.Front,
				yawSpread = 70,
				spread = 8,
				speed = { 9, 18 },
			})
		end)
	end
end

return { pieces = pieces }
