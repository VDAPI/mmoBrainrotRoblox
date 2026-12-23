--!strict
-- Radiance's pieces (Data/SkillFx/radiance). The motion: the light is gathered low before the left hip (0.13), the scepter
-- climbs and stands straight up at the hit (0.30) while the left hand sends the light over the ground. A staff strikes the
-- ground with its foot at 0.20 first.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local NOON = 9 -- studs over the ground the sun stands
local SUN = 2.6 -- its radius
local RUN = 0.24 -- seconds the light takes to the edge
local DOWN = 1 -- seconds until it has set
-- where its shafts reach the ground (degrees; uneven on purpose)
local SHAFTS = { 12, 74, 121, 186, 243, 307 }

-- The share (0..1) of `seconds` that has passed since the call, read every frame.
local function clock(seconds: number): () -> number
	local now = 0
	SgKit.over(seconds, function(u: number): boolean?
		now = u
		return nil
	end)
	return function(): number
		return now
	end
end

pieces.radiance_dawn = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	local live = math.max(0.05, ctx.seconds - 0.02)
	local grown = clock(live)
	-- the disc of the sun rides up on the weapon's head, amber turning pale gold
	for i, share in { 0, 0.33, 0.66 } do
		SgKit.after(live * share, function()
			Fx.stream(ctx, tip, "glow", c.HOLY:Lerp(c.HOLY_PALE, (i - 1) / 2), 60, live * 0.34, {
				speed = { 0, 0.2 },
				life = { 0.08, 0.12 },
				size = { 1 + i * 0.9, 1.2 + i * 1.1 },
				alpha = { 0.2, 1 },
				locked = true,
				emission = 0.7,
			})
		end)
	end
	SgKit.standDisc(
		function(): Vector3?
			local t = tip()
			return if t then t.Position else nil
		end,
		"rays",
		2.6,
		c.HOLY_PALE,
		{
			seconds = live,
			from = 0.2,
			grow = 1,
			fadeIn = 0.08,
			alpha = 0.2,
			roll = 1.5,
		}
	)
	Fx.gather(ctx, tip, "spark", c.HOLY_PALE, 3.6, 70, live * 0.8, {
		life = { 0.14, 0.2 },
		size = { 1.2, 0.5 },
		squash = -0.4,
		parallel = true,
	})
	-- a staff knocks on the ground
	Fx.beat(ctx, 0.1, function()
		local foot = SgKit.point(ctx.caster, "foot")
		if foot and grown() > 0 then
			local g = SgKit.ground(foot)
			if foot.Y - g.Y < 1.3 then
				Fx.ring(ctx, g + UP * 0.3, "spark", c.HOLY_PALE, 14, 12, { life = { 0.2, 0.35 }, size = { 0.8, 0.1 } })
			end
		end
	end)
end

pieces.radiance_noon = function(ctx: Fx.Ctx)
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	local tip = SgKit.point(ctx.caster, "tip") or g + UP * 7
	local start = V(tip.X, math.max(tip.Y, g.Y + 5), tip.Z)
	local noon = V(g.X, g.Y + NOON, g.Z)
	local now = 0
	SgKit.over(DOWN, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	local function sun(): Vector3?
		local up = math.clamp(now / 0.08, 0, 1)
		local set = math.clamp((now - 0.5) / 0.5, 0, 1)
		return start:Lerp(noon, 1 - (1 - up) * (1 - up)) - UP * 2.4 * set * set
	end
	local function frame(): CFrame?
		local p = sun()
		return if p then CFrame.new(p) else nil
	end
	SgKit.standDisc(
		sun,
		"rays",
		SUN * 2.3,
		c.HOLY,
		{ seconds = DOWN, from = 0.55, grow = 0.1, alpha = 0.05, roll = 0.35 }
	)
	-- its body: two glows make a disc with a soft rim
	Fx.stream(ctx, frame, "glow", c.HOLY_PALE, 26, 0.7, {
		speed = { 0, 0 },
		life = { 0.14, 0.16 },
		size = { SUN * 2, SUN * 1.9 },
		alpha = { 0.25, 0.7 },
		locked = true,
		emission = 0.7,
	})
	SgKit.after(0.05, function()
		Fx.pop(ctx, noon, "glow", c.HOLY_PALE, SUN * 3.4, 0.12, { emission = 0.6 })
	end)
	Fx.light(ctx, noon - UP, c.HOLY_PALE, 30, 2, 0.7)
	-- shafts of light walk out over the ground with the edge
	local r = ctx.radius
	local run = clock(RUN)
	for i, deg in SHAFTS do
		if ctx.simple and i % 2 == 0 then
			continue
		end
		local a = math.rad(deg)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.HOLY_PALE, {
			core = true,
			width = 0.25,
			width1 = 2.1,
			seconds = 0.62,
			hold = 0.35,
			alpha = 0.6,
			emission = 0.6,
			brightness = 1.1,
			-- (their ends are under the ground: no cut edges)
			follow = function(): (Vector3?, Vector3?)
				local p = sun()
				if not p then
					return nil, nil
				end
				local out = r * (0.12 + 0.85 * run())
				local turn = a + now * 0.25
				return p, g + V(math.cos(turn) * out * 1.06, -0.6, math.sin(turn) * out)
			end,
		})
	end
end

pieces.radiance_edge = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	-- the border of the light runs over the ground to the true edge, the warm ground behind it
	SgKit.disc(g, "dustRing", r * 1.12, c.HOLY_PALE, {
		seconds = 0.5,
		from = 0.1,
		grow = RUN / 0.5,
		fadeIn = 0.02,
		alpha = 0.05,
		lift = 0.2,
	})
	SgKit.disc(g, "glow", r * 1.3, c.HOLY, {
		seconds = 1.3,
		from = 0.15,
		grow = RUN / 1.3,
		fadeIn = 0.02,
		alpha = 0.22,
		lift = 0.1,
	})
	-- long rays along the ground (drag 3: about speed x 0.25 in this time)
	Fx.ring(ctx, g + UP * 0.9, "spark", c.HOLY_PALE, 30, r * 3.6, {
		drag = 3,
		spread = 3,
		life = { 0.26, 0.36 },
		sizeSeq = ns(0, 2, 0.4, 4.5, 1, 1.5),
		alphaSeq = ns(0, 0.1, 0.5, 0.25, 1, 1),
		colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.35),
		squash = -0.35,
		parallel = true,
	})
	Fx.ring(ctx, g + UP * 0.5, "smoke", c.DUST:Lerp(c.HOLY_PALE, 0.5), 26, r * 4.2, {
		drag = 4,
		spread = 4,
		life = { 0.45, 0.8 },
		sizeSeq = ns(0, 1, 0.4, 2.4, 1, 3),
		alphaSeq = ns(0, 0.4, 0.4, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0.3,
	})
end

pieces.radiance_warmth = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	SgKit.after(RUN * 0.6, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local a = SgKit.rng:NextNumber(0, math.pi * 2)
				local d = r * math.sqrt(SgKit.rng:NextNumber(0.05, 0.95))
				return CFrame.new(g + V(math.cos(a) * d, 0.5, math.sin(a) * d))
			end,
			"spark",
			c.HOLY_PALE,
			80,
			0.6,
			{
				colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.4),
				speed = { 3, 7 },
				spread = 10,
				life = { 0.6, 1.1 },
				size = { 0.9, 0.1 },
			}
		)
	end)
end

return { pieces = pieces }
