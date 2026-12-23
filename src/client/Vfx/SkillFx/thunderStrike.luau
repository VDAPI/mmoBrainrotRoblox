--!strict
-- Thunder Strike's pieces (Data/SkillFx/thunderStrike). The motion: the weapon names the target (0.12-0.19), is lifted to the
-- sky (0.31) and rammed down as a lightning rod at the hit (0.42); the bolt falls ctx.seconds (0.5) later, the mage already
-- rising. That half second is filled: a charge runs over the ground, the sky comes down in steps.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local rng = SgKit.rng

local CLOUD = c.STORM_DEEP:Lerp(c.SMOKE, 0.66)
local HIGH = 10.8 -- studs from the ground to the cloud: low enough for the game's camera
local DARK = 0.06 -- seconds of darkness before the bolt
local EARLY = 0.03 -- the bolt is drawn this long before the blow: it is there on the frame of the hit

-- The corners of a bolt from a down to b: hard kinks thrown aslant to the view, so that they show from every side.
local function corners(a: Vector3, b: Vector3, n: number, jag: number): { Vector3 }
	local dir = b - a
	local side = SgKit.viewRight(Vector3.xAxis)
	side = side * 0.75 + side:Cross(UP) * 0.65
	local sign = if rng:NextNumber() < 0.5 then -1 else 1
	local list = { a }
	for i = 1, n - 1 do
		list[i + 1] = a + dir * ((i + rng:NextNumber(-0.28, 0.28)) / n) + side * sign * jag * rng:NextNumber(0.55, 1.25)
		sign = if rng:NextNumber() < 0.2 then sign else -sign
	end
	list[n + 1] = b
	return list
end

local function line(a: Vector3, b: Vector3, w0: number, w1: number, seconds: number, color: Color3)
	SgKit.beam(a, b, "trailSoft", color, {
		core = true,
		width = w0,
		width1 = w1,
		seconds = seconds,
		hold = 0.6,
		brightness = 1.35,
		emission = 0.85,
	})
end

local function rod(ctx: Fx.Ctx): Vector3
	local a, b = SgKit.point(ctx.caster, "tip"), SgKit.point(ctx.caster, "foot")
	local low = if a and b then (if a.Y < b.Y then a else b) else a or b
	return SgKit.ground(low or Fx.feetOf(ctx))
end

local function cloud(ctx: Fx.Ctx, g: Vector3, seconds: number, live: SgKit.Follow?)
	Fx.stream(ctx, live or SgKit.fixedFrame(g + UP * HIGH), "smoke", CLOUD, 60, seconds, {
		shape = "cylinder",
		area = V(8, 1.2, 8),
		speed = { 0.2, 1 },
		life = { 0.45, 0.7 },
		sizeSeq = ns(0, 3.6, 1, 6),
		alphaSeq = ns(0, 1, 0.2, 0, 0.75, 0.08, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -30, 30 },
		emission = 0.08,
	})
end

pieces.thunderStrike_name = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	local aim = ctx.aim
	SgKit.after(0.12, function()
		-- the weapon names it
		if aim then
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.STORM_VIOLET, {
				core = true,
				width = 0.16,
				seconds = 0.1,
				hold = 0.6,
				alpha = 0.2,
				brightness = 1.2,
				follow = function(): (Vector3?, Vector3?)
					local t = tip()
					return if t then t.Position else nil, aim
				end,
			})
		end
	end)
	SgKit.after(0.2, function()
		Fx.stream(ctx, tip, "spark", c.STORM_VIOLET, 80, ctx.seconds - 0.2, {
			dir = UP,
			spread = 45,
			speed = { 6, 18 },
			life = { 0.1, 0.22 },
			size = { 1.7, 0.3 },
			parallel = true,
			squash = -0.5,
		})
		Fx.stream(ctx, tip, "glow", c.STORM_DEEP, 30, ctx.seconds - 0.24, {
			speed = { 0, 0 },
			life = { 0.08, 0.12 },
			size = { 2.2, 3 },
			alpha = { 0.4, 0.9 },
			locked = true,
			emission = 0.5,
		})
		if aim then
			local g = SgKit.ground(aim)
			cloud(ctx, g, ctx.seconds - 0.2, function(): CFrame?
				return if Fx.cut(ctx) then nil else CFrame.new(g + UP * HIGH)
			end)
		end
	end)
end

