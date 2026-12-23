--!strict
-- Aura of Endurance's pieces (Data/SkillFx/auraOfEndurance). The motion: 0.29 the mace up and the left fist far out, at the
-- hit (0.40) the stamp and the fist on the chest, a second, smaller beat at 0.65.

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

local SECOND = 0.25 -- seconds from the first beat to the second
local RUN = 0.45 -- the wave runs to its edge
local AMBER = c.HOLY
local EMBER = c.HEAT
local PALE = c.HOLY_PALE

pieces.auraOfEndurance_raise = function(ctx: Fx.Ctx)
	local tip, chest, fist = Fx.follow(ctx, "tip"), Fx.follow(ctx, "chest"), Fx.follow(ctx, "l")
	local up = math.max(0.05, ctx.seconds - 0.12)
	Fx.stream(ctx, tip, "glow", AMBER, 55, up, {
		speed = { 0, 0.3 },
		life = { 0.1, 0.16 },
		size = { 2.8, 1.8 },
		alpha = { 0.25, 1 },
		locked = true,
		emission = 0.6,
	})
	Fx.gather(ctx, tip, "spark", PALE, 4.5, 60, up * 0.8, {
		life = { 0.16, 0.24 },
		size = { 1.6, 0.5 },
		parallel = true,
	})
	Fx.stream(ctx, fist, "glow", EMBER, 50, ctx.seconds - 0.03, {
		speed = { 0, 0.3 },
		life = { 0.1, 0.15 },
		size = { 1.8, 1 },
		alpha = { 0.35, 1 },
		locked = true,
		emission = 0.55,
	})
	-- it runs down the shaft to the chest
	Fx.beat(ctx, 0.12, function()
		local now = timer(0.1)
		Fx.stream(ctx, function(): CFrame?
			local a, b = tip(), chest()
			return if a and b then a:Lerp(b, math.clamp(now() / 0.1, 0, 1)) else nil
		end, "spark", PALE, 130, 0.1, { speed = { 0, 2 }, life = { 0.1, 0.18 }, size = { 2, 0.6 } })
	end)
end

