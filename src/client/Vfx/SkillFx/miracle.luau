--!strict
-- Miracle's pieces (Data/SkillFx/miracle). The motion: 0.26 the free hand closes on a thread from the sky, 0.40-0.60 loops
-- hanging back on it until the heal, 0.08 after which one long pull brings it down. The prayer's time is ctx.seconds.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

-- Seconds since the call (up to `seconds`), read every frame.
local function timer(seconds: number): () -> number
	local now = 0
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	return function(): number
		return now
	end
end

local HANG = 11.5 -- studs over the ground the drop hangs
local FALL = 0.12 -- seconds it falls
local REACH = 6 -- radius of the crown and the pool

local GREEN = c.HEAL
local GREEN_PALE = c.HEAL:Lerp(c.HOLY_CREAM, 0.6)
local GOLD = c.HOLY_PALE

-- The feet of the one the miracle is for (where they were, once gone).
local function feetOf(ctx: Fx.Ctx): () -> Vector3
	local model = ctx.target or ctx.caster
	local last = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	return function(): Vector3
		last = SgKit.point(model, "feet") or last
		return last
	end
end

-- The drop: one soft picture with a point on top, facing the camera; `place(t)` its middle, `tall(t)` its height.
local function drop(place: () -> Vector3?, seconds: number, tall: number, aspect: number, from: number)
	SgKit.standDisc(place, "flame", tall / 2 / aspect, GREEN_PALE, {
		seconds = seconds,
		from = from,
		grow = 1,
		fadeIn = 0.05,
		alpha = 0,
		aspect = aspect,
		hold = 1,
	})
end

pieces.miracle_thread = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	local live = ctx.seconds
	SgKit.after(0.1, function()
		local now = timer(live)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", GOLD, {
			core = true,
			width = 0.32,
			width1 = 0.22,
			seconds = live - 0.1,
			hold = 1,
			alpha = 0.05,
			emission = 0.7,
			brightness = 1.3,
			follow = function(): (Vector3?, Vector3?)
				local h = hand()
				if not h then
					return nil, nil
				end
				local top = h.Position + V(0, 40, 0)
				local down = math.clamp(now() / 0.15, 0, 1)
				return top, top:Lerp(h.Position, down)
			end,
		})
	end)
	Fx.stream(ctx, hand, "glow", GOLD, 45, live - 0.04, {
		speed = { 0, 0.3 },
		life = { 0.12, 0.18 },
		size = { 1.8, 2.6 },
		alpha = { 0.3, 1 },
		locked = true,
		emission = 0.6,
	})
	-- every pull sends a brighter knot down the thread
	local at = 0.3
	while at < live - 0.2 do
		SgKit.after(at, function()
			local run = timer(0.2)
			Fx.stream(
				ctx,
				function(): CFrame?
					local h = hand()
					return if h then CFrame.new(h.Position + UP * 13 * (1 - run() / 0.2)) else nil
				end,
				"spark",
				c.HOLY_CREAM,
				70,
				0.2,
				{ speed = { 0, 0.4 }, life = { 0.1, 0.16 }, size = { 2.2, 1 }, emission = 0.8 }
			)
		end)
		at += 0.2
	end
end

pieces.miracle_swell = function(ctx: Fx.Ctx)
	local feet = feetOf(ctx)
	local live = ctx.seconds
	local start = 0.22
	SgKit.after(start, function()
		if Fx.cut(ctx) then
			return
		end
		local span = live - start
		local now = timer(span)
		local function size(): number
			local u = math.clamp(now() / span, 0, 1)
			return 0.25 + 0.75 * (1 - (1 - u) * (1 - u))
		end
		local function middle(): Vector3?
			return if Fx.cut(ctx) then nil else feet() + UP * (HANG + 0.15 * math.sin(now() * 9))
		end
		drop(middle, span, 7, 1.35, 0.25)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", GOLD, {
			core = true,
			width = 0.12,
			width1 = 0.25,
			seconds = span,
			hold = 1,
			alpha = 0.25,
			emission = 0.6,
			follow = function(): (Vector3?, Vector3?)
				local m = middle()
				if not m then
					return nil, nil
				end
				return m + UP * 28, m + UP * 3.1 * size()
			end,
		})
		local function frame(): CFrame?
			local m = middle()
			return if m then CFrame.new(m - UP * 1.2 * size()) else nil
		end
		for i, share in { 0, 0.34, 0.68 } do
			SgKit.after(share * span, function()
				Fx.stream(ctx, frame, "glow", if i == 3 then GREEN_PALE else GREEN, 30, span * 0.34 - 0.03, {
					speed = { 0, 0.2 },
					life = { 0.13, 0.17 },
					size = { 1.6 + i * 1.7, 1.8 + i * 1.9 },
					alpha = { 0.5, 0.85 },
					locked = true,
					emission = 0.6,
				})
			end)
		end
		Fx.gather(ctx, frame, "spark", GOLD, 5.5, 55, span - 0.2, {
			life = { 0.25, 0.4 },
			size = { 1.4, 0.4 },
			parallel = true,
		})
		-- its light waits on the ground
		SgKit.disc(feet(), "glow", REACH, GREEN, {
			seconds = span,
			from = 0.3,
			grow = 0.95,
			fadeIn = 0.4,
			alpha = 0.55,
			hold = 1,
			follow = function(): Vector3?
				return if Fx.cut(ctx) then nil else feet()
			end,
		})
	end)
