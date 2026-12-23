--!strict
-- Arcane Torrent's pieces (Data/SkillFx/arcaneTorrent). The motion: the weapon is drawn to the left hip (0.1-0.19), at the hit
-- (0.25) both hands drive it level over the bent knee; the stream shoves the mage back (0.36), he catches it and leans in.
-- The impact pieces play on every tick (ctx.wave) and live for one; only the stream itself is made once and kept alive by
-- the ticks (there is no other sign that the beam was cut short).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local BODY = c.ARC_DEEP:Lerp(c.ARC_VIOLET, 0.3)
local SEQ = Fx.cs(c.ARC_PALE, c.ARC_VIOLET, c.ARC_DEEP, 0.35)
local DRAIN = 0.14 -- the end: the stream's tail runs into the target
local LAST = 0.3 -- seconds it flows on after the last tick, the drain in them
local SPURTS = { 1, 0.6, 0.85, 0.5, 0.95, 0.4, 0.75 } -- lengths of the splash's spurts, shares of its reach
local LATE = 0.14 -- how late a tick may come before the stream counts as cut short

type Hose = {
	interval: number,
	width: number,
	last: boolean,
	ends: () -> (Vector3?, Vector3?), -- weapon, target
	axis: () -> Vector3,
}

local function hoseOf(ctx: Fx.Ctx): Hose?
	local target, launch = ctx.target, ctx.launch
	if not target or not launch then
		return nil
	end
	local interval = tonumber(ctx.skill.interval) or 0.5
	local ticks = math.max(1, math.floor((tonumber(ctx.skill.duration) or 4) / interval + 1e-6))
	local function ends(): (Vector3?, Vector3?)
		if not target.Parent or not ctx.caster or not ctx.caster.Parent then
			return nil, nil
		end
		return launch(), SgKit.centre(target)
	end
	local axis = Fx.look(ctx)
	return {
		interval = interval,
		width = math.min(4.2, 2 + 0.26 * (math.max(1, ctx.wave) - 1)),
		last = ctx.wave >= ticks,
		ends = ends,
		axis = function(): Vector3
			local a, b = ends()
			if a and b and (b - a).Magnitude > 0.1 then
				axis = (b - a).Unit
			end
			return axis
		end,
	}
end

pieces.arcaneTorrent_intake = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	local seconds = math.max(0.06, ctx.seconds - 0.06)
	Fx.gather(ctx, tip, "glow", c.ARC_VIOLET, 6, 110, seconds, {
		colorSeq = Fx.cs(c.ARC_DEEP, c.ARC_VIOLET, c.ARC_PALE),
		life = { 0.1, 0.16 },
		size = { 1.6, 0.6 },
	})
	Fx.gather(ctx, tip, "spark", c.ARC_PALE, 7, 90, seconds, {
		life = { 0.1, 0.15 },
		size = { 1.6, 0.6 },
		parallel = true,
		squash = -0.4,
	})
	Fx.stream(ctx, tip, "glow", c.ARC_PALE, 50, seconds, {
		speed = { 0, 0 },
		life = { 0.06, 0.09 },
		size = { 2.2, 1.2 },
		alpha = { 0.3, 0.9 },
		to = c.ARC_VIOLET,
		locked = true,
	})
	-- the ground is swept bare towards the hip
	SgKit.disc(Fx.feetOf(ctx), "swirl", 5.5, c.ARC_VIOLET, {
		seconds = seconds,
		from = 1.35,
		grow = 1,
		fadeIn = 0.04,
		alpha = 0.2,
		spin = -9,
		hold = 0.8,
	})
end

-- The streams that flow now, by their caster.
type Flow = { now: number, stop: number, width: number, target: Model? }
local flows: { [Model]: Flow } = setmetatable({}, { __mode = "k" }) :: any

