--!strict
-- Heartseeker's pieces (Data/SkillFx/heartseeker). The motion ("Silence"): the bow up over the brow (0.28), slowly down to a
-- full draw (0.5), dead still but for a heartbeat every 0.3 s (0.7, 1.0, 1.3), the release at the aim's end (1.5, shorter
-- with a node), the arms thrown wide open only then.

local Clock = require(script.Parent.Parent.Clock)
local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local GOLD = Color3.fromHex("#FFC44A")
local PALE = c.GOLD_PALE
local AMBER = c.GOLD_DEEP
local SPAN = 8.5 -- studs from the grip to a limb's tip
local DRAWN = 0.5
local BEAT, FIRST = 0.3, 0.7
local BREAK = 0.06 -- the held breath between the point of light and the break

-- The heartbeats of an aim of `seconds`.
local function beats(seconds: number): { number }
	local list = {}
	local t = FIRST
	while t < seconds - 0.12 do
		table.insert(list, t)
		t += BEAT
	end
	return list
end

-- The great bow lies aslant round the Hunter, so that it shows from behind and from the side.
local function bowAxis(look: Vector3): Vector3
	return (look:Cross(UP).Unit * 0.95 + UP * 0.28).Unit
end

-- A limb's point: u 0 at the grip, 1 at its tip; `draw` 0-1 pulls the tips back, `open` throws them forward.
local function limb(
	grip: Vector3,
	look: Vector3,
	axis: Vector3,
	s: number,
	u: number,
	draw: number,
	size: number
): Vector3
	local out = math.sin(u * math.pi * 0.5) * SPAN * size * (1 - 0.14 * draw)
	-- the belly sweeps back, the tips recurve
	local back = (0.4 + 2.9 * draw) * u * u - 1.5 * math.max(0, u - 0.72) * 2.4
	return grip + axis * s * out - look * back * size
end

pieces.heartseeker_bow = function(ctx: Fx.Ctx)
	local live = ctx.seconds
	local look = Fx.look(ctx)
	local axis = bowAxis(look)
	local grip = Fx.point(ctx, "l")
	local nock = Fx.point(ctx, "r")
	local started = Clock.now()
	local list = beats(live)
	local function state(): (number, number)
		local t = Clock.now() - started
		local draw = math.clamp((t - 0.24) / (DRAWN - 0.24), 0, 1)
		draw = 1 - (1 - draw) * (1 - draw)
		for _, at in list do
			-- every beat: a deeper pull, then back
			if t >= at and t < at + 0.2 then
				draw += 0.3 * math.sin((t - at) / 0.2 * math.pi)
			end
		end
		return draw, math.clamp((t - 0.08) / 0.24, 0.05, 1)
	end
	local ways: { number } = { -1, 1 }
	SgKit.after(0.1, function()
		for _, s in ways do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", GOLD, {
				core = true,
				width = 0.95,
				width1 = 0.3,
				seconds = live - 0.12,
				hold = 0.95,
				alpha = 0.1,
				emission = 0.55,
				brightness = 1.2,
				segments = 24,
				path = {
					fn = function(u: number): Vector3?
						local p = grip()
						local draw, size = state()
						return if p then limb(p, look, axis, s, u, draw, size) else nil
					end,
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			})
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", PALE, {
				core = true,
				width = 0.16,
				seconds = live - 0.12,
				hold = 0.95,
				alpha = 0.15,
				emission = 0.8,
				brightness = 1.2,
				follow = function(): (Vector3?, Vector3?)
					local p, h = grip(), nock()
					if not p or not h then
						return nil, nil
					end
					local draw, size = state()
					return h, limb(p, look, axis, s, 1, draw, size)
				end,
			})
		end
	end)
	-- light gathers along it out of the air
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = grip()
			if not p then
				return nil
			end
			local draw, size = state()
			local s = if SgKit.rng:NextNumber() < 0.5 then -1 else 1
			return CFrame.new(limb(p, look, axis, s, SgKit.rng:NextNumber(0, 1), draw, size))
		end,
		"spark",
		GOLD,
		90,
		math.max(0.1, live - 0.2),
		{
			spread = 180,
			speed = { 0.5, 3 },
			life = { 0.25, 0.5 },
			size = { 1.1, 0.2 },
			accel = V(0, 3, 0),
		}
	)
	for _, at in list do
		SgKit.after(at, function()
			local p = grip()
			if p then
				Fx.light(ctx, p + UP, GOLD, 16, 1.6, 0.22)
			end
		end)
	end
	-- the whole field listens: motes drawn low over the grass toward him
	Fx.stream(ctx, Fx.follow(ctx, "feet"), "glow", AMBER, 36, math.max(0.1, live - 0.45), {
		area = V(20, 0.6, 20),
		shape = "cylinder",
		surface = true,
		inward = true,
		speed = { 7, 12 },
		life = { 0.7, 0.9 },
		size = { 0.6, 0.25 },
		alpha = { 0.4, 0 },
		emission = 0.7,
	})
