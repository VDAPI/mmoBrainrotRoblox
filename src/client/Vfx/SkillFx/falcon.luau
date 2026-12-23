--!strict
-- Falcon's pieces (Data/SkillFx/falcon). The motion: the bird low in the RIGHT hand by the front shin, the face at it
-- (0.17-0.24); the hand scoops up beside the body and at 0.35 (the hit) stands open in the sky, hangs there (0.42); then the
-- hand shades the eyes (0.57-0.70). The bird itself is the shared `falcon` (Vfx/Library), as in Dive.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local AMBER = Color3.fromHex("#F0B24A")
local GOLDEN = Color3.fromHex("#FFE2A0")
local AIR = c.WIND:Lerp(GOLDEN, 0.25)
local HONEY = Color3.fromHex("#FFCF78")
local PUFF = c.DUST:Lerp(GOLDEN, 0.35)
local SHADE = Color3.fromHex("#141810")
local BEAT = 0.2 -- seconds of the downstroke
local LIFT = 0.32 -- when the wings fold and go up
local GONE = 0.58

pieces.falcon_perch = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "r")
	local live = math.max(0.05, ctx.seconds - 0.12)
	Fx.gather(ctx, hand, "feather", GOLDEN, 4, 42, live, {
		life = { 0.2, 0.3 },
		size = { 1.7, 0.8 },
		rot = { 0, 360 },
		rotSpeed = { -200, 200 },
		emission = 0.25,
	})
	Fx.stream(ctx, hand, "glow", AMBER, 40, live, {
		speed = { 0, 0 },
		life = { 0.1, 0.14 },
		size = { 2.2, 3.2 },
		alpha = { 0.35, 0.9 },
		emission = 0.4,
	})
	SgKit.after(0.1, function()
		local at = hand()
		if at then
			Fx.light(ctx, at.Position, AMBER, 11, 1.3, 0.25)
		end
	end)
	-- the wake of the scooping hand
	Fx.course(ctx, 0.11, function(path)
		SgKit.ribbon(path, 0.05, AMBER, {
			beams = 2,
			band = 0.1,
			width = 1.1,
			life = 0.1,
			to = c.GOLD_DEEP,
			emission = 0.45,
			brightness = 1.2,
			pre = 0.045,
			simple = ctx.simple,
		})
	end, "r")
end

