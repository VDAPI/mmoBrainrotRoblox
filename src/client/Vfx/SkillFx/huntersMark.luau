--!strict
-- Hunter's Mark's pieces (Data/SkillFx/huntersMark). The motion: two fingers beside the right eye (0.10-0.15), the look
-- sent down the arm at the target (0.22, the hit), the arm straight at 0.27, one short nod at 0.35.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local GLOW = Color3.fromHex("#FF7A2E")
local LIT = Color3.fromHex("#FFC46A")
local RUN = 0.17 -- seconds the trail takes to the prey
local STAY = 2.8 -- seconds the antlers burn at their full growth
local SMALL = 0.45 -- their size for the rest of the mark

pieces.huntersMark_eye = function(ctx: Fx.Ctx)
	local head = Fx.follow(ctx, "head")
	local look = Fx.look(ctx)
	local right = look:Cross(UP)
	local function eye(): CFrame?
		local h = head()
		return if h then CFrame.new(h.Position + right * 0.45 + look * 0.7 + UP * 0.1) else nil
	end
	Fx.gather(ctx, eye, "spark", LIT, 2.6, 80, 0.11, {
		life = { 0.09, 0.13 },
		size = { 0.6, 0.15 },
		parallel = true,
		squash = -1,
	})
	Fx.beat(ctx, 0.12, function()
		local at = eye()
		if at then
			Fx.pop(ctx, at.Position, "star", LIT, 3.4, 0.12, { rot = { 0, 0 } })
		end
	end)
	Fx.beat(ctx, 0.08, function()
		Fx.stream(ctx, Fx.follow(ctx, "r"), "glow", GLOW, 40, 0.1, {
			speed = { 0, 0.4 },
			life = { 0.08, 0.12 },
			size = { 1.5, 0.7 },
			alpha = { 0.15, 0.8 },
			locked = true,
			emission = 0.8,
		})
	end)
end

pieces.huntersMark_send = function(ctx: Fx.Ctx)
	local hand = SgKit.point(ctx.caster, "r")
	if not hand then
		return
	end
	local look = Fx.look(ctx)
	local far = SgKit.ground(hand + look * 6) + UP * 0.3
	-- from the fingers down to the ground, where the trail takes it over
	SgKit.ribbon(
		function(u: number): Vector3?
			return hand:Lerp(far, u) + UP * 0.8 * math.sin(math.pi * u)
		end,
		0.07,
		LIT,
		{ beams = 1, band = 0.1, width = 0.45, life = 0.14, to = GLOW, emission = 0.7, simple = ctx.simple }
	)
	Fx.sparks(ctx, hand, GLOW, 12, 32, {
		dir = look,
		spread = 14,
		life = { 0.18, 0.32 },
		size = { 0.6, 0.1 },
	})
end

