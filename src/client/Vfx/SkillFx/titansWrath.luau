--!strict
-- Titan's Wrath's pieces (Data/SkillFx/titansWrath). The motion: a mill, the greatsword bites the ground on the left at the
-- first hit (0.30), on the right at the second (0.75), and after a whole turn in the air ahead at the last (1.20; with four
-- waves one more turn). Every blow is repeated by a giant's ghostly greatsword that stands up behind him before it and
-- falls with it: so a wave's blade is raised by the wave before (the first by the cast).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

type Blow = {
	hilt: Vector3, -- the giant's fist, over the Warrior's shoulder
	out: Vector3, -- (level) where the blade falls
	length: number,
	low: number, -- degrees of the blade once it lies in the ground
	mouth: Vector3, -- the slit it leaves
	last: Vector3,
	final: boolean,
}

local HIGH = 112 -- degrees of the raised blade
local FALL = 0.1 -- seconds of the fall
local GONE = 0.1 -- seconds after it landed (0.03 before the hit) it is out: the slit burns on alone
local STAND = 0.2 -- seconds it stands before (less for the first)

-- Where wave `n` lands: left, right, (left ahead,) and the last one straight ahead over the whole field.
local function blowOf(ctx: Fx.Ctx, n: number): Blow
	local body = Fx.body(ctx)
	local feet = SgKit.ground(body.Position)
	local final = n >= ctx.waves
	local way = if final
		then V(0, 0, -1)
		elseif n % 2 == 0 then V(1, 0, -0.28)
		elseif n == 1 then V(-1, 0, -0.45)
		else V(-0.75, 0, -1)
	local out = body:VectorToWorldSpace(way.Unit)
	local r = ctx.radius
	local reach = if final then r else r * 0.72
	local hilt = feet + UP * (if final then 7.5 else 4.2) - out * (if final then 4 else 1.5)
	local far = SgKit.ground(feet + out * reach)
	local down = far - hilt
	return {
		hilt = hilt,
		out = out,
		length = down.Magnitude,
		low = math.deg(math.atan2(down.Y, V(down.X, 0, down.Z).Magnitude)),
		mouth = SgKit.ground(feet + out * (if final then 1.5 else 2.5)),
		last = far,
		final = final,
	}
end

local function along(b: Blow, deg: number): Vector3
	local a = math.rad(deg)
	return b.out * math.cos(a) + UP * math.sin(a)
end

