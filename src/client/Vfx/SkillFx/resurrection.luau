--!strict
-- Resurrection's pieces (Data/SkillFx/resurrection). The motion starts with the event (hit = 0): 0.23 the forearms go under the
-- load, 0.32-0.58 he strains it off the ground, 0.66 a dip, 0.80 thrown up to the chest, 0.92 set on its feet. Five
-- ribbons of light wind up round the fallen; a figure of light is lifted out of the ground, comes down into the body, and
-- the ribbons are let go into a golden wave and long streaks.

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
local PALE = c.HOLY_CREAM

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
	local run = timer(GRIP + 0.05)
	for _, sign in { -1, 1 } do
		local from = me + body.RightVector * sign * 1.4 + UP * 0.5
		local to = g + body.RightVector * sign * 2 + UP * 0.4
		local path = SgKit.curve({ from, from:Lerp(to, 0.5) + body.RightVector * sign * 1.6, to })
		Fx.stream(
			ctx,
			function(): CFrame?
				return CFrame.new(path(math.min(1, run() / GRIP)))
			end,
			"glow",
			c.HOLY_PALE,
			110,
			GRIP,
			{
				speed = { 0, 0.6 },
				life = { 0.22, 0.36 },
				size = { 1.7, 0.5 },
				alpha = { 0.1, 1 },
				to = c.HOLY,
				emission = 0.6,
			}
		)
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

