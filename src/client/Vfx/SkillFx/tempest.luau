--!strict
-- Tempest's pieces (Data/SkillFx/tempest). The motion: the left hand closes on a bolt overhead (0.24-0.31), he hangs on it, the
-- line snaps taut at the hit (0.55), at 0.71-0.78 he tears it down out of the sky and stamps.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)
local SkillBolt = require(script.Parent.Parent.SkillBolt)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local rng = SgKit.rng
local pieces: { [string]: Fx.Piece } = {}

local CATCH = 0.28 -- seconds into the cast the hand closes on the bolt
local TEAR = 0.2 -- seconds from the hit to the tear
local HIGH = 20 -- studs of the line over the hand
local BACK, FRONT = 7, 2.6 -- height of the eye's wall far from the camera and near it: the middle stays open to view
local BANKS = 3 -- clouds the wall is made of, with gaps between them: one sees it turn
local SPIN = 1.9 -- rad/s it turns, always the same way
local CLOUD = c.STORM_DEEP:Lerp(c.SMOKE, 0.7)
local MIST = Color3.fromHex("#7D74A8")

-- The storm a strike belongs to: the wall it leaps from.
local fields: { [Model]: { g: Vector3, r: number, n: number, turn: () -> number } } = setmetatable({}, { __mode = "k" }) :: any

-- A whole bolt a -> b: `parts` pieces of the common lightning (3 straight runs each) and `twigs` forks off its kinks,
-- running out to nothing. Beams: 2 a piece and 1 a fork.
local function forked(
	ctx: Fx.Ctx,
	a: Vector3,
	b: Vector3,
	parts: number,
	twigs: number,
	width: number,
	seconds: number,
	reach: number, -- studs of a fork
	tip: number? -- its width at b, a share
)
	local way = b - a
	if way.Magnitude < 1 then
		return
	end
	local side = SkillBolt.sideOf(a, b)
	local sign = if rng:NextNumber() < 0.5 then -1 else 1
	local throw = math.clamp(way.Magnitude * 0.09, 0.5, 2.2)
	local last = tip or 0.6
	local from = a
	for i = 1, parts do
		local to = if i == parts then b else a + way * (i / parts + rng:NextNumber(-0.06, 0.06)) + side * sign * throw
		local w = width * (1 - (1 - last) * (i - 1) / parts)
		SkillBolt.stroke(from, to, 1, throw * 0.6, w, seconds, ctx.simple, 1 - (1 - last) / parts, 0.7)
		if i <= twigs and not ctx.simple then
			local root = if i == parts then from:Lerp(to, 0.4) else to
			local dir = (way.Unit * 0.8 + side * sign).Unit
			local long = reach * rng:NextNumber(0.8, 1.15)
			SkillBolt.shard(
				root,
				root + dir * long,
				side,
				long * 0.14,
				w * 0.5,
				0.04,
				seconds,
				c.STORM_VIOLET,
				0.75,
				0,
				0.6
			)
		end
		from = to
		sign = -sign
	end
end

