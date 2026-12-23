--!strict
-- Arcane Discharge's pieces (Data/SkillFx/arcaneDischarge). The motion: both arms reach out (0.14), crush the charges into the
-- right hip (0.26-0.34), the body bursts open and the weapon fires from the hip (0.40); the kick throws the mage back (0.47).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local SEQ = Fx.cs(c.ARC_PALE, c.ARC_VIOLET, c.ARC_DEEP, 0.35)
local SIZE, PER_CHARGE = 0.8, 0.15 -- the entry's size and chargeSize
local MOST = 7 -- bolts

local function boltsOf(size: number): number
	return math.clamp(3 + math.floor((size - SIZE) / PER_CHARGE + 0.5), 3, MOST)
end

pieces.arcaneDischarge_crush = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local hip = body:PointToWorldSpace(V(1.4, -0.4, -0.3))
	local quiet = 0.05 -- the last moment is dark
	SgKit.after(0.1, function()
		if Fx.cut(ctx) then
			return
		end
		local pull = 0.18
		local seconds = math.max(0.1, ctx.seconds - 0.1 - quiet)
		local t = 0
		SgKit.over(seconds, function(_u: number, now: number): boolean?
			t = now
			return nil
		end)
		-- three charges from where the arms reach, each on its own bent thread
		for i, start in { V(-3.4, 2.6, -2.6), V(0.4, 4.4, -2.4), V(3.6, 2, -2.8) } do
			local line = SgKit.curve({
				body:PointToWorldSpace(start),
				body:PointToWorldSpace(start * 0.55 + V(1.6, if i == 2 then 1.2 else -0.8, -1.4)),
				hip,
			})
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if i == 2 then c.ARC_PALE else c.ARC_VIOLET, {
				core = true,
				width = 0.12,
				width1 = 0.8,
				seconds = pull + 0.06,
				hold = 0.8,
				emission = 0.7,
				brightness = 1.3,
				path = {
					fn = function(u: number): Vector3?
						if Fx.cut(ctx) then
							return nil
						end
						local head = math.clamp(t / pull, 0.05, 1)
						local tail = math.clamp((t - 0.07) / pull, 0, 0.98)
						return line(tail + (head - tail) * u)
					end,
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			})
		end
		local function at(): CFrame?
			return if Fx.cut(ctx) then nil else CFrame.new(hip)
		end
		Fx.gather(ctx, at, "glow", c.ARC_VIOLET, 5, 100, seconds - 0.08, {
			colorSeq = Fx.cs(c.ARC_DEEP, c.ARC_VIOLET, c.ARC_PALE),
			life = { 0.1, 0.16 },
			size = { 1.4, 0.5 },
		})
		-- crushed: large, then a hard small point
		SgKit.after(0.12, function()
			if Fx.cut(ctx) then
				return
			end
			Fx.spray(ctx, hip, "glow", c.ARC_PALE, 3, {
				speed = { 0, 0 },
				life = { seconds - 0.13, seconds - 0.12 },
				sizeSeq = ns(0, 1, 0.35, 4.2, 1, 0.9),
				alphaSeq = ns(0, 0.5, 0.4, 0.2, 1, 0),
				colorSeq = Fx.cs(c.ARC_VIOLET, c.ARC_VIOLET, c.ARC_PALE, 0.6),
				exact = true,
				zOffset = 1,
			})
		end)
	end)
end

pieces.arcaneDischarge_cannon = function(ctx: Fx.Ctx)
	local at = ctx.at or Fx.body(ctx).Position
	local look = Fx.look(ctx)
	local g = Fx.feetOf(ctx)
	Fx.pop(ctx, at + look * 0.6, "rays", c.ARC_PALE, 5.5, 0.07)
	Fx.light(ctx, at + look, ctx.color, 16, 2.2, 0.25)
	-- the cone out of the muzzle
	Fx.spray(ctx, at, "spark", c.ARC_PALE, 24, {
		dir = look,
		spread = 20,
		speed = { 26, 52 },
		drag = 4,
		life = { 0.14, 0.28 },
		size = { 2.4, 0.5 },
		to = c.ARC_VIOLET,
		parallel = true,
		squash = -0.5,
	})
	Fx.spray(ctx, at, "glow", c.ARC_VIOLET, 14, {
		colorSeq = SEQ,
		dir = look,
		spread = 26,
		speed = { 8, 24 },
		drag = 5,
		life = { 0.2, 0.4 },
		sizeSeq = ns(0, 1.2, 0.3, 2.6, 1, 0.4),
		alphaSeq = ns(0, 0.2, 0.6, 0.45, 1, 1),
		emission = 0.55,
	})
	-- and the kick behind him
	Fx.dust(ctx, CFrame.lookAt(g + UP * 0.5 - look * 0.8, g + UP * 0.5 - look * 4), c.DUST, 26, 3, {
		normal = Enum.NormalId.Front,
		yawSpread = 42,
		spread = 12,
		speed = { 10, 24 },
		life = { 0.45, 0.85 },
	})
	Fx.spray(ctx, at - look * 2.4, "spark", c.ARC_VIOLET, 14, {
		dir = -look + UP * 0.25,
		spread = 32,
		speed = { 14, 28 },
		life = { 0.2, 0.36 },
		size = { 1.8, 0.4 },
		to = c.ARC_DEEP,
		parallel = true,
		squash = -0.5,
	})
