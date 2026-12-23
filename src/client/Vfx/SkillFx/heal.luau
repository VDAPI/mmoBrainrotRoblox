--!strict
-- Heal's pieces (Data/SkillFx/heal). The motion: the left palm dips beside the knee at 0.10, carries the light up before
-- the shoulder by the hit (0.25), pours it forward at 0.42-0.48 and rests there. The heal itself is at the hit.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local STRANDS = 6 -- ribbons of light winding down him
local RUN = 0.12 -- seconds the stream takes to the crown of the head
local POUR = 0.36 -- seconds it lives

local GREEN = c.HEAL
local GREEN_PALE = c.HEAL:Lerp(c.HOLY_CREAM, 0.55)
local GREEN_DEEP = c.HEAL:Lerp(c.LEAF_DEEP, 0.55)
local GOLD = c.HOLY_PALE

-- The healed one's point (his own model, else where the event was).
local function healed(ctx: Fx.Ctx, where: string, up: number): () -> Vector3?
	local model = ctx.target or ctx.caster
	return function(): Vector3?
		local p = SgKit.point(model, where)
		return if p then p + UP * up else nil
	end
end

pieces.heal_scoop = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	SgKit.after(math.min(0.08, ctx.seconds * 0.3), function()
		local live = ctx.seconds - 0.08
		Fx.stream(ctx, hand, "glow", GREEN_PALE, 60, live, {
			colorSeq = Fx.cs(c.HOLY_CREAM, GREEN, GREEN, 0.4),
			speed = { 0, 0.3 },
			life = { 0.1, 0.14 },
			size = { 2.8, 1.8 },
			alpha = { 0.2, 0.9 },
			locked = true,
			emission = 0.7,
		})
		Fx.stream(ctx, hand, "spark", GOLD, 45, live, {
			dir = -UP,
			spread = 25,
			speed = { 0.5, 2 },
			life = { 0.3, 0.42 },
			size = { 1.2, 0.4 },
			accel = V(0, -24, 0),
			parallel = true,
		})
		-- leaves of light drawn into the palm from all round him
		Fx.gather(ctx, hand, "leafOne", GREEN_PALE, 4, 40, math.max(0.04, live - 0.06), {
			life = { 0.14, 0.2 },
			size = { 1.1, 0.5 },
			parallel = true,
			emission = 0.5,
		})
	end)
end

pieces.heal_glow = function(ctx: Fx.Ctx)
	local chest = healed(ctx, "chest", 0)
	local at = chest()
	if not at then
		return
	end
	-- the whole of him lights up at the heal's own moment, and stays lit while it runs down him
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = chest()
			return if p then CFrame.new(p) else nil
		end,
		"glow",
		GREEN,
		30,
		0.6,
		{
			speed = { 0, 0 },
			life = { 0.16, 0.24 },
			size = { 6.4, 7.2 },
			alpha = { 0.62, 1 },
			locked = true,
			emission = 0.5,
		}
	)
	Fx.pop(ctx, at, "rays", GREEN_PALE, 8, 0.12, { emission = 0.6 })
	Fx.light(ctx, at + UP, GREEN_PALE, 16, 1.7, 0.8)
end

pieces.heal_pour = function(ctx: Fx.Ctx)
	-- from the palm; a chain's next one gets it from the one before
	local before = ctx.from
	local crown = healed(ctx, "head", 1)
	local hand = Fx.follow(ctx, "l")
	local function start(): Vector3?
		if before then
			return SgKit.point(before, "chest")
		end
		local h = hand()
		return if h then h.Position else nil
	end
	local function course(u: number): Vector3?
		local a, b = start(), crown()
		if not a or not b then
			return nil
		end
		return SgKit.arc(a, b, math.clamp((b - a).Magnitude * 0.22, 1.6, 4))(u)
	end
	local first, last = course(0), course(1)
	if not first or not last then
		return
	end
	local function thread(color: Color3, width: number, alpha: number, emission: number)
		SgKit.beam(first, last, "trailSoft", color, {
			core = true,
			width = width,
			width1 = width * 0.6,
			seconds = POUR,
			hold = 0.55,
			alpha = alpha,
			emission = emission,
			brightness = 1.2,
			path = { fn = course, u0 = 0, u1 = 1, grow = RUN },
		})
	end
	thread(GREEN_PALE, 0.9, 0.15, 0.7)
	if ctx.simple then
		return
	end
	local started = 0
	SgKit.over(RUN, function(u: number): boolean?
		started = u
		return nil
	end)
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = course(SgKit.rng:NextNumber(0, math.max(0.05, started)))
			return if p then CFrame.new(p) else nil
		end,
		"spark",
		GOLD,
		60,
		POUR * 0.7,
		{
			dir = -UP,
			spread = 40,
			speed = { 0, 1.5 },
			life = { 0.25, 0.4 },
			size = { 0.45, 0.1 },
			accel = V(0, -18, 0),
			parallel = true,
		}
	)
	-- the palm empties
	if not before then
		Fx.stream(ctx, hand, "glow", GREEN_PALE, 40, POUR * 0.6, {
			speed = { 0, 0.3 },
			life = { 0.1, 0.16 },
			size = { 1.6, 0.6 },
			alpha = { 0.25, 1 },
			locked = true,
			emission = 0.7,
		})
	end