end

pieces.heartseeker_thread = function(ctx: Fx.Ctx)
	local live = ctx.seconds
	local target, aim = ctx.target, ctx.aim
	local grip = Fx.point(ctx, "l")
	local function heart(): Vector3?
		if Fx.cut(ctx) then
			return nil
		end
		return if target and target.Parent then SgKit.centre(target) + UP * 0.6 else aim
	end
	local started = Clock.now()
	SgKit.after(0.28, function()
		SgKit.beam(Vector3.zero, UP, "trailSoft", GOLD, {
			core = true,
			width = 0.2,
			seconds = math.max(0.1, live - 0.28 - 0.1),
			hold = 0.95,
			alpha = 0.1,
			emission = 0.7,
			brightness = 1.2,
			follow = function(): (Vector3?, Vector3?)
				local a, b = grip(), heart()
				if not a or not b then
					return nil, nil
				end
				local u = math.clamp((Clock.now() - started - 0.28) / 0.22, 0.05, 1)
				return a, a:Lerp(b, u)
			end,
		})
	end)
	local list = beats(live)
	for i, at in list do
		SgKit.after(at, function()
			-- the beat runs down the thread ...
			local gone = Clock.now()
			Fx.stream(
				ctx,
				function(): CFrame?
					local a, b = grip(), heart()
					if not a or not b then
						return nil
					end
					return CFrame.new(a:Lerp(b, math.clamp((Clock.now() - gone) / 0.12, 0, 1)))
				end,
				"glow",
				PALE,
				110,
				0.13,
				{
					speed = { 0, 0.5 },
					life = { 0.08, 0.16 },
					size = { 2, 0.4 },
					alpha = { 0, 0.8 },
					emission = 0.8,
				}
			)
		end)
		SgKit.after(at + 0.11, function()
			-- ... and the lens round the heart closes one step more
			if not heart() then
				return
			end
			local wide = 5 - 0.9 * i
			SgKit.standDisc(heart, "ring", wide, if i == #list then PALE else GOLD, {
				seconds = math.max(0.15, live - at - 0.18),
				from = 1.5,
				grow = math.min(1, 0.12 / math.max(0.15, live - at - 0.18)),
				roll = if i % 2 == 0 then -1.5 else 1.5,
				alpha = 0.05,
				hold = 0.85,
				edge = true,
			})
			local p = heart()
			if p then
				Fx.spray(ctx, p, "spark", GOLD, 10, {
					spread = 180,
					speed = { 8, 18 },
					drag = 3,
					life = { 0.2, 0.35 },
					size = { 1.2, 0.2 },
					parallel = true,
					squash = -1,
				})
			end
		end)
	end
end