-- The giant's sword: up out of nothing, still, down in `FALL` to land `wait` seconds from now, stuck in the slit, gone.
local function titan(ctx: Fx.Ctx, b: Blow, wait: number, stays: number)
	local big = if b.final then 1.55 else 1
	local now = 0
	local all = wait + stays
	SgKit.over(all, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	local function angle(): number
		local u = math.clamp((now - (wait - FALL)) / FALL, 0, 1)
		-- it draws back a little more while it stands
		return HIGH + 6 * math.clamp(now / math.max(0.01, wait - FALL), 0, 1) + (b.low - HIGH - 6) * u * u
	end
	local function part(
		u0: number,
		u1: number,
		w0: number,
		w1: number,
		tint: Color3,
		emission: number,
		alpha: number,
		near: number?
	)
		SgKit.beam(b.hilt, b.hilt + UP, "trailSoft", tint, {
			core = true,
			width = w0 * big,
			width1 = w1 * big,
			seconds = all,
			hold = wait / all,
			alpha = alpha,
			emission = emission,
			brightness = 1.15,
			follow = function(): (Vector3?, Vector3?)
				if Fx.cut(ctx) then
					return nil, nil
				end
				local d = along(b, angle())
				local g = math.clamp(now / 0.05, 0.6, 1)
				local at = b.hilt
				-- (the bright heart a little nearer to the camera: two layers in one plane would flicker)
				local camera = if near then workspace.CurrentCamera else nil
				if camera and near then
					at += (camera.CFrame.Position - at).Unit * near
				end
				return at + d * b.length * u0 * g, at + d * b.length * u1 * g
			end,
		})
	end
	if ctx.simple then
		part(0.1, 1, 1.4, 0.12, c.GOLD, 0.35, 0.05)
	else
		part(0.1, 1.02, 2.3, 0.15, c.GOLD_DEEP, 0.12, 0.2)
		part(0.1, 0.95, 0.75, 0.12, c.GOLD_PALE, 0.8, 0, 0.8)
		-- the guard: two short horns swept up along the blade (a straight bar made a glowing cross of it)
		local side = if b.final then b.out:Cross(UP) else nil
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.GOLD_DEEP, {
			core = true,
			width = 0.4 * big,
			seconds = all,
			hold = wait / all,
			emission = 0.45,
			brightness = 1.1,
			path = {
				fn = function(u: number): Vector3?
					if Fx.cut(ctx) then
						return nil
					end
					local a = angle()
					local d = along(b, a)
					local x = u * 2 - 1
					return b.hilt
						+ d * (b.length * 0.1 + 1.3 * big * x * x)
						+ (side or along(b, a + 90)) * 1.2 * big * x
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
	SgKit.after(math.max(0, wait - FALL), function()
		if Fx.cut(ctx) then
			return
		end
		-- the air it cuts
		SgKit.ribbon(
			function(u: number): Vector3?
				return b.hilt + along(b, HIGH - 12 + (b.low - HIGH + 12) * u * u) * b.length * 0.8
			end,
			FALL,
			c.GOLD_DEEP,
			{
				beams = if ctx.simple or not b.final then 1 else 2,
				band = 0.5,
				width = b.length * (if b.final then 0.22 else 0.16),
				life = 0.2,
				to = c.EMBER,
				white = 0.2,
				emission = 0.1,
				brightness = 1.05,
				head = 0.35,
				simple = ctx.simple,
			}
		)
	end)
end

pieces.titansWrath_raise = function(ctx: Fx.Ctx)
	local wait = math.max(0.05, ctx.seconds)
	local lead = math.min(wait, FALL + STAND - 0.04)
	SgKit.after(math.max(0, wait - 0.03 - lead), function()
		if not Fx.cut(ctx) then
			titan(ctx, blowOf(ctx, 1), lead, GONE)
		end
	end)
	-- the ground feels it come: grit lifts round the planted feet
	Fx.ring(ctx, Fx.feetOf(ctx) + UP * 0.3, "smoke", c.DUST, 16, 9, {
		drag = 4,
		life = { 0.3, 0.5 },
		sizeSeq = ns(0, 0.8, 1, 2.2),
		alphaSeq = ns(0, 0.4, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
end

pieces.titansWrath_blade = function(ctx: Fx.Ctx)
	if ctx.wave >= ctx.waves then
		return
	end
	local interval = tonumber(ctx.skill.interval) or 0.45
	local nextOne = blowOf(ctx, ctx.wave + 1)
	-- the last one stands longest: he is in the air, everything holds its breath
	local lead = math.min(interval - 0.05, FALL + STAND + (if nextOne.final then 0.12 else 0))
	SgKit.after(interval - 0.03 - lead, function()
		if ctx.caster and ctx.caster.Parent then
			titan(ctx, nextOne, lead, GONE)
		end
	end)
end

pieces.titansWrath_edge = function(ctx: Fx.Ctx)
	local b = blowOf(ctx, ctx.wave)
	local mid = (b.mouth + b.last) / 2
	Fx.light(
		ctx,
		mid + UP * 3,
		c.SPARK,
		if b.final then 34 else 20,
		if b.final then 2.8 else 1.8,
		if b.final then 0.6 else 0.3
	)
	if b.final then
		SgKit.disc(Fx.feetOf(ctx), "glow", ctx.radius * 1.25, c.GOLD_DEEP, {
			seconds = 0.8,
			from = 0.4,
			grow = 0.2,
			fadeIn = 0.02,
			alpha = 0.25,
			hold = 0.25,
			to = c.EMBER,
		})
	end
end

pieces.titansWrath_furrow = function(ctx: Fx.Ctx)
	local b = blowOf(ctx, ctx.wave)
	local g0, g1 = b.mouth, b.last
	local long = (g1 - g0).Magnitude
	local mid = (g0 + g1) / 2 + UP * 0.4
	local k = if b.final then 1.7 else 1
	local right = b.out:Cross(UP)
	-- the slit: pointed at both ends, dark earth with the heat in it (images: a beam's square ends read as a plank)
	local turn = math.deg(math.atan2(-b.out.X, -b.out.Z))
	local layers: { { tint: Color3, wide: number, long: number, alpha: number } } = {
		{ tint = c.ASH, wide = 11 * k, long = 1.12, alpha = 0.05 },
		{ tint = c.EMBER, wide = 5 * k, long = 1, alpha = 0 },
	}
	for i, layer in layers do
		SgKit.standDisc((g0 + g1) / 2 + UP * (0.12 + 0.05 * i), "spark", layer.wide / 2, layer.tint, {
			normal = UP,
			angle = turn,
			aspect = long * 1.2 * layer.long / layer.wide,
			seconds = if b.final then 1.7 else 0.42,
			from = 0.6,
			grow = if b.final then 0.05 else 0.15,
			alpha = layer.alpha,
			hold = if b.final then 0.35 else 0.6,
			to = if i == 2 then c.FIRE_DEEP else nil,
		})
	end
	for _, way in { -1, 1 } do
		-- a wall of soil to each side of the slit, long sparks low under it
		Fx.spray(
			ctx,
			CFrame.lookAt(mid, mid + right * way + UP * 1.1),
			"smoke",
			c.DUST_DARK,
			if b.final then 34 else 14,
			{
				normal = Enum.NormalId.Front,
				area = V(long * 0.95, 0.3, 0.3),
				spread = 13,
				speed = { 9 * k, 26 * k },
				drag = 4.5,
				life = if b.final then { 0.45, 0.85 } else { 0.35, 0.55 },
				sizeSeq = ns(0, 2 * k, 0.3, 3.4 * k, 1, 4.6 * k),
				alphaSeq = ns(0, 0.05, 0.5, 0.3, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -40, 40 },
				accel = V(0, -8, 0),
				emission = 0,
			}
		)
		Fx.spray(ctx, CFrame.lookAt(mid, mid + right * way + UP * 0.35), "spark", c.SPARK, if b.final then 30 else 14, {
			colorSeq = Fx.cs(c.HOT, c.SPARK, c.EMBER, 0.3),
			normal = Enum.NormalId.Front,
			area = V(long * 0.9, 0.2, 0.2),
			spread = 12,
			speed = { 18 * k, 44 * k },
			drag = 3.5,
			life = { 0.28, 0.5 },
			sizeSeq = ns(0, 1.3 * k, 0.3, 2.6 * k, 1, 0.4),
			alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
			parallel = true,
			squash = -0.5,
			accel = V(0, -24, 0),
		})
	end
	-- the heat under the earth stands up out of the slit
	Fx.flames(ctx, CFrame.lookAt(mid, mid + b.out), c.HEAT, if b.final then 44 else 16, 2.3 * k, {
		area = V(0.5, 0.2, long * 0.92),
		spread = 8,
		speed = { 7 * k, 22 * k },
		drag = 3,
		life = { 0.28, 0.55 },
		emission = 0.5,
	})
	Fx.spray(ctx, CFrame.lookAt(mid, mid + b.out), "debris", c.ROCK, if b.final then 26 else 9, {
		area = V(1, 0.2, long * 0.85),
		spread = 34,
		speed = { 16 * k, 28 * k },
		life = if b.final then { 0.7, 1.1 } else { 0.5, 0.65 },
		size = { 1.2 * k, 0.8 * k },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = V(0, -52, 0),
		emission = 0,
	})
end

pieces.titansWrath_field = function(ctx: Fx.Ctx)
	if ctx.wave < ctx.waves then
		return
	end
	local r = ctx.radius
	local g = Fx.feetOf(ctx)
	SgKit.disc(g, "cracks", r * 1.15, c.ASH, { seconds = 2, from = 0.4, grow = 0.08, fadeIn = 0.02, alpha = 0.15 })
	-- the whole field to its true edge: a wall of dust, light racing along the ground in front of it
	Fx.ring(ctx, g + UP * 0.6, "smoke", c.DUST, 38, r * 4.4, {
		drag = 4,
		spread = 5,
		life = { 0.6, 1.05 },
		sizeSeq = ns(0, 2.6, 0.35, 5, 1, 6.5),
		alphaSeq = ns(0, 0, 0.4, 0.2, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -40, 40 },
		emission = 0,
	})
	Fx.ring(ctx, g + UP * 0.8, "spark", c.GOLD, 32, r * 3.8, {
		colorSeq = Fx.cs(c.GOLD_PALE, c.GOLD, c.EMBER, 0.3),
		drag = 3,
		spread = 4,
		life = { 0.28, 0.4 },
		sizeSeq = ns(0, 2, 0.4, 5, 1, 1.5),
		alphaSeq = ns(0, 0.05, 0.6, 0.25, 1, 1),
		squash = -0.4,
		parallel = true,
	})
	-- and the ground jumps everywhere at once
	Fx.spray(ctx, CFrame.new(g + UP * 0.3), "debris", c.ROCK, 26, {
		area = V(r * 1.5, 0.2, r * 1.5),
		spread = 12,
		speed = { 14, 30 },
		life = { 0.7, 1.15 },
		size = { 1.5, 1 },
		rot = { 0, 360 },
		rotSpeed = { -260, 260 },
		accel = V(0, -50, 0),
		emission = 0,
	})
end

pieces.titansWrath_cool = function(ctx: Fx.Ctx)
	if ctx.wave < ctx.waves then
		return
	end
	local b = blowOf(ctx, ctx.wave)
	local mid = (b.mouth + b.last) / 2
	SgKit.after(0.4, function()
		Fx.spray(ctx, CFrame.lookAt(mid + UP * 3, mid + UP * 3 + b.out), "glow", c.EMBER, 26, {
			area = V(11, 5, 15),
			spread = 180,
			speed = { 0, 1 },
			life = { 0.9, 1.5 },
			sizeSeq = ns(0, 0.8, 0.7, 0.55, 1, 0),
			alphaSeq = ns(0, 1, 0.12, 0.1, 1, 0.8),
			to = c.FIRE_DEEP,
			accel = V(0, -2.6, 0),
			emission = 0.8,
		})
		Fx.smoke(ctx, CFrame.lookAt(mid + UP * 0.6, mid + UP * 0.6 + b.out), c.ASH, 12, 2.4, { area = V(1, 0.4, 11) })
	end)
end

return { pieces = pieces }
