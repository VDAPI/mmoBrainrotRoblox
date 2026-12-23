--!strict
-- Carnage's pieces (Data/SkillFx/carnage). The motion: the left fist is drawn up beside the head (0.18-0.27), the whole
-- body falls and drives it into the ground at the hit (0.40), heaves against the ground (until 0.68) and tears loose.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local HIGH = 10 -- studs of the chimney
local FULL = 0.36 -- seconds it roars
local HEAVE = 0.28 -- the second, lower gush

local function mouth(ctx: Fx.Ctx): Vector3
	return SgKit.ground((Fx.body(ctx) * CFrame.new(-1, 0, -2.6)).Position)
end

local function flame(): ColorSequence
	return Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.28)
end

pieces.carnage_breath = function(ctx: Fx.Ctx)
	local fist = Fx.point(ctx, "l")
	local live = math.max(0.1, ctx.seconds - 0.1 - 0.06)
	SgKit.after(0.1, function()
		for i = 0, 2 do
			-- (just under half a turn each: one beam)
			local a0 = i / 3 * math.pi * 2
			SgKit.ribbon(
				function(u: number): Vector3?
					local p = fist()
					if not p then
						return nil
					end
					local a = a0 + u * math.pi * 0.9
					local r = 4 * (1 - u) + 0.2
					return p + V(math.cos(a) * r, -1.8 * (1 - u), math.sin(a) * r)
				end,
				live - 0.06,
				c.EMBER,
				{
					beams = 1,
					band = 0.25,
					width = 0.7,
					life = 0.12,
					to = c.FIRE_DEEP,
					white = 0.2,
					emission = 0.6,
					simple = ctx.simple,
				}
			)
		end
		Fx.stream(ctx, Fx.follow(ctx, "l"), "fire", c.HEAT, 60, live, {
			colorSeq = flame(),
			speed = { 0, 1 },
			area = V(0.4, 0.4, 0.4),
			life = { 0.1, 0.16 },
			size = { 1.7, 0.5 },
			alpha = { 0.15, 0.9 },
			rot = { 0, 360 },
			locked = true,
			emission = 0.6,
		})
	end)
end

pieces.carnage_strike = function(ctx: Fx.Ctx)
	local g = mouth(ctx)
	Fx.pop(ctx, g + UP * 0.8, "rays", c.HOT, 7, 0.09)
	Fx.light(ctx, g + UP * 3, c.HEAT, 20, 2.4, 0.55)
end

pieces.carnage_chimney = function(ctx: Fx.Ctx)
	local g = mouth(ctx)
	-- a glow inside it, rising with the fire
	local tall = 0
	SgKit.over(0.14, function(u: number): boolean?
		tall = u
		return nil
	end)
	SgKit.beam(g, g + UP, "trailSoft", c.EMBER, {
		width = 2.6,
		width1 = 4.2,
		seconds = FULL + 0.2,
		hold = 0.5,
		alpha = 0.5,
		ends = 0.35,
		emission = 0.35,
		brightness = 1.1,
		follow = function(): (Vector3?, Vector3?)
			return g, g + UP * (2 + (HIGH - 3) * tall)
		end,
	})
	local look: SgKit.EmitOpts = {
		colorSeq = flame(),
		spread = 6,
		drag = 3.2,
		life = { 0.32, 0.5 },
		sizeSeq = ns(0, 1.7, 0.45, 3.4, 1, 1),
		alphaSeq = ns(0, 0.1, 0.6, 0.3, 1, 1),
		rot = { -25, 25 },
		rotSpeed = { -80, 80 },
		emission = 0.45,
	}
	-- the blast that opens it (up at once), then the roar
	local blast = table.clone(look)
	blast.area = V(1.4, 1.5, 1.4)
	blast.speed = { 24, 62 }
	Fx.spray(ctx, CFrame.new(g + UP * 1.2), "fire", c.HEAT, 24, blast)
	look.area = V(1.5, 0.3, 1.5)
	look.speed = { 26, 46 }
	Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.3), "fire", c.HEAT, 110, FULL, look)
	SgKit.after(0.16, function()
		Fx.smoke(ctx, CFrame.new(g + UP * (HIGH - 1.5)), c.ASH, 12, 3, {
			area = V(2, 1.5, 2),
			speed = { 3, 7 },
			spread = 40,
			alphaSeq = ns(0, 1, 0.15, 0.3, 0.5, 0.5, 1, 1),
			life = { 0.7, 1.2 },
		})
	end)
	SgKit.after(HEAVE, function()
		Fx.flames(ctx, g + UP * 0.4, c.HEAT, 14, 1.9, {
			area = V(1.6, 0.2, 1.6),
			spread = 28,
			speed = { 7, 13 },
			drag = 2,
			life = { 0.35, 0.55 },
		})
	end)