pieces.heartseeker_loose = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local axis = bowAxis(look)
	local clock = 0
	SgKit.over(0.36, function(_u: number, t: number)
		clock = t
		return nil
	end)
	-- the limbs spring forward and shiver, then the light lets go of them
	local function draw(): number
		return math.max(-0.5, 1 - clock / 0.04 * 1.5) + 0.25 * math.sin(clock * 90) * math.max(0, 1 - clock / 0.3)
	end
	local ways: { number } = { -1, 1 }
	for _, s in ways do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", PALE, {
			core = true,
			width = 1.15,
			width1 = 0.3,
			seconds = 0.2,
			hold = 0.4,
			emission = 0.6,
			brightness = 1.25,
			segments = 24,
			path = {
				fn = function(u: number): Vector3?
					return limb(at, look, axis, s, u, draw(), 1)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
		SgKit.beam(at, at, "trailSoft", PALE, {
			core = true,
			width = 0.2,
			seconds = 0.17,
			hold = 0.4,
			brightness = 1.2,
			follow = function(): (Vector3?, Vector3?)
				local ring = math.sin(clock * 120) * 0.7 * math.max(0, 1 - clock / 0.25)
				return at - look * (0.6 + ring), limb(at, look, axis, s, 1, draw(), 1)
			end,
		})
	end
	SgKit.standDisc(at + look * 1.5, "ring", 5, GOLD, {
		normal = look,
		seconds = 0.28,
		from = 0.15,
		grow = 0.6,
		alpha = 0.05,
	})
	Fx.pop(ctx, at + look, "hitStar", PALE, 6, 0.09)
	Fx.light(ctx, at + look, GOLD, 20, 2, 0.25)
	SgKit.after(0.14, function()
		-- gold dust from where the bow was
		Fx.spray(ctx, CFrame.fromMatrix(at, axis, axis:Cross(look).Unit), "spark", GOLD, 40, {
			area = V(SPAN * 1.8, 0.8, 0.8),
			spread = 180,
			speed = { 1, 5 },
			life = { 0.6, 1.2 },
			size = { 1.2, 0.2 },
			accel = V(0, -5, 0),
		})
	end)
end

flights.heartseeker_flight = SgKit.arrowFlight(nil, {
	size = 2,
	color = GOLD,
	ride = function(at, seconds, _color, _size, simple, shot)
		SgKit.stream(at, "glow", GOLD, 80, seconds, {
			speed = { 0, 0 },
			life = { 0.08, 0.14 },
			size = { 2.6, 0.8 },
			alpha = { 0.1, 0.9 },
			locked = true,
			emission = 0.7,
			simple = simple,
		})
		local function way(width: number, tint: Color3, band: number, life: number)
			SgKit.ribbon(
				function(u: number): Vector3?
					return shot.path(u)
				end,
				seconds,
				tint,
				{
					beams = 1,
					band = band,
					width = width,
					life = life,
					to = AMBER,
					emission = 0.55,
					brightness = 1.2,
					simple = simple,
				}
			)
		end
		way(1.6, GOLD, 0.45, 0.13)
		way(0.4, PALE, 0, 0.16)
	end,
})

local function heartOf(ctx: Fx.Ctx): Vector3?
	return if ctx.at then ctx.at + UP * 0.6 else nil
end

pieces.heartseeker_point = function(ctx: Fx.Ctx)
	local p = heartOf(ctx)
	if not p then
		return
	end
	Fx.pop(ctx, p, "glow", PALE, 2.4, BREAK + 0.02, { emission = 1 })
	SgKit.after(BREAK, function()
		Fx.pop(ctx, p, "hitStar", PALE, 9, 0.1)
		Fx.light(ctx, p, GOLD, 26, 2.3, 0.5)
	end)
end

pieces.heartseeker_shatter = function(ctx: Fx.Ctx)
	local p = heartOf(ctx)
	if not p then
		return
	end
	SgKit.after(BREAK, function()
		-- the pane breaks: a web of cracks and long uneven splinters of light out of the heart
		SgKit.standDisc(p, "cracks", 6.5, GOLD, {
			seconds = 0.65,
			from = 0.35,
			grow = 0.1,
			alpha = 0,
			hold = 0.25,
			to = AMBER,
			angle = 20,
		})
		SgKit.standDisc(p, "ring", 7.5, PALE, { seconds = 0.3, from = 0.3, grow = 0.7, alpha = 0.1, hold = 0.4 })
		local side = SgKit.viewRight(Vector3.xAxis)
		local n = if ctx.simple then 4 else 6
		for i = 1, n do
			local a = (i + SgKit.rng:NextNumber(-0.25, 0.25)) / n * math.pi * 2 + 0.4
			local long = if i % 2 == 0 then SgKit.rng:NextNumber(4.5, 6) else SgKit.rng:NextNumber(7, 9.5)
			SgKit.spike(p, side * math.cos(a) + UP * math.sin(a), long, 1.1, if i % 2 == 0 then PALE else GOLD, {
				seconds = 0.26,
				hold = 0.45,
				grow = 0.05,
				from = 0.8,
				alpha = 0.05,
				emission = 0.6,
				brightness = 1.25,
			})
		end
		Fx.sparks(ctx, p, GOLD, 34, 55, { spread = 180, size = { 1.7, 0.3 }, life = { 0.25, 0.55 }, drag = 2 })
	end)
end

-- The glass: real splinters tumbling out of the lens, on along the shot, and down.
pieces.heartseeker_shards = function(ctx: Fx.Ctx)
	local p = heartOf(ctx)
	if not p then
		return
	end
	local look = Fx.look(ctx)
	local side = look:Cross(UP)
	local floor = SgKit.ground(p).Y + 0.1
	SgKit.after(BREAK, function()
		local n = if ctx.simple then 6 else 16
		type Shard = { part: BasePart, from: Vector3, v: Vector3, spin: Vector3, tilt: CFrame }
		local list: { Shard } = {}
		for i = 1, n do
			local a = i / n * math.pi * 2 + SgKit.rng:NextNumber(-0.2, 0.2)
			local out = side * math.cos(a) + UP * math.sin(a)
			local tall = SgKit.rng:NextNumber(1, 2.4)
			list[i] = {
				part = Pool.part(
					"Wedge",
					if i % 3 == 0 then PALE else GOLD,
					V(0.12, tall, tall * SgKit.rng:NextNumber(0.35, 0.6)),
					Enum.Material.SmoothPlastic,
					0.15
				),
				from = p + out * SgKit.rng:NextNumber(0.8, 2.6),
				v = out * SgKit.rng:NextNumber(9, 20) + look * SgKit.rng:NextNumber(4, 18) + UP * 5,
				spin = V(SgKit.rng:NextNumber(-9, 9), SgKit.rng:NextNumber(-9, 9), SgKit.rng:NextNumber(-9, 9)),
				tilt = CFrame.Angles(a, a * 2, a * 3),
			}
		end
		SgKit.over(1.15, function(_u: number, t: number)
			for _, s in list do
				local q = s.from + s.v * t - UP * 21 * t * t
				local lies = q.Y < floor
				s.part.CFrame = CFrame.new(V(q.X, math.max(floor, q.Y), q.Z))
					* s.tilt
					* CFrame.Angles(s.spin.X * t, s.spin.Y * t, s.spin.Z * t)
				s.part.Transparency = math.clamp(0.15 + 0.85 * (t - 0.65) / 0.5, if lies then 0.4 else 0.15, 1)
			end
			return nil
		end, function()
			for _, s in list do
				Pool.release(s.part)
			end
		end)
		Fx.spray(ctx, p, "star", PALE, 12, {
			area = V(5, 5, 5),
			spread = 180,
			speed = { 3, 12 },
			life = { 0.3, 0.8 },
			size = { 1.8, 0.4 },
			accel = V(0, -16, 0),
			rot = { 0, 360 },
		})
	end)
end

pieces.heartseeker_dust = function(ctx: Fx.Ctx)
	local p = heartOf(ctx)
	if not p then
		return
	end
	local g = SgKit.ground(p)
	SgKit.after(BREAK + 0.02, function()
		Fx.ring(ctx, g + UP * 0.7, "smoke", c.DUST:Lerp(PALE, 0.35), 28, 30, {
			drag = 3.5,
			spread = 3,
			life = { 0.4, 0.7 },
			sizeSeq = ns(0, 1.2, 0.5, 2.8, 1, 3.6),
			alphaSeq = ns(0, 0.2, 0.5, 0.5, 1, 1),
			rot = { 0, 360 },
			emission = 0.1,
		})
		Fx.spray(ctx, p, "spark", GOLD, 46, {
			area = V(7, 6, 7),
			spread = 180,
			speed = { 1, 5 },
			drag = 1.5,
			life = { 0.9, 1.6 },
			size = { 1.1, 0.3 },
			alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
			accel = V(0, -4, 0),
		})
	end)
	SgKit.after(0.4, function()
		Fx.embers(ctx, g + UP * 0.6, GOLD, 16, 4, { life = { 0.7, 1.2 } })
	end)
end

return { pieces = pieces, flights = flights }
