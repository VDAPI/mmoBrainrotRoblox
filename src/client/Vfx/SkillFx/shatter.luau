--!strict
-- Shatter's pieces (Data/SkillFx/shatter). The motion: the weapon over the shoulder (0.185), its head driven down into the ice
-- at the hit (0.26), stuck for 0.13 s, then wrenched out up to the right (0.39): it breaks the way the weapon goes.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local STUCK = 0.13 -- seconds from the hit to the wrench
local LIGHT = Color3.fromHex("#C4ECFF")
local SHADE = Color3.fromHex("#2F78C4")

pieces.shatter_pick = function(ctx: Fx.Ctx)
	local tip = Fx.point(ctx, "tip")
	local foot = Fx.point(ctx, "grip")
	local live = ctx.seconds - 0.06
	-- a pick of ice clicks onto the head of the weapon
	SgKit.after(0.05, function()
		for _, side in { 1, -1 } do
			SgKit.spike(
				tip,
				function(): Vector3?
					local a, b = tip(), foot()
					if not a or not b then
						return nil
					end
					local along = (a - b).Unit
					local across = Fx.look(ctx)
					return along * 0.5 + (across - along * across:Dot(along)) * side
				end,
				if side > 0 then 3.6 else 2,
				1.1,
				if side > 0 then LIGHT else SHADE,
				{
					grow = 0.05,
					seconds = live,
					hold = 1,
					emission = 0.4,
				}
			)
		end
		Fx.gather(ctx, Fx.follow(ctx, "tip"), "iceShard", LIGHT, 3.2, 60, math.max(0.05, live - 0.1), {
			life = { 0.1, 0.16 },
			size = { 1, 1.3 },
			rot = { 0, 360 },
			emission = 0.35,
		})
	end)
	Fx.beat(ctx, 0.1, function()
		local p = tip()
		if p then
			Fx.pop(ctx, p, "hitStar", c.ICE_WHITE, 3.4, 0.07)
		end
	end)
end

-- The event of a broken freeze is called "shatter" like the skill itself, so VfxController plays the whole impact for it once
-- more: that second time the pieces of the blow keep still and `shatter_slabs` hands over to `shatter_frozen`.
local function again(ctx: Fx.Ctx): boolean
	return ctx.data.v == "shatter"
end

pieces.shatter_bite = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at or again(ctx) then
		return
	end
	Fx.pop(ctx, at + UP * 0.6, "hitStar", c.ICE_WHITE, 5, 0.06)
	Fx.light(ctx, at, c.ICE, 14, 1.4, 0.12)
	SgKit.after(STUCK, function()
		Fx.pop(ctx, at + UP * 0.8, "rays", LIGHT, 10, 0.09)
		Fx.light(ctx, at, c.ICE, 24, 2.2, 0.4)
	end)
end

-- { sideways, forward, lean (degrees from straight up, + right), length, width, throw right, throw up, spin (degrees/s) }
local SLABS = {
	{ -1.8, -0.2, -20, 7, 2.6, 5, 21, -330 },
	{ -0.4, 0.6, -3, 10, 3.1, 13, 27, 260 },
	{ 1.2, -0.3, 15, 8, 2.6, 24, 19, 420 },
	{ 2.2, 0.3, 36, 5.6, 2.1, 31, 9, -520 },
}

