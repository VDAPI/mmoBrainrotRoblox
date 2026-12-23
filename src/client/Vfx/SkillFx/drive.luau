--!strict
-- The Drive's pieces (Data/SkillFx/drive). The motion: a dip (0.09), tall on one leg with the bow going up (0.31), the
-- release at 0.38 (the hit), the right foot stamped down and both arms flung wide (0.46), the arms closing and hauling in to
-- the belt (0.63-0.71). The server pulls everyone in and deals the damage 0.22 s after the event: the wall takes that long.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Library = require(script.Parent.Parent.Library)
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
	local look = Fx.look(ctx)
	local side = look:Cross(UP)
	local g = SgKit.ground(aim)
	local r = ctx.radius
	Fx.pop(ctx, at + UP * 0.8, "star", PALE, 4.5, 0.09)
	local sides: { number } = if ctx.simple then { -0.95, 0.95 } else { -1, -0.45, 0.45, 1 }
	for _, s in sides do
		local far = g + side * r * s + look * r * 0.3 * (1 - math.abs(s)) + UP * 13
		SgKit.ribbon(
			function(u: number): Vector3?
				return at:Lerp(far, u) + UP * 5 * math.sin(math.pi * u)
			end,
			0.12,
			PALE,
			{
				beams = 1,
				band = 0.1,
				width = 0.55,
				life = 0.12,
				to = c.LEAF,
				emission = 0.4,
				brightness = 1.2,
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
	local rows = if ctx.simple then 4 else 8
	local landed = g
	for i = 1, rows do
		-- from the Hunter's side round to the far one, both ways at once
		local deg = 180 - (i - 0.5) / rows * 180
		local fall = 0.09
		SgKit.after((i - 1) / rows * 0.13, function()
			for _, s in { -1, 1 } do
				local foot = SgKit.ground(base:PointToWorldSpace(Fx.polar(deg * s, r)))
				local out = (foot - g).Unit
				Library.projectile(foot + UP * 16 + out * 5, foot + UP * 1.5, "arrow", PALE, {
					time = fall,
					size = 1.9,
					simple = true,
					stick = 1.7,
				})
				landed = foot
			end
		end)
	end
	-- one emitter jumping along the edge with the arrows
	local n = 0
	SgKit.after(0.08, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				n += 1
				local d = landed - g
				-- (its twin on the other side of the shot's line)
				local foot = if n % 2 == 0 then landed else g + look * 2 * d:Dot(look) - d
				return CFrame.new(foot + UP * 0.4)
			end,
			"debris",
			c.WOOD:Lerp(c.DUST, 0.5),
			160,
			0.15,
			{
				spread = 35,
				speed = { 8, 18 },
				life = { 0.35, 0.6 },
				size = { 1, 0.6 },
				accel = V(0, -45, 0),
				rot = { 0, 360 },
				emission = 0,
			}
		)
	end)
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
