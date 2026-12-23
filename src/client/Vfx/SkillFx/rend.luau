--!strict
-- Rend's pieces (Data/SkillFx/rend). The motion: the greatsword low outside the right knee (0.18), under the target's ribs
-- at the hit (0.32); it sticks there and is torn out up and to the right 0.12-0.18 s later.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local TEAR = 0.12 -- seconds from the bite to the tearing
local TALL = 9 -- studs of the rip
local AXIS = V(0.34, 1, 0).Unit -- the way it opens (right and up)

local HOOK = { V(4.9, -1.2, 0.4), V(4.7, -1, -2), V(2.6, -0.2, -4.6), V(0, 0.9, -5.3) }
local OUT = { V(-0.3, -0.6, -5.4), V(0.6, 3, -5.6), V(2.6, 6.4, -3.8), V(4.6, 7.4, -0.8) }

local function flame(): ColorSequence
	return Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.3)
end

local function struck(ctx: Fx.Ctx): Vector3
	return ctx.at or (Fx.body(ctx) * CFrame.new(0, 0.6, -4.8)).Position
end

-- The rip's frame: its middle on the enemy's near side, Y along the rip, X across it.
local function rip(ctx: Fx.Ctx): CFrame
	local body = Fx.body(ctx)
	local up = body:VectorToWorldSpace(AXIS)
	local back = -body.LookVector
	local right = up:Cross(back).Unit
	return CFrame.fromMatrix(struck(ctx) + back * 0.8 + UP * 1.6, right, up)
end

pieces.rend_scrape = function(ctx: Fx.Ctx)
	Fx.beat(ctx, 0.24, function()
		local tip = Fx.follow(ctx, "tip")
		local function low(): CFrame?
			local f = tip()
			return if f then CFrame.new(SgKit.ground(f.Position) + UP * 0.3) else nil
		end
		Fx.stream(ctx, low, "spark", c.SPARK, 130, 0.18, {
			colorSeq = Fx.cs(c.HOT, c.SPARK, c.EMBER, 0.4),
			spread = 60,
			speed = { 6, 17 },
			life = { 0.14, 0.26 },
			size = { 1.1, 0.2 },
			parallel = true,
			squash = -0.5,
			accel = V(0, -30, 0),
		})
		Fx.stream(ctx, low, "smoke", c.DUST, 60, 0.18, {
			spread = 50,
			speed = { 1, 4 },
			life = { 0.25, 0.4 },
			size = { 0.9, 2 },
			alpha = { 0.4, 1 },
			rot = { 0, 360 },
			emission = 0,
		})
	end)
end

pieces.rend_bite = function(ctx: Fx.Ctx)
	local at = struck(ctx)
	-- quiet: a dull glow under the ribs, then the ripped side blazes
	Fx.pop(ctx, at - Fx.look(ctx) * 0.8 - UP * 0.4, "glow", c.EMBER, 3.4, 0.13)
	Fx.spray(ctx, at - UP * 0.4, "spark", c.STEEL, 14, {
		dir = Fx.body(ctx):VectorToWorldSpace(V(-0.8, 0.5, 0.4)),
		spread = 34,
		speed = { 12, 30 },
		drag = 4,
		life = { 0.14, 0.26 },
		size = { 1.8, 0.3 },
		to = c.SPARK,
		parallel = true,
		squash = -0.5,
	})
	SgKit.after(TEAR, function()
		Fx.pop(ctx, rip(ctx).Position - UP * 1.5, "hitStar", c.HOT, 5.5, 0.08)
		Fx.light(ctx, at + UP * 2, c.HEAT, 18, 2.4, 0.4)
	end)
end

pieces.rend_hook = function(ctx: Fx.Ctx)
	SgKit.strikePath(Fx.body(ctx), HOOK, 0.1, {
		body = c.STEEL_DEEP,
		tail = c.STEEL_DARK,
		edge = c.STEEL,
		width = 0.9,
		edgeWidth = 0.3,
		life = 0.14,
		alpha = 0.2,
		pre = 0.08,
		beams = 1,
		simple = ctx.simple,
	})
	SgKit.after(TEAR, function()
		SgKit.strikePath(Fx.body(ctx), OUT, 0.09, {
			body = c.EMBER,
			tail = c.ASH,
			edge = c.SPARK,
			edgeTail = c.EMBER,
			width = 2.2,
			edgeWidth = 0.45,
			life = 0.3,
			alpha = 0.2,
			emission = 0.12,
			white = 0,
			edgeWhite = 0.2,
			pre = 0.02,
			beams = 1,
			simple = ctx.simple,
		})
	end)
end

