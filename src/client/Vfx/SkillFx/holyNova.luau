--!strict
-- Holy Nova's pieces (Data/SkillFx/holyNova). The motion: he folds round a spark of light (a tight ball in the air at 0.22),
-- breaks open at 0.26 and hangs 0.9 studs over the ground at the hit (0.30) until 0.42. The light goes out sideways, a low
-- crown of seven uneven petals (nothing stands up: a sun with rays is Radiance's).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local HANG = 0.12 -- the sparks stay in the air with him
-- Each petal: degrees round him (+ left, 0 ahead), how high it arches, share of the reach, width at its root
local PETALS = {
	{ 12, 1.5, 0.98, 2.3 },
	{ 66, 2.3, 0.86, 2.6 },
	{ 113, 1.3, 1, 2.2 },
	{ 164, 2, 0.9, 2.5 },
	{ -146, 1.4, 0.97, 2.2 },
	{ -92, 2.2, 0.88, 2.6 },
	{ -40, 1.7, 0.95, 2.4 },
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
	Fx.pop(ctx, middle, "glow", c.HOLY_CREAM, 6.5, 0.1, { emission = 0.7 })
	Fx.light(ctx, middle, c.HOLY_PALE, 32, 2.6, 0.5)
	-- a low crown: the petals spring from his body, arch no higher than his head and bow to the ground at the edge
	local open = 0
	SgKit.over(0.55, function(_u: number, t: number): boolean?
		open = t
		return nil
	end)
	for i, s in PETALS do
		if ctx.simple and i % 2 == 0 then
			continue
		end
		local turn = math.rad(s[1])
		local out = body:VectorToWorldSpace(V(-math.sin(turn), 0, -math.cos(turn)))
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if i % 2 == 0 then c.HOLY else c.HOLY_PALE, {
			core = true,
			width = s[4],
			width1 = 0,
			seconds = 0.4 + 0.02 * i,
			hold = 0.4,
			alpha = 0.08,
			emission = 0.45,
			brightness = 1.15,
			segments = 18,
			path = {
				fn = function(u: number): Vector3
					local sunk = math.clamp((open - 0.12) / 0.35, 0, 1)
					local y = -1.1
						+ s[2] * (1 - 0.5 * sunk) * math.sin(math.min(1, u * 1.25) * math.pi * 0.8)
						- 1.9 * u * u
					return middle + out * (0.3 + (r * s[3] - 0.3) * u) + UP * y
				end,
				u0 = 0,
				u1 = 1,
				grow = 0.07,
			},
		})
	end
	-- small petals fly between them, low over the ground
	Fx.ring(ctx, middle - UP * 1.6, "petal", c.HOLY_PALE, 18, r * 4, {
		spread = 7,
		drag = 4,
		life = { 0.4, 0.65 },
		sizeSeq = ns(0, 0.8, 0.3, 1.9, 1, 0.9),
		alphaSeq = ns(0, 0.05, 0.6, 0.2, 1, 1),
		colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.35),
		accel = V(0, -5, 0),
		parallel = true,
		emission = 0.45,
	})
end

pieces.holyNova_edge = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	-- gold outside (it burns), green inside (it heals)
	SgKit.disc(g, "dustRing", r * 1.2, c.HOLY, {
		seconds = 0.75,
		from = 0.15,
		grow = 0.16,
		fadeIn = 0.02,
		alpha = 0.02,
		hold = 0.35,
		to = c.GOLD_DEEP,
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
	-- light spills on over the edge, low along the ground
	SgKit.after(0.08, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local a = SgKit.rng:NextNumber(0, math.pi * 2)
				local out = V(math.cos(a), 0, math.sin(a))
				local from = g + out * r * 0.86 + UP * 0.7
				return CFrame.lookAt(from, from + out)
			end,
			"spark",
			c.HOLY_PALE,
			260,
			0.14,
			{
				normal = Enum.NormalId.Front,
				spread = 8,
				speed = { 8, 15 },
				drag = 3,
				life = { 0.25, 0.45 },
				sizeSeq = ns(0, 1.4, 0.3, 2.6, 1, 0.8),
				parallel = true,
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
