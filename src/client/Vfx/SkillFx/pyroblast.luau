--!strict
-- Pyroblast's pieces (Data/SkillFx/pyroblast). The motion: the ball swells on the left palm for the whole aim (1 s) and
-- drags the arm out to the side; it leaves at the end of the loop, its pull takes the body off the ground.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local BEAT = 0.25 -- seconds between the pulses of the sun
local HUSH = 0.08 -- it shrinks and darkens this long before it leaves
local OPEN = 0.07 -- at the target: silence between the arrival and the corona
local TONGUE = 0.5 -- the life of the corona's tongues
local LONG = { 1.3, 0.85, 1.1, 0.75, 1.4, 0.9, 1.2, 0.8 } -- their lengths, shares of REACH (the last fifth is frayed to nothing)
local REACH = 7.5 -- studs of the corona (one target: no true radius to show)

local function flame(color: Color3): ColorSequence
	return Fx.cs(color:Lerp(c.FIRE_HOT, 0.45), color, c.FIRE_DEEP, 0.35)
end

-- The sun's diameter `t` seconds into a gathering of `live` seconds: a jump at every pulse, small and dark at the end.
local function swell(t: number, live: number): number
	if t > live - HUSH then
		return 2
	end
	local beat = math.floor(t / BEAT)
	local into = (t - beat * BEAT) / BEAT
	local full = math.clamp(live / BEAT, 1, 4)
	local size = 1.2 + 2.6 * math.min(1, beat / math.max(1, full - 1))
	return size * (1 + 0.3 * math.max(0, 1 - into * 4))
end

pieces.pyroblast_sun = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	local live = ctx.seconds
	-- over the palm, clear of the hand
	local function centre(): CFrame?
		local f = hand()
		return if f then CFrame.new(f.Position + UP * 0.7) else nil
	end
	local function heart(): Vector3?
		local f = centre()
		return if f then f.Position else nil
	end
	local steps = math.max(1, math.ceil((live - HUSH) / BEAT))
	for i = 1, steps do
		local at = (i - 1) * BEAT
		local rest = math.min(BEAT, live - HUSH - at)
		if rest < 0.03 then
			break
		end
		SgKit.after(at, function()
			local size = swell(at + BEAT * 0.5, live + 1)
			Fx.stream(ctx, centre, "fire", ctx.color, 85, rest + 0.02, {
				colorSeq = flame(ctx.color),
				shape = "sphere",
				area = Vector3.one * size * 0.75,
				speed = { 0.4, 1.4 },
				life = { 0.14, 0.24 },
				size = { size * 0.85, size * 0.45 },
				alpha = { 0.12, 0.9 },
				rot = { 0, 360 },
				rotSpeed = { -120, 120 },
				locked = true,
				emission = 0.55,
			})
			local p = heart()
			if p then
				-- the pulse: heat thrown off
				Fx.pop(ctx, p, "glow", c.HEAT, size * 2.6, 0.14, { emission = 0.6 })
			end
		end)
	end
	Fx.stream(ctx, centre, "glow", c.FIRE_HOT:Lerp(ctx.color, 0.25), 22, live - HUSH, {
		speed = { 0, 0 },
		life = { 0.12, 0.16 },
		size = { 1.5, 1.7 },
		alpha = { 0.1, 0.6 },
		locked = true,
		emission = 0.85,
		zOffset = 0.6,
	})
	SgKit.standDisc(heart, "rays", 4.4, c.HEAT, {
		seconds = live - HUSH,
		roll = 2.4,
		from = 0.3,
		grow = 0.8,
		alpha = 0.25,
		hold = 0.97,
	})
	SgKit.after(live - HUSH, function()
		-- it draws breath: small, dark
		Fx.stream(ctx, centre, "smoke", c.SMOKE, 60, HUSH, {
			speed = { 0, 0.5 },
			life = { 0.08, 0.12 },
			size = { 2.2, 1.6 },
			alpha = { 0.3, 0.8 },
			rot = { 0, 360 },
			locked = true,
			emission = 0,
			zOffset = 0.8,
		})
	end)
end

