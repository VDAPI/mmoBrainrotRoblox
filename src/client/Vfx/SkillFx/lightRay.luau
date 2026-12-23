--!strict
-- Light Ray's pieces (Data/SkillFx/lightRay). The motion: the left palm rises before the chest at 0.10, full draw at 0.18,
-- at the release (0.25) the left arm shoots out straight and level.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local V = Vector3.new
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local NEEDLE = 6 -- studs
local FAN = 6 -- studs of the fan it breaks into on the enemy
local UP = Vector3.yAxis
local ns = Fx.ns
local LIMB = 3 -- half the bow

pieces.lightRay_draw = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	local first = hand()
	if not first then
		return
	end
	local born = 0
	local live = ctx.seconds - 0.07 + 0.02 -- (until the needle itself is there: no empty frame at the release)
	SgKit.after(0.07, function()
		SgKit.over(math.max(0.05, live), function(u: number): boolean?
			born = u
			return nil
		end)
		-- the bow stands before the palm, facing the shot; it opens and the string is pulled back
		local function frame(): CFrame?
			local h = hand()
			if not h then
				return nil
			end
			local p = h.Position
			local aim = ctx.aim
			local dir = if aim and (aim - p).Magnitude > 1 then (aim - p).Unit else Fx.look(ctx)
			-- (canted, so that it shows past the body from behind)
			return CFrame.lookAt(p, p + dir) * CFrame.Angles(0, 0, math.rad(50))
		end
		local function limb(): number
			return LIMB * math.min(1, 0.35 + born * 1.3)
		end
		local function pull(): number
			return 0.6 + 1.9 * math.min(1, born * 1.35)
		end
		local function line(width: number, color: Color3, fn: (f: CFrame, u: number) -> Vector3)
			SgKit.beam(first.Position, first.Position, "trailSoft", color, {
				core = true,
				width = width,
				seconds = live,
				hold = 0.85,
				alpha = 0.05,
				brightness = 1.2,
				emission = 0.8,
				path = {
					fn = function(u: number): Vector3?
						local f = frame()
						return if f then fn(f, u) else nil
					end,
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			})
		end
		line(0.5, c.HOLY, function(f: CFrame, u: number): Vector3
			local s = u * 2 - 1
			return f * V(0, s * limb(), -0.9 + s * s * 1.1)
		end)
		line(0.3, c.HOLY_CREAM, function(f: CFrame, u: number): Vector3
			return f * V(0, 0, pull() - u * (pull() + 1.6))
		end)
		if ctx.simple then
			return
		end
		for _, side in { 1, -1 } do
			line(0.18, c.HOLY_PALE, function(f: CFrame, u: number): Vector3
				return (f * V(0, side * limb(), 0.2)):Lerp(f * V(0, 0, pull()), u)
			end)
		end
	end)
	Fx.gather(ctx, hand, "spark", c.HOLY_PALE, 3.6, 70, math.max(0.05, ctx.seconds - 0.16), {
		life = { 0.12, 0.16 },
		size = { 1.4, 0.6 },
		parallel = true,
	})
end

pieces.lightRay_loose = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local aim = ctx.aim or at + Fx.look(ctx)
	Fx.spray(ctx, at, "spark", c.HOLY_PALE, 14, {
		dir = if (aim - at).Magnitude > 0.1 then aim - at else Fx.look(ctx),
		spread = 24,
		speed = { 12, 24 },
		drag = 5,
		life = { 0.12, 0.22 },
		size = { 2.2, 0.3 },
		squash = -0.45,
		parallel = true,
	})
	Fx.pop(ctx, at, "rays", c.HOLY_PALE, 6, 0.09)
	Fx.pop(ctx, at, "glow", c.HOLY_CREAM, 3.4, 0.1)
	Fx.light(ctx, at, c.HOLY_PALE, 10, 1.4, 0.14)
end

flights.lightRay_flight = SgKit.flight(nil, {
	ride = function(at: SgKit.Follow, seconds: number, _color: Color3, _size: number, simple: boolean)
		local first = at()
		if not first then
			return
		end
		local from = first.Position
		-- a piece of the needle from `back` to `front` studs behind its point; it slides out of the bow whole
		local function line(
			back: number,
			front: number,
			w0: number,
			w1: number,
			color: Color3,
			alpha: number,
			emission: number
		)
			SgKit.beam(from, from, "trailSoft", color, {
				core = true,
				width = w0,
				width1 = w1,
				seconds = seconds + 0.1,
				hold = 1,
				alpha = alpha,
				emission = emission,
				brightness = 1.3,
				follow = function(): (Vector3?, Vector3?)
					local f = at()
					if not f then
						return nil, nil
					end
					local out = (f.Position - from).Magnitude + 1.8
					return (f * CFrame.new(0, 0, math.min(back, out))).Position, (f * CFrame.new(0, 0, front)).Position
				end,
			})
		end
		line(NEEDLE, 1, 0.1, 2, c.HOLY, 0.35, 0.6)
		line(1, -1, 2, 0.05, c.HOLY, 0.35, 0.6)
		line(NEEDLE * 0.8, -0.5, 0.05, 0.9, c.HOLY_CREAM, 0, 1)
		-- the ray: its whole way stays lit a moment after it struck
		if not simple then
			local head = from + first.LookVector * 0.3
			SgKit.beam(from, head, "trailSoft", c.HOLY_PALE, {
				core = true,
				width = 0.5,
				width1 = 1.2,
				seconds = seconds + 0.3,
				hold = seconds / (seconds + 0.3),
				alpha = 0.25,
				emission = 0.6,
				follow = function(): (Vector3?, Vector3?)
					local f = at()
					if f and (f.Position - from).Magnitude > 0.3 then
						head = f.Position
					end
					return from, head
				end,
			})
		end
		-- its halo, and long streaks of light torn off along the way
		SgKit.stream(at, "glow", c.HOLY_PALE, 40, seconds, {
			speed = { 0, 0 },
			life = { 0.1, 0.14 },
			size = { 3.4, 2.4 },
			alpha = { 0.4, 1 },
			locked = true,
			emission = 0.6,
			simple = simple,
		})
		SgKit.stream(at, "spark", c.HOLY_PALE, 90, seconds, {
			dir = first.LookVector,
			area = V(1.8, 1.8, 0.5),
			spread = 5,
			speed = { 8, 26 },
			life = { 0.22, 0.4 },
			size = { 3, 0.6 },
			squash = -0.5,
			parallel = true,
			colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.35),
			simple = simple,
		})
	end,
})

