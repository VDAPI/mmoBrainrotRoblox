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

local SWEEP = 0.42 -- seconds a gust takes to cross the circle
local LIGHT = Color3.fromHex("#C4ECFF")
local SHADE = Color3.fromHex("#2F78C4")
local DRIFT = Color3.fromHex("#9FC6E4") -- snow in shadow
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
	return Fx.look(ctx):Cross(UP).Unit * (if wave % 2 == 1 then -1 else 1)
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
	local g, r, waves = sizes(ctx)
	local wave = ctx.wave
	if wave == stillWave(ctx) then
		-- no wind: the ice stands up instead
		SgKit.after(0.1, function()
			finsOf(ctx, g, r)
		end)
		return
	end
	local dir = windOf(ctx, wave)
	local strong = wave > stillWave(ctx) or wave == waves
	local speed = r * 2.1 / SWEEP
	local bulk = if ctx.simple then 1.3 else 1
	-- a white wall as wide as the circle crosses it
	Fx.spray(ctx, gustFrame(g, r, dir, 3.4), "smoke", SNOW, if strong then 64 else 52, {
		area = V(r * 1.75, if strong then 7 else 5.5, 4),
		normal = Enum.NormalId.Front,
		spread = 2,
		speed = { speed * 0.82, speed * 1.02 },
		life = { SWEEP * 0.85, SWEEP * 1.1 },
		sizeSeq = ns(0, r * 0.42 * bulk, 1, r * 0.62 * bulk),
		alphaSeq = ns(0, 0, 0.75, 0.2, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -50, 50 },
		to = DRIFT,
		emission = 0.12,
	})
	Fx.spray(ctx, gustFrame(g, r, dir, 4), "snowflake", c.ICE_WHITE, if strong then 46 else 36, {
		area = V(r * 1.8, 8, 7),
		normal = Enum.NormalId.Front,
		spread = 4,
		speed = { speed * 0.75, speed * 1.15 },
		life = { SWEEP * 0.9, SWEEP * 1.3 },
		size = { 1.3, 0.9 },
		alphaSeq = ns(0, 0, 0.8, 0.1, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0.55,
	})
	-- splinters of ice in it
	Fx.spray(ctx, gustFrame(g, r, dir, 3), "iceShard", LIGHT, if strong then 16 else 9, {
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
	-- level bands of driven snow, each ending on the circle's edge
	local across = dir:Cross(UP).Unit
	local head = 0
	SgKit.over(SWEEP + 0.12, function(_u: number, t: number): boolean?
		head = t
		return nil
	end)
	local bands = { { -0.62, 1.6, 1.6 }, { -0.18, 5.2, 2.2 }, { 0.26, 3, 1.9 }, { 0.68, 6.2, 1.5 } }
	for i, s in bands do
		if ctx.simple and i > 2 then
			continue
		end
		local chord = r * math.sqrt(1 - s[1] * s[1])
		local mid = g + across * s[1] * r + UP * s[2]
		SgKit.beam(mid - dir * chord, mid, "trailSoft", SNOW, {
			width = s[3] * 1.1,
			width1 = s[3] * 2.2,
			seconds = SWEEP + 0.1,
			hold = 0.7,
			alpha = 0.1,
			ends = 0.3,
			emission = 0.4,
			brightness = 1.1,
			follow = function(): (Vector3?, Vector3?)
				local front = math.min(-chord + (head + 0.05) / SWEEP * chord * 2.1, chord)
				local back = math.max(front - chord * 1.2, -chord)
				if head > SWEEP * 0.9 then
					back = math.min(chord - 0.2, back + (head - SWEEP * 0.9) * 60)
				end
				-- (trailSoft is bright at its start: the front of the band)
				return mid + dir * front, mid + dir * back
			end,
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
			emission = 0.2,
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
	Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.5), "smoke", SNOW, 26, math.max(0.2, all - 1.4), {
		area = V(r * 1.9, 0.1, r * 1.9),
		shape = "disc",
		speed = { 0, 0.4 },
		life = { 0.9, 1.4 },
		sizeSeq = ns(0, r * 0.2, 1, r * 0.34),
		alphaSeq = ns(0, 1, 0.3, 0.5, 0.7, 0.55, 1, 1),
		rot = { 0, 360 },
		emission = 0.15,
	})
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
