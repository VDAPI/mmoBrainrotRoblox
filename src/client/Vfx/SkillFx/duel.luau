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

local HERE = 0.28 -- the arm strikes down, seconds after the hit...
local AGAIN = 0.42 -- ...and once more
local CLOSE = 0.2 -- seconds the circle takes to close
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
	local live = math.max(0.06, ctx.seconds - 0.05 - 0.06)
	SgKit.after(0.06, function()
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
				size = { 1.8, 0.5 },
				alpha = { 0.2, 1 },
				emission = 0.8,
			}
		)
	end)
end

pieces.duel_point = function(ctx: Fx.Ctx)
	local hand, at = SgKit.point(ctx.caster, "l"), ctx.at
	if not hand or not at then
		return
	end
	SgKit.beam(hand, at, "trailSoft", c.SPARK, {
		core = true,
		width = 0.5,
		width1 = 0.2,
		seconds = 0.18,
		hold = 0.4,
		brightness = 1.4,
	})
	Fx.pop(ctx, hand, "glow", c.HEAT, 1.8, 0.12)
	Fx.pop(ctx, at, "star", c.SPARK, 3.4, 0.12)
	Fx.light(ctx, at, c.HEAT, 11, 1.4, 0.2)
end

pieces.duel_line = function(ctx: Fx.Ctx)
	local foe = ctx.at
	if not foe then
		return
	end
	local a, b = Fx.feetOf(ctx), SgKit.ground(foe)
	local away = (b - a).Magnitude
	if away < 1 then
		return
	end
	local dir = (b - a).Unit
	SgKit.after(0.05, function()
		SgKit.furrow(a + dir * 1.2, b, c.EMBER, {
			pieces = 1,
			jag = 0,
			width = 1,
			run = HERE - 0.09,
			seconds = 1.3,
			embers = 40,
			simple = ctx.simple,
		})
	end)
	SgKit.after(HERE - 0.04, function()
		Fx.sparks(ctx, b + UP * 0.3, c.HEAT, 14, 15, { dir = UP, spread = 50, size = { 0.45, 0 } })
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
					width = 0.75,
					life = 0.3,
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
				alpha = 0.25,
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
	local side = 0
	-- one emitter jumping from place to place on what is already burning
	local function rim(): CFrame?
		local p = feet()
		if not p then
			return nil
		end
		side += 1
		local a = first + (side % 2 + SgKit.rng:NextNumber(0, math.max(0.05, closed))) * math.pi
		return CFrame.new(p + V(math.cos(a) * r, 0, math.sin(a) * r))
	end
	local function burn(rate: number, seconds: number, size: number, speed: number)
		Fx.stream(ctx, rim, "fire", c.HEAT, rate, seconds, {
			colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.25),
			area = V(2.4, 0.1, 2.4),
			spread = 8,
			speed = { speed * 0.6, speed },
			life = { 0.32, 0.5 },
			sizeSeq = ns(0, size * 0.6, 0.35, size, 1, size * 0.2),
			alphaSeq = ns(0, 0.1, 0.6, 0.4, 1, 1),
			rot = { -20, 20 },
			emission = 0.55,
		})
	end
	SgKit.after(HERE, function()
		SgKit.over(CLOSE, function(u: number): boolean?
			closed = u
			return nil
		end)
		burn(170, 1.2, 2.1, 3)
	end)
	SgKit.after(AGAIN + CLOSE * 0.3, function()
		burn(260, 0.16, 3.4, 7)
	end)
end

return { pieces = pieces }
