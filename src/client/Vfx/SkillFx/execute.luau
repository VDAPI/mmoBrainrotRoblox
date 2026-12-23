--!strict
-- Execute's pieces (Data/SkillFx/execute). The motion: a slow wheel behind the back, the blade straight up and still
-- (0.31), then it drops into the target at the hit (0.40) and its point is in the earth at 0.47, where he kneels.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local TALL = 15 -- studs of the falling edge
local FALL = 0.05 -- seconds it takes
local BEFORE, BEHIND = 3, 10 -- the slit in the ground, studs before and behind the enemy

local function struck(ctx: Fx.Ctx): Vector3
	return SgKit.ground(ctx.at or ctx.aim or (Fx.body(ctx) * CFrame.new(0, 0, -5)).Position)
end

pieces.execute_wheel = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	local live = math.max(0.1, ctx.seconds - 0.05 - 0.1)
	SgKit.after(0.05, function()
		Fx.stream(ctx, tip, "smoke", c.ASH, 90, live, {
			spread = 40,
			speed = { 0, 1.5 },
			life = { 0.16, 0.28 },
			size = { 1, 1.9 },
			alpha = { 0.25, 1 },
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.stream(ctx, tip, "fire", c.HEAT, 80, live, {
			colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.3),
			spread = 30,
			speed = { 0, 2 },
			life = { 0.1, 0.17 },
			size = { 1.4, 0.4 },
			alpha = { 0.15, 0.9 },
			rot = { 0, 360 },
			emission = 0.6,
		})
	end)
	-- the line he will fall along: a thread over the enemy, gone before the blow
	Fx.beat(ctx, 0.24, function()
		local g = struck(ctx)
		SgKit.beam(g, g + UP * TALL, "trailSoft", c.EMBER, {
			core = true,
			width = 0.3,
			seconds = 0.15,
			hold = 0.4,
			alpha = 0.35,
			ends = 0.3,
			emission = 0.7,
			follow = function(): (Vector3?, Vector3?)
				if Fx.cut(ctx) then
					return nil, nil
				end
				return g, g + UP * TALL
			end,
		})
	end)
end

pieces.execute_edge = function(ctx: Fx.Ctx)
	local g = struck(ctx)
	Fx.light(ctx, g + UP * 3, c.HEAT, 20, 2.4, 0.4)
	-- one white frame, as thin as the edge
	SgKit.beam(g, g + UP * TALL, "trailSoft", c.GOLD_PALE, {
		core = true,
		width = 1.3,
		seconds = 0.07,
		hold = 0.6,
		brightness = 1.4,
	})
end

pieces.execute_guillotine = function(ctx: Fx.Ctx)
	local g = struck(ctx)
	local back = -Fx.look(ctx)
	local soot = CFrame.lookAt(g + UP * TALL * 0.5, g + UP * TALL * 0.5 - back)
	-- a wall of soot hangs where it fell, twice as wide as the enemy...
	Fx.spray(ctx, soot, "smoke", c.ASH, 46, {
		area = V(3.6, TALL * 0.92, 0.6),
		spread = 180,
		speed = { 0, 0.8 },
		life = { 0.45, 0.8 },
		sizeSeq = ns(0, 2.6, 0.5, 3, 1, 3.8),
		alphaSeq = ns(0, 0, 0.5, 0.15, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -30, 30 },
		emission = 0,
	})
	-- ...and in it the edge: ember lips round a black line, standing still and thinning to a thread
	local function edge(color: Color3, to: Color3, width: number, off: Vector3, emission: number, life: number)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, {
			core = true,
			width = width,
			seconds = life,
			emission = emission,
			brightness = 1.25,
			age = 0.03, -- (halfway down in the frame of the hit)
			path = {
				fn = function(u: number): Vector3?
					return g + off + UP * TALL * (1 - u)
				end,
				u0 = 0,
				u1 = 1,
				grow = FALL,
			},
			trail = life,
			to = to,
			taper = 0.1,
		})
	end
	edge(c.HEAT, c.EMBER, 1.4, back * 0.5, 0.5, 0.62)
	SgKit.after(0.06, function()
		-- (a solid slab: two beams at one depth broke into rungs)
		local slab = Pool.part("Block", c.ASH, V(0.6, TALL, 0.3), Enum.Material.SmoothPlastic, 0)
		local at = g + back + UP * TALL / 2
		SgKit.over(0.5, function(u: number): boolean?
			slab.Size = V(0.6 * (1 - 0.75 * u), TALL, 0.3)
			slab.CFrame = CFrame.lookAt(at, at + back)
			slab.Transparency = math.clamp((u - 0.35) / 0.65, 0, 1)
			return nil
		end, function()
			Pool.release(slab)
		end)
	end)
	-- fire runs down both lips of it
	Fx.spray(ctx, soot + back, "fire", c.HEAT, 26, {
		colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.3),
		area = V(3, TALL * 0.8, 1.2),
		normal = Enum.NormalId.Bottom,
		spread = 12,
		speed = { 3, 14 },
		drag = 3,
		life = { 0.2, 0.42 },
		sizeSeq = ns(0, 0.8, 0.3, 1.9, 1, 0.3),
		alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
		rot = { 155, 205 },
		emission = 0.5,
	})
