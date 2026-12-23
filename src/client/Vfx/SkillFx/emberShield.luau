--!strict
-- Ember Shield's pieces (Data/SkillFx/emberShield). The motion: both feet stamp at 0.165, the left hand scoops at the ground, the
-- fire is torn up (0.225) and the forearm stands upright as a wall at the hit (0.28), pushed up over the brow until 0.35.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local KIND = "emberShield" -- the effect it shows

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

local TONGUES = 7
local REACH = 3.4 -- studs from the mage to the wall
local TALL = 8 -- of the middle tongue
local WREATH = 2.7 -- radius of the ring it sinks to

-- The place of tongue `i` (1..TONGUES) in the body's frame and its share of the full height.
local function tongueAt(i: number): (Vector3, number)
	local x = (i - (TONGUES + 1) / 2) / ((TONGUES - 1) / 2) -- -1..1
	local share = (1 - 0.42 * x * x) * (if i % 2 == 0 then 0.84 else 1)
	return Fx.polar(-x * 82, REACH), share
end

pieces.emberShield_rift = function(ctx: Fx.Ctx)
	local base = CFrame.lookAt(Fx.feetOf(ctx), Fx.feetOf(ctx) + Fx.look(ctx))
	local n = 0
	-- a line of embers opens from the middle to both ends
	local open = 0
	SgKit.over(ctx.seconds, function(u: number): boolean?
		open = u
		return nil
	end)
	local function along(): CFrame?
		if Fx.cut(ctx) then
			return nil
		end
		n += 1
		local a = (if n % 2 == 0 then 1 else -1) * (n % 7) / 6 * 100 * open
		return CFrame.new(base:PointToWorldSpace(Fx.polar(a, REACH, 0.25)))
	end
	Fx.stream(ctx, along, "fire", ctx.color, 130, ctx.seconds - 0.04, {
		colorSeq = Fx.cs(c.SPARK, ctx.color, c.FIRE_DEEP, 0.3),
		spread = 10,
		speed = { 1, 4 },
		life = { 0.14, 0.26 },
		size = { 2.6, 0.8 },
		alpha = { 0.1, 0.9 },
		rot = { -20, 20 },
		emission = 0.55,
	})
	SgKit.after(0.165, function()
		if Fx.cut(ctx) then
			return
		end
		Fx.dust(ctx, CFrame.new(base.Position + UP * 0.4), c.DUST_DARK, 14, 2, {
			shape = "cylinder",
			surface = true,
			area = V(4, 0.1, 4),
			spread = 60,
		})
		Fx.stream(ctx, along, "spark", c.SPARK, 150, 0.09, {
			spread = 16,
			speed = { 9, 17 },
			life = { 0.2, 0.36 },
			size = { 0.9, 0.2 },
			to = c.EMBER,
			parallel = true,
			squash = -0.5,
			accel = V(0, -30, 0),
		})
	end)
end

pieces.emberShield_flare = function(ctx: Fx.Ctx)
	local at = Fx.feetOf(ctx) + Fx.look(ctx) * REACH + UP * 0.9
	Fx.pop(ctx, at, "glow", c.HOT, 6.5, 0.1, { emission = 0.7 })
	Fx.light(ctx, at + UP * 1.5, ctx.color, 20, 2.2, 0.7)
end

