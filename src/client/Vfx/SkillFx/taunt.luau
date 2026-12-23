--!strict
-- Taunt's pieces (Data/SkillFx/taunt). The motion: a short coil, the arms burst wide open at the hit (0.20), the left fist
-- beats the chest at 0.35 and 0.51.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local SPOKES = 7
local ROWS = { { 0.86, 2.4, 0.02 }, { 0.62, 3.3, 0.09 }, { 0.38, 4.4, 0.16 } } -- share of the reach, height, seconds
local RUSH = 0.2 -- seconds the ground takes from the edge to him
local PRE = 0.06 -- ...of which this much is over at the hit
local BEATS = { 0.15, 0.31 }
local GIRTH = 0.27 -- half a tooth's width, a share of its height
local SINK, GONE = 0.8, 1.1
local STONE = c.STEEL_DEEP:Lerp(c.DUST_DARK, 0.62) -- (warmer than the rocks about, never the brown of wood)

pieces.taunt_coil = function(ctx: Fx.Ctx)
	-- the ground draws in under him, a held breath before the roar
	Fx.gather(ctx, Fx.follow(ctx, "feet"), "smoke", c.DUST, 6, 60, math.max(0.06, ctx.seconds - 0.1), {
		life = { 0.12, 0.2 },
		size = { 2.2, 1 },
		alpha = { 0.35, 1 },
		rot = { 0, 360 },
		emission = 0,
	})
	Fx.stream(ctx, Fx.follow(ctx, "chest"), "glow", c.HEAT, 40, math.max(0.06, ctx.seconds - 0.05), {
		speed = { 0, 0.3 },
		life = { 0.08, 0.14 },
		size = { 1.6, 2.8 },
		alpha = { 0.45, 1 },
		locked = true,
		emission = 0.6,
	})
end

pieces.taunt_roar = function(ctx: Fx.Ctx)
	local chest = Fx.point(ctx, "chest")
	local at = chest() or Fx.body(ctx).Position
	Fx.pop(ctx, at, "rays", c.SPARK, 11, 0.1)
	Fx.light(ctx, at + UP * 2, c.HEAT, 24, 2.2, 0.7)
	-- each blow of the fist on the breastplate rings out over him
	for i, beat in BEATS do
		SgKit.after(beat, function()
			SgKit.standDisc(
				function(): Vector3?
					return chest()
				end,
				"ring",
				if i == 1 then 5 else 6.5,
				c.SPARK,
				{
					seconds = 0.3,
					from = 0.2,
					grow = 0.7,
					alpha = 0.1,
					hold = 0.35,
					to = c.EMBER,
				}
			)
		end)
	end
end

