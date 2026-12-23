--!strict
-- Blizzard's pieces (Data/SkillFx/blizzard). The motion: three gusts, each wider: a sway left (0.15), carried far to the right
-- (0.38), the gale to the left at the hit (0.55, wave 1), over the head to the right (0.82). The waves go on in turns.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local SWEEP = 0.52 -- seconds a gust takes to cross the circle
local LIGHT = Color3.fromHex("#C4ECFF")
local SHADE = Color3.fromHex("#2F78C4")
local DRIFT = Color3.fromHex("#8FB8D8") -- snow in shadow
local SNOW = Color3.fromHex("#E6F5FF")

local function sizes(ctx: Fx.Ctx): (Vector3, number, number, number)
	return SgKit.ground(ctx.at or ctx.aim or Vector3.zero),
		math.clamp(ctx.radius, 6, 20),
		math.max(1, ctx.waves),
		tonumber(ctx.skill.interval) or 0.75
end

-- The wave at which the wind stops and everything freezes.
local function stillWave(ctx: Fx.Ctx): number
	return tonumber(ctx.skill.freezeWave) or 5
end

-- Odd waves blow to the left, even ones to the right.
local function windOf(ctx: Fx.Ctx, wave: number): Vector3
	local look = Fx.look(ctx)
	-- slanting away from the caster: the camera behind him sees the whole front, not only its end
	return (look:Cross(UP).Unit * (if wave % 2 == 1 then -1 else 1) + look * 0.7).Unit
end

-- Where a gust starts: just outside the upwind edge, looking down the wind.
local function gustFrame(g: Vector3, r: number, dir: Vector3, high: number): CFrame
	local from = g - dir * r * 1.05 + UP * high
	return CFrame.lookAt(from, from + dir)
end

