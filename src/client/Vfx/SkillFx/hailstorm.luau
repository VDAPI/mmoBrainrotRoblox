--!strict
-- Hailstorm's pieces (Data/SkillFx/hailstorm). The motion: the left hand closes on a handful of hail up in the sky (0.26) and
-- slams it down (0.42, wave 1); the weapon pecks to the right (0.92, wave 2) and goes home. The third wave needs no
-- hand: the cloud itself comes down.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local HEIGHT = 11.5 -- studs from the ground to the cloud
local FALL = 0.28 -- seconds a lump falls: it starts this long before its damage
local LUMP = c.ICE:Lerp(c.ICE_WHITE, 0.55)
local CLOUD = c.STEEL_DARK

local function ground(at: Vector3?): Vector3
	return SgKit.ground(at or Vector3.zero)
end

local function reach(ctx: Fx.Ctx): number
	return math.clamp(ctx.radius, 3, 14)
end

local function hits(ctx: Fx.Ctx): (number, number)
	return tonumber(ctx.skill.hits) or 3, tonumber(ctx.skill.interval) or 0.5
end

-- Fewer lumps (low graphics, far away) are bigger ones: the hail still fills the circle.
local function heft(ctx: Fx.Ctx): number
	return if ctx.simple then 1.45 else 1
end

-- The way wave `wave` falls: from the left (the hand), from the right (the weapon), the last straight down.
local function slant(ctx: Fx.Ctx, wave: number): Vector3
	if wave >= hits(ctx) then
		return -UP
	end
	local right = Fx.look(ctx):Cross(UP)
	return (-UP + right * (if wave % 2 == 1 then 0.42 else -0.42)).Unit
end

-- The great lumps of a wave: each falls to a place of its own dragging a white tail; a third of the circle apart, so that
-- they never land in one heap.
local function boulders(ctx: Fx.Ctx, g: Vector3, wave: number)
	local r = reach(ctx)
	local big = wave >= hits(ctx)
	local dir = slant(ctx, wave)
	local n = if big then 5 else 4
	if ctx.simple then
		n = 3
	end
	local turn = SgKit.rng:NextNumber(0, math.pi * 2)
	for i = 1, n do
		local a = turn + i / n * math.pi * 2
		local out = if big and i == 1 then 0.1 else SgKit.rng:NextNumber(0.4, 0.78)
		local to = g + V(math.cos(a), 0, math.sin(a)) * r * out + UP * 0.9
		local from = to - dir * (HEIGHT / math.abs(dir.Y))
		local size = (if big then 4.2 else 3.4) * SgKit.rng:NextNumber(0.85, 1.15)
		local speed = (to - from).Magnitude / FALL
		Fx.spray(ctx, from, "debris", LUMP, 1, {
			dir = dir,
			spread = 0,
			speed = { speed, speed },
			-- (it lies a moment where it struck: the bounce hides the change)
			life = { FALL + 0.02, FALL + 0.02 },
			size = { size * 0.8, size },
			alpha = { 0, 0 },
			rot = { 0, 360 },
			rotSpeed = { -260, 260 },
			emission = 0.3,
			exact = true,
		})
		local now = 0
		SgKit.over(FALL, function(_u: number, t: number): boolean?
			now = t
			return nil
		end)
		SgKit.beam(from, to, "trailSoft", c.ICE:Lerp(c.ICE_WHITE, 0.4), {
			core = true,
			width = size * 0.42,
			width1 = 0.05,
			seconds = FALL + 0.05,
			hold = 0.8,
			alpha = 0.6,
			brightness = 1.1,
			emission = 0.4,
			follow = function(): (Vector3?, Vector3?)
				local head = from + dir * speed * now
				return head, from + dir * speed * math.max(0, now - 0.075) - dir * 0.3
			end,
		})
	end
end

