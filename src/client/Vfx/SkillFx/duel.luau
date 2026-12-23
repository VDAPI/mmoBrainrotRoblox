--!strict
-- Duel's pieces (Data/SkillFx/duel). The motion: the left arm points at the enemy at the hit (0.22) and is lashed down at
-- the ground between the two at 0.50 and 0.64: HERE, in this circle.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local THROW = 0.09 -- seconds the ember flies from the hand
local HERE = 0.1 -- where it struck the circle catches, seconds after the hit...
local AGAIN = { 0.28, 0.42 } -- ...and leaps up each time the arm is lashed down at the ground
local CLOSE = 0.26 -- seconds the circle takes to close
local RIM = 0.883 -- where the light of the ring image lies, a share of its radius
local GONE = 1.9 -- the circle is out

-- The Duel's circle (values.circle, grown by a breakpoint): the event carries no radius.
local function circle(ctx: Fx.Ctx): number
	local values = ctx.skill and ctx.skill.values
	local v = values and values.circle
	return math.max(4, tonumber(if type(v) == "table" then v[1] else v) or 12)
end

pieces.duel_arm = function(ctx: Fx.Ctx)
	local chest, hand = Fx.point(ctx, "chest"), Fx.point(ctx, "l")
	local run = 0
	local live = math.max(0.06, ctx.seconds - 0.05 - 0.03)
	SgKit.after(0.05, function()
		SgKit.over(live, function(u: number): boolean?
			run = u
			return nil
		end)
		Fx.stream(
			ctx,
			function(): CFrame?
				local a, b = chest(), hand()
				return if a and b then CFrame.new(a:Lerp(b, run)) else nil
			end,
			"glow",
			c.HEAT,
			60,
			live,
			{
				colorSeq = Fx.cs(c.HOT, c.HEAT, c.EMBER, 0.3),
				speed = { 0, 0.5 },
				life = { 0.1, 0.16 },
				size = { 2.4, 0.9 },
				alpha = { 0.2, 1 },
				emission = 0.8,
			}
		)
		Fx.stream(ctx, Fx.follow(ctx, "l"), "fire", c.HEAT, 70, live, {
			colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.25),
			spread = 30,
			speed = { 1, 4 },
			life = { 0.12, 0.22 },
			size = { 1.7, 0.4 },
			alpha = { 0.1, 1 },
			rot = { -25, 25 },
			emission = 0.55,
		})
	end)
end

pieces.duel_point = function(ctx: Fx.Ctx)
	local hand, at = SgKit.point(ctx.caster, "l"), ctx.at
	if not hand or not at then
		return
	end
	-- the gauntlet: a lump of ember thrown in his face, a tail of fire behind it
	local path = SgKit.arc(hand, at, 0.7)
	SgKit.ribbon(path, THROW, c.HEAT, {
		width = 1.5,
		life = 0.24,
		to = c.FIRE_DEEP,
		emission = 0.5,
		white = 0.25,
		beams = 1,
		pre = 0.03,
		head = 0.1,
	})
	local now = 0
	SgKit.over(THROW, function(u: number): boolean?
		now = u
		return nil
	end)
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = path(now)
			return if p then CFrame.new(p) else nil
		end,
		"fire",
		c.HEAT,
		240,
		THROW,
		{
			colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.3),
			spread = 180,
			speed = { 0, 3 },
			life = { 0.16, 0.32 },
			size = { 2.2, 0.4 },
			alpha = { 0.05, 1 },
			rot = { 0, 360 },
			emission = 0.55,
		}
	)
	SgKit.after(THROW - 0.02, function()
		Fx.pop(ctx, at, "rays", c.SPARK, 6, 0.1)
		Fx.flames(ctx, at, c.HEAT, 14, 2, { spread = 180, speed = { 6, 15 }, drag = 4, life = { 0.25, 0.45 } })
		Fx.light(ctx, at, c.HEAT, 16, 1.8, 0.35)
	end)
end