pieces.blizzard_sway = function(ctx: Fx.Ctx)
	local right = Fx.look(ctx):Cross(UP).Unit
	local feet = Fx.point(ctx, "chest")
	local function puff(dir: Vector3, reach: number, n: number)
		local p = feet()
		if not p then
			return
		end
		local from = p - dir * reach * 0.6
		Fx.spray(ctx, CFrame.lookAt(from, from + dir), "smoke", SNOW, n, {
			area = V(reach * 0.7, 3.4, 0.6),
			normal = Enum.NormalId.Front,
			spread = 5,
			speed = { reach * 5, reach * 7 },
			drag = 2,
			life = { 0.24, 0.36 },
			sizeSeq = ns(0, reach * 0.2, 1, reach * 0.55),
			alphaSeq = ns(0, 0.4, 0.5, 0.6, 1, 1),
			rot = { 0, 360 },
			emission = 0.25,
		})
		Fx.spray(ctx, CFrame.lookAt(from, from + dir), "snowflake", c.ICE_WHITE, n + 4, {
			area = V(reach * 0.7, 4, 0.6),
			normal = Enum.NormalId.Front,
			spread = 7,
			speed = { reach * 5, reach * 8 },
			drag = 2,
			life = { 0.24, 0.4 },
			size = { 1.5, 0.8 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0.55,
		})
	end
	SgKit.after(0.1, function()
		puff(-right, 4, 8)
	end)
	SgKit.after(0.26, function()
		puff(right, 8, 14)
	end)
	-- over the target the wind already drives the snow the same way; the wall of the storm banks up on the right
	local aim = ctx.aim
	if not aim then
		return
	end
	local g, r = SgKit.ground(aim), math.clamp(ctx.radius, 6, 20)
	SgKit.after(0.14, function()
		local at = CFrame.lookAt(g + UP * 3.5 - right * r * 0.7, g + UP * 3.5)
		Fx.stream(
			ctx,
			function(): CFrame?
				return if Fx.cut(ctx) then nil else at
			end,
			"snowflake",
			c.ICE_WHITE,
			70,
			math.max(0.05, ctx.seconds - 0.3),
			{
				area = V(r * 1.6, 6, 3),
				normal = Enum.NormalId.Front,
				spread = 3,
				speed = { r * 3, r * 4 },
				life = { 0.3, 0.42 },
				size = { 1.4, 0.9 },
				rot = { 0, 360 },
				emission = 0.5,
			}
		)
		local bank = gustFrame(g, r, -right, 3.6)
		Fx.stream(
			ctx,
			function(): CFrame?
				return if Fx.cut(ctx) then nil else bank
			end,
			"smoke",
			SNOW,
			60,
			math.max(0.05, ctx.seconds - 0.2),
			{
				area = V(r * 1.7, 6, 2),
				speed = { 0.2, 1 },
				life = { 0.3, 0.4 },
				sizeSeq = ns(0, r * 0.25, 1, r * 0.5),
				alphaSeq = ns(0, 1, 0.4, 0.35, 0.8, 0.4, 1, 1),
				rot = { 0, 360 },
				emission = 0.25,
			}
		)
	end)
end

pieces.blizzard_flare = function(ctx: Fx.Ctx)
	local g, r = sizes(ctx)
	local still = ctx.wave == stillWave(ctx)
	Fx.light(ctx, g + UP * 5, c.ICE, r * 2.6, if still then 2.6 elseif ctx.wave == 1 then 1.8 else 1.1, 0.4)
	Fx.spray(ctx, g + UP * 1.4, "hitStar", c.ICE_WHITE, if still then 12 else 6, {
		area = V(r * 1.4, 1, r * 1.4),
		speed = { 0, 0 },
		life = { 0.07, 0.12 },
		size = { 2.2, 3.4 },
		alpha = { 0.05, 0.6 },
		rot = { 0, 360 },
	})
end

-- Seconds the ice of the freezing wave stands: until the next gust takes it down.
local function standing(ctx: Fx.Ctx): number
	return if ctx.wave < ctx.waves then (tonumber(ctx.skill.interval) or 0.75) + 0.02 else 1.2
end

local function finsOf(ctx: Fx.Ctx, g: Vector3, r: number)
	local stand = standing(ctx)
	local blew = -windOf(ctx, ctx.wave)
	local across = blew:Cross(UP).Unit
	-- fins of ice, all swept one way: { along the wind, across it, length, width }
	local fins = {
		{ 0.5, -0.45, 11, 4.2 },
		{ -0.35, 0.5, 9.5, 3.6 },
		{ 0.05, 0.02, 14, 5 },
	}
	for i, s in fins do
		if ctx.simple and i == 2 then
			continue
		end
		local base = g + (blew * s[1] + across * s[2]) * r - UP * 0.4
		local dir = (UP + blew * 0.75).Unit
		local side = SgKit.viewRight(blew)
		side = side - dir * side:Dot(dir)
		side = if side.Magnitude > 0.1 then side.Unit else across
		for _, f in { -1, 1 } do
			SgKit.spike(
				base + side * f * s[4] * 0.22,
				dir - side * f * s[4] * 0.22 / s[3],
				s[3],
				s[4] * 0.62,
				if f < 0 then LIGHT else SHADE,
				{ grow = 0.06, seconds = stand - 0.13, hold = 0.98, emission = if f < 0 then 0.4 else 0.2 }
			)
		end
	end
end

pieces.blizzard_gust = function(ctx: Fx.Ctx)
	local g, r, waves, interval = sizes(ctx)
	local wave = ctx.wave
	if wave == stillWave(ctx) then
		-- no wind: the ice stands up instead
		SgKit.after(0.1, function()
			finsOf(ctx, g, r)
		end)
		return
	end
	local dir = windOf(ctx, wave)
	local last = wave == waves
	local strong = wave > stillWave(ctx) or last
	local k = if last then 1.5 elseif strong then 1.2 else 1 -- how much greater this gust is
	local speed = r * 1.75 / SWEEP
	local across = dir:Cross(UP).Unit
	-- the front as wide as the circle, already over its edge: a blue mass low down...
	local function front(high: number, ahead: number): CFrame
		return gustFrame(g + dir * (r * 0.18 + ahead), r, dir, high)
	end
	-- (the wall itself: one unbroken curtain of snow from edge to edge, blue below, white where it breaks over)
	local run = 0
	SgKit.over(SWEEP * 1.2, function(_u: number, t: number): boolean?
		run = t
		return nil
	end)
	local function curtain(high: number, ahead: number): (u: number) -> Vector3?
		return function(u: number): Vector3?
			local x = math.min(-0.82 + 1.72 * run / SWEEP, 0.9) * r
			local half = math.sqrt(r * r - x * x * 0.9)
			local v = u * 2 - 1
			return g + dir * (x + ahead - 2.4 * v * v) + across * v * half + UP * high
		end
	end
	for i = 1, if ctx.simple then 1 else 3 do
		SgKit.beam(
			Vector3.zero,
			Vector3.zero,
			"trailSoft",
			if i == 1 then DRIFT elseif i == 2 then DRIFT:Lerp(SNOW, 0.6) else SNOW,
			{
				width = (if i == 1 then 6 elseif i == 2 then 5 else 3.2) * k,
				seconds = SWEEP * 1.12,
				alphaSeq = if i == 1
					then ns(0, 1, 0.08, 0.1, 0.92, 0.1, 1, 1)
					else ns(0, 1, 0.14, 0.2, 0.86, 0.2, 1, 1),
				emission = if i == 1 then 0.05 else 0.25,
				brightness = 1.05,
				path = {
					fn = curtain((if i == 1 then 2.4 elseif i == 2 then 3.8 else 5.2) * k, 0.5 * i),
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			}
		)
	end
	Fx.spray(ctx, front(2.1 * k, 0), "smoke", DRIFT, if strong then 56 else 48, {
		area = V(r * 1.75, 3 * k, 4),
		normal = Enum.NormalId.Front,
		spread = 2,
		speed = { speed * 0.8, speed },
		life = { SWEEP * 0.85, SWEEP * 1.15 },
		sizeSeq = ns(0, r * 0.4 * k, 1, r * 0.55 * k),
		alphaSeq = ns(0, 0.05, 0.7, 0.2, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -50, 50 },
		emission = 0.05,
		zOffset = -1,
	})
	-- ...and a white crest breaking over it
	Fx.spray(ctx, front(4.6 * k, 1), "smoke", SNOW, if strong then 52 else 44, {
		area = V(r * 1.8, 2.2 * k, 3),
		normal = Enum.NormalId.Front,
		spread = 3,
		speed = { speed * 0.88, speed * 1.06 },
		accel = V(0, -8, 0),
		life = { SWEEP * 0.75, SWEEP * 1.05 },
		sizeSeq = ns(0, r * 0.3 * k, 0.6, r * 0.42 * k, 1, r * 0.5 * k),
		alphaSeq = ns(0, 0.35, 0.65, 0.4, 1, 1),
		colorSeq = Fx.cs(SNOW, SNOW, DRIFT, 0.4),
		rot = { 0, 360 },
		rotSpeed = { -120, 120 },
		emission = 0.12,
	})
	-- snow driven level with the wind, long streaks
	Fx.spray(ctx, front(3.6 * k, -r * 0.2), "spark", c.ICE_WHITE, if strong then 32 else 26, {
		area = V(r * 1.8, 6.5 * k, r * 0.7),
		normal = Enum.NormalId.Front,
		spread = 2,
		speed = { speed * 0.95, speed * 1.35 },
		life = { SWEEP * 0.8, SWEEP * 1.2 },
		sizeSeq = ns(0, 2.4, 0.4, 4.6, 1, 2),
		alphaSeq = ns(0, 0.1, 0.7, 0.2, 1, 1),
		parallel = true,
		squash = -0.4,
		emission = 0.5,
	})
	-- flakes over the whole circle: they go on blowing after the front, until the next one
	local over = CFrame.lookAt(g + UP * 4.5 - dir * r * 0.4, g + UP * 4.5)
	Fx.stream(
		ctx,
		function(): CFrame?
			return over
		end,
		"snowflake",
		c.ICE_WHITE,
		85,
		if last then SWEEP else interval - 0.2,
		{
			area = V(r * 1.7, 7 * k, r * 1.3),
			normal = Enum.NormalId.Front,
			spread = 4,
			speed = { speed * 0.4, speed * 0.7 },
			life = { 0.35, 0.5 },
			size = { 1.3, 1 },
			alphaSeq = ns(0, 0.5, 0.1, 0, 0.8, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.55,
		}
	)
	-- splinters of ice in it
	Fx.spray(ctx, front(3 * k, 0), "iceShard", LIGHT, if strong then 16 else 9, {
		colorSeq = ColorSequence.new(LIGHT, c.ICE),
		area = V(r * 1.5, 5, 6),
		normal = Enum.NormalId.Front,
		spread = 4,
		speed = { speed * 0.9, speed * 1.2 },
		life = { SWEEP * 0.8, SWEEP },
		size = { 1.8, 1.4 },
		parallel = true,
		emission = 0.3,
	})
	-- two bands of wind slanting down through it, sharp at both ends; { across, height, width, seconds later }
	local bands = { { -0.4, 5.4, 2.6, 0.02 }, { 0.45, 7.4, 2.6, 0.04 } }
	for i, b in bands do
		if ctx.simple and i > 1 then
			continue
		end
		local chord = r * math.sqrt(1 - b[1] * b[1])
		local mid = g + across * b[1] * r
		local top = b[2] * (0.5 + 0.5 * k)
		local head = 0
		SgKit.over(SWEEP * 1.5, function(_u: number, t: number): boolean?
			head = (t + 0.08 - b[4]) / SWEEP
			return nil
		end)
		-- it comes in high, dips, and lifts off the ground again at the far edge; v = 0 its front, 1 its end
		local function gust(v: number): Vector3?
			local u = math.clamp(head * 1.1 - 0.6 * v, 0, 1)
			local h = top * (1 - 0.72 * math.sin(math.min(1, u * 1.25) * math.pi / 2) ^ 2) + 1.6 * u * u
			return mid + dir * chord * (2 * u - 1) + UP * h + across * math.sin(u * math.pi) * 1.4
		end
		SgKit.beam(mid, mid + dir, "trailSoft", c.ICE_WHITE, {
			width = b[3] * k,
			width1 = b[3] * k * 1.3,
			seconds = SWEEP * 1.3,
			alphaSeq = ns(0, 1, 0.12, 0.1, 0.5, 0.25, 1, 1),
			emission = 0.45,
			brightness = 1.15,
			path = { fn = gust, u0 = 0, u1 = 1, grow = 0 },
		})
	end
	-- the snow heaps up where the wind leaves
	SgKit.after(SWEEP * 0.8, function()
		Fx.spray(ctx, gustFrame(g, -r * 0.88, dir, 1), "smoke", SNOW, 12, {
			area = V(r * 1.3, 1, 1.5),
			speed = { 3, 9 },
			spread = 40,
			accel = V(0, -8, 0),
			life = { 0.4, 0.7 },
			sizeSeq = ns(0, r * 0.18, 1, r * 0.4),
			alphaSeq = ns(0, 0.2, 0.5, 0.45, 1, 1),
			rot = { 0, 360 },
			to = DRIFT,
			emission = 0.15,
		})
	end)
end

pieces.blizzard_ground = function(ctx: Fx.Ctx)
	local g, r, waves, interval = sizes(ctx)
	local all = (waves - 1) * interval + 1.8
	-- the ground whitens, a bank of snow lies on the true edge
	SgKit.disc(
		g,
		"glow",
		r * 1.25,
		SNOW,
		{ seconds = all, from = 0.5, grow = 0.3, fadeIn = 0.3, alpha = 0.3, hold = 0.85 }
	)
	SgKit.disc(
		g,
		"dustRing",
		r,
		SNOW,
		{ seconds = all, fadeIn = 0.35, alpha = 0.1, hold = 0.85, edge = true, lift = 0.12 }
	)
	-- the storm goes round over the circle from the first gust to the last, and hangs still with the freezing wave
	local calm = (stillWave(ctx) - 1) * interval
	local angle, before = 0, 0
	SgKit.over(all, function(_u: number, t: number): boolean?
		local still = waves >= stillWave(ctx) and t > calm and t < calm + interval
		angle += (t - before) * (if still then 0.35 else 4.4)
		before = t
		return nil
	end)
	local function round(phase: number, share: number, high: number): SgKit.Follow
		return function(): CFrame?
			local a = angle + phase
			local out = V(math.cos(a), 0, math.sin(a))
			return CFrame.lookAt(g + out * r * share + UP * high, g + out * r * share + UP * high + V(-out.Z, 0, out.X))
		end
	end
	Fx.stream(ctx, round(0, 0.8, 1.8), "smoke", SNOW, 78, all - 0.9, {
		area = V(r * 0.3, 2.4, r * 0.5),
		normal = Enum.NormalId.Front,
		spread = 8,
		speed = { r * 0.8, r * 1.6 },
		life = { 0.6, 0.95 },
		sizeSeq = ns(0, r * 0.24, 1, r * 0.5),
		alphaSeq = ns(0, 1, 0.15, 0.15, 0.6, 0.3, 1, 1),
		colorSeq = Fx.cs(SNOW, SNOW, DRIFT, 0.4),
		rot = { 0, 360 },
		rotSpeed = { -60, 60 },
		emission = 0.12,
	})
	for i = 1, if ctx.simple then 1 else 2 do
		local high = if i == 1 then 2.2 else 4.6
		local share = if i == 1 then 0.92 else 0.66
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if i == 1 then DRIFT else SNOW, {
			width = 4,
			width1 = 1,
			seconds = all - 0.5,
			hold = 0.9,
			alphaSeq = ns(0, 1, 0.2, 0.05, 0.6, 0.2, 1, 1),
			emission = 0.3,
			brightness = 1.05,
			path = {
				fn = function(u: number): Vector3?
					local a = angle + i * math.pi - u * 2.3
					return g + V(math.cos(a) * r * share, high + 1.4 * u, math.sin(a) * r * share)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
end

-- The wind breaks off: the snow hangs in the air and the ice stands up the way the last gust blew; the next one breaks it.
pieces.blizzard_still = function(ctx: Fx.Ctx)
	if ctx.wave ~= stillWave(ctx) then
		return
	end
	local g, r = sizes(ctx)
	local stand = standing(ctx)
	local blew = -windOf(ctx, ctx.wave)
	Fx.spray(ctx, g + UP * 5, "snowflake", c.ICE_WHITE, 44, {
		area = V(r * 1.8, 9, r * 1.8),
		speed = { 0, 0.15 },
		life = { stand * 0.95, stand },
		size = { 1.3, 1.3 },
		alphaSeq = ns(0, 0, 0.9, 0.05, 1, 1),
		rot = { 0, 360 },
		emission = 0.6,
	})
	SgKit.after(0.1, function()
		SgKit.disc(g, "snowflake", r, LIGHT, {
			seconds = stand + 0.4,
			from = 0.3,
			grow = 0.08,
			fadeIn = 0.02,
			alpha = 0,
			hold = 0.7,
			lift = 0.18,
		})
		local lean = if blew:Dot(SgKit.viewRight(blew)) > 0 then 36 else -36
		Fx.spray(ctx, g + UP * 1.3, "iceShard", LIGHT, 30, {
			colorSeq = ColorSequence.new(LIGHT, c.ICE),
			area = V(r * 1.8, 0.1, r * 1.8),
			shape = "disc",
			speed = { 0, 0.05 },
			life = { stand - 0.15, stand - 0.1 },
			sizeSeq = ns(0, 0.5, 0.08, 4.2, 1, 4.2),
			alphaSeq = ns(0, 0, 0.96, 0.05, 1, 1),
			rot = { lean - 12, lean + 12 },
			emission = 0.3,
		})
		Fx.ring(ctx, g + UP * 0.8, "smoke", SNOW, 26, r * 3, {
			drag = 3,
			life = { 0.4, 0.65 },
			sizeSeq = ns(0, r * 0.12, 1, r * 0.36),
			alphaSeq = ns(0, 0.2, 0.5, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0.2,
		})
	end)
	SgKit.after(stand, function()
		-- the next gust (the other way) takes them down
		local on = -blew
		Fx.spray(ctx, g + UP * 3, "iceShard", LIGHT, 30, {
			colorSeq = Fx.cs(c.ICE_WHITE, c.ICE, c.ICE_DEEP),
			area = V(r * 1.4, 5, r * 1.4),
			dir = on + UP * 0.5,
			spread = 30,
			speed = { 18, 42 },
			accel = V(0, -44, 0),
			life = { 0.5, 0.9 },
			sizeSeq = ns(0, 3.2, 0.7, 2.4, 1, 1),
			alphaSeq = ns(0, 0, 0.75, 0.05, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0.3,
		})
	end)
end

pieces.blizzard_settle = function(ctx: Fx.Ctx)
	if ctx.wave < ctx.waves then
		return
	end
	local g, r = sizes(ctx)
	-- the last gust leaves drifts lying on the true edge: blue in their shadow, white on top
	SgKit.after(SWEEP * 0.75, function()
		for i, tint in { DRIFT, c.ICE_WHITE } do
			Fx.spray(ctx, g + UP * (if i == 1 then 0.7 else 1.6), "smoke", tint, if i == 1 then 44 else 34, {
				area = V(r * 1.88, 0.1, r * 1.88),
				shape = "disc",
				surface = true,
				speed = { 0, 0.15 },
				life = { 1.8, 2.1 },
				sizeSeq = ns(
					0,
					r * 0.12,
					0.12,
					r * (if i == 1 then 0.42 else 0.27),
					1,
					r * (if i == 1 then 0.36 else 0.2)
				),
				alphaSeq = ns(0, 0.6, 0.1, 0.05, 0.75, 0.15, 1, 1),
				rot = { 0, 360 },
				zOffset = if i == 1 then -0.5 else 0.3,
				emission = if i == 1 then 0.05 else 0.3,
			})
		end
	end)
	SgKit.after(SWEEP, function()
		-- silence: the last flakes come straight down
		Fx.spray(ctx, g + UP * 7, "snowflake", c.ICE_WHITE, 34, {
			area = V(r * 1.7, 5, r * 1.7),
			dir = -UP,
			spread = 5,
			speed = { 3, 6 },
			life = { 1.1, 1.9 },
			size = { 1.4, 1 },
			alphaSeq = ns(0, 1, 0.1, 0.05, 0.8, 0.2, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -60, 60 },
			emission = 0.5,
		})
	end)
end

return { pieces = pieces }
