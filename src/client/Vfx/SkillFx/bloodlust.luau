--!strict
-- Bloodlust's pieces (Data/SkillFx/bloodlust). The motion: the left fist takes hold by the right knee at 0.18 and pulls
-- against it until 0.34; from there to 0.44 (the hit is 0.40) it is ripped slantwise up over the left shoulder.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local HELD = V(3, 0, -4.6) -- where the ground holds the chain (body frame: ahead on the right)
local WHIP = 0.17 -- seconds of the chain's flight over the shoulder
local PRE = 0.04 -- ...of which this much is over at the hit
local LINK = 2.1 -- studs of a link's length on the line
local LAST = 8 -- studs the wave runs over the ground when it bursts
local BURST = WHIP - PRE -- seconds after the hit

-- A chain along `path` from u0 to u1: broad links seen from the front, between them links seen from the side (the same
-- ring drawn flat, half a link further on), as a real chain lies.
local function links(
	path: (u: number) -> Vector3?,
	u0: number,
	u1: number,
	grow: number,
	age: number,
	life: number,
	half: number
)
	for i, look in { { 1.9, c.SPARK, 0 }, { 0.75, c.HEAT, half } } :: { { any } } do
		SgKit.beam(Vector3.zero, Vector3.zero, "ring", look[2], {
			path = { fn = path, u0 = math.min(u1, u0 + look[3]), u1 = u1, grow = grow },
			age = age,
			width = look[1],
			wrap = LINK,
			seconds = life,
			hold = 0.9,
			brightness = 1.35,
			emission = if i == 1 then 0.7 else 0.5,
		})
	end
end

local function held(ctx: Fx.Ctx): Vector3
	return SgKit.ground((Fx.body(ctx) * CFrame.new(HELD)).Position)
end

pieces.bloodlust_grip = function(ctx: Fx.Ctx)
	local g = held(ctx)
	local hand = Fx.point(ctx, "l")
	local pulling = 0
	SgKit.disc(
		g,
		"cracks",
		3.2,
		c.EMBER,
		{ seconds = ctx.seconds + 0.02, from = 0.3, grow = 0.6, fadeIn = 0.1, alpha = 0.1 }
	)
	SgKit.after(0.1, function()
		local live = ctx.seconds - 0.1
		SgKit.over(live, function(u: number): boolean?
			pulling = u
			return nil
		end)
		-- (from the ground up into the fist, then it shivers harder and harder)
		links(function(u: number): Vector3?
			local h = hand()
			if not h then
				return nil
			end
			local shake = 0.35 * pulling * math.sin(u * math.pi)
			local out = math.clamp(pulling * live / 0.07, 0.05, 1)
			return g:Lerp(h, out * u) + V(0, SgKit.rng:NextNumber(-shake, shake), 0)
		end, 0, 1, 0, 0, live, 0.2)
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.3), "fire", c.HEAT, 60, live - 0.04, {
			colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.25),
			area = V(2.4, 0.2, 2.4),
			spread = 14,
			speed = { 3, 9 },
			life = { 0.16, 0.3 },
			size = { 1.3, 0.3 },
			alpha = { 0.15, 1 },
			rot = { -20, 20 },
			emission = 0.55,
		})
		-- the heat of the ground runs up his legs
		Fx.gather(ctx, Fx.follow(ctx, "chest"), "spark", c.HEAT, 4.5, 60, live - 0.08, {
			life = { 0.16, 0.22 },
			size = { 1.5, 0.5 },
			squash = -0.4,
			parallel = true,
		})
	end)
end

pieces.bloodlust_snap = function(ctx: Fx.Ctx)
	local g = held(ctx)
	Fx.pop(ctx, g + UP * 0.7, "rays", c.HOT, 7, 0.09)
	Fx.light(ctx, g + UP * 2, c.HEAT, 14, 2, 0.3)
	SgKit.disc(g, "cracks", 4.4, c.EMBER, { seconds = 1.6, from = 0.75, grow = 0.08, fadeIn = 0.02, alpha = 0.2 })
	-- clods torn out along the pull
	Fx.spray(ctx, g + UP * 0.3, "debris", c.ROCK, 14, {
		dir = Fx.body(ctx):VectorToWorldSpace(V(-0.6, 1.3, 0.5)),
		spread = 28,
		speed = { 9, 18 },
		life = { 0.45, 0.75 },
		size = { 1.2, 0.7 },
		accel = V(0, -42, 0),
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0,
	})
end

pieces.bloodlust_whip = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local arc = { V(3, -1.8, -4.5), V(4, 2.4, -3.2), V(1, 6.4, -0.9), V(-3.4, 5.6, 1.2), V(-5.4, 2.2, 2.6) }
	-- the heat it drags through the air
	SgKit.strikePath(body, arc, WHIP, {
		body = c.EMBER,
		tail = c.FIRE_DEEP,
		width = 2.6,
		alpha = 0.5,
		life = 0.26,
		emission = 0.35,
		white = 0,
		pre = PRE,
		beams = 2,
		simple = ctx.simple,
	})
	-- the chain itself lies along the arc up to its flying end
	local path = SgKit.curve(arc)
	local function at(u: number): Vector3?
		return body:PointToWorldSpace(path(u))
	end
	for i = 0, 1 do
		local wait = if i == 0 then 0 else WHIP / 2 - PRE
		SgKit.after(wait, function()
			links(
				at,
				i / 2,
				(i + 1) / 2,
				WHIP / 2,
				if i == 0 then PRE else 0,
				BURST + 0.04 - wait + (if i == 0 then PRE else 0),
				0.06
			)
		end)
	end