pieces.duel_line = function(ctx: Fx.Ctx)
	local foe = ctx.at
	if not foe then
		return
	end
	local target = ctx.target
	local g = SgKit.ground(foe)
	-- the challenged is marked: two blades crossed over his head
	SgKit.after(THROW, function()
		local right = SgKit.viewRight(Fx.look(ctx):Cross(UP))
		local function over(side: number): () -> Vector3?
			return function(): Vector3?
				if not target then
					return foe + UP * 3.6 - right * side
				end
				local head = SgKit.point(target, "head")
				return if head then head + UP * 1.6 - right * side else nil
			end
		end
		for _, side in { -1, 1 } do
			SgKit.spike(over(side * 1.1), right * side + UP * 1.25, 3.4, 0.55, c.SPARK, {
				grow = 0.09,
				seconds = GONE - THROW,
				hold = 0.75,
				emission = 0.6,
				brightness = 1.25,
			})
		end
		Fx.ring(ctx, g + UP * 0.5, "smoke", c.DUST_DARK, 16, 15, {
			life = { 0.45, 0.75 },
			sizeSeq = ns(0, 0.9, 0.4, 2.2, 1, 2.8),
			alphaSeq = ns(0, 0.25, 0.5, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
	end)
end

pieces.duel_circle = function(ctx: Fx.Ctx)
	local r = circle(ctx)
	local feet = Fx.point(ctx, "feet")
	local look = Fx.look(ctx)
	local first = math.atan2(look.Z, look.X)
	SgKit.after(HERE, function()
		local centre = feet()
		if not centre then
			return
		end
		-- from the point beyond the enemy and the one behind the Warrior, both running the same way round
		for i = 0, 1 do
			SgKit.ribbon(
				function(u: number): Vector3?
					local a = first + (i + u) * math.pi
					return centre + V(math.cos(a) * r, 0.3, math.sin(a) * r)
				end,
				CLOSE,
				c.HEAT,
				{
					beams = 2,
					coreOnly = true,
					width = 1.1,
					head = 0.2,
					life = 0.34,
					to = c.EMBER,
					white = 0.5,
					brightness = 1.4,
					simple = ctx.simple,
				}
			)
		end
	end)
	SgKit.after(HERE + CLOSE * 0.5, function()
		if feet() then
			SgKit.disc(feet() :: Vector3, "ring", r / RIM, c.EMBER, {
				seconds = GONE - HERE - CLOSE * 0.5,
				fadeIn = CLOSE * 0.5,
				alpha = 0.15,
				hold = 0.5,
				to = c.FIRE_DEEP,
				follow = feet,
			})
		end
	end)
end

pieces.duel_rim = function(ctx: Fx.Ctx)
	local r = circle(ctx)
	local feet = Fx.point(ctx, "feet", 0.4)
	local look = Fx.look(ctx)
	local first = math.atan2(look.Z, look.X)
	local closed = 0
	local now = 0
	SgKit.over(GONE, function(_u: number, t: number): boolean?
		now = t
		closed = math.clamp((t - HERE) / CLOSE, 0.02, 1)
		return nil
	end)
	-- an emitter for each half running to and fro on what already burns (it draws a line between its places, so it may
	-- never jump across), `lap` seconds from end to end
	local function half(i: number, lap: number): () -> CFrame?
		return function(): CFrame?
			local p = feet()
			if not p then
				return nil
			end
			local u = math.abs((now / lap) % 2 - 1)
			local a = first + (i + u * closed) * math.pi
			return CFrame.new(p + V(math.cos(a) * r, 0, math.sin(a) * r))
		end
	end
	local function burn(rate: number, seconds: number, size: number, speed: number, lap: number)
		for i = 0, 1 do
			Fx.stream(ctx, half(i, lap), "fire", c.HEAT, rate, seconds, {
				colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.25),
				area = V(0.8, 0.1, 0.8),
				spread = 8,
				speed = { speed * 0.6, speed },
				life = { 0.34, 0.55 },
				sizeSeq = ns(0, size * 0.6, 0.35, size, 1, size * 0.2),
				alphaSeq = ns(0, 0.1, 0.6, 0.4, 1, 1),
				rot = { -20, 20 },
				emission = 0.55,
			})
		end
	end
	SgKit.after(HERE, function()
		burn(105, 1.25, 2.2, 3, 0.2)
	end)
	for _, at in AGAIN do
		SgKit.after(at, function()
			burn(190, 0.12, 3.8, 9, 0.12)
		end)
	end
	if not ctx.simple then
		-- embers drift up off the ring while it dies
		SgKit.after(0.6, function()
			Fx.stream(ctx, half(0, 0.3), "glow", c.EMBER, 45, 1, {
				colorSeq = Fx.cs(c.SPARK, c.EMBER, c.FIRE_DEEP, 0.3),
				area = V(1.5, 0.2, 1.5),
				spread = 15,
				speed = { 3, 6 },
				life = { 0.6, 1.1 },
				size = { 0.8, 0.1 },
				alpha = { 0.1, 0.9 },
				emission = 0.8,
			})
		end)
	end
end

return { pieces = pieces }