pieces.pyroblast_heat = function(ctx: Fx.Ctx)
	local hand = Fx.point(ctx, "l", 0.6)
	local live = ctx.seconds
	local feet = Fx.feetOf(ctx)
	local lines = if ctx.simple then 2 else 4
	for i = 1, lines do
		-- a strand creeps over the ground, then climbs into the sun
		SgKit.after((i - 1) * 0.16 + 0.08, function()
			local rest = live - HUSH - (i - 1) * 0.16 - 0.08
			if rest < 0.1 or Fx.cut(ctx) then
				return
			end
			local a = i * 2.4 + 0.5
			local out = feet + V(math.cos(a), 0, math.sin(a)) * 9
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.EMBER, {
				core = true,
				width = 0.12,
				width1 = 0.5,
				seconds = rest,
				hold = 0.8,
				alpha = 0.15,
				brightness = 1.25,
				path = {
					fn = function(u: number): Vector3?
						local p = hand()
						if not p then
							return nil
						end
						local low = out:Lerp(V(p.X, out.Y, p.Z), u) + UP * 0.25
						return low + UP * (p.Y - low.Y) * u * u * u
					end,
					u0 = 0,
					u1 = 1,
					grow = 0.22,
				},
			})
		end)
	end
	-- embers over the ground, all of them on their way to it
	Fx.gather(
		ctx,
		function(): CFrame?
			local p = hand()
			return if p then CFrame.new(p) else nil
		end,
		"spark",
		c.HEAT,
		6.5,
		60,
		live - HUSH - 0.05,
		{
			life = { 0.3, 0.42 },
			size = { 2, 0.7 },
			parallel = true,
			squash = -0.4,
		}
	)
	Fx.stream(ctx, SgKit.fixedFrame(feet + UP * 0.2), "spark", c.EMBER, 34, live - HUSH, {
		area = V(11, 0.1, 11),
		dir = UP,
		spread = 12,
		speed = { 2, 7 },
		accel = V(0, 8, 0),
		life = { 0.4, 0.7 },
		size = { 1.1, 0.3 },
		parallel = true,
	})
	Fx.stream(ctx, SgKit.fixedFrame(feet + UP * 0.5), "smoke", c.DUST, 16, live - HUSH, {
		area = V(9, 0.1, 9),
		speed = { 0.5, 2 },
		life = { 0.4, 0.7 },
		size = { 1.6, 3 },
		alpha = { 0.6, 1 },
		rot = { 0, 360 },
		emission = 0,
	})
	-- the light round him grows with every pulse
	for i = 0, math.floor(live / BEAT) do
		SgKit.after(i * BEAT, function()
			local p = hand()
			if p then
				Fx.light(ctx, p, ctx.color, 10 + 4 * i, 1.2 + 0.25 * i, BEAT * 1.3)
			end
		end)
	end
end

pieces.pyroblast_sling = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = if ctx.aim then (ctx.aim - at).Unit else Fx.look(ctx)
	Fx.pop(ctx, at, "rays", c.HOT, 7, 0.08)
	Fx.light(ctx, at, ctx.color, 20, 2.2, 0.2)
	Fx.sparks(ctx, at, c.HEAT, 26, 34, { dir = look, spread = 20, life = { 0.25, 0.5 }, size = { 1.6, 0.4 } })
	Fx.dust(ctx, CFrame.new(Fx.feetOf(ctx) + UP * 0.4), c.DUST, 14, 2.2, {
		dir = -look + UP * 0.2,
		spread = 35,
		speed = { 6, 14 },
	})
end

