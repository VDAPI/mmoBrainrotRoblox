--!strict
-- Renew's pieces (Data/SkillFx/renew). The motion: 0.11 both hands scoop leaves, 0.23 they swing up, at the hit (0.35) he
-- breathes over them, 0.48-0.64 the hands draw the wreath closed. The wreath stays for the event's `d`.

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

local FLY = 0.18 -- seconds the leaves fly
local CLOSE = 0.17 -- the wreath closes
local WIDE = 2.45 -- its radius
local CHEST, WAIST = 3.4, 2.4 -- its height, closing and then turning (never at the head: that reads as a halo)
local SETTLED = 0.9 -- seconds after the cast began by which it hangs at the waist
local HIT = 0.35
local DOWN = 0.3 -- the light runs down the body
local LEAVE = 0.25 -- it comes apart at the end

local GREEN = c.HEAL
local GREEN_PALE = c.HEAL:Lerp(c.HOLY_CREAM, 0.55)
local GREEN_DEEP = c.HEAL:Lerp(c.LEAF_DEEP, 0.6)
local GOLD = c.HOLY_PALE

-- One wreath on a body: a second Renew takes the first one's place.
local worn: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any

pieces.renew_cup = function(ctx: Fx.Ctx)
	local cup = Fx.point(ctx, "both")
	local live = math.max(0.1, ctx.seconds - 0.08)
	SgKit.after(0.08, function()
		local now = timer(live)
		-- leaves turning in the cup of the hands
		Fx.stream(
			ctx,
			function(): CFrame?
				local p = cup()
				if not p then
					return nil
				end
				local a = now() * 16 + SgKit.rng:NextInteger(0, 2) * 2.1
				local r = 1.5 - 0.6 * now() / live
				return CFrame.new(p + V(math.cos(a) * r, 0.3, math.sin(a) * r))
			end,
			"leafOne",
			GREEN,
			65,
			live,
			{
				colorSeq = Fx.cs(GREEN_PALE, GREEN, GREEN_DEEP, 0.4),
				speed = { 0, 1 },
				life = { 0.16, 0.26 },
				size = { 1.8, 1.1 },
				rot = { 0, 360 },
				rotSpeed = { -300, 300 },
				emission = 0.4,
			}
		)
		local function middle(): CFrame?
			local p = cup()
			return if p then CFrame.new(p) else nil
		end
		Fx.stream(ctx, middle, "glow", GREEN, 40, live, {
			speed = { 0, 0.2 },
			life = { 0.1, 0.16 },
			size = { 4.2, 3.2 },
			alpha = { 0.4, 1 },
			locked = true,
			emission = 0.55,
		})
		Fx.gather(ctx, middle, "leafOne", GREEN_PALE, 5, 34, live * 0.6, {
			life = { 0.16, 0.24 },
			size = { 1.3, 0.6 },
			parallel = true,
			emission = 0.4,
		})
	end)
end

