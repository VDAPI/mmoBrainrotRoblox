--!strict
-- Lightning Lance's pieces (Data/SkillFx/lightningLance). The motion: reared up, the weapon drawn back at the ribs (0.10-0.17), one
-- straight line from the back foot to the weapon at the hit (0.26), held to 0.40.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local rng = SgKit.rng
local pieces: { [string]: Fx.Piece } = {}

local HELD = 0.16 -- seconds the lance is there (as long as the pose)

-- The lance's line at the height of the weapon: from the tip to the true end of the blow.
local function line(ctx: Fx.Ctx): (Vector3, Vector3, Vector3, number, number)
	local body = Fx.body(ctx)
	local look = Fx.look(ctx)
	local long = tonumber(ctx.data.l) or tonumber(ctx.skill.length) or 26
	local wide = tonumber(ctx.data.w) or tonumber(ctx.skill.width) or 3
	if ctx.phase == "cast" then
		wide = tonumber(ctx.skill.width) or 3 -- (a cast's `w` is its waves)
	end
	local tip = SgKit.point(ctx.caster, "tip") or body.Position
	local out = math.clamp((tip - body.Position):Dot(look), 0, 6)
	local high = math.clamp(tip.Y, body.Position.Y - 0.5, body.Position.Y + 1.5)
	local from = V(body.Position.X, high, body.Position.Z)
	return from + look * out, from + look * long, look, long, wide
end

pieces.lightningLance_aim = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	local lasts = math.max(0.06, ctx.seconds - 0.05 - 0.07)
	SgKit.after(0.07, function()
		local _, to, look, long = line(ctx)
		-- a thread names the whole line; its charge runs back to the weapon
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.STORM_VIOLET, {
			core = true,
			width = 0.22,
			seconds = lasts,
			hold = 0.9,
			alpha = 0.15,
			brightness = 1.2,
			emission = 0.8,
			follow = function(): (Vector3?, Vector3?)
				local t = tip()
				return if t then t.Position else nil, to
			end,
		})
		local mid = to - look * long * 0.45
		Fx.spray(ctx, CFrame.lookAt(mid, mid - look), "spark", c.STORM_VIOLET, 26, {
			area = V(1.6, 1.6, long * 0.8),
			normal = Enum.NormalId.Front,
			spread = 1,
			speed = { long * 2.6, long * 3.6 },
			life = { 0.08, 0.13 },
			size = { 2.2, 1 },
			parallel = true,
			squash = -0.8,
		})
		Fx.gather(ctx, tip, "spark", c.STORM_WHITE, 3.6, 90, lasts, {
			life = { 0.1, 0.14 },
			size = { 1.6, 0.4 },
			parallel = true,
			squash = -0.6,
		})
		Fx.stream(ctx, tip, "hitStar", c.STORM_VIOLET, 40, lasts, {
			speed = { 0, 0 },
			life = { 0.05, 0.08 },
			sizeSeq = ns(0, 2.4, 1, 3.4),
			rot = { 0, 360 },
			locked = true,
			emission = 0.7,
		})
	end)
end

pieces.lightningLance_flash = function(ctx: Fx.Ctx)
	local a, b = line(ctx)
	Fx.pop(ctx, a, "rays", c.STORM_WHITE, 9, 0.08)
	Fx.pop(ctx, b, "hitStar", c.STORM_WHITE, 9, 0.12)
	Fx.light(ctx, a:Lerp(b, 0.3), c.STORM_VIOLET, 24, 2.4, 0.25)
	Fx.light(ctx, a:Lerp(b, 0.85), c.STORM_VIOLET, 24, 2.4, 0.35)
end

