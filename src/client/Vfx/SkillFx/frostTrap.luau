--!strict
-- Frost Trap's pieces (Data/SkillFx/frostTrap). The motion: the right hand takes the trap off the belt (0.07), swings it out
-- flat beside the body (0.16) and slams it into the ground (0.35, the hit), presses it home (0.41) and is snatched away.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local SNAP = 0.12 -- seconds from the trigger to the jaws shut
local BREAK = 1.35 -- when they break
local FROST = c.ICE:Lerp(c.ICE_WHITE, 0.45)

pieces.frostTrap_carry = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "r")
	local live = math.max(0.05, ctx.seconds - 0.08)
	SgKit.after(0.05, function()
		Fx.stream(ctx, hand, "smoke", c.MIST, 50, live, {
			area = V(0.8, 0.8, 0.8),
			speed = { 0.5, 2 },
			life = { 0.25, 0.42 },
			size = { 0.9, 2.2 },
			alpha = { 0.35, 1 },
			rot = { 0, 360 },
			accel = V(0, -6, 0),
			emission = 0.25,
		})
		Fx.stream(ctx, hand, "snowflake", FROST, 60, live, {
			area = V(1, 1, 1),
			speed = { 1, 4 },
			life = { 0.35, 0.6 },
			size = { 0.85, 0.3 },
			rot = { 0, 360 },
			rotSpeed = { -180, 180 },
			accel = V(0, -14, 0),
		})
	end)
	Fx.beat(ctx, 0.19, function()
		local at = hand()
		if at then
			Fx.pop(ctx, at.Position, "star", c.ICE_WHITE, 4, 0.12)
		end
	end)
end