pieces.thunderStrike_rod = function(ctx: Fx.Ctx)
	local p = rod(ctx)
	Fx.sparks(
		ctx,
		p + UP * 0.3,
		c.STORM_VIOLET,
		22,
		28,
		{ dir = UP, spread = 65, size = { 1.5, 0.3 }, life = { 0.2, 0.45 } }
	)
	Fx.dust(ctx, CFrame.new(p + UP * 0.3), c.DUST_DARK, 8, 2, { spreadXY = Vector2.new(80, 80) })
end

pieces.thunderStrike_fall = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local wait = math.max(0.1, ctx.seconds)
	local lead = wait - EARLY - DARK
	cloud(ctx, g, wait + 0.25)

	-- lit from inside, harder as the bolt comes near
	for i, u in { 0.3, 0.62, 0.9 } do
		SgKit.after(lead * u, function()
			local off = V(rng:NextNumber(-2.5, 2.5), 0.2, rng:NextNumber(-2.5, 2.5))
			Fx.pop(ctx, g + UP * HIGH + off, "glow", c.STORM_VIOLET, 5 + i, 0.09, { emission = 0.8, zOffset = 2 })
		end)
	end

	-- the charge runs over the ground from the rod to the target: a jagged burning line, sparks at its head
	local from = rod(ctx)
	local way = g - from
	local side = if way.Magnitude > 1 then way:Cross(UP).Unit else Vector3.xAxis
	local bends = { from }
	for i = 1, 3 do
		local off = side * (if i % 2 == 0 then 1 else -1) * rng:NextNumber(0.7, 1.4)
		bends[i + 1] = SgKit.ground(from + way * (i / 4) + off)
	end
	bends[5] = g
	local run = lead * 0.95
	for i = 1, 4 do
		SgKit.after(run * (i - 1) / 4, function()
			local a, b = bends[i] + UP * 0.2, bends[i + 1] + UP * 0.2
			SgKit.beam(a, b, "trailSoft", c.STORM_VIOLET, {
				core = true,
				width = 0.42,
				seconds = lead - run * (i - 1) / 4,
				path = {
					fn = function(u: number): Vector3?
						return a:Lerp(b, u)
					end,
					u0 = 0,
					u1 = 1,
					grow = run / 4,
				},
				trail = 0.32,
				to = c.STORM_DEEP,
				white = 0.35,
				taper = 0.3,
				brightness = 1.2,
				emission = 0.7,
			})
		end)
	end
	local done = 0
	SgKit.over(run, function(u: number): boolean?
		done = u
		return nil
	end)
	Fx.stream(
		ctx,
		function(): CFrame?
			local k = math.clamp(done * 4, 0, 3.999)
			local i = math.floor(k)
			return CFrame.new(bends[i + 1]:Lerp(bends[i + 2], k - i) + UP * 0.4)
		end,
		"spark",
		c.STORM_VIOLET,
		90,
		run,
		{
			dir = UP,
			spread = 60,
			speed = { 6, 16 },
			accel = V(0, -40, 0),
			life = { 0.15, 0.35 },
			size = { 1.7, 0.3 },
			parallel = true,
			squash = -0.5,
		}
	)

	-- the forerunner: down out of the cloud, a step at a time
	local steps = { g + UP * HIGH }
	for i = 1, 4 do
		local h = HIGH * (1 - i * 0.21)
		steps[i + 1] = g + V(rng:NextNumber(-1.6, 1.6), h, rng:NextNumber(-1.6, 1.6))
	end
	for i = 1, 4 do
		SgKit.after(lead * i / 4.6, function()
			SgKit.beam(steps[i], steps[i + 1], "trailSoft", c.STORM_VIOLET:Lerp(c.STORM_WHITE, 0.4), {
				core = true,
				width = 0.4,
				width1 = 0.3,
				seconds = lead - lead * i / 4.6,
				hold = 0.7,
				alpha = 0.15,
				brightness = 1.1,
				emission = 0.7,
			})
		end)
	end

	SgKit.after(wait - EARLY, function()
		local foot = g + UP * 0.2
		local function trunk(width: number, seconds: number)
			local sky = g + V(rng:NextNumber(-0.8, 0.8), HIGH - 0.4, rng:NextNumber(-0.8, 0.8))
			local n = if ctx.simple then 4 else 6
			local bolt = corners(sky, foot, n, 1.5)
			for i = 1, n do
				line(
					bolt[i],
					bolt[i + 1],
					width * (1 - 0.35 * (i - 1) / n),
					width * (1 - 0.35 * i / n),
					seconds,
					c.STORM_WHITE
				)
			end
			-- thin forks off its outer kinks
			for k = 1, if ctx.simple then 1 else 2 do
				local from1 = bolt[k * 2]
				local out = V(from1.X - g.X, 0, from1.Z - g.Z)
				local way = (if out.Magnitude > 0.2 then out.Unit else Vector3.xAxis) * rng:NextNumber(2.4, 3.4)
				line(from1, from1 + way - UP * rng:NextNumber(1.6, 2.6), width * 0.45, 0.04, seconds, c.STORM_VIOLET)
			end
			-- the violet glare round the whole trunk
			Fx.spray(ctx, g + UP * HIGH * 0.5, "glow", c.STORM_DEEP, 20, {
				area = V(0.8, HIGH * 0.95, 0.8),
				speed = { 0, 0 },
				life = { seconds, seconds * 1.15 },
				size = { width * 5.5, width * 5 },
				alpha = { 0.4, 0.95 },
				emission = 0.5,
				zOffset = -1.5,
			})
			Fx.pop(ctx, sky + UP * 0.5, "glow", c.STORM_VIOLET, 9, seconds, { emission = 0.8, zOffset = 2 })
		end
		trunk(0.6, 0.07)
		-- dark for a moment, then harder, another way down
		SgKit.after(0.09 + EARLY, function()
			trunk(0.78, 0.2)
		end)
	end)