pieces.lightningLance_shaft = function(ctx: Fx.Ctx)
	local a, b, look, long, wide = line(ctx)
	local function shaft(
		u0: number,
		u1: number,
		w0: number,
		w1: number,
		color: Color3,
		alpha: number,
		emission: number,
		seconds: number
	)
		SgKit.beam(a:Lerp(b, u0), a:Lerp(b, u1), "trailSoft", color, {
			core = true,
			width = w0,
			width1 = w1,
			seconds = seconds,
			hold = 0.6,
			alpha = alpha,
			brightness = 1.25,
			emission = emission,
		})
	end
	-- a violet body as wide as the blow, a white line in it, a long blade at its end
	shaft(0, 0.74, wide * 0.12, wide * 0.85, c.STORM_DEEP, 0.15, 0.5, HELD)
	shaft(0.74, 1, wide * 1.7, 0.05, c.STORM_DEEP, 0.1, 0.55, HELD)
	shaft(0, 0.76, 0.35, 0.75, c.STORM_WHITE, 0, 1, HELD + 0.05)
	shaft(0.76, 0.98, wide * 0.95, 0.05, c.STORM_WHITE, 0, 0.9, HELD + 0.02)
	-- crackling round it, twice
	for k = 0, 1 do
		SgKit.after(k * 0.08, function()
			SgKit.beam(a, a:Lerp(b, 0.9), "beamLightning", c.STORM_VIOLET, {
				width = wide * (1.7 - k * 0.5),
				seconds = 0.08,
				hold = 0.8,
				length = 9,
				brightness = 1.3,
			})
		end)
	end
	-- hoops of torn air, one after another
	for i, u in { 0.26, 0.5, 0.74 } do
		if ctx.simple and i ~= 2 then
			continue
		end
		SgKit.after((i - 1) * 0.025, function()
			local p = a:Lerp(b, u)
			SgKit.standDisc(p, "ring", wide * (1 + i * 0.36), c.STORM_VIOLET, {
				normal = look,
				seconds = 0.3,
				from = 0.2,
				grow = 0.6,
				hold = 0.4,
				alpha = 0,
			})
		end)
	end
	-- sparks torn off its whole length
	Fx.spray(ctx, CFrame.lookAt(a:Lerp(b, 0.5), b), "spark", c.STORM_VIOLET, 46, {
		area = V(1, 1, long * 0.9),
		normal = Enum.NormalId.Front,
		spread = 48,
		speed = { 18, 48 },
		drag = 2.5,
		life = { 0.18, 0.42 },
		size = { 2.3, 0.4 },
		parallel = true,
		squash = -0.8,
	})
	-- when it is gone, its last charge snaps along the line
	SgKit.after(HELD + 0.07, function()
		for k = 0, if ctx.simple then 1 else 3 do
			SgKit.after(k * 0.1, function()
				local u = rng:NextNumber(0.05, 0.6)
				local side = look:Cross(UP) * rng:NextNumber(-0.8, 0.8)
				SgKit.zigzag(a:Lerp(b, u) + side, a:Lerp(b, u + 0.36) - side, c.STORM_VIOLET, {
					pieces = 3,
					jag = 1.1,
					width = 0.5,
					seconds = 0.08,
					simple = ctx.simple,
				})
			end)
		end
	end)
end

pieces.lightningLance_scar = function(ctx: Fx.Ctx)
	local a, b, look, long = line(ctx)
	local g0, g1 = SgKit.ground(a), SgKit.ground(b)
	-- the ground split under it, smoke and grass thrown to both sides
	SgKit.beam(g0 + UP * 0.12, g1 + UP * 0.12, "trailSoft", c.STORM_VIOLET, {
		core = true,
		width = 0.7,
		width1 = 0.1,
		seconds = 0.85,
		hold = 0.25,
		alpha = 0.1,
		emission = 0.7,
		brightness = 1.2,
	})
	local right = look:Cross(UP).Unit
	for _, side in { -1, 1 } do
		local at = g0:Lerp(g1, 0.5) + UP * 0.7
		Fx.spray(ctx, CFrame.lookAt(at, at + look), "smoke", c.DUST_DARK:Lerp(c.STORM_DEEP, 0.3), 16, {
			area = V(0.4, 0.3, long * 0.92),
			normal = if side > 0 then Enum.NormalId.Right else Enum.NormalId.Left,
			spread = 14,
			speed = { 9, 18 },
			drag = 4,
			life = { 0.45, 0.8 },
			sizeSeq = ns(0, 0.9, 1, 3.2),
			alphaSeq = ns(0, 0.25, 0.5, 0.5, 1, 1),
			rot = { 0, 360 },
			emission = 0.05,
		})
	end
	local low = g0:Lerp(g1, 0.55) + UP * 0.4
	Fx.spray(ctx, CFrame.lookAt(low, low + look), "debris", c.ROCK, 18, {
		area = V(1.4, 0.2, long * 0.85),
		normal = Enum.NormalId.Top,
		spread = 40,
		speed = { 12, 26 },
		accel = V(0, -60, 0),
		life = { 0.45, 0.8 },
		size = { 1.2, 0.7 },
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0,
	})
	SgKit.after(0.25, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				return CFrame.lookAt(low + right * 0, low + look)
			end,
			"spark",
			c.STORM_VIOLET,
			60,
			0.6,
			{
				area = V(1.2, 0.2, long * 0.85),
				normal = Enum.NormalId.Top,
				spread = 40,
				speed = { 4, 12 },
				life = { 0.14, 0.3 },
				size = { 1.6, 0.4 },
				parallel = true,
				squash = -0.6,
			}
		)
	end)
end

return { pieces = pieces }
