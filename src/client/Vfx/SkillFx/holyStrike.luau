--!strict
-- Holy Strike's pieces (Data/SkillFx/holyStrike). The motion: the mace is behind the right hip at 0.12, low at the side at
-- 0.19, in the enemy at the hit (0.25) and over the head like a torch at 0.36-0.47. It reaches 12 studs, so the crescent
-- leaves the mace and runs out to the enemy.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local REACH = 4 -- studs ahead the mace's head itself is at the hit

pieces.holyStrike_kindle = function(ctx: Fx.Ctx)
	Fx.beat(ctx, 0.16, function()
		local tip = Fx.follow(ctx, "tip")
		-- it kindles as it falls and dims before the blow
		Fx.stream(ctx, tip, "glow", c.HOLY, 60, 0.11, {
			speed = { 0, 0.3 },
			life = { 0.08, 0.12 },
			size = { 2.8, 1.2 },
			alpha = { 0.3, 1 },
			emission = 0.7,
		})
		Fx.stream(ctx, tip, "spark", c.HOLY_PALE, 80, 0.12, {
			dir = -UP,
			spread = 60,
			speed = { 1, 5 },
			life = { 0.18, 0.32 },
			size = { 1.6, 0.4 },
			accel = V(0, -16, 0),
			parallel = true,
		})
	end)
end

pieces.holyStrike_clang = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at, "rays", c.HOLY_PALE, 7, 0.09)
	Fx.light(ctx, at, c.HOLY_PALE, 16, 2, 0.35)
end

pieces.holyStrike_swing = function(ctx: Fx.Ctx)
	local frame = Fx.body(ctx)
	local at = ctx.at or frame.Position
	local far = math.clamp((V(at.X, frame.Position.Y, at.Z) - frame.Position).Magnitude, REACH, 13) + 0.6
	-- both ends run out to nothing: a band cut square lay on the ground like a plank
	local line = SgKit.curve({
		V(3, -1.9, 0.8),
		V(2.1, -1.7, -far * 0.55),
		V(0.2, 0.6, -far),
		V(-2, 3.6, -far * 0.82),
	})
	local now = 0
	SgKit.over(0.3, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	local function fn(u: number): Vector3?
		local grow = REACH / far + (1 - REACH / far) * math.min(1, (now + 0.09) / 0.12)
		local p = line(u)
		return frame:PointToWorldSpace(V(p.X * grow, p.Y, p.Z * grow))
	end
	for k, look in { { 2, c.HOLY, 0.2, 0.3 }, { 0.6, c.HOLY_CREAM, 0, 0.8 } } :: { { any } } do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", look[2], {
			core = true,
			path = { fn = fn, u0 = if k == 1 then 0 else 0.15, u1 = 1, grow = 0 },
			width = look[1] * 0.25,
			width1 = look[1],
			ends = 0.38,
			seconds = if k == 1 then 0.26 else 0.18,
			hold = 0.25,
			alpha = look[3],
			emission = look[4],
			brightness = 1.2,
		})
	end
end

pieces.holyStrike_tone = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local right = SgKit.viewRight(Fx.look(ctx):Cross(UP))
	-- the bell he is struck like: its two flanks and its mouth, whole for a blink, then its three pieces fly apart
	local parts = {
		{
			line = { V(0.15, 7.6, 0), V(-1.5, 7, 0), V(-2.1, 4.4, 0), V(-3.7, 1.2, 0) },
			out = V(-2.4, 0.4, 0),
			tilt = 16,
		},
		{ line = { V(-0.15, 7.6, 0), V(1.5, 7, 0), V(2.1, 4.4, 0), V(3.7, 1.2, 0) }, out = V(2, 1.5, 0), tilt = -24 },
		{
			line = { V(-3.5, 1.1, 0), V(-1.2, 0.5, 0), V(1.2, 0.5, 0), V(3.5, 1.1, 0) },
			out = V(0.5, -0.3, 0),
			tilt = 6,
		},
	}
	local now = 0
	SgKit.over(0.5, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	for i, part in parts do
		local line = SgKit.curve(part.line)
		local function fn(u: number): Vector3?
			-- it swells with the tone, then breaks
			local swell = 0.82 + 0.18 * math.min(1, now / 0.05)
			local broken = math.clamp((now - 0.08) / 0.4, 0, 1)
			local away = 1 - (1 - broken) * (1 - broken)
			local p = CFrame.Angles(0, 0, math.rad(part.tilt * away)) * (line(u) - V(0, 4, 0)) * swell + V(0, 4, 0)
			p += part.out * away
			return g + right * p.X + UP * p.Y
		end
		for k, look in { { 1.1, c.HOLY, 0.15, 0.5 }, { 0.4, c.HOLY_CREAM, 0, 0.9 } } :: { { any } } do
			if ctx.simple and k == 2 then
				continue
			end
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", look[2], {
				core = true,
				path = { fn = fn, u0 = 0, u1 = 1, grow = 0 },
				width = look[1],
				width1 = look[1] * (if i == 3 then 1 else 1.5),
				ends = 0.16,
				seconds = if k == 1 then 0.42 else 0.22,
				hold = 0.3,
				alpha = look[3],
				emission = look[4],
				brightness = 1.25,
			})
		end
	end
	-- the ground gives the tone back
	SgKit.disc(g, "cracks", 3.2, c.HOLY, {
		seconds = 1.2,
		from = 0.5,
		grow = 0.06,
		fadeIn = 0.02,
		alpha = 0.1,
		hold = 0.4,
		to = c.GOLD_DEEP,
	})
	Fx.ring(ctx, g + UP * 0.6, "smoke", c.DUST:Lerp(c.HOLY_PALE, 0.4), 20, 20, {
		drag = 4,
		spread = 4,
		life = { 0.45, 0.8 },
		sizeSeq = ns(0, 0.9, 0.4, 2.3, 1, 3),
		alphaSeq = ns(0, 0.2, 0.5, 0.45, 1, 1),
		rot = { 0, 360 },
		emission = 0.1,
	})
end

pieces.holyStrike_shards = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local up = Fx.look(ctx) * 0.45 + UP
	Fx.spray(ctx, at, "spark", c.HOLY_PALE, 18, {
		dir = up,
		spread = 28,
		speed = { 18, 40 },
		drag = 3,
		life = { 0.35, 0.65 },
		sizeSeq = ns(0, 1.3, 0.3, 2.4, 1, 0.3),
		alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
		colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.4),
		accel = V(0, -26, 0),
		squash = -0.45,
		parallel = true,
	})
	-- pieces of the bell go up with the swing and come down
	SgKit.after(0.06, function()
		Fx.spray(ctx, at + UP, "iceShard", c.HOLY_PALE, 10, {
			dir = up,
			spread = 34,
			speed = { 14, 26 },
			drag = 0.8,
			life = { 0.7, 1.1 },
			sizeSeq = ns(0, 1.5, 0.7, 1.3, 1, 0.5),
			alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
			colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.4),
			rot = { 0, 360 },
			rotSpeed = { -360, 360 },
			accel = V(0, -40, 0),
			emission = 0.55,
		})
	end)
end

return { pieces = pieces }