end

pieces.bloodlust_links = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	SgKit.after(BURST, function()
		-- the whole man is a pillar of ember for a moment...
		local g = Fx.feetOf(ctx)
		SgKit.beam(g - UP * 0.4, g + UP * 9, "beamHoly", c.HEAT, {
			width = 5.4,
			width1 = 3,
			seconds = 0.42,
			hold = 0.25,
			alpha = 0.15,
			ends = 0.3,
			emission = 0.6,
			brightness = 1.2,
		})
		Fx.flames(ctx, CFrame.new(g + UP * 0.6), c.HEAT, 26, 2.8, {
			area = V(3, 0.6, 3),
			spread = 6,
			speed = { 9, 26 },
			drag = 3,
			life = { 0.35, 0.6 },
			emission = 0.55,
		})
		Fx.light(ctx, g + UP * 4, c.HEAT, 24, 2.2, 0.5)
		-- ...and what held him runs off over the ground
		Fx.ring(ctx, g + UP * 0.7, "fire", c.HEAT, 34, LAST * 3.6, {
			colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.3),
			drag = 3.5,
			spread = 3,
			life = { 0.34, 0.46 },
			sizeSeq = ns(0, 0.9, 0.4, 2.2, 1, 0.5),
			alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
			rot = { -20, 20 },
			emission = 0.55,
		})
		Fx.ring(ctx, g + UP * 0.5, "smoke", c.DUST_DARK, 22, LAST * 3.6, {
			drag = 4,
			spread = 4,
			life = { 0.6, 1 },
			sizeSeq = ns(0, 1, 0.4, 2.6, 1, 3.4),
			alphaSeq = ns(0, 0.25, 0.5, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		-- the links burst off the line of the chain, cool and drop
		local at = body * CFrame.new(-0.4, 5.2, 0)
		Fx.spray(ctx, at, "ring", c.HEAT, 11, {
			colorSeq = Fx.cs(c.SPARK, c.EMBER, c.ASH, 0.45),
			area = V(8, 2.4, 3),
			spread = 70,
			speed = { 5, 14 },
			life = { 0.7, 1 },
			sizeSeq = ns(0, 2, 0.7, 1.7, 1, 1.2),
			alphaSeq = ns(0, 0, 0.7, 0.15, 1, 1),
			accel = V(0, -36, 0),
			squash = -0.45,
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.4,
			exact = not ctx.simple,
		})
		Fx.sparks(
			ctx,
			at.Position,
			c.HEAT,
			24,
			28,
			{ spread = 120, size = { 1.3, 0.1 }, squash = -0.45, life = { 0.4, 0.8 } }
		)
	end)
end

pieces.bloodlust_arm = function(ctx: Fx.Ctx)
	local chest = Fx.follow(ctx, "chest")
	local root = SgKit.root(ctx.caster)
	if ctx.simple then
		return
	end
	local seconds = math.max(1, (tonumber(ctx.skill.duration) or 12) - 0.6)
	-- the torn end of the fetter burns on over both shoulders: tongues blown back like a mane, one emitter, now here, now there
	local side = 1
	SgKit.over(seconds + 0.4, function(_u: number, t: number): boolean?
		side = if t % 0.36 < 0.18 then 1 else -1
		return nil
	end)
	SgKit.after(0.4, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local f = chest()
				if not f or not root then
					return nil
				end
				local turn = root.CFrame.Rotation
				local p = f.Position + turn:VectorToWorldSpace(V(side * SgKit.rng:NextNumber(0.7, 1.5), 0.7, 0.5))
				return CFrame.lookAt(p, p + turn:VectorToWorldSpace(V(side * 0.5, 1.4, 0.9)))
			end,
			"fire",
			c.HEAT,
			20,
			seconds,
			{
				normal = Enum.NormalId.Front,
				colorSeq = Fx.cs(c.SPARK, c.HEAT, c.FIRE_DEEP, 0.3),
				spread = 10,
				speed = { 2.5, 4.5 },
				life = { 0.3, 0.45 },
				sizeSeq = ns(0, 0.7, 0.3, 1.5, 1, 0.3),
				alphaSeq = ns(0, 0.15, 0.6, 0.4, 1, 1),
				rot = { -20, 20 },
				emission = 0.55,
			}
		)
		-- grains of ember rising round him
		Fx.stream(ctx, Fx.follow(ctx, "feet"), "glow", c.EMBER, 9, seconds, {
			colorSeq = Fx.cs(c.SPARK, c.EMBER, c.FIRE_DEEP, 0.3),
			area = V(4.5, 0.4, 4.5),
			spread = 8,
			speed = { 3, 5.5 },
			life = { 0.7, 1.1 },
			size = { 0.75, 0.1 },
			alpha = { 0.1, 0.9 },
			emission = 0.8,
		})
	end)
end

return { pieces = pieces }