end

pieces.heal_mantle = function(ctx: Fx.Ctx)
	local feet = healed(ctx, "feet", 0)
	local head = healed(ctx, "head", 1.6)
	SgKit.after(RUN * 0.5, function()
		local f, h = feet(), head()
		if not f or not h then
			return
		end
		local tall = math.max(5, h.Y - f.Y)
		-- from over the crown, round him and down, wider toward the ground; broad in the middle, soft at both ends
		for i = 1, STRANDS do
			if ctx.simple and i % 2 == 0 then
				continue
			end
			local start = i / STRANDS * math.pi * 2
			SgKit.after((i % 3) * 0.03, function()
				SgKit.ribbon(
					function(u: number): Vector3?
						local p = feet()
						if not p then
							return nil
						end
						local a = start + u * math.pi * 1.1
						local r = 1 + 1.9 * u ^ 0.8
						return p + V(math.cos(a) * r, 0.3 + tall * (1 - u) ^ 1.15, math.sin(a) * r)
					end,
					0.26,
					if i % 2 == 0 then GREEN_PALE else GREEN,
					{
						beams = 1,
						width = if i % 2 == 0 then 0.45 else 0.75,
						life = 0.38,
						to = if i % 2 == 0 then GOLD else GREEN_DEEP,
						emission = 0.55,
						brightness = 1.15,
						band = 0.12,
						head = 0.4,
					}
				)
			end)
		end
	end)
	SgKit.after(RUN + 0.16, function()
		local f = feet()
		if not f then
			return
		end
		-- it opens round his feet: a flower of light, its petals lying outwards
		SgKit.disc(f, "glow", 5, GREEN, {
			seconds = 1,
			from = 0.3,
			grow = 0.25,
			fadeIn = 0.02,
			alpha = 0.3,
			hold = 0.4,
			follow = feet,
		})
		SgKit.disc(f, "dustRing", 3.9, GREEN_PALE, {
			seconds = 0.6,
			from = 0.3,
			grow = 0.5,
			fadeIn = 0.02,
			alpha = 0.1,
			hold = 0.4,
			to = GREEN,
			follow = feet,
		})
		Fx.ring(ctx, f + UP * 0.5, "petal", GREEN_PALE, 12, 13, {
			colorSeq = Fx.cs(GREEN_PALE, GREEN, GREEN_DEEP, 0.5),
			spread = 5,
			speed = { 10, 14 },
			life = { 0.6, 0.85 },
			sizeSeq = ns(0, 0.6, 0.3, 2.1, 0.8, 1.9, 1, 0.6),
			alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
			accel = V(0, 2.5, 0),
			drag = 4,
			parallel = true,
			emission = 0.5,
		})
	end)
end

pieces.heal_motes = function(ctx: Fx.Ctx)
	local feet = healed(ctx, "feet", 0.8)
	SgKit.after(0.2, function()
		local f = feet()
		if not f then
			return
		end
		-- leaves of light float up round him, turning
		Fx.spray(ctx, f, "leafOne", GREEN_PALE, 13, {
			colorSeq = Fx.cs(c.HOLY_CREAM, GREEN, GREEN_DEEP, 0.4),
			area = V(5, 1.5, 5),
			spread = 14,
			speed = { 4, 8 },
			drag = 0.8,
			life = { 0.75, 1.15 },
			sizeSeq = ns(0, 0.4, 0.25, 1.3, 0.8, 1.1, 1, 0.4),
			alphaSeq = ns(0, 0.3, 0.2, 0, 0.7, 0.15, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -160, 160 },
			emission = 0.45,
		})
		Fx.spray(ctx, f, "spark", GOLD, 14, {
			area = V(4, 3, 4),
			spread = 8,
			speed = { 5, 11 },
			drag = 1,
			life = { 0.5, 1 },
			size = { 1.6, 0.3 },
			parallel = true,
		})
	end)
end

return { pieces = pieces }