pieces.frostTrap_arm = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local palm = SgKit.point(ctx.caster, "r")
	local from = if palm then SgKit.ground(palm) else g
	-- (a trap set by something else than this hand has no vein)
	if (from - g).Magnitude > 0.6 and (from - g).Magnitude < 8 then
		for i = 1, if ctx.simple then 1 else 3 do
			local points = SgKit.jagged(from + UP * 0.15, g + UP * 0.15, 4, 0.5)
			local curve = SgKit.curve(points)
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if i == 1 then c.ICE_WHITE else c.ICE, {
				core = true,
				width = 0.55 - i * 0.1,
				width1 = 0.2,
				seconds = 0.6,
				hold = 0.4,
				emission = 0.7,
				brightness = 1.3,
				path = { fn = curve, u0 = 0, u1 = 1, grow = 0.08 },
			})
		end
	end
	Fx.ring(ctx, from + UP * 0.4, "smoke", c.MIST, 16, 15, {
		drag = 4,
		life = { 0.35, 0.6 },
		sizeSeq = ns(0, 0.8, 0.4, 2, 1, 2.6),
		alphaSeq = ns(0, 0.2, 0.4, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0.15,
	})
	SgKit.after(0.06, function()
		-- pressed home
		SgKit.disc(g, "snowflake", 3.4, FROST, { seconds = 1.4, from = 0.2, grow = 0.12, fadeIn = 0.02, alpha = 0.1 })
		Fx.pop(ctx, g + UP * 0.7, "star", c.ICE_WHITE, 4.5, 0.1)
		Fx.spray(ctx, g + UP * 0.3, "iceShard", FROST, 12, {
			dir = UP,
			spread = 50,
			speed = { 9, 18 },
			life = { 0.4, 0.65 },
			size = { 1, 0.6 },
			accel = V(0, -42, 0),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
		})
		Fx.light(ctx, g + UP * 1.5, c.ICE, 11, 1.4, 0.3)
	end)
end

pieces.frostTrap_rush = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	SgKit.disc(
		g,
		"swirl",
		r * 0.3,
		c.ICE,
		{ seconds = SNAP + 0.03, from = 3.3, grow = 0.9, fadeIn = 0.01, alpha = 0.1, spin = 9 }
	)
	Fx.gather(ctx, SgKit.fixedFrame(g + UP), "snowflake", FROST, r, 320, 0.06, {
		life = { 0.09, 0.13 },
		size = { 1.4, 0.5 },
		rot = { 0, 360 },
	})
	SgKit.after(SNAP, function()
		Fx.pop(ctx, g + UP * 3.4, "hitStar", c.ICE_WHITE, 7, 0.08)
		Fx.pop(ctx, g + UP * 2.4, "glow", c.ICE, 9, 0.2, { emission = 0.3 })
		Fx.light(ctx, g + UP * 3, c.ICE, 20, 2, 0.5)
	end)
end

type Fang = { frame: CFrame, tall: number, wide: number, parts: { BasePart } }

pieces.frostTrap_jaws = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local ring = ctx.radius * 0.55
	local n = if ctx.simple then 4 else 6
	local fangs: { Fang } = {}
	for i = 1, n do
		local a = i / n * math.pi * 2
		local foot = SgKit.ground(g + V(math.cos(a) * ring, 0, math.sin(a) * ring)) - UP * 0.2
		-- big and small in turn, like teeth
		local tall = ctx.radius * (if i % 2 == 0 then 1.12 else 0.8)
		local wide = tall * 0.2
		local tint = if i % 2 == 0 then c.ICE:Lerp(c.ICE_DEEP, 0.2) else FROST
		local fang: Fang = { frame = CFrame.lookAt(foot, V(g.X, foot.Y, g.Z)), tall = tall, wide = wide, parts = {} }
		-- two wedges back to back are a blade, two blades crossed a spike
		for k = 1, 4 do
			fang.parts[k] = Pool.part("Wedge", tint, V(wide * 0.3, tall, wide), Enum.Material.Glass, 0.15)
		end
		fangs[i] = fang
	end
	local function put(lean: number, grown: number, shake: number)
		for i, fang in fangs do
			local wobble = shake * math.sin(i * 2.4)
			local f = fang.frame * CFrame.Angles(math.rad(-lean + wobble), 0, 0)
			for k, part in fang.parts do
				local s = if k % 2 == 1 then 1 else -1
				part.Size = V(fang.wide * 0.3, fang.tall * grown, fang.wide)
				part.CFrame = f
					* CFrame.Angles(0, if k > 2 then math.pi / 2 else 0, 0)
					* CFrame.new(s * fang.wide / 2, fang.tall * grown / 2, 0)
					* CFrame.Angles(0, -s * math.pi / 2, 0)
			end
		end
	end
	put(-70, 0.2, 0)
	SgKit.over(BREAK, function(_u: number, t: number)
		if t < SNAP then
			-- they lie open round the prey, then snap shut faster and faster
			local u = t / SNAP
			put(-70 + 103 * u ^ 2.2, 0.35 + 0.65 * u, 0)
		else
			-- a bite, a rebound, held
			local s = t - SNAP
			-- (then clearer: the prey shows through)
			if s < 0.35 then
				for _, fang in fangs do
					for _, part in fang.parts do
						part.Transparency = 0.15 + 0.35 * s / 0.35
					end
				end
			end
			put(33 - 11 * math.min(1, s / 0.1), 1, if s < 0.3 then 4 * (1 - s / 0.3) * math.cos(s * 80) else 0)
		end
		return nil
	end, function()
		for _, fang in fangs do
			for _, part in fang.parts do
				Pool.release(part)
			end
		end
	end)
	-- light along the big fangs while they shut
	if not ctx.simple then
		for i = 2, n, 2 do
			local fang = fangs[i]
			SgKit.beam(Vector3.zero, UP, "trailSoft", c.ICE_WHITE, {
				core = true,
				width = 0.35,
				width1 = 0.08,
				seconds = SNAP + 0.32,
				hold = 0.35,
				brightness = 1.3,
				follow = function(): (Vector3?, Vector3?)
					local a, b = fang.parts[1], fang.parts[2]
					if not a.Parent then
						return nil, nil
					end
					local mid = (a.Position + b.Position) / 2
					local up = a.CFrame.UpVector * a.Size.Y / 2
					return mid - up * 0.8, mid + up
				end,
			})
		end
	end
	SgKit.after(SNAP, function()
		Fx.spray(ctx, g + UP * 4.4, "iceShard", FROST, 22, {
			spread = 180,
			speed = { 12, 34 },
			drag = 1.5,
			life = { 0.45, 0.8 },
			size = { 1.5, 0.8 },
			accel = V(0, -46, 0),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
		})
	end)
	SgKit.after(BREAK, function()
		-- they fall to pieces where they stood
		Fx.spray(ctx, CFrame.new(g + UP * 3), "iceShard", c.ICE, 30, {
			area = V(ring * 1.6, 5, ring * 1.6),
			spread = 180,
			speed = { 3, 12 },
			life = { 0.5, 0.8 },
			size = { 1.8, 0.9 },
			accel = V(0, -40, 0),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
		})
	end)
end

pieces.frostTrap_rime = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	SgKit.after(SNAP, function()
		SgKit.disc(g, "cracks", r, FROST, { seconds = 1.9, from = 0.35, grow = 0.07, fadeIn = 0.02, alpha = 0.15 })
		-- (drag 3: about speed x 0.3 in this time) the frost dies at the true edge
		Fx.ring(ctx, g + UP * 0.7, "smoke", c.MIST, 32, r * 3.6, {
			drag = 3,
			spread = 3,
			life = { 0.4, 0.55 },
			sizeSeq = ns(0, 1, 0.5, 2.6, 1, 3),
			alphaSeq = ns(0, 0.1, 0.5, 0.35, 1, 1),
			rot = { 0, 360 },
			emission = 0.2,
		})
		Fx.ring(ctx, g + UP * 0.9, "snowflake", c.ICE_WHITE, 26, r * 4, {
			drag = 3,
			spread = 10,
			speed = { r * 2, r * 4.6 },
			life = { 0.5, 0.9 },
			size = { 1.2, 0.4 },
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.5), "smoke", c.MIST, 18, 1.1, {
			area = V(r * 1.5, 0.3, r * 1.5),
			spread = 60,
			speed = { 0.5, 2 },
			life = { 0.7, 1.1 },
			size = { 1.8, 3.2 },
			alphaSeq = ns(0, 1, 0.2, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0.15,
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 5.5), "snowflake", c.ICE_WHITE, 26, 1.1, {
			area = V(r * 1.3, 2, r * 1.3),
			normal = Enum.NormalId.Bottom,
			spread = 25,
			speed = { 1.5, 4 },
			life = { 0.7, 1.1 },
			size = { 0.7, 0.4 },
			rot = { 0, 360 },
			rotSpeed = { -90, 90 },
		})
	end)
end

return { pieces = pieces }
