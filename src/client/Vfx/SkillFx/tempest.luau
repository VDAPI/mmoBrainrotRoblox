--!strict
-- Tempest's pieces (Data/SkillFx/tempest). The motion: the left hand closes on a bolt overhead (0.24-0.31), he hangs on it, the
-- line snaps taut at the hit (0.55), at 0.71-0.78 he tears it down out of the sky and stamps.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local rng = SgKit.rng
local pieces: { [string]: Fx.Piece } = {}

local CATCH = 0.28 -- seconds into the cast the hand closes on the bolt
local TEAR = 0.2 -- seconds from the hit to the tear
local HIGH = 20 -- studs of the line over the hand
local WALL = 5.5 -- height of the eye's wall
local SPIN = 1.9 -- rad/s it turns, always the same way
local CLOUD = c.STORM_DEEP:Lerp(c.SMOKE, 0.7)
local MIST = Color3.fromHex("#7D74A8")

-- The storm a strike belongs to: the wall it leaps from.
local fields: { [Model]: { g: Vector3, r: number, ends: number, n: number } } = setmetatable({}, { __mode = "k" }) :: any

-- One stroke of broken lightning through the points: pale broken pieces, sharp at both ends, in one soft violet halo
-- (points beams).
local function stroke(points: { Vector3 }, width: number, seconds: number, simple: boolean)
	local n = #points - 1
	if not simple then
		SgKit.beam(points[1], points[n + 1], "glow", c.STORM_DEEP, {
			width = width * 8,
			seconds = seconds,
			hold = 0.5,
			alpha = 0.25,
			emission = 0.55,
			brightness = 1.2,
		})
	end
	for i = 1, n do
		SgKit.beam(points[i], points[i + 1], "trailSoft", c.STORM_WHITE, {
			core = true,
			width = if i == 1 then width * 0.35 else width,
			width1 = if i == n then width * 0.3 else width,
			seconds = seconds,
			hold = 0.6,
			emission = 0.75,
			brightness = 1.2,
		})
	end
end

local function broken(a: Vector3, b: Vector3, n: number, jag: number): { Vector3 }
	local points = { a }
	local side = SgKit.viewRight(Vector3.xAxis)
	local sign = if rng:NextNumber() < 0.5 then -1 else 1
	for i = 1, n - 1 do
		sign = -sign
		points[i + 1] = a:Lerp(b, i / n + rng:NextNumber(-0.06, 0.06))
			+ (side * sign + UP * rng:NextNumber(-0.3, 0.3)) * jag * rng:NextNumber(0.7, 1.2)
	end
	points[n + 1] = b
	return points
end

pieces.tempest_catch = function(ctx: Fx.Ctx)
	local hand = Fx.point(ctx, "l")
	local catch = math.min(CATCH, ctx.seconds * 0.5)
	local sky = Fx.feetOf(ctx) + UP * (HIGH + 5) + Fx.look(ctx) * 3
	local aim = ctx.aim
	if aim then
		-- the sky over the circle goes dark
		local g, r = SgKit.ground(aim), math.clamp(ctx.radius, 6, 20)
		local over = CFrame.new(g + UP * 14)
		Fx.stream(
			ctx,
			function(): CFrame?
				return if Fx.cut(ctx) then nil else over
			end,
			"smoke",
			CLOUD,
			60,
			ctx.seconds,
			{
				area = V(r * 1.7, 2, r * 1.7),
				shape = "disc",
				speed = { 0.2, 1 },
				life = { 0.6, 0.9 },
				sizeSeq = ns(0, r * 0.4, 1, r * 0.75),
				alphaSeq = ns(0, 1, 0.3, 0.25, 0.7, 0.35, 1, 1),
				rot = { 0, 360 },
				emission = 0.03,
			}
		)
	end
	SgKit.after(math.max(0, catch - 0.08), function()
		local p = hand()
		if p then
			stroke(broken(sky, p, 3, 1.6), 0.35, 0.07, true)
		end
	end)
	SgKit.after(catch, function()
		local p = hand()
		if not p then
			return
		end
		Fx.pop(ctx, p, "hitStar", c.STORM_WHITE, 6, 0.09)
		Fx.light(ctx, p, c.STORM_VIOLET, 20, 2, 0.25)
		local live = ctx.seconds - catch - 0.05
		-- he hangs on it: the line writhes, a new shape every moment, thicker and thicker
		local n = math.max(1, math.floor(live / 0.07))
		for i = 0, n - 1 do
			SgKit.after(i * live / n, function()
				local q = hand()
				if q and not Fx.cut(ctx) then
					stroke(broken(sky, q, 3, 2.2 - 1.4 * i / n), 0.25 + 0.4 * i / n, live / n, false)
				end
			end)
		end
		Fx.stream(ctx, Fx.follow(ctx, "l"), "hitStar", c.STORM_VIOLET, 40, live, {
			speed = { 0, 0 },
			life = { 0.05, 0.09 },
			size = { 3, 4 },
			rot = { 0, 360 },
			locked = true,
			emission = 0.7,
		})
		Fx.stream(ctx, Fx.follow(ctx, "l"), "spark", c.STORM_VIOLET, 90, live, {
			dir = -UP,
			spread = 60,
			speed = { 8, 24 },
			accel = V(0, -30, 0),
			life = { 0.2, 0.4 },
			size = { 1.8, 0.4 },
			parallel = true,
			squash = -0.7,
		})
	end)
	-- the grass below him is pressed out by the wind
	SgKit.after(catch, function()
		Fx.ring(ctx, Fx.feetOf(ctx) + UP * 0.7, "smoke", MIST, 18, 18, {
			drag = 3,
			life = { 0.4, 0.7 },
			sizeSeq = ns(0, 1, 1, 3.4),
			alphaSeq = ns(0, 0.35, 0.5, 0.55, 1, 1),
			rot = { 0, 360 },
			emission = 0.1,
		})
	end)