pieces.shatter_slabs = function(ctx: Fx.Ctx)
	if again(ctx) then
		pieces.shatter_frozen(ctx)
		return
	end
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local look = Fx.look(ctx)
	local right = SgKit.viewRight(look:Cross(UP))
	local now = 0
	SgKit.over(1, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	-- the ice stands round the target for the time the weapon is stuck in it, then every slab flies off turning
	for i, s in SLABS do
		if ctx.simple and i % 2 == 0 then
			continue
		end
		local function frame(): (Vector3, Vector3, Vector3)
			local t = math.max(0, now - STUCK)
			local a = math.rad(s[3] + s[8] * t)
			local lean = math.rad(s[3])
			local long = (UP * math.cos(a) + right * math.sin(a)).Unit
			local across = (right * math.cos(a) - UP * math.sin(a)).Unit
			local home = g + right * s[1] + look * s[2] + (UP * math.cos(lean) + right * math.sin(lean)) * s[4] * 0.45
			local grown = math.clamp(now / 0.035, 0.25, 1)
			return home + (right * s[6] + UP * s[7]) * t + UP * (-29 * t * t), long * s[4] * 0.5 * grown, across
		end
		for _, face in { -1, 1 } do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if face < 0 then LIGHT else SHADE, {
				core = true,
				width = s[5] * 0.62,
				width1 = if face < 0 then 0.25 else 0.05,
				seconds = STUCK + 0.62,
				hold = 0.75,
				alpha = 0.08,
				brightness = 1.05,
				emission = if face < 0 then 0.4 else 0.2,
				follow = function(): (Vector3?, Vector3?)
					local p, half, across = frame()
					return p - half + across * face * s[5] * 0.24, p + half - across * face * 0.1
				end,
			})
		end
	end
	-- cracks race through it in two jumps
	SgKit.standDisc(at + UP * 0.6, "cracks", 2.4, c.ICE_WHITE, { seconds = 0.06, hold = 1, alpha = 0 })
	SgKit.after(0.06, function()
		SgKit.standDisc(at + UP * 0.8, "cracks", 6.4, c.ICE_WHITE, {
			seconds = STUCK - 0.05,
			from = 0.7,
			grow = 0.3,
			hold = 1,
			alpha = 0,
			angle = 40,
		})
	end)
	SgKit.after(STUCK, function()
		-- a fan of panes along the wrench
		Fx.spray(ctx, at, "iceShard", LIGHT, 18, {
			colorSeq = Fx.cs(c.ICE_WHITE, c.ICE, c.ICE_DEEP),
			area = V(2.4, 4, 2.4),
			dir = right * 0.75 + UP + look * 0.2,
			spread = 34,
			speed = { 16, 38 },
			drag = 0.8,
			accel = V(0, -52, 0),
			life = { 0.6, 1 },
			sizeSeq = ns(0, 3, 0.7, 2.4, 1, 1.2),
			alphaSeq = ns(0, 0, 0.75, 0.05, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0.3,
		})
		Fx.spray(ctx, at, "debris", LIGHT, 26, {
			area = V(2.4, 4, 2.4),
			dir = right * 0.6 + UP * 0.8,
			spread = 65,
			speed = { 14, 46 },
			drag = 1,
			accel = V(0, -60, 0),
			life = { 0.5, 0.9 },
			size = { 1.3, 0.7 },
			rot = { 0, 360 },
			rotSpeed = { -500, 500 },
			emission = 0.35,
		})
	end)
end

pieces.shatter_litter = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at or again(ctx) then
		return
	end
	local g = SgKit.ground(at)
	local right = SgKit.viewRight(Fx.look(ctx):Cross(UP))
	SgKit.disc(g, "glow", 5.4, c.MIST, { seconds = 1.7, from = 0.3, grow = 0.1, fadeIn = 0.02, alpha = 0.6 })
	SgKit.after(STUCK, function()
		Fx.smoke(ctx, at, c.MIST, 12, 3.4, {
			dir = right + UP * 0.6,
			spread = 55,
			speed = { 6, 16 },
			drag = 3,
			accel = V(0, -2, 0),
			life = { 0.5, 0.9 },
			emission = 0.25,
		})
		SgKit.after(0.35, function()
			-- the pieces lie where they fell, melting
			Fx.spray(ctx, g + right * 2.6 + UP * 0.4, "debris", LIGHT, 22, {
				area = V(9, 0.1, 6),
				speed = { 0, 0 },
				life = { 0.8, 1.3 },
				sizeSeq = ns(0, 1.7, 0.6, 1.5, 1, 0.3),
				alphaSeq = ns(0, 0.6, 0.12, 0, 0.7, 0.1, 1, 1),
				rot = { 0, 360 },
				emission = 0.3,
			})
		end)
	end)
end

-- The freeze itself breaks (double damage): the block bursts to every side and its cold rolls out.
pieces.shatter_frozen = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(STUCK, function()
		SgKit.standDisc(at + UP * 0.6, "ring", 8, LIGHT, { seconds = 0.28, from = 0.2, grow = 0.7, alpha = 0.1 })
		Fx.pop(ctx, at + UP, "hitStar", c.ICE_WHITE, 13, 0.1)
		Fx.spray(ctx, at, "iceShard", LIGHT, 20, {
			colorSeq = Fx.cs(c.ICE_WHITE, c.ICE, c.ICE_DEEP),
			area = V(3, 5, 3),
			dir = UP,
			spread = 85,
			speed = { 22, 44 },
			drag = 1,
			accel = V(0, -48, 0),
			life = { 0.6, 1.1 },
			sizeSeq = ns(0, 3.8, 0.7, 3, 1, 1.4),
			alphaSeq = ns(0, 0, 0.75, 0.05, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -260, 260 },
			emission = 0.3,
		})
		Fx.ring(ctx, g + UP * 0.8, "smoke", c.MIST, 24, 30, {
			drag = 3.5,
			life = { 0.5, 0.8 },
			sizeSeq = ns(0, 1.6, 1, 4.6),
			alphaSeq = ns(0, 0.2, 0.5, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0.2,
		})
		SgKit.disc(
			g,
			"cracks",
			8,
			c.ICE_WHITE,
			{ seconds = 1.4, from = 0.4, grow = 0.06, fadeIn = 0.02, alpha = 0.1, to = c.ICE_DEEP }
		)
	end)
end

return { pieces = pieces }
