--!strict
-- Judgement's pieces (Data/SkillFx/judgement). The motion: the mace points at the sky at 0.24, both feet land at the hit
-- (0.36) and the left arm points at the guilty one; the arm follows the blade down and at 0.49 (FALL later, the entry's
-- coreDelay) the mace knocks on the ground like a gavel. The blade is one leaf of light: no guard, no grip, and it leans,
-- so that it is no cross.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local FALL = 0.13 -- seconds from the hit to the blade in the ground
local HANG = 4.8 -- studs its point hangs over the enemy's middle
local LONG = 11 -- the blade, point to end
local LEAN = math.rad(18)
local STAND = 0.5 -- seconds it stands in the ground before it crumbles
local CRUMBLE = 0.45

-- The blade's axis (from the point up): leaning to the right of the blow and a little back.
local function axisOf(ctx: Fx.Ctx): Vector3
	local look = Fx.look(ctx)
	return (UP * math.cos(LEAN) + look:Cross(UP) * math.sin(LEAN) - look * 0.08).Unit
end

-- The pieces of the blade: from, to (studs from its point), the widths there.
local LEAF = { { 0, 3, 0.05, 2.9 }, { 3, 7.6, 2.9, 2 }, { 7.6, LONG, 2, 0.05 } }

-- The blade over `seconds`: `tip` is its point, `long` how much of it is there.
local function blade(
	ctx: Fx.Ctx,
	axis: Vector3,
	tip: () -> Vector3?,
	long: () -> number,
	seconds: number,
	hold: number,
	ghost: number
)
	local function between(from: number, to: number): () -> (Vector3?, Vector3?)
		return function(): (Vector3?, Vector3?)
			local p = tip()
			if not p then
				return nil, nil
			end
			local l = long()
			if l <= from + 0.1 then
				return nil, nil
			end
			return p + axis * from, p + axis * math.min(to, l)
		end
	end
	for _, s in LEAF do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.HOLY, {
			core = true,
			width = s[3],
			width1 = s[4],
			seconds = seconds,
			hold = hold,
			alpha = 0.12 + ghost,
			brightness = 1.1,
			emission = 0.35,
			follow = between(s[1], s[2]),
		})
	end
	if ghost > 0.5 and ctx.simple then
		return
	end
	-- the bright ridge down its middle, and the glow round it
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.HOLY_CREAM, {
		core = true,
		width = 0.55,
		ends = 0.3,
		seconds = seconds,
		hold = hold,
		alpha = ghost * 0.7,
		brightness = 1.3,
		follow = between(0.3, LONG - 1),
	})
	if not ctx.simple then
		SgKit.beam(Vector3.zero, Vector3.zero, "glow", c.HOLY, {
			width = 6.5,
			seconds = seconds,
			hold = hold,
			alpha = 0.45 + ghost * 0.5,
			brightness = 1,
			emission = 0.5,
			follow = between(-1, LONG + 1),
		})
	end
end

pieces.judgement_summon = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	SgKit.after(0.08, function()
		-- light runs up out of the mace
		Fx.stream(ctx, tip, "spark", c.HOLY_PALE, 90, math.max(0.05, ctx.seconds - 0.2), {
			dir = UP,
			spread = 6,
			speed = { 14, 26 },
			life = { 0.18, 0.3 },
			sizeSeq = ns(0, 1, 0.3, 2, 1, 0.3),
			squash = -0.5,
			parallel = true,
		})
		Fx.stream(ctx, tip, "glow", c.HOLY, 40, math.max(0.05, ctx.seconds - 0.16), {
			speed = { 0, 0.2 },
			life = { 0.08, 0.12 },
			size = { 2, 0.8 },
			alpha = { 0.3, 1 },
			emission = 0.7,
		})
	end)
	local aim = ctx.aim
	if not aim then
		return
	end
	local axis = axisOf(ctx)
	local point = aim + UP * HANG
	SgKit.after(0.15, function()
		if Fx.cut(ctx) then
			return
		end
		local live = math.max(0.05, ctx.seconds - 0.15)
		local grown = 0
		SgKit.over(live * 0.8, function(u: number): boolean?
			grown = u
			return nil
		end)
		-- the blade gathers itself out of sparks, from the point up
		blade(ctx, axis, function(): Vector3?
			return if Fx.cut(ctx) then nil else point
		end, function(): number
			return 0.6 + (LONG - 0.6) * grown
		end, live - 0.02, 1, 0.55)
		Fx.gather(
			ctx,
			function(): CFrame?
				return if Fx.cut(ctx) then nil else CFrame.new(point + axis * LONG * grown)
			end,
			"spark",
			c.HOLY_PALE,
			4,
			90,
			live - 0.03,
			{
				life = { 0.12, 0.18 },
				size = { 1.6, 0.6 },
				squash = -0.4,
				parallel = true,
				locked = false,
			}
		)
	end)
end

