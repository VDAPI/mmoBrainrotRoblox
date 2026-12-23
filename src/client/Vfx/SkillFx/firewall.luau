--!strict
-- Thunderstorm's pieces (Data/SkillFx/firewall). The motion: the weapon's head goes round once above the mage, right - behind -
-- left (0.13-0.29), stands tall (0.36) and points at the cloud with the left hand at the hit (0.42); the first bolt's kick
-- goes through him (0.50). The server's bolts (lightningBurst) fall every `interval` seconds from the hit on.

local Clock = require(script.Parent.Parent.Clock)
local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)
local SkillBolt = require(script.Parent.Parent.SkillBolt)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local rng = SgKit.rng

local HIGH = 11.8 -- studs from the ground to the cloud: under the game's camera, so it is seen from above
local TILT = 0.2 -- radians the cloud leans toward the mage: its eye shows
local SPIN = -1.1 -- rad/s: clockwise from above, the way the weapon stirred
local WARN = 0.15 -- the cloud lights up from inside this long before a bolt
local THICK = 3.4 -- studs of the cloud, seen from the side
local CLOUD = c.STORM_DEEP:Lerp(c.SMOKE, 0.74)
local PALE = c.STORM_DEEP:Lerp(c.SMOKE, 0.35)

-- The storm of a caster: the strikes find the place on the rim that was already lit for them.
type Storm = { frame: CFrame, r: number, born: number, step: number, turn: number }
local storms: { [Model]: Storm } = setmetatable({}, { __mode = "k" }) :: any

local function reach(ctx: Fx.Ctx): number
	return math.clamp(ctx.radius, 5, 18)
end

-- The cloud's disc: over the circle, leaning toward the mage.
local function disc(ctx: Fx.Ctx, at: Vector3): CFrame
	local g = SgKit.ground(at)
	local look = Fx.look(ctx)
	return CFrame.lookAt(g + UP * HIGH, g + UP * HIGH + look) * CFrame.Angles(TILT, 0, 0)
end

-- Where on the rim bolt `k` (0 = the first) comes from: another side every time.
local function rim(storm: Storm, k: number): Vector3
	local a = storm.turn + k * 2.4
	return storm.frame:PointToWorldSpace(V(math.cos(a), 0, math.sin(a)) * storm.r * 0.72)
end

pieces.firewall_stir = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	local live = ctx.seconds
	SgKit.after(0.1, function()
		-- the cloud clings to the weapon's head and is drawn out behind it
		Fx.stream(ctx, tip, "smoke", CLOUD, 90, live - 0.16, {
			area = Vector3.one * 0.8,
			speed = { 0, 1 },
			life = { 0.3, 0.45 },
			sizeSeq = ns(0, 1.6, 0.5, 3, 1, 3.4),
			alphaSeq = ns(0, 0.15, 0.6, 0.35, 1, 1),
			rot = { 0, 360 },
			emission = 0.08,
		})
		Fx.stream(ctx, tip, "spark", c.STORM_VIOLET, 70, live - 0.1, {
			spread = 180,
			speed = { 4, 14 },
			life = { 0.08, 0.18 },
			size = { 2, 0.8 },
			parallel = true,
		})
	end)
	Fx.course(ctx, 0.3, function(path)
		SgKit.ribbon(path, 0.1, PALE, {
			beams = 2,
			band = 0.25,
			width = 2.2,
			life = 0.3,
			to = CLOUD,
			emission = 0.35,
			pre = 0.08,
			simple = ctx.simple,
		})
	end)
end

pieces.firewall_brew = function(ctx: Fx.Ctx)
	local aim = ctx.aim
	if not aim then
		return
	end
	local frame, r = disc(ctx, aim), reach(ctx)
	SgKit.after(0.13, function()
		if Fx.cut(ctx) then
			return
		end
		local live = ctx.seconds - 0.13
		local t0 = 0
		SgKit.over(live + 0.1, function(_u: number, t: number): boolean?
			t0 = t
			return nil
		end)
		SgKit.standDisc(frame.Position, "swirl", r * 0.95, PALE, {
			seconds = live + 0.12,
			normal = frame.UpVector,
			from = 0.15,
			grow = 0.9,
			roll = SPIN * 5,
			alpha = 0.25,
			hold = 0.8,
			live = function(): boolean
				return not Fx.cut(ctx)
			end,
		})
		Fx.stream(
			ctx,
			function(): CFrame?
				return if Fx.cut(ctx) then nil else frame * CFrame.Angles(0, SPIN * 4 * t0, 0)
			end,
			"smoke",
			CLOUD,
			150,
			live,
			{
				shape = "cylinder",
				area = V(r * 1.3, 1, r * 1.3),
				speed = { 0.1, 0.5 },
				life = { 0.5, 0.7 },
				sizeSeq = ns(0, r * 0.2, 0.5, r * 0.6, 1, r * 0.75),
				alphaSeq = ns(0, 1, 0.3, 0.15, 0.7, 0.25, 1, 1),
				rot = { 0, 360 },
				locked = true,
				emission = 0.06,
			}
		)
	end)
