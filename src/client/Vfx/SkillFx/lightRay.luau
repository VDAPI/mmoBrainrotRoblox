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
local THROUGH = 3.5 -- studs it comes out behind the enemy
local LIMB = 3 -- half the bow

pieces.lightRay_draw = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	local first = hand()
	if not first then
		return
	end
	local born = 0
	local live = ctx.seconds - 0.07 - 0.03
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
	Fx.gather(ctx, hand, "spark", c.HOLY_PALE, 2.4, 60, math.max(0.05, ctx.seconds - 0.16), {
		life = { 0.12, 0.16 },
		size = { 0.3, 0.6 },
		parallel = true,
	})
end

pieces.lightRay_loose = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local aim = ctx.aim or at + Fx.look(ctx)
	Fx.spray(ctx, at, "spark", c.HOLY_PALE, 9, {
		dir = if (aim - at).Magnitude > 0.1 then aim - at else Fx.look(ctx),
		spread = 24,
		speed = { 12, 24 },
		drag = 5,
		life = { 0.12, 0.22 },
		size = { 0.8, 0.1 },
		squash = -0.4,
		parallel = true,
	})
	Fx.pop(ctx, at, "rays", c.HOLY_CREAM, 3.4, 0.07)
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
		line(NEEDLE, 1, 0.1, 1.2, c.HOLY, 0.35, 0.6)
		line(1, -0.8, 1.2, 0.05, c.HOLY, 0.35, 0.6)
		line(NEEDLE * 0.8, -0.4, 0.05, 0.42, c.HOLY_CREAM, 0, 1)
		-- the ray: its whole way stays lit a moment after it struck
		if not simple then
			local head = from + first.LookVector * 0.3
			SgKit.beam(from, head, "trailSoft", c.HOLY_PALE, {
				core = true,
				width = 0.2,
				width1 = 0.45,
				seconds = seconds + 0.25,
				hold = seconds / (seconds + 0.25),
				alpha = 0.3,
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
		SgKit.stream(at, "spark", c.HOLY_PALE, 110, seconds, {
			spread = 180,
			speed = { 0.5, 2 },
			life = { 0.2, 0.35 },
			size = { 0.5, 0 },
			simple = simple,
		})
	end,
})

pieces.lightRay_flash = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at, "hitStar", c.HOLY_CREAM, 3.6, 0.09)
	Fx.light(ctx, at, c.HOLY_PALE, 11, 1.5, 0.2)
end

pieces.lightRay_pierce = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	-- the needle goes on through him and thins out
	local function run(width: number, color: Color3, alpha: number, emission: number)
		local tip, tail = at + look * THROUGH, at - look * 1.5
		local out = 0
		SgKit.over(0.2, function(u: number): boolean?
			out = u
			return nil
		end)
		SgKit.beam(tail, tip, "trailSoft", color, {
			core = true,
			width = width,
			width1 = 0.05,
			seconds = 0.2,
			hold = 0.35,
			alpha = alpha,
			emission = emission,
			follow = function(): (Vector3?, Vector3?)
				return tail:Lerp(tip, out * 0.8), tip + look * out * 1.5
			end,
		})
	end
	run(1, c.HOLY, 0.4, 0.6)
	run(0.4, c.HOLY_CREAM, 0, 1)
	Fx.spray(ctx, at + look * 0.8, "spark", c.HOLY_PALE, 12, {
		dir = look,
		spread = 26,
		speed = { 16, 30 },
		drag = 5,
		life = { 0.18, 0.32 },
		size = { 1.3, 0.2 },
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
	Fx.stream(
		ctx,
		function(): CFrame?
			return CFrame.new(if target and target.Parent then SgKit.centre(target) else at)
		end,
		"glow",
		c.HOLY_PALE,
		16,
		0.35,
		{
			speed = { 0, 0 },
			life = { 0.14, 0.18 },
			size = { 1.3, 0.8 },
			alpha = { 0.45, 1 },
			locked = true,
			emission = 0.7,
		}
	)
	if not ctx.simple then
		-- a quarter of the blow heals somebody (values.rayHeal): the only green in it
		Fx.embers(
			ctx,
			at,
			c.HEAL:Lerp(c.HOLY_PALE, 0.3),
			6,
			2,
			{ life = { 0.5, 0.8 }, size = { 0.45, 0.05 }, speed = { 2, 5 } }
		)
	end
end

-- Zenith: one tick of the ray between two moving points.
local function ray(
	ctx: Fx.Ctx,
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