pieces.judgement_point = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	-- he lands, and points
	Fx.ring(ctx, Fx.feetOf(ctx) + UP * 0.4, "smoke", c.DUST, 12, 11, {
		life = { 0.35, 0.6 },
		sizeSeq = ns(0, 0.8, 1, 2.2),
		alphaSeq = ns(0, 0.4, 0.5, 0.6, 1, 1),
		drag = 4.5,
		rot = { 0, 360 },
		emission = 0,
	})
	local hand = SgKit.follow(ctx.caster, "l")
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.HOLY_PALE, {
		core = true,
		width = 0.12,
		width1 = 0.45,
		seconds = FALL,
		hold = 0.6,
		alpha = 0.15,
		follow = function(): (Vector3?, Vector3?)
			local h = hand()
			return if h then h.Position else nil, at
		end,
	})
end

pieces.judgement_blade = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local axis = axisOf(ctx)
	local rest = SgKit.ground(at) - axis * 0.9 + axis * 0.1
	local top = at + UP * HANG
	local now = 0
	local whole = FALL + STAND + CRUMBLE
	SgKit.over(whole, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	local function long(): number
		local u = math.clamp((now - FALL - STAND) / CRUMBLE, 0, 1)
		return LONG * (1 - u * u * 0.95)
	end
	local side = axis:Cross(Fx.look(ctx)).Unit
	blade(ctx, axis, function(): Vector3?
		local u = math.clamp(now / FALL, 0, 1)
		local p = top:Lerp(rest, u * u)
		-- it quivers where it stuck
		local t = now - FALL
		if t > 0 and t < 0.3 then
			p += side * math.sin(t * 90) * 0.12 * (1 - t / 0.3)
		end
		return p
	end, long, whole, 0.85, 0)
	-- it crumbles from its end down
	SgKit.after(FALL + STAND, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				return CFrame.new(rest + axis * long())
			end,
			"spark",
			c.HOLY_PALE,
			130,
			CRUMBLE,
			{
				area = V(1.2, 0.6, 1.2),
				speed = { 2, 6 },
				life = { 0.4, 0.8 },
				size = { 0.85, 0.1 },
				colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.4),
				accel = V(0, -10, 0),
			}
		)
	end)
end

pieces.judgement_verdict = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(FALL, function()
		Fx.pop(ctx, g + UP * 1.6, "hitStar", c.HOLY_CREAM, 7.5, 0.09)
		Fx.light(ctx, g + UP * 3, c.HOLY_PALE, 20, 2, 0.5)
		-- the gavel: a small answer under the mace
		local tip = SgKit.point(ctx.caster, "tip")
		if tip and not ctx.simple then
			local p = SgKit.ground(tip) + UP * 0.4
			Fx.pop(ctx, p, "rays", c.HOLY_PALE, 3, 0.08)
			Fx.ring(ctx, p, "smoke", c.DUST, 9, 8, {
				life = { 0.3, 0.5 },
				sizeSeq = ns(0, 0.6, 1, 1.7),
				alphaSeq = ns(0, 0.35, 0.5, 0.6, 1, 1),
				drag = 4.5,
				rot = { 0, 360 },
				emission = 0,
			})
		end
		-- splinters of light and stone out of the ground
		Fx.spray(ctx, g + UP * 0.4, "spark", c.HOLY_PALE, 24, {
			dir = UP,
			spread = 52,
			speed = { 16, 36 },
			drag = 2.5,
			life = { 0.35, 0.65 },
			sizeSeq = ns(0, 1.6, 0.3, 3, 1, 0.4),
			colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.3),
			squash = -0.5,
			accel = V(0, -34, 0),
			parallel = true,
		})
		Fx.spray(ctx, g + UP * 0.4, "debris", c.ROCK, 16, {
			dir = UP,
			spread = 48,
			speed = { 12, 24 },
			life = { 0.6, 0.95 },
			size = { 0.8, 0.45 },
			accel = V(0, -48, 0),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0,
		})
		Fx.ring(ctx, g + UP * 0.5, "smoke", c.DUST:Lerp(c.HOLY_PALE, 0.25), 30, 28, {
			life = { 0.6, 1 },
			sizeSeq = ns(0, 1.4, 0.4, 3.2, 1, 4),
			alphaSeq = ns(0, 0.3, 0.4, 0.5, 1, 1),
			drag = 4,
			rot = { 0, 360 },
			emission = 0.1,
		})
	end)
end

pieces.judgement_scar = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(FALL, function()
		SgKit.disc(g, "dustRing", 7.5, c.HOLY_PALE, {
			seconds = 0.45,
			from = 0.15,
			grow = 0.7,
			fadeIn = 0.02,
			alpha = 0.15,
			lift = 0.2,
		})
		SgKit.disc(g, "cracks", 6.5, c.HOLY, {
			seconds = 1.7,
			from = 0.25,
			grow = 0.07,
			fadeIn = 0.02,
			alpha = 0.05,
			lift = 0.12,
		})
		SgKit.disc(g, "glow", 5, c.HOLY, {
			seconds = 1,
			from = 0.5,
			grow = 0.1,
			fadeIn = 0.02,
			alpha = 0.35,
			lift = 0.15,
		})
		Fx.embers(ctx, g + UP * 0.4, c.HOLY, 14, 4.5, { life = { 0.8, 1.4 }, size = { 0.6, 0.1 } })
	end)
end

return { pieces = pieces }
