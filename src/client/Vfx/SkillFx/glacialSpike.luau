--!strict
-- Glacial Spike's pieces (Data/SkillFx/glacialSpike). The motion: side on, the spear of ice level between the two hands (the loop
-- from 0.18), the shot at the end of the aim, thrown over the front leg.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local AHEAD = 5 -- studs of the spear before the hands
local BEHIND = 4 -- and after them
local WIDE = 2.1
local STAND = 1.25 -- seconds the glacier stands behind the target
local LIGHT = Color3.fromHex("#C4ECFF")
local SHADE = Color3.fromHex("#2F78C4")

-- One face of the spear along a moving frame, from u0 to u1 studs before it.
local function face(
	at: () -> CFrame?,
	seconds: number,
	u0: () -> number,
	u1: () -> number,
	w0: number,
	w1: number,
	side: number,
	color: Color3,
	emission: number
)
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, {
		core = true,
		width = w0,
		width1 = w1,
		seconds = seconds,
		hold = 1,
		alpha = 0.03,
		brightness = 1.1,
		emission = emission,
		follow = function(): (Vector3?, Vector3?)
			local f = at()
			if not f then
				return nil, nil
			end
			local a, b = u0(), math.max(u1(), u0() + 0.1)
			return (f * CFrame.new(0, side * w0 * 0.3, -a)).Position, (f * CFrame.new(0, side * w1 * 0.3, -b)).Position
		end,
	})
end

local function fixed(n: number): () -> number
	return function(): number
		return n
	end
end

