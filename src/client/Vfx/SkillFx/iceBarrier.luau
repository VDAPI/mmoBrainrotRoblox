--!strict
-- Ice Barrier's pieces (Data/SkillFx/iceBarrier). The motion: the weapon stands aslant from 0.17, snaps at 0.215 and is slammed
-- upright at the hit (0.28), both hands braced on it; the knees take the blow at 0.345 and hold until 0.63.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local KIND = "iceBarrier" -- the effect it shows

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

local SLAB = 3.05 -- half the height of a slab's image (the slab fills most of it)
local AHEAD = 3 -- studs from the mage to the wall
local RISE = 0.06 -- seconds a slab takes to shoot up...
local BEAT = 0.035 -- ...and the wait before the next one
local PART = 0.75 -- when they part and begin to wheel
local WHEEL = 0.75 -- rad/s

-- The level way to the camera, turned aside a little: the slabs always show their face and never stand edge on, to
-- someone looking across the camera's view either (a slab there was one thin upright line).
local ASIDE = CFrame.Angles(0, math.rad(38), 0)
local function level(): Vector3
	return ASIDE * SgKit.viewRight(Vector3.xAxis):Cross(UP)
end

pieces.iceBarrier_frost = function(ctx: Fx.Ctx)
	local feet = Fx.feetOf(ctx)
	local base = CFrame.lookAt(feet, feet + Fx.look(ctx))
	local n, out = 0, 0
	SgKit.over(ctx.seconds, function(u: number): boolean?
		out = u
		return nil
	end)
	local function front(): CFrame?
		if Fx.cut(ctx) then
			return nil
		end
		n += 1
		return CFrame.new(base:PointToWorldSpace(Fx.polar((n % 5 - 2) * 26, 1 + (AHEAD - 0.6) * out, 0.3)))
	end
	Fx.stream(ctx, front, "smoke", c.MIST, 60, ctx.seconds - 0.03, {
		speed = { 0, 0.6 },
		life = { 0.25, 0.4 },
		size = { 1.3, 2.2 },
		alpha = { 0.35, 1 },
		rot = { 0, 360 },
		emission = 0.2,
	})
	SgKit.after(0.1, function()
		-- first splinters, stiff: they stand where they came up
		Fx.stream(ctx, front, "iceShard", c.ICE, 70, ctx.seconds - 0.14, {
			colorSeq = Fx.cs(c.ICE_WHITE, c.ICE, c.ICE_DEEP),
			area = V(1.2, 0.1, 0.6),
			speed = { 0, 0 },
			life = { 0.16, 0.3 },
			sizeSeq = ns(0, 0.3, 0.2, 2.1, 1, 2.1),
			alphaSeq = ns(0, 0, 0.85, 0.1, 1, 1),
			rot = { -28, 28 },
			emission = 0.2,
		})
	end)
end

-- Slab `i` (1 left, 2 middle, 3 right): when it comes, where it stands in the body's frame.
local function slabAt(i: number): (number, Vector3)
	return (i - 1) * BEAT, Fx.polar((2 - i) * 47, AHEAD)
end

pieces.iceBarrier_crack = function(ctx: Fx.Ctx)
	local feet = Fx.feetOf(ctx)
	local base = CFrame.lookAt(feet, feet + Fx.look(ctx))
	local last = 2 * BEAT + RISE
	Fx.light(ctx, base:PointToWorldSpace(V(0, 2.5, -AHEAD)), ctx.color, 18, 1.7, 0.5)
	SgKit.after(last, function()
		Fx.pop(ctx, base:PointToWorldSpace(V(0, 2.6, -AHEAD)), "hitStar", c.ICE_WHITE, 5.5, 0.08)
		-- chips thrown out ahead, tumbling
		Fx.spray(ctx, base * CFrame.new(0, 1.6, -AHEAD), "iceShard", c.ICE, 16, {
			colorSeq = Fx.cs(c.ICE_WHITE, c.ICE, c.ICE_DEEP),
			area = V(6, 2, 0.4),
			normal = Enum.NormalId.Top,
			spread = 60,
			speed = { 7, 15 },
			accel = V(0, -40, 0),
			life = { 0.45, 0.75 },
			size = { 1.3, 0.8 },
			alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -360, 360 },
			emission = 0.25,
		})
	end)
	Fx.dust(ctx, base * CFrame.new(0, 0.5, -AHEAD), c.MIST, 18, 2.4, {
		area = V(6.5, 0.2, 2),
		normal = Enum.NormalId.Top,
		spread = 70,
		speed = { 3, 8 },
		emission = 0.2,
	})
end