-- A fall over the whole circle: the great lumps, small hail between them with short streaks.
local function fall(ctx: Fx.Ctx, g: Vector3, wave: number)
	boulders(ctx, g, wave)
	local r = reach(ctx)
	local dir = slant(ctx, wave)
	local big = wave >= hits(ctx)
	local bulk = heft(ctx)
	local path = HEIGHT / math.abs(dir.Y)
	local speed = path / FALL
	-- (a Disc's or a box's area turns with the emission frame, so the box is laid level: a frame at the cloud, emitting down)
	local from = CFrame.new(g - dir * path)
	-- the frame's Bottom leans with the slant
	from *= CFrame.fromMatrix(Vector3.zero, (-dir):Cross(Vector3.zAxis).Unit, -dir)
	local area = V(r * 1.45, 1, r * 1.45)
	Fx.spray(ctx, from, "debris", LUMP, if big then 22 else 14, {
		area = area,
		normal = Enum.NormalId.Bottom,
		spread = 2,
		speed = { speed * 0.96, speed * 1.04 },
		life = { FALL, FALL },
		size = if big then { 2.6 * bulk, 2.6 * bulk } else { 1.7 * bulk, 1.7 * bulk },
		alpha = { 0, 0 },
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0.35,
	})
	if not big then
		Fx.spray(ctx, from, "spark", c.ICE_WHITE, 14, {
			area = area,
			normal = Enum.NormalId.Bottom,
			spread = 2,
			speed = { speed * 0.96, speed * 1.04 },
			life = { FALL, FALL },
			size = { 1.8, 1.8 },
			alpha = { 0.6, 0.35 },
			parallel = true,
			squash = -0.8,
		})
	end

	if big then
		-- the cloud itself comes down with it
		Fx.spray(ctx, from, "smoke", CLOUD:Lerp(c.MIST, 0.4), 14, {
			area = area,
			normal = Enum.NormalId.Bottom,
			spread = 4,
			speed = { speed * 0.55, speed * 0.95 },
			life = { FALL * 1.1, FALL * 1.5 },
			sizeSeq = ns(0, r * 0.5, 1, r * 0.3),
			alphaSeq = ns(0, 0.3, 0.7, 0.5, 1, 1),
			rot = { 0, 360 },
			emission = 0.1,
		})
	end
end

pieces.hailstorm_handful = function(ctx: Fx.Ctx)
	SgKit.after(0.1, function()
		Fx.gather(ctx, Fx.follow(ctx, "l"), "debris", LUMP, 1.8, 46, ctx.seconds - 0.2, {
			size = { 0.7, 1 },
			life = { 0.12, 0.18 },
			emission = 0.35,
			rot = { 0, 360 },
		})
	end)
end

pieces.hailstorm_throw = function(ctx: Fx.Ctx)
	local aim = ctx.aim
	if not aim then
		return
	end
	local g, r = ground(aim), reach(ctx)
	Fx.stream(
		ctx,
		function(): CFrame?
			return if Fx.cut(ctx) then nil else CFrame.new(g + UP * HEIGHT)
		end,
		"smoke",
		CLOUD,
		110,
		ctx.seconds,
		{
			shape = "cylinder",
			area = V(r * 2.1, 1.2, r * 2.1),
			speed = { 0.1, 0.4 },
			life = { 0.6, 0.8 },
			sizeSeq = ns(0, r * 0.45, 1, r * 0.95),
			alphaSeq = ns(0, 1, 0.2, 0.05, 0.7, 0.15, 1, 1),
			rot = { 0, 360 },
			emission = 0.1,
		}
	)
	Fx.beat(ctx, FALL, function()
		fall(ctx, g, 1)
	end)
end

pieces.hailstorm_glints = function(ctx: Fx.Ctx)
	local g, r = ground(ctx.at), reach(ctx)
	Fx.spray(ctx, g + UP * 0.6, "hitStar", c.ICE_WHITE, 9, {
		area = V(r * 1.4, 0.2, r * 1.4),
		speed = { 0, 0 },
		life = { 0.06, 0.1 },
		size = { 1.8, 2.4 },
		alpha = { 0, 0.6 },
		rot = { 0, 360 },
	})
	Fx.light(ctx, g + UP * 3, ctx.color, r * 1.8, 1.2, 0.2)
