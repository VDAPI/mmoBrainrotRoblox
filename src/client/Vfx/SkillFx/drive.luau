--!strict
-- The Drive's pieces (Data/SkillFx/drive). The motion: a dip (0.09), tall on one leg with the bow going up (0.31), the
-- release at 0.38 (the hit), the right foot stamped down and both arms flung wide (0.46), the arms closing and hauling in to
-- the belt (0.63-0.71). The server pulls everyone in and deals the damage 0.22 s after the event: the wall takes that long.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local PULL = 0.22 -- seconds from the event to the damage
local PALE = c.WIND:Lerp(SgKit.WHITE, 0.2)
local PUFF = c.DUST:Lerp(c.HOT, 0.3)
local RUT = Color3.fromHex("#2C2418")
local MOSS = Color3.fromHex("#2F5A2C")
local ROUND = 0.16 -- seconds the beat takes from the Hunter's side round to the far one
local FLY = 0.08
local STAND = 1.6 -- seconds an arrow stands
local LENGTH = 4.4

-- One arrow of plain parts, held by its point; frame looks the way it flies.
local function arrow(vanes: number): ((point: CFrame, alpha: number) -> (), () -> ())
	local shaft = Pool.part("Cylinder", c.WOOD:Lerp(c.HOT, 0.25), V(LENGTH, 0.34, 0.34), Enum.Material.Wood, 0)
	local feathers = {}
	for i = 1, vanes do
		feathers[i] = Pool.part("Wedge", c.LEAF:Lerp(PALE, 0.5), V(0.12, 0.75, 1.3), Enum.Material.SmoothPlastic, 0)
	end
	return function(point: CFrame, alpha: number)
		shaft.CFrame = point * CFrame.new(0, 0, LENGTH / 2) * CFrame.Angles(0, math.pi / 2, 0)
		shaft.Transparency = alpha
		for i, vane in feathers do
			vane.CFrame = point
				* CFrame.new(0, 0, LENGTH - 0.9)
				* CFrame.Angles(0, 0, math.pi * 2 / vanes * i)
				* CFrame.new(0, 0.5, 0)
			vane.Transparency = alpha
		end
	end, function()
		Pool.release(shaft)
		for _, vane in feathers do
			Pool.release(vane)
		end
	end
end