pieces.huntersMark_trail = function(ctx: Fx.Ctx)
	local caster, target = ctx.caster, ctx.target
	if not caster or not target or caster == target then
		return
	end
	local a = Fx.feetOf(ctx)
	local b = SgKit.ground(SgKit.centre(target))
	local way = V(b.X - a.X, 0, b.Z - a.Z)
	if way.Magnitude < 4 then
		return
	end
	local dir = way.Unit
	local side = dir:Cross(UP)
	local from = a + dir * 2.5
	local reach = way.Magnitude - 3.5
	local prints = math.clamp(math.floor(reach / 2), 4, 12)
	local started: number? = nil
	local clock = 0
	SgKit.over(RUN + 0.05, function(_u: number, t: number)
		clock = t
		started = started or t
		return nil
	end)
	local flip = 1
	-- one emitter stepping from print to print: each a pair of slanted toes
	Fx.stream(
		ctx,
		function(): CFrame?
			local i = math.clamp(math.floor(clock / RUN * prints), 0, prints - 1)
			flip = -flip
			local foot = if i % 2 == 0 then 0.95 else -0.95
			local p = SgKit.ground(from + dir * reach * (i + 0.5) / prints + side * foot) + UP * 0.3
			local toe = p + side * flip * 0.36
			return CFrame.lookAt(toe, toe + dir - side * flip * 0.45)
		end,
		"spark",
		LIT,
		320,
		RUN,
		{
			normal = Enum.NormalId.Front,
			spread = 1,
			speed = { 0.4, 0.4 },
			life = { 0.9, 1.3 },
			sizeSeq = ns(0, 1.5, 0.15, 1.15, 1, 0.8),
			alphaSeq = ns(0, 0, 0.5, 0.15, 1, 1),
			colorSeq = Fx.cs(LIT, GLOW, c.FIRE_DEEP, 0.3),
			parallel = true,
			squash = -0.5,
			emission = 0.8,
		}
	)
	SgKit.ribbon(
		function(u: number): Vector3?
			local p = from + dir * reach * u
			return SgKit.ground(p) + UP * 0.25
		end,
		RUN,
		GLOW,
		{
			beams = 1,
			band = 0.35,
			width = 0.4,
			life = 0.4,
			to = c.FIRE_DEEP,
			emission = 0.5,
			simple = ctx.simple,
		}
	)
	Fx.stream(
		ctx,
		function(): CFrame?
			return CFrame.new(from + dir * reach * math.clamp(clock / RUN, 0, 1) + UP * 0.4)
		end,
		"spark",
		GLOW,
		150,
		RUN,
		{
			area = V(1.6, 0.2, 1.6),
			spread = 35,
			speed = { 4, 10 },
			drag = 2,
			life = { 0.4, 0.8 },
			size = { 0.5, 0.1 },
			accel = V(0, -6, 0),
		}
	)
end

pieces.huntersMark_catch = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	SgKit.after(RUN, function()
		local target = ctx.target
		local p = if target and target.Parent then SgKit.centre(target) else at
		local g = SgKit.ground(p)
		Fx.pop(ctx, p + UP * 4.2, "glow", LIT:Lerp(GLOW, 0.5), 9, 0.3, { emission = 0.3, zOffset = -1 })
		Fx.light(ctx, p + UP * 3, GLOW, 18, 1.8, 0.7)
		SgKit.disc(g, "glow", 5, GLOW, { seconds = 1.6, from = 0.3, grow = 0.12, fadeIn = 0.02, alpha = 0.4 })
		-- it runs up the whole body to the head
		Fx.spray(ctx, CFrame.new(g + UP * 0.6), "spark", LIT, 26, {
			area = V(2.8, 0.6, 2.8),
			spread = 6,
			speed = { 14, 26 },
			drag = 2.5,
			life = { 0.3, 0.6 },
			size = { 1.2, 0.2 },
			colorSeq = Fx.cs(LIT, GLOW, c.FIRE_DEEP),
			parallel = true,
			squash = -1,
		})
	end)
end

-- One antler from the head's crown outwards (x), up (y): the beam and its tines, each with its two widths.
local ANTLER = {
	{ points = { { 0.35, 0 }, { 1.3, 0.75 }, { 2.9, 1.5 }, { 3.7, 3 }, { 3.1, 4.9 } }, w = { 0.62, 0.14 } },
	{ points = { { 1.6, 0.95 }, { 1.75, 1.9 }, { 1.35, 3 } }, w = { 0.42, 0.1 } },
	{ points = { { 3.45, 2.3 }, { 4.5, 2.75 }, { 5.2, 3.9 } }, w = { 0.42, 0.1 } },
}

-- The middle of the antlers over the target's head, seen from the front by whoever watches; alive to the end.
local function crown(ctx: Fx.Ctx): () -> (Vector3?, Vector3)
	local target, at = ctx.target, ctx.at
	local right = SgKit.viewRight(Fx.look(ctx):Cross(UP))
	return function(): (Vector3?, Vector3)
		if target then
			local head = SgKit.point(target, "head")
			return if head and target.Parent then head + UP * 1.2 else nil, right
		end
		return if at then at + UP * 3.6 else nil, right
	end
