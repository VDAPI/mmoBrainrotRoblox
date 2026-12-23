--!strict
-- Miracle's pieces (Data/SkillFx/miracle). The motion: 0.26 the free hand closes on a thread from the sky, 0.40-0.60 loops
-- hanging back on it until the heal, 0.08 after which one long pull brings it down. The prayer's time is ctx.seconds.

local Clock = require(script.Parent.Parent.Clock)
local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)
local Textures = require(script.Parent.Parent.Textures)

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
local REACH = 6.5 -- radius of the crown and the pool
local CROWN = 0.48 -- seconds until the crown has fallen back
local PULL = 240 -- studs/s2 that pulls it down
local TALL, LOW = 60, 47 -- studs/s: jets of 7 studs and of 4
local JETS = 7 -- jets that are beams, as many between them are poured of streaks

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

-- One pooled emitter dressed by hand, for what SgKit's sprays cannot do: single particles left at (or thrown from) places
-- of their own by one emitter, or held to a moving frame. `put(holder, e)` emits; `follow` (optional) moves the holder.
local function emitter(
	key: string,
	color: Color3,
	seconds: number,
	o: {
		size: NumberSequence,
		alpha: NumberSequence,
		life: number,
		to: Color3?,
		speed: number?,
		accel: Vector3?,
		emission: number,
		squash: number?,
		zOffset: number?,
		locked: boolean?,
		along: boolean?, -- turned along its flight
	},
	put: (holder: BasePart, e: ParticleEmitter) -> (),
	follow: ((t: number) -> CFrame?)?,
	each: ((holder: BasePart, e: ParticleEmitter, t: number) -> ())?
)
	if Pool.inViewport() then
		return
	end
	local holder = Pool.holder("emitter", key)
	local e = if holder then Pool.child(holder) else nil
	if not holder or not e or not e:IsA("ParticleEmitter") then
		if holder then
			Pool.releaseHolder(holder)
		end
		return
	end
	local h: BasePart, em: ParticleEmitter = holder, e
	h.Size = Vector3.one * 0.2
	Textures.particle(em, key, o.emission)
	em.Color = ColorSequence.new(color, o.to or color)
	em.Lifetime = NumberRange.new(o.life)
	em.Speed = NumberRange.new(o.speed or 0)
	em.SpreadAngle = Vector2.zero
	em.Acceleration = o.accel or Vector3.zero
	em.Drag = 0
	em.Size = o.size
	em.Transparency = o.alpha
	em.EmissionDirection = Enum.NormalId.Front
	em.Orientation = if o.along
		then Enum.ParticleOrientation.VelocityParallel
		else Enum.ParticleOrientation.FacingCamera
	em.Squash = NumberSequence.new(o.squash or 0)
	em.Rotation = NumberRange.new(0)
	em.RotSpeed = NumberRange.new(0)
	em.ZOffset = o.zOffset or 0
	em.Brightness = 1
	em.LightEmission = o.emission
	em.LightInfluence = if o.emission > 0 then 0 else 1
	em.VelocityInheritance = 0
	em.LockedToPart = o.locked == true
	em.TimeScale = if Clock.frozen() then 0 else 1
	local first = if follow then follow(0) else nil
	if first then
		h.CFrame = first
	end
	put(h, em)
	local done = false
	local function finish()
		if not done then
			done = true
			em:Clear()
			em.LockedToPart = false
			Pool.releaseHolder(h)
		end
	end
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		if follow then
			local f = follow(t)
			if not f then
				finish()
				return false
			end
			h.CFrame = f
		end
		if each then
			each(h, em, t)
		end
		return nil
	end, finish)
end