pieces.glacialSpike_forge = function(ctx: Fx.Ctx)
	local hands = Fx.point(ctx, "both")
	local aim = ctx.aim
	local function spear(): CFrame?
		local p = hands()
		if not p then
			return nil
		end
		local to = if aim and (aim - p).Magnitude > 1 then aim else p + Fx.look(ctx)
		return CFrame.lookAt(p, to)
	end
	local seconds = ctx.seconds
	local first = math.min(0.16, seconds * 0.25)
	local step = (seconds - first - 0.12) / 3
	local grown = 0
	-- it is put together from four pieces, a click and a silence for each
	for i = 0, 3 do
		SgKit.after(first + step * i, function()
			grown = i + 1
			local f = spear()
			if not f then
				return
			end
			local tip = (f * CFrame.new(0, 0, BEHIND - (AHEAD + BEHIND) * grown / 4)).Position
			Fx.pop(ctx, tip, "hitStar", c.ICE_WHITE, 1.2 + i * 0.1, 0.08)
			Fx.spray(ctx, tip, "debris", LIGHT, 9, {
				spread = 180,
				speed = { 6, 15 },
				accel = V(0, -40, 0),
				life = { 0.25, 0.45 },
				size = { 1, 0.6 },
				rot = { 0, 360 },
				emission = 0.35,
			})
		end)
	end
	SgKit.after(first, function()
		local live = seconds - first - 0.01
		local function front(): number
			return -BEHIND + (AHEAD + BEHIND) * grown / 4
		end
		local function neck(): number
			return math.min(front() - 1.6, AHEAD - 3.2)
		end
		face(spear, live, fixed(-BEHIND), neck, 0.2, WIDE * 0.62, 1, LIGHT, 0.45)
		face(spear, live, fixed(-BEHIND), neck, 0.2, WIDE * 0.62, -1, SHADE, 0.25)
		face(spear, live, neck, front, WIDE * 0.62, 0.04, 1, LIGHT, 0.5)
		face(spear, live, neck, front, WIDE * 0.62, 0.04, -1, SHADE, 0.3)
		Fx.gather(ctx, spear, "snowflake", c.ICE_WHITE, 5, 46, math.max(0.05, live - 0.3), {
			spread = 0,
			life = { 0.2, 0.3 },
			size = { 1.6, 0.6 },
			rot = { 0, 360 },
			emission = 0.5,
		})
		Fx.stream(ctx, spear, "smoke", c.MIST, 34, live, {
			area = V(0.6, 0.4, AHEAD + BEHIND - 1),
			dir = -UP,
			spread = 20,
			speed = { 2, 4 },
			life = { 0.35, 0.55 },
			size = { 1, 2.4 },
			alpha = { 0.45, 1 },
			rot = { 0, 360 },
			emission = 0.2,
		})
	end)
	-- the frost creeps over the ground to the planted foot
	Fx.stream(ctx, Fx.follow(ctx, "feet"), "smoke", c.MIST, 30, seconds - 0.1, {
		area = V(7, 0.2, 7),
		shape = "cylinder",
		surface = true,
		inward = true,
		speed = { 5, 8 },
		life = { 0.4, 0.55 },
		sizeSeq = ns(0, 2.6, 1, 1.2),
		alphaSeq = ns(0, 1, 0.3, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0.2,
	})
end

pieces.glacialSpike_throw = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	Fx.pop(ctx, at + look * 2, "rays", LIGHT, 7, 0.08)
	Fx.light(ctx, at + look, c.ICE, 18, 2, 0.2)
	Fx.spray(ctx, at - look, "smoke", c.MIST, 14, {
		dir = -look + UP * 0.25,
		spread = 28,
		speed = { 10, 26 },
		drag = 4,
		life = { 0.35, 0.6 },
		sizeSeq = ns(0, 1.2, 1, 4),
		alphaSeq = ns(0, 0.2, 0.5, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0.25,
	})
	Fx.spray(ctx, at + look * 2, "iceShard", LIGHT, 12, {
		dir = look + UP * 0.2,
		spread = 40,
		speed = { 16, 34 },
		drag = 3,
		accel = V(0, -30, 0),
		life = { 0.3, 0.55 },
		size = { 1.8, 0.8 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0.3,
	})
end

flights.glacialSpike_flight = SgKit.flight(nil, {
	ride = function(at: SgKit.Follow, seconds: number, _color: Color3, _size: number, simple: boolean)
		local live = seconds + 0.05
		local neck = AHEAD - 3.2
		face(at, live, fixed(-BEHIND), fixed(neck), 0.2, WIDE * 0.62, 1, LIGHT, 0.45)
		face(at, live, fixed(-BEHIND), fixed(neck), 0.2, WIDE * 0.62, -1, SHADE, 0.25)
		face(at, live, fixed(neck), fixed(AHEAD), WIDE * 0.62, 0.04, 1, LIGHT, 0.5)
		face(at, live, fixed(neck), fixed(AHEAD), WIDE * 0.62, 0.04, -1, SHADE, 0.3)
		SgKit.stream(at, "smoke", c.MIST, 120, seconds, {
			speed = { 1, 4 },
			life = { 0.3, 0.5 },
			size = { 1.4, 3.6 },
			alpha = { 0.3, 1 },
			rot = { 0, 360 },
			emission = 0.2,
			simple = simple,
		})
		SgKit.stream(at, "iceShard", LIGHT, 60, seconds, {
			speed = { 3, 9 },
			life = { 0.35, 0.6 },
			size = { 1.3, 0.6 },
			accel = V(0, -26, 0),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0.3,
			simple = simple,
		})
	end,
})

pieces.glacialSpike_pierce = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	Fx.pop(ctx, at + look, "rays", c.ICE_WHITE, 12, 0.09)
	Fx.light(ctx, at + look * 2 + UP * 2, c.ICE, 28, 2.4, 0.5)
	-- out through the back
	Fx.spray(ctx, at + look, "debris", LIGHT, 26, {
		dir = look + UP * 0.45,
		spread = 26,
		speed = { 24, 56 },
		drag = 1.5,
		accel = V(0, -58, 0),
		life = { 0.5, 0.9 },
		size = { 1.7, 0.9 },
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0.35,
	})
end

-- { sideways, along the flight, lean right, lean on, length, width, seconds later } of the glacier's teeth; the last is the
-- great one
local TEETH = {
	{ -1.7, 0.4, -0.45, 0.35, 6, 2.3, 0 },
	{ 2.3, 1.2, 0.75, 0.3, 6.6, 2.4, 0.015 },
	{ -2.6, 2.6, -0.7, 0.55, 8, 2.8, 0.03 },
	{ 0.5, 2, 0.26, 0.5, 14, 5.4, 0.045 },
}

pieces.glacialSpike_glacier = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local right = look:Cross(UP).Unit
	local g = SgKit.ground(at)
	-- a frozen target (more damage) lets a bigger one out
	local raw = if ctx.target then ctx.target:GetAttribute("Effects") else nil
	local big = if type(raw) == "string" and string.find(raw, "freeze", 1, true) then 1.25 else 1
	for i, s in TEETH do
		if ctx.simple and i < 3 then
			continue
		end
		SgKit.after(s[7], function()
			local base = g + (right * s[1] + look * s[2]) * big - UP * 0.5
			local dir = (UP + right * s[3] + look * s[4]).Unit
			local across = SgKit.viewRight(right)
			across = (across - dir * across:Dot(dir)).Unit
			local wide = s[6] * big
			local long = s[5] * big
			for _, side in { -1, 1 } do
				SgKit.spike(
					base + across * side * wide * 0.22,
					dir - across * side * wide * 0.22 / long,
					long,
					wide * 0.62,
					if side < 0 then LIGHT else SHADE,
					{
						grow = 0.06,
						seconds = STAND - s[7],
						hold = 0.98,
						emission = if side < 0 then 0.4 else 0.2,
					}
				)
			end
		end)
	end
	-- a field of small ones round their roots
	Fx.spray(ctx, g + look * 2 + UP * 1.1, "iceShard", LIGHT, 20, {
		colorSeq = ColorSequence.new(LIGHT, c.ICE),
		area = V(9, 0.2, 9),
		shape = "disc",
		speed = { 0, 0.05 },
		life = { STAND - 0.08, STAND },
		sizeSeq = ns(0, 0.4, 0.06, 3.4, 1, 3.4),
		alphaSeq = ns(0, 0, 0.95, 0.05, 1, 1),
		rot = { -38, 38 },
		emission = 0.25,
	})
	-- the ground bursts where they come through
	Fx.spray(ctx, g + look * 2 + UP * 0.6, "debris", c.ROCK:Lerp(c.ICE, 0.45), 18, {
		area = V(5, 0.2, 5),
		dir = UP + look * 0.4,
		spread = 40,
		speed = { 18, 38 },
		accel = V(0, -66, 0),
		life = { 0.55, 0.95 },
		size = { 1.6, 0.9 },
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0.1,
	})
end

pieces.glacialSpike_wake = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local g = SgKit.ground(at) + look * 2
	SgKit.disc(g, "cracks", 7.5, c.ICE_WHITE, {
		seconds = 1.9,
		from = 0.4,
		grow = 0.05,
		fadeIn = 0.02,
		alpha = 0.15,
		to = c.ICE_DEEP,
	})
	SgKit.disc(
		g,
		"glow",
		8.5,
		c.MIST,
		{ seconds = 2.1, from = 0.4, grow = 0.08, fadeIn = 0.02, alpha = 0.35, lift = 0.1 }
	)
	Fx.ring(ctx, g + UP * 0.9, "smoke", c.MIST, 24, 30, {
		drag = 3.2,
		life = { 0.55, 0.95 },
		sizeSeq = ns(0, 2.4, 1, 6),
		alphaSeq = ns(0, 0.2, 0.5, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0.2,
	})
	Fx.spray(ctx, g + UP * 4, "snowflake", c.ICE_WHITE, 20, {
		area = V(9, 6, 9),
		speed = { 0.5, 2 },
		accel = V(0, -4, 0),
		life = { 0.9, 1.6 },
		sizeSeq = ns(0, 0, 0.1, 1.2, 1, 0.6),
		alphaSeq = ns(0, 0, 0.7, 0.2, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -80, 80 },
		emission = 0.5,
	})
	-- a crack runs, then the whole glacier comes down
	SgKit.after(STAND - 0.02, function()
		local mid = g + look * 1.5 + UP * 4
		Fx.pop(ctx, mid, "hitStar", c.ICE_WHITE, 11, 0.08)
		Fx.spray(ctx, mid, "iceShard", LIGHT, 26, {
			colorSeq = Fx.cs(c.ICE_WHITE, c.ICE, c.ICE_DEEP),
			area = V(5, 8, 5),
			spread = 180,
			speed = { 6, 20 },
			accel = V(0, -46, 0),
			life = { 0.6, 1 },
			sizeSeq = ns(0, 3.6, 0.7, 2.8, 1, 1.2),
			alphaSeq = ns(0, 0, 0.75, 0.05, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -240, 240 },
			emission = 0.3,
		})
		Fx.smoke(ctx, g + UP, c.MIST, 12, 4, {
			area = V(7, 1, 7),
			speed = { 3, 8 },
			accel = V(0, 1, 0),
			life = { 0.6, 1.1 },
			emission = 0.2,
		})
	end)
end

return { pieces = pieces, flights = flights }
