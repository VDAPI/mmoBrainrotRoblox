--!strict
-- Aura of Endurance's pieces (Data/SkillFx/auraOfEndurance). The motion: 0.29 the mace up and the left fist far out, at the
-- hit (0.40) the stamp and the fist on the chest, a second, smaller beat at 0.65.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Clock = require(script.Parent.Parent.Clock)
local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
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
local BAND = 1.5 -- its height
local CHEST = 3.4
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
	-- One beat: a band of light at the height of the chest runs out to `reach`, sparks thrown along with it. The first is
	-- `band` studs thick (four beams with a hot line over them), the second only the line and its sparks.
	local function beat(reach: number, strong: boolean)
		local at = g + UP * CHEST
		local started = Clock.now() -- (read as it is drawn: a frame late is a stud and a half behind the line)
		local function radius(): number
			local k = math.clamp((Clock.now() - started) / RUN, 0, 1)
			return 1.2 + (reach - 1.2) * k * (2 - k)
		end
		if strong then
			local pieces4 = if ctx.simple then 3 else 4
			for i = 1, pieces4 do
				SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", AMBER, {
					core = true,
					width = BAND,
					seconds = RUN + 0.1,
					hold = 0.45,
					alpha = 0.45,
					emission = 0.5,
					brightness = 1.1,
					path = {
						fn = function(u: number): Vector3?
							local a = (i + u) / pieces4 * math.pi * 2
							local r = radius()
							return at + V(math.cos(a) * r, 0, math.sin(a) * r)
						end,
						u0 = 0,
						u1 = 1.002,
						grow = 0,
					},
				})
			end
		end
		SgKit.standDisc(at, "ring", reach, PALE, {
			normal = UP,
			seconds = RUN + 0.1,
			from = 1.2 / reach,
			grow = RUN / (RUN + 0.1),
			alpha = if strong then 0.05 else 0.25,
			hold = 0.45,
			edge = true,
		})
		-- sparks in the band, flying as fast as it runs
		Fx.ring(ctx, at, "spark", PALE, if strong then 44 else 22, reach * 2.6, {
			colorSeq = Fx.cs(PALE, AMBER, EMBER, 0.4),
			area = V(1.6, BAND, 1.6),
			drag = 1.9,
			spread = 5,
			speed = { reach * 2.2, reach * 3.4 },
			life = { RUN * 0.8, RUN * 1.4 },
			sizeSeq = ns(0, 1.4, 0.3, if strong then 3 else 2.2, 1, 0.8),
			alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
			parallel = true,
			emission = 0.7,
		})
	end
	beat(ctx.radius, true)
	SgKit.after(SECOND, function()
		beat(ctx.radius * 0.6, false)
		local chest = SgKit.point(ctx.caster, "chest")
		if chest then
			Fx.pop(ctx, chest, "rays", PALE, 6, 0.1, { emission = 0.6 })
			Fx.light(ctx, chest + UP, AMBER, 20, 1.5, 0.5)
		end
	end)
end

-- The hoop then stays on the belt, faint, as long as the aura is on him (its "EffectSources"): one image each.
local STAYS = 0.7 -- its transparency
local newest: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any -- a new cast takes over from the old hoop

local function keep(ctx: Fx.Ctx, who: Model?, reach: number)
	if not who then
		return
	end
	local mark = (newest[who] or 0) + 1
	newest[who] = mark
	local feet = SgKit.follow(who, "feet")
	local usual = math.max(2, tonumber(ctx.skill.duration) or 60)
	local started = Clock.now()
	local seen, looked, on = false, 0, true
	SgKit.after(0.75, function()
		SgKit.standDisc(
			function(): Vector3?
				local f = feet()
				return if f then f.Position + UP * 2.5 else nil
			end,
			"ring",
			reach,
			AMBER,
			{
				normal = UP,
				seconds = usual * 2,
				fadeIn = 0.25,
				alpha = STAYS,
				hold = 1,
				edge = true,
				live = function(): boolean
					local t = Clock.now() - started
					if t - looked > 0.2 then
						looked = t
						local source = EffectStack.decodeSources(who:GetAttribute("EffectSources")).statBuff
						local held = source == "auraOfEndurance"
						on = held or (not seen and t < 2)
						seen = seen or held
					end
					return on and newest[who] == mark
				end,
			}
		)
	end)
end

-- A hoop of light closes on the belt and beats twice there, like the heart it answers.
local function gird(_ctx: Fx.Ctx, who: Model?, reach: number)
	local feet = SgKit.follow(who, "feet")
	local now = timer(1)
	local function at(a: number): Vector3?
		local f = feet()
		if not f then
			return nil
		end
		local t = now()
		local function pulse(from: number, much: number): number
			return much * math.sin(math.clamp((t - from) / 0.22, 0, 1) * math.pi)
		end
		local r = reach * (1.7 - 0.7 * math.clamp(t / 0.1, 0, 1)) + pulse(0.12, 0.55) + pulse(0.12 + SECOND, 0.4)
		return f.Position + V(math.cos(a) * r, 2.5, math.sin(a) * r)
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
	keep(ctx, ctx.caster, 2.2)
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
		keep(ctx, who, 2.2)
		Fx.spray(ctx, chest, "glow", AMBER, 1, {
			speed = { 0, 0 },
			life = { 0.3, 0.3 },
			size = { 4.4, 5.4 },
			alphaSeq = ns(0, 0.15, 0.4, 0.35, 1, 1),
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
