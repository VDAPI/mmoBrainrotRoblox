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
			spread = 0,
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
		Fx.pop(ctx, at + UP * 0.8, "hitStar", LIGHT, 6, 0.05)
		Fx.light(ctx, at, c.ICE, 24, 2.2, 0.4)
	end)
end

-- Broad plates of the crust: { sideways, up (centre), length, width, lean (degrees from straight up, + right), throw
-- sideways, throw up, forward, half turns until it lies flat }
local SLABS = {
	{ -1.4, 1.9, 3.8, 3.3, -7, -15, 9, 3, -1 },
	{ -0.8, 4.1, 3.2, 2.9, 10, -9, 15, -4, -2 },
	{ 0.9, 3.8, 3.4, 3, -9, 13, 15, 4, 2 },
	{ 1.5, 1.8, 3.7, 3.4, 8, 21, 9, -3, 1 },
}
local FALL = 58 -- studs/s2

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
	-- a blunt crust shuts round the target while the weapon is stuck in it, no higher than he is; then every plate is thrown
	-- off to its side, turns over, drops flat on the ground and slides
	for i, s in SLABS do
		if ctx.simple and i % 2 == 0 then
			continue
		end
		local high = s[2] - 0.35
		local down = (s[7] + math.sqrt(s[7] * s[7] + 2 * FALL * high)) / FALL -- seconds until it lies
		local lean = math.rad(s[5])
		local over = math.rad(90 + 180 * (math.abs(s[9]) - 1)) * math.sign(s[9])
		local home = g + right * s[1] + look * -0.7
		local function frame(): (Vector3, Vector3, Vector3)
			local t = math.max(0, now - STUCK)
			local air = math.min(t, down)
			local slide = 1 - math.exp(-math.max(0, t - down) * 9)
			local a = lean + (over - lean) * (air / down)
			local long = UP * math.cos(a) + right * math.sin(a)
			local across = right * math.cos(a) - UP * math.sin(a)
			local grown = math.clamp(now / 0.035, 0.4, 1)
			return home
				+ (right * s[6] + look * s[8]) * (air + slide * 0.07)
				+ UP * (s[2] + s[7] * air - FALL * 0.5 * air * air),
				long * s[3] * 0.5 * grown,
				across
		end
		for _, face in { -1, 1 } do
			-- (the two halves of a plate meet in a ridge off its middle: a broken outline, never a point)
			local w = s[4] * (if face < 0 then 0.6 else 0.5)
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if face < 0 then LIGHT else SHADE, {
				core = true,
				width = w * (if face < 0 then 0.75 else 1.15),
				width1 = w * (if face < 0 then 1.1 else 0.7),
				seconds = STUCK + down + 0.5,
				hold = 0.72,
				alpha = 0.08,
				brightness = 1.05,
				emission = if face < 0 then 0.4 else 0.2,
				follow = function(): (Vector3?, Vector3?)
					local p, half, across = frame()
					local off = across * face * s[4] * 0.25
					return p - half * (if face < 0 then 1 else 0.8) + off,
						p + half * (if face < 0 then 0.85 else 1) + off
				end,
			})
		end
	end
	-- cracks race through it in two jumps
	SgKit.standDisc(at + UP * 0.6, "cracks", 2.4, c.ICE_WHITE, { seconds = 0.06, hold = 1, alpha = 0 })
	SgKit.after(0.06, function()
		SgKit.standDisc(at + UP * 0.3, "cracks", 4.6, c.ICE_WHITE, {
			seconds = STUCK - 0.05,
			from = 0.7,
			grow = 0.3,
			hold = 1,
			alpha = 0,
			angle = 40,
		})
	end)
	SgKit.after(STUCK, function()
		-- splinters low to both sides, more of them the way the weapon is wrenched
		for _, way in { 1, -1 } do
			Fx.spray(ctx, at, "iceShard", LIGHT, if way > 0 then 9 else 6, {
				colorSeq = Fx.cs(LIGHT, c.ICE, SHADE),
				area = V(1.6, 3.4, 1.6),
				dir = right * way + UP * 0.08,
				spread = 15,
				speed = { 16, 36 },
				drag = 0.8,
				accel = V(0, -58, 0),
				life = { 0.4, 0.6 },
				sizeSeq = ns(0, 2.6, 0.7, 2.1, 1, 1),
				alphaSeq = ns(0, 0, 0.75, 0.05, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -300, 300 },
				emission = 0.3,
			})
		end
		Fx.spray(ctx, at, "debris", LIGHT, 26, {
			area = V(2.4, 4, 2.4),
			dir = right * 0.4 + UP * 0.5,
			spread = 85,
			speed = { 12, 34 },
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
		Fx.smoke(ctx, g + UP * 1.2, c.MIST, 14, 3.2, {
			area = V(5, 0.6, 2),
			spread = 85,
			speed = { 6, 16 },
			drag = 3,
			accel = V(0, -2, 0),
			life = { 0.5, 0.9 },
			emission = 0.25,
		})
		SgKit.after(0.35, function()
			-- the pieces lie where they fell, melting
			Fx.spray(ctx, g + right * 1.2 + UP * 0.4, "debris", LIGHT, 24, {
				area = V(15, 0.1, 7),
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

-- The freeze itself breaks (double damage): the crust bursts level to every side and its cold rolls out.
pieces.shatter_frozen = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(STUCK, function()
		Fx.pop(ctx, at + UP, "hitStar", c.ICE_WHITE, 9, 0.07)
		Fx.ring(ctx, at, "iceShard", LIGHT, 20, 34, {
			colorSeq = Fx.cs(LIGHT, c.ICE, SHADE),
			drag = 1.2,
			accel = V(0, -30, 0),
			life = { 0.4, 0.65 },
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
