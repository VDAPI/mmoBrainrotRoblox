--!strict
-- Resurrection's pieces (Data/SkillFx/resurrection). The motion starts with the event (hit = 0): 0.23 the forearms go under the
-- load, 0.32-0.58 he strains it off the ground, 0.66 a dip, 0.80 thrown up to the chest, 0.92 set on its feet. Two arms of
-- light scoop the fallen up in the same time, then open into a dawn.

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

local GRIP = 0.23
local SET = 0.92
local FADE = 0.65
-- the load's height over the ground: { seconds, studs }
local LOAD =
	{ { 0, -1.6 }, { GRIP, 0.2 }, { 0.32, 0.3 }, { 0.58, 1.5 }, { 0.66, 1.2 }, { 0.8, 3 }, { SET, 2.6 }, { 9, 2.6 } }

local PALE = c.HOLY_CREAM

local function loadAt(t: number): number
	for i = 2, #LOAD do
		local a, b = LOAD[i - 1], LOAD[i]
		if t <= b[1] then
			local u = math.clamp((t - a[1]) / (b[1] - a[1]), 0, 1)
			return a[2] + (b[2] - a[2]) * u * u * (3 - 2 * u)
		end
	end
	return LOAD[#LOAD][2]
end

pieces.resurrection_reach = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local me = Fx.feetOf(ctx)
	local body = Fx.body(ctx)
	-- the stamp
	Fx.ring(ctx, me + UP * 0.4, "smoke", c.DUST, 14, 14, {
		life = { 0.35, 0.6 },
		sizeSeq = ns(0, 0.8, 1, 2.4),
		alphaSeq = ns(0, 0.35, 0.5, 0.6, 1, 1),
		drag = 4.5,
		rot = { 0, 360 },
		emission = 0,
	})
	-- from both hands the light runs over the ground and under the body
	for _, sign in { -1, 1 } do
		local from = me + body.RightVector * sign * 1.4 + UP * 0.4
		local to = g + body.RightVector * sign * 1.8 + UP * 0.35
		local middle = from:Lerp(to, 0.5) + body.RightVector * sign * 1.6
		local path = SgKit.curve({ from, middle, to })
		SgKit.ribbon(path, GRIP - 0.03, c.HOLY_PALE, {
			width = 1,
			life = 0.3,
			to = c.HOLY,
			beams = 1,
			coreOnly = true,
			white = 0,
			brightness = 1.2,
		})
	end
	-- a slit of dawn opens under him
	SgKit.after(GRIP, function()
		Fx.light(ctx, g + UP * 1.5, c.HOLY_PALE, 20, 1.6, 0.7)
	end)
	SgKit.disc(g, "glow", 6.5, c.HOLY, {
		seconds = 1.2,
		from = 0.15,
		grow = 0.5,
		fadeIn = 0.15,
		alpha = 0.1,
		lift = 0.12,
	})
end

pieces.resurrection_cradle = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local turn = Fx.body(ctx).Rotation
	local base = SgKit.ground(at)
	local whole = SET + FADE
	local now = timer(whole)
	local feet = SgKit.follow(ctx.target, "feet")
	-- one arm: a deep U under the load that throws itself open at the end
	local function arm(back: number): (u: number) -> Vector3
		return function(u: number): Vector3
			local f = feet()
			if f then
				base = f.Position
			end
			local t = now()
			local o = math.clamp((t - SET + 0.04) / 0.3, 0, 1)
			o = o * (2 - o)
			local close = math.clamp(t / GRIP, 0, 1)
			local a = (u * 2 - 1) * math.rad(118 - 30 * o)
			local wide = 5.4 - 1.9 * close + 4.6 * o
			local deep = 3 + 4.5 * o
			local y = loadAt(t) + 1.7 - math.cos(a) * deep * 0.75 + 5.2 * o + (1 - math.cos(a)) * 1.6
			return base + turn:VectorToWorldSpace(V(math.sin(a) * wide, math.max(0.15, y), back * (1 - o * 0.6)))
		end
	end
	for _, back in { -1.1, 1.1 } do
		-- broad under the load, thin at the fingers
		for half = 0, 1 do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if back < 0 then c.HOLY_PALE else c.HOLY, {
				core = true,
				width = if half == 0 then 0.12 else 2,
				width1 = if half == 0 then 2 else 0.12,
				seconds = whole,
				hold = SET / whole,
				alpha = 0.03,
				brightness = 1.2,
				emission = 0.45,
				path = { fn = arm(back), u0 = half / 2, u1 = (half + 1) / 2, grow = 0 },
			})
		end
	end
	-- warm light on the body they carry, and drops of it running off below
	local function body(): CFrame?
		return CFrame.new(base + UP * (loadAt(now()) + 1.6))
	end
	SgKit.after(GRIP, function()
		Fx.stream(ctx, body, "glow", c.HOLY_PALE, 24, SET - GRIP, {
			speed = { 0, 0.2 },
			life = { 0.18, 0.24 },
			size = { 5, 5.6 },
			alpha = { 0.45, 1 },
			locked = true,
			emission = 0.5,
		})
		Fx.stream(ctx, body, "spark", c.HOLY_PALE, 80, SET - GRIP, {
			area = V(5, 0.4, 2.4),
			dir = -UP,
			spread = 20,
			speed = { 3, 8 },
			life = { 0.3, 0.5 },
			size = { 1.3, 0.2 },
			accel = V(0, -10, 0),
		})
	end)
