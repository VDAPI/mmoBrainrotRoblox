--!strict
-- Ball Lightning's pieces (Data/SkillFx/ballLightning). The motion: the left hand winds the ball up over the belly (0.14), the
-- whole body coils behind it (0.23) and shoves it off like a boulder (release 0.38, the lowest and longest shove).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local rng = SgKit.rng

local R = 1.75 -- the ball
local HIP = 3 -- its middle over the ground: it walks on its legs

-- A broken line a -> b of straight pieces, thrown to one side and the other by `jag`; `wide` at a, `thin` at b.
local function zigzag(
	a: Vector3,
	b: Vector3,
	n: number,
	jag: number,
	wide: number,
	thin: number,
	seconds: number,
	color: Color3
)
	local dir = b - a
	if dir.Magnitude < 0.3 then
		return
	end
	local side = dir:Cross(if math.abs(dir.Unit.Y) > 0.9 then Vector3.xAxis else UP).Unit
	local up = side:Cross(dir.Unit)
	local sign = if rng:NextNumber() < 0.5 then -1 else 1
	local from = a
	for i = 1, n do
		local to = b
		if i < n then
			to = a
				+ dir * (i / n + rng:NextNumber(-0.08, 0.08))
				+ (side * sign + up * rng:NextNumber(-0.7, 0.7)) * jag * rng:NextNumber(0.7, 1.2)
			sign = -sign
		end
		SgKit.beam(from, to, "trailSoft", color, {
			core = true,
			width = wide + (thin - wide) * (i - 1) / n,
			width1 = wide + (thin - wide) * i / n,
			seconds = seconds,
			hold = 0.6,
			brightness = 1.2,
			emission = 0.7,
		})
		from = to
	end
end

-- The rolling ball. The server only says where each wave strikes; the ball rolls through those points without a stop: made by
-- the first wave, put right by the later ones, gone when they stop coming.
type Roll = {
	at: Vector3, -- on the ground
	dir: Vector3,
	dist: number,
	base: Vector3,
	since: number,
	t: number,
	off: Vector3,
	first: Vector3,
	gone: boolean,
	step: number, -- the wave whose legs stand
}
local rolls: { [any]: Roll } = setmetatable({}, { __mode = "k" }) :: any

local function flat(v: Vector3): Vector3
	return V(v.X, 0, v.Z)
end

local function times(ctx: Fx.Ctx): (number, number)
	local n = tonumber(ctx.skill.hits) or 8
	return n, tonumber(ctx.skill.interval) or 0.5
end

local function rollOf(ctx: Fx.Ctx): Roll?
	local at = ctx.at
	if not at then
		return nil
	end
	local key: any = ctx.caster or rolls
	local old = rolls[key]
	local g = SgKit.ground(at)
	if ctx.wave > 1 then
		if old and not old.gone then
			local way = flat(g - old.first)
			if way.Magnitude > 1 then
				old.dir = way.Unit
			end
			old.off = flat(old.at - g)
			old.base = g
			old.since = old.t
		end
		return old
	end
	if old then
		old.gone = true
	end
	local waves, interval = times(ctx)
	local speed = (tonumber(ctx.skill.travel) or 16) / waves / interval
	local root = SgKit.root(ctx.caster)
	local out = if root then flat(g - root.Position) else Vector3.zero
	local roll: Roll = {
		at = g,
		dir = if out.Magnitude > 0.5 then out.Unit else Fx.look(ctx),
		dist = 0,
		base = g,
		since = 0,
		t = 0,
		off = Vector3.zero,
		first = g,
		gone = false,
		step = 1,
	}
	rolls[key] = roll
	SgKit.over((waves - 1) * interval + 0.05, function(_u: number, t: number): boolean?
		local dt = t - roll.t
		roll.t = t
		local since = t - roll.since
		if roll.gone or since > interval * 1.8 then
			return false
		end
		roll.dist += speed * dt
		local p = roll.base + roll.dir * speed * since + roll.off * math.max(0, 1 - since / 0.25)
		local q = SgKit.ground(p + UP * 3)
		roll.at = V(p.X, roll.at.Y + (q.Y - roll.at.Y) * math.min(1, dt * 14), p.Z)
		return nil
	end, function()
		roll.gone = true
	end)
	return roll
