--!strict
-- Blinding Light's pieces (Data/SkillFx/blindingLight). The motion: 0.12-0.20 the light is hidden behind the right hip, at
-- the hit (0.30) the weapon is whipped round the right side while the Cleric covers his own eyes.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local pieces: { [string]: Fx.Piece } = {}

local OPEN = 0.08 -- seconds the fan opens, right to left
local WARM = c.HOLY_PALE:Lerp(c.HOLY_CREAM, 0.45)
-- how far each blade reaches (a share of the radius), uneven on purpose
local LONG = { 1, 0.86, 1, 0.9, 1, 0.84, 1, 0.9 }

pieces.blindingLight_hide = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	local live = math.max(0.08, ctx.seconds - 0.06)
	Fx.stream(ctx, tip, "glow", c.HOLY, 45, live - 0.04, {
		speed = { 0, 0.2 },
		life = { 0.08, 0.12 },
		size = { 1.8, 1.2 },
		alpha = { 0.45, 1 },
		locked = true,
		emission = 0.5,
	})
	-- the light is sucked into the hiding place
	Fx.gather(ctx, tip, "spark", c.HOLY_PALE, 4.5, 60, live * 0.7, {
		life = { 0.12, 0.2 },
		size = { 1.6, 0.4 },
		parallel = true,
		emission = 0.6,
	})
end

-- Where the light is bared: the weapon's head, at least the height of the chest.
local function source(ctx: Fx.Ctx): Vector3
	local body = Fx.body(ctx)
	local tip = SgKit.point(ctx.caster, "tip") or (body * CFrame.new(1.5, 1, -1)).Position
	return V(tip.X, math.max(tip.Y, body.Position.Y + 0.6), tip.Z)
end

pieces.blindingLight_bare = function(ctx: Fx.Ctx)
	local at = source(ctx)
	Fx.pop(ctx, at, "rays", c.HOLY_CREAM, 14, 0.11, { emission = 0.8 })
	Fx.spray(ctx, at, "glow", WARM, 1, {
		speed = { 0, 0 },
		life = { 0.34, 0.34 },
		sizeSeq = ns(0, 3.5, 0.2, 6, 1, 2.5),
		alphaSeq = ns(0, 0.1, 0.4, 0.35, 1, 1),
		exact = true,
		emission = 0.7,
	})
	Fx.light(ctx, at + Fx.look(ctx) * 3, c.HOLY_CREAM, 30, 2.6, 0.45)
end

pieces.blindingLight_fan = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local at = source(ctx)
	local g = SgKit.ground(frame.Position)
	local floor = frame.Rotation + g
	local n = if ctx.simple then 3 elseif angle > 130 then 8 else 5
	local step = angle / n
	local wide = 2 * r * math.tan(math.rad(math.min(step, 60) / 2)) * 0.9
	for i = 1, n do
		-- + is left: the first blade is the right one
		local deg = -angle / 2 + (i - 0.5) * step
		local far = floor:PointToWorldSpace(Fx.polar(deg, r * LONG[(i - 1) % #LONG + 1], 0.5))
		SgKit.after((i - 1) / n * OPEN, function()
			SgKit.beam(at, far, "trailSoft", if i % 2 == 0 then c.HOLY_PALE else WARM, {
				core = true,
				width = 0.25,
				width1 = wide * LONG[(i + 2) % #LONG + 1],
				seconds = 0.5,
				hold = 0.25,
				alpha = 0.28,
				emission = 0.5,
				brightness = 1.15,
			})
		end)
	end
	-- three more stand up out of the fan: the glare over the heads
	for i = 1, if ctx.simple or n == 8 then 0 else 3 do
		local top = floor:PointToWorldSpace(Fx.polar((2 - i) * angle * 0.34, r * 0.72, if i == 2 then 11 else 8.5))
		SgKit.after((3 - i) / 3 * OPEN, function()
			SgKit.beam(at, top, "trailSoft", c.HOLY_CREAM, {
				core = true,
				width = 1.3,
				width1 = 0.08,
				seconds = 0.4,
				hold = 0.25,
				alpha = 0.3,
				emission = 0.6,
				brightness = 1.15,
			})
		end)
	end
	-- the ends of the blades: long sparks dying at the true edge
	Fx.spray(ctx, frame, "spark", WARM, 26, {
		normal = Enum.NormalId.Front,
		yawSpread = angle / 2,
		spread = 3,
		drag = 3,
		speed = { r * 3.6, r * 4.1 },
		life = { 0.3, 0.42 },
		sizeSeq = ns(0, 1.5, 0.4, 4, 1, 1.4),
		parallel = true,
		squash = -0.3,
		emission = 0.7,
	})
	Fx.spray(ctx, CFrame.new(0, -1.9, 0) * frame, "smoke", c.DUST:Lerp(WARM, 0.5), 20, {
		normal = Enum.NormalId.Front,
		yawSpread = angle / 2,
		spread = 4,
		drag = 4,
		speed = { r * 2.6, r * 4.4 },
		life = { 0.45, 0.75 },
		sizeSeq = ns(0, 1, 1, 3),
		alphaSeq = ns(0, 0.4, 0.5, 0.55, 1, 1),
		rot = { 0, 360 },
		emission = 0.25,
	})
	SgKit.disc(floor:PointToWorldSpace(V(0, 0, -r * 0.55)), "glow", r * 0.95, WARM, {
		seconds = 0.9,
		from = 0.5,
		grow = 0.12,
		fadeIn = 0.02,
		alpha = 0.25,
	})
end

pieces.blindingLight_afterimage = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local g = SgKit.ground(frame.Position)
	local floor = frame.Rotation + g
	local function within(up: number): CFrame
		local deg = SgKit.rng:NextNumber(-0.42, 0.42) * angle
		return CFrame.new(floor:PointToWorldSpace(Fx.polar(deg, r * SgKit.rng:NextNumber(0.4, 0.95), up)))
	end
	SgKit.after(OPEN, function()
		-- level bars at the height of the eyes, the violet the eye keeps after a pale flash
		for i, tint in { WARM, c.STORM_VIOLET } do
			SgKit.after((i - 1) * 0.12, function()
				Fx.stream(
					ctx,
					function(): CFrame?
						return within(SgKit.rng:NextNumber(3.6, 5.4))
					end,
					"spark",
					tint,
					60,
					0.16,
					{
						speed = { 0, 0.3 },
						life = { 0.8, 1.2 },
						sizeSeq = ns(0, 3.4, 0.2, 4.2, 1, 3),
						alphaSeq = ns(0, 0.2, 0.3, 0.35, 0.6, 0.75, 0.7, 0.45, 1, 1),
						rot = { 88, 92 },
						emission = 0.5,
						exact = not ctx.simple,
					}
				)
			end)
		end
		Fx.stream(
			ctx,
			function(): CFrame?
				return within(SgKit.rng:NextNumber(0.5, 5))
			end,
			"glow",
			c.HOLY_PALE,
			70,
			0.35,
			{
				speed = { 0.5, 2.5 },
				life = { 0.6, 1.1 },
				size = { 0.7, 0.1 },
				alpha = { 0.05, 1 },
				accel = V(0, -2, 0),
			}
		)
	end)
end

return { pieces = pieces }