pieces.arcaneTorrent_hose = function(ctx: Fx.Ctx)
	local h = hoseOf(ctx)
	local caster = ctx.caster
	if not h or not caster then
		return
	end
	local function keep(flow: Flow)
		flow.stop = flow.now + (if h.last then LAST else h.interval + LATE + DRAIN)
		flow.width = h.width
	end
	local running = flows[caster]
	if running and running.now < running.stop - DRAIN and running.target == ctx.target then
		keep(running)
		return
	end
	local flow: Flow = { now = 0, stop = 0, width = h.width, target = ctx.target }
	keep(flow)
	flows[caster] = flow
	local seconds = 12
	-- it shoots out of the weapon, and in the end it runs out from there
	local function span(): (Vector3?, Vector3?)
		local a, b = h.ends()
		if not a or not b or flow.now >= flow.stop then
			return nil, nil
		end
		local out = math.clamp(1 - (flow.stop - flow.now) / DRAIN, 0, 0.98)
		return a:Lerp(b, out), a:Lerp(b, math.clamp(flow.now / 0.08, 0.08, 1))
	end
	local hoses: { { beam: Beam, w0: number, w1: number } } = {}
	local function layer(key: string, color: Color3, w0: number, w1: number, o: any)
		o.seconds = seconds
		o.hold = 1
		o.follow = span
		o.width = h.width * w0
		o.width1 = h.width * w1
		local holder = SgKit.beam(Vector3.zero, Vector3.zero, key, color, o)
		local beam = if holder then holder:FindFirstChildWhichIsA("Beam", true) else nil
		if beam then
			table.insert(hoses, { beam = beam, w0 = w0, w1 = w1 })
		end
	end
	-- a dark body, darker than the ground behind it, then light in it; narrow at the weapon, swelling to the target
	layer("trailSoft", BODY, 0.4, 1.15, { core = true, alpha = 0.12, emission = 0.15, brightness = 1 })
	layer("beamArcane", c.ARC_PALE, 0.6, 1.9, { wrap = 9, speed = 3.4, brightness = 2, emission = 1 })
	if not ctx.simple then
		layer(
			"beamHoly",
			c.ARC_VIOLET,
			0.8,
			2.6,
			{ wrap = 14, speed = 4.5, alpha = 0.05, brightness = 1.5, emission = 0.65 }
		)
	end
	-- its head, round and bright, wherever it has got to (the beams' end is a flat cut)
	Fx.stream(
		ctx,
		function(): CFrame?
			local _, q = span()
			local a = h.ends()
			return if q and a and (q - a).Magnitude > 0.5 then CFrame.new(q - h.axis() * 0.3) else nil
		end,
		"glow",
		c.ARC_PALE,
		50,
		seconds,
		{
			speed = { 0, 0 },
			life = { 0.05, 0.07 },
			size = { 2.8, 3.4 },
			alpha = { 0.25, 0.6 },
			to = c.ARC_VIOLET,
			locked = true,
			emission = 0.7,
			zOffset = 0.8,
		}
	)
	-- the furrow it ploughs under itself, cooling for a second after it
	local a0, b0 = h.ends()
	local ga = if a0 and b0 then SgKit.ground(a0:Lerp(b0, 0.14)) + UP * 0.2 else nil
	local gb = if b0 then SgKit.ground(b0 + h.axis() * 2.5) + UP * 0.2 else nil
	if ga and gb then
		SgKit.beam(ga, gb, "shadowRim", c.ARC_VIOLET, {
			width = 3,
			wrap = 12,
			seconds = seconds,
			hold = 1,
			emission = 0.7,
			brightness = 1.8,
			follow = function(): (Vector3?, Vector3?)
				if flow.now >= flow.stop then
					return nil, nil
				end
				return ga:Lerp(gb, math.clamp(flow.now / 0.12, 0.08, 1)), ga
			end,
		})
	end
	local w = h.width
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		w += (flow.width - w) * math.clamp((t - flow.now) * 9, 0, 1)
		flow.now = t
		-- (from here the beams go back to the pool: their next owner sets its own widths)
		if t >= flow.stop - 0.02 then
			flow.now = flow.stop
			return false
		end
		-- it shudders, more and more
		local k = w * (1 + 0.02 * w * math.sin(t * 47))
		for _, hose in hoses do
			hose.beam.Width0 = k * hose.w0
			hose.beam.Width1 = k * hose.w1
		end
		return nil
	end, function()
		flow.now = math.max(flow.now, flow.stop)
		if ga and gb then
			SgKit.beam(gb, ga, "shadowRim", c.ARC_VIOLET, {
				width = 3,
				wrap = 12,
				seconds = 1,
				hold = 0.1,
				emission = 0.7,
				brightness = 1.6,
			})
		end
	end)
