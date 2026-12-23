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
local LINK = 1.6

-- The ring image tiled along a beam: a chain (Textures.beam stretches one ring over the whole beam; the next user of
-- the holder gets its own mode again).
local function tile(holder: BasePart?)
	local beam = if holder then holder:FindFirstChildOfClass("Beam") else nil
	if beam then
		beam.TextureMode = Enum.TextureMode.Wrap
		beam.TextureLength = LINK * 0.95
	end
end

-- A straight run of links between two moving points, a bar of ember through them. (SgKit.chain draws its links every
-- 0.05 s, so on a pull this fast they lag behind the line.)
local function links(ends: () -> (Vector3?, Vector3?), seconds: number)
	tile(SgKit.beam(Vector3.zero, Vector3.zero, "ring", c.HEAT, {
		width = LINK,

		seconds = seconds,
		hold = 0.9,
		brightness = 1.3,
		emission = 0.6,
		follow = ends,
	}))
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.EMBER, {
		core = true,
		width = 0.22,
		seconds = seconds,
		hold = 0.9,
		brightness = 1.1,
		emission = 0.6,
		follow = ends,
	})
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
		2.2,
		c.EMBER,
		{ seconds = ctx.seconds + 0.02, from = 0.3, grow = 0.6, fadeIn = 0.12, alpha = 0.15 }
	)
	SgKit.after(0.12, function()
		local live = ctx.seconds - 0.12
		SgKit.over(live, function(u: number): boolean?
			pulling = u
			return nil
		end)
		-- (from the ground up into the fist, then it shivers harder and harder)
		links(function(): (Vector3?, Vector3?)
			local h = hand()
			if not h then
				return nil, nil
			end
			local shake = 0.2 * pulling
			local out = math.clamp(pulling * live / 0.07, 0.05, 1)
			return g, g:Lerp(h + V(0, SgKit.rng:NextNumber(-shake, shake), 0), out)
		end, live)
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.2), "spark", c.HEAT, 40, live - 0.06, {
			spread = 35,
			speed = { 3, 8 },
			life = { 0.2, 0.35 },
			size = { 0.4, 0.05 },
			accel = V(0, -14, 0),
			parallel = true,
		})
	end)
end

pieces.bloodlust_snap = function(ctx: Fx.Ctx)
	local g = held(ctx)
	Fx.pop(ctx, g + UP * 0.7, "rays", c.HOT, 5, 0.09)
	Fx.light(ctx, g + UP * 2, c.HEAT, 14, 2, 0.3)
	SgKit.disc(g, "cracks", 3, c.EMBER, { seconds = 1.3, from = 0.75, grow = 0.08, fadeIn = 0.02, alpha = 0.2 })
	-- clods torn out along the pull
	Fx.spray(ctx, g + UP * 0.3, "debris", c.ROCK, 14, {
		dir = Fx.body(ctx):VectorToWorldSpace(V(-0.6, 1.3, 0.5)),
		spread = 28,
		speed = { 9, 18 },
		life = { 0.45, 0.75 },
		size = { 0.7, 0.35 },
		accel = V(0, -42, 0),
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0,
	})
end

pieces.bloodlust_whip = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local arc = { V(3, -1.8, -4.5), V(3.4, 2.2, -3.2), V(0.9, 5.2, -0.9), V(-3, 5, 1.2), V(-5, 2.6, 2.6) }
	-- the heat it drags through the air, faint, and the bar of ember through the links
	for i, look in { { 1.9, 0.68, 0.24 }, { 0.42, 0.05, 0.3 } } do
		SgKit.strikePath(body, arc, WHIP, {
			body = if i == 1 then c.EMBER else c.HEAT,
			tail = c.FIRE_DEEP,
			width = look[1],
			alpha = look[2],
			life = look[3],
			emission = if i == 1 then 0.3 else 0.7,
			white = if i == 1 then 0 else 0.4,
			pre = PRE,
			beams = 1,
			simple = ctx.simple,
		})
	end
	-- the chain itself lies along the arc up to its flying end
	local path = SgKit.curve(arc)
	local function at(u: number): Vector3?
		return body:PointToWorldSpace(path(u))
	end
	for i = 0, 1 do
		local wait = if i == 0 then 0 else WHIP / 2 - PRE
		SgKit.after(wait, function()
			tile(SgKit.beam(Vector3.zero, Vector3.zero, "ring", c.SPARK, {
				path = { fn = at, u0 = i / 2, u1 = (i + 1) / 2, grow = WHIP / 2 },
				age = if i == 0 then PRE else 0,
				width = LINK,
				seconds = WHIP + 0.04 - wait + (if i == 0 then PRE else 0),
				hold = 0.9,
				brightness = 1.4,
				emission = 0.75,
			}))
		end)
	end
end

pieces.bloodlust_links = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	SgKit.after(WHIP, function()
		local at = body * CFrame.new(-1.6, 4.4, 0.4)
		Fx.spray(ctx, at, "ring", c.HEAT, 9, {
			colorSeq = Fx.cs(c.SPARK, c.EMBER, c.ASH, 0.4),
			area = V(8, 2, 3),
			dir = body:VectorToWorldSpace(V(-0.7, 0.7, 0.9)),
			spread = 45,
			speed = { 6, 13 },
			life = { 0.55, 0.8 },
			sizeSeq = ns(0, LINK, 0.7, LINK * 0.85, 1, LINK * 0.6),
			alphaSeq = ns(0, 0, 0.6, 0.2, 1, 1),
			accel = V(0, -38, 0),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.5,
			exact = not ctx.simple,
		})
		Fx.sparks(ctx, at.Position, c.HEAT, 20, 22, {
			dir = body:VectorToWorldSpace(V(-0.8, 0.5, 0.8)),
			spread = 50,
			size = { 0.45, 0 },
		})
	end)
end

pieces.bloodlust_arm = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	SgKit.after(0.05, function()
		Fx.stream(ctx, hand, "fire", c.HEAT, 46, 0.55, {
			colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.25),
			area = V(0.4, 0.4, 0.4),
			spread = 18,
			speed = { 2, 5 },
			life = { 0.22, 0.38 },
			sizeSeq = ns(0, 0.8, 0.3, 1.5, 1, 0.3),
			alphaSeq = ns(0, 0.2, 0.6, 0.45, 1, 1),
			rot = { -25, 25 },
			emission = 0.55,
		})
	end)
	if ctx.simple then
		return
	end
	-- while it lasts: a thin ember running round the forearm
	local round = 0
	SgKit.after(0.6, function()
		local seconds = math.max(1, (tonumber(ctx.skill.duration) or 12) - 0.8)
		SgKit.over(seconds, function(_u: number, t: number): boolean?
			round = t
			return nil
		end)
		Fx.stream(
			ctx,
			function(): CFrame?
				local f = hand()
				local a = round / 0.8 * math.pi * 2
				return if f then f + V(math.cos(a) * 0.55, 0.45 + 0.35 * math.sin(a * 0.5), math.sin(a) * 0.55) else nil
			end,
			"glow",
			c.EMBER,
			44,
			seconds,
			{
				colorSeq = Fx.cs(c.SPARK, c.EMBER, c.FIRE_DEEP, 0.3),
				speed = { 0, 0.4 },
				life = { 0.3, 0.42 },
				size = { 1, 0.2 },
				alpha = { 0.15, 1 },
				emission = 0.8,
			}
		)
	end)
end

return { pieces = pieces }