pieces.taunt_maw = function(ctx: Fx.Ctx)
	local body, g = Fx.body(ctx), Fx.feetOf(ctx)
	local r = ctx.radius
	-- stone teeth break out from the edge inwards, every one leaning at him: the whole field points at the Warrior
	type Tooth = { parts: { BasePart }, frame: CFrame, tall: number, late: number }
	local teeth: { Tooth } = {}
	for i = 1, SPOKES do
		if ctx.simple and i % 2 == 0 then
			continue
		end
		local deg = (i - 0.5) / SPOKES * 360
		for k, row in ROWS do
			local out = body:VectorToWorldSpace(Fx.polar(deg + (k - 2) * 2.5, r * row[1]))
			local foot = SgKit.ground(g + out)
			teeth[#teeth + 1] = {
				-- (two wedges back to back: a fang)
				parts = {
					Pool.part("Wedge", STONE, V(0.9 + 0.2 * k, row[2], row[2] * GIRTH), Enum.Material.Slate, 1),
					Pool.part(
						"Wedge",
						STONE:Lerp(c.ASH, 0.22),
						V(0.9 + 0.2 * k, row[2], row[2] * GIRTH),
						Enum.Material.Slate,
						1
					),
				},
				frame = CFrame.lookAt(foot, foot + V(out.X, 0, out.Z)) * CFrame.Angles(math.rad(30 - 4 * k), 0, 0),
				tall = row[2],
				late = row[3],
			}
		end
	end
	local function put(t: number)
		for i, s in teeth do
			local u = math.clamp((t + PRE - s.late) / 0.07, 0, 1)
			local up = u * (1 + 0.6 * (1 - u))
			local down = math.clamp((t - SINK - s.late) / (GONE - SINK - 0.16), 0, 1)
			-- each beat of the fist shakes them
			local shake = 0
			for _, beat in BEATS do
				if t > beat then
					shake += 7 * math.sin((t - beat) * 70 + i) * math.max(0, 1 - (t - beat) / 0.12)
				end
			end
			local f = s.frame
				* CFrame.Angles(math.rad(shake), 0, 0)
				* CFrame.new(0, s.tall * (-0.08 - (1 - up) - down * down * 1.2), 0)
			for side, part in s.parts do
				local x = (side - 1.5) * s.tall * GIRTH
				part.CFrame = f
					* CFrame.new(x, s.tall / 2, 0)
					* CFrame.Angles(0, if x > 0 then -math.pi / 2 else math.pi / 2, 0)
				part.Transparency = if u <= 0 then 1 else 0
			end
		end
	end
	put(0)
	SgKit.over(GONE, function(_u: number, t: number): boolean?
		put(t)
		return nil
	end, function()
		for _, s in teeth do
			for _, part in s.parts do
				Pool.release(part)
			end
		end
	end)
	-- before them runs the call itself: blades of ember along the ground, their points at his feet
	local now = 0
	SgKit.over(RUSH + 0.3, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	for i = 1, SPOKES do
		if ctx.simple and i % 2 == 0 then
			continue
		end
		local way = body:VectorToWorldSpace(Fx.polar((i - 0.5) / SPOKES * 360, 1))
		SgKit.spike(
			function(): Vector3?
				local u = math.clamp((now + PRE) / RUSH, 0, 1)
				return g + way * (r - (r - 8.5) * u) + UP * 0.45
			end,
			-way,
			6.5,
			1.7,
			c.HEAT,
			{
				seconds = RUSH + 0.26,
				hold = 0.55,
				emission = 0.55,
				brightness = 1.25,
			}
		)
	end
end

pieces.taunt_dust = function(ctx: Fx.Ctx)
	local g, r = Fx.feetOf(ctx), ctx.radius
	-- the earth of the whole circle rolls to him...
	Fx.spray(ctx, CFrame.new(g + UP * 0.7), "smoke", c.DUST, 44, {
		shape = "cylinder",
		surface = true,
		inward = true,
		spread = 5,
		area = V(r * 1.9, 0.5, r * 1.9),
		speed = { r * 2.6, r * 3.6 },
		drag = 2.6,
		life = { 0.4, 0.62 },
		sizeSeq = ns(0, 2, 0.4, 3.4, 1, 4.4),
		alphaSeq = ns(0, 0.25, 0.4, 0.4, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -50, 50 },
		emission = 0,
	})
	Fx.spray(ctx, CFrame.new(g + UP * 0.8), "spark", c.HEAT, 40, {
		shape = "cylinder",
		surface = true,
		inward = true,
		spread = 5,
		area = V(r * 1.8, 0.5, r * 1.8),
		speed = { r * 3, r * 4 },
		drag = 2.2,
		life = { 0.26, 0.4 },
		sizeSeq = ns(0, 1.2, 0.4, 3.2, 1, 0.8),
		squash = -0.45,
		parallel = true,
	})
	SgKit.disc(g, "cracks", r * 0.62, c.ASH, { seconds = 1.8, from = 0.8, grow = 0.08, fadeIn = 0.04, alpha = 0.25 })
	SgKit.after(RUSH - PRE, function()
		-- ...and breaks against his feet, straight up round him
		Fx.spray(ctx, CFrame.new(g + UP * 0.4), "smoke", c.DUST, 24, {
			shape = "cylinder",
			surface = true,
			area = V(6, 0.4, 6),
			spreadXY = Vector2.new(10, 10),
			speed = { 9, 22 },
			drag = 3.5,
			life = { 0.45, 0.8 },
			sizeSeq = ns(0, 1.5, 0.4, 2.8, 1, 3.6),
			alphaSeq = ns(0, 0.2, 0.4, 0.45, 1, 1),
			rot = { 0, 360 },
			accel = V(0, -10, 0),
			emission = 0,
		})
		Fx.ring(ctx, g + UP * 0.5, "debris", c.ROCK, 22, 9, {
			spread = 26,
			dir = UP,
			speed = { 16, 28 },
			life = { 0.6, 0.95 },
			size = { 1.1, 0.7 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			accel = V(0, -52, 0),
			emission = 0,
		})
		Fx.embers(ctx, g + UP * 0.5, c.HEAT, 20, 8, { size = { 0.9, 0.1 }, life = { 0.7, 1.3 }, speed = { 3, 9 } })
	end)
end

return { pieces = pieces }
