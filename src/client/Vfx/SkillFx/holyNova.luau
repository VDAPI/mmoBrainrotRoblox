--!strict
-- Holy Nova's pieces (Data/SkillFx/holyNova). The motion: he folds round a spark of light (a tight ball in the air at 0.22),
-- breaks open at 0.26 and is a star 0.9 studs over the ground at the hit (0.30); it hangs until 0.42. The spikes are never
-- level with each other nor square: seven of uneven length and angle.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local HANG = 0.12 -- the sparks stay in the air with him
-- Each spike: degrees round him (+ left, 0 ahead), degrees over the ground, share of the reach, width
local SPIKES = {
	{ 58, 41, 0.92, 1.7 },
	{ -49, 52, 0.85, 1.9 },
	{ 104, -7, 1, 1.5 },
	{ -118, -9, 0.95, 1.4 },
	{ 14, 6, 1, 1.6 },
	{ 171, 24, 0.9, 1.5 },
	{ -14, 78, 0.8, 1.6 },
}

pieces.holyNova_breath = function(ctx: Fx.Ctx)
	local chest = Fx.follow(ctx, "chest")
	local live = math.max(0.05, ctx.seconds - 0.08)
	Fx.gather(ctx, chest, "spark", c.HOLY_PALE, 6.5, 110, live * 0.8, {
		life = { 0.16, 0.24 },
		size = { 2, 0.6 },
		squash = -0.45,
		parallel = true,
	})
	Fx.gather(ctx, chest, "glow", c.HOLY, 4, 40, live * 0.8, {
		life = { 0.14, 0.2 },
		size = { 1.6, 0.5 },
		emission = 0.6,
	})
	-- the hush: only a spark is left
	Fx.beat(ctx, 0.08, function()
		Fx.stream(ctx, chest, "glow", c.HOLY_CREAM, 60, 0.06, {
			speed = { 0, 0 },
			life = { 0.03, 0.04 },
			size = { 1.3, 1 },
			locked = true,
		})
	end)
end

pieces.holyNova_star = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local body = Fx.body(ctx)
	local g = SgKit.ground(ctx.at or body.Position)
	local middle = V(g.X, g.Y + 3.7, g.Z)
	Fx.pop(ctx, middle, "glow", c.HOLY_CREAM, 7.5, 0.1, { emission = 0.7 })
	Fx.light(ctx, middle, c.HOLY_PALE, 32, 2.6, 0.5)
	for i, s in SPIKES do
		if ctx.simple and i > 5 then
			continue
		end
		local turn, lift = math.rad(s[1]), math.rad(s[2])
		local dir = V(-math.sin(turn) * math.cos(lift), math.sin(lift), -math.cos(turn) * math.cos(lift))
		SgKit.spike(middle, body:VectorToWorldSpace(dir), r * s[3], s[4], if i % 2 == 0 then c.HOLY else c.HOLY_PALE, {
			grow = 0.06,
			seconds = 0.3 + 0.02 * i,
			hold = 0.45,
			emission = 0.5,
			brightness = 1.2,
		})
	end
	-- splinters between the spikes, in every direction
	Fx.spray(ctx, middle, "spark", c.HOLY_PALE, 34, {
		speed = { r * 3, r * 6.5 },
		drag = 5,
		life = { 0.25, 0.42 },
		sizeSeq = ns(0, 2, 0.4, 4, 1, 1),
		colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.35),
		squash = -0.4,
		parallel = true,
	})
end

pieces.holyNova_edge = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	-- gold outside (it burns), green inside (it heals)
	SgKit.disc(g, "dustRing", r * 1.2, c.HOLY_PALE, {
		seconds = 0.75,
		from = 0.15,
		grow = 0.16,
		fadeIn = 0.02,
		alpha = 0.02,
		hold = 0.35,
		to = c.HOLY,
		lift = 0.2,
	})
	SgKit.disc(g, "glow", r * 1.05, c.HEAL, {
		seconds = 1.2,
		from = 0.2,
		grow = 0.12,
		fadeIn = 0.02,
		alpha = 0.15,
		hold = 0.3,
		lift = 0.1,
	})
	Fx.ring(ctx, g + UP * 0.7, "smoke", c.DUST:Lerp(c.HOLY_PALE, 0.35), 26, r * 4.6, {
		drag = 4.5,
		life = { 0.45, 0.8 },
		sizeSeq = ns(0, 1.2, 0.4, 2.8, 1, 3.6),
		alphaSeq = ns(0, 0.35, 0.4, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0.2,
	})
	-- tongues of light along the edge
	SgKit.after(0.08, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local a = SgKit.rng:NextNumber(0, math.pi * 2)
				return CFrame.new(g + V(math.cos(a) * r * 0.97, 0.8, math.sin(a) * r * 0.97))
			end,
			"spark",
			c.HOLY_PALE,
			260,
			0.14,
			{
				dir = UP,
				spread = 6,
				speed = { 6, 12 },
				life = { 0.25, 0.45 },
				sizeSeq = ns(0, 1.4, 0.3, 3.2, 1, 0.8),
				squash = -0.3,
				emission = 0.8,
			}
		)
	end)
end

pieces.holyNova_rain = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	-- the star's light hangs a moment in the air, then sinks as gold and green
	for i, color in { c.HOLY_PALE, c.HEAL } do
		Fx.spray(ctx, g + UP * 4, "glow", color, 16, {
			area = V(r * 1.4, 5, r * 1.4),
			speed = { 0, 0.6 },
			life = { 0.75 + HANG, 1.2 + HANG },
			sizeSeq = ns(0, 0.2, 0.12, 1.5, 0.7, 0.9, 1, 0.1),
			alphaSeq = ns(0, 0.3, 0.7, 0.2, 1, 1),
			accel = V(0, if i == 1 then -7 else -5, 0),
			emission = 0.7,
		})
	end
end

return { pieces = pieces }