pieces.drive_rumble = function(ctx: Fx.Ctx)
	for i, before in { 0.29, 0.17 } do
		Fx.beat(ctx, before, function()
			SgKit.disc(Fx.feetOf(ctx), "dustRing", 3 + i * 1.5, PUFF, {
				seconds = 0.24,
				from = 0.2,
				grow = 0.9,
				fadeIn = 0.02,
				alpha = 0.15,
			})
		end)
	end
	Fx.gather(ctx, Fx.follow(ctx, "l"), "leafOne", c.LEAF, 4, 60, math.max(0.05, ctx.seconds - 0.06), {
		life = { 0.2, 0.3 },
		size = { 1.1, 0.5 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0.15,
	})
	Fx.beat(ctx, 0.29, function()
		-- pebbles and grass jump with the drumming
		Fx.stream(ctx, Fx.follow(ctx, "feet"), "debris", c.WOOD:Lerp(c.DUST, 0.5), 70, 0.24, {
			area = V(8, 0.2, 8),
			spread = 12,
			speed = { 5, 10 },
			life = { 0.25, 0.4 },
			size = { 0.7, 0.5 },
			accel = V(0, -45, 0),
			rot = { 0, 360 },
			emission = 0,
		})
	end)
end

pieces.drive_volley = function(ctx: Fx.Ctx)
	-- (the bow is in the left hand)
	local at, aim = SgKit.point(ctx.caster, "l") or ctx.at, ctx.aim
	if not at or not aim then
		return
	end
	Fx.pop(ctx, at + UP * 0.8, "star", PALE, 3.6, 0.08)
	-- the two horns of the beat: from the Hunter's side round both flanks to the far one, low over the ground
	local g = SgKit.ground(aim)
	local r = ctx.radius
	local base = CFrame.lookAt(g, g + Fx.look(ctx))
	for _, s in { -1, 1 } do
		SgKit.ribbon(
			function(u: number): Vector3?
				return base:PointToWorldSpace(Fx.polar((180 - 178 * u) * s, r)) + UP * (1.8 - u)
			end,
			ROUND,
			PALE:Lerp(PUFF, 0.35),
			{
				beams = 2,
				band = 0.05,
				head = 0.6,
				width = 1.3,
				life = 0.12,
				alpha = 0.15,
				to = MOSS,
				emission = 0.2,
				brightness = 1.15,
				simple = ctx.simple,
			}
		)
	end
end

pieces.drive_stamp = function(ctx: Fx.Ctx)
	SgKit.after(0.08, function()
		if not ctx.caster or not ctx.caster.Parent then
			return
		end
		local body = Fx.body(ctx)
		local foot = SgKit.ground((body * CFrame.new(0.4, 0, -1.6)).Position) + UP * 0.6
		Fx.dust(ctx, foot, PUFF, 26, 2.8, {
			dir = body.LookVector + UP * 0.12,
			yawSpread = 105,
			spread = 6,
			speed = { 14, 32 },
		})
	end)
end

pieces.drive_fence = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	local look = Fx.look(ctx)
	local base = CFrame.lookAt(g, g + look)
	local bow = SgKit.point(ctx.caster, "l") or (g - look * r + UP * 3)
	local rows = if ctx.simple then 4 else 7
	for i = 1, rows do
		-- from the Hunter's side round to the far one, both ways at once: flat shots skimming the ground, each farther
		-- out than the one before (no rain: nothing falls from the sky)
		local deg = 180 - (i - 0.5) / rows * 180
		SgKit.after((i - 1) / rows * ROUND, function()
			for _, s in { -1, 1 } do
				local foot = SgKit.ground(base:PointToWorldSpace(Fx.polar(deg * s, r)))
				local out = V(foot.X - g.X, 0, foot.Z - g.Z).Unit
				local way = foot - bow
				-- (seen only over the last studs of its way)
				local from = foot - way.Unit * math.min(way.Magnitude, 9) + UP * 1.2
				local sunk = foot - UP * 0.3
				local stood = CFrame.lookAt(sunk, sunk - out * 0.5 - UP) -- a stake leaning outwards
				local put, free = arrow(2)
				SgKit.over(FLY + STAND, function(_u: number, t: number)
					if t < FLY then
						local p = from:Lerp(foot, t / FLY)
						put(CFrame.lookAt(p, p + way), 0)
					else
						local q = t - FLY
						put(
							stood * CFrame.Angles(math.rad(9 * math.sin(q * 70) * math.max(0, 1 - q / 0.3)), 0, 0),
							math.clamp((q - STAND + 0.3) / 0.3, 0, 1)
						)
					end
					return nil
				end, free)
			end
		end)
	end
	-- the bank of dust they throw up, running round the edge with them
	local clock = 0
	SgKit.over(ROUND + 0.1, function(_u: number, t: number)
		clock = t
		return nil
	end)
	local flip = 1
	Fx.stream(
		ctx,
		function(): CFrame?
			flip = -flip
			local u = math.clamp(clock / ROUND - SgKit.rng:NextNumber(0, 0.35), 0, 1)
			local foot = base:PointToWorldSpace(Fx.polar((180 - 180 * u) * flip, r))
			local out = V(foot.X - g.X, 0, foot.Z - g.Z).Unit
			return CFrame.lookAt(foot + UP * 1.2, foot + UP * 1.2 + out * 0.5 + UP)
		end,
		"smoke",
		PUFF,
		if ctx.simple then 170 else 330,
		ROUND + 0.08,
		{
			normal = Enum.NormalId.Front,
			spread = 12,
			speed = { 6, 16 },
			drag = 3.5,
			life = { 0.6, 1.05 },
			sizeSeq = ns(0, 2, 0.3, 4, 1, 5.2),
			alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -50, 50 },
			accel = V(0, -4, 0),
			emission = 0,
		}
	)
end

