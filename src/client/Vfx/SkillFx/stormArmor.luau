--!strict
-- Storm Armor's pieces (Data/SkillFx/stormArmor). The motion: curls up round the charge (0.09-0.14), the legs shoot out (0.20), at
-- the hit (0.28) he hangs in the air thrown wide into a star until 0.37 and lands in a wide squat at 0.53.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local KIND = "stormArmor" -- the effect it shows

-- True until the shield is gone: its effect was on the caster and is there no longer (broken, dispelled, run out).
local function lasting(ctx: Fx.Ctx): () -> boolean
	local seen = false
	return function(): boolean
		local model = ctx.caster
		if not model or not model.Parent then
			return false
		end
		local raw = model:GetAttribute("Effects")
		local on = type(raw) == "string" and string.find(raw, KIND, 1, true) ~= nil
		seen = seen or on
		return on or not seen
	end
end

local rng = SgKit.rng
local LAND = 0.25 -- seconds from the hit to the landing
local BEAT = 0.19 -- between two leaps of the lasting arcs
local ARC = 0.24 -- how long one is seen
local BOLT = c.STORM_VIOLET:Lerp(c.STORM_DEEP, 0.3)

-- A jagged line of light from a to b (`width` is the image's: the line in it is a tenth); `double`: a wider, darker one
-- behind it.
local function flash(a: Vector3, b: Vector3, width: number, seconds: number, double: boolean?)
	for k = 1, if double then 2 else 1 do
		SgKit.beam(a, b, "beamLightning", if k == 1 then BOLT:Lerp(c.STORM_WHITE, 0.4) else c.STORM_DEEP, {
			width = width * (if k == 1 then 1 else 1.7),
			width1 = width * 0.6,
			seconds = seconds,
			hold = 0.7,
			brightness = if k == 1 then 2 else 1.4,
			curve0 = rng:NextNumber(-1, 1),
			curve1 = rng:NextNumber(-1, 1),
		})
	end
end

pieces.stormArmor_knot = function(ctx: Fx.Ctx)
	local chest = Fx.follow(ctx, "chest")
	Fx.gather(ctx, chest, "spark", c.STORM_VIOLET, 4.2, 90, ctx.seconds - 0.08, {
		life = { 0.12, 0.2 },
		size = { 1.1, 0.3 },
		parallel = true,
		squash = -0.5,
	})
	SgKit.after(0.08, function()
		Fx.stream(ctx, chest, "hitStar", c.STORM_VIOLET, 40, ctx.seconds - 0.14, {
			speed = { 0, 0.5 },
			life = { 0.06, 0.1 },
			size = { 1.6, 2.8 },
			alpha = { 0.1, 0.8 },
			rot = { 0, 360 },
			locked = true,
			emission = 0.7,
		})
	end)
	-- it strains against his arms, faster and faster; dark for the last moment
	for _, t in { 0.08, 0.15, 0.2 } do
		SgKit.after(t, function()
			local at = chest()
			if not at then
				return
			end
			for _ = 1, if ctx.simple then 1 else 2 do
				local a = rng:NextNumber(0, math.pi * 2)
				local out = V(math.cos(a), rng:NextNumber(-0.7, 0.9), math.sin(a))
				flash(at.Position + out * 0.3, at.Position + out * 3.2, 2.6, 0.06)
			end
		end)
	end
end

pieces.stormArmor_burst = function(ctx: Fx.Ctx)
	local chest = SgKit.point(ctx.caster, "chest")
	if not chest then
		return
	end
	Fx.pop(ctx, chest, "hitStar", c.STORM_WHITE, 8, 0.09, { emission = 0.8 })
	Fx.light(ctx, chest, ctx.color, 22, 2.3, 0.45)
	Fx.spray(ctx, chest, "spark", c.STORM_VIOLET, 24, {
		speed = { 16, 32 },
		drag = 3,
		life = { 0.25, 0.5 },
		size = { 1.3, 0.2 },
		to = c.STORM_DEEP,
		parallel = true,
		squash = -0.6,
		accel = V(0, -20, 0),
	})
end

-- What stays of the storm: every moment an arc round the body and one from a fist to the ground.
local function leaps(ctx: Fx.Ctx, live: number)
	local on = lasting(ctx)
	local l, r = SgKit.follow(ctx.caster, "l"), SgKit.follow(ctx.caster, "r")
	local chest = SgKit.follow(ctx.caster, "chest")
	-- one leap: round the body, or from a fist to the ground
	local count = 0
	local function leap()
		local at = if on() then chest() else nil
		if not at then
			return
		end
		count += 1
		local p = at.Position
		local a = rng:NextNumber(0, math.pi * 2)
		local dir = if count % 2 == 0 then 1 else -1
		local h = rng:NextNumber(-1.4, 1.4)

		-- a jagged line bent round him from one side to the other
		local b = a + dir * math.rad(135)
		local from = p + V(math.cos(a) * 2.4, h, math.sin(a) * 2.4)
		local to = p + V(math.cos(b) * 2.4, h + rng:NextNumber(-1.6, 1.6), math.sin(b) * 2.4)
		local mid = p + V(math.cos((a + b) / 2) * 2.8, h, math.sin((a + b) / 2) * 2.8)
		flash(from, mid, 3, ARC)
		flash(mid, to, 2.6, ARC)
		do
			local fist = (if count % 2 == 0 then l() else r())
			if fist then
				local out = V(fist.Position.X - p.X, 0, fist.Position.Z - p.Z)
				out = if out.Magnitude > 0.1 then out.Unit else Fx.look(ctx)
				local g = SgKit.ground(p)
				flash(fist.Position, g + out * rng:NextNumber(3.4, 4.8) + UP * 0.2, 3.4, ARC)
			end
		end
	end
	local due = 0
	SgKit.over(live - 0.1, function(_u: number, t: number): boolean?
		if t >= due then
			due = t + BEAT * rng:NextNumber(0.8, 1.35) * (if ctx.simple then 1.6 else 1)
			leap()
		end
		return on()
	end)
end

pieces.stormArmor_star = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	-- out through the limbs, wherever they are in that frame, and on past them
	local function star(width: number, past: number, first: boolean)
		local chest = SgKit.point(ctx.caster, "chest")
		local feet = Fx.feetOf(ctx)
		if not chest then
			return
		end
		local ends = {
			SgKit.point(ctx.caster, "l") or chest,
			SgKit.point(ctx.caster, "r") or chest,
			feet - body.RightVector * 1.6 + UP * 1.2,
			feet + body.RightVector * 1.6 + UP * 1.2,
		}
		for i, to in ends do
			if ctx.simple and i > 2 and not first then
				continue
			end
			local way = to - chest
			way = V(way.X, way.Y * 0.8, way.Z) + body.RightVector * (if i % 2 == 1 then -1 else 1) * 0.9
			local tip = to + way.Unit * past
			if i > 2 then
				tip = V(tip.X, feet.Y + 0.4, tip.Z)
			end
			flash(chest, tip, width, if first then 0.13 else 0.09, not ctx.simple)
		end
	end
	star(5, 4, true)
	SgKit.after(0.15, function()
		star(4, 3, false)
	end)
	-- the landing: it runs away over the ground
	SgKit.after(LAND, function()
		local g = Fx.feetOf(ctx)
		local turn = rng:NextNumber(0, math.pi)
		for i = 1, if ctx.simple then 2 else 4 do
			local a = turn + i * math.pi / 2 + rng:NextNumber(-0.3, 0.3)
			local out = V(math.cos(a), 0, math.sin(a))
			flash(g + out * 0.4 + UP * 0.5, g + out * rng:NextNumber(6, 7.5) + UP * 0.4, 5, 0.17, true)
		end
		SgKit.disc(g, "cracks", 5, c.STORM_DEEP, {
			seconds = 1.2,
			from = 0.5,
			grow = 0.06,
			fadeIn = 0.02,
			alpha = 0.1,
			hold = 0.35,
		})
		Fx.ring(ctx, g + UP * 0.5, "smoke", c.DUST:Lerp(c.STORM_VIOLET, 0.25), 16, 13, {
			life = { 0.5, 0.8 },
			sizeSeq = ns(0, 1, 1, 2.6),
			alphaSeq = ns(0, 0.35, 0.5, 0.55, 1, 1),
			drag = 4.5,
			rot = { 0, 360 },
			emission = 0.05,
		})
		Fx.ring(ctx, g + UP * 0.6, "hitStar", c.STORM_VIOLET, 9, 15, {
			life = { 0.25, 0.7 },
			size = { 1.3, 0.2 },
			drag = 3,
			rot = { 0, 360 },
			spread = 14,
		})
	end)
	SgKit.after(0.44, function()
		leaps(ctx, math.max(1, ctx.seconds) - 0.5)
	end)
end

pieces.stormArmor_live = function(ctx: Fx.Ctx)
	local on = lasting(ctx)
	local live = math.max(1, ctx.seconds) - 0.5
	local l, r = SgKit.follow(ctx.caster, "l"), SgKit.follow(ctx.caster, "r")
	local chest = SgKit.follow(ctx.caster, "chest")
	SgKit.after(0.44, function()
		local n = 0
		-- the fists smoulder
		Fx.stream(
			ctx,
			function(): CFrame?
				n += 1
				return if on() then (if n % 2 == 0 then l() else r()) else nil
			end,
			"hitStar",
			c.STORM_VIOLET,
			30,
			live,
			{
				speed = { 0, 0.5 },
				life = { 0.1, 0.18 },
				size = { 2.8, 1.2 },
				alpha = { 0.1, 0.7 },
				rot = { 0, 360 },
				to = c.STORM_DEEP,
				emission = 0.7,
			}
		)
		Fx.stream(
			ctx,
			function(): CFrame?
				return if on() then chest() else nil
			end,
			"spark",
			c.STORM_VIOLET,
			14,
			live,
			{
				shape = "cylinder",
				surface = true,
				area = V(4, 5, 4),
				speed = { 3, 8 },
				life = { 0.18, 0.35 },
				size = { 1.1, 0.2 },
				to = c.STORM_DEEP,
				parallel = true,
				squash = -0.4,
			}
		)
		-- the ground under him never goes quiet
		SgKit.disc(Vector3.zero, "cracks", 3.8, c.STORM_VIOLET, {
			seconds = live,
			fadeIn = 0.3,
			alpha = 0.3,
			hold = 0.96,
			follow = function(): Vector3?
				local f = if on() then chest() else nil
				return if f then f.Position else UP * -500
			end,
		})
	end)
end

return { pieces = pieces }