end

-- A leg of lightning: from the ball (moving on) over a raised knee to a foot that stays where it was set down.
local function leg(hip: () -> Vector3?, foot: Vector3, out: Vector3, seconds: number, color: Color3)
	local lift = rng:NextNumber(1.6, 2.6)
	local jolt = rng:NextUnitVector() * 0.4
	local function knee(h: Vector3): Vector3
		return h:Lerp(foot, 0.5) + UP * lift + out * 0.5 + jolt
	end
	local function part(width: number, width1: number, ends: (h: Vector3) -> (Vector3, Vector3))
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, {
			core = true,
			width = width,
			width1 = width1,
			seconds = seconds,
			hold = 0.9,
			brightness = 1.3,
			emission = 0.75,
			follow = function(): (Vector3?, Vector3?)
				local h = hip()
				if not h then
					return nil, nil
				end
				return ends(h)
			end,
		})
	end
	part(0.45, 0.6, function(h)
		return h, knee(h)
	end)
	part(0.6, 0.12, function(h)
		return knee(h), foot
	end)
end

pieces.ballLightning_wind = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	local look = Fx.look(ctx)
	local function ahead(): CFrame?
		local h = hand()
		return if h then h + look * 0.7 else nil
	end
	for i, step in { { 0.12, 1.8 }, { 0.24, 3.2 } } do
		SgKit.after(step[1], function()
			local seconds = if i == 1 then 0.12 else ctx.seconds - step[1]
			Fx.stream(ctx, ahead, "smoke", c.SMOKE:Lerp(c.ARC_DEEP, 0.35), 60, seconds, {
				speed = { 0, 0.2 },
				life = { 0.12, 0.2 },
				size = { step[2], step[2] * 0.9 },
				alpha = { 0.1, 0.8 },
				rot = { 0, 360 },
				locked = true,
				emission = 0,
			})
			Fx.stream(ctx, ahead, "spark", c.STORM_VIOLET, 90, seconds, {
				shape = "sphere",
				surface = true,
				area = Vector3.one * step[2] * 0.8,
				speed = { 1, 6 },
				life = { 0.06, 0.14 },
				size = { 1.8, 0.4 },
				parallel = true,
			})
		end)
	end
	-- two wires of current down into the ground: it is heavy
	for i, at in { 0.24, 0.31 } do
		SgKit.after(at, function()
			local f = ahead()
			if f then
				local side = look:Cross(UP) * (if i == 1 then 1.2 else -1.2)
				zigzag(f.Position, SgKit.ground(f.Position + side + look), 2, 0.5, 0.35, 0.1, 0.06, c.STORM_VIOLET)
			end
		end)
	end
end

pieces.ballLightning_shove = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local hand = SgKit.point(ctx.caster, "l") or at
	local look = Fx.look(ctx)
	Fx.pop(ctx, hand + look * 0.6, "hitStar", c.STORM_WHITE, 5, 0.07)
	Fx.sparks(
		ctx,
		hand + look * 0.6,
		c.STORM_VIOLET,
		18,
		30,
		{ dir = look + UP * 0.2, spread = 40, size = { 1.6, 0.3 } }
	)
	Fx.light(ctx, SgKit.ground(at) + UP * 3, c.STORM_DEEP, 16, 2, 0.35)
end

