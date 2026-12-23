--!strict
-- War Banner's pieces (Data/SkillFx/warBanner). The motion: the shaft swung round in one wide arc over the head (0.30) and
-- planted beside the right foot at the hit (0.40), he kneels by it; the shield opens to the allies at 0.70. The banner
-- that then stands there is the world's own (Vfx/Library.banner); these pieces stand at the same foot, `ctx.at`.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local TALL = 14 -- studs of the standard
local RISE = 0.11
local STRIPS = 11
local STRIP = 0.85 -- studs of a strip of the cloth
local HIGH = 6.6 -- the cloth at the pole
local UNROLL = 0.05 -- it opens from here...
local OPEN = 0.24 -- ...in this long
local ROLL = 1.3 -- and is rolled up again
local GONE = 1.6
local CLOTH = Color3.fromHex("#CF5A40") -- WeaponLooks.BANNER, a shade lighter

pieces.warBanner_swing = function(ctx: Fx.Ctx)
	Fx.stream(ctx, Fx.follow(ctx, "tip"), "spark", c.GOLD, 70, math.max(0.1, ctx.seconds - 0.08), {
		speed = { 0.5, 3 },
		life = { 0.2, 0.35 },
		size = { 1.7, 0.4 },
		alpha = { 0.1, 1 },
	})
	-- the way of the shaft over his head, broad as cloth
	Fx.stream(ctx, Fx.follow(ctx, "tip"), "glow", CLOTH, 170, math.max(0.1, ctx.seconds - 0.06), {
		speed = { 0, 0.4 },
		life = { 0.2, 0.3 },
		size = { 2.6, 1 },
		alpha = { 0.2, 1 },
		to = c.GOLD_DEEP,
		emission = 0.35,
	})
end

