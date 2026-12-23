--!strict
-- Ice Shard's pieces (Data/SkillFx/iceShard). The motion: the weapon snaps upright at 0.08, drops level at 0.16, dead still
-- until 0.20, thrust straight at the target at the release (0.26) and stopped there. Ice moves in clicks and stands still.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local STILL = 0.45 -- seconds the needle stands in the target

pieces.iceShard_facets = function(ctx: Fx.Ctx)
	local tip = Fx.point(ctx, "tip")
	local out = ctx.seconds - 0.02
	local function facet(at: number, size: number, angle: number)
		SgKit.after(at, function()
			SgKit.standDisc(tip, "iceShard", size / 2, c.ICE:Lerp(c.ICE_WHITE, 0.3), {
				seconds = out - at,
				angle = angle,
				from = 1.5, -- it clamps shut
				grow = 0.15,
				alpha = 0.05,
			})
		end)
	end
	facet(0.08, 2.8, 14)
	facet(0.15, 3.8, -20)
end

pieces.iceShard_thrust = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.spray(ctx, at + Fx.look(ctx) * 1.5, "debris", c.ICE, 8, {
		dir = Fx.look(ctx),
		spread = 30,
		speed = { 14, 26 },
		drag = 6,
		life = { 0.18, 0.3 },
		size = { 0.8, 0.2 },
		rot = { 0, 360 },
		alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
	})
end

-- The needle from its point `head` back along `back`: a ground blade widest near its head, a white spine. `frame` gives the
-- head's point with the way it looks (nil: gone).
local function needle(
	frame: SgKit.Follow,
	length: number | () -> number,
	width: number,
	seconds: number,
	hold: number,
	color: Color3,
	spine: boolean
)
	local function span(from: number, to: number): () -> (Vector3?, Vector3?)
		return function()
			local f = frame()
			if not f then
				return nil, nil
			end
			local l = if type(length) == "function" then length() else length
			return (f * CFrame.new(0, 0, from * l)).Position, (f * CFrame.new(0, 0, to * l)).Position
		end
	end
	local function layer(a: number, b: number, w0: number, w1: number, tint: Color3, emission: number)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", tint, {
			core = true,
			width = w0,
			width1 = w1,
			seconds = seconds,
			hold = hold,
			brightness = 1.1,
			emission = emission,
			follow = span(a, b),
		})
	end
	layer(0, 0.3, 0.04, width, color, 0.45)
	layer(0.3, 1, width, 0.12, color:Lerp(c.ICE_DEEP, 0.55), 0.35)
	if spine then
		layer(0.03, 0.8, 0.1, 0.18, c.ICE_WHITE, 0.9)
	end
end

flights.iceShard_flight = SgKit.flight(nil, {
	ride = function(at: SgKit.Follow, seconds: number, color: Color3, _size: number, simple: boolean)
		-- it slides out of the hands, never behind them
		local start = at()
		needle(at, function(): number
			local f = at()
			return if f and start then math.clamp((f.Position - start.Position).Magnitude, 0.4, 4.6) else 4.6
		end, 0.85, seconds + 0.05, 1, color:Lerp(c.ICE_WHITE, 0.3), false)
		SgKit.stream(at, "smoke", c.MIST, 40, seconds, {
			speed = { 0, 0.6 },
			life = { 0.16, 0.26 },
			size = { 0.6, 1.2 },
			alpha = { 0.55, 1 },
			rot = { 0, 360 },
			emission = 0.25,
			simple = simple,
		})
	end,
})

-- The struck body's middle, live (a target may walk on with the needle in it), else the point.
local function wound(ctx: Fx.Ctx): () -> Vector3?
	local centre = SgKit.centreOf(ctx.target)
	local at = ctx.at
	return function(): Vector3?
		return if ctx.target then centre() else at
	end
end

pieces.iceShard_glint = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at - Fx.look(ctx) * 0.8, "hitStar", c.ICE_WHITE, 3.6, 0.07)
	Fx.light(ctx, at, ctx.color, 10, 1.5, 0.18)
end

pieces.iceShard_stuck = function(ctx: Fx.Ctx)
	local at = wound(ctx)
	local look = Fx.look(ctx)
	-- driven in from a little above: from behind the caster the shaft stands out over the wound
	local dir = (look - UP * 0.5).Unit
	needle(function(): CFrame?
		local p = at()
		return if p then CFrame.lookAt(p + dir * 1.8, p + dir * 3) else nil
	end, 5.4, 1, STILL, 0.95, ctx.color, true)
	-- three fangs split off through the body, at once: out and on along the thrust, no two alike
	local right = look:Cross(UP)
	for i, s in { { 60, 4.2, 1.1 }, { 8, 3.2, 0.9 }, { -44, 5.2, 1.3 } } do
		if ctx.simple and i % 2 == 0 then
			continue
		end
		local a = math.rad(s[1])
		local out = (UP * math.cos(a) - right * math.sin(a) + look * 0.35).Unit
		local tint = if i % 2 == 1 then ctx.color:Lerp(c.ICE_WHITE, 0.3) else ctx.color:Lerp(c.ICE_DEEP, 0.4)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", tint, {
			core = true,
			width = s[3],
			width1 = 0.04,
			seconds = STILL,
			hold = 0.95,
			brightness = 1.1,
			emission = 0.4,
			follow = function(): (Vector3?, Vector3?)
				local p = at()
				return if p then p + out * 0.3 else nil, if p then p + out * s[2] else nil
			end,
		})
	end
end

pieces.iceShard_break = function(ctx: Fx.Ctx)
	local at = wound(ctx)
	SgKit.after(STILL - 0.02, function()
		local p = at()
		if not p then
			return
		end
		Fx.spray(ctx, p + UP * 0.6, "debris", ctx.color:Lerp(c.ICE_WHITE, 0.35), 11, {
			area = V(2.2, 2.2, 2.2),
			speed = { 3, 9 },
			life = { 0.45, 0.7 },
			emission = 0.4,
			sizeSeq = ns(0, 1.5, 0.6, 1.1, 1, 0.3),
			alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -240, 240 },
			accel = V(0, -34, 0),
		})
		Fx.smoke(ctx, p, c.MIST, 4, 1.8, { life = { 0.5, 0.8 }, accel = V(0, -2, 0), emission = 0.2 })
	end)
end

return { pieces = pieces, flights = flights }