end

pieces.execute_slit = function(ctx: Fx.Ctx)
	local g, look = struck(ctx), Fx.look(ctx)
	local right = look:Cross(UP)
	local a, b = g - look * BEFORE, g + look * BEHIND
	local mid = SgKit.ground((a + b) / 2) + UP * 0.4
	local long = BEFORE + BEHIND
	SgKit.furrow(a, b, c.EMBER, {
		pieces = 2,
		jag = 0.5,
		width = 1.3,
		run = 0.06,
		seconds = 1.3,
		embers = 0,
		simple = ctx.simple,
	})
	SgKit.after(FALL, function()
		-- the ground parts: a wall of soil thrown to each side, sparks low under it
		for _, way in { -1, 1 } do
			local out = right * way
			Fx.spray(ctx, CFrame.lookAt(mid, mid + out + UP * 0.75), "smoke", c.DUST_DARK, 20, {
				normal = Enum.NormalId.Front,
				area = V(long * 0.9, 0.3, 0.3),
				spread = 12,
				speed = { 8, 28 },
				drag = 5,
				life = { 0.45, 0.75 },
				sizeSeq = ns(0, 1.2, 0.3, 2.4, 1, 3.2),
				alphaSeq = ns(0, 0.05, 0.5, 0.3, 1, 1),
				rot = { 0, 360 },
				accel = V(0, -6, 0),
				emission = 0,
			})
			Fx.spray(ctx, CFrame.lookAt(mid, mid + out + UP * 0.3), "spark", c.SPARK, 20, {
				colorSeq = Fx.cs(c.HOT, c.SPARK, c.EMBER, 0.3),
				normal = Enum.NormalId.Front,
				area = V(long * 0.8, 0.2, 0.2),
				spread = 12,
				speed = { 16, 42 },
				drag = 3.5,
				life = { 0.28, 0.5 },
				sizeSeq = ns(0, 1.2, 0.3, 2.4, 1, 0.4),
				alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
				parallel = true,
				squash = -0.5,
				accel = V(0, -24, 0),
			})
		end
		-- the heat under it comes up through the slit
		Fx.flames(ctx, CFrame.lookAt(mid, mid + look), c.HEAT, 24, 2, {
			area = V(0.5, 0.2, long * 0.85),
			spread = 9,
			speed = { 7, 20 },
			drag = 3,
			life = { 0.28, 0.5 },
			emission = 0.5,
		})
		Fx.spray(ctx, CFrame.lookAt(mid, mid + look), "debris", c.ROCK, 16, {
			area = V(0.6, 0.2, long * 0.7),
			spread = 38,
			speed = { 14, 26 },
			life = { 0.6, 0.9 },
			size = { 1.1, 0.7 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			accel = V(0, -50, 0),
			emission = 0,
		})
	end)
end

pieces.execute_ash = function(ctx: Fx.Ctx)
	local g, look = struck(ctx), Fx.look(ctx)
	SgKit.after(0.26, function()
		-- silence: flakes of ash and dying embers come straight down round the kneeling man and his victim
		local over = CFrame.lookAt(g + UP * 5, g + UP * 5 + look)
		Fx.spray(ctx, over, "debris", c.ASH, 20, {
			area = V(7, 6, 10),
			spread = 180,
			speed = { 0, 0.6 },
			life = { 0.8, 1.4 },
			sizeSeq = ns(0, 0.55, 1, 0.4),
			alphaSeq = ns(0, 1, 0.1, 0.1, 0.8, 0.2, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -90, 90 },
			accel = V(0, -4.5, 0),
			emission = 0,
		})
		Fx.spray(ctx, over, "glow", c.EMBER, 14, {
			area = V(5, 6, 9),
			spread = 180,
			speed = { 0, 0.6 },
			life = { 0.7, 1.2 },
			sizeSeq = ns(0, 0.7, 0.7, 0.5, 1, 0),
			alphaSeq = ns(0, 1, 0.1, 0.1, 1, 0.8),
			to = c.FIRE_DEEP,
			accel = V(0, -4, 0),
			emission = 0.8,
		})
	end)
end

-- One grain of ember per stack of Fury spent, from the shoulders along the blade (Data: furyConsume, `n`).
pieces.execute_fury = function(ctx: Fx.Ctx)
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