pieces.ballLightning_ball = function(ctx: Fx.Ctx)
	local roll = rollOf(ctx)
	if not roll then
		return
	end
	local waves, interval = times(ctx)
	local all = (waves - 1) * interval
	local function middle(): Vector3?
		-- it bobs with its steps
		return if roll.gone then nil else roll.at + UP * (HIP + 0.25 * math.abs(math.sin(roll.t / interval * math.pi)))
	end
	local function centre(): CFrame?
		local p = middle()
		return if p then CFrame.new(p) else nil
	end
	Fx.stream(ctx, centre, "glow", c.STORM_DEEP, 18, all, {
		speed = { 0, 0 },
		life = { 0.16, 0.22 },
		size = { R * 3.4, R * 3.8 },
		alpha = { 0.35, 0.85 },
		locked = true,
		emission = 0.5,
		zOffset = -1,
	})
	-- dark inside
	Fx.stream(ctx, centre, "smoke", c.SMOKE:Lerp(c.ARC_DEEP, 0.4), 46, all, {
		speed = { 0, 0.2 },
		area = Vector3.one * 0.3,
		life = { 0.2, 0.3 },
		size = { R * 1.75, R * 1.65 },
		alphaSeq = ns(0, 0.2, 0.3, 0, 0.6, 0.1, 1, 1),
		rot = { 0, 360 },
		locked = true,
		emission = 0,
		zOffset = 2,
	})
	-- the bright cracked shell round it, breaking out from behind the dark: the cracks never turn, they jump
	SgKit.standDisc(middle, "ring", R, c.STORM_WHITE, { seconds = all, alpha = 0, edge = true, hold = 0.98 })
	Fx.stream(ctx, centre, "cracks", c.STORM_WHITE, if ctx.simple then 60 else 26, all, {
		speed = { 0, 0 },
		life = { 0.08, 0.1 },
		size = { R * 3.3, R * 3.5 },
		alpha = { 0, 0.2 },
		rot = { 0, 360 },
		locked = true,
		emission = 0.9,
		brightness = 1.2,
		zOffset = 0.5,
	})
	Fx.stream(ctx, centre, "spark", c.STORM_WHITE:Lerp(c.STORM_VIOLET, 0.5), 60, all, {
		shape = "sphere",
		surface = true,
		area = Vector3.one * R * 2,
		speed = { 2, 8 },
		life = { 0.08, 0.18 },
		size = { 2, 0.5 },
		parallel = true,
		squash = -0.4,
	})
end

pieces.ballLightning_step = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local roll = if ctx.wave > 1 then rollOf(ctx) else rolls[ctx.caster or rolls :: any]
	if not roll or roll.gone then
		return
	end
	local waves, interval = times(ctx)
	local r = math.clamp(ctx.radius, 2, 8)
	local g = SgKit.ground(at)
	-- they stand until the next three are set down: the ball is never without legs
	local step = ctx.wave
	roll.step = step
	local seconds = if step >= waves then 0.12 else interval * 1.5
	local function hip(): Vector3?
		return if roll.gone or roll.step ~= step then nil else roll.at + UP * HIP
	end
	-- three legs set down on the true edge, ahead and to the sides; the sides change with every step
	local mirror = if ctx.wave % 2 == 0 then -1 else 1
	local frame = CFrame.lookAt(g, g + roll.dir)
	for i, deg in { 28, -72, 128 } do
		if ctx.simple and i > 2 then
			break
		end
		local out = frame:VectorToWorldSpace(Fx.polar(deg * mirror + rng:NextNumber(-10, 10), 1))
		local foot = SgKit.ground(g + out * r + UP * 3) + UP * 0.15
		-- (a frame later: the old legs are gone by then)
		SgKit.after(if step > 1 then 0.02 else 0, function()
			leg(hip, foot, out, seconds, if i == 1 then c.STORM_WHITE else c.STORM_VIOLET)
		end)
		-- the footprint glows on
		Fx.spray(ctx, foot + UP * 0.2, "glow", c.STORM_VIOLET, 1, {
			speed = { 0, 0 },
			life = { 0.75, 0.75 },
			size = { 2.2, 1.2 },
			alpha = { 0.15, 1 },
			exact = true,
			emission = 0.6,
		})
	end
	Fx.ring(ctx, g + UP * 0.4, "spark", c.STORM_VIOLET, 22, r / 0.2, {
		speed = { r / 0.28, r / 0.2 },
		drag = 1,
		spread = 8,
		life = { 0.18, 0.28 },
		size = { 2, 0.5 },
		parallel = true,
		squash = -0.5,
	})
	if ctx.wave > 1 then
		Fx.light(ctx, g + UP * 3, c.STORM_DEEP, r * 3, 1.4, 0.2)
	end
end

