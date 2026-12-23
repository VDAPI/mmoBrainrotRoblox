--!strict
-- Mighty Strike's pieces (Data/SkillFx/mightyStrike). The motion: the blade is cocked behind the right shoulder at 0.18,
-- comes down the diagonal at the hit (0.30) and is at the left hip 0.03 s later.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local V = Vector3.new
local pieces: { [string]: Fx.Piece } = {}

-- The blade's course (tools/anim/film/kin.py), x right, y up, -z ahead; bowed out to the sides, because the game's camera
-- looks along the cut and the true course is a straight line there.
local COURSE = { V(3.6, 4.7, -1.6), V(2.7, 3.7, -4.2), V(0.5, 1.8, -5.8), V(-3, -0.7, -4.7), V(-4.6, -1.7, -1.4) }
local ALONG = V(-1, -0.3, -0.3) -- the way it moves as it bites

local function bitten(ctx: Fx.Ctx): Vector3
	return ctx.at or (Fx.body(ctx) * CFrame.new(0, 0.8, -4.5)).Position
end

pieces.mightyStrike_whet = function(ctx: Fx.Ctx)
	Fx.beat(ctx, 0.2, function()
		local grip, tip = Fx.follow(ctx, "grip"), Fx.follow(ctx, "tip")
		local share = 0
		SgKit.over(0.08, function(u: number): boolean?
			share = u
			return nil
		end)
		Fx.stream(
			ctx,
			function(): CFrame?
				local a, b = grip(), tip()
				return if a and b then a:Lerp(b, share) else nil
			end,
			"glow",
			c.STEEL,
			90,
			0.09,
			{
				speed = { 0, 0 },
				life = { 0.06, 0.09 },
				size = { 1.3, 0.4 },
				alpha = { 0.15, 1 },
			}
		)
	end)
	Fx.beat(ctx, 0.14, function()
		local tip = Fx.follow(ctx, "tip")()
		if tip then
			Fx.pop(ctx, tip.Position, "star", c.STEEL, 2.4, 0.07, { rot = { 0, 0 } })
		end
	end)
end

pieces.mightyStrike_bite = function(ctx: Fx.Ctx)
	local at, body = bitten(ctx), Fx.body(ctx)
	Fx.pop(ctx, at, "hitStar", c.HOT, 4.4, 0.09)
	Fx.light(ctx, at, c.HOT, 11, 1.6, 0.16)
	Fx.spray(ctx, at, "spark", c.SPARK, 20, {
		dir = body:VectorToWorldSpace(ALONG),
		spread = 24,
		speed = { 18, 44 },
		drag = 4,
		life = { 0.24, 0.45 },
		sizeSeq = Fx.ns(0, 1.4, 0.3, 2.6, 1, 0.4),
		alphaSeq = Fx.ns(0, 0, 0.6, 0.15, 1, 1),
		colorSeq = Fx.cs(c.GOLD_PALE, c.SPARK, c.HEAT, 0.3),
		parallel = true,
		squash = -0.5,
		accel = V(0, -20, 0),
	})
	Fx.dust(ctx, at, c.STEEL_DEEP, 5, 1.7, {
		dir = body:VectorToWorldSpace(ALONG),
		spread = 30,
		life = { 0.3, 0.5 },
	})
end

pieces.mightyStrike_sickle = function(ctx: Fx.Ctx)
	SgKit.strikePath(Fx.body(ctx), COURSE, 0.1, {
		body = c.STEEL_DEEP:Lerp(c.STEEL, 0.45),
		tail = c.STEEL_DARK,
		edge = c.HOT,
		edgeTail = c.STEEL,
		edgeWhite = 0.1,
		width = 2,
		edgeWidth = 0.42,
		life = 0.24,
		alpha = 0.15,
		pre = 0.07,
		beams = 2,
		simple = ctx.simple,
	})
end

pieces.mightyStrike_cut = function(ctx: Fx.Ctx)
	local frame, fallback = Fx.body(ctx), bitten(ctx)
	local centre = SgKit.centreOf(ctx.target)
	-- on the side of the enemy the blow came from, so it lies on the body
	local face = frame:VectorToWorldSpace(V(0, 0.3, 0.6))
	local half = frame:VectorToWorldSpace(V(1.15, 1.45, 0))
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.SPARK, {
		core = true,
		width = 0.32,
		width1 = 0.08,
		seconds = 0.6,
		hold = 0.35,
		emission = 0.8,
		brightness = 1.2,
		follow = function(): (Vector3?, Vector3?)
			local p = (if ctx.target then centre() else fallback)
			if not p then
				return nil, nil
			end
			return p + face - half, p + face + half
		end,
	})
end

return { pieces = pieces }
