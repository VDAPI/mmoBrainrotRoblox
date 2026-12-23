--!strict
-- Counterspell's pieces (Data/SkillFx/counterspell). The motion: the left palm is drawn back to the ribs (0.085) and shot
-- out at the enemy's face at the release (0.16); at 0.335 the hand is wrenched down.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local PALM = 1.7 -- radius of the hoop round the palm
local EYE = 3.6 -- half the width of the lids on the enemy

pieces.counterspell_open = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	local look = Fx.look(ctx)
	local right = look:Cross(UP)
	local passed = 0
	SgKit.over(ctx.seconds, function(u: number): boolean?
		passed = u
		return nil
	end)
	-- two arms of one arc, closing round the palm from below
	for i = 1, 2 do
		local side = if i == 1 then 1 else -1
		SgKit.beam(
			Vector3.zero,
			Vector3.zero,
			"trailSoft",
			if i == 1 then c.ARC_PALE:Lerp(c.ARC_VIOLET, 0.4) else c.ARC_VIOLET,
			{
				core = true,
				width = 0.3,
				seconds = ctx.seconds,
				hold = 0.95,
				brightness = 1.3,
				emission = 0.8,
				path = {
					fn = function(u: number): Vector3?
						local at = hand()
						if not at then
							return nil
						end
						local a = math.rad(-90 + side * u * (70 + 105 * passed) + 60 * (1 - passed))
						local r = PALM * (1.25 - 0.25 * passed)
						return at.Position + look * 0.5 + right * math.cos(a) * r + UP * math.sin(a) * r
					end,
					u0 = 0,
					u1 = 1,
					grow = 0.05,
				},
			}
		)
	end
	Fx.gather(ctx, hand, "spark", c.ARC_VIOLET, 2.2, 60, ctx.seconds - 0.04, {
		life = { 0.08, 0.14 },
		size = { 0.5, 0.2 },
	})
end

pieces.counterspell_enough = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	Fx.pop(ctx, at + look * 0.6, "glow", c.ARC_PALE, 2.8, 0.06)
	Fx.light(ctx, at + look, ctx.color, 12, 1.6, 0.2)
	-- the air slapped aside in the hoop's own plane
	SgKit.spray(CFrame.lookAt(at + look * 0.4, at + look * 0.4 + UP, look), "spark", c.ARC_VIOLET, 18, {
		dir = UP,
		yawSpread = 180,
		spread = 4,
		speed = { 9, 15 },
		drag = 6,
		life = { 0.14, 0.26 },
		size = { 0.6, 0.1 },
		parallel = true,
		squash = -0.6,
		simple = ctx.simple,
	})
end

flights.counterspell_flight = SgKit.flight(nil, {
	ride = function(at: SgKit.Follow, seconds: number, color: Color3, _size: number, simple: boolean)
		local ahead: Vector3? = nil
		local function place(back: number): () -> Vector3?
			return function(): Vector3?
				local f = at()
				if not f then
					return nil
				end
				ahead = f.LookVector
				return f.Position - f.LookVector * back
			end
		end
		local function normal(): Vector3?
			return ahead or V(0, 0, -1)
		end
		-- (images fade over the last part of their life: they get more of it and leave with the shot)
		SgKit.standDisc(place(0), "ring", PALM, c.ARC_PALE:Lerp(c.ARC_VIOLET, 0.35), {
			normal = normal,
			seconds = seconds * 2 + 0.2,
			from = 0.95,
			alpha = 0.05,
		})
		if simple then
			return
		end
		SgKit.standDisc(place(0.8), "ring", PALM * 0.72, color, {
			normal = normal,
			seconds = seconds * 2 + 0.2,
			alpha = 0.35,
		})
		SgKit.stream(at, "glow", c.ARC_DEEP, 60, seconds, {
			speed = { 0, 0 },
			life = { 0.1, 0.16 },
			size = { PALM * 1.9, PALM * 0.8 },
			alpha = { 0.55, 1 },
			emission = 0.25,
		})
	end,
})

