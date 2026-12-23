--!strict
-- Draw a Bead's pieces (Data/SkillFx/drawBead). The motion: the weapon's nose on the ground before the prey (0.125), lifted up
-- its legs to the heart (0.25, the hit); then no shot: he sinks behind the weapon, follows the prey (0.45-0.77), breathes out
-- and lowers it (0.83).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local AMBER = Color3.fromHex("#FFB640")
local GILT = Color3.fromHex("#FFE3A0")
local BURNT = Color3.fromHex("#D9791E")
local SHUT = 0.34 -- seconds the iris takes to close
local BREATH = 0.54 -- after the hit he breathes out
local PUPIL = 1.4 -- studs: the ring round the heart when the iris is shut

-- The prey's heart now; the point aimed at once it is gone (a preview has none).
local function heart(ctx: Fx.Ctx): () -> Vector3?
	local target = ctx.target
	local spare = ctx.aim or ctx.at
	return function(): Vector3?
		if target then
			return if target.Parent then SgKit.centre(target) + UP * 0.6 else nil
		end
		return spare
	end
end

pieces.drawBead_climb = function(ctx: Fx.Ctx)
	local goal = heart(ctx)
	local rise = 0.13
	Fx.beat(ctx, rise, function()
		local climbed = 0
		SgKit.over(rise, function(u: number): boolean?
			climbed = u
			return nil
		end)
		local function spots(): (Vector3?, Vector3?)
			local h = goal()
			if not h or Fx.cut(ctx) then
				return nil, nil
			end
			local g = SgKit.ground(h) + UP * 0.2
			local eye = Fx.look(ctx) * -1.2
			return g + eye, g:Lerp(h, climbed) + eye
		end
		SgKit.beam(Vector3.zero, UP, "trailSoft", AMBER, {
			core = true,
			width = 0.1,
			width1 = 0.6,
			seconds = rise + 0.2,
			hold = 0.5,
			emission = 0.7,
			follow = spots,
		})
		local function bead(): CFrame?
			local _, p = spots()
			return if p then CFrame.new(p) else nil
		end
		Fx.stream(ctx, bead, "glow", GILT, 90, rise, {
			speed = { 0, 0 },
			life = { 0.06, 0.09 },
			size = { 2.8, 2 },
			alpha = { 0.1, 0.6 },
			emission = 0.6,
		})
		Fx.stream(ctx, bead, "spark", AMBER, 130, rise, {
			spread = 180,
			speed = { 3, 9 },
			life = { 0.2, 0.4 },
			size = { 1, 0.2 },
			accel = V(0, -14, 0),
		})
		-- barely there: the line from the weapon follows the bead
		local tip = Fx.point(ctx, "tip")
		SgKit.beam(Vector3.zero, UP, "trailSoft", AMBER, {
			core = true,
			width = 0.1,
			width1 = 0.2,
			seconds = rise,
			hold = 1,
			alpha = 0.55,
			emission = 0.6,
			follow = function(): (Vector3?, Vector3?)
				local _, p = spots()
				return tip(), p
			end,
		})
	end)
end

pieces.drawBead_mark = function(ctx: Fx.Ctx)
	local goal = heart(ctx)
	local at = goal()
	if not at then
		return
	end
	local near = at - Fx.look(ctx) * 1.4
	-- one glint: a round point and seven uneven rays round it (an odd number: never a cross)
	Fx.pop(ctx, near, "glow", c.HOT, 2.4, 0.07, { emission = 1 })
	Fx.spray(ctx, CFrame.lookAt(near, near + UP, Fx.look(ctx) * -1), "spark", c.HOT, 7, {
		normal = Enum.NormalId.Front,
		yawSpread = 180,
		spread = 7,
		speed = { 14, 44 },
		life = { 0.05, 0.06 },
		size = { 2.4, 1.6 },
		alpha = { 0, 0.4 },
		parallel = true,
		squash = -0.3,
		exact = true,
		zOffset = 1,
	})
	Fx.light(ctx, near, AMBER, 14, 1.6, 0.4)
	local tip = SgKit.follow(ctx.caster, "tip")
	local clock = 0
	SgKit.over(BREATH, function(_u: number, t: number): boolean?
		clock = t
		return nil
	end)
	-- the line draws tight and is held on the prey
	SgKit.beam(Vector3.zero, UP, "trailSoft", GILT, {
		core = true,
		width = 0.12,
		width1 = 0.3,
		seconds = BREATH,
		hold = 0.85,
		alpha = 0.15,
		emission = 0.7,
		follow = function(): (Vector3?, Vector3?)
			local a, b = tip(), goal()
			if not a or not b then
				return nil, nil
			end
			local hum = math.sin(clock * 90) * 0.12 * math.max(0, 1 - clock / 0.2)
			return a.Position + UP * hum, b
		end,
	})
	local function along(): CFrame?
		local a, b = tip(), goal()
		return if a and b then CFrame.new(a.Position:Lerp(b, (clock * 3.4) % 1)) else nil
	end
	Fx.stream(ctx, along, "glow", AMBER, 60, BREATH - 0.1, {
		speed = { 0, 0 },
		life = { 0.1, 0.16 },
		size = { 1.1, 0.4 },
		alpha = { 0.1, 0.8 },
	})
end

