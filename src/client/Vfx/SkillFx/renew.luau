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
local WIDE = 2.6 -- its radius
local SHOULDERS, WAIST = 4.9, 3 -- its height, closing and then turning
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
		local goal = to + UP * SHOULDERS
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
			local k = math.clamp((t - CLOSE - 0.12) / 0.5, 0, 1)
			local h = SHOULDERS + (WAIST - SHOULDERS) * k * k * (3 - 2 * k)
			-- it breathes with the healing, once a second
			local beat = 1 + 0.07 * math.max(0, math.sin(t * math.pi * 2)) ^ 3
			local r = wide * (1.25 - 0.25 * math.clamp(t / CLOSE, 0, 1)) * beat
			local a = first + u + t * 0.7
			return f + V(math.cos(a) * r, h + dy, math.sin(a) * r)
		end
		-- two branches from one point, one each way; sprigs of laurel stand along them
		for _, sign in { -1, 1 } do
			local function branch(dy: number): (u: number) -> Vector3?
				return function(u: number): Vector3?
					return where(sign * u * math.pi * 1.01, dy, WIDE)
				end
			end
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", GREEN_DEEP, {
				core = true,
				width = 0.36,
				seconds = live,
				hold = 1 - LEAVE / live,
				alpha = 0,
				emission = 0.15,
				brightness = 1,
				path = { fn = branch(-0.6), u0 = 0, u1 = 1, grow = CLOSE },
			})
			SgKit.beam(Vector3.zero, Vector3.zero, "laurel", GREEN:Lerp(GREEN_PALE, 0.35), {
				width = 2.5,
				wrap = 0.95,
				seconds = live,
				hold = 1 - LEAVE / live,
				alpha = 0,
				emission = 0.4,
				brightness = 1.2,
				path = { fn = branch(0.2), u0 = 0, u1 = 1, grow = CLOSE },
			})
		end
		-- a leaf now and then, all of them when it comes apart
		Fx.stream(
			ctx,
			function(): CFrame?
				local p = where(SgKit.rng:NextNumber(0, math.pi * 2), 0, WIDE)
				return if p then CFrame.new(p) else nil
			end,
			"leafOne",
			GREEN,
			3.5,
			live - 0.1,
			{
				speed = { 0.3, 1.2 },
				life = { 0.8, 1.3 },
				size = { 1, 0.6 },
				alphaSeq = ns(0, 0.1, 0.6, 0.25, 1, 1),
				accel = V(0, -3, 0),
				rot = { 0, 360 },
				rotSpeed = { -120, 120 },
				emission = 0.35,
			}
		)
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
	-- the first healing shows at the hit
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = chest()
			return if p then CFrame.new(p.Position) else nil
		end,
		"glow",
		GREEN,
		26,
		0.6,
		{
			speed = { 0, 0 },
			life = { 0.18, 0.26 },
			size = { 5.4, 6.4 },
			alpha = { 0.65, 1 },
			locked = true,
			emission = 0.45,
		}
	)
	SgKit.after(FLY + CLOSE - 0.05, function()
		local p = chest()
		local f = SgKit.point(model, "feet")
		if not p or not f then
			return
		end
		Fx.pop(ctx, p.Position + UP * 1.2, "rays", GREEN_PALE, 8, 0.12, { emission = 0.6 })
		Fx.light(ctx, p.Position + UP, GREEN_PALE, 17, 1.6, 0.6)
		SgKit.disc(f, "glow", 5, GREEN, { seconds = 1, from = 0.4, grow = 0.2, fadeIn = 0.02, alpha = 0.35 })
		Fx.ring(ctx, f + UP * SHOULDERS, "leafOne", GREEN_PALE, 14, 15, {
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
			speed = { 6, 13 },
			drag = 1,
			life = { 0.5, 0.9 },
			size = { 1.8, 0.3 },
			parallel = true,
		})
	end)
end

return { pieces = pieces }