-- Where the lids shut: before the enemy's chest, square to the shot.
local function eyeOf(ctx: Fx.Ctx): (Vector3, Vector3, Vector3)
	local look = Fx.look(ctx)
	return (ctx.at or Vector3.zero) - look * 1.6 + UP * 0.3, look:Cross(UP), look
end

local SHUT = 0.09 -- seconds the lids take
local HOLD = 0.08 -- the shut line, whole
local LINE = c.ARC_PALE:Lerp(c.ARC_VIOLET, 0.55) -- (paler, it was white under bloom)

pieces.counterspell_snap = function(ctx: Fx.Ctx)
	local at = eyeOf(ctx)
	SgKit.after(SHUT, function()
		Fx.pop(ctx, at, "hitStar", c.ARC_PALE, 3.6, 0.07)
		Fx.light(ctx, at, ctx.color, 14, 2, 0.25)
	end)
end

pieces.counterspell_lid = function(ctx: Fx.Ctx)
	local at, right, look = eyeOf(ctx)
	local open = 1
	SgKit.over(SHUT, function(u: number): boolean?
		open = 1 - u * u
		return nil
	end)
	-- the hollow behind the lids: for a moment nothing is there
	Fx.spray(ctx, at + look * 0.4, "glow", c.ARC_DEEP:Lerp(SgKit.BLACK, 0.55), 2, {
		speed = { 0, 0 },
		life = { SHUT, SHUT + 0.03 },
		size = { EYE * 1.9, EYE * 0.8 },
		alpha = { 0.15, 0.7 },
		emission = 0,
		exact = true,
	})
	for _, side in { 1, -1 } do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", LINE, {
			core = true,
			width = 0.42,
			seconds = SHUT + 0.02,
			hold = 1,
			brightness = 1.4,
			emission = 0.85,
			path = {
				fn = function(u: number): Vector3?
					return at + right * (2 * u - 1) * EYE + UP * side * 4 * u * (1 - u) * EYE * 0.95 * open
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
	SgKit.after(SHUT, function()
		-- the line; after HOLD it breaks in the middle and each half turns over as it drops
		local fell = 0
		SgKit.after(HOLD, function()
			SgKit.over(0.5, function(_u: number, t: number): boolean?
				fell = t
				return nil
			end)
		end)
		for _, side in { 1, -1 } do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", LINE, {
				core = true,
				width = 0.55,
				width1 = 0.08,
				seconds = HOLD + 0.46,
				hold = 0.45,
				brightness = 1.2,
				emission = 0.65,
				follow = function(): (Vector3?, Vector3?)
					local mid = at + right * side * (EYE * 0.62 + fell * 2.5) - UP * (15 * fell * fell)
					local turn = side * fell * 3.4
					local along = (right * math.cos(turn) - UP * math.sin(turn)) * side * EYE * 0.6
					return mid - along, mid + along
				end,
			})
		end
	end)
end

pieces.counterspell_shards = function(ctx: Fx.Ctx)
	local at, _, look = eyeOf(ctx)
	SgKit.gather(SgKit.fixedFrame(at + look), "spark", c.ARC_VIOLET, 5, 170, SHUT, {
		life = { 0.08, 0.13 },
		size = { 0.8, 0.2 },
		parallel = true,
		squash = -0.6,
		simple = ctx.simple,
	})
	SgKit.after(SHUT + HOLD, function()
		Fx.spray(ctx, CFrame.lookAt(at, at + look), "iceShard", c.ARC_VIOLET, 16, {
			colorSeq = Fx.cs(c.ARC_PALE, c.ARC_VIOLET, c.ARC_DEEP, 0.3),
			area = V(EYE * 1.7, 0.3, 0.6),
			spread = 70,
			speed = { 1, 5 },
			accel = V(0, -26, 0),
			life = { 0.4, 0.65 },
			size = { 0.95, 0.35 },
			alphaSeq = Fx.ns(0, 0.1, 0.6, 0.3, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -320, 320 },
			emission = 0.4,
		})
	end)
end

return { pieces = pieces, flights = flights }