end

pieces.miracle_fall = function(ctx: Fx.Ctx)
	local feet = feetOf(ctx)
	local now = timer(FALL)
	local function middle(): Vector3
		local u = math.clamp(now() / FALL, 0, 1)
		return feet() + UP * (HANG + (2.6 - HANG) * u * u)
	end
	drop(middle, FALL, 9.5, 1.9, 0.75)
	Fx.stream(
		ctx,
		function(): CFrame?
			return CFrame.new(middle())
		end,
		"glow",
		GREEN_PALE,
		90,
		FALL,
		{ speed = { 0, 0.3 }, life = { 0.08, 0.14 }, size = { 4.2, 2 }, alpha = { 0.2, 1 }, emission = 0.7 }
	)
	-- the thread snaps white and whips up
	local hand = SgKit.point(ctx.caster, "l")
	if hand then
		local h: Vector3 = hand
		local up = timer(0.4)
		SgKit.beam(h, h, "trailSoft", c.HOLY_CREAM, {
			core = true,
			width = 0.5,
			width1 = 0.15,
			seconds = 0.4,
			hold = 0.2,
			follow = function(): (Vector3?, Vector3?)
				return h + UP * 40, h + UP * 34 * (up() / 0.4) ^ 2
			end,
		})
		Fx.sparks(ctx, h, GOLD, 10, 14, { life = { 0.2, 0.4 }, size = { 1.2, 0.2 } })
	end
	-- the body is lit from within at the heal's own moment
	Fx.spray(ctx, feet() + UP * 2.9, "glow", GREEN, 1, {
		speed = { 0, 0 },
		life = { 0.9, 0.9 },
		sizeSeq = ns(0, 5, 0.2, 8, 1, 9),
		alphaSeq = ns(0, 0.35, 0.4, 0.5, 1, 1),
		exact = true,
		emission = 0.5,
	})
	Fx.light(ctx, feet() + UP * 5, GREEN_PALE, 22, 1.6, 0.3)
end