-- The ribbons of light round the fallen: where they leave the ground (degrees), how high they reach, how wide they are
-- there, how far they wind round him, when they start.
local RIBBONS = {
	{ deg = 20, high = 5.6, wide = 0.95, wind = 130, at = 0.06 },
	{ deg = 200, high = 6, wide = 1, wind = 125, at = 0.08 },
	{ deg = 95, high = 4, wide = 0.75, wind = 150, at = 0.12 },
	{ deg = 285, high = 4.5, wide = 0.8, wind = 140, at = 0.14 },
	{ deg = 140, high = 3.2, wide = 0.65, wind = 160, at = 0.18 },
}
local RISE = 0.42 -- the figure of light leaves the ground
local TOP = 0.76 -- it is highest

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
	for i, ribbon in RIBBONS do
		if ctx.simple and i % 2 == 0 then
			continue
		end
		SgKit.after(ribbon.at, function()
			-- it winds up round him out of the ground, closer as he strains; at the end it is let go, up and outwards.
			-- Its root is under the ground and its end is a point: no cut edges
			local function wind(u: number): Vector3
				local f = feet()
				if f then
					base = f.Position
				end
				local t = now()
				local close = math.clamp((t - GRIP) / (TOP - GRIP), 0, 1)
				local o = math.clamp((t - SET + 0.03) / 0.4, 0, 1)
				o = o * (2 - o)
				local out = 2.9
					- 0.7 * close
					+ 0.25 * math.sin(t * 6 + i * 1.9) * u
					- 0.5 * u * (1 - o)
					+ (0.8 + 4 * u) * o
				local a = math.rad(ribbon.deg + ribbon.wind * u * (1 - 0.55 * o) + 45 * t)
				local y = -0.4 + ribbon.high * (0.7 + 0.45 * close) * u ^ 1.15 * (1 + 0.15 * o)
				return base + V(math.cos(a) * out, y, math.sin(a) * out)
			end
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if i % 2 == 0 then c.HOLY else c.HOLY_PALE, {
				core = true,
				width = ribbon.wide,
				width1 = 0,
				seconds = whole - ribbon.at,
				hold = (SET - ribbon.at) / (whole - ribbon.at),
				alpha = 0.1,
				brightness = 1.15,
				emission = 0.45,
				segments = 20,
				path = { fn = wind, u0 = 0, u1 = 1, grow = 0.3 },
			})
		end)
	end
	-- how high the figure's feet are over the ground: out of the ground, over the body, then down into it
	local function lift(): number
		local t = now()
		local up = math.clamp((t - RISE) / (TOP - RISE), 0, 1)
		local down = math.clamp((t - TOP - 0.04) / (SET + 0.02 - TOP), 0, 1)
		return -4.8 + 9.6 * up * (2 - up) - 4.8 * down * down
	end
	SgKit.after(RISE, function()
		local seconds = SET + 0.05 - RISE
		local function up(y: number, x: number?): Vector3
			return base + turn:VectorToWorldSpace(V(x or 0, y + lift(), 0))
		end
		-- the trunk, wide at the shoulders
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.HOLY_PALE, {
			core = true,
			width = 0.85,
			width1 = 1.45,
			seconds = seconds,
			hold = 0.9,
			alpha = 0.05,
			brightness = 1.2,
			emission = 0.5,
			follow = function(): (Vector3?, Vector3?)
				return up(2), up(3.95)
			end,
		})
		-- both arms in one line over the shoulders, hanging a little away from it
		local arms = SgKit.curve({ V(-1.6, 1.9, 0), V(-1.25, 3.25, 0), V(0, 4, 0), V(1.25, 3.25, 0), V(1.6, 1.9, 0) })
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.HOLY_PALE, {
			core = true,
			width = 0.6,
			seconds = seconds,
			hold = 0.9,
			alpha = 0.05,
			brightness = 1.2,
			emission = 0.5,
			path = {
				fn = function(u: number): Vector3
					local p = arms(u)
					return up(p.Y, p.X)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
		-- the head, the two legs (soft: the light is thinnest there) and the light round it all
		for _, part in
			{
				{ x = 0, y = 4.75, size = 2, squash = 0, tint = PALE, alpha = 0 },
				{ x = -0.5, y = 1.1, size = 1.25, squash = -0.65, tint = c.HOLY_PALE, alpha = 0 },
				{ x = 0.5, y = 1.1, size = 1.25, squash = -0.65, tint = c.HOLY_PALE, alpha = 0 },
				{ x = 0, y = 3, size = 5, squash = -0.4, tint = c.HOLY, alpha = 0.55 },
			}
		do
			Fx.stream(
				ctx,
				function(): CFrame?
					return CFrame.new(up(part.y, part.x))
				end,
				"glow",
				part.tint,
				50,
				seconds,
				{
					speed = { 0, 0 },
					life = { 0.06, 0.08 },
					size = { part.size, part.size },
					squash = part.squash,
					alpha = { part.alpha, 0.5 + part.alpha / 2 },
					locked = true,
					exact = true,
					emission = 0.6,
				}
			)
		end
		-- light running off it below
		Fx.stream(
			ctx,
			function(): CFrame?
				return CFrame.new(up(1.6))
			end,
			"spark",
			c.HOLY_PALE,
			90,
			seconds,
			{
				area = V(3, 2, 1.5),
				dir = -UP,
				spread = 20,
				speed = { 3, 9 },
				life = { 0.3, 0.55 },
				size = { 1.4, 0.2 },
				accel = V(0, -12, 0),
			}
		)
	end)
end

pieces.resurrection_dawn = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(SET, function()
		-- the figure is in the body: one hard flash, then the wave
		Fx.pop(ctx, g + UP * 3, "rays", c.HOLY_PALE, 14, 0.18, { emission = 0.7 })
		Fx.pop(ctx, g + UP * 3, "glow", PALE, 9, 0.14, { emission = 0.6 })
		Fx.light(ctx, g + UP * 5, PALE, 34, 2.4, 0.9)
		SgKit.disc(g, "dustRing", 8, c.HOLY, {
			seconds = 0.7,
			from = 0.15,
			grow = 0.26,
			fadeIn = 0.02,
			alpha = 0,
			hold = 0.5,
			edge = true,
			lift = 0.2,
		})
		Fx.ring(ctx, g + UP * 0.8, "spark", c.HOLY_PALE, 24, 60, {
			drag = 3.5,
			life = { 0.22, 0.34 },
			sizeSeq = ns(0, 2, 0.4, 4.4, 1, 1.4),
			squash = -0.4,
			parallel = true,
		})
	end)
	-- ten long streaks go up out of the wave, one after another
	SgKit.after(SET + 0.08, function()
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 1), "spark", c.HOLY_PALE, 26, 0.4, {
			area = V(8, 0.4, 8), -- (a cylinder would pour them outwards)
			dir = UP,
			spread = 3,
			speed = { 9, 17 },
			drag = 0.8,
			life = { 0.45, 0.6 },
			sizeSeq = ns(0, 2, 0.3, 5, 1, 2),
			colorSeq = Fx.cs(PALE, c.HOLY_PALE, c.HOLY, 0.35),
			squash = -0.5,
			parallel = true,
			exact = true,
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
