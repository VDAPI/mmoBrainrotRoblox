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

local RUN = 0.16 -- seconds the stream takes to the crown of the head
local POUR = 0.44 -- seconds it lives

local GREEN = c.HEAL
local GREEN_PALE = c.HEAL:Lerp(c.HOLY_CREAM, 0.55)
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
			size = { 1.9, 1.1 },
			alpha = { 0.2, 0.9 },
			locked = true,
			emission = 0.7,
		})
		Fx.stream(ctx, hand, "spark", GOLD, 45, live, {
			dir = -UP,
			spread = 25,
			speed = { 0.5, 2 },
			life = { 0.3, 0.42 },
			size = { 0.45, 0.15 },
			accel = V(0, -24, 0),
			parallel = true,
		})
	end)
end

pieces.heal_glow = function(ctx: Fx.Ctx)
	local chest = healed(ctx, "chest", 0)
	local at = chest()
	if not at then
		return
	end
	Fx.spray(ctx, at, "glow", GREEN, 2, {
		speed = { 0, 0 },
		life = { 0.4, 0.5 },
		sizeSeq = ns(0, 3.4, 0.4, 4.4, 1, 4.8),
		alphaSeq = ns(0, 0.3, 0.4, 0.5, 1, 1),
		exact = true,
		emission = 0.5,
	})
	Fx.light(ctx, at + UP, GREEN_PALE, 11, 1.3, 0.5)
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
	thread(GREEN, 0.85, 0.5, 0.5)
	thread(GREEN_PALE, 0.32, 0.05, 0.9)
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
	local head = healed(ctx, "head", 1)
	SgKit.after(RUN - 0.03, function()
		local f, h = feet(), head()
		if not f or not h then
			return
		end
		local tall = math.max(4, h.Y - f.Y)
		-- from the crown over the shoulders and down, spreading at the ground
		local strands = {}
		for i = 1, 4 do
			local a = math.rad(45 + 90 * (i - 1))
			local x, z = math.cos(a), math.sin(a)
			strands[i] = {
				V(x * 0.15, tall, z * 0.15),
				V(x * 1.25, tall * 0.78, z * 1.25),
				V(x * 1.5, tall * 0.4, z * 1.5),
				V(x * 2.1, 0.25, z * 2.1),
			}
		end
		SgKit.shell(
			function(): CFrame?
				local p = feet()
				return if p then CFrame.new(p) else nil
			end,
			strands,
			GREEN_PALE,
			{
				width = 0.3,
				seconds = 0.5,
				grow = 0.2,
				step = 0.015,
				hold = 0.4,
				alpha = 0.15,
				brightness = 1.2,
				emission = 0.7,
				simple = ctx.simple,
			}
		)
	end)
	SgKit.after(RUN + 0.15, function()
		local f = feet()
		if not f then
			return
		end
		SgKit.disc(f, "dustRing", 3, GREEN, {
			seconds = 0.5,
			from = 0.4,
			grow = 0.5,
			fadeIn = 0.02,
			alpha = 0.25,
			follow = feet,
		})
		-- the crown of the splash
		Fx.ring(ctx, f + UP * 0.3, "spark", GOLD, 14, 7, {
			spread = 8,
			speed = { 5, 8 },
			life = { 0.3, 0.45 },
			size = { 0.5, 0.15 },
			accel = V(0, 6, 0),
			drag = 2,
			parallel = true,
		})
	end)
end

pieces.heal_motes = function(ctx: Fx.Ctx)
	local feet = healed(ctx, "feet", 0.8)
	SgKit.after(0.35, function()
		local f = feet()
		if f then
			Fx.embers(
				ctx,
				f,
				GREEN_PALE,
				8,
				3,
				{ area = V(3, 1.5, 3), size = { 0.5, 0.1 }, life = { 0.6, 0.9 }, speed = { 3, 5 } }
			)
		end
	end)
end

return { pieces = pieces }
