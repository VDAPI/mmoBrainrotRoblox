--!strict
-- Brutal Strike's pieces (Data/SkillFx/brutalStrike). The motion: the greatsword over the left shoulder at 0.20, at the
-- target at the hit (0.30), crashed past the right knee 0.03 s later, where it stops dead and jolts (0.14 after the hit).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local pieces: { [string]: Fx.Piece } = {}

-- The blade's course (tools/anim/film/kin.py), x right, y up, -z ahead.
local COURSE = { V(-2.6, 5, 0.2), V(-1.8, 5, -2.8), V(0.4, 2.6, -5.2), V(3.4, -1.2, -4.4), V(4.4, -2, -2.6) }
local MOLTEN = Fx.cs(c.FIRE_HOT, c.SPARK, c.EMBER, 0.25)

local function struck(ctx: Fx.Ctx): Vector3
	return ctx.at or (Fx.body(ctx) * CFrame.new(0, 0.8, -4.5)).Position
end

pieces.brutalStrike_heat = function(ctx: Fx.Ctx)
	Fx.beat(ctx, 0.24, function()
		local grip, tip = Fx.follow(ctx, "grip"), Fx.follow(ctx, "tip")
		local heated, step = 0, 0
		SgKit.over(0.19, function(u: number): boolean?
			heated = u
			return nil
		end)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.EMBER, {
			core = true,
			width = 0.75,
			width1 = 0.35,
			seconds = 0.19,
			hold = 0.85,
			alpha = 0.15,
			emission = 0.7,
			brightness = 1.2,
			follow = function(): (Vector3?, Vector3?)
				local a, b = grip(), tip()
				if not a or not b then
					return nil, nil
				end
				return a:Lerp(b, 0.12).Position, a:Lerp(b, 0.15 + 0.85 * heated).Position
			end,
		})
		-- one emitter running to and fro over the part already hot, which grows to the tip
		Fx.stream(
			ctx,
			function(): CFrame?
				step = (step + 0.38) % 1
				local a, b = grip(), tip()
				return if a and b then a:Lerp(b, 0.15 + 0.85 * heated * step) else nil
			end,
			"glow",
			c.EMBER,
			190,
			0.19,
			{
				speed = { 0, 0.4 },
				life = { 0.03, 0.05 },
				size = { 1.1, 0.7 },
				alpha = { 0.25, 0.9 },
				emission = 0.8,
			}
		)
	end)
end

pieces.brutalStrike_anvil = function(ctx: Fx.Ctx)
	local at = struck(ctx)
	Fx.pop(ctx, at, "hitStar", c.SPARK, 5, 0.09)
	Fx.light(ctx, at, c.HEAT, 13, 2, 0.25)
end

pieces.brutalStrike_blow = function(ctx: Fx.Ctx)
	SgKit.strikePath(Fx.body(ctx), COURSE, 0.1, {
		body = c.ASH:Lerp(c.EMBER, 0.4),
		tail = c.ASH,
		edge = c.HEAT,
		edgeTail = c.SPARK,
		width = 0.9,
		edgeWidth = 0.5,
		life = 0.26,
		alpha = 0.25,
		emission = 0.2,
		white = 0,
		edgeWhite = 0.2,
		pre = 0.07,
		beams = 2,
		simple = ctx.simple,
	})
end

-- The fan's frame: from the iron, `deg` to the right of the blow, a little up so the sparks land.
local function fan(ctx: Fx.Ctx, deg: number, up: number): CFrame
	local at = struck(ctx)
	return CFrame.lookAt(at, at + Fx.body(ctx):VectorToWorldSpace(Fx.polar(-deg, 1, up)))
end

pieces.brutalStrike_fan = function(ctx: Fx.Ctx)
	-- long streaks first, all at once and flat: they make the fan
	Fx.spray(ctx, fan(ctx, 58, 0.02), "spark", c.HOT, 34, {
		normal = Enum.NormalId.Front,
		yawSpread = 58,
		spread = 4,
		speed = { 34, 62 },
		drag = 7,
		life = { 0.26, 0.42 },
		sizeSeq = ns(0, 1.6, 0.25, 3.4, 1, 0.5),
		alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
		colorSeq = MOLTEN,
		parallel = true,
		squash = -0.55,
		accel = V(0, -14, 0),
	})
	-- then the drops that fly further and bounce low
	Fx.spray(ctx, fan(ctx, 55, 0.35), "spark", c.HEAT, 16, {
		normal = Enum.NormalId.Front,
		yawSpread = 50,
		spread = 10,
		speed = { 12, 24 },
		drag = 1.2,
		life = { 0.4, 0.65 },
		size = { 1.2, 0.35 },
		colorSeq = MOLTEN,
		parallel = true,
		squash = -0.3,
		accel = V(0, -34, 0),
	})
	Fx.spray(ctx, fan(ctx, 55, 0.6), "debris", c.ROCK, 8, {
		normal = Enum.NormalId.Front,
		spread = 30,
		speed = { 8, 15 },
		life = { 0.4, 0.6 },
		size = { 0.6, 0.35 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = V(0, -36, 0),
		emission = 0,
	})
end

pieces.brutalStrike_slag = function(ctx: Fx.Ctx)
	local ground = SgKit.ground(fan(ctx, 55, 0):PointToWorldSpace(V(0, 0, -3)))
	SgKit.after(0.14, function()
		-- the blade jolts to a stop: slag lies where the fan fell, cooling
		Fx.spray(ctx, CFrame.new(ground + V(0, 0.3, 0)), "glow", c.EMBER, 12, {
			area = V(6, 0.1, 5),
			speed = { 0, 0.3 },
			life = { 0.45, 0.8 },
			sizeSeq = ns(0, 0.9, 0.3, 0.7, 1, 0.2),
			alphaSeq = ns(0, 0.1, 0.6, 0.3, 1, 1),
			colorSeq = Fx.cs(c.SPARK, c.EMBER, c.FIRE_DEEP, 0.3),
			emission = 0.8,
		})
		Fx.smoke(ctx, CFrame.new(ground + V(0, 0.4, 0)), c.SMOKE:Lerp(c.DUST_DARK, 0.4), 5, 1.5, {
			area = V(4, 0.2, 3),
			life = { 0.5, 0.8 },
		})
	end)
end

return { pieces = pieces }