flights.pyroblast_flight = SgKit.flight(nil, {
	ride = function(at: SgKit.Follow, seconds: number, color: Color3, _size: number, simple: boolean, shot: SgKit.Shot)
		local function centre(): Vector3?
			local f = at()
			return if f then f.Position else nil
		end
		SgKit.stream(at, "smoke", c.SMOKE, 46, seconds, {
			speed = { 0, 0.4 },
			life = { 0.14, 0.22 },
			size = { 5.2, 3.6 },
			alpha = { 0.35, 1 },
			rot = { 0, 360 },
			emission = 0,
			zOffset = -1,
			simple = simple,
		})
		SgKit.stream(at, "fire", color, 120, seconds, {
			colorSeq = flame(color),
			shape = "sphere",
			area = Vector3.one * 1.8,
			speed = { 0, 1 },
			life = { 0.12, 0.2 },
			size = { 3.4, 2 },
			alpha = { 0.08, 0.8 },
			rot = { 0, 360 },
			locked = true,
			emission = 0.55,
			simple = simple,
		})
		-- the tail, five studs and more, falling into embers
		SgKit.stream(at, "fire", color, 170, seconds, {
			colorSeq = flame(color),
			area = Vector3.one * 1.4,
			speed = { 0.5, 3 },
			life = { 0.22, 0.42 },
			sizeSeq = ns(0, 3, 0.4, 2.3, 1, 0.3),
			alphaSeq = ns(0, 0.2, 0.6, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0.5,
			simple = simple,
		})
		-- the leash: from the hand to the sun until it tears
		SgKit.beam(shot.from, shot.from, "trailSoft", c.HEAT, {
			core = true,
			width = 0.5,
			width1 = 1.6,
			seconds = 0.13,
			hold = 0.7,
			brightness = 1.2,
			emission = 0.6,
			follow = function(): (Vector3?, Vector3?)
				local p = centre()
				if not p then
					return nil, nil
				end
				return shot.from, p
			end,
		})
		if simple then
			return
		end
		SgKit.standDisc(centre, "rays", 4.6, c.HOT, { seconds = seconds + 0.02, roll = 9, alpha = 0.15, hold = 1 })
		SgKit.stream(at, "glow", c.FIRE_HOT:Lerp(color, 0.3), 24, seconds, {
			speed = { 0, 0 },
			life = { 0.1, 0.14 },
			size = { 3.4, 3.8 },
			alpha = { 0.15, 0.7 },
			locked = true,
			emission = 0.8,
			zOffset = 0.5,
		})
		-- the grass under it catches
		SgKit.stream(
			function(): CFrame?
				local p = centre()
				return if p then CFrame.new(SgKit.ground(p) + UP * 0.4) else nil
			end,
			"fire",
			color,
			60,
			seconds,
			{
				colorSeq = flame(color),
				area = V(0.8, 0.1, 0.8),
				speed = { 1, 3 },
				spread = 8,
				life = { 0.4, 0.8 },
				sizeSeq = ns(0, 0.7, 0.3, 1.7, 1, 0.2),
				alpha = { 0.15, 1 },
				rot = { -20, 20 },
				emission = 0.5,
			}
		)
	end,
})

pieces.pyroblast_collapse = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	-- it falls in on itself
	Fx.spray(ctx, at, "fire", ctx.color, 30, {
		colorSeq = Fx.cs(c.FIRE_DEEP, ctx.color, c.HOT),
		shape = "sphere",
		surface = true,
		inward = true,
		spread = 0,
		area = Vector3.one * 6,
		speed = { 36, 42 },
		life = { OPEN, OPEN + 0.01 },
		size = { 2.6, 0.8 },
		alpha = { 0.2, 0 },
		rot = { 0, 360 },
		emission = 0.6,
	})
	-- the sun itself, whole in the frame it arrives, shrinking to the point
	Fx.spray(ctx, at, "fire", ctx.color, 12, {
		colorSeq = Fx.cs(c.HOT, c.SPARK, ctx.color),
		shape = "sphere",
		area = Vector3.one * 1.6,
		speed = { 0, 0 },
		life = { OPEN, OPEN + 0.02 },
		size = { 4.4, 1.2 },
		alpha = { 0.05, 0.2 },
		rot = { 0, 360 },
		emission = 0.7,
		zOffset = 1.5,
		exact = true,
	})
	SgKit.after(OPEN, function()
		Fx.pop(ctx, at, "glow", c.HOT, 13, 0.1, { emission = 0.8 })
		Fx.light(ctx, at + UP * 2, ctx.color, 34, 2.8, 0.6)
	end)
end

pieces.pyroblast_corona = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	SgKit.after(OPEN, function()
		SgKit.standDisc(at, "rays", REACH * 1.45, c.HOT, {
			seconds = 0.34,
			from = 0.1,
			grow = 0.36,
			roll = 1.2,
			alpha = 0.05,
			hold = 0.45,
			to = ctx.color,
		})
		-- prominences: ragged tongues of fire torn out of the disc, none as long as the next, all bent a little one way; pale
		-- at the root, dark ember where they fray (the texture's whole end lies at the beam's far end: u runs tip to root)
		local side = SgKit.viewRight(Vector3.xAxis)
		local n = if ctx.simple then 5 else 8
		local born = 0
		SgKit.over(TONGUE, function(_u: number, t: number): boolean?
			born = t
			return nil
		end)
		for i = 1, n do
			local a = (i + SgKit.rng:NextNumber(-0.25, 0.25)) / n * math.pi * 2 + 0.2
			local tall = LONG[(i - 1) % #LONG + 1] * REACH * SgKit.rng:NextNumber(0.94, 1.06)
			local late = SgKit.rng:NextNumber(0, 0.05)
			local wide = 2.4 + 0.1 * tall
			local holder = SgKit.beam(at, at, "shadowBody", ctx.color, {
				width = wide * 0.6,
				width1 = wide,
				seconds = TONGUE,
				hold = 0.45,
				brightness = 1.25,
				emission = 0.5,
				path = {
					fn = function(u: number): Vector3?
						-- shot out, then slowly on
						local g = 1 - math.exp(-math.max(0.012, born - late + 0.02) * 22) + born * 0.35
						local v = 1 - u
						local turn = a + v * v * math.rad(22)
						local r = 0.4 + (tall * g - 0.4) * v
						return at + side * math.cos(turn) * r + UP * math.sin(turn) * r
					end,
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			})
			local beam = if holder then holder:FindFirstChildWhichIsA("Beam", true) else nil
			if beam then
				beam.Color = ColorSequence.new({
					ColorSequenceKeypoint.new(0, c.FIRE_DEEP),
					ColorSequenceKeypoint.new(0.45, ctx.color),
					ColorSequenceKeypoint.new(0.8, c.SPARK),
					ColorSequenceKeypoint.new(1, c.HOT),
				})
			end
		end
		-- fire running along them
		Fx.spray(ctx, at, "fire", ctx.color, 32, {
			colorSeq = flame(ctx.color),
			spread = 180,
			speed = { REACH * 2, REACH * 7 },
			drag = 5,
			life = { 0.35, 0.6 },
			sizeSeq = ns(0, 1.6, 0.35, 3.2, 1, 0.6),
			alphaSeq = ns(0, 0.05, 0.6, 0.3, 1, 1),
			parallel = true, -- tongues point the way they fly
			squash = -0.25,
			emission = 0.55,
		})
	end)
end

pieces.pyroblast_shell = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	SgKit.after(OPEN + 0.03, function()
		Fx.spray(ctx, at, "fire", ctx.color, 34, {
			colorSeq = flame(ctx.color),
			shape = "sphere",
			area = Vector3.one * 3,
			spread = 180,
			speed = { 8, 20 },
			drag = 4,
			life = { 0.45, 0.85 },
			sizeSeq = ns(0, 2.4, 0.35, 5, 1, 1.4),
			alphaSeq = ns(0, 0.05, 0.55, 0.3, 1, 1),
			accel = V(0, 9, 0),
			rot = { 0, 360 },
			rotSpeed = { -90, 90 },
			emission = 0.5,
		})
		Fx.spray(ctx, at, "spark", c.HEAT, 44, {
			spread = 180,
			speed = { 28, 60 },
			drag = 1.7,
			life = { 0.6, 1.2 },
			size = { 2.4, 0.5 },
			accel = V(0, -36, 0),
			parallel = true,
			squash = -0.5,
		})
		local g = SgKit.ground(at)
		Fx.ring(ctx, g + UP * 0.6, "smoke", c.DUST, 22, 34, {
			drag = 4,
			spread = 5,
			life = { 0.6, 1 },
			sizeSeq = ns(0, 1.8, 0.4, 3.8, 1, 5),
			alphaSeq = ns(0, 0.15, 0.4, 0.4, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.spray(ctx, g + UP * 0.4, "debris", c.ROCK, 14, {
			area = V(3, 0.2, 3),
			spread = 50,
			speed = { 18, 34 },
			accel = V(0, -62, 0),
			life = { 0.6, 1 },
			size = { 1.2, 0.7 },
			rot = { 0, 360 },
			rotSpeed = { -320, 320 },
			emission = 0,
		})
	end)
end

pieces.pyroblast_scorch = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(OPEN, function()
		SgKit.disc(g, "cracks", REACH * 0.85, c.HOT, {
			seconds = 1.8,
			from = 0.3,
			grow = 0.05,
			fadeIn = 0.02,
			alpha = 0.1,
			hold = 0.35,
			to = c.FIRE_DEEP,
		})
	end)
	SgKit.after(OPEN + 0.22, function()
		Fx.smoke(ctx, CFrame.new(at + UP * 2), c.SMOKE, 16, 3.6, {
			area = V(5, 3, 5),
			speed = { 2, 6 },
			spread = 25,
			alphaSeq = ns(0, 1, 0.15, 0.3, 0.5, 0.5, 1, 1),
			life = { 1, 1.7 },
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.4), "fire", ctx.color, 46, 1, {
			colorSeq = flame(ctx.color),
			area = V(6, 0.1, 6),
			speed = { 1, 4 },
			spread = 8,
			life = { 0.3, 0.5 },
			sizeSeq = ns(0, 0.7, 0.3, 1.9, 1, 0.2),
			alpha = { 0.15, 1 },
			rot = { -20, 20 },
			emission = 0.5,
		})
		-- ash and embers come down slowly
		Fx.spray(ctx, CFrame.new(at + UP * 4), "spark", c.HEAT, 24, {
			area = V(11, 4, 11),
			speed = { 0, 2 },
			accel = V(0, -5, 0),
			life = { 0.9, 1.6 },
			size = { 1, 0.2 },
			alphaSeq = ns(0, 0, 0.7, 0.2, 1, 1),
		})
	end)
end

return { pieces = pieces, flights = flights }
