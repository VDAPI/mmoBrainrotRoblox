--!strict
-- Purify's pieces (Data/SkillFx/purify). The motion: 0.15 both hands take the hem of a dark shroud low at the left, 0.30
-- (hit) it comes off over the head, 0.45 it is flung down behind the right hip.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

-- Seconds since the call (up to `seconds`), read every frame.
local function timer(seconds: number): () -> number
	local now = 0
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	return function(): number
		return now
	end
end

local PULL = 0.18 -- seconds the shroud takes to be gone
local CLOTH = Color3.fromRGB(59, 49, 80)
local FOLD = Color3.fromRGB(98, 84, 128)
local RAG = Color3.fromRGB(96, 80, 136) -- torn scraps (the texture is gold: this makes it the cloth)
local LIGHT = c.HOLY_CREAM
local GOLD = c.HOLY_PALE

-- The veiled one's feet as a level frame, its right the caster's.
local function stand(ctx: Fx.Ctx): () -> CFrame?
	local model = ctx.target or ctx.caster
	local turn = Fx.body(ctx).Rotation
	return function(): CFrame?
		local f = SgKit.point(model, "feet")
		return if f then turn + f else nil
	end
end

pieces.purify_shroud = function(ctx: Fx.Ctx)
	local feet = stand(ctx)
	local live = math.max(0.1, ctx.seconds - 0.02)
	local start = math.min(0.08, live * 0.3)
	SgKit.after(start, function()
		local span = live - start
		local function where(): CFrame?
			return if Fx.cut(ctx) then nil else feet()
		end
		-- a hooded cloth over the whole body: folds from the crown to the ground
		local lists = {}
		for i = 0, 5 do
			local a = i / 6 * math.pi * 2 + 0.3
			local x, z = math.cos(a), math.sin(a)
			lists[i + 1] = {
				V(-x * 0.8, 6.3, -z * 0.8),
				V(x * 1.2, 6, z * 1.1),
				V(x * 1.7, 3.6, z * 1.4),
				V(x * 2.2, 0.1, z * 1.9),
			}
		end
		SgKit.shell(where, lists, CLOTH, {
			width = 1.7,
			seconds = span,
			grow = 0.12,
			hold = 1,
			alpha = 0.25,
			emission = 0,
			brightness = 1,
			simple = ctx.simple,
		})
		Fx.stream(
			ctx,
			function(): CFrame?
				local f = where()
				return if f then f * CFrame.new(0, 3, 0) else nil
			end,
			"smoke",
			CLOTH,
			60,
			span - 0.04,
			{
				area = V(2.6, 5, 2.6),
				speed = { 0, 0.8 },
				life = { 0.16, 0.26 },
				size = { 2, 2.8 },
				alpha = { 0.4, 1 },
				rot = { 0, 360 },
				emission = 0,
			}
		)
		local hands = Fx.follow(ctx, "both")
		Fx.stream(ctx, hands, "smoke", CLOTH, 45, span, {
			speed = { 0, 1 },
			life = { 0.14, 0.24 },
			size = { 1.3, 1.9 },
			alpha = { 0.35, 1 },
			rot = { 0, 360 },
			emission = 0,
		})
		-- the seam lights up just before it gives
		Fx.beat(ctx, 0.08, function()
			Fx.stream(ctx, hands, "spark", GOLD, 110, 0.06, {
				speed = { 1, 6 },
				life = { 0.1, 0.18 },
				size = { 1.6, 0.4 },
			})
		end)
	end)
end