end

pieces.thunderStrike_flash = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	Fx.pop(ctx, g + UP * 1.4, "rays", c.STORM_WHITE, 7, 0.06)
	Fx.light(ctx, g + UP * 4, c.STORM_VIOLET, 26, 2.4, 0.09)
	SgKit.after(0.09, function()
		Fx.pop(ctx, g + UP * 1.4, "rays", c.STORM_WHITE, 11, 0.1)
		Fx.light(ctx, g + UP * 4, c.STORM_VIOLET, 34, 3, 0.35)
	end)
end

pieces.thunderStrike_ground = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.disc(g, "cracks", 8.5, c.STORM_VIOLET, { seconds = 1.6, from = 0.5, grow = 0.05, fadeIn = 0.02, alpha = 0.1 })
	SgKit.after(0.1, function()
		-- the ground jumps, lit from inside
		Fx.pop(ctx, g + UP * 1.5, "glow", c.STORM_DEEP, 13, 0.4, { emission = 0.5, zOffset = -2 })
		Fx.spray(ctx, g + UP * 0.5, "debris", c.ROCK, 20, {
			dir = UP,
			spread = 42,
			speed = { 18, 38 },
			accel = V(0, -70, 0),
			life = { 0.6, 1 },
			size = { 1.3, 0.6 },
			alphaSeq = ns(0, 0, 0.8, 0, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0,
		})
		Fx.ring(ctx, g + UP * 0.7, "smoke", c.DUST_DARK:Lerp(c.STORM_DEEP, 0.3), 18, 22, {
			life = { 0.5, 0.9 },
			sizeSeq = ns(0, 1.6, 1, 4.6),
			alphaSeq = ns(0, 0.15, 0.5, 0.4, 1, 1),
			rot = { 0, 360 },
			emission = 0.05,
		})
		Fx.sparks(
			ctx,
			g + UP * 1.2,
			c.STORM_VIOLET,
			34,
			48,
			{ size = { 2.2, 0.4 }, life = { 0.35, 0.75 }, dir = UP, spread = 80 }
		)
	end)
	SgKit.after(0.35, function()
		-- charges creeping in the cracks, smoke off the scorched spot
		Fx.stream(
			ctx,
			function(): CFrame?
				local a = rng:NextNumber(0, math.pi * 2)
				local d = rng:NextNumber(0.5, 6)
				return CFrame.new(g + V(math.cos(a) * d, 0.3, math.sin(a) * d))
			end,
			"spark",
			c.STORM_VIOLET,
			50,
			0.85,
			{
				dir = UP,
				spread = 50,
				speed = { 2, 9 },
				life = { 0.12, 0.28 },
				size = { 1.7, 0.4 },
				parallel = true,
			}
		)
		Fx.smoke(ctx, CFrame.new(g + UP * 0.8), CLOUD, 9, 2.2, { area = V(3, 0.4, 3), speed = { 2, 5 } })
	end)
	-- the rod smokes behind the rising mage
	local p = rod(ctx)
	Fx.smoke(ctx, CFrame.new(p + UP * 0.4), CLOUD, 5, 1.1, { speed = { 2, 4 }, life = { 0.7, 1.1 } })
end

return { pieces = pieces }