end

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

pieces.firewall_point = function(ctx: Fx.Ctx)
	local at = ctx.at
	local tip = Fx.point(ctx, "tip")()
	if not at or not tip then
		return
	end
	local frame = disc(ctx, at)
	SkillBolt.stroke(tip, frame.Position - UP * 0.4, 1, 1, 0.9, 0.04, ctx.simple, 0.6)
	Fx.pop(ctx, tip, "hitStar", c.STORM_WHITE, 3, 0.09)
	Fx.light(ctx, tip, ctx.color, 14, 1.8, 0.16)
end

pieces.firewall_cauldron = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local frame, r = disc(ctx, at), reach(ctx)
	local step = tonumber(ctx.skill.interval) or 0.5
	local count = math.max(1, ctx.waves)
	local seconds = math.max(0.6, (count - 1) * step + 0.35)
	local storm: Storm = { frame = frame, r = r, born = Clock.now(), step = step, turn = rng:NextNumber(0, 6.28) }
	if ctx.caster then
		storms[ctx.caster] = storm
	end
	local t0 = 0
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		t0 = t
		return nil
	end)
	local function spin(): CFrame?
		return frame * CFrame.Angles(0, SPIN * t0, 0)
	end
	-- the shield of cloud: a dark body with a hole in the middle, a paler crest over it
	local bulk = if ctx.simple then 1.3 else 1
	local function lump(half: number): () -> CFrame?
		-- two clumps on opposite sides, carried round
		return function(): CFrame?
			local f = spin()
			return if f then f * CFrame.new(half * r * 0.6, 0, 0) else nil
		end
	end
	for _, side in { 1, -1 } do
		Fx.stream(ctx, lump(side), "smoke", CLOUD, 78, seconds - 0.3, {
			shape = "sphere",
			area = V(r * 0.75, THICK, r * 1.5),
			speed = { 0.1, 0.6 },
			life = { 0.7, 1 },
			sizeSeq = ns(0, r * 0.4 * bulk, 0.5, r * 0.66 * bulk, 1, r * 0.72 * bulk),
			alphaSeq = ns(0, 1, 0.2, 0, 0.75, 0.08, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -20, 20 },
			locked = true,
			emission = 0.05,
		})
	end
	Fx.stream(ctx, spin, "smoke", PALE, 55, seconds - 0.3, {
		shape = "cylinder",
		surface = true,
		spread = 4,
		area = V(r * 1.75, 0.5, r * 1.75),
		speed = { 0.1, 0.6 },
		life = { 0.7, 1 },
		sizeSeq = ns(0, r * 0.2 * bulk, 0.5, r * 0.42 * bulk, 1, r * 0.5 * bulk),
		alphaSeq = ns(0, 1, 0.25, 0.2, 0.7, 0.35, 1, 1),
		rot = { 0, 360 },
		locked = true,
		emission = 0.2,
		zOffset = 1,
	})
	-- the stirred lines on it, two layers of them: they turn faster near the eye
	SgKit.standDisc(frame.Position + frame.UpVector * 1.3, "swirl", r * 1.08, c.STORM_VIOLET, {
		seconds = seconds,
		normal = frame.UpVector,
		roll = SPIN,
		from = 0.85,
		grow = 0.06,
		alpha = 0.35,
		hold = 0.9,
	})
	if not ctx.simple then
		SgKit.standDisc(frame.Position + frame.UpVector * 1.5, "swirl", r * 0.55, c.STORM_WHITE, {
			seconds = seconds,
			normal = frame.UpVector,
			roll = SPIN * 2.6,
			alpha = 0.45,
			hold = 0.9,
		})
	end
	-- it lights up from inside on the side the next bolt will come from
	for k = 0, count - 1 do
		SgKit.after(math.max(0, k * step - WARN), function()
			local p = rim(storm, k)
			Fx.pop(ctx, p + UP * 0.3, "glow", c.STORM_VIOLET, r, if k == 0 then 0.14 else WARN + 0.12, {
				sizeSeq = ns(0, r * 0.4, 0.55, r * 0.9, 1, r * 1.05),
				alphaSeq = ns(0, 0.7, 0.45, 0, 0.7, 0.1, 1, 1),
				emission = 0.75,
				zOffset = 3,
			})
		end)
	end
