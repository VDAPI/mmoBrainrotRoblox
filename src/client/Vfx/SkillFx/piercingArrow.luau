--!strict
-- Piercing Bolt's pieces (Data/SkillFx/piercingArrow). The motion: gathered over the right leg, the crossbow back at the hip
-- (0.17-0.26), both feet off the ground (0.33), a very long low lunge and the shot at 0.40 (the hit), the kick at 0.45.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local SPEED = 160 -- studs/s of the lance (looks only)
local PALE = c.WIND:Lerp(SgKit.WHITE, 0.35)
local EARTH = c.WOOD:Lerp(c.DUST, 0.35)
local PUFF = c.DUST:Lerp(c.WIND, 0.4)
local RUT = Color3.fromHex("#2C2418")

-- The line on the ground: its start, its way, its right hand, its length, half its width, the seconds the lance takes.
local function line(ctx: Fx.Ctx): (Vector3, Vector3, Vector3, number, number, number)
	local look = Fx.look(ctx)
	local length = tonumber(ctx.data.l) or (ctx.skill and tonumber(ctx.skill.length)) or 35
	local width = tonumber(ctx.data.w) or (ctx.skill and tonumber(ctx.skill.width)) or 4
	return Fx.feetOf(ctx), look, look:Cross(UP), length, width / 2, length / SPEED
end

pieces.piercingArrow_draw = function(ctx: Fx.Ctx)
	local live = math.max(0.1, ctx.seconds - 0.08)
	local look = Fx.look(ctx)
	local side = look:Cross(UP)
	local hip = Fx.follow(ctx, "r")
	-- two ropes of wind coming from far behind, round the body, to the hip
	for i = 1, if ctx.simple then 1 else 2 do
		local s = if i == 1 then 1 else -1
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", PALE, {
			core = true,
			width = 0.15,
			width1 = 0.6,
			seconds = live,
			hold = 0.7,
			alpha = 0.25,
			emission = 0.35,
			brightness = 1.1,
			segments = 20,
			path = {
				fn = function(u: number): Vector3?
					local h = hip()
					if not h then
						return nil
					end
					local far = 1 - u
					return h.Position
						- look * far * 7
						+ side * s * math.sin(far * 3) * 2.2
						+ UP * (math.sin(far * 4 + i) * 0.9 + far * 0.6)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0.1,
			},
		})
	end
	Fx.stream(
		ctx,
		function(): CFrame?
			local h = hip()
			return if h then CFrame.lookAt(h.Position - look * 7 + UP * 0.8, h.Position) else nil
		end,
		"leafOne",
		c.LEAF,
		90,
		live,
		{
			normal = Enum.NormalId.Front,
			area = V(4, 3, 1),
			spread = 5,
			speed = { 20, 30 },
			life = { 0.2, 0.3 },
			size = { 1.2, 0.7 },
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.1,
		}
	)
	Fx.stream(
		ctx,
		function(): CFrame?
			local h = hip()
			return if h then CFrame.lookAt(h.Position - look * 6 + UP * 0.5, h.Position) else nil
		end,
		"spark",
		PALE,
		70,
		live,
		{
			normal = Enum.NormalId.Front,
			area = V(3.4, 3, 1),
			spread = 4,
			speed = { 26, 36 },
			life = { 0.14, 0.22 },
			size = { 1.8, 0.4 },
			parallel = true,
			squash = -1.4,
			emission = 0.5,
		}
	)
	Fx.beat(ctx, 0.1, function()
		-- both feet push off
		Fx.dust(ctx, Fx.feetOf(ctx) + UP * 0.6, PUFF, 16, 2.4, {
			dir = -look + UP * 0.2,
			yawSpread = 50,
			spread = 8,
			speed = { 14, 28 },
		})
	end)
end

