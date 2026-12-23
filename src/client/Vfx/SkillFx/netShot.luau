--!strict
-- Net Shot's pieces (Data/SkillFx/netShot). The motion (the mortar): the left knee up (0.14), the left foot stamps and the nose
-- swings up (0.23), 0.30 the release and the hit at once, the thunk sits him down (0.35), both arms follow the net (0.57).
-- The enemies are hit with the release, so the bale is over them within a few frames and the net on them by FALL.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local ROPE = Color3.fromHex("#E2C48C")
local ROPE_DEEP = Color3.fromHex("#A67F4A")
local LEAD = Color3.fromHex("#4A4640")
local AMBER = Color3.fromHex("#FFC060")
local PUFF = c.DUST:Lerp(c.HOT, 0.3)
local BLOOM = 0.06 -- seconds after the hit the bale cracks open
local FALL = 0.25 -- ...and the net lies on them
local HIGH = 9.5 -- studs over the ground the bale opens at
local LIE = 1.75 -- when it is gone

pieces.netShot_wind = function(ctx: Fx.Ctx)
	local caster = ctx.caster
	for i, step in { { t = 0.13, foot = "RightFoot" }, { t = 0.22, foot = "LeftFoot" } } do
		SgKit.after(math.min(step.t, ctx.seconds - 0.03), function()
			local foot = SgKit.partOf(caster, step.foot)
			if not foot or Fx.cut(ctx) then
				return
			end
			Fx.dust(ctx, CFrame.new(SgKit.ground(foot.Position) + UP * 0.4), PUFF, 8 + 3 * i, 1.9, {
				normal = Enum.NormalId.Front,
				yawSpread = 180,
				spread = 8,
				speed = { 6, 14 },
			})
		end)
	end
	-- the coil on the nose, turning faster and faster
	local tip = Fx.follow(ctx, "tip")
	local look = Fx.look(ctx)
	local clock = 0
	SgKit.over(ctx.seconds, function(_u: number, t: number): boolean?
		clock = t
		return nil
	end)
	local x = look:Cross(UP)
	for i = 0, 1 do
		SgKit.beam(Vector3.zero, UP, "trailSoft", if i == 0 then ROPE else ROPE_DEEP, {
			core = true,
			width = 0.5,
			width1 = 0.2,
			seconds = math.max(0.05, ctx.seconds - 0.02),
			hold = 0.9,
			emission = 0.15,
			brightness = 1.1,
			segments = 18,
			path = {
				fn = function(u: number): Vector3?
					local f = tip()
					if not f then
						return nil
					end
					local a = i * math.pi + clock * clock * 190 + u * 2.6
					local r = 1.9 - 1 * clock / ctx.seconds
					return f.Position + x * math.cos(a) * r + UP * math.sin(a) * r + look * (0.4 + 0.3 * u)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
	Fx.stream(ctx, tip, "spark", AMBER, 60, math.max(0.05, ctx.seconds - 0.06), {
		spread = 180,
		speed = { 4, 10 },
		life = { 0.14, 0.26 },
		size = { 1, 0.2 },
		parallel = true,
	})
end

pieces.netShot_tump = function(ctx: Fx.Ctx)
	local at, aim = ctx.at, ctx.aim
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local g = Fx.feetOf(ctx)
	Fx.pop(ctx, at + look * 0.6 + UP * 0.6, "rays", c.HOT, 5.5, 0.09)
	Fx.light(ctx, at, c.HOT, 13, 1.5, 0.2)
	Fx.smoke(ctx, at + look * 0.6 + UP * 0.6, PUFF, 9, 1.8, {
		dir = look + UP,
		spread = 22,
		speed = { 8, 20 },
		drag = 4,
		life = { 0.4, 0.7 },
	})
	Fx.spray(ctx, at + look * 0.6 + UP * 0.6, "spark", ROPE, 14, {
		dir = look + UP,
		spread = 30,
		speed = { 16, 34 },
		drag = 3,
		accel = V(0, -18, 0),
		life = { 0.3, 0.5 },
		size = { 1.5, 0.4 },
		parallel = true,
		emission = 0.2,
	})
	SgKit.after(0.04, function()
		-- the thunk sits him down
		SgKit.disc(
			g,
			"dustRing",
			4.4,
			PUFF,
			{ seconds = 0.45, from = 0.3, grow = 0.5, fadeIn = 0.02, alpha = 0.15, hold = 0.3 }
		)
		Fx.ring(ctx, g + UP * 0.4, "smoke", PUFF, 20, 20, {
			drag = 4,
			life = { 0.4, 0.7 },
			sizeSeq = ns(0, 1, 0.4, 2.3, 1, 3),
			alphaSeq = ns(0, 0.15, 0.4, 0.5, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
	end)
	if aim then
		-- the bale: over them before the eye has it, its loose ends behind it
		local over = SgKit.ground(aim) + UP * HIGH
		local mid = at:Lerp(over, 0.5) + UP * 3.5
		local path = SgKit.curve({ at, mid, over })
		SgKit.ribbon(path, BLOOM + 0.01, ROPE, {
			beams = 1,
			band = 0.2,
			width = 0.7,
			life = 0.16,
			head = 0.3,
			to = ROPE_DEEP,
			emission = 0.25,
			brightness = 1.15,
			simple = ctx.simple,
		})
		local bale = Pool.part("Ball", ROPE_DEEP, Vector3.one * 1.5, Enum.Material.Fabric, 0)
		bale.CFrame = CFrame.new(at)
		SgKit.over(BLOOM, function(u: number): boolean?
			bale.CFrame = CFrame.new(path(u))
			return nil
		end, function()
			Pool.release(bale)
		end)
	end
end

pieces.netShot_burst = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local top = SgKit.ground(at) + UP * HIGH
	SgKit.after(BLOOM, function()
		Fx.pop(ctx, top, "hitStar", c.HOT, 7, 0.1)
		Fx.smoke(ctx, top, PUFF, 12, 2.4, { speed = { 8, 16 }, drag = 5, life = { 0.4, 0.7 }, accel = V(0, -2, 0) })
		Fx.sparks(ctx, top, AMBER, 22, 40, { spread = 180, size = { 1.2, 0.2 }, life = { 0.25, 0.5 } })
		Fx.light(ctx, top, AMBER, 20, 1.6, 0.3)
	end)
end

-- The net thrown open over the point `g`, falling and lying there.
local function spread(ctx: Fx.Ctx, g: Vector3)
	local full = ctx.radius
	-- knots on rings, every second ring turned half a step: the mesh between them is diamonds
	local columns = if ctx.simple then 5 else 8
	local rows = if ctx.simple then 2 else 4
	type Knot = { out: Vector3, share: number, floor: number, ring: number, col: number, at: Vector3 }
	local knots: { { Knot } } = {}
	for k = 1, rows do
		local row = {}
		for i = 1, columns do
			local a = (i + (if k % 2 == 0 then 0.5 else 0)) / columns * math.pi * 2
			local share = k / rows
			local out = V(math.cos(a), 0, math.sin(a))
			row[i] = {
				out = out,
				share = share,
				floor = SgKit.ground(g + out * full * share + UP * 2).Y,
				ring = k,
				col = i,
				at = g,
			}
		end
		knots[k] = row
	end
	local crown = g + UP * HIGH
	type Rope = { part: BasePart, a: () -> Vector3, b: () -> Vector3, thick: number }
	local ropes: { Rope } = {}
	local function rope(a: () -> Vector3, b: () -> Vector3, thick: number, tint: Color3)
		table.insert(ropes, {
			part = Pool.part("Cylinder", tint, V(1, thick, thick), Enum.Material.Fabric, 0),
			a = a,
			b = b,
			thick = thick,
		})
	end
	local function of(knot: Knot): () -> Vector3
		return function(): Vector3
			return knot.at
		end
	end
	for i = 1, columns do
		rope(function(): Vector3
			return crown
		end, of(knots[1][i]), 0.15, ROPE)
		for k = 1, rows - 1 do
			-- each knot hangs from its two neighbours over it
			local low = knots[k + 1]
			local other = if k % 2 == 1 then (i - 2) % columns + 1 else i % columns + 1
			rope(of(knots[k][i]), of(low[i]), 0.15, ROPE)
			rope(of(knots[k][i]), of(low[other]), 0.15, ROPE_DEEP:Lerp(ROPE, 0.5))
		end
		-- the edge rope, thick
		rope(of(knots[rows][i]), of(knots[rows][i % columns + 1]), 0.27, ROPE)
	end
	local weights: { BasePart } = {}
	for i = 1, columns do
		weights[i] = Pool.part("Ball", LEAD, Vector3.one * 0.9, Enum.Material.Slate, 0)
	end
	-- how the net hangs at time t: a point above, thrown wide, then draped over them
	local function shape(t: number)
		local bloom = math.clamp((t - BLOOM) / 0.07, 0, 1)
		bloom = 1 - (1 - bloom) * (1 - bloom)
		local fall = math.clamp((t - BLOOM - 0.03) / (FALL - BLOOM - 0.03), 0, 1)
		fall = fall * fall
		local settle = math.clamp((t - FALL) / 0.35, 0, 1)
		local jolt = if t > FALL then math.sin((t - FALL) * 38) * 0.45 * math.exp(-(t - FALL) * 9) else 0
		-- the middle rests on their heads (a standard body is 5.5 studs), then sags between them
		local tent = 6 - 0.9 * settle + jolt
		crown = g + UP * (HIGH + (tent - HIGH) * fall)
		for _, row in knots do
			for _, knot in row do
				local s = knot.share
				-- the edge falls first, the net billows in the middle
				local own = math.clamp(fall * (0.75 + 0.6 * s), 0, 1)
				local drape = tent * (1 - s ^ 2.3) + 0.2
				local sag = -0.7 * settle * math.sin(s * math.pi) * (if knot.col % 2 == 0 then 1 else 0.3)
				local y = (g.Y + HIGH - 0.6 * s) * (1 - own) + (knot.floor + drape + sag) * own
				local r = full * s * (0.12 + 0.88 * bloom) * (1 + 0.08 * math.sin(math.pi * fall))
				knot.at = V(g.X + knot.out.X * r, y, g.Z + knot.out.Z * r)
			end
		end
	end
	local function draw()
		for _, r in ropes do
			local a, b = r.a(), r.b()
			local long = (b - a).Magnitude
			if long > 0.02 then
				r.part.Size = V(long + r.thick * 0.6, r.thick, r.thick)
				r.part.CFrame = CFrame.lookAt((a + b) / 2, b) * CFrame.Angles(0, math.pi / 2, 0)
			end
		end
		for i, w in weights do
			w.CFrame = CFrame.new(knots[rows][i].at)
		end
	end
	shape(BLOOM)
	draw()
	SgKit.over(LIE - BLOOM, function(_u: number, now: number): boolean?
		local t = now + BLOOM
		-- (at rest from here on)
		if t < 0.75 then
			shape(t)
			draw()
		end
		local gone = math.clamp((t - (LIE - 0.4)) / 0.4, 0, 1)
		if gone > 0 then
			for _, r in ropes do
				r.part.Transparency = gone
			end
			for _, w in weights do
				w.Transparency = gone
			end
		end
		return nil
	end, function()
		for _, r in ropes do
			Pool.release(r.part)
		end
		for _, w in weights do
			Pool.release(w)
		end
	end)
	-- light runs round the edge while it falls
	for half = 0, 1 do
		SgKit.beam(Vector3.zero, UP, "trailSoft", AMBER, {
			core = true,
			width = 0.4,
			seconds = 0.6,
			hold = 0.4,
			alpha = 0.15,
			emission = 0.6,
			brightness = 1.2,
			segments = 24,
			path = {
				fn = function(u: number): Vector3?
					local a = (half + u) * math.pi
					local edge = knots[rows][1].at
					local r = V(edge.X - g.X, 0, edge.Z - g.Z).Magnitude
					return V(g.X + math.cos(a) * r, edge.Y + 0.15, g.Z + math.sin(a) * r)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
end

pieces.netShot_net = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(BLOOM, function()
		spread(ctx, g)
	end)
end

pieces.netShot_thud = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	SgKit.after(FALL - 0.05, function()
		-- the weights, one after another round the edge
		local n = 0
		Fx.stream(
			ctx,
			function(): CFrame?
				n += 1
				local a = n * math.pi / 4
				return CFrame.new(SgKit.ground(g + V(math.cos(a) * r, 2, math.sin(a) * r)) + UP * 0.4)
			end,
			"smoke",
			PUFF,
			240,
			0.13,
			{
				spread = 50,
				speed = { 5, 12 },
				drag = 3,
				life = { 0.45, 0.8 },
				sizeSeq = ns(0, 0.9, 0.35, 2.3, 1, 3),
				alphaSeq = ns(0, 0.1, 0.4, 0.4, 1, 1),
				rot = { 0, 360 },
				emission = 0,
			}
		)
	end)
	SgKit.after(FALL, function()
		Fx.ring(ctx, g + UP * 0.4, "debris", c.WOOD:Lerp(c.DUST, 0.35), 24, 16, {
			shape = "cylinder",
			surface = true,
			area = V(r * 1.7, 0.2, r * 1.7),
			spread = 30,
			accel = V(0, -40, 0),
			life = { 0.4, 0.7 },
			size = { 1.3, 0.8 },
			alpha = { 0, 0.4 },
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0,
		})
		Fx.spray(ctx, CFrame.new(g + UP * 1), "leafOne", c.LEAF, 16, {
			area = V(r * 1.6, 0.4, r * 1.6),
			spread = 45,
			speed = { 8, 18 },
			drag = 2.5,
			accel = V(0, -9, 0),
			life = { 0.7, 1.2 },
			size = { 1.2, 0.8 },
			rot = { 0, 360 },
			rotSpeed = { -260, 260 },
		})
		Fx.spray(ctx, CFrame.new(g + UP * 5), "spark", ROPE, 16, {
			area = V(r * 1.4, 1.5, r * 1.4),
			spread = 180,
			speed = { 2, 7 },
			drag = 2,
			accel = V(0, -4, 0),
			life = { 0.7, 1.2 },
			size = { 1.2, 0.6 },
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
			emission = 0.15,
		})
	end)
end

return { pieces = pieces }
