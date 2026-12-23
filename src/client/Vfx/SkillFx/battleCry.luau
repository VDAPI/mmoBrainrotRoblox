--!strict
-- Battle Cry's pieces (Data/SkillFx/battleCry). The motion: a deep coil (0.17), the weapon straight at the sky at the hit
-- (0.30), then two hard shakes of it, up again at 0.52 and 0.69.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

-- the three strokes of the bell: seconds after the hit, height over the ground, studs it opens to
local STROKES = { { 0, 9.4, 6.5 }, { 0.22, 5.6, 10 }, { 0.39, 1.2, 14 } }
local OPEN = 0.2 -- seconds a stroke takes to open

pieces.battleCry_coil = function(ctx: Fx.Ctx)
	Fx.gather(ctx, Fx.follow(ctx, "feet"), "smoke", c.DUST, 6, 60, math.max(0.08, ctx.seconds - 0.14), {
		life = { 0.14, 0.24 },
		size = { 2.2, 1 },
		alpha = { 0.35, 1 },
		rot = { 0, 360 },
		emission = 0,
	})
	-- fire is held along the weapon, brighter as he goes down, out a blink before the cry
	Fx.stream(ctx, Fx.follow(ctx, "tip"), "fire", c.HEAT, 70, math.max(0.08, ctx.seconds - 0.05), {
		colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.3),
		speed = { 0, 1.5 },
		life = { 0.12, 0.2 },
		size = { 1.7, 0.5 },
		alpha = { 0.15, 1 },
		rot = { 0, 360 },
		emission = 0.6,
	})
end

pieces.battleCry_toll = function(ctx: Fx.Ctx)
	local tip = Fx.point(ctx, "tip")
	local g = Fx.feetOf(ctx)
	local top = tip() or g + UP * 9
	Fx.pop(ctx, top, "star", c.SPARK, 6.5, 0.12)
	Fx.light(ctx, top, c.HEAT, 28, 2.2, 0.8)
	-- the cry itself goes up: a sheaf of streaks out of the point
	Fx.spray(ctx, top - UP, "spark", c.SPARK, 34, {
		colorSeq = Fx.cs(c.HOT, c.HEAT, c.EMBER, 0.35),
		dir = UP,
		spread = 26,
		speed = { 18, 48 },
		drag = 3.5,
		life = { 0.3, 0.6 },
		sizeSeq = ns(0, 1.6, 0.3, 3.4, 1, 0.5),
		alphaSeq = ns(0, 0, 0.6, 0.2, 1, 1),
		squash = -0.5,
		parallel = true,
	})
	-- and the answer of the troops: the weapon flares on both shakes
	for i = 2, 3 do
		SgKit.after(STROKES[i][1], function()
			local p = tip()
			if p then
				Fx.pop(ctx, p, "star", c.HEAT, 4.5, 0.1)
			end
		end)
	end
end

pieces.battleCry_bell = function(ctx: Fx.Ctx)
	local g = Fx.feetOf(ctx)
	local right = SgKit.viewRight(Fx.look(ctx):Cross(UP))
	local ahead = right:Cross(UP)
	for i, stroke in STROKES do
		if ctx.simple and i == 2 then
			continue
		end
		SgKit.after(stroke[1], function()
			local mid = g + UP * stroke[2]
			local now = 0
			SgKit.over(0.5, function(_u: number, t: number): boolean?
				now = t
				return nil
			end)
			local function size(): number
				local u = math.clamp((now + 0.05) / OPEN, 0, 1)
				return stroke[3] * (0.25 + 0.75 * (1 - (1 - u) * (1 - u)))
			end
			-- the lip of the bell: a crisp band, joined before and behind him where the joints do not show
			for half = 0, 1 do
				SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if i == 1 then c.SPARK else c.HEAT, {
					core = true,
					width = 0.5 + i * 0.12,
					seconds = 0.46,
					hold = 0.4,
					alpha = 0.05,
					emission = 0.65,
					brightness = 1.3,
					path = {
						fn = function(u: number): Vector3?
							local a = (half + u) * math.pi
							return mid + (ahead * math.cos(a) + right * math.sin(a)) * size()
						end,
						u0 = 0,
						u1 = 1,
						grow = 0,
					},
				})
			end
			-- its body of air, wider than the lip
			SgKit.standDisc(mid, "ring", stroke[3] * 1.05, c.EMBER, {
				normal = UP,
				edge = true,
				seconds = 0.5,
				from = 0.25,
				grow = OPEN / 0.5,
				alpha = 0.3,
				hold = 0.4,
				to = c.FIRE_DEEP,
			})
			-- fire torn off it on every side
			Fx.ring(ctx, mid, "fire", c.HEAT, if i == 1 then 22 else 28, stroke[3] * 4.6, {
				colorSeq = Fx.cs(c.SPARK, c.HEAT, c.FIRE_DEEP, 0.3),
				drag = 4,
				spread = 7,
				life = { 0.3, 0.5 },
				sizeSeq = ns(0, 0.9, 0.35, 1.9 + i * 0.35, 1, 0.4),
				alphaSeq = ns(0, 0.15, 0.55, 0.35, 1, 1),
				accel = V(0, 9, 0),
				rot = { -40, 40 },
				rotSpeed = { -80, 80 },
				emission = 0.5,
			})
		end)
	end