end

pieces.firewall_rain = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g, r = SgKit.ground(at), reach(ctx)
	local seconds = math.max(0.6, (math.max(1, ctx.waves) - 1) * (tonumber(ctx.skill.interval) or 0.5) + 0.2)
	Fx.stream(ctx, SgKit.fixedFrame(g + UP * (HIGH - 1)), "spark", c.MIST, 85, seconds, {
		area = V(r * 1.5, 0.5, r * 1.5), -- (a cylinder would pour it outwards)
		normal = Enum.NormalId.Bottom,
		spread = 2,
		speed = { 42, 50 },
		life = { 0.2, 0.22 },
		size = { 2.4, 2.4 },
		alpha = { 0.4, 0.25 },
		parallel = true,
		squash = -0.6,
		emission = 0.4,
	})
	Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.35), "glow", c.STORM_VIOLET:Lerp(c.MIST, 0.5), 45, seconds, {
		area = V(r * 1.5, 0.1, r * 1.5),
		spread = 10,
		speed = { 2, 5 },
		accel = V(0, -20, 0),
		life = { 0.15, 0.25 },
		size = { 0.5, 1 },
		alpha = { 0.4, 1 },
		emission = 0.4,
	})
end

-- The bolt that is falling now and whether it is the first.
local function falling(ctx: Fx.Ctx, at: Vector3): (Vector3, boolean)
	local storm = if ctx.caster then storms[ctx.caster] else nil
	if storm then
		local k = math.max(0, math.floor((Clock.now() - storm.born) / storm.step + 0.5))
		return rim(storm, k), k == 0
	end
	local a = rng:NextNumber(0, 6.28)
	return SgKit.ground(at) + V(math.cos(a) * 6, HIGH, math.sin(a) * 6), false
end

pieces.firewall_glare = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at, "rays", c.STORM_WHITE, 5, 0.1)
	Fx.light(ctx, at + UP * 2, ctx.color, 20, 2.4, 0.2)
end

pieces.firewall_bolt = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local from, first = falling(ctx, at)
	from += UP * 1.2 -- out of the cloud, not from under it
	local g = SgKit.ground(at)
	local width = if first then 1.5 else 1.3
	-- in full at once, dark for a moment, then once more from the same place another way, weaker
	forked(ctx, from, g + UP * 0.2, if ctx.simple then 2 else 3, 2, width, 0.09, 2.8, 0.7)
	SgKit.after(0.13, function()
		forked(ctx, from, g + UP * 0.2, 2, 1, width * 0.7, 0.1, 2.2, 0.6)
	end)
end

pieces.firewall_wet = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	-- a crown of water thrown up where it goes in, and steam along the ground
	Fx.spray(ctx, g + UP * 0.3, "spark", c.MIST, 26, {
		dir = UP,
		spread = 38,
		speed = { 14, 30 },
		drag = 1,
		accel = V(0, -70, 0),
		life = { 0.35, 0.6 },
		size = { 2, 0.7 },
		parallel = true,
		squash = -0.3,
		emission = 0.5,
	})
	Fx.ring(ctx, g + UP * 0.5, "smoke", c.MIST, 12, 16, {
		drag = 4,
		spread = 10,
		life = { 0.4, 0.7 },
		sizeSeq = ns(0, 0.9, 0.4, 2.2, 1, 3),
		alphaSeq = ns(0, 0.25, 0.4, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0.15,
	})
	-- the forked burn it leaves
	SgKit.disc(g, "cracks", 3.2, c.STORM_WHITE, {
		seconds = 0.6,
		from = 0.4,
		grow = 0.1,
		fadeIn = 0.02,
		alpha = 0,
		hold = 0.35,
		to = c.STORM_DEEP,
	})
end

return { pieces = pieces }