pieces.iceBarrier_slabs = function(ctx: Fx.Ctx)
	local on = lasting(ctx)
	local seconds = math.max(1.2, ctx.seconds)
	local look = Fx.look(ctx)
	local feet = SgKit.follow(ctx.caster, "feet")
	local now = 0
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		now = t
		return on()
	end)
	-- the way the wall faces turns into the wheel
	local heading = math.atan2(look.X, look.Z)
	for i = 1, 3 do
		local due, foot = slabAt(i)
		local wallAngle = math.atan2(-foot.X, -foot.Z) -- from the look, + left
		SgKit.after(due, function()
			SgKit.standDisc(
				function(): Vector3?
					local f = if on() then feet() else nil
					if not f then
						return nil
					end
					local t = now - due
					local up = math.clamp(0.45 + 0.55 * t / RISE, 0, 1) -- (half up on its first frame)

					local parted = math.clamp((now - PART) / 0.9, 0, 1)
					parted = parted * parted * (3 - 2 * parted)
					-- from the wall's third of an arc to even thirds of a circle
					local a = heading + wallAngle + (2 - i) * math.rad(120 - 47) * parted
					a += WHEEL * math.max(0, now - PART - 0.3) * parted
					-- they take the blow with him
					local shake = if now > 0.17 and now < 0.36 then 0.16 * math.sin(now * 90) else 0
					local r = AHEAD + 0.6 * parted + shake
					local bob = 0.18 * parted * math.sin(now * 1.7 + i * 2)
					return f.Position
						+ V(
							math.sin(a) * r,
							SLAB * (0.86 * up * (2 - up) - 0.25 * (1 - up)) + 0.35 * parted + bob,
							math.cos(a) * r
						)
				end,
				"iceShard",
				SLAB * (if i == 2 then 1.12 else 1),
				c.ICE:Lerp(c.ICE_WHITE, 0.25),
				{
					normal = level,
					seconds = seconds - due,
					hold = 0.97,
					alpha = 0.12,
					angle = (2 - i) * 9,
					mirror = i == 3,
				}
			)
		end)
	end
	-- icicles in the gaps, gone when the slabs part
	for k, x in { -70, -24, 24, 70 } do
		if ctx.simple and k % 2 == 0 then
			continue
		end
		SgKit.after(BEAT * (k - 1) * 0.7, function()
			local g = feet()
			if not g then
				return
			end
			local frame = CFrame.lookAt(g.Position, g.Position + look)
			local tall = if math.abs(x) > 50 then 2.6 else 3.4
			SgKit.spike(
				frame:PointToWorldSpace(Fx.polar(-x, AHEAD + 0.5)),
				UP + frame:VectorToWorldSpace(Fx.polar(-x, 0.35)),
				tall,
				0.9,
				c.ICE_DEEP:Lerp(c.ICE, 0.55),
				{ grow = 0.05, seconds = PART + 0.15, emission = 0.3, alpha = 0.1 }
			)
		end)
	end
end

pieces.iceBarrier_rime = function(ctx: Fx.Ctx)
	local on = lasting(ctx)
	local seconds = math.max(1.2, ctx.seconds)
	local feet = SgKit.follow(ctx.caster, "feet")
	local g = Fx.feetOf(ctx)
	SgKit.disc(g, "snowflake", 4.6, c.ICE_WHITE:Lerp(c.ICE, 0.4), {
		seconds = 1.9,
		from = 0.3,
		grow = 0.1,
		fadeIn = 0.02,
		alpha = 0.3,
		hold = 0.5,
	})
	local function at(): CFrame?
		return if on() then feet() else nil
	end
	SgKit.after(0.3, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local f = at()
				return if f then f + UP * 0.5 else nil
			end,
			"smoke",
			c.MIST,
			11,
			seconds - 0.9,
			{
				shape = "cylinder",
				area = V(6, 0.2, 6),
				speed = { 0.2, 0.8 },
				life = { 0.7, 1 },
				sizeSeq = ns(0, 1.6, 1, 3),
				alphaSeq = ns(0, 1, 0.3, 0.45, 1, 1),
				rot = { 0, 360 },
				emission = 0.2,
			}
		)
		Fx.stream(
			ctx,
			function(): CFrame?
				local f = at()
				return if f then f + UP * 5.6 else nil
			end,
			"snowflake",
			c.ICE_WHITE,
			9,
			seconds - 1.3,
			{
				shape = "cylinder",
				area = V(6.4, 1, 6.4),
				speed = { 0, 0.4 },
				accel = V(0, -3, 0),
				life = { 1, 1.5 },
				size = { 0.75, 0.4 },
				alphaSeq = ns(0, 1, 0.2, 0.05, 0.75, 0.2, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -60, 60 },
				emission = 0.6,
			}
		)
	end)
end

return { pieces = pieces }