end

pieces.tempest_tear = function(ctx: Fx.Ctx)
	local hand = SgKit.follow(ctx.caster, "l")
	local first = hand()
	if not first then
		return
	end
	local now = 0
	SgKit.over(TEAR + 0.16, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	Fx.pop(ctx, first.Position, "rays", c.STORM_WHITE, 8, 0.08)
	-- the line taut and straight; torn, it falls out of the sky into his fist
	for i, s in { { c.STORM_DEEP, 1.3, 0.3, 0.5 }, { c.STORM_WHITE, 0.5, 0, 1 } } :: { { any } } do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", s[1], {
			core = true,
			width = s[2] * 0.6,
			width1 = s[2],
			seconds = TEAR + 0.13,
			hold = 1,
			alpha = s[3],
			emission = s[4],
			brightness = 1.25,
			follow = function(): (Vector3?, Vector3?)
				local f = hand()
				if not f then
					return nil, nil
				end
				local left = 1 - math.clamp((now - TEAR) / 0.12, 0, 0.99)
				local wave = V(math.sin(now * 70 + i) * 0.12, 0, 0)
				return f.Position, f.Position + (UP * HIGH + wave) * left
			end,
		})
	end
	SgKit.after(TEAR + 0.08, function()
		-- he stamps: the storm goes into the ground and out to the circle
		local g = Fx.feetOf(ctx)
		Fx.light(ctx, g + UP * 3, c.STORM_VIOLET, 22, 2.2, 0.3)
		Fx.ring(ctx, g + UP * 0.7, "smoke", MIST, 22, 30, {
			drag = 3,
			life = { 0.45, 0.8 },
			sizeSeq = ns(0, 1.2, 1, 4),
			alphaSeq = ns(0, 0.25, 0.5, 0.5, 1, 1),
			rot = { 0, 360 },
			emission = 0.1,
		})
		Fx.sparks(ctx, g + UP * 0.6, c.STORM_VIOLET, 24, 34, {
			dir = UP,
			spread = 75,
			size = { 2, 0.4 },
			life = { 0.3, 0.6 },
		})
	end)
end