end

pieces.carnage_hearth = function(ctx: Fx.Ctx)
	local g = mouth(ctx)
	SgKit.disc(g, "cracks", 5, c.EMBER, { seconds = 1.8, from = 0.4, grow = 0.07, fadeIn = 0.02, alpha = 0.1 })
	Fx.ring(ctx, g + UP * 0.5, "fire", c.HEAT, 20, 18, {
		colorSeq = flame(),
		drag = 4,
		life = { 0.24, 0.36 },
		sizeSeq = ns(0, 1, 0.4, 1.9, 1, 0.5),
		alphaSeq = ns(0, 0.15, 0.6, 0.4, 1, 1),
		rot = { -25, 25 },
		emission = 0.5,
	})
	Fx.spray(ctx, g + UP * 0.4, "debris", c.ROCK, 16, {
		dir = UP,
		spread = 55,
		speed = { 12, 24 },
		life = { 0.6, 0.95 },
		size = { 0.75, 0.4 },
		accel = V(0, -46, 0),
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0,
	})
end

pieces.carnage_smoulder = function(ctx: Fx.Ctx)
	if ctx.simple then
		return
	end
	local where = { Fx.follow(ctx, "l"), Fx.follow(ctx, "r"), Fx.follow(ctx, "head") }
	local i = 0
	SgKit.after(0.5, function()
		local seconds = math.max(1, (tonumber(ctx.skill.duration) or 8) - 0.7)
		Fx.stream(
			ctx,
			function(): CFrame?
				-- by turns: both arms and the back of the shoulders
				i = i % 3 + 1
				local f = where[i]()
				return if f and i == 3 then f - UP * 0.9 else f
			end,
			"fire",
			c.HEAT,
			22,
			seconds,
			{
				colorSeq = flame(),
				area = V(0.7, 0.4, 0.7),
				spread = 14,
				speed = { 1.5, 3.5 },
				life = { 0.35, 0.6 },
				sizeSeq = ns(0, 0.7, 0.3, 1.5, 1, 0.2),
				alphaSeq = ns(0, 0.3, 0.5, 0.5, 1, 1),
				rot = { -25, 25 },
				emission = 0.5,
			}
		)
	end)
end

-- One ember per stack of Fury spent, from the shoulders down the left arm into the fist (Data: furyConsume, `n`).
pieces.carnage_fury = function(ctx: Fx.Ctx)
	local model = ctx.caster or ctx.target
	local head, fist = Fx.point(ctx, "head", -0.7, model), Fx.point(ctx, "l", 0, model)
	local stacks = math.clamp(math.floor(tonumber(ctx.data.n) or 1), 1, 10)
	local run = 0
	SgKit.over(0.16, function(u: number): boolean?
		run = u
		return nil
	end)
	Fx.stream(
		ctx,
		function(): CFrame?
			local a, b = head(), fist()
			return if a and b then CFrame.new(a:Lerp(b, run)) else nil
		end,
		"glow",
		c.SPARK,
		stacks * 8,
		0.16,
		{
			colorSeq = Fx.cs(c.HOT, c.HEAT, c.EMBER, 0.4),
			speed = { 0, 0.5 },
			life = { 0.14, 0.2 },
			size = { 0.75, 0.3 },
			alpha = { 0.1, 0.8 },
			emission = 0.8,
		}
	)
end

return { pieces = pieces }
