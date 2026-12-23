--!strict
-- Thunderstorm's pieces (Data/SkillFx/firewall). The motion: the weapon's head goes round once above the mage, right - behind -
-- left (0.13-0.29), stands tall (0.36) and points at the cloud with the left hand at the hit (0.42); the first bolt's kick
-- goes through him (0.50). The server's bolts (lightningBurst) fall every `interval` seconds from the hit on.

local Clock = require(script.Parent.Parent.Clock)
local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local rng = SgKit.rng

local HIGH = 11.8 -- studs from the ground to the cloud: under the game's camera, so it is seen from above
local TILT = 0.2 -- radians the cloud leans toward the mage: its eye shows
local SPIN = -1.1 -- rad/s: clockwise from above, the way the weapon stirred
local WARN = 0.15 -- the rim lights up this long before a bolt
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

-- A hard, broken bolt from a to b in `n` straight pieces: a violet body and, with `heart`, a pale line along the same kinks.
local function strike(
	ctx: Fx.Ctx,
	a: Vector3,
	b: Vector3,
	n: number,
	width: number,
	seconds: number,
	heart: boolean,
	turn: number?
)
	local dir = b - a
	if dir.Magnitude < 0.5 then
		return
	end
	-- the kinks lie across the camera's view, or half of the bolts look straight
	local side = SgKit.viewRight(Vector3.xAxis)
	side -= dir.Unit * side:Dot(dir.Unit)
	side = if side.Magnitude > 0.3 then side.Unit else dir:Cross(Vector3.zAxis).Unit
	local up = side:Cross(dir.Unit)
	local sign = turn or (if rng:NextNumber() < 0.5 then -1 else 1)
	local from = a
	for i = 1, n do
		local to = b
		if i < n then
			to = a
				+ dir * (i / n + rng:NextNumber(-0.07, 0.07))
				+ (side * sign + up * rng:NextNumber(-0.6, 0.6)) * rng:NextNumber(1, 1.7)
			sign = -sign
		end
		local function line(w0: number, w1: number, color: Color3, emission: number, lift: number)
			SgKit.beam(from, to, "trailSoft", color, {
				core = true,
				width = w0,
				width1 = w1,
				seconds = seconds,
				hold = 0.6,
				alpha = lift,
				brightness = 1.3,
				emission = emission,
			})
		end
		local w0, w1 = width * (1 - 0.4 * (i - 1) / n), width * (1 - 0.4 * i / n)
		line(w0, w1, c.STORM_DEEP:Lerp(if ctx.simple then c.STORM_WHITE else ctx.color, 0.4), 0.65, 0.12)
		if heart and not ctx.simple then
			line(w0 * 0.36, w1 * 0.36, c.STORM_WHITE, 0.9, 0)
		end
		from = to
	end
end

pieces.firewall_point = function(ctx: Fx.Ctx)
	local at = ctx.at
	local tip = Fx.point(ctx, "tip")()
	if not at or not tip then
		return
	end
	local frame = disc(ctx, at)
	strike(ctx, tip, frame.Position - UP * 0.4, 2, 0.8, 0.12, false)
	Fx.pop(ctx, tip, "hitStar", c.STORM_WHITE, 4, 0.1)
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
		Fx.stream(ctx, lump(side), "smoke", CLOUD, 62, seconds - 0.3, {
			shape = "sphere",
			area = V(r * 0.7, 1.6, r * 1.5),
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
	-- the rim glows on the side the next bolt will come from
	for k = 0, count - 1 do
		SgKit.after(math.max(0, k * step - WARN), function()
			local p = rim(storm, k)
			Fx.pop(ctx, p + UP * 0.8, "glow", c.STORM_VIOLET, r * 0.75, if k == 0 then 0.12 else WARN + 0.08, {
				sizeSeq = ns(0, r * 0.2, 0.7, r * 0.75, 1, r * 0.9),
				alphaSeq = ns(0, 0.8, 0.65, 0.1, 1, 1),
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
	Fx.pop(ctx, at, "hitStar", c.STORM_WHITE, 7, 0.1)
	Fx.light(ctx, at + UP * 2, ctx.color, 20, 2.4, 0.2)
end

pieces.firewall_bolt = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local from, first = falling(ctx, at)
	local g = SgKit.ground(at)
	local width = if first then 2 else 1.6
	-- once thin, dark for a moment, then in full, from the same place another way
	strike(ctx, from, at, 3, width * 0.35, 0.04, false, 1)
	SgKit.after(0.07, function()
		strike(ctx, from, g, 3, width, 0.18, true, -1)
	end)
end

pieces.firewall_wet = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(0.07, function()
		Fx.spray(ctx, g + UP * 0.4, "spark", c.STORM_VIOLET, 20, {
			spread = 70,
			speed = { 14, 32 },
			drag = 1.5,
			accel = V(0, -52, 0),
			life = { 0.3, 0.6 },
			size = { 2, 0.5 },
			parallel = true,
			squash = -0.4,
		})
		Fx.ring(ctx, g + UP * 0.5, "smoke", c.MIST, 11, 15, {
			drag = 4,
			spread = 10,
			life = { 0.4, 0.7 },
			sizeSeq = ns(0, 0.9, 0.4, 2, 1, 2.8),
			alphaSeq = ns(0, 0.35, 0.4, 0.55, 1, 1),
			rot = { 0, 360 },
			emission = 0.15,
		})
	end)
end

return { pieces = pieces }