end

pieces.huntersMark_antlers = function(ctx: Fx.Ctx)
	local over = crown(ctx)
	-- the two beams of the antlers stay, small, for as long as the mark lies on the prey
	local effect = ctx.skill and ctx.skill.effects and ctx.skill.effects[1]
	local whole = math.max(STAY, (effect and tonumber(effect.duration) or 0) - RUN)
	SgKit.after(RUN, function()
		local clock = 0
		SgKit.over(whole, function(_u: number, t: number)
			clock = t
			return nil
		end)
		local function size(): number
			-- they burst out, settle, and burn on smaller
			local swell = 1 + 0.18 * math.max(0, 1 - clock / 0.3)
			local rest = math.clamp((clock - 1.3) / 0.4, 0, 1)
			local small = math.clamp((clock - STAY + 0.4) / 0.4, 0, 1)
			return swell * (1 - 0.35 * rest) * (1 - small * (1 - SMALL / 0.65))
		end
		for _, s in { -1, 1 } do
			for k, line in ANTLER do
				if ctx.simple and k > 1 then
					break
				end
				local points = {}
				for i, p in line.points do
					points[i] = V(p[1] * s, p[2], 0)
				end
				local curve = SgKit.curve(points)
				local widths = line.w
				SgKit.after((k - 1) * 0.07, function()
					SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if k == 1 then GLOW:Lerp(LIT, 0.35) else GLOW, {
						core = true,
						width = widths[1],
						width1 = widths[2],
						seconds = if k == 1 then whole else STAY - (k - 1) * 0.07,
						hold = if k == 1 then 0.95 else 0.7,
						brightness = 1.4,
						emission = 0.75,
						path = {
							fn = function(u: number): Vector3?
								local o, right = over()
								if not o then
									return nil
								end
								local p = curve(u) * size()
								return o + right * p.X + UP * p.Y
							end,
							u0 = 0,
							u1 = 1,
							grow = 0.12,
						},
					})
				end)
			end
		end
		local flip = 1
		Fx.stream(
			ctx,
			function(): CFrame?
				local o, right = over()
				flip = -flip
				return if o then CFrame.new(o + right * 0.62 * flip * size() + UP * 1.1) else nil
			end,
			"spark",
			LIT,
			36,
			STAY - 0.5,
			{
				speed = { 0, 0 },
				life = { 0.12, 0.16 },
				size = { 1.7, 1.3 },
				alpha = { 0, 0.3 },
				emission = 0.9,
			}
		)
	end)
end

pieces.huntersMark_embers = function(ctx: Fx.Ctx)
	local over = crown(ctx)
	SgKit.after(RUN + 0.06, function()
		local o, right = over()
		if o then
			Fx.spray(ctx, CFrame.lookAt(o + UP * 2, o + UP * 2 + right:Cross(UP)), "spark", GLOW, 26, {
				area = V(8, 4, 0.6),
				spread = 180,
				speed = { 5, 15 },
				drag = 2.5,
				life = { 0.5, 1 },
				size = { 1, 0.15 },
				colorSeq = Fx.cs(LIT, GLOW, c.FIRE_DEEP),
				accel = V(0, -10, 0),
			})
		end
		Fx.stream(
			ctx,
			function(): CFrame?
				local p, r = over()
				return if p then CFrame.lookAt(p + UP * 2, p + UP * 2 + r:Cross(UP)) else nil
			end,
			"spark",
			GLOW,
			22,
			STAY - 0.8,
			{
				area = V(7, 3.6, 0.4),
				normal = Enum.NormalId.Bottom,
				spread = 40,
				speed = { 0.5, 2 },
				life = { 0.7, 1.1 },
				size = { 0.7, 0.15 },
				accel = V(0, -4, 0),
			}
		)
	end)
end

return { pieces = pieces }
