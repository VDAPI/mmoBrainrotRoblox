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
local UP = Vector3.yAxis
local ns = Fx.ns
local ALONG = V(-1, -0.3, -0.3) -- the way it moves as it bites

local function bitten(ctx: Fx.Ctx): Vector3
	return ctx.at or (Fx.body(ctx) * CFrame.new(0, 0.8, -4.5)).Position
end

pieces.mightyStrike_whet = function(ctx: Fx.Ctx)
	Fx.beat(ctx, 0.24, function()
		local grip, tip = Fx.follow(ctx, "grip"), Fx.follow(ctx, "tip")
		local share = 0
		SgKit.over(0.12, function(u: number): boolean?
			share = u
			return nil
		end)
		-- the light runs up the steel and drags cold sparks after it
		Fx.stream(
			ctx,
			function(): CFrame?
				local a, b = grip(), tip()
				return if a and b then a:Lerp(b, share) else nil
			end,
			"glow",
			c.STEEL,
			110,
			0.13,
			{
				speed = { 0, 0 },
				life = { 0.08, 0.12 },
				size = { 1.9, 0.6 },
				alpha = { 0.1, 1 },
			}
		)
		Fx.gather(ctx, tip, "spark", c.STEEL, 3.2, 70, 0.12, {
			life = { 0.1, 0.15 },
			size = { 1.5, 0.6 },
			squash = -0.4,
			parallel = true,
		})
	end)
	Fx.beat(ctx, 0.12, function()
		local tip = Fx.follow(ctx, "tip")()
		if tip then
			Fx.pop(ctx, tip.Position, "star", c.STEEL, 3.6, 0.08, { rot = { 0, 0 } })
		end
	end)
end

pieces.mightyStrike_bite = function(ctx: Fx.Ctx)
	local at, body = bitten(ctx), Fx.body(ctx)
	local along = body:VectorToWorldSpace(ALONG)
	Fx.light(ctx, at, c.HOT, 14, 1.8, 0.2)
	Fx.spray(ctx, at, "spark", c.SPARK, 20, {
		dir = along,
		spread = 26,
		speed = { 18, 46 },
		drag = 4,
		life = { 0.24, 0.48 },
		sizeSeq = ns(0, 1.6, 0.3, 3, 1, 0.4),
		alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
		colorSeq = Fx.cs(c.GOLD_PALE, c.SPARK, c.HEAT, 0.3),
		parallel = true,
		squash = -0.45,
		accel = V(0, -20, 0),
	})
	-- splinters of steel carried on the way of the cut, tumbling down
	Fx.spray(ctx, at, "iceShard", c.STEEL, 12, {
		dir = along + UP * 0.45,
		spread = 30,
		speed = { 12, 26 },
		drag = 1.2,
		life = { 0.5, 0.8 },
		sizeSeq = ns(0, 1.5, 0.7, 1.3, 1, 0.6),
		alphaSeq = ns(0, 0, 0.75, 0.1, 1, 1),
		colorSeq = Fx.cs(c.HOT, c.STEEL, c.STEEL_DARK, 0.25),
		rot = { 0, 360 },
		rotSpeed = { -500, 500 },
		accel = V(0, -38, 0),
		emission = 0.3,
	})
	Fx.dust(ctx, SgKit.ground(at) + UP * 0.5, c.DUST:Lerp(c.GOLD_PALE, 0.25), 16, 3, {
		dir = V(along.X, 0.12, along.Z),
		yawSpread = 80,
		speed = { 8, 20 },
		life = { 0.5, 0.95 },
		alphaSeq = ns(0, 0.1, 0.5, 0.35, 1, 1),
	})
end

pieces.mightyStrike_sickle = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	SgKit.strikePath(body, COURSE, 0.1, {
		body = c.STEEL_DARK, -- (a dark body: pale steel was lost on the grass)
		emission = 0.1,
		white = 0.05,
		tail = c.STEEL_DARK,
		edge = c.HOT,
		edgeTail = c.STEEL,
		edgeWhite = 0.1,
		width = 2.9,
		edgeWidth = 0.75,
		life = 0.28,
		alpha = 0.08,
		pre = 0.08,
		beams = 2,
		simple = ctx.simple,
	})
	-- the painted sickle behind it: over the enemy from the upper right to the lower left, driven on by the blow
	local at = bitten(ctx) + body:VectorToWorldSpace(V(0.5, -0.5, 0.4))
	SgKit.standDisc(at, "slashBold", 5.4, c.STEEL_DEEP, {
		normal = -body.LookVector + UP * 0.7,
		mirror = true,
		seconds = 0.4,
		from = 0.75,
		grow = 0.35,
		alpha = 0.05,
		hold = 0.3,
		to = c.STEEL_DARK,
		turn = function(t: number): number
			return -84 + 32 * (1 - (1 - math.min(1, t / 0.12)) ^ 2)
		end,
	})
end

pieces.mightyStrike_cut = function(ctx: Fx.Ctx)
	local frame, fallback = Fx.body(ctx), bitten(ctx)
	local centre = SgKit.centreOf(ctx.target)
	-- on the side of the enemy the blow came from, so it lies on the body: a gash of light, sharp at both ends
	local face = frame:VectorToWorldSpace(V(0, 0.3, 0.8))
	local slant = frame:VectorToWorldSpace(V(1, 1, 0))
	local function middle(): Vector3?
		local p = if ctx.target then centre() else fallback
		return if p then p + face else nil
	end
	for _, way in { 1, -1 } do
		SgKit.spike(
			middle,
			slant * way,
			3,
			0.85,
			c.SPARK,
			{ seconds = 0.42, hold = 0.4, emission = 0.8, brightness = 1.3 }
		)
	end
	-- the blade went on into the ground: a short furrow sharp at both ends, ember in its cracks
	local across = frame:VectorToWorldSpace(V(-1, 0, 0.3)).Unit
	local g = SgKit.ground(fallback) + UP * 0.12
	for _, way in { 1, -1 } do
		SgKit.spike(g, across * way, 2, 0.6, c.ASH, { seconds = 0.8, hold = 0.45, emission = 0, brightness = 1 })
	end
	SgKit.disc(g, "cracks", 3, c.EMBER, {
		seconds = 0.8,
		from = 0.6,
		grow = 0.08,
		fadeIn = 0.02,
		alpha = 0.05,
		hold = 0.4,
		to = c.FIRE_DEEP,
	})
end

return { pieces = pieces }