pieces.emberShield_palisade = function(ctx: Fx.Ctx)
	local feet = Fx.feetOf(ctx)
	local base = CFrame.lookAt(feet, feet + Fx.look(ctx))
	-- a wall of tongues: the emitter goes from one place to the next, the particles are as tall as their tongue
	local function row(
		key: string,
		color: ColorSequence,
		back: number,
		seconds: number,
		rate: number,
		tall: number,
		alpha: number,
		emission: number,
		life: { number }
	)
		local n = 0
		Fx.stream(
			ctx,
			function(): CFrame?
				n += 1
				local p, share = tongueAt((n * 3) % TONGUES + 1)
				return CFrame.new(base:PointToWorldSpace(p * back + UP * tall * (0.12 + 0.24 * share)))
			end,
			key,
			ctx.color,
			rate,
			seconds,
			{
				colorSeq = color,
				area = V(0.5, tall * 0.1, 0.5),
				spread = 3,
				speed = { tall * 0.7, tall * 1.3 },
				drag = 3,
				life = life,
				sizeSeq = ns(0, tall * 0.34, 0.25, tall * 0.5, 1, tall * 0.18),
				alphaSeq = ns(0, alpha, 0.55, alpha + 0.15, 1, 1),
				rot = { -9, 9 },
				squash = -0.45,
				emission = emission,
				exact = not ctx.simple,
			}
		)
	end
	local fire = ctx.color
	-- the first frame has the whole wall: one burst over the arc, then the pouring holds it up
	for i = 1, 2 do
		local side = if i == 1 then -1 else 1
		local p = base:PointToWorldSpace(Fx.polar(-side * 38, REACH * 0.94, TALL * 0.3))
		Fx.spray(ctx, CFrame.lookAt(p, p + base:VectorToWorldSpace(Fx.polar(-side * 38, 1))), "fire", fire, 9, {
			colorSeq = Fx.cs(c.SPARK, fire, c.FIRE_DEEP, 0.45),
			area = V(4.4, 0.6, 0.4),
			normal = Enum.NormalId.Top,
			spread = 5,
			speed = { 5, 11 },
			drag = 3,
			life = { 0.2, 0.34 },
			squash = -0.35,
			sizeSeq = ns(0, 2.6, 0.3, 4, 1, 1.4),
			alphaSeq = ns(0, 0.1, 0.6, 0.3, 1, 1),
			rot = { -10, 10 },
			emission = 0.6,
		})
	end
	row("fire", Fx.cs(c.SPARK, fire, c.FIRE_DEEP, 0.22), 1, 0.42, 80, TALL, 0.15, 0.4, { 0.26, 0.42 })
	SgKit.after(0.08, function()
		-- smoke off the tips
		Fx.smoke(ctx, base * CFrame.new(0, TALL * 0.8, -REACH * 0.7), c.SMOKE, 9, 2.2, {
			area = V(6, 0.6, 2),
			spread = 20,
			speed = { 3, 6 },
			life = { 0.7, 1.2 },
			alphaSeq = ns(0, 1, 0.2, 0.55, 1, 1),
		})
	end)
	-- clods and glowing splinters torn out of the ground
	Fx.spray(ctx, base * CFrame.new(0, 0.4, -REACH), "debris", c.ROCK, 14, {
		area = V(6, 0.2, 1.4),
		spread = 32,
		speed = { 10, 19 },
		accel = V(0, -44, 0),
		life = { 0.5, 0.8 },
		size = { 1.2, 0.7 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0,
	})
	SgKit.disc((base * CFrame.new(0, 0, -REACH * 0.55)).Position, "cracks", 4.6, c.EMBER, {
		seconds = 1.5,
		from = 0.5,
		grow = 0.08,
		fadeIn = 0.02,
		alpha = 0.1,
		hold = 0.45,
		to = c.FIRE_DEEP,
	})
end

pieces.emberShield_wreath = function(ctx: Fx.Ctx)
	local on = lasting(ctx)
	local seconds = math.max(1, ctx.seconds)
	local feet = SgKit.follow(ctx.caster, "feet")
	local function ground(): CFrame?
		return if on() then feet() else nil
	end
	SgKit.after(0.34, function()
		local live = seconds - 0.5
		Fx.stream(
			ctx,
			function(): CFrame?
				local f = ground()
				return if f then f + UP * 0.75 else nil
			end,
			"fire",
			ctx.color,
			64,
			live,
			{
				colorSeq = Fx.cs(c.SPARK, ctx.color, c.FIRE_DEEP, 0.35),
				shape = "cylinder",
				surface = true,
				area = V(WREATH * 2, 0.2, WREATH * 2),
				spread = 0,
				spreadXY = Vector2.new(4, 4),
				speed = { 0.8, 2.4 },
				life = { 0.35, 0.6 },
				sizeSeq = ns(0, 1.2, 0.3, 2.7, 1, 0.6),
				alphaSeq = ns(0, 0.25, 0.2, 0.05, 0.6, 0.3, 1, 1),
				rot = { -14, 14 },
				locked = true,
				emission = 0.5,
			}
		)
		-- three coals at the waist
		local root = SgKit.follow(ctx.caster, "chest")
		local now, n = 0, 0
		SgKit.over(live, function(_u: number, t: number): boolean?
			now = t
			return on()
		end)
		Fx.stream(
			ctx,
			function(): CFrame?
				local f = if on() then root() else nil
				if not f then
					return nil
				end
				n += 1
				local a = now * 1.9 + n % 3 * math.pi * 2 / 3
				return f + V(math.cos(a) * 2.7, 0.2 + 0.35 * math.sin(now * 2.2 + n % 3 * 2), math.sin(a) * 2.7)
			end,
			"fire",
			ctx.color,
			66,
			live,
			{
				colorSeq = Fx.cs(c.SPARK, ctx.color, c.FIRE_DEEP, 0.4),
				spread = 8,
				speed = { 0.4, 1.4 },
				life = { 0.16, 0.26 },
				size = { 1.9, 0.4 },
				alpha = { 0.05, 0.8 },
				rot = { -20, 20 },
				emission = 0.6,
			}
		)
		Fx.stream(ctx, ground, "spark", c.SPARK, 9, live, {
			shape = "cylinder",
			area = V(WREATH * 2, 0.4, WREATH * 2),
			spread = 8,
			speed = { 3, 6 },
			life = { 0.8, 1.2 },
			size = { 0.75, 0.2 },
			to = c.EMBER,
			parallel = true,
			squash = -0.3,
		})
		-- the ground glows under it
		SgKit.disc(Vector3.zero, "dustRing", WREATH * 1.35, c.EMBER, {
			seconds = live,
			fadeIn = 0.25,
			alpha = 0.3,
			spin = 0.5,
			hold = 0.96,
			follow = function(): Vector3?
				local f = ground()
				return if f then f.Position else UP * -500
			end,
		})
	end)
end

return { pieces = pieces }