pieces.renew_breath = function(ctx: Fx.Ctx)
	local model = ctx.target or ctx.caster
	local from = (if ctx.from then SgKit.point(ctx.from, "chest") else nil)
		or SgKit.point(ctx.caster, "both")
		or Fx.body(ctx).Position
	local self = model == ctx.caster and not ctx.from
	local turn = Fx.body(ctx)
	-- a light curve to the ally; on himself the breath goes out before him and comes round
	local function course(u: number): Vector3?
		local to = SgKit.point(model, "feet")
		if not to then
			return nil
		end
		local goal = to + UP * CHEST
		if self then
			local a = math.pi * 1.6 * u
			return from:Lerp(goal, u)
				+ turn.LookVector * math.sin(u * math.pi) * 3.4
				+ turn.RightVector * math.sin(a) * 3.2
		end
		return from:Lerp(goal, u) + (turn.RightVector * 2 + UP * 1.2) * math.sin(u * math.pi)
	end
	SgKit.ribbon(course, FLY, GREEN_PALE, {
		beams = 1,
		band = 0.3,
		width = 1.5,
		life = 0.24,
		to = GREEN,
		emission = 0.5,
		brightness = 1.1,
		head = 0.35,
	})
	local now = timer(FLY + 0.05)
	local function front(): CFrame?
		local p = course(math.clamp(now() / FLY, 0, 1))
		return if p then CFrame.new(p) else nil
	end
	Fx.stream(ctx, front, "leafOne", GREEN, 110, FLY + 0.04, {
		colorSeq = Fx.cs(GREEN_PALE, GREEN, GREEN_DEEP, 0.4),
		area = Vector3.one * 1.2,
		speed = { 1, 5 },
		life = { 0.35, 0.7 },
		size = { 1.7, 0.9 },
		alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		drag = 1.5,
		accel = V(0, -4, 0),
		emission = 0.4,
	})
	Fx.stream(ctx, front, "spark", GOLD, 70, FLY, {
		area = Vector3.one,
		speed = { 1, 4 },
		life = { 0.25, 0.45 },
		size = { 1.4, 0.2 },
	})
end

pieces.renew_wreath = function(ctx: Fx.Ctx)
	local model = ctx.target or ctx.caster
	if not model then
		return
	end
	local who: Model = model
	local mine = (worn[who] or 0) + 1
	SgKit.after(FLY - 0.05, function()
		worn[who] = mine
		local live = math.max(1, ctx.seconds - FLY)
		local now = timer(live)
		local first = SgKit.rng:NextNumber(0, math.pi * 2)
		local function where(u: number, dy: number, wide: number): Vector3?
			if worn[who] ~= mine then
				return nil
			end
			local f = SgKit.point(who, "feet")
			if not f then
				return nil
			end
			local t = now()
			local k = math.clamp((t - CLOSE) / (SETTLED - HIT - FLY + 0.05 - CLOSE), 0, 1)
			local h = CHEST + (WAIST - CHEST) * k * k * (3 - 2 * k)
			-- it breathes with the healing, once a second
			local beat = 1 + 0.08 * math.max(0, math.sin(t * math.pi * 2)) ^ 3
			local r = wide * (1.35 - 0.35 * math.clamp(t / CLOSE, 0, 1)) * beat
			local a = first + u + t * 0.7
			return f + V(math.cos(a) * r, h + dy, math.sin(a) * r)
		end
		-- the stem: two halves growing from one point, one each way
		for _, sign in { -1, 1 } do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", GREEN_DEEP, {
				core = true,
				width = 0.3,
				seconds = live,
				hold = 1 - LEAVE / live,
				alpha = 0,
				emission = 0.15,
				brightness = 1,
				path = {
					fn = function(u: number): Vector3?
						return where(sign * u * math.pi * 1.01, 0, WIDE)
					end,
					u0 = 0,
					u1 = 1,
					grow = CLOSE,
				},
			})
		end
		-- its leaves lie along the stem, one over the next: each row pours from a point running round and round, every leaf
		-- drifts on the way it points, opens, and is covered by its neighbour before it goes
		for row, look in
			{
				{ dy = 0.24, r = WIDE + 0.12, seq = Fx.cs(GREEN_PALE, GREEN, GREEN_DEEP, 0.5), size = 1.5 },
				{
					dy = -0.24,
					r = WIDE - 0.1,
					seq = Fx.cs(GREEN, GREEN:Lerp(GREEN_DEEP, 0.5), GREEN_DEEP, 0.5),
					size = 1.35,
				},
			}
		do
			local spin = 13 + row * 1.7 -- rad/s of the pouring point
			Fx.stream(
				ctx,
				function(): CFrame?
					local a = now() * spin + row * 2
					local p, q =
						where(a, look.dy, look.r), where(a + 0.1, look.dy + 0.03 * (if row == 1 then 1 else -1), look.r)
					return if p and q then CFrame.lookAt(p, q) else nil
				end,
				"leafOne",
				GREEN,
				46,
				live - 0.35,
				{
					normal = Enum.NormalId.Front,
					spread = 7,
					speed = { 1.4, 2 },
					life = { 0.5, 0.7 },
					sizeSeq = ns(0, 0.6, 0.2, look.size, 0.8, look.size, 1, 0.7),
					alphaSeq = ns(0, 0.5, 0.15, 0, 0.75, 0, 1, 1),
					colorSeq = look.seq,
					parallel = true,
					emission = 0.3,
				}
			)
		end
		SgKit.after(live - LEAVE, function()
			local p = where(0, 0, 0)
			if p then
				Fx.ring(ctx, p, "leafOne", GREEN, 14, 7, {
					life = { 0.5, 0.9 },
					size = { 1.3, 0.6 },
					alphaSeq = ns(0, 0.05, 0.6, 0.2, 1, 1),
					drag = 1.5,
					accel = V(0, -7, 0),
					rot = { 0, 360 },
					rotSpeed = { -200, 200 },
					emission = 0.35,
				})
			end
		end)
	end)