pieces.rend_rip = function(ctx: Fx.Ctx)
	SgKit.after(TEAR, function()
		local f = rip(ctx)
		-- torn open from below in 0.05 s, gaping, then it closes to a thread
		local gape = 0
		SgKit.over(0.42, function(_: number, t: number): boolean?
			gape = if t < 0.06 then t / 0.06 else math.max(0, 1 - ((t - 0.06) / 0.34) ^ 2)
			return nil
		end)
		local function side(way: number): (u: number) -> Vector3?
			return function(u: number): Vector3?
				return f:PointToWorldSpace(V(way * 1.9 * gape * math.sin(math.pi * u), TALL * (u - 0.46), 0))
			end
		end
		SgKit.beam(
			f:PointToWorldSpace(V(0, -TALL * 0.42, 0)),
			f:PointToWorldSpace(V(0, TALL * 0.5, 0)),
			"trailSoft",
			c.ASH,
			{
				width = 4.2,
				seconds = 0.34,
				hold = 0.5,
				alpha = 0.1,
				ends = 0.4,
				emission = 0,
			}
		)
		for _, way in { -1, 1 } do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.HEAT, {
				core = true,
				width = 0.8,
				seconds = 0.44,
				hold = 0.55,
				ends = 0.12,
				emission = 0.3,
				brightness = 1.25,
				path = { fn = side(way), u0 = 0, u1 = 1, grow = 0.05 },
			})
		end
		-- fire licks out of both lips along the whole rip
		Fx.spray(ctx, f, "fire", c.HEAT, 22, {
			colorSeq = flame(),
			area = V(3, TALL * 0.7, 0.3),
			spread = 16,
			speed = { 5, 17 },
			drag = 2.5,
			life = { 0.22, 0.4 },
			sizeSeq = ns(0, 0.9, 0.35, 2.1, 1, 0.4),
			alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
			rot = { -25, 25 },
			emission = 0.25,
		})
	end)
end

pieces.rend_shreds = function(ctx: Fx.Ctx)
	SgKit.after(TEAR + 0.02, function()
		local f = rip(ctx)
		-- everything flies the way the blade went: up and to the right
		Fx.spray(ctx, f, "spark", c.SPARK, 34, {
			colorSeq = Fx.cs(c.HOT, c.SPARK, c.EMBER, 0.35),
			area = V(0.8, TALL * 0.5, 0.4),
			spread = 20,
			speed = { 20, 46 },
			drag = 3,
			life = { 0.32, 0.6 },
			sizeSeq = ns(0, 1.3, 0.3, 2.6, 1, 0.4),
			alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
			parallel = true,
			squash = -0.5,
			accel = V(0, -26, 0),
		})
		Fx.spray(ctx, f, "iceShard", c.STEEL_DEEP, 9, {
			area = V(1, 3, 0.4),
			spread = 30,
			speed = { 13, 25 },
			life = { 0.6, 0.9 },
			size = { 1.5, 1 },
			alphaSeq = ns(0, 0, 0.75, 0, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -500, 500 },
			accel = V(0, -44, 0),
			emission = 0,
		})
		-- the ground under it is swept up after the blade
		local g = SgKit.ground(struck(ctx))
		Fx.dust(ctx, CFrame.lookAt(g + UP * 0.5, g + UP * 0.5 + f.UpVector), c.DUST, 12, 2.6, {
			normal = Enum.NormalId.Front,
			area = V(4, 3, 0.4),
			spread = 24,
			speed = { 6, 15 },
		})
	end)
end

pieces.rend_seam = function(ctx: Fx.Ctx)
	local g = SgKit.ground(struck(ctx))
	SgKit.after(TEAR + 0.06, function()
		local f = rip(ctx)
		SgKit.disc(g, "cracks", 3.6, c.EMBER, { seconds = 1.4, from = 0.5, grow = 0.08, fadeIn = 0.02, alpha = 0.1 })
		Fx.spray(ctx, f, "smoke", c.ASH, 11, {
			area = V(1, TALL * 0.7, 0.4),
			spread = 30,
			speed = { 1, 4 },
			accel = V(0, 3, 0),
			life = { 0.6, 1.2 },
			sizeSeq = ns(0, 1.2, 1, 3.2),
			alphaSeq = ns(0, 1, 0.15, 0.35, 0.5, 0.55, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -40, 40 },
			emission = 0,
		})
		-- what is left of the seam cools and drops
		Fx.spray(ctx, f, "glow", c.EMBER, 16, {
			colorSeq = Fx.cs(c.SPARK, c.EMBER, c.FIRE_DEEP, 0.4),
			area = V(0.7, TALL * 0.75, 0.3),
			spread = 180,
			speed = { 0, 1.5 },
			life = { 0.7, 1.2 },
			sizeSeq = ns(0, 0.9, 0.6, 0.55, 1, 0),
			alpha = { 0.05, 0.7 },
			accel = V(0, -5, 0),
			emission = 0.1,
		})
	end)
end

-- One grain of ember per stack of Fury spent, from the shoulders along the blade (Data: furyConsume, `n`).
pieces.rend_fury = function(ctx: Fx.Ctx)
	local model = ctx.caster or ctx.target
	local head, grip, tip =
		Fx.point(ctx, "head", -0.7, model), Fx.point(ctx, "grip", 0, model), Fx.point(ctx, "tip", 0, model)
	local stacks = math.clamp(math.floor(tonumber(ctx.data.n) or 1), 1, 10)
	local run = 0
	SgKit.over(0.16, function(u: number): boolean?
		run = u
		return nil
	end)
	Fx.stream(
		ctx,
		function(): CFrame?
			local a, b, d = head(), grip(), tip()
			if not a or not b or not d then
				return nil
			end
			return CFrame.new(if run < 0.4 then a:Lerp(b, run / 0.4) else b:Lerp(d, (run - 0.4) / 0.6))
		end,
		"glow",
		c.SPARK,
		stacks * 9,
		0.17,
		{
			colorSeq = Fx.cs(c.HOT, c.HEAT, c.EMBER, 0.4),
			speed = { 0, 0.5 },
			life = { 0.16, 0.26 },
			size = { 1, 0.35 },
			alpha = { 0.1, 0.8 },
			emission = 0.8,
		}
	)
end

return { pieces = pieces }