end

-- The body of the bell: light rains down its slope from stroke to stroke.
pieces.battleCry_slope = function(ctx: Fx.Ctx)
	local g = Fx.feetOf(ctx)
	SgKit.after(0.06, function()
		local now = 0
		SgKit.over(0.5, function(u: number): boolean?
			now = u
			return nil
		end)
		Fx.stream(
			ctx,
			function(): CFrame?
				local u = math.clamp(now + SgKit.rng:NextNumber(-0.15, 0.1), 0, 1)
				local a = SgKit.rng:NextNumber(0, math.pi * 2)
				local out = V(math.cos(a), 0, math.sin(a))
				local at = g + out * (4.5 + 8 * u) + UP * (8.6 - 7.6 * u)
				return CFrame.lookAt(at, at + out - UP * 0.95)
			end,
			"spark",
			c.HEAT,
			260,
			0.5,
			{
				colorSeq = Fx.cs(c.HOT, c.HEAT, c.EMBER, 0.35),
				normal = Enum.NormalId.Front,
				spread = 5,
				speed = { 10, 18 },
				life = { 0.2, 0.34 },
				sizeSeq = ns(0, 2, 0.4, 4.4, 1, 1.4),
				alphaSeq = ns(0, 0.4, 0.3, 0.05, 1, 1),
				squash = -0.45,
				parallel = true,
				emission = 0.7,
			}
		)
	end)
end

pieces.battleCry_ground = function(ctx: Fx.Ctx)
	local g = Fx.feetOf(ctx)
	-- both feet stamped down at the hit
	Fx.ring(ctx, g + UP * 0.5, "smoke", c.DUST, 24, 26, {
		drag = 4,
		spread = 5,
		life = { 0.45, 0.8 },
		sizeSeq = ns(0, 1.6, 0.4, 3, 1, 4),
		alphaSeq = ns(0, 0.15, 0.4, 0.4, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	SgKit.disc(g, "glow", 9, c.HEAT, { seconds = 1.2, from = 0.4, grow = 0.15, fadeIn = 0.02, alpha = 0.4 })
	SgKit.after(STROKES[3][1], function()
		-- the last stroke rolls out over the ground and lifts embers off it
		Fx.ring(ctx, g + UP * 0.6, "smoke", c.DUST:Lerp(c.HEAT, 0.2), 32, 58, {
			drag = 3.8,
			spread = 4,
			life = { 0.55, 1 },
			sizeSeq = ns(0, 2, 0.4, 4, 1, 5.2),
			alphaSeq = ns(0, 0.15, 0.4, 0.4, 1, 1),
			rot = { 0, 360 },
			emission = 0.05,
		})
		Fx.embers(ctx, g + UP * 0.5, c.HEAT, 26, 17, { size = { 0.9, 0.1 }, life = { 0.8, 1.5 }, speed = { 3, 9 } })
	end)
end

return { pieces = pieces }