end

pieces.resurrection_dawn = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(SET, function()
		-- the sun comes up behind him, half of it over the ground
		SgKit.standDisc(g + UP * 0.4, "rays", 12, c.HOLY_PALE, {
			seconds = 0.85,
			from = 0.35,
			grow = 0.35,
			alpha = 0.02,
			hold = 0.3,
			roll = 0.5,
			to = c.HOLY,
		})
		Fx.pop(ctx, g + UP * 3, "glow", PALE, 11, 0.14, { emission = 0.6 })
		Fx.light(ctx, g + UP * 5, PALE, 34, 2.4, 0.9)
		SgKit.disc(g, "dustRing", 10, c.HOLY_PALE, {
			seconds = 0.55,
			from = 0.2,
			grow = 0.5,
			fadeIn = 0.02,
			alpha = 0.05,
			lift = 0.2,
		})
		Fx.ring(ctx, g + UP * 0.8, "spark", c.HOLY_PALE, 26, 40, {
			drag = 3.5,
			life = { 0.3, 0.42 },
			sizeSeq = ns(0, 2, 0.4, 4.4, 1, 1.4),
			squash = -0.4,
			parallel = true,
		})
		Fx.spray(ctx, g + UP * 0.6, "spark", c.HOLY_PALE, 24, {
			area = V(3, 0.3, 3),
			dir = UP,
			spread = 16,
			speed = { 22, 44 },
			drag = 2.4,
			life = { 0.5, 0.9 },
			sizeSeq = ns(0, 2, 0.3, 4, 1, 0.5),
			colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.35),
			squash = -0.5,
			parallel = true,
		})
	end)
end

pieces.resurrection_warmth = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(SET, function()
		SgKit.disc(g, "glow", 9, c.HOLY, {
			seconds = 1.8,
			from = 0.6,
			grow = 0.12,
			fadeIn = 0.03,
			alpha = 0.25,
			hold = 0.3,
			lift = 0.1,
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.4), "glow", c.HOLY_PALE, 34, 1, {
			area = V(10, 0.2, 10),
			colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.4),
			speed = { 3, 7 },
			spread = 8,
			life = { 0.8, 1.4 },
			size = { 1.2, 0.2 },
			emission = 0.7,
		})
	end)
end

return { pieces = pieces }