pieces.auraOfEndurance_stamp = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local g = Fx.feetOf(ctx)
	local chest = SgKit.point(ctx.caster, "chest") or body.Position
	Fx.pop(ctx, chest, "rays", PALE, 7.5, 0.1, { emission = 0.7 })
	Fx.light(ctx, chest + UP, AMBER, 26, 2, 0.5)
	local foot = g - body.RightVector * 0.8 + UP * 0.4
	Fx.ring(ctx, foot, "smoke", c.DUST, 24, 24, {
		drag = 4,
		life = { 0.5, 0.85 },
		sizeSeq = ns(0, 1, 1, 3),
		alphaSeq = ns(0, 0.3, 0.5, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0.05,
	})
	Fx.spray(ctx, foot, "debris", c.ROCK, 9, {
		dir = UP,
		spread = 40,
		speed = { 12, 22 },
		accel = V(0, -60, 0),
		life = { 0.45, 0.7 },
		size = { 0.8, 0.6 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0,
	})
	SgKit.disc(foot, "cracks", 4, EMBER, { seconds = 1.5, from = 0.4, grow = 0.06, fadeIn = 0.02, alpha = 0.3 })
	-- the body burns from within, through both beats
	Fx.spray(ctx, chest, "glow", AMBER, 1, {
		speed = { 0, 0 },
		life = { 0.85, 0.85 },
		sizeSeq = ns(0, 4, 0.1, 7, 0.27, 5, 0.38, 7.5, 1, 8),
		alphaSeq = ns(0, 0.3, 0.25, 0.6, 0.36, 0.3, 1, 1),
		exact = true,
		emission = 0.5,
	})
end

pieces.auraOfEndurance_beat = function(ctx: Fx.Ctx)
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	local function beat(reach: number, strong: boolean)
		local at = g + UP * 3.4
		-- the wave at the height of the chest, a thick band of sparks in it
		SgKit.standDisc(at, "ring", reach, if strong then AMBER else PALE, {
			normal = UP,
			seconds = RUN * 1.25,
			from = 0.05,
			grow = 0.8,
			alpha = 0.02,
			hold = 0.45,
			edge = true,
		})
		Fx.ring(ctx, at, "smoke", AMBER, if strong then 40 else 24, reach * 2.9, {
			colorSeq = Fx.cs(PALE, AMBER, EMBER, 0.35),
			drag = 1.6,
			spread = 4,
			life = { RUN, RUN * 1.25 },
			sizeSeq = ns(0, 1.6, 0.4, if strong then 5 else 3.4, 1, 6),
			alphaSeq = ns(0, 0.35, 0.5, 0.55, 1, 1),
			rot = { 0, 360 },
			emission = 0.45,
		})
		-- the beat itself, for whoever sees him from afar: a bow of light springs off each side of the chest
		local right = SgKit.viewRight(Fx.body(ctx).RightVector)
		local go = if strong then 7 else 5
		local now = timer(0.4)
		for _, sign in { -1, 1 } do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if strong then PALE else AMBER, {
				core = true,
				width = if strong then 0.75 else 0.5,
				seconds = 0.4,
				hold = 0.35,
				alpha = 0.05,
				emission = 0.6,
				brightness = 1.2,
				path = {
					fn = function(u: number): Vector3?
						local k = math.clamp(now() / 0.4, 0, 1)
						local r = 1.4 + (go - 1.4) * k * (2 - k)
						local a = (u - 0.5) * math.rad(105)
						return at + right * sign * math.cos(a) * r + UP * (0.4 + math.sin(a) * r * 0.9)
					end,
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			})
		end
	end
	beat(ctx.radius, true)
	SgKit.after(SECOND, function()
		beat(ctx.radius / 2, false)
		local chest = SgKit.point(ctx.caster, "chest")
		if chest then
			Fx.pop(ctx, chest, "rays", PALE, 6, 0.1, { emission = 0.6 })
			Fx.light(ctx, chest + UP, AMBER, 20, 1.5, 0.5)
		end
	end)
end

-- A hoop that lights up round the ribs and settles at the belt.
local function gird(ctx: Fx.Ctx, who: Model?, reach: number)
	local feet = SgKit.follow(who, "feet")
	local now = timer(1)
	local function at(a: number): Vector3?
		local f = feet()
		if not f then
			return nil
		end
		local t = now()
		local k = math.clamp((t - 0.1) / 0.3, 0, 1)
		-- the second beat swells it once more
		local swell = 0.5 * math.max(0, math.sin(math.clamp((t - SECOND) / 0.25, 0, 1) * math.pi))
		local r = reach * (1.5 - 0.5 * math.clamp(t / 0.12, 0, 1)) + swell
		return f.Position + V(math.cos(a) * r, 3.5 - 0.9 * k * k, math.sin(a) * r)
	end
	for i = 0, 1 do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", AMBER, {
			core = true,
			width = 0.6,
			seconds = 1,
			hold = 0.55,
			alpha = 0.08,
			emission = 0.55,
			brightness = 1.2,
			path = {
				fn = function(u: number): Vector3?
					return at((i + u) * math.pi)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
end

pieces.auraOfEndurance_belt = function(ctx: Fx.Ctx)
	gird(ctx, ctx.caster, 2.2)
	SgKit.after(SECOND, function()
		local f = SgKit.point(ctx.caster, "feet")
		if f then
			Fx.spray(ctx, f + UP * 1, "flame", AMBER, 12, {
				colorSeq = Fx.cs(PALE, AMBER, EMBER, 0.4),
				area = V(3.4, 1, 3.4),
				dir = UP,
				spread = 5,
				speed = { 6, 12 },
				drag = 1.5,
				life = { 0.4, 0.7 },
				sizeSeq = ns(0, 0.8, 0.3, 2, 1, 0.4),
				alphaSeq = ns(0, 0.1, 0.5, 0.35, 1, 1),
				emission = 0.5,
			})
		end
	end)
end

pieces.auraOfEndurance_embers = function(ctx: Fx.Ctx)
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	local wide = math.min(ctx.radius, 16)
	SgKit.after(0.15, function()
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 1.6), "spark", AMBER, 75, 0.7, {
			colorSeq = Fx.cs(PALE, AMBER, EMBER, 0.4),
			area = V(wide * 1.6, 2.5, wide * 1.6),
			dir = UP,
			spread = 10,
			speed = { 2, 6 },
			life = { 0.7, 1.2 },
			size = { 1.5, 0.2 },
			parallel = true,
		})
	end)
end

pieces.auraOfEndurance_gird = function(ctx: Fx.Ctx)
	local who = ctx.target
	if not who or who == ctx.caster then
		return
	end
	local home = SgKit.point(ctx.caster, "feet")
	local there = SgKit.point(who, "feet")
	if not home or not there then
		return
	end
	-- when the wave gets there
	local far = math.clamp((there - home).Magnitude / math.max(1, ctx.radius), 0, 1)
	SgKit.after(far * RUN * 0.6, function()
		local chest = SgKit.point(who, "chest")
		if not chest then
			return
		end
		gird(ctx, who, 2.2)
		Fx.spray(ctx, chest, "glow", AMBER, 1, {
			speed = { 0, 0 },
			life = { 0.8, 0.8 },
			sizeSeq = ns(0, 3.5, 0.15, 6, 0.3, 4.6, 0.42, 6.4, 1, 7),
			alphaSeq = ns(0, 0.35, 0.3, 0.6, 0.4, 0.4, 1, 1),
			exact = true,
			emission = 0.5,
		})
		Fx.spray(ctx, chest - UP * 1.5, "spark", PALE, 10, {
			area = V(3, 1, 3),
			dir = UP,
			spread = 8,
			speed = { 6, 12 },
			drag = 1,
			life = { 0.5, 0.85 },
			size = { 1.7, 0.3 },
			parallel = true,
		})
	end)
end

return { pieces = pieces }
