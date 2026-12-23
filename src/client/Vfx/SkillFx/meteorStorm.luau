--!strict
-- Meteor Storm's pieces (Data/SkillFx/meteorStorm). The motion: he leaps (0.24-0.38), falls fist first and crashes at the
-- hit (0.55); the fist hammers the ground twice more (0.735, 0.895). The rocks (VfxController: Library.meteor, 0.15 s from
-- up there along FALL to the server's point) start 0.8 s after the hit, 0.4 s apart; the strike pieces play as each lands.

local Clock = require(script.Parent.Parent.Clock)
local Fx = require(script.Parent.Parent.SkillFxKit)
local MeshFx = require(script.Parent.Parent.MeshFx)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local rng = SgKit.rng

local BLOWS = { 0, 0.185, 0.345 } -- seconds after the hit the fist strikes
local FALL = V(6, -16, 3).Unit -- the way the shared rock of a storm falls (Vfx/Library.meteor)
local HIGH = 10 -- studs from the ground to the rifts: still in the camera's picture

-- What the strikes of a cast need to know of it: which rock this is, the circle they fill.
type Storm = { at: Vector3, r: number, first: number, step: number, count: number, struck: number }
local storms: { [Model]: Storm } = setmetatable({}, { __mode = "k" }) :: any

local function flame(color: Color3): ColorSequence
	return Fx.cs(color:Lerp(c.FIRE_HOT, 0.45), color, c.FIRE_DEEP, 0.35)
end

local function reach(ctx: Fx.Ctx): number
	return math.clamp(ctx.radius, 6, 22)
end

-- Level, the way the rocks go on after they land.
local OUT = V(FALL.X, 0, FALL.Z).Unit

pieces.meteorStorm_comet = function(ctx: Fx.Ctx)
	local fist = Fx.follow(ctx, "l")
	local live = ctx.seconds
	SgKit.after(0.14, function()
		Fx.stream(ctx, fist, "fire", ctx.color, 130, live - 0.14, {
			colorSeq = flame(ctx.color),
			area = Vector3.one * 0.9,
			speed = { 0, 2 },
			life = { 0.22, 0.42 },
			sizeSeq = ns(0, 2.6, 0.4, 2.1, 1, 0.3),
			alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
			rot = { 0, 360 },
			emission = 0.55,
		})
		Fx.stream(ctx, fist, "spark", c.HEAT, 60, live - 0.14, {
			spread = 180,
			speed = { 2, 9 },
			life = { 0.3, 0.6 },
			size = { 1.7, 0.4 },
			accel = V(0, -18, 0),
			parallel = true,
		})
	end)
	Fx.beat(ctx, 0.17, function()
		-- the dive: his whole body burns
		Fx.stream(ctx, Fx.follow(ctx, "chest"), "fire", ctx.color, 150, 0.17, {
			colorSeq = flame(ctx.color),
			area = V(2, 3, 2),
			speed = { 0, 2 },
			life = { 0.18, 0.34 },
			sizeSeq = ns(0, 2.6, 0.4, 3, 1, 0.5),
			alphaSeq = ns(0, 0.25, 0.6, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0.5,
		})
	end)
end

pieces.meteorStorm_rim = function(ctx: Fx.Ctx)
	local aim = ctx.aim
	if not aim then
		return
	end
	local g, r = SgKit.ground(aim), reach(ctx)
	local live = math.max(0.1, ctx.seconds - 0.24)
	SgKit.after(0.24, function()
		if Fx.cut(ctx) then
			return
		end
		local function on(): CFrame?
			if Fx.cut(ctx) then
				return nil
			end
			return CFrame.new(g + UP * 0.5) * CFrame.Angles(0, rng:NextNumber(0, 6.28), 0)
		end
		Fx.stream(ctx, on, "fire", ctx.color, 190, live, {
			colorSeq = flame(ctx.color),
			shape = "cylinder",
			surface = true,
			spread = 5,
			area = V(r * 2, 0.2, r * 2),
			speed = { 1, 5 },
			life = { 0.25, 0.45 },
			sizeSeq = ns(0, 1.6, 0.4, 4, 1, 0.8),
			alpha = { 0.1, 1 },
			rot = { -20, 20 },
			emission = 0.55,
		})
		Fx.stream(ctx, on, "debris", c.ROCK, 60, live, {
			area = V(r * 1.4, 0.1, r * 1.4),
			dir = UP,
			spread = 5,
			speed = { 2, 9 },
			life = { 0.3, 0.5 },
			size = { 0.8, 0.8 },
			rot = { 0, 360 },
			emission = 0,
		})
		SgKit.disc(g, "glow", r * 1.15, c.EMBER, {
			seconds = live + 0.25,
			from = 1,
			fadeIn = live,
			alpha = 0.55,
			hold = 0.8,
		})
	end)
end

pieces.meteorStorm_drums = function(ctx: Fx.Ctx)
	local fist = Fx.point(ctx, "l")
	for i, t in BLOWS do
		SgKit.after(t, function()
			local p = fist()
			if not p then
				return
			end
			local g = SgKit.ground(p)
			Fx.pop(ctx, g + UP * 0.8, "rays", c.HOT, 5 + 1.5 * i, 0.08)
			Fx.light(ctx, g + UP * 2, ctx.color, 14 + 3 * i, 1.8, 0.14)
			Fx.ring(ctx, g + UP * 0.5, "fire", ctx.color, 14, 17 + 3 * i, {
				colorSeq = flame(ctx.color),
				drag = 5,
				spread = 10,
				life = { 0.18, 0.28 },
				sizeSeq = ns(0, 0.9, 0.4, 2, 1, 0.4),
				alpha = { 0.1, 1 },
				rot = { -20, 20 },
				emission = 0.55,
			})
			Fx.spray(ctx, g + UP * 0.4, "debris", c.ROCK, 9, {
				spread = 45,
				speed = { 14, 26 },
				accel = V(0, -66, 0),
				life = { 0.35, 0.5 },
				size = { 1.2, 0.8 },
				rot = { 0, 360 },
				rotSpeed = { -300, 300 },
				emission = 0,
			})
		end)
	end
end

pieces.meteorStorm_sky = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g, r = SgKit.ground(at), reach(ctx)
	local skill = ctx.skill
	local count = math.max(1, ctx.waves)
	local step = tonumber(skill.interval) or 0.4
	local first = math.max(0, ctx.seconds - (count - 1) * step)
	if ctx.caster then
		storms[ctx.caster] = {
			at = g,
			r = r,
			first = Clock.now() + first,
			step = step,
			count = count,
			struck = 0,
		}
	end
	-- up the slope the rocks come down, so that they fall out of the rifts
	local up = g - FALL * (HIGH / -FALL.Y)
	local all = ctx.seconds + 0.25
	local side = SgKit.viewRight(Vector3.xAxis)
	local back = UP:Cross(side)
	local places: { { where: Vector3, share: number, turn: number } } = {
		{ where = side * -0.62 + back * 0.4, share = 8 / 16, turn = 38 },
		{ where = side * 0.6 + back * 0.45, share = 11 / 16, turn = -30 },
		{ where = back * 0.12, share = 14 / 16, turn = 7 },
	}
	for i, t in BLOWS do
		-- (far away or on low: the last one alone, the widest)
		if ctx.simple and i < 3 then
			continue
		end
		SgKit.after(t, function()
			local where = up + places[i].where * r
			local long = r * places[i].share
			local a = math.rad(places[i].turn)
			local along = (side * math.cos(a) + back * math.sin(a) + UP * 0.06 * (i - 2)).Unit
			local bend = UP:Cross(along)
			local wide = long * 0.3
			local live = math.max(0.4, all - t)
			-- the sky torn open: a black gap frayed at both ends, ripped from the middle outwards (the texture is whole at the
			-- beam's far end: both halves run from their tip to the middle)
			local born = 0
			SgKit.over(live, function(_u: number, now: number): boolean?
				born = now
				return nil
			end)
			for _, s in { -1, 1 } do
				local gap = SgKit.beam(Vector3.zero, Vector3.zero, "shadowBody", c.SMOKE, {
					width = wide * 0.3,
					width1 = wide,
					seconds = live,
					hold = 0.85,
					emission = 0,
					brightness = 1,
					path = {
						fn = function(u: number): Vector3?
							local open = math.max(0.1, 1 - math.exp(-born * 14))
							local v = (1 - u) * 1.005 - 0.005
							-- bent the other way on the other side: a tear, not a plank
							return where + along * s * long * 0.62 * v * open + bend * s * long * 0.2 * v * v
						end,
						u0 = 0,
						u1 = 1,
						grow = 0,
					},
				})
				local beam = if gap then gap:FindFirstChildWhichIsA("Beam", true) else nil
				if beam then
					beam.Color = Fx.cs(c.EMBER, c.SMOKE, c.SMOKE, 0.45)
					beam.ZOffset = 1.5
				end
			end
			-- what burns behind it: seen only past its lips, dripping
			local frame = CFrame.fromMatrix(where, along, UP)
			Fx.stream(
				ctx,
				function(): CFrame?
					return frame
				end,
				"fire",
				ctx.color,
				34 + 14 * i,
				live - 0.25,
				{
					colorSeq = flame(ctx.color),
					area = V(long * 0.95, wide * 0.35, 0.6),
					normal = Enum.NormalId.Bottom,
					speed = { 1, 5 },
					spread = 25,
					life = { 0.25, 0.5 },
					sizeSeq = ns(0, wide * 0.7, 0.4, wide * 1.15, 1, wide * 0.3),
					alpha = { 0.05, 0.9 },
					rot = { 0, 360 },
					emission = 0.55,
					zOffset = -1.5,
				}
			)
		end)
	end
	-- the smoke they hang in, thicker behind
	Fx.stream(ctx, SgKit.fixedFrame(up + UP * 1.5), "smoke", c.SMOKE, 34, all - 0.4, {
		shape = "cylinder",
		area = V(r * 1.6, 1, r * 1.3),
		speed = { 0.2, 1 },
		life = { 0.8, 1.1 },
		sizeSeq = ns(0, r * 0.35, 1, r * 0.7),
		alphaSeq = ns(0, 1, 0.3, 0.3, 0.7, 0.4, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -30, 30 },
		emission = 0.05,
		zOffset = -4,
	})
end

pieces.meteorStorm_rain = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g, r = SgKit.ground(at), reach(ctx)
	local wait = BLOWS[3] + 0.3 -- silence before it
	local seconds = ctx.seconds + 0.1 - wait
	if seconds < 0.1 then
		return
	end
	local long = HIGH / -FALL.Y
	local speed = long / 0.24
	SgKit.after(wait, function()
		-- a level field turned so that its Bottom looks along the fall
		local frame = CFrame.new(g - FALL * long)
			* CFrame.fromMatrix(Vector3.zero, (-FALL):Cross(Vector3.zAxis).Unit, -FALL)
		Fx.stream(
			ctx,
			function(): CFrame?
				return frame
			end,
			"spark",
			c.HEAT,
			60,
			seconds,
			{
				area = V(r * 1.7, 1, r * 1.7),
				normal = Enum.NormalId.Bottom,
				spread = 1,
				speed = { speed * 0.9, speed * 1.1 },
				life = { 0.22, 0.24 },
				size = { 3.4, 3 },
				alpha = { 0.05, 0.3 },
				parallel = true,
				squash = -0.6,
			}
		)
		Fx.stream(
			ctx,
			function(): CFrame?
				return frame
			end,
			"spark",
			ctx.color,
			46,
			seconds,
			{
				area = V(r * 1.7, 1, r * 1.7),
				normal = Enum.NormalId.Bottom,
				spread = 1,
				speed = { speed * 0.8, speed },
				life = { 0.24, 0.27 },
				size = { 6.5, 5 },
				alpha = { 0, 0.2 },
				parallel = true,
				squash = -0.4,
				emission = 0.55,
			}
		)
	end)
end

-- Which rock this is (counted: the strikes come in order) and whether it is the last.
local function turn(ctx: Fx.Ctx, count: boolean): (boolean, Storm?)
	local storm = if ctx.caster then storms[ctx.caster] else nil
	if not storm then
		return false, nil
	end
	if count then
		storm.struck += 1
	end
	return storm.struck >= storm.count, storm
end

pieces.meteorStorm_blaze = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local last = turn(ctx, true)
	local g = SgKit.ground(at)
	local r = math.clamp(ctx.radius, 3, 8) * (if last then 1.8 else 1.15)
	Fx.pop(ctx, g + UP * 1.2, "rays", c.HOT, r * 2.7, 0.09)
	Fx.light(ctx, g + UP * 3, ctx.color, r * 4, 2.4, 0.3)
	-- the rock itself, far heavier than the shared one it takes over from: it drives in, glows in its pit and sinks
	local wide = if last then 5.6 else rng:NextNumber(2.6, 3.1)
	local stays = if last then 1.5 else 0.75
	local rock = MeshFx.take("fx_meteor", CFrame.new(g), wide / 2, c.ASH)
		or Pool.part("Ball", c.ASH, Vector3.one * wide, Enum.Material.Basalt, 0)
	local tumble = CFrame.Angles(rng:NextNumber(0, 6), rng:NextNumber(0, 6), 0)
	local rest = g + UP * wide * 0.16
	local function put(t: number)
		local out = math.max(0, 1 - t / 0.05)
		local sunk = math.clamp((t - stays + 0.3) / 0.3, 0, 1)
		MeshFx.place(
			rock,
			CFrame.new(rest - FALL * out * 5 - UP * sunk * sunk * wide) * tumble * CFrame.Angles(out, 0, 0)
		)
	end
	put(0)
	SgKit.over(stays, function(_u: number, t: number): boolean?
		put(t)
		return nil
	end, function()
		Pool.release(rock)
	end)
	-- its glowing face, until the ground has cooled it
	Fx.stream(ctx, SgKit.fixedFrame(rest), "fire", ctx.color, if last then 90 else 40, stays - 0.3, {
		colorSeq = flame(ctx.color),
		shape = "sphere",
		surface = true,
		area = Vector3.one * wide,
		speed = { 0.5, 2 },
		life = { 0.18, 0.34 },
		size = { wide * 0.36, wide * 0.14 },
		alpha = { 0.1, 0.95 },
		rot = { 0, 360 },
		emission = 0.55,
	})
	-- the tail it came down with burns out behind it: torn, dark at its end
	local long = if last then 14 else 8.5
	local tail = SgKit.beam(g - FALL * long, g, "shadowBody", ctx.color, {
		width = wide * 0.9,
		width1 = wide * 1.35,
		seconds = 0.3,
		hold = 0.3,
		alpha = 0.05,
		brightness = 1.2,
		emission = 0.5,
	})
	local beam = if tail then tail:FindFirstChildWhichIsA("Beam", true) else nil
	if beam then
		beam.Color = Fx.cs(c.FIRE_DEEP, ctx.color, c.HOT, 0.5)
	end
	Fx.spray(ctx, CFrame.lookAt(g - FALL * long * 0.5, g), "fire", ctx.color, if last then 26 else 16, {
		colorSeq = flame(ctx.color),
		area = V(wide * 0.5, wide * 0.5, long * 0.9),
		normal = Enum.NormalId.Front,
		spread = 12,
		speed = { 2, 10 },
		life = { 0.2, 0.45 },
		sizeSeq = ns(0, wide * 0.8, 0.3, wide * 0.7, 1, wide * 0.15),
		alphaSeq = ns(0, 0.1, 0.5, 0.35, 1, 1),
		rot = { 0, 360 },
		emission = 0.5,
	})
end

pieces.meteorStorm_fountain = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local last = turn(ctx, false)
	local g = SgKit.ground(at)
	local big = if last then 1.9 else 1.3
	local r = math.clamp(ctx.radius, 3, 8) * big
	local away = (OUT + UP * 1.5).Unit
	Fx.spray(ctx, g + UP * 0.6, "fire", ctx.color, if last then 34 else 24, {
		colorSeq = flame(ctx.color),
		area = V(r * 0.4, r * 0.4, 0.4),
		dir = away,
		spread = 17,
		speed = { r * 3, r * 8 },
		drag = 4,
		life = { 0.35, 0.65 },
		sizeSeq = ns(0, r * 0.28, 0.35, r * 0.62, 1, r * 0.14),
		alphaSeq = ns(0, 0.05, 0.55, 0.3, 1, 1),
		accel = V(0, 5, 0),
		rot = { 0, 360 },
		rotSpeed = { -120, 120 },
		emission = 0.55,
	})
	Fx.spray(ctx, g + UP * 0.6, "debris", c.ROCK, if last then 22 else 13, {
		dir = away,
		spread = 32,
		speed = { 20 * big, 40 * big },
		accel = V(0, -66, 0),
		life = { 0.5, 0.9 },
		size = { 1.5 * big, 0.9 * big },
		rot = { 0, 360 },
		rotSpeed = { -340, 340 },
		emission = 0,
	})
	Fx.spray(ctx, g + UP * 0.8, "spark", c.HEAT, if last then 34 else 18, {
		dir = away,
		spread = 40,
		speed = { 26 * big, 50 * big },
		drag = 1.2,
		accel = V(0, -48, 0),
		life = { 0.4, 0.8 },
		size = { 2.2, 0.5 },
		parallel = true,
		squash = -0.5,
	})
end

pieces.meteorStorm_pit = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local last, storm = turn(ctx, false)
	local g = SgKit.ground(at)
	local r = math.clamp(ctx.radius, 3, 8)
	Fx.spray(ctx, CFrame.new(g + UP * 0.4), "fire", ctx.color, 12, {
		colorSeq = flame(ctx.color),
		area = V(r * 0.7, 0.1, r * 0.7),
		spread = 8,
		speed = { 1, 3 },
		life = { 0.6, 1.3 },
		sizeSeq = ns(0, 1.2, 0.2, 3, 0.6, 2.2, 1, 0.3),
		alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
		drag = 2,
		rot = { -20, 20 },
		emission = 0.5,
	})
	SgKit.disc(g, "cracks", r * (if last then 1.7 else 1), c.HOT, {
		seconds = if last then 2.4 else 1.4,
		from = 0.3,
		grow = 0.05,
		fadeIn = 0.02,
		alpha = 0.1,
		hold = 0.35,
		to = c.FIRE_DEEP,
	})
	if last and storm then
		SgKit.after(0.45, function()
			Fx.smoke(ctx, CFrame.new(storm.at + UP * 1.5), c.SMOKE, 16, 3.6, {
				area = V(storm.r * 1.3, 1, storm.r * 1.3),
				alphaSeq = ns(0, 1, 0.2, 0.45, 0.5, 0.55, 1, 1),
				life = { 1.1, 1.8 },
			})
			Fx.embers(ctx, storm.at + UP, c.HEAT, 34, storm.r * 1.4, {
				size = { 1.1, 0.1 },
				speed = { 2, 7 },
				life = { 0.9, 1.8 },
			})
		end)
		-- the last one: a wave of heat over the whole circle
		SgKit.disc(storm.at, "glow", storm.r * 1.25, c.EMBER, {
			seconds = 0.9,
			from = 0.25,
			grow = 0.45,
			fadeIn = 0.02,
			alpha = 0.3,
			hold = 0.4,
			to = c.FIRE_DEEP,
		})
		Fx.ring(ctx, storm.at + UP * 0.9, "fire", ctx.color, 56, storm.r * 3.9, {
			colorSeq = flame(ctx.color),
			drag = 3,
			spread = 4,
			speed = { storm.r * 3.4, storm.r * 4 },
			life = { 0.42, 0.55 },
			sizeSeq = ns(0, 2, 0.5, 5.4, 1, 1.6),
			alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
			rot = { -20, 20 },
			emission = 0.5,
		})
		return
	end
	Fx.ring(ctx, g + UP * 0.6, "smoke", c.DUST_DARK, 14, r * 4, {
		drag = 4,
		spread = 6,
		life = { 0.45, 0.7 },
		sizeSeq = ns(0, r * 0.25, 0.4, r * 0.55, 1, r * 0.75),
		alphaSeq = ns(0, 0.1, 0.4, 0.4, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
end

return { pieces = pieces }