pieces.drawBead_iris = function(ctx: Fx.Ctx)
	local goal = heart(ctx)
	local first = goal()
	if not first then
		return
	end
	local wide = math.clamp((first.Y - SgKit.ground(first).Y) * 1.6, 4, 6)
	local clock = 0
	local live = BREATH + 0.28
	local n = if ctx.simple then 3 else 6
	local blades: { Beam } = {}
	-- the ring's radius now (the same course as the disc's `from` / `grow`); it lets go with the breath
	local function reach(): number
		local u = math.clamp(clock / SHUT, 0, 1)
		return PUPIL + (wide - PUPIL) * (1 - u) * (1 - u)
	end
	SgKit.over(live, function(_u: number, t: number): boolean?
		clock = t
		for _, blade in blades do
			blade.Width0 = reach() * (if ctx.simple then 0.75 else 0.6)
		end
		return nil
	end)
	local function plane(): (Vector3?, Vector3, Vector3)
		local p = goal()
		if not p then
			return nil, Vector3.xAxis, UP
		end
		local x = SgKit.viewRight(Fx.look(ctx):Cross(UP))
		local out = x:Cross(UP)
		-- (tilted a little toward a camera above)
		local y = (UP + out * (if out:Dot(Fx.look(ctx)) > 0 then 0.45 else -0.45)).Unit
		-- (still wide, it hangs higher, so that its rim clears the ground; shut, it is on the heart)
		local rim = math.max(0, reach() * 0.93 + 0.3 - (p.Y - SgKit.ground(p).Y))
		return p - Fx.look(ctx) * 1.3 + UP * rim, x, y
	end
	for i = 1, n do
		local holder = SgKit.beam(Vector3.zero, UP, "trailSoft", if i % 2 == 0 then AMBER else BURNT, {
			core = true,
			width = wide * 0.6,
			width1 = 0,
			seconds = live,
			hold = 0.7,
			alpha = 0.08,
			emission = if i % 2 == 0 then 0.45 else 0.2,
			brightness = 1.2,
			segments = 18,
			path = {
				fn = function(u: number): Vector3?
					local p, x, y = plane()
					if not p then
						return nil
					end
					local r = reach()
					local shut = (wide - r) / (wide - PUPIL)
					-- a blade: its broad root lies inside the ring, its point sweeps round the hole that is left
					local a = (i / n) * math.pi * 2 - shut * 2.4 - clock * 0.3 + u * u * 1.5
					local d = r * (0.88 - (0.34 + 0.2 * shut) * math.sin(u * math.pi / 2))
					return p + x * math.cos(a) * d + y * math.sin(a) * d
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
		local blade = if holder then holder:FindFirstChildWhichIsA("Beam") else nil
		if blade then
			table.insert(blades, blade)
		end
	end
	SgKit.standDisc(
		function(): Vector3?
			return (plane())
		end,
		"ring",
		PUPIL,
		GILT,
		{
			normal = function(): Vector3?
				local _, x, y = plane()
				return x:Cross(y)
			end,
			seconds = live,
			from = wide / PUPIL,
			grow = SHUT / live,
			alpha = 0.1,
			hold = 0.7,
			edge = true,
		}
	)
end

pieces.drawBead_breath = function(ctx: Fx.Ctx)
	local goal = heart(ctx)
	local at = goal()
	if not at then
		return
	end
	local g = SgKit.ground(at)
	-- leaves torn up, then hanging still in the air round the prey, falling with the breath
	for i, tint in { c.LEAF, AMBER:Lerp(c.WOOD, 0.35) } do
		Fx.spray(ctx, CFrame.new(g + UP * 0.6), "leafOne", tint, 13, {
			area = V(8, 0.6, 8),
			spread = 30,
			speed = { 22, 60 },
			drag = 9,
			accel = V(0, -0.8, 0),
			life = { 0.9, 1.3 },
			size = { 1.3, 1 },
			alphaSeq = ns(0, 0, 0.7, 0.05, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -30, 30 },
			emission = if i == 1 then 0.1 else 0.3,
		})
	end
	SgKit.after(BREATH, function()
		local p = goal()
		if p then
			SgKit.disc(SgKit.ground(p), "ring", 4, AMBER, {
				seconds = 0.5,
				from = 0.4,
				grow = 0.7,
				fadeIn = 0.04,
				alpha = 0.35,
				hold = 0.3,
			})
		end
	end)
	-- the bead stays on the chest, a small steady point, until the mark is off
	local target = ctx.target
	if not target then
		return
	end
	local ends = (tonumber(ctx.data.d) or 14) -- (longer than any rank: the mark's own effect puts it out)
	SgKit.after(BREATH, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				if EffectStack.decodeSources(target:GetAttribute("EffectSources")).sighted ~= "drawBead" then
					return nil
				end
				local p = goal()
				return if p then CFrame.new(p - Fx.look(ctx) * 1.3) else nil
			end,
			"glow",
			AMBER,
			12,
			ends - BREATH,
			{
				colorSeq = Fx.cs(GILT, GILT, AMBER, 0.6),
				speed = { 0, 0 },
				life = { 0.3, 0.3 },
				sizeSeq = ns(0, 1.1, 0.5, 1.5, 1, 1.1),
				alphaSeq = ns(0, 0.6, 0.3, 0.05, 0.7, 0.05, 1, 0.8),
				emission = 0.7,
				locked = true,
				zOffset = 1,
				exact = true,
			}
		)
	end)
end

return { pieces = pieces }