pieces.lightRay_flash = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at, "glow", c.HOLY_CREAM, 5, 0.1)
	Fx.light(ctx, at, c.HOLY_PALE, 18, 2, 0.5)
end

pieces.lightRay_pierce = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local right = look:Cross(UP)
	-- it breaks on him as on a prism: a fan of broad shafts opens behind and over him, soft at the far ends
	-- (a frame later than the needle, whose beams end now)
	SgKit.after(0.02, function()
		local open = 0
		SgKit.over(0.4, function(_u: number, t: number): boolean?
			open = math.min(1, (t + 0.045) / 0.09)
			return nil
		end)
		for i = -2, 2 do
			if ctx.simple and i % 2 ~= 0 then
				continue
			end
			local long = FAN * (if i % 2 == 0 then 1 else 0.8)
			SgKit.beam(at, at + UP, "trailSoft", if i % 2 == 0 then c.HOLY_PALE else c.HOLY, {
				core = true,
				width = 0.2,
				width1 = 1.9,
				seconds = 0.4,
				alphaSeq = ns(0, 0, 0.5, 0.2, 1, 1),
				emission = 0.55,
				brightness = 1.2,
				follow = function(): (Vector3?, Vector3?)
					local a = math.rad(i * 38 * open)
					local dir = (right * math.sin(a) + UP * math.cos(a) + look * 0.55).Unit
					return at, at + dir * long * (0.3 + 0.7 * open)
				end,
			})
		end
	end)
	Fx.spray(ctx, at + look * 0.8, "spark", c.HOLY_PALE, 22, {
		dir = look + UP * 0.8,
		spread = 60,
		speed = { 16, 38 },
		drag = 4,
		life = { 0.25, 0.5 },
		sizeSeq = ns(0, 1.4, 0.3, 2.6, 1, 0.3),
		alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
		squash = -0.45,
		parallel = true,
		colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.4),
	})
