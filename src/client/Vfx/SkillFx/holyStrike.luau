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
			size = { 1.7, 0.7 },
			alpha = { 0.3, 1 },
			emission = 0.7,
		})
		Fx.stream(ctx, tip, "spark", c.HOLY_PALE, 80, 0.12, {
			dir = -UP,
			spread = 60,
			speed = { 1, 5 },
			life = { 0.18, 0.32 },
			size = { 0.45, 0.1 },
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
	Fx.pop(ctx, at, "hitStar", c.HOLY_CREAM, 2.8, 0.07)
	Fx.light(ctx, at, c.HOLY_PALE, 11, 1.6, 0.2)
end

pieces.holyStrike_swing = function(ctx: Fx.Ctx)
	local frame = Fx.body(ctx)
	local at = ctx.at or frame.Position
	local far = math.clamp((V(at.X, frame.Position.Y, at.Z) - frame.Position).Magnitude, REACH, 13) + 0.6
	SgKit.strikePath(
		frame,
		{ V(3, -2.2, 0.8), V(2.1, -1.8, -far * 0.55), V(0.2, 0.6, -far), V(-2, 3.6, -far * 0.82) },
		0.15,
		{
			body = c.HOLY,
			tail = c.GOLD_DEEP,
			edge = c.HOLY_CREAM,
			edgeTail = c.HOLY_PALE,
			width = 1.5,
			edgeWidth = 0.35,
			life = 0.18,
			alpha = 0.25,
			emission = 0.3,
			pre = 0.09,
			beams = 1,
			grow = { REACH / far, 1, 0.12 },
			simple = ctx.simple,
		}
	)
end

pieces.holyStrike_tone = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	-- (they face the camera: standing across the blow they would be two lines from the side)
	local function toll(size: number, color: Color3, seconds: number, alpha: number)
		Fx.spray(ctx, at, "ring", color, 1, {
			speed = { 0, 0 },
			life = { seconds, seconds },
			sizeSeq = ns(0, 1.2, 0.35, size * 0.72, 1, size),
			alphaSeq = ns(0, alpha, 0.45, alpha + 0.12, 1, 1),
			exact = true,
			emission = 0.7,
		})
	end
	toll(5, c.HOLY_PALE, 0.24, 0.05)
	SgKit.after(0.07, function()
		toll(8, c.HOLY, 0.3, 0.25)
	end)
end

pieces.holyStrike_torch = function(ctx: Fx.Ctx)
	local at = ctx.at
	if at then
		Fx.sparks(ctx, at, c.HOLY, 14, 24, {
			dir = Fx.look(ctx) * 0.5 + UP,
			spread = 26,
			life = { 0.35, 0.65 },
			size = { 0.5, 0.1 },
		})
	end
	-- (from the moment the mace is on high: on the way up it would only leave tatters of flame)
	SgKit.after(0.09, function()
		Fx.stream(ctx, Fx.follow(ctx, "tip"), "fire", c.HOLY, 40, 0.18, {
			colorSeq = Fx.cs(c.HOLY_PALE, c.HOLY, c.GOLD_DEEP, 0.3),
			speed = { 1.5, 3 },
			spread = 10,
			life = { 0.16, 0.28 },
			sizeSeq = ns(0, 1.3, 0.4, 1.9, 1, 0.4),
			alpha = { 0.15, 1 },
			rot = { -15, 15 },
			locked = true,
			emission = 0.45,
		})
	end)
end

return { pieces = pieces }