end

flights.arcaneDischarge_flight = SgKit.flight(nil, {
	ride = function(at: SgKit.Follow, seconds: number, _color: Color3, size: number, simple: boolean, shot: SgKit.Shot)
		local bolts = boltsOf(size)
		local n = if simple then math.min(bolts, 3) else bolts
		local along = shot.to - shot.from
		local flat = V(along.X, 0, along.Z)
		local side = if flat.Magnitude > 0.1 then flat.Unit:Cross(UP) else Vector3.xAxis
		local open = math.clamp(along.Magnitude * 0.3, 2, 5.5)
		for i = 1, n do
			-- even spaces from the left edge to the right one; the middle ones fly higher
			local x = if n == 1 then 0 else (i - 1) / (n - 1) * 2 - 1
			local up = (1 - x * x) * 2.6 - 0.3
			local function course(u: number): Vector3?
				local bow = math.sin(math.pi * u ^ 0.8)
				return shot.from:Lerp(shot.to, u) + (side * x * open + UP * up) * bow
			end
			SgKit.ribbon(course, seconds, if i % 2 == 0 then c.ARC_VIOLET else c.ARC_VIOLET:Lerp(c.ARC_PALE, 0.45), {
				width = 0.6,
				head = 0.3,
				life = 0.24,
				band = 0.05,
				beams = 1,
				to = c.ARC_DEEP,
				white = 0.1,
				emission = 0.6,
				brightness = 1.15,
				simple = simple,
			})
		end
		SgKit.stream(at, "glow", c.ARC_VIOLET, 70, seconds, {
			colorSeq = SEQ,
			area = V(open * 0.9, 1.2, 0.6),
			speed = { 0, 2 },
			life = { 0.18, 0.34 },
			size = { 1.2, 0.2 },
			alpha = { 0.2, 1 },
			emission = 0.6,
			simple = simple,
		})
	end,
})

-- The target's chest, the way the bolts came and the wheel's reach.
local function struck(ctx: Fx.Ctx): (Vector3, Vector3, number)
	return ctx.at or Vector3.zero, Fx.look(ctx), 4 + 0.55 * (boltsOf(ctx.scale) - 3)
end

pieces.arcaneDischarge_point = function(ctx: Fx.Ctx)
	local at, look, r = struck(ctx)
	Fx.pop(ctx, at - look * 0.8, "glow", c.ARC_PALE, r, 0.07, { emission = 0.8 })
	Fx.light(ctx, at - look * 1.5, ctx.color, 12 + r, 2.2, 0.3)
end

pieces.arcaneDischarge_wheel = function(ctx: Fx.Ctx)
	local at, look, r = struck(ctx)
	SgKit.after(0.03, function()
		-- strokes, then the rim they stop at
		SgKit.standDisc(at - look, "rays", r * 1.25, c.ARC_PALE, {
			normal = -look,
			seconds = 0.34,
			from = 0.25,
			grow = 0.4,
			roll = 2.5,
			alpha = 0,
			hold = 0.45,
			to = c.ARC_VIOLET,
		})
		SgKit.standDisc(at - look * 1.1, "runeMage", r, c.ARC_VIOLET:Lerp(c.ARC_PALE, 0.25), {
			normal = -look,
			seconds = 0.6,
			from = 0.3,
			grow = 0.25,
			turn = function(t: number): number
				return -70 * (1 - math.exp(-9 * t))
			end,
			alpha = 0,
			hold = 0.55,
			to = c.ARC_DEEP,
		})
		Fx.spray(ctx, CFrame.lookAt(at - look, at), "spark", c.ARC_PALE, 26, {
			shape = "sphere",
			surface = true,
			area = Vector3.one * r * 0.5,
			speed = { r * 5, r * 9 },
			drag = 5,
			life = { 0.25, 0.45 },
			size = { 2.2, 0.4 },
			to = c.ARC_VIOLET,
			parallel = true,
			squash = -0.5,
		})
	end)
end

pieces.arcaneDischarge_shards = function(ctx: Fx.Ctx)
	local at, look, r = struck(ctx)
	Fx.spray(ctx, at - look * 0.6, "glow", c.ARC_VIOLET, 22, {
		colorSeq = SEQ,
		dir = -look + UP * 0.6,
		spread = 70,
		speed = { r * 2, r * 5 },
		drag = 3,
		accel = V(0, -9, 0),
		life = { 0.45, 0.9 },
		sizeSeq = ns(0, 0.8, 0.2, 2.3, 1, 0.3),
		alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
		emission = 0.6,
	})
	Fx.dust(ctx, CFrame.new(SgKit.ground(at) + UP * 0.4), c.DUST, 12, 2.4, { spread = 75, speed = { 4, 9 } })
end

return { pieces = pieces, flights = flights }