pieces.piercingArrow_burst = function(ctx: Fx.Ctx)
	-- (the bow is in the left hand)
	local at = SgKit.point(ctx.caster, "l") or ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	SgKit.standDisc(at + look * 1.2, "ring", 3.6, PALE, {
		normal = look,
		seconds = 0.26,
		from = 0.2,
		grow = 0.6,
		alpha = 0.1,
	})
	Fx.pop(ctx, at + look * 0.8, "hitStar", PALE, 4.2, 0.08)
	Fx.light(ctx, at + look * 2, c.WIND, 14, 1.6, 0.2)
	-- the kick: air thrown back past him
	Fx.spray(ctx, at - look * 2 - UP * 0.5, "smoke", PUFF, 14, {
		dir = -look,
		spread = 22,
		speed = { 12, 34 },
		drag = 4,
		life = { 0.3, 0.55 },
		sizeSeq = ns(0, 0.9, 0.4, 2.2, 1, 3),
		alphaSeq = ns(0, 0.3, 0.4, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	Fx.spray(ctx, at - look, "spark", PALE, 14, {
		dir = -look,
		spread = 30,
		speed = { 20, 44 },
		life = { 0.14, 0.26 },
		size = { 1.4, 0.3 },
		parallel = true,
		squash = -1.4,
	})
end

pieces.piercingArrow_lance = function(ctx: Fx.Ctx)
	local g, look, side, length, half, seconds = line(ctx)
	local clock = 0
	local live = seconds + 0.1
	SgKit.over(live, function(_u: number, t: number)
		clock = t
		return nil
	end)
	-- the point of the lance; it runs out past the end of the line as it dies
	local function tip(): Vector3
		local far = math.min(length, 5 + clock * SPEED)
		return g + look * far + UP * 1.9
	end
	local function behind(d: number): Vector3
		local p = tip()
		return p - look * math.min(d, math.max(0.5, (p - g):Dot(look) - 1.5))
	end
	SgKit.spike(
		function(): Vector3?
			return behind(9)
		end,
		look,
		9,
		1.5,
		c.WIND:Lerp(c.LEAF, 0.35),
		{
			seconds = live,
			hold = 0.75,
			shoulder = 0.7,
			spine = SgKit.WHITE,
			alpha = 0.2,
			emission = 0.5,
			brightness = 1.2,
		}
	)
	-- the wind drilling round it, as wide as the line
	SgKit.standDisc(
		function(): Vector3?
			return behind(2.5)
		end,
		"swirl",
		half * 1.7,
		PALE,
		{
			normal = -look + UP * 0.01,
			roll = 26,
			seconds = live,
			hold = 0.8,
			alpha = 0.1,
		}
	)
	-- its bow wave out to the true edges
	for _, s in { -1, 1 } do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", PALE, {
			core = true,
			width = 0.7,
			width1 = 0.12,
			seconds = live,
			hold = 0.7,
			alpha = 0.1,
			emission = 0.45,
			brightness = 1.2,
			path = {
				fn = function(u: number): Vector3?
					local p = behind(u * 11)
					return V(p.X, g.Y + 1.9 - 1.1 * u, p.Z) + side * s * half * math.sin(u * math.pi / 2) * 1.1
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
	Fx.stream(
		ctx,
		function(): CFrame?
			return CFrame.lookAt(tip() - look * 3, tip())
		end,
		"spark",
		PALE,
		150,
		seconds,
		{
			normal = Enum.NormalId.Back,
			area = V(half * 2, 2, 5),
			spread = 14,
			speed = { 4, 16 },
			life = { 0.14, 0.26 },
			size = { 2, 0.4 },
			parallel = true,
			squash = -1.5,
			emission = 0.6,
		}
	)
	Fx.light(ctx, g + look * math.min(12, length / 2) + UP * 3, c.WIND, 18, 1.3, 0.3)
end

-- One emitter on the heels of the lance, on the left and the right edge in turn.
pieces.piercingArrow_plough = function(ctx: Fx.Ctx)
	local g, look, side, length, half, seconds = line(ctx)
	local started = 0
	SgKit.over(seconds + 0.05, function(_u: number, t: number)
		started = t
		return nil
	end)
	for _, s in { -1, 1 } do
		local out = side * s
		local function edge(): CFrame?
			local far = math.min(length, 3 + started * SPEED - SgKit.rng:NextNumber(0, 2.5))
			local p = SgKit.ground(g + look * far + out * half) + UP * 0.4
			return CFrame.lookAt(p, p + out + UP * 1.1 + look * 0.35)
		end
		Fx.stream(ctx, edge, "smoke", PUFF, 170, seconds, {
			normal = Enum.NormalId.Front,
			spread = 12,
			speed = { 8, 24 },
			drag = 4,
			life = { 0.4, 0.75 },
			sizeSeq = ns(0, 1.2, 0.35, 3, 1, 4),
			alphaSeq = ns(0, 0.05, 0.4, 0.35, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -60, 60 },
			emission = 0,
		})
		Fx.stream(ctx, edge, if s == 1 then "debris" else "leafOne", if s == 1 then EARTH else c.LEAF, 170, seconds, {
			normal = Enum.NormalId.Front,
			spread = 26,
			speed = { 12, 30 },
			life = { 0.5, 0.9 },
			size = { 1.5, 1 },
			alpha = { 0, 0.4 },
			accel = V(0, -44, 0),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.05,
		})
	end
end

pieces.piercingArrow_ruts = function(ctx: Fx.Ctx)
	local g, look, side, length, half, seconds = line(ctx)
	for _, s in { -1, 1 } do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", RUT, {
			core = true,
			width = 0.8,
			width1 = 0.45,
			seconds = 1.5,
			hold = 0.35,
			alpha = 0.3,
			emission = 0,
			brightness = 1,
			path = {
				fn = function(u: number): Vector3?
					return SgKit.ground(g + look * (2.5 + (length - 2.5) * u) + side * s * half) + UP * 0.13
				end,
				u0 = 0,
				u1 = 1,
				grow = seconds,
			},
		})
	end
end

pieces.piercingArrow_end = function(ctx: Fx.Ctx)
	local g, look, _, length, half, seconds = line(ctx)
	SgKit.after(seconds, function()
		local e = SgKit.ground(g + look * length) + UP * 1.6
		Fx.spray(ctx, e, "smoke", PUFF, 18, {
			dir = look + UP * 0.35,
			spread = 34,
			speed = { 14, 40 },
			drag = 4,
			life = { 0.45, 0.8 },
			sizeSeq = ns(0, 1.4, 0.35, 3.4, 1, 4.6),
			alphaSeq = ns(0, 0.1, 0.4, 0.4, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.spray(ctx, e, "spark", PALE, 16, {
			dir = look,
			spread = 32,
			speed = { 24, 50 },
			drag = 3,
			life = { 0.2, 0.35 },
			size = { 1.8, 0.4 },
			parallel = true,
			squash = -1.4,
		})
	end)
	SgKit.after(seconds + 0.2, function()
		local mid = g + look * math.min(length, 26) / 2 + UP * 5
		Fx.spray(ctx, CFrame.lookAt(mid, mid + look), "leafOne", c.LEAF, 26, {
			normal = Enum.NormalId.Bottom,
			area = V(half * 4, 3, math.min(length, 26)),
			spread = 30,
			speed = { 1, 4 },
			accel = V(0, -5, 0),
			life = { 0.8, 1.3 },
			size = { 1.3, 1 },
			alphaSeq = ns(0, 1, 0.15, 0, 0.75, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -220, 220 },
			emission = 0.1,
		})
	end)
end

return { pieces = pieces }