-- How high the wall stands at `out` (level, from the middle): low on the camera's side.
local function wallAt(g: Vector3, out: Vector3): number
	local camera = workspace.CurrentCamera
	local to = if camera then camera.CFrame.Position - g else Vector3.zAxis
	local near = V(to.X, 0, to.Z)
	local k = if near.Magnitude > 0.1 then (1 - near.Unit:Dot(out)) / 2 else 0.5
	return FRONT + (BACK - FRONT) * k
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
			SkillBolt.stroke(sky, p, 2, 1.4, 0.9, 0.06, true)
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
					SkillBolt.stroke(sky, q, 2, 1.7 - i / n, 0.9 + 0.7 * i / n, live / n, ctx.simple, 0.8, 0.8)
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
	Fx.pop(ctx, first.Position, "hitStar", c.STORM_WHITE, 6, 0.08)
	-- the line snaps taut, humming: a new shape every moment, hardly bent; torn, its top falls out of the sky into his fist
	local beats = 6
	local step = (TEAR + 0.1) / beats
	for i = 0, beats - 1 do
		SgKit.after(i * step, function()
			local f = hand()
			if not f then
				return
			end
			local left = 1 - math.clamp((i * step - TEAR) / 0.12, 0, 0.8)
			local top = f.Position + UP * HIGH * left
			-- (one piece of the bolt: three straight runs, nearly in line)
			SkillBolt.stroke(
				top,
				f.Position,
				1,
				if i == 0 then 0.6 else 1,
				if i == 0 then 2.4 else 1.7,
				step,
				ctx.simple,
				0.8,
				0.9
			)
		end)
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
	local angle = 0
	if caster then
		fields[caster] = {
			g = g,
			r = r,
			n = 0,
			turn = function(): number
				return -angle
			end,
		}
	end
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
		-- the wall of the eye: banks of cloud carried round it, tall behind, low in front
		local bulk = if ctx.simple then 1.4 else 1 -- (fewer, larger)
		for k = 1, BANKS do
			local base = k / BANKS * math.pi * 2
			local function bank(): CFrame?
				local a = base - angle
				local out = V(math.cos(a), 0, math.sin(a))
				local high = wallAt(g, out)
				local p = g + out * r * 0.98 + UP * high * 0.55
				return CFrame.lookAt(p, p + out)
			end
			Fx.stream(ctx, bank, "smoke", if k == 1 then CLOUD else CLOUD:Lerp(MIST, 0.12 * k), 80, live - 0.15, {
				area = V(r * 1.1, 2.6, 2),
				speed = { 0.2, 1 },
				life = { 0.55, 0.8 },
				sizeSeq = ns(0, r * 0.3 * bulk, 0.4, r * 0.55 * bulk, 1, r * 0.62 * bulk),
				alphaSeq = ns(0, 1, 0.15, 0, 0.65, 0.05, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { 40, 90 },
				locked = true,
				emission = 0.05,
			})
			-- the wind that carries it: a long pale streak along its crest, thin at both ends
			if not ctx.simple then
				SgKit.beam(g, g + UP, "trailSoft", c.STORM_VIOLET, {
					core = true,
					width = 0.1,
					width1 = 0.55,
					seconds = live,
					alphaSeq = ns(0, 1, 0.5, 0.55, 0.92, 0.1, 1, 1),
					emission = 0.5,
					brightness = 1.15,
					path = {
						fn = function(u: number): Vector3?
							local a = base - angle - 0.75 + 1.7 * u
							local out = V(math.cos(a), 0, math.sin(a))
							return g + out * r * 1.02 + UP * (wallAt(g, out) * (0.6 + 0.45 * u))
						end,
						u0 = 0,
						u1 = 1,
						grow = 0.2,
					},
				})
			end
		end
		-- the pale foot of the wall on the true edge
		Fx.stream(ctx, turning(1.1), "dust", MIST:Lerp(CLOUD, 0.3), 80, live, {
			area = V(r * 2, 0.3, r * 2),
			shape = "disc",
			surface = true,
			speed = { 0, 0.2 },
			life = { 0.6, 0.85 },
			sizeSeq = ns(0, r * 0.18, 1, r * 0.34),
			alphaSeq = ns(0, 1, 0.15, 0.15, 0.6, 0.3, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { 40, 90 },
			locked = true,
			emission = 0.12,
		})
		-- lightning shut up inside it
		Fx.stream(ctx, turning(FRONT), "glow", c.STORM_VIOLET, 20, live, {
			area = V(r * 1.96, 1.5, r * 1.96),
			shape = "disc",
			surface = true,
			speed = { 0, 0 },
			life = { 0.06, 0.12 },
			size = { r * 0.45, r * 0.65 },
			alpha = { 0.1, 0.8 },
			rot = { 0, 360 },
			emission = 0.75,
			zOffset = 2,
		})
		-- sparks swept round with it
		Fx.stream(ctx, turning(2.4), "spark", c.STORM_WHITE, 34, live, {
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
	end)
	-- the last bolt: a moment of dark in which the whole wall falls into the middle, then the trunk and the wave
	SgKit.after(lasts + 0.16, function()
		Fx.spray(ctx, g + UP * 2.4, "smoke", CLOUD:Lerp(MIST, 0.3), 60, {
			area = V(r * 2, 3.6, r * 2),
			shape = "cylinder", -- (a disc's particles leave along its axis, not to its middle)
			surface = true,
			inward = true,
			speed = { r * 5, r * 6.4 },
			spread = 4,
			life = { 0.14, 0.18 },
			sizeSeq = ns(0, r * 0.42, 1, r * 0.2),
			alphaSeq = ns(0, 0, 0.8, 0.05, 1, 1),
			rot = { 0, 360 },
			emission = 0.12,
		})
		Fx.spray(ctx, g + UP * 2.4, "spark", c.STORM_WHITE, 36, {
			area = V(r * 2, 4, r * 2),
			shape = "cylinder",
			surface = true,
			inward = true,
			speed = { r * 5, r * 6.4 },
			spread = 3,
			life = { 0.13, 0.17 },
			size = { 3, 1.6 },
			parallel = true,
			squash = -0.6,
		})
		SgKit.after(0.17, function()
			Fx.pop(ctx, g + UP * 1.5, "rays", c.STORM_WHITE, 13, 0.1)
			Fx.light(ctx, g + UP * 4, c.STORM_VIOLET, r * 3, 3, 0.5)
			forked(ctx, g + UP * 24, g + UP * 0.3, 2, 2, 3, 0.2, 6, 0.8)
			SgKit.disc(g, "cracks", r * 1.05, c.STORM_WHITE, {
				seconds = 1.6,
				from = 0.15,
				grow = 0.12,
				fadeIn = 0.02,
				alpha = 0,
				hold = 0.2,
				to = c.STORM_DEEP,
			})
			-- the wave: over the grass to the true edge, the lightning's own arms in it
			local function edge(speed: number, key: string, color: Color3, n: number, o: any)
				o.drag = 3
				Fx.ring(ctx, g + UP * 1, key, color, n, r * speed, o)
			end
			edge(4.3, "dust", MIST:Lerp(c.MIST, 0.35), 52, {
				life = { 0.55, 0.9 },
				sizeSeq = ns(0, r * 0.2, 0.5, r * 0.5, 1, r * 0.66),
				alphaSeq = ns(0, 0, 0.6, 0.08, 1, 1),
				rot = { 0, 360 },
				emission = 0.15,
			})
			edge(4.6, "hitStar", c.STORM_VIOLET, 26, {
				spread = 4,
				life = { 0.35, 0.5 },
				sizeSeq = ns(0, 1.6, 0.4, 3.2, 1, 0.4),
				alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
				rot = { 0, 360 },
				emission = 0.75,
			})
			SgKit.after(0.19, function()
				local n = if ctx.simple then 3 else 6
				local first = rng:NextNumber(0, math.pi)
				for k = 1, n do
					local a = first + (k + rng:NextNumber(-0.2, 0.2)) / n * math.pi * 2
					local out = V(math.cos(a), 0, math.sin(a))
					local side = out:Cross(UP) * (if k % 2 == 0 then 1 else -1)
					local low = g + UP * 0.4
					SkillBolt.shard(low + out * 1.5, low + out * r, side, 1.1, 1, 0.15, 0.24, c.STORM_VIOLET, 0.75, 0)
				end
			end)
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

-- One forked bolt leaps out of the wall into an enemy, from another side every time; every fourth is far heavier.
pieces.tempest_fork = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local field = if ctx.caster then fields[ctx.caster] else nil
	local g, r = SgKit.ground(at), 9
	local a = rng:NextNumber(0, math.pi * 2)
	local great = false
	if field and (field.g - g).Magnitude < field.r * 1.6 then
		g, r = field.g, field.r
		field.n += 1
		great = field.n % 4 == 1
		-- out of a bank of cloud, never the one nearest the camera: that bolt would run at the eye
		local low = math.huge
		local banks = {}
		for k = 1, BANKS do
			local b = k / BANKS * math.pi * 2 + field.turn()
			local high = wallAt(g, V(math.cos(b), 0, math.sin(b)))
			if high < low then
				low = high
				table.insert(banks, b)
			else
				table.insert(banks, 1, b)
			end
		end
		a = banks[field.n % (BANKS - 1) + 1] + rng:NextNumber(-0.25, 0.25)
	end
	local out = V(math.cos(a), 0, math.sin(a))
	local from = g + out * r + UP * wallAt(g, out) * 0.85
	local seconds = if great then 0.18 else 0.13
	forked(ctx, from, at, if ctx.simple then 2 else 3, 2, if great then 2.3 else 1.5, seconds, if great then 4 else 2.8)
	if great then
		-- the cloud it leaves lights up
		Fx.pop(ctx, from, "glow", c.STORM_VIOLET, 8, seconds * 0.8, { emission = 0.75 })
	end
end

pieces.tempest_struck = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at, "rays", c.STORM_WHITE, 6, 0.09)
	Fx.light(ctx, at + UP * 2, c.STORM_VIOLET, 22, 2.2, 0.22)
	Fx.sparks(ctx, at, c.STORM_VIOLET, 20, 34, { size = { 2.2, 0.4 }, life = { 0.25, 0.5 }, dir = UP, spread = 95 })
end

return { pieces = pieces }