pieces.tempest_eye = function(ctx: Fx.Ctx)
	local g, r = SgKit.ground(ctx.at or Vector3.zero), math.clamp(ctx.radius, 6, 20)
	local lasts = math.max(1, ctx.seconds) -- until the last bolt
	local caster = ctx.caster
	if caster then
		fields[caster] = { g = g, r = r, ends = lasts, n = 0 }
	end
	local angle = 0
	SgKit.over(lasts + 0.5, function(_u: number, t: number): boolean?
		angle = -SPIN * t
		return nil
	end)
	local function turning(up: number): SgKit.Follow
		return function(): CFrame?
			return CFrame.new(g + UP * up) * CFrame.Angles(0, angle, 0)
		end
	end
	-- the first ring of wind runs out to the edge, there the wall comes down
	Fx.ring(ctx, g + UP * 0.9, "smoke", MIST, 30, r * 3.6, {
		drag = 3,
		life = { 0.35, 0.55 },
		sizeSeq = ns(0, r * 0.1, 1, r * 0.34),
		alphaSeq = ns(0, 0.25, 0.5, 0.4, 1, 1),
		rot = { 0, 360 },
		emission = 0.1,
	})
	SgKit.after(TEAR, function()
		local live = lasts - TEAR
		-- the wall of the eye: a ring of cloud on the ground, its middle clear, turning as one
		local function ringOf(up: number, key: string, rate: number, size: number, color: Color3, alpha: number)
			Fx.stream(ctx, turning(up), key, color, rate, live, {
				area = V(r * 2, 0.3, r * 2),
				shape = "disc",
				surface = true,
				speed = { 0, 0.2 },
				life = { 0.7, 0.9 },
				sizeSeq = ns(0, size * 0.8, 1, size * 1.1),
				alphaSeq = ns(0, 1, 0.15, alpha, 0.6, alpha + 0.1, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { 40, 90 },
				locked = true,
				emission = 0.06,
			})
		end
		ringOf(1.8, "dust", 90, r * 0.62, MIST:Lerp(CLOUD, 0.55), 0)
		ringOf(WALL, "smoke", 120, r * 0.62, CLOUD, 0)
		-- the wind that holds it together: one band all round, in three pieces
		for k = 0, 2 do
			SgKit.beam(g, g + UP, "beamHoly", MIST, {
				width = WALL * 1.15,
				seconds = live,
				hold = 0.96,
				alpha = 0.3,
				emission = 0.25,
				brightness = 1.1,
				path = {
					fn = function(u: number): Vector3?
						local a = -angle + (k + u) * math.pi * 2 / 3
						return g + V(math.cos(a) * r, WALL * 0.5, math.sin(a) * r)
					end,
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			})
		end
		-- lightning shut up inside it
		Fx.stream(ctx, turning(WALL * 0.55), "glow", c.STORM_VIOLET, 22, live, {
			area = V(r * 1.96, WALL * 0.7, r * 1.96),
			shape = "disc",
			surface = true,
			speed = { 0, 0 },
			life = { 0.06, 0.12 },
			size = { r * 0.7, r * 0.9 },
			alpha = { 0.1, 0.8 },
			rot = { 0, 360 },
			emission = 0.75,
			zOffset = 2,
		})
		-- grass, dust and sparks swept round with it
		Fx.stream(ctx, turning(2.4), "spark", c.STORM_WHITE, 30, live, {
			area = V(r * 1.9, 0.3, r * 1.9),
			shape = "disc",
			surface = true,
			speed = { 1, 3 },
			accel = V(0, 9, 0),
			life = { 0.4, 0.7 },
			size = { 1.7, 0.6 },
			locked = true,
			parallel = true,
			squash = -0.4,
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 14.5), "smoke", CLOUD, 26, live - 0.3, {
			area = V(r * 1.6, 2, r * 1.6),
			shape = "disc",
			speed = { 0.2, 1 },
			life = { 0.8, 1.1 },
			sizeSeq = ns(0, r * 0.45, 1, r * 0.8),
			alphaSeq = ns(0, 1, 0.3, 0.25, 0.7, 0.35, 1, 1),
			rot = { 0, 360 },
			emission = 0.03,
		})
		-- arcs run round the wall
		if not ctx.simple then
			for i = 0, math.floor(live / 0.5) - 1 do
				SgKit.after(0.1 + i * 0.5, function()
					local from = rng:NextNumber(0, math.pi * 2)
					local up = rng:NextNumber(1.5, WALL)
					local function rim(u: number): Vector3
						local a = from + u * 1.1
						return g + V(math.cos(a) * r, up + math.sin(u * 9) * 1.2, math.sin(a) * r)
					end
					stroke({ rim(0), rim(0.5), rim(1) }, 0.7, 0.13, true)
				end)
			end
		end
	end)
	-- the last bolt: the whole wall flashes, darkness, and it falls in on itself
	SgKit.after(lasts + 0.14, function()
		Fx.spray(ctx, g + UP * WALL * 0.5, "dust", MIST, 60, {
			area = V(r * 2, WALL, r * 2),
			shape = "cylinder", -- (a disc's particles leave along its axis, not to its middle)
			surface = true,
			inward = true,
			speed = { r * 3, r * 3.6 },
			spread = 4,
			life = { 0.26, 0.32 },
			sizeSeq = ns(0, r * 0.6, 1, r * 0.4),
			alphaSeq = ns(0, 0, 0.8, 0, 1, 1),
			rot = { 0, 360 },
			emission = 0.15,
		})
		SgKit.after(0.3, function()
			Fx.pop(ctx, g + UP * 3, "rays", c.STORM_WHITE, 20, 0.12)
			Fx.light(ctx, g + UP * 4, c.STORM_VIOLET, r * 3, 3, 0.5)
			stroke(broken(g + UP * 24, g + UP * 0.3, if ctx.simple then 2 else 4, 2.6), 1.3, 0.2, ctx.simple)
			SgKit.disc(g, "cracks", r * 0.95, c.STORM_WHITE, {
				seconds = 1.5,
				from = 0.25,
				grow = 0.08,
				fadeIn = 0.02,
				alpha = 0,
				hold = 0.2,
				to = c.STORM_DEEP,
			})
			Fx.ring(ctx, g + UP * 1, "smoke", MIST, 34, r * 3.6, {
				drag = 3,
				life = { 0.5, 0.85 },
				sizeSeq = ns(0, r * 0.14, 1, r * 0.42),
				alphaSeq = ns(0, 0.1, 0.5, 0.4, 1, 1),
				rot = { 0, 360 },
				emission = 0.15,
			})
			Fx.spray(ctx, g + UP, "spark", c.STORM_VIOLET, 44, {
				dir = UP,
				spread = 75,
				speed = { 22, 60 },
				drag = 1.5,
				accel = V(0, -36, 0),
				life = { 0.4, 0.85 },
				size = { 2.6, 0.5 },
				parallel = true,
				squash = -0.7,
			})
		end)
	end)
end

pieces.tempest_floor = function(ctx: Fx.Ctx)
	local g, r = SgKit.ground(ctx.at or Vector3.zero), math.clamp(ctx.radius, 6, 20)
	local lasts = math.max(1, ctx.seconds)
	SgKit.after(TEAR, function()
		-- the shadow under the eye turns with its wall
		SgKit.disc(g, "swirl", r, c.STORM_DEEP, {
			seconds = lasts - TEAR + 0.2,
			spin = -SPIN,
			fadeIn = 0.25,
			alpha = 0.45,
			hold = 0.95,
		})
	end)
	SgKit.after(lasts + 0.9, function()
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.6), "smoke", MIST, 18, 0.9, {
			area = V(r * 1.9, 0.2, r * 1.9),
			shape = "disc",
			surface = true,
			speed = { 0.5, 2 },
			life = { 0.7, 1.1 },
			sizeSeq = ns(0, 1.6, 1, 4),
			alphaSeq = ns(0, 1, 0.2, 0.5, 1, 1),
			rot = { 0, 360 },
			accel = V(0, 2, 0),
			emission = 0.08,
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.5), "spark", c.STORM_VIOLET, 40, 0.8, {
			area = V(r * 1.3, 0.2, r * 1.3),
			dir = UP,
			spread = 40,
			speed = { 5, 14 },
			life = { 0.15, 0.3 },
			size = { 1.7, 0.4 },
			parallel = true,
			squash = -0.6,
		})
	end)
end

-- Two bolts leap from opposite sides of the wall and meet in one enemy; every fourth strikes far harder.
pieces.tempest_fork = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local field = if ctx.caster then fields[ctx.caster] else nil
	local g, r = SgKit.ground(at), 9
	local turn = rng:NextNumber(0, math.pi)
	local great = false
	if field and (field.g - g).Magnitude < field.r * 1.6 then
		g, r = field.g, field.r
		field.n += 1
		great = field.n % 4 == 1
		turn = field.n * 1.25
	end
	local width = if great then 0.9 else 0.5
	local seconds = if great then 0.17 else 0.12
	local sides: { number } = if ctx.simple then { 1 } else { 1, -1 }
	for _, side in sides do
		local from = g + V(math.cos(turn) * r * side, if great then WALL + 7 else WALL + 3, math.sin(turn) * r * side)
		stroke(broken(from, at, 3, 1.7), width, seconds, ctx.simple)
	end
end

pieces.tempest_struck = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at, "rays", c.STORM_WHITE, 8, 0.09)
	Fx.light(ctx, at + UP * 2, c.STORM_VIOLET, 22, 2.2, 0.22)
	Fx.sparks(ctx, at, c.STORM_VIOLET, 20, 34, { size = { 2.2, 0.4 }, life = { 0.25, 0.5 }, dir = UP, spread = 95 })
	Fx.spray(ctx, SgKit.ground(at) + UP * 0.6, "smoke", MIST, 7, {
		dir = UP,
		spread = 70,
		speed = { 5, 12 },
		drag = 3,
		life = { 0.4, 0.7 },
		sizeSeq = ns(0, 1.2, 1, 3.6),
		alphaSeq = ns(0, 0.35, 0.5, 0.55, 1, 1),
		rot = { 0, 360 },
		emission = 0.08,
	})
end

return { pieces = pieces }