pieces.purify_pull = function(ctx: Fx.Ctx)
	local f = stand(ctx)()
	if not f then
		return
	end
	local base = f
	-- from the left knee up over the head and down to the right, far from the body: three widths of cloth, a bright hem
	local function strip(lag: number, out: number): (u: number) -> Vector3
		local line = SgKit.curve({
			V(-2.3 - out * 0.3, 0.8 + lag, -0.8),
			V(-2.5 - out * 0.4, 4 + lag * 0.4, -0.7),
			V(-0.6, 7.1 + out, 0),
			V(3.2 + out * 0.7, 7.4 + out, 0.6),
			V(6.8 + out, 4.4 + out * 0.4, 1.4),
		})
		return function(u: number): Vector3
			return base:PointToWorldSpace(line(u))
		end
	end
	local strips = {
		{ lag = 0, out = 0, width = 2.1, color = CLOTH, delay = 0 },
		{ lag = 1.2, out = 1.1, width = 1.6, color = FOLD, delay = 0.03 },
		{ lag = 2.2, out = -0.9, width = 1.5, color = CLOTH, delay = 0.05 },
	}
	for i, s in strips do
		if ctx.simple and i > 1 then
			continue
		end
		SgKit.after(s.delay, function()
			SgKit.ribbon(strip(s.lag, s.out), PULL, s.color, {
				beams = 1,
				band = 0.08,
				width = s.width,
				life = 0.26,
				to = CLOTH,
				emission = 0,
				white = 0,
				brightness = 1,
				head = 0.25,
			})
		end)
	end
	-- the golden seam runs before the cloth, two halves drawn out to points
	local seam = strip(0.4, 1.9)
	local ran = timer(PULL + 0.2)
	local function thread(v: number): Vector3?
		local from, to = math.clamp((ran() - 0.1) / PULL, 0, 1), math.clamp((ran() + 0.03) / PULL, 0, 1)
		return seam(from + (to - from) * v)
	end
	for half = 0, 1 do
		SgKit.beam(base.Position, base.Position + UP, "trailSoft", GOLD, {
			core = true,
			width = if half == 0 then 0.02 else 0.5,
			width1 = if half == 0 then 0.5 else 0.02,
			seconds = PULL + 0.16,
			hold = 0.8,
			alpha = 0.05,
			emission = 0.7,
			brightness = 1.3,
			path = { fn = thread, u0 = half * 0.5, u1 = half * 0.5 + 0.5, grow = 0 },
		})
	end
	-- it tears on the way: smoke and scraps along the course
	local now = timer(PULL + 0.08)
	local course = strip(0.6, 0.4)
	local function front(): CFrame?
		return CFrame.new(course(math.clamp(now() / PULL, 0, 1)))
	end
	Fx.stream(ctx, front, "smoke", CLOTH, 130, PULL + 0.06, {
		area = Vector3.one * 1.6,
		speed = { 1, 5 },
		life = { 0.4, 0.75 },
		sizeSeq = ns(0, 1.6, 0.4, 2.5, 1, 1),
		alphaSeq = ns(0, 0.25, 0.4, 0.45, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -90, 90 },
		accel = V(0, -7, 0),
		emission = 0,
	})
	Fx.stream(ctx, front, "foilOne", RAG, 90, PULL + 0.06, {
		area = Vector3.one * 1.4,
		speed = { 4, 12 },
		life = { 0.5, 0.9 },
		size = { 1.7, 0.9 },
		alphaSeq = ns(0, 0, 0.6, 0.2, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		drag = 2,
		accel = V(0, -14, 0),
		emission = 0,
	})
end

pieces.purify_clean = function(ctx: Fx.Ctx)
	local feet = stand(ctx)
	local f = feet()
	if not f then
		return
	end
	local at = f.Position
	Fx.pop(ctx, at + UP * 3.4, "rays", LIGHT, 8.5, 0.1, { emission = 0.7 })
	Fx.light(ctx, at + UP * 4, LIGHT, 20, 1.9, 0.6)
	-- light runs up the body as the cloth leaves it
	Fx.stream(
		ctx,
		function(): CFrame?
			local g = feet()
			return if g then g * CFrame.new(0, 3, 0) else nil
		end,
		"glow",
		LIGHT,
		30,
		0.45,
		{
			speed = { 0, 0 },
			life = { 0.16, 0.24 },
			size = { 6, 7 },
			alpha = { 0.55, 1 },
			locked = true,
			emission = 0.5,
		}
	)
	SgKit.disc(at, "ring", 5, LIGHT, {
		seconds = 0.6,
		from = 0.15,
		grow = 0.6,
		fadeIn = 0.02,
		alpha = 0.1,
		to = GOLD,
		lift = 0.2,
	})
	SgKit.after(0.06, function()
		Fx.spray(ctx, at + UP * 0.8, "spark", GOLD, 20, {
			colorSeq = Fx.cs(LIGHT, GOLD, GOLD, 0.5),
			area = V(3.4, 1.5, 3.4),
			dir = UP,
			spread = 6,
			speed = { 8, 18 },
			drag = 1.2,
			life = { 0.5, 1 },
			size = { 2.2, 0.4 },
			parallel = true,
		})
		Fx.spray(ctx, at + UP * 1.5, "glow", LIGHT, 10, {
			area = V(3, 3, 3),
			dir = UP,
			spread = 15,
			speed = { 3, 7 },
			life = { 0.7, 1.2 },
			size = { 0.8, 0.1 },
			emission = 0.7,
		})
	end)
end

pieces.purify_shreds = function(ctx: Fx.Ctx)
	local f = stand(ctx)()
	if not f then
		return
	end
	local where = f * CFrame.new(5.6, 4.6, 1.2)
	SgKit.after(PULL, function()
		Fx.spray(ctx, where.Position, "foilOne", RAG, 14, {
			area = V(3.5, 2.5, 3),
			speed = { 1, 5 },
			drag = 1,
			accel = V(0, -6, 0),
			life = { 0.7, 1.05 },
			size = { 1.6, 0.8 },
			alphaSeq = ns(0, 0.05, 0.6, 0.3, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
			emission = 0,
		})
		Fx.smoke(ctx, where.Position, CLOTH, 9, 2.2, {
			area = V(3.5, 2, 3),
			accel = V(0, -4, 0),
			life = { 0.6, 1 },
		})
	end)
end

return { pieces = pieces }