end

pieces.lightRay_mote = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local target = ctx.target
	local function on(): CFrame?
		return CFrame.new(if target and target.Parent then SgKit.centre(target) else at)
	end
	-- he stays lit from within for a while, light flaking off him
	Fx.stream(ctx, on, "glow", c.HOLY, 24, 0.55, {
		speed = { 0, 0 },
		life = { 0.16, 0.24 },
		size = { 5, 5.6 },
		alpha = { 0.55, 1 },
		locked = true,
		emission = 0.6,
	})
	Fx.stream(ctx, on, "glow", c.HOLY_PALE, 34, 0.5, {
		area = V(3, 5, 3),
		spread = 20,
		speed = { 2, 6 },
		life = { 0.45, 0.8 },
		size = { 0.95, 0.15 },
		alpha = { 0.05, 0.9 },
		colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.4),
		emission = 0.8,
	})
	SgKit.disc(SgKit.ground(at), "glow", 4.6, c.HOLY, {
		seconds = 0.9,
		from = 0.5,
		grow = 0.12,
		fadeIn = 0.02,
		alpha = 0.35,
		hold = 0.35,
	})
	if not ctx.simple then
		-- a quarter of the blow heals somebody (values.rayHeal): the only green in it
		Fx.embers(
			ctx,
			at,
			c.HEAL:Lerp(c.HOLY_PALE, 0.3),
			8,
			3,
			{ life = { 0.6, 0.9 }, size = { 1.1, 0.2 }, speed = { 3, 6 } }
		)
	end
end

-- Zenith: one tick of the ray between two moving points.
local function ray(
	_ctx: Fx.Ctx,
	ends: () -> (Vector3?, Vector3?),
	width: number,
	seconds: number,
	soft: boolean
): Vector3?
	local a, b = ends()
	if not a or not b then
		return nil
	end
	local function layer(key: string, color: Color3, w: number, alpha: number, emission: number, core: boolean)
		SgKit.beam(a, b, key, color, {
			width = w,
			seconds = seconds,
			hold = 0.8,
			alpha = alpha,
			emission = emission,
			speed = if core then nil else 7,
			core = core,
			follow = ends,
		})
	end
	if soft then
		layer("glow", c.GOLD_DEEP, width * 1.9, 0.55, 0.5, false)
	end
	layer("beamHoly", c.HOLY_PALE, width, 0.2, 0.7, false)
	layer("trailSoft", c.HOLY_CREAM, width * 0.3, 0, 1, true)
	return b
end

pieces.lightRay_held = function(ctx: Fx.Ctx)
	local target, launch = ctx.target, ctx.launch
	if not target or not launch then
		return
	end
	local n = math.max(1, ctx.wave)
	local seconds = (tonumber(ctx.skill.interval) or 0.5) + 0.08
	local b = ray(ctx, function(): (Vector3?, Vector3?)
		if not target.Parent then
			return nil, nil
		end
		return launch(), SgKit.centre(target)
	end, math.min(3.4, 1.6 + 0.2 * (n - 1)), seconds, not ctx.simple)
	if not b then
		return
	end
	Fx.spray(ctx, b, "spark", c.HOLY_PALE, 8 + n, {
		dir = Fx.look(ctx),
		spread = 40,
		speed = { 12, 22 },
		drag = 4,
		life = { 0.2, 0.35 },
		size = { 0.9, 0.1 },
		squash = -0.4,
		parallel = true,
	})
	Fx.pop(ctx, b, "glow", c.HOLY_PALE, 2 + 0.2 * n, seconds, { emission = 0.7 })
end

pieces.lightRay_leap = function(ctx: Fx.Ctx)
	local from, target = ctx.from, ctx.target
	if not from or not target then
		return
	end
	local b = ray(ctx, function(): (Vector3?, Vector3?)
		if not from.Parent or not target.Parent then
			return nil, nil
		end
		return SgKit.centre(from), SgKit.centre(target)
	end, 1.3, (tonumber(ctx.skill.interval) or 0.5) + 0.08, false)
	if b then
		Fx.sparks(ctx, b, c.HOLY_PALE, 6, 12, { size = { 0.5, 0 } })
	end
end

return { pieces = pieces, flights = flights }