end

pieces.arcaneTorrent_swell = function(ctx: Fx.Ctx)
	local h = hoseOf(ctx)
	if not h then
		return
	end
	local w = h.width
	if ctx.wave == 1 then
		local a = h.ends()
		if a then
			Fx.pop(ctx, a, "rays", c.ARC_PALE, 7, 0.08)
		end
	end
	if h.last then
		return
	end
	-- it leaves the weapon now and arrives with the next tick
	local t = 0
	SgKit.over(h.interval, function(_u: number, now: number): boolean?
		t = now
		return nil
	end)
	local function at(): Vector3?
		local a, b = h.ends()
		return if a and b then a:Lerp(b, math.clamp(t / h.interval, 0, 1)) else nil
	end
	SgKit.standDisc(at, "ring", w * 1.15, c.ARC_PALE, {
		normal = h.axis,
		seconds = h.interval,
		from = 0.5,
		grow = 0.5,
		alpha = 0.05,
		hold = 0.95,
		to = c.ARC_VIOLET,
	})
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = at()
			return if p then CFrame.new(p) else nil
		end,
		"glow",
		c.ARC_VIOLET,
		60,
		h.interval,
		{
			speed = { 0, 0.5 },
			life = { 0.09, 0.14 },
			size = { w * 1.7, w * 0.9 },
			alpha = { 0.45, 0.95 },
			locked = true,
			emission = 0.6,
		}
	)
	-- (dust under every second one, sparks behind the mage with the others: never both)
	if ctx.wave % 2 == 0 then
		return
	end
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = at()
			return if p then CFrame.new(SgKit.ground(p) + UP * 0.4) else nil
		end,
		"smoke",
		c.DUST:Lerp(c.ARC_VIOLET, 0.25),
		36,
		h.interval,
		{
			spread = 65,
			speed = { 3, 8 },
			drag = 3,
			life = { 0.35, 0.55 },
			sizeSeq = ns(0, 1.2, 1, 3.4),
			alphaSeq = ns(0, 0.4, 0.4, 0.6, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		}
	)
end

-- A spurt that would drive into the ground sprays along it instead.
local function level(out: Vector3): Vector3
	return if out.Y < -0.2 then V(out.X, out.Y * 0.3, out.Z) else out
end

-- One ragged spurt of mana torn out of `from` along `dir`, drooping as it dies: pale at the root, deep where it frays (the
-- texture frays at the beam's near end: u runs tip to root).
local function spurt(from: () -> Vector3?, dir: Vector3, long: number, wide: number, seconds: number)
	local t = 0
	SgKit.over(seconds, function(_u: number, now: number): boolean?
		t = now
		return nil
	end)
	local beat = SgKit.rng:NextNumber(0, 6)
	local holder = SgKit.beam(Vector3.zero, Vector3.zero, "shadowBody", c.ARC_VIOLET, {
		width = wide * 0.7,
		width1 = wide,
		seconds = seconds,
		hold = 0.6,
		alpha = 0,
		emission = 0.4,
		brightness = 1.2,
		path = {
			fn = function(u: number): Vector3?
				local q = from()
				if not q then
					return nil
				end
				local v = 1 - u
				local r = long * v * (1 - math.exp(-(t + 0.03) * 22)) * (0.95 + 0.05 * math.sin(t * 31 + beat))
				return q + dir * r - UP * (r * v * (0.1 + 0.6 * t))
			end,
			u0 = 0,
			u1 = 1,
			grow = 0,
		},
	})
	local beam = if holder then holder:FindFirstChildWhichIsA("Beam", true) else nil
	if beam then
		beam.Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, c.ARC_DEEP),
			ColorSequenceKeypoint.new(0.45, c.ARC_DEEP:Lerp(c.ARC_VIOLET, 0.6)),
			ColorSequenceKeypoint.new(0.85, c.ARC_VIOLET),
			ColorSequenceKeypoint.new(1, c.ARC_PALE),
		})
	end