pieces.miracle_crown = function(ctx: Fx.Ctx)
	local feet = feetOf(ctx)
	SgKit.after(FALL, function()
		local f = feet()
		Fx.pop(ctx, f + UP * 2, "rays", c.HOLY_CREAM, 11, 0.1, { emission = 0.7 })
		Fx.light(ctx, f + UP * 4, GOLD, 34, 2.2, 1)
		-- the crown: tongues thrown up and out, their ends curling over
		local lists = {}
		for i = 1, 6 do
			local a = (i + 0.25) / 6 * math.pi * 2
			local k = if i % 2 == 0 then 0.82 else 1
			local function p(r: number, y: number): Vector3
				return V(math.cos(a) * r * REACH * k, y * k, math.sin(a) * r * REACH * k)
			end
			lists[i] = { p(0.16, -0.8), p(0.42, 2.7), p(0.66, 5.4), p(0.95, 6.6), p(1.14, 5.2) }
		end
		for i, list in lists do
			if ctx.simple and i % 2 == 0 then
				continue
			end
			local line = SgKit.curve(list)
			SgKit.beam(f, f, "trailSoft", if i % 2 == 0 then GREEN else GOLD, {
				core = true,
				width = 1.5,
				width1 = 0.12,
				seconds = 0.62,
				hold = 0.3,
				alpha = 0.12,
				emission = 0.55,
				brightness = 1.15,
				path = {
					fn = function(u: number): Vector3?
						return f + line(u)
					end,
					u0 = 0,
					u1 = 1,
					grow = 0.13,
				},
			})
		end
		-- drops break off the ends of the tongues
		SgKit.after(0.13, function()
			local k = 0
			Fx.stream(
				ctx,
				function(): CFrame?
					k += 1
					return CFrame.new(f + lists[k % #lists + 1][4])
				end,
				"glow",
				GOLD,
				110,
				0.16,
				{
					colorSeq = Fx.cs(c.HOLY_CREAM, GREEN_PALE, GREEN, 0.5),
					speed = { 1, 6 },
					accel = V(0, -24, 0),
					life = { 0.45, 0.8 },
					size = { 1.2, 0.5 },
					alpha = { 0, 0.7 },
					emission = 0.6,
				}
			)
		end)
		Fx.spray(ctx, f + UP * 0.6, "spark", GREEN_PALE, 34, {
			colorSeq = Fx.cs(c.HOLY_CREAM, GOLD, GREEN, 0.4),
			dir = UP,
			spread = 48,
			speed = { 18, 34 },
			accel = V(0, -46, 0),
			life = { 0.7, 1.15 },
			size = { 2.2, 0.7 },
			parallel = true,
		})
		Fx.ring(ctx, f + UP * 0.6, "smoke", GREEN_PALE, 22, 26, {
			drag = 4,
			life = { 0.5, 0.8 },
			sizeSeq = ns(0, 1.2, 1, 3.2),
			alphaSeq = ns(0, 0.45, 0.5, 0.6, 1, 1),
			rot = { 0, 360 },
			emission = 0.35,
		})
	end)
end

pieces.miracle_pool = function(ctx: Fx.Ctx)
	local feet = feetOf(ctx)
	SgKit.after(FALL, function()
		local f = feet()
		SgKit.disc(f, "glow", REACH * 1.5, GREEN, {
			seconds = 1.9,
			from = 0.35,
			grow = 0.12,
			fadeIn = 0.02,
			alpha = 0.12,
			hold = 0.35,
			lift = 0.1,
		})
		SgKit.disc(f, "ring", REACH * 1.25, GOLD, {
			seconds = 0.8,
			from = 0.15,
			grow = 0.7,
			fadeIn = 0.02,
			alpha = 0.05,
			hold = 0.4,
			lift = 0.2,
		})
		Fx.stream(ctx, SgKit.fixedFrame(f + UP * 0.4), "spark", GOLD, 45, 1.2, {
			area = V(REACH * 1.7, 0.1, REACH * 1.7),
			dir = UP,
			spread = 6,
			speed = { 1, 3 },
			life = { 0.3, 0.5 },
			size = { 1, 0.2 },
			parallel = true,
		})
	end)
end

pieces.miracle_rise = function(ctx: Fx.Ctx)
	local feet = feetOf(ctx)
	-- the hand opens and what fell rises again
	SgKit.after(FALL + 0.24, function()
		local f = feet()
		Fx.spray(ctx, f + UP * 0.6, "glow", GREEN, 14, {
			colorSeq = Fx.cs(c.HOLY_CREAM, GREEN, GOLD, 0.4),
			area = V(REACH * 1.3, 0.4, REACH * 1.3),
			dir = UP,
			spread = 5,
			speed = { 5, 11 },
			drag = 0.6,
			life = { 0.9, 1.5 },
			sizeSeq = ns(0, 0.5, 0.2, 1.3, 1, 0.3),
			alphaSeq = ns(0, 0.3, 0.6, 0.15, 1, 1),
			exact = not ctx.simple,
			emission = 0.65,
		})
		Fx.spray(ctx, f + UP * 0.6, "spark", GOLD, 22, {
			area = V(REACH * 1.6, 0.4, REACH * 1.6),
			dir = UP,
			spread = 4,
			speed = { 7, 16 },
			drag = 0.8,
			life = { 0.7, 1.3 },
			size = { 2, 0.4 },
			parallel = true,
		})
		Fx.spray(ctx, f + UP * 0.6, "leafOne", GREEN_PALE, 10, {
			area = V(REACH * 1.2, 0.4, REACH * 1.2),
			dir = UP,
			spread = 20,
			speed = { 5, 9 },
			drag = 1,
			life = { 1, 1.5 },
			size = { 1.1, 0.8 },
			alphaSeq = ns(0, 0.1, 0.6, 0.2, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -140, 140 },
			emission = 0.45,
		})
	end)
end

return { pieces = pieces }