-- The drop, the same body from every side: a green skin, a pale heart low in it, one gleam. `place(t)` its middle,
-- `grown` its height over its life (NumberSequence); one particle each, held to it.
local function drop(ctx: Fx.Ctx, place: (t: number) -> Vector3?, seconds: number, grown: { number }, squash: number)
	local function sized(k: number): NumberSequence
		local keys = table.clone(grown)
		for i = 2, #keys, 2 do
			keys[i] *= k
		end
		return ns(table.unpack(keys))
	end
	local layers = {
		{ key = "flame", tint = GREEN:Lerp(c.LEAF_DEEP, 0.15), k = 1, y = 0, alpha = 0.1, emission = 0.3 },
		{ key = "flame", tint = GREEN_PALE, k = 0.66, y = -0.1, alpha = 0.15, emission = 0.5 },
		{ key = "glow", tint = c.HOLY_CREAM, k = 0.3, y = -0.2, alpha = 0.05, emission = 0.8 },
	}
	for i, layer in layers do
		if ctx.simple and i == 2 then
			continue
		end
		local top = 0
		for j = 2, #grown, 2 do
			top = math.max(top, grown[j])
		end
		emitter(layer.key, layer.tint, seconds, {
			size = sized(layer.k),
			alpha = ns(0, 1, 0.08, layer.alpha, 1, layer.alpha),
			life = seconds + 0.05,
			emission = layer.emission,
			squash = squash,
			zOffset = i * 0.6,
			locked = true,
		}, function(_h: BasePart, e: ParticleEmitter)
			e:Emit(1)
		end, function(t: number): CFrame?
			local p = place(t)
			local u = math.clamp(t / seconds, 0, 1)
			return if p then CFrame.new(p + UP * layer.y * (grown[2] + (top - grown[2]) * u)) else nil
		end)
	end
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
		drop(ctx, middle, span, { 0, 1.8, 0.3, 4.4, 0.7, 6.6, 1, 7.4 }, -0.12)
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
	drop(ctx, middle, FALL, { 0, 7.4, 1, 7.8 }, -0.35)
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
		Fx.light(ctx, f + UP * 4, GOLD, 34, 2.2, 1)
		-- the crown: jets of light thrown up and out, 0.6 wide where they leave the ground and nothing at their heads, where
		-- each carries a drop on the same course; tall and low by turns, all fallen back by CROWN
		local first = SgKit.rng:NextNumber(0, math.pi * 2)
		local fall = -UP * PULL
		local throws: { { from: Vector3, dir: Vector3, speed: number } } = {}
		for i = 1, JETS * 2 do
			local a = first + (i + SgKit.rng:NextNumber(-0.25, 0.25)) / (JETS * 2) * math.pi * 2
			local tall = i % 4 < 2 -- (beams and poured ones each have both)
			local tilt = math.rad(if tall then SgKit.rng:NextNumber(74, 82) else SgKit.rng:NextNumber(62, 70))
			local flat = V(math.cos(a), 0, math.sin(a))
			throws[i] = {
				from = f + flat * (if i % 2 == 0 then 1.2 else 1.9) + UP * 0.2,
				dir = (flat * math.cos(tilt) + UP * math.sin(tilt)).Unit,
				speed = if tall then TALL else LOW,
			}
		end
		local now = timer(CROWN)
		for i, one in throws do
			if i % 2 == 1 or (ctx.simple and i % 4 == 0) then
				continue
			end
			SgKit.beam(one.from, one.from, "trailSoft", if i % 6 == 0 then GOLD else GREEN_PALE, {
				core = true,
				width = 0.8,
				width1 = 0.08,
				seconds = CROWN,
				hold = 0.6,
				alpha = 0.3,
				ends = 0.12,
				emission = 0.5,
				brightness = 1.1,
				path = {
					fn = function(u: number): Vector3?
						local t = math.max(0.02, now())
						local tail = math.clamp((t - 0.26) / (CROWN - 0.26), 0, 0.9) * t
						local k = tail + (t - tail) * u
						return one.from + one.dir * one.speed * k + fall * (k * k / 2)
					end,
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			})
		end
		-- a drop at every head; the jets between the thick ones are drops with a streak behind them (below)
		for _, speed in { TALL, LOW } do
			emitter("glow", c.HOLY_CREAM, CROWN + 0.05, {
				size = ns(0, 0.8, 0.3, 1.5, 0.8, 1.3, 1, 0.5),
				alpha = ns(0, 0.1, 0.7, 0.1, 1, 1),
				life = CROWN,
				to = GREEN,
				speed = speed,
				accel = fall,
				emission = 0.6,
				zOffset = 0.5,
			}, function(h: BasePart, e: ParticleEmitter)
				for i, one in throws do
					if one.speed == speed and not (ctx.simple and i % 2 == 0) then
						h.CFrame = CFrame.lookAt(one.from, one.from + one.dir)
						e:Emit(1)
					end
				end
			end)
		end
		if not ctx.simple then
			for _, speed in { TALL, LOW } do
				local poured = 0
				emitter(
					"spark",
					GREEN_PALE,
					CROWN + 0.18,
					{
						size = ns(0, 2.6, 0.5, 2.2, 1, 0.8),
						alpha = ns(0, 0.35, 0.7, 0.45, 1, 1),
						life = CROWN,
						to = GREEN,
						speed = speed,
						accel = fall,
						emission = 0.5,
						along = true,
					},
					function() end,
					nil,
					function(h: BasePart, e: ParticleEmitter, t: number)
						-- (every 0.02 s for 0.16 s, whatever the frame rate)
						while poured < 8 and t >= poured * 0.02 do
							poured += 1
							for i, one in throws do
								if one.speed == speed and i % 2 == 0 then
									h.CFrame = CFrame.lookAt(one.from, one.from + one.dir)
									e:Emit(1)
								end
							end
						end
					end
				)
			end
		end
		-- the body of the one it fell on is all light for a moment
		Fx.spray(ctx, f + UP * 2.7, "glow", c.HOLY_CREAM, 1, {
			speed = { 0, 0 },
			life = { 0.24, 0.24 },
			size = { 6, 6.6 },
			alphaSeq = ns(0, 0.35, 0.6, 0.45, 1, 1),
			exact = true,
			squash = -0.25,
			emission = 0.6,
			zOffset = 1,
		})
		Fx.spray(ctx, f + UP * 0.6, "spark", GREEN_PALE, 12, {
			colorSeq = Fx.cs(c.HOLY_CREAM, GOLD, GREEN, 0.4),
			dir = UP,
			spread = 34,
			speed = { 20, 34 },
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
			seconds = 1.7,
			from = 0.35,
			grow = 0.1,
			fadeIn = 0.02,
			alpha = 0.08,
			hold = 0.55,
			lift = 0.1,
		})
		-- the edge of the pool runs out and stands there
		SgKit.disc(f, "ring", REACH, GREEN_PALE, {
			seconds = 1.6,
			from = 0.15,
			grow = 0.22,
			fadeIn = 0.02,
			alpha = 0.15,
			hold = 0.45,
			lift = 0.2,
			edge = true,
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
	SgKit.after(FALL + 0.16, function()
		local f = feet()
		Fx.spray(ctx, f + UP * 0.6, "glow", GREEN, 12, {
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