end

pieces.arcaneTorrent_splash = function(ctx: Fx.Ctx)
	local h = hoseOf(ctx)
	if not h then
		return
	end
	local n = ctx.wave
	local _, b = h.ends()
	if not b then
		return
	end
	local reach = math.min(8.5, 5 + 0.5 * (n - 1))
	local live = if h.last then LAST else h.interval
	-- (the first tick's stream is still on its way)
	SgKit.after(if n == 1 then 0.07 else 0, function()
		local axis = h.axis()
		local side = axis:Cross(UP)
		side = if side.Magnitude > 1e-3 then side.Unit else Vector3.xAxis
		local up = side:Cross(axis)
		local function hit(): Vector3?
			local _, q = h.ends()
			return q
		end
		-- it splashes back in ragged spurts, other ones with every tick, none as long as the next: out from the target, back
		-- toward the mage and down
		local spurts = if ctx.simple then 3 else 4
		for i = 1, spurts do
			local a = (i + n * 0.37 + SgKit.rng:NextNumber(-0.22, 0.22)) / spurts * math.pi * 2
			local out = side * math.cos(a) + up * math.sin(a)
			spurt(
				hit,
				level(out) - axis * SgKit.rng:NextNumber(0.2, 0.55),
				reach * 1.5 * SPURTS[(i + n) % #SPURTS + 1],
				h.width * 0.55 + 1.2,
				live - (if n == 1 then 0.09 else 0.02)
			)
		end
		SgKit.standDisc(
			function(): Vector3?
				local q = hit()
				return if q then q - axis * 0.9 else nil
			end,
			"rays",
			reach * 1.25,
			c.ARC_VIOLET:Lerp(c.ARC_PALE, 0.35),
			{
				normal = -axis,
				seconds = 0.24,
				from = 0.4,
				grow = 0.5,
				roll = 3,
				alpha = 0.05,
				to = c.ARC_DEEP,
			}
		)
		Fx.pop(ctx, b - axis, "glow", c.ARC_PALE, h.width * 1.6, 0.06, { emission = 0.6 })
		local mouth = CFrame.new(b - axis * 0.8)
		Fx.stream(
			ctx,
			function(): CFrame?
				return mouth
			end,
			"glow",
			c.ARC_VIOLET,
			95,
			live,
			{
				colorSeq = SEQ,
				dir = -axis,
				spread = 62,
				speed = { reach * 2.5, reach * 6 },
				drag = 3.5,
				life = { 0.25, 0.42 },
				sizeSeq = ns(0, 1, 0.3, 1.5 + 0.13 * n, 1, 0.3),
				alphaSeq = ns(0, 0.1, 0.6, 0.3, 1, 1),
				accel = V(0, -10, 0),
				emission = 0.6,
			}
		)
		Fx.stream(
			ctx,
			function(): CFrame?
				return mouth
			end,
			"spark",
			c.ARC_PALE,
			60,
			live,
			{
				dir = -axis,
				spread = 70,
				speed = { reach * 3, reach * 7 },
				drag = 2,
				life = { 0.22, 0.42 },
				size = { 3.4, 1 },
				to = c.ARC_VIOLET,
				parallel = true,
				squash = -0.5,
				accel = V(0, -30, 0),
			}
		)
		if n % 2 == 0 and not h.last then
			-- the grass under the stream
			local a = h.ends()
			if a then
				Fx.light(ctx, a:Lerp(b, 0.55) - UP * 1.2, ctx.color, 15 + n, 1.8, h.interval * 1.6)
			end
		else
			Fx.light(ctx, b - axis * 2, ctx.color, 18 + n, 2.2 + 0.1 * n, h.interval * 1.6)
		end
		if h.last then
			-- the tail of the stream arrives: everything it held comes out at once
			SgKit.after(LAST, function()
				local q = hit() or b
				Fx.pop(ctx, q, "rays", c.ARC_PALE, 13, 0.1)
				Fx.spray(ctx, q, "glow", c.ARC_VIOLET, 34, {
					colorSeq = SEQ,
					speed = { 10, 24 },
					drag = 3,
					life = { 0.5, 0.95 },
					sizeSeq = ns(0, 0.8, 0.25, 2.2, 1, 0.2),
					alphaSeq = ns(0, 0.05, 0.6, 0.35, 1, 1),
					emission = 0.6,
				})
				Fx.spray(ctx, q, "spark", c.ARC_PALE, 30, {
					speed = { 22, 42 },
					drag = 1.5,
					life = { 0.35, 0.6 },
					size = { 2.2, 0.4 },
					to = c.ARC_VIOLET,
					parallel = true,
					squash = -0.5,
				})
				-- the last spurts, all the way round, and the ground cracked under them
				local all = if ctx.simple then 4 else 6
				for i = 1, all do
					local a = (i + SgKit.rng:NextNumber(-0.25, 0.25)) / all * math.pi * 2
					local out = side * math.cos(a) + up * math.sin(a)
					spurt(SgKit.fixed(q), level(out) - axis * 0.25, 11 * SPURTS[(i - 1) % #SPURTS + 1], 3.4, 0.45)
				end
				SgKit.disc(SgKit.ground(q), "cracks", 6.5, c.ARC_VIOLET, {
					seconds = 1.3,
					from = 0.3,
					grow = 0.06,
					fadeIn = 0.02,
					hold = 0.35,
					to = c.ARC_DEEP,
				})
			end)
		end
	end)
end

pieces.arcaneTorrent_recoil = function(ctx: Fx.Ctx)
	local h = hoseOf(ctx)
	if not h then
		return
	end
	local axis = h.axis()
	local back = V(-axis.X, 0, -axis.Z)
	Fx.stream(
		ctx,
		function(): CFrame?
			local a = h.ends()
			return if a then CFrame.new(a) else nil
		end,
		"glow",
		c.ARC_PALE,
		44,
		(if h.last then LAST - DRAIN else h.interval - 0.02),
		{
			speed = { 0, 1 },
			life = { 0.08, 0.13 },
			size = { h.width * 1.25, h.width * 0.7 },
			alpha = { 0.35, 0.95 },
			to = c.ARC_VIOLET,
			locked = true,
			emission = 0.65,
		}
	)
	local feet = Fx.point(ctx, "feet", 0.4)
	Fx.stream(
		ctx,
		function(): CFrame?
			local f = feet()
			return if f then CFrame.new(f + back * 1.2) else nil
		end,
		"smoke",
		c.DUST,
		10 + 3 * ctx.wave,
		(if h.last then LAST - DRAIN else h.interval - 0.02),
		{
			dir = back + UP * 0.25,
			spread = 28,
			speed = { 6, 10 + ctx.wave },
			drag = 3,
			life = { 0.35, 0.6 },
			sizeSeq = ns(0, 0.8, 1, 2.8),
			alphaSeq = ns(0, 0.45, 0.4, 0.6, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		}
	)
	if ctx.wave % 2 == 1 and not h.last then
		return
	end
	Fx.stream(
		ctx,
		function(): CFrame?
			local a = h.ends()
			return if a then CFrame.new(a) else nil
		end,
		"spark",
		c.ARC_VIOLET,
		26 + 4 * ctx.wave,
		(if h.last then LAST - DRAIN else h.interval - 0.02),
		{
			dir = back + UP * 0.35,
			spread = 34,
			speed = { 10, 20 },
			life = { 0.2, 0.36 },
			size = { 1.3, 0.3 },
			to = c.ARC_DEEP,
			parallel = true,
			squash = -0.4,
			accel = V(0, -20, 0),
		}
	)
end

return { pieces = pieces }