pieces.ballLightning_wake = function(ctx: Fx.Ctx)
	local roll = rolls[ctx.caster or rolls :: any]
	if not roll then
		return
	end
	local waves, interval = times(ctx)
	-- singed ground smoking behind it
	Fx.stream(
		ctx,
		function(): CFrame?
			return if roll.gone then nil else CFrame.new(roll.at + UP * 0.5)
		end,
		"smoke",
		c.STORM_DEEP:Lerp(c.SMOKE, 0.6),
		14,
		(waves - 1) * interval,
		{
			area = V(2.5, 0.2, 2.5),
			speed = { 1, 2.5 },
			life = { 0.7, 1.1 },
			size = { 1.2, 3 },
			alpha = { 0.5, 1 },
			rot = { 0, 360 },
			emission = 0,
		}
	)
end

pieces.ballLightning_burst = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local old = rolls[ctx.caster or rolls :: any]
	local g = if old then old.at else SgKit.ground(at)
	if old then
		old.gone = true
	end
	local r = math.clamp(ctx.radius, 2, 8)
	local p = g + UP * HIP
	-- it shrinks in on itself: the shell, the dark, and everything round it
	SgKit.standDisc(p, "ring", 0.5, c.STORM_WHITE, { seconds = 0.1, from = R / 0.5, grow = 1, alpha = 0, hold = 1 })
	Fx.pop(ctx, p, "smoke", c.SMOKE:Lerp(c.ARC_DEEP, 0.4), R * 2, 0.1, {
		sizeSeq = ns(0, R * 2, 1, 0.5),
		alphaSeq = ns(0, 0, 1, 0),
		emission = 0,
	})
	Fx.spray(ctx, p, "spark", c.STORM_WHITE, 26, {
		shape = "sphere",
		surface = true,
		inward = true,
		area = Vector3.one * R * 3.4,
		speed = { 26, 32 },
		life = { 0.09, 0.1 },
		size = { 2, 0.8 },
		parallel = true,
		squash = -0.4,
	})
	SgKit.after(0.1, function()
		-- six legs at once, flung over and down on the true edge
		local turn = rng:NextNumber(0, math.pi)
		local n = if ctx.simple then 4 else 6
		for i = 1, n do
			local a = turn + i / n * math.pi * 2
			local out = V(math.cos(a), 0, math.sin(a))
			local foot = SgKit.ground(g + out * r + UP * 3) + UP * 0.1
			local over = SgKit.curve({ p, p + out * r * 0.45 + UP * 1.8, p + out * r * 0.85 + UP * 0.6, foot })
			SgKit.beam(p, foot, "beamLightning", if i % 2 == 0 then c.STORM_WHITE else c.STORM_VIOLET, {
				width = 3.2,
				width1 = 2,
				seconds = 0.3,
				hold = 0.7,
				brightness = 1.4,
				emission = 0.85,
				path = { fn = over, u0 = 0, u1 = 1, grow = 0.03 },
			})
		end
		SgKit.disc(
			g,
			"cracks",
			math.max(4, r),
			c.STORM_VIOLET,
			{ seconds = 1.1, from = 0.5, grow = 0.05, fadeIn = 0.02, alpha = 0 }
		)
		Fx.pop(ctx, p, "hitStar", c.STORM_WHITE, 8, 0.08)
		Fx.sparks(ctx, p, c.STORM_VIOLET, 36, 44, { size = { 2.2, 0.4 }, life = { 0.35, 0.7 } })
		Fx.smoke(
			ctx,
			CFrame.new(p),
			c.STORM_DEEP:Lerp(c.SMOKE, 0.6),
			12,
			2.6,
			{ speed = { 4, 10 }, drag = 4, life = { 0.5, 1 } }
		)
		Fx.ring(ctx, g + UP * 0.6, "smoke", c.DUST_DARK, 14, r * 3.4, {
			life = { 0.4, 0.8 },
			sizeSeq = ns(0, 1, 1, 3),
			alphaSeq = ns(0, 0.4, 0.5, 0.65, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.light(ctx, p, c.STORM_VIOLET, 22, 2.4, 0.3)
	end)
end

return { pieces = pieces }