pieces.drive_wall = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	local clock = 0
	SgKit.over(PULL + 0.12, function(_u: number, t: number)
		clock = t
		return nil
	end)
	local function reach(): number
		local u = math.clamp(clock / PULL, 0, 1)
		return r * (1 - 0.8 * u ^ 1.25)
	end
	-- the closing front, a band of driven air in quarters of the ring
	for i = 0, 3 do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", PUFF:Lerp(PALE, 0.35), {
			core = true,
			width = 2.8,
			seconds = PULL + 0.04,
			hold = 0.7,
			alpha = 0.7,
			emission = 0.2,
			brightness = 1.1,
			path = {
				fn = function(u: number): Vector3?
					local a = (i + u) * math.pi / 2 + clock * 2.5
					local d = reach()
					return g + V(math.cos(a) * d, 1.5, math.sin(a) * d)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
	SgKit.disc(
		g,
		"dustRing",
		r * 0.22,
		PUFF,
		{ seconds = PULL + 0.1, from = 4.4, grow = 0.75, fadeIn = 0.02, alpha = 0.1 }
	)
	-- its dust: six banks along the edge, all running at the middle
	local banks = if ctx.simple then 3 else 6
	for i = 1, banks do
		local out = CFrame.Angles(0, i / banks * math.pi * 2, 0).LookVector
		local from = g + out * r + UP * 1.4
		Fx.spray(ctx, CFrame.lookAt(from, from - out), "smoke", PUFF:Lerp(c.HOT, 0.2), 26, {
			normal = Enum.NormalId.Front,
			area = V(r, 2.4, 1),
			spread = 5,
			speed = { r * 4.6, r * 5.8 },
			drag = 3.2,
			life = { 0.24, 0.36 },
			sizeSeq = ns(0, 2.6, 0.4, 3.8, 1, 4.4),
			alphaSeq = ns(0, 0, 0.7, 0.15, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -60, 60 },
			emission = 0,
		})
	end
	if ctx.simple then
		return
	end
	for _, s in { -1, 1 } do
		local out = Fx.look(ctx):Cross(UP) * s
		local from = g + out * r * 0.8 + UP * 2
		Fx.spray(ctx, CFrame.lookAt(from, from - out), "leafOne", c.LEAF, 34, {
			normal = Enum.NormalId.Front,
			area = V(r * 1.7, 3, r * 0.4),
			spread = 14,
			speed = { r * 2.6, r * 4.6 },
			drag = 3,
			life = { 0.35, 0.6 },
			size = { 1.5, 1.1 },
			alpha = { 0, 0.4 },
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.15,
		})
	end
end

pieces.drive_clash = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	SgKit.after(PULL, function()
		Fx.pop(ctx, g + UP * 2.4, "hitStar", c.HOT:Lerp(PALE, 0.5), 9, 0.1)
		Fx.light(ctx, g + UP * 4, c.HOT, r * 1.8, 1.8, 0.4)
		SgKit.disc(g, "cracks", r * 0.5, RUT, { seconds = 1.7, from = 0.4, grow = 0.08, fadeIn = 0.02, alpha = 0.1 })
		-- up
		Fx.spray(ctx, CFrame.new(g + UP * 0.6), "smoke", PUFF, 46, {
			area = V(3.4, 0.6, 3.4),
			spread = 9,
			speed = { 10, 54 },
			drag = 3.6,
			life = { 0.6, 1 },
			sizeSeq = ns(0, 2.4, 0.3, 5, 1, 6.4),
			alphaSeq = ns(0, 0, 0.45, 0.25, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -50, 50 },
			accel = V(0, -8, 0),
			emission = 0,
		})
		Fx.spray(ctx, CFrame.new(g + UP * 1), "leafOne", c.LEAF, 46, {
			area = V(3, 0.6, 3),
			spread = 30,
			speed = { 22, 50 },
			drag = 2.8,
			life = { 1, 1.7 },
			size = { 1.5, 1.1 },
			alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
			accel = V(0, -16, 0),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0.15,
		})
		-- and back out over the grass to the true edge
		Fx.ring(ctx, g + UP * 0.7, "smoke", PUFF, 32, r * 3.4, {
			drag = 3,
			spread = 3,
			life = { 0.4, 0.6 },
			sizeSeq = ns(0, 1.4, 0.5, 2.8, 1, 3.4),
			alphaSeq = ns(0, 0.15, 0.5, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
	end)
end

pieces.drive_ruts = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	-- (after the arrows' streaks are gone: no more than eight beams at once)
	SgKit.after(PULL + 0.02, function()
		for i = 1, if ctx.simple then 2 else 3 do
			local a = i * math.pi * 2 / 3 + 0.6
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", RUT, {
				core = true,
				width = 0.25,
				width1 = 1,
				seconds = 1.9,
				hold = 0.5,
				alpha = 0.2,
				emission = 0,
				brightness = 1,
				path = {
					fn = function(u: number): Vector3?
						local d = r * 0.92 * (1 - u) + 1.4 * u
						return SgKit.ground(g + V(math.cos(a) * d, 0, math.sin(a) * d)) + UP * 0.12
					end,
					u0 = 0,
					u1 = 1,
					grow = 0.1,
				},
			})
		end
	end)
	SgKit.after(PULL + 0.45, function()
		Fx.spray(ctx, g + UP * 7, "leafOne", c.LEAF, 26, {
			area = V(r * 1.6, 2, r * 1.6),
			dir = -UP,
			spread = 30,
			speed = { 1, 4 },
			accel = V(0, -5, 0),
			life = { 1, 1.6 },
			size = { 1.3, 1 },
			alphaSeq = ns(0, 1, 0.15, 0, 0.75, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
			emission = 0.1,
		})
	end)
end

return { pieces = pieces }