end

pieces.hailstorm_bounce = function(ctx: Fx.Ctx)
	local g, r = ground(ctx.at), reach(ctx)
	local big = ctx.wave >= hits(ctx)
	local bulk = heft(ctx)
	-- one hop, on the way it fell
	local dir = slant(ctx, ctx.wave)
	Fx.spray(ctx, g + UP * 0.4, "debris", LUMP, if big then 30 else 20, {
		area = V(r * 1.45, 0.2, r * 1.45),
		dir = V(dir.X, 0, dir.Z) + UP * 1.1,
		spread = if big then 38 else 20,
		speed = if big then { 12, 22 } else { 10, 15 },
		life = { 0.34, 0.5 },
		sizeSeq = if big then ns(0, 2.4 * bulk, 1, 1.4 * bulk) else ns(0, 1.6 * bulk, 1, 1.1 * bulk),
		alphaSeq = ns(0, 0, 0.8, 0, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -500, 500 },
		accel = V(0, -58, 0),
		emission = 0.35,
	})
	if big or ctx.wave == 1 then
		-- the frost of the first blow, then the burst cloud, rolls to the edge of the circle
		Fx.ring(ctx, g + UP * 0.8, "smoke", if big then c.MIST else c.ICE_WHITE, 20, r * 2.3, {
			sizeSeq = ns(0, r * 0.25, 1, r * 0.42),
			alphaSeq = ns(0, 0.35, 0.5, 0.6, 1, 1),
			life = { 0.5, 0.8 },
			rot = { 0, 360 },
			emission = 0.15,
		})
	end
end

pieces.hailstorm_cloud = function(ctx: Fx.Ctx)
	local g, r = ground(ctx.at), reach(ctx)
	local n, interval = hits(ctx)
	local last = (n - 1) * interval - FALL
	if last <= 0 then
		return
	end
	local top = g + UP * HEIGHT
	Fx.stream(ctx, SgKit.fixedFrame(top), "smoke", CLOUD, 85, math.max(0.05, last - 0.3), {
		shape = "cylinder",
		area = V(r * 2.1, 1.2, r * 2.1),
		speed = { 0.1, 0.4 },
		life = { 0.5, 0.7 },
		sizeSeq = ns(0, r * 0.55, 1, r * 0.95),
		alphaSeq = ns(0, 1, 0.2, 0.05, 0.7, 0.15, 1, 1),
		rot = { 0, 360 },
		emission = 0.1,
	})
	for wave = 2, n do
		SgKit.after((wave - 1) * interval - FALL, function()
			fall(ctx, g, wave)
		end)
	end
end

pieces.hailstorm_white = function(ctx: Fx.Ctx)
	local g, r = ground(ctx.at), reach(ctx)
	-- splinters of the great lumps fly up, over the heads
	Fx.spray(ctx, g + UP * 0.6, "iceShard", c.ICE, if ctx.wave >= hits(ctx) then 18 else 10, {
		colorSeq = Fx.cs(c.ICE_WHITE, c.ICE, c.ICE_DEEP),
		area = V(r * 1.3, 0.2, r * 1.3),
		spread = 26,
		speed = { 12, 23 },
		accel = V(0, -50, 0),
		life = { 0.45, 0.8 },
		size = { 1.5, 0.9 },
		alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0.25,
	})
	SgKit.after(0.3, function()
		Fx.spray(ctx, g + UP * 0.45, "debris", LUMP, 20, {
			area = V(r * 1.45, 0.1, r * 1.45),
			speed = { 0, 0 },
			life = { 0.9, 1.5 },
			sizeSeq = ns(0, 1.7, 0.6, 1.6, 1, 0.4),
			alphaSeq = ns(0, 0.6, 0.1, 0, 0.7, 0.1, 1, 1),
			rot = { 0, 360 },
			emission = 0.3,
		})
	end)
end

return { pieces = pieces }