pieces.falcon_loose = function(ctx: Fx.Ctx)
	local palm = SgKit.point(ctx.caster, "r")
	if not palm then
		return
	end
	local g = Fx.feetOf(ctx)
	Fx.pop(ctx, palm + UP * 0.8, "rays", GOLDEN, 9, 0.1)
	Fx.pop(ctx, palm + UP * 0.8, "glow", AMBER, 7, 0.22, { emission = 0.4 })
	Fx.light(ctx, palm, AMBER, 22, 2, 0.4)
	-- the downstroke hits the ground
	SgKit.after(0.09, function()
		SgKit.disc(
			g,
			"dustRing",
			7.5,
			AIR,
			{ seconds = 0.5, from = 0.2, grow = 0.6, fadeIn = 0.02, alpha = 0.2, hold = 0.35 }
		)
		Fx.ring(ctx, g + UP * 0.5, "smoke", PUFF, 28, 34, {
			drag = 4,
			life = { 0.45, 0.8 },
			sizeSeq = ns(0, 1.1, 0.35, 2.6, 1, 3.6),
			alphaSeq = ns(0, 0.15, 0.4, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.ring(ctx, g + UP * 0.5, "leafOne", c.LEAF, 22, 30, {
			drag = 3.5,
			spread = 16,
			accel = V(0, -8, 0),
			life = { 0.6, 1.1 },
			size = { 1.2, 0.8 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
		})
	end)
	Fx.spray(ctx, palm, "spark", GOLDEN, 18, {
		dir = UP,
		spread = 24,
		speed = { 26, 50 },
		drag = 4,
		life = { 0.25, 0.45 },
		size = { 2.4, 0.5 },
		parallel = true,
		squash = -0.4,
	})
end

pieces.falcon_wings = function(ctx: Fx.Ctx)
	local caster = ctx.caster
	local palm = SgKit.point(caster, "r")
	if not palm then
		return
	end
	local side = SgKit.viewRight(Fx.look(ctx):Cross(UP))
	local ahead = Fx.look(ctx)
	local clock = 0
	local sheets: { { beam: Beam, wide: number } } = {}
	SgKit.over(GONE - 0.02, function(_u: number, t: number): boolean?
		clock = t
		-- (folding, the pinions close like a fan: no broad root is left standing)
		local fold = math.clamp((t - LIFT) / 0.1, 0, 1)
		for _, sheet in sheets do
			sheet.beam.Width0 = sheet.wide * (1 - 0.88 * fold)
			sheet.beam.Width1 = 0.12 + 0.5 * fold
		end
		return nil
	end)
	-- (reach, height at the tip, droop back, width)
	local pinions = { { 10, 4.4, 0, 1.9 }, { 9.2, 1.9, 0.5, 2.1 }, { 7.4, -0.3, 1, 2 }, { 5, -1.8, 1.4, 1.7 } }
	for _, s in { -1, 1 } do
		for i, p in pinions do
			if ctx.simple and i % 2 == 0 then
				continue
			end
			local curve = SgKit.curve({
				V(0.15, 0, 0),
				V(p[1] * 0.32, 1.5 + p[2] * 0.62, p[3] * 0.3),
				V(p[1] * 0.7, 1.4 + p[2] * 1.02, p[3] * 0.7),
				V(p[1], p[2], p[3]),
			})
			local holder = SgKit.beam(
				Vector3.zero,
				UP,
				"trailSoft",
				if i == 1 then AMBER elseif i == 2 then HONEY else AIR:Lerp(HONEY, 0.35),
				{
					core = true,
					width = p[4],
					width1 = 0.12,
					seconds = GONE,
					hold = 0.6,
					alpha = if i <= 2 then 0.05 else 0.25,
					emission = 0.4,
					brightness = 1.2,
					segments = 18,
					path = {
						fn = function(u: number): Vector3?
							local q = curve(u)
							-- they stand high, strike down past the level, fold and shoot up
							local beat = math.clamp(clock / BEAT, 0, 1)
							local tilt = math.rad(40 - 50 * beat * beat * (3 - 2 * beat))
							local up = math.clamp((clock - LIFT) / (GONE - LIFT), 0, 1)
							local lift = 1.4 + 1.2 * math.sin(beat * math.pi / 2) + 15 * up * up
							local a = tilt * (q.X / 9)
							local spread =
								V(q.X * math.cos(a) - q.Y * math.sin(a) * 0.3, q.Y + q.X * math.sin(a) * 1.25, q.Z)
							-- folded: one long drop, the tips trailing under it
							local shut = V(0.5 + 0.09 * i * u, 0.5 - q.X * 0.95, 0)
							local p1 = spread:Lerp(shut, math.min(1, up * 1.8))
							return palm + side * s * p1.X + UP * (p1.Y + lift) - ahead * p1.Z
						end,
						u0 = 0,
						u1 = 1,
						grow = 0.05,
					},
				}
			)
			local beam = if holder then holder:FindFirstChildWhichIsA("Beam") else nil
			if beam then
				table.insert(sheets, { beam = beam, wide = p[4] })
			end
		end
	end
	SgKit.after(BEAT * 0.5, function()
		-- shaken out of the wings by the stroke
		Fx.spray(ctx, CFrame.new(palm + UP * 3), "feather", GOLDEN, 18, {
			area = V(13, 2, 3),
			normal = Enum.NormalId.Bottom,
			spread = 50,
			speed = { 8, 20 },
			drag = 4,
			accel = V(0, -3, 0),
			life = { 0.9, 1.5 },
			size = { 1.9, 1.4 },
			alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -160, 160 },
			emission = 0.2,
		})
	end)
end

pieces.falcon_molt = function(ctx: Fx.Ctx)
	local palm = SgKit.point(ctx.caster, "r")
	if not palm then
		return
	end
	local g = Fx.feetOf(ctx)
	local ahead = Fx.look(ctx)
	SgKit.after(LIFT, function()
		local up = 0
		SgKit.over(0.25, function(u: number): boolean?
			up = u
			return nil
		end)
		-- the streak of the bird going up, turning
		Fx.stream(
			ctx,
			function(): CFrame?
				local a = up * 5
				return CFrame.new(palm + UP * (2 + 15 * up) + V(math.cos(a), 0, math.sin(a)) * 1.4)
			end,
			"glow",
			AMBER,
			130,
			0.25,
			{
				speed = { 0, 1 },
				life = { 0.18, 0.32 },
				size = { 1.9, 0.4 },
				alpha = { 0.1, 0.9 },
				emission = 0.5,
			}
		)
		Fx.spray(ctx, CFrame.new(palm + UP * 7), "feather", AIR, 14, {
			area = V(7, 3, 7),
			normal = Enum.NormalId.Bottom,
			spread = 40,
			speed = { 1, 4 },
			accel = V(0, -2.5, 0),
			life = { 1.3, 2 },
			size = { 1.7, 1.2 },
			alphaSeq = ns(0, 0.4, 0.1, 0, 0.75, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -90, 90 },
			emission = 0.15,
		})
		local slid = 0
		SgKit.over(0.6, function(u: number): boolean?
			slid = u
			return nil
		end)
		SgKit.disc(g, "glow", 3.4, SHADE, {
			seconds = 0.6,
			fadeIn = 0.08,
			alpha = 0.25,
			hold = 0.5,
			follow = function(): Vector3?
				return g + ahead * (2 + 16 * slid) + UP
			end,
		})
	end)
end

-- Where a strike comes from: the hunter's side of the prey.
local function toPrey(ctx: Fx.Ctx, at: Vector3): Vector3
	local root = SgKit.root(ctx.caster)
	local way = if root then V(at.X - root.Position.X, 0, at.Z - root.Position.Z) else Vector3.zero
	return if way.Magnitude > 1 then way.Unit else Fx.look(ctx)
end

pieces.falcon_claws = function(ctx: Fx.Ctx)
	local target = ctx.target
	local at = if target and target.Parent then SgKit.centre(target) else ctx.at
	if not at then
		return
	end
	local look = toPrey(ctx, at)
	local side = SgKit.viewRight(look:Cross(UP))
	local face = at - look * 1.5
	for i = -1, 1 do
		if ctx.simple and i ~= 0 then
			continue
		end
		local off = side * i * 1.15 + UP * i * 0.35
		local path = SgKit.curve({
			face + off + side * 2 + UP * 3.4,
			face + off + side * 0.7 + UP * 0.9 - look * 0.7,
			face + off - side * 0.9 - UP * 2.6,
		})
		SgKit.beam(Vector3.zero, UP, "trailSoft", if i == 0 then GOLDEN else AMBER, {
			core = true,
			width = 0.85,
			width1 = 0.08,
			seconds = 0.34,
			hold = 0.35,
			emission = 0.5,
			brightness = 1.25,
			path = { fn = path, u0 = 0, u1 = 1, grow = 0.06 },
		})
	end
	Fx.pop(ctx, face, "hitStar", GOLDEN, 5, 0.09)
	Fx.spray(ctx, face, "feather", GOLDEN, 9, {
		dir = UP - look * 0.6,
		spread = 60,
		speed = { 10, 22 },
		drag = 4,
		accel = V(0, -7, 0),
		life = { 0.7, 1.2 },
		size = { 1.6, 1.1 },
		alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -240, 240 },
		emission = 0.2,
	})
	Fx.sparks(
		ctx,
		face,
		AMBER,
		12,
		34,
		{ dir = -side - UP * 0.6, spread = 30, size = { 1, 0.15 }, life = { 0.2, 0.4 } }
	)
	Fx.dust(ctx, SgKit.ground(at) + UP * 0.5, PUFF, 8, 1.9, { dir = look + UP * 0.3, spread = 40 })
end

pieces.falcon_stoop = function(ctx: Fx.Ctx)
	local target = ctx.target
	local at = if target and target.Parent then SgKit.centre(target) else ctx.at
	if not at then
		return
	end
	local look = toPrey(ctx, at)
	local side = look:Cross(UP)
	local g = SgKit.ground(at) + UP * 0.3
	-- (the event is the blow: the fall is already there)
	SgKit.beam(g + UP * 18 - look * 10, g + UP * 1.5, "trailSoft", AMBER, {
		core = true,
		width = 0.1,
		width1 = 2,
		seconds = 0.3,
		hold = 0.2,
		alpha = 0.1,
		emission = 0.45,
		brightness = 1.2,
	})
	for _, s in { -1, 1 } do
		SgKit.spike(g, side * s + UP * 0.55 + look * 0.2, 6, 1.6, AIR, { grow = 0.07, seconds = 0.4, hold = 0.4 })
		Fx.dust(ctx, g + UP * 0.4, PUFF, 11, 2.4, {
			dir = side * s + UP * 0.35,
			spread = 18,
			speed = { 14, 30 },
		})
	end
	Fx.pop(ctx, g + UP * 1.4, "hitStar", GOLDEN, 6.5, 0.1)
	Fx.light(ctx, g + UP * 3, AMBER, 16, 1.8, 0.3)
	Fx.spray(ctx, g + UP * 1.2, "feather", GOLDEN, 14, {
		dir = UP,
		spread = 70,
		speed = { 12, 28 },
		drag = 4,
		accel = V(0, -7, 0),
		life = { 0.8, 1.4 },
		size = { 1.8, 1.3 },
		alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -200, 200 },
		emission = 0.2,
	})
end

return { pieces = pieces }