pieces.warBanner_plant = function(ctx: Fx.Ctx)
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	Fx.pop(ctx, g + UP * 0.8, "rays", c.HOT, 6, 0.09)
	Fx.light(ctx, g + UP * 7, c.GOLD, 28, 2, 0.9)
	SgKit.disc(g, "cracks", 5.5, c.ASH, { seconds = 1.8, from = 0.5, grow = 0.06, fadeIn = 0.02, alpha = 0.15 })
	Fx.spray(ctx, CFrame.new(g + UP * 0.3), "debris", c.ROCK, 18, {
		area = V(1.6, 0.2, 1.6),
		spread = 38,
		speed = { 14, 28 },
		life = { 0.55, 0.95 },
		size = { 1.2, 0.7 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = V(0, -52, 0),
		emission = 0,
	})
end

pieces.warBanner_standard = function(ctx: Fx.Ctx)
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	local look = Fx.look(ctx)
	local right = look:Cross(UP)
	local pole = Pool.part("Cylinder", c.WOOD:Lerp(c.ASH, 0.35), V(TALL, 0.6, 0.6), Enum.Material.Wood, 1)
	local top = Pool.part("Ball", c.GOLD, V(1.5, 1.5, 1.5), Enum.Material.Metal, 1)
	local point = Pool.part("Wedge", c.GOLD, V(0.4, 1.8, 0.5), Enum.Material.Metal, 1)
	local strips: { { cloth: BasePart, hem: BasePart, high: number } } = {}
	local wide = if ctx.simple then STRIP * 2 else STRIP
	local count = if ctx.simple then math.ceil(STRIPS / 2) else STRIPS
	for i = 1, count do
		-- a pennon: it narrows to its end, a gold hem above and below
		local high = HIGH * (1 - 0.42 * (i - 1) / (count - 1))
		strips[i] = {
			cloth = Pool.part("Block", CLOTH, V(wide * 1.06, high, 0.2), Enum.Material.Fabric, 1),
			hem = Pool.part("Block", c.GOLD_DEEP, V(wide * 1.06, high + 0.9, 0.12), Enum.Material.Fabric, 1),
			high = high,
		}
	end
	local function put(t: number)
		local up = math.clamp((t + 0.04) / RISE, 0, 1)
		local away = math.clamp((t - ROLL) / (GONE - ROLL), 0, 1)
		local head = TALL * (1 - (1 - up) * (1 - up)) - 6 * away * away
		pole.CFrame = CFrame.new(g + UP * (head - TALL / 2)) * CFrame.Angles(0, 0, math.pi / 2)
		top.CFrame = CFrame.new(g + UP * (head + 0.4))
		point.CFrame = CFrame.lookAt(g + UP * (head + 1.7), g + UP * (head + 1.7) + look)
		local clear = away * away
		pole.Transparency, top.Transparency, point.Transparency = clear, clear, clear
		-- it unrolls off the pole, snaps out and flies in long waves
		local open = math.clamp((t - UNROLL) / OPEN, 0, 1)
		open = 1 - (1 - open) ^ 3 - 0.9 * away
		local at = g + UP * (head - 1 - HIGH / 2) + right * 0.3
		local turned = 0
		for i, s in strips do
			local u = i / count
			local wave = 34 * (0.25 + 0.75 * u) * math.sin(t * 11 - u * 5.2)
			turned += (1 - open) * 62 * (wide / STRIP)
			local a = math.rad(turned + wave * open)
			local dir = right * math.cos(a) + look * math.sin(a)
			local mid = at + dir * wide / 2
			local f = CFrame.fromMatrix(mid, dir, UP)
			s.cloth.CFrame = f
			s.hem.CFrame = f
			local gone = if t < UNROLL then 1 else clear
			s.cloth.Transparency, s.hem.Transparency = gone, gone
			at += dir * wide
		end
	end
	put(0)
	SgKit.over(GONE, function(_u: number, t: number): boolean?
		put(t)
		return nil
	end, function()
		Pool.release(pole)
		Pool.release(top)
		Pool.release(point)
		for _, s in strips do
			Pool.release(s.cloth)
			Pool.release(s.hem)
		end
	end)
	-- light runs up the shaft before the cloth opens
	local run = 0
	SgKit.over(0.24, function(u: number): boolean?
		run = u
		return nil
	end)
	Fx.stream(
		ctx,
		function(): CFrame?
			return CFrame.new(g + UP * TALL * run)
		end,
		"glow",
		c.GOLD,
		110,
		0.22,
		{
			speed = { 0, 1.5 },
			life = { 0.16, 0.3 },
			size = { 2.6, 0.6 },
			alpha = { 0.15, 1 },
			emission = 0.7,
		}
	)
	-- the snap of the cloth: gold dust beaten out of it
	SgKit.after(UNROLL + OPEN * 0.6, function()
		local mid = g + UP * (TALL - 1 - HIGH / 2) + right * STRIPS * STRIP * 0.55
		Fx.spray(ctx, CFrame.lookAt(mid, mid + right), "foil", c.GOLD, 34, {
			area = V(2, HIGH, STRIPS * STRIP),
			normal = Enum.NormalId.Front,
			spread = 40,
			speed = { 4, 16 },
			drag = 2.5,
			life = { 0.8, 1.5 },
			sizeSeq = ns(0, 1, 0.7, 0.8, 1, 0.3),
			alphaSeq = ns(0, 0, 0.7, 0.15, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
			accel = V(0, -5, 0),
		})
	end)
end

pieces.warBanner_wave = function(ctx: Fx.Ctx)
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	local r = ctx.radius
	-- the claim runs out to the true edge, where the banner's own circle stays
	SgKit.disc(g, "ring", r, c.GOLD, {
		edge = true,
		seconds = 0.6,
		from = 0.08,
		grow = 0.58,
		fadeIn = 0.02,
		alpha = 0.15,
		hold = 0.6,
	})
	Fx.ring(ctx, g + UP * 0.6, "smoke", c.DUST, 34, r * 3.4, {
		drag = 3.4,
		spread = 5,
		life = { 0.5, 0.9 },
		sizeSeq = ns(0, 1.8, 0.4, 3.6, 1, 4.8),
		alphaSeq = ns(0, 0.1, 0.4, 0.4, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	Fx.ring(ctx, g + UP * 0.8, "spark", c.GOLD, 30, r * 4, {
		drag = 3.6,
		spread = 4,
		life = { 0.28, 0.42 },
		sizeSeq = ns(0, 1.6, 0.4, 3.6, 1, 0.8),
		squash = -0.45,
		parallel = true,
	})
end

return { pieces = pieces }