end

pieces.renew_bloom = function(ctx: Fx.Ctx)
	local model = ctx.target or ctx.caster
	local chest = SgKit.follow(model, "chest")
	local at = chest()
	if not at then
		return
	end
	-- the first healing shows at the hit: light runs down the body, shoulders to feet
	local feet = SgKit.follow(model, "feet")
	local now = timer(DOWN + 0.05)
	local function running(): CFrame?
		local f = feet()
		return if f then CFrame.new(f.Position + UP * (4.3 - 3.9 * math.clamp(now() / DOWN, 0, 1))) else nil
	end
	Fx.stream(ctx, running, "glow", GREEN, 60, DOWN, {
		colorSeq = Fx.cs(GREEN_PALE, GREEN, GREEN, 0.3),
		speed = { 0, 0.2 },
		life = { 0.26, 0.36 },
		size = { 3.6, 4.4 },
		alpha = { 0.6, 1 },
		emission = 0.55,
		zOffset = 0.8,
	})
	Fx.stream(ctx, running, "spark", GOLD, 80, DOWN, {
		area = V(2.6, 0.4, 2.6),
		dir = -UP,
		spread = 4,
		speed = { 5, 9 },
		life = { 0.2, 0.35 },
		size = { 2, 0.6 },
		parallel = true,
		emission = 0.7,
	})
	SgKit.after(FLY + CLOSE - 0.05, function()
		local p = chest()
		local f = SgKit.point(model, "feet")
		if not p or not f then
			return
		end
		Fx.pop(ctx, p.Position - UP * 0.6, "rays", GREEN_PALE, 5.5, 0.1, { emission = 0.6 })
		Fx.light(ctx, p.Position + UP, GREEN_PALE, 17, 1.6, 0.6)
		SgKit.disc(f, "glow", 5, GREEN, { seconds = 1, from = 0.4, grow = 0.2, fadeIn = 0.02, alpha = 0.35 })
		Fx.ring(ctx, f + UP * CHEST, "leafOne", GREEN_PALE, 14, 15, {
			colorSeq = Fx.cs(GREEN_PALE, GREEN, GREEN_DEEP, 0.4),
			drag = 3.5,
			accel = V(0, -5, 0),
			life = { 0.6, 1 },
			size = { 1.7, 0.8 },
			alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -220, 220 },
			emission = 0.4,
		})
		Fx.spray(ctx, f + UP * 0.8, "spark", GOLD, 14, {
			area = V(4, 1.5, 4),
			dir = UP,
			spread = 6,
			speed = { 5, 10 },
			drag = 1.6,
			life = { 0.5, 0.9 },
			size = { 1.8, 0.3 },
			parallel = true,
		})
	end)
end

return { pieces = pieces }
