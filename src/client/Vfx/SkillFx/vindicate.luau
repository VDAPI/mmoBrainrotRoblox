--!strict
-- Vindicate's pieces (Data/SkillFx/vindicate). The motion: the pommel strikes the shield's rim at 0.15 with the blade
-- straight up, the blade falls level over the rim by 0.255 and the lunge puts its point at the enemy's eyes at the hit
-- (0.30), driven on until 0.36.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local BEYOND = 9 -- studs the lance comes out behind the enemy

-- The lance: the shield's rim, where it goes in, its end, its direction.
local function lance(ctx: Fx.Ctx): (Vector3, Vector3, Vector3, Vector3)
	local body = Fx.body(ctx)
	local look = Fx.look(ctx)
	-- (along the blade as it is now: another weapon, another height)
	local tip, grip = SgKit.point(ctx.caster, "tip"), SgKit.point(ctx.caster, "grip")
	local rim = if tip and grip then grip:Lerp(tip, 0.15) else (body * CFrame.new(-0.2, 0.6, -1.8)).Position
	if tip then
		rim = V(rim.X, tip.Y, rim.Z)
	end
	local at = ctx.at
	local away = if at then math.max(2, (at - rim):Dot(look)) else 4
	-- level with the blade: the chest or the head of whoever stands there
	local hole = rim + look * away
	return rim, hole, hole + look * BEYOND, look
end

pieces.vindicate_oath = function(ctx: Fx.Ctx)
	local grip, tip = Fx.point(ctx, "grip"), Fx.point(ctx, "tip")
	local climbed = 0
	SgKit.after(0.06, function()
		local live = math.max(0.1, ctx.seconds - 0.06 - 0.05)
		SgKit.over(0.1, function(u: number): boolean?
			climbed = u
			return nil
		end)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.GOLD, {
			core = true,
			width = 0.5,
			seconds = live,
			hold = 0.8,
			brightness = 1.2,
			emission = 0.6,
			follow = function(): (Vector3?, Vector3?)
				local a, b = grip(), tip()
				if not a or not b then
					return nil, nil
				end
				return a, a:Lerp(b, math.max(0.05, climbed))
			end,
		})
		Fx.stream(
			ctx,
			function(): CFrame?
				local a, b = grip(), tip()
				return if a and b then CFrame.new(a:Lerp(b, climbed)) else nil
			end,
			"glow",
			c.GOLD,
			60,
			live,
			{
				speed = { 0, 0.4 },
				life = { 0.1, 0.16 },
				size = { 1.3, 0.3 },
				alpha = { 0.25, 1 },
				emission = 0.8,
			}
		)
	end)
	Fx.beat(ctx, 0.15, function()
		local p = tip()
		if p then
			Fx.pop(ctx, p, "star", c.GOLD, 3, 0.07)
		end
	end)
end

pieces.vindicate_pierce = function(ctx: Fx.Ctx)
	local _, hole, _, look = lance(ctx)
	Fx.pop(ctx, hole - look * 0.6, "hitStar", c.GOLD_PALE, 4, 0.07)
	Fx.light(ctx, hole, c.GOLD, 13, 1.8, 0.25)
	SgKit.standDisc(hole - look * 0.4, "ring", 1.7, c.GOLD, {
		normal = look,
		seconds = 0.26,
		from = 0.35,
		grow = 0.5,
		alpha = 0.1,
	})
end

pieces.vindicate_lance = function(ctx: Fx.Ctx)
	local rim, _, tip, look = lance(ctx)
	-- mantle, body, heart: each narrower and whiter, all closing to a point
	SgKit.beam(rim, tip, "trailSoft", c.GOLD_DEEP, {
		core = true,
		width = 2.3,
		ends = 0.16,
		width1 = 0,
		seconds = 0.34,
		hold = 0.35,
		alpha = 0.4,
		emission = 0.4,
		brightness = 1.1,
	})
	SgKit.beam(rim + look * 0.4, tip, "trailSoft", c.GOLD, {
		core = true,
		width = 1.2,
		ends = 0.12,
		width1 = 0,
		seconds = 0.3,
		hold = 0.4,
		alpha = 0.1,
		emission = 0.6,
		brightness = 1.2,
	})
	if not ctx.simple then
		SgKit.beam(rim, tip - look * 0.5, "trailSoft", c.GOLD_PALE, {
			core = true,
			width = 0.4,
			width1 = 0.05,
			seconds = 0.2,
			hold = 0.3,
			brightness = 1.4,
		})
	end
end

pieces.vindicate_exit = function(ctx: Fx.Ctx)
	local _, hole, _, look = lance(ctx)
	local out = hole + look * 1.3
	SgKit.standDisc(out, "rays", 4, c.GOLD, {
		normal = look,
		seconds = 0.3,
		from = 0.3,
		grow = 0.35,
		alpha = 0.1,
	})
	Fx.spray(ctx, out, "spark", c.GOLD, 26, {
		dir = look + UP * 0.06,
		spread = 13,
		speed = { 16, 38 },
		life = { 0.25, 0.5 },
		size = { 0.95, 0.1 },
		drag = 3,
		accel = V(0, -16, 0),
		parallel = true,
		squash = -0.6,
		to = c.GOLD_DEEP,
	})
end

pieces.vindicate_dust = function(ctx: Fx.Ctx)
	local rim, _, tip, look = lance(ctx)
	local ground = SgKit.ground(rim:Lerp(tip, 0.5))
	local long = (tip - rim).Magnitude
	-- the ground parts to both sides of the lance's line
	Fx.dust(ctx, CFrame.lookAt(ground + UP * 0.4, ground + UP * 0.4 + look), c.DUST, 22, 2.4, {
		area = V(0.6, 0.2, long * 0.85),
		normal = Enum.NormalId.Front,
		spread = 16,
		speed = { 6, 14 },
		life = { 0.45, 0.8 },
	})
	-- ...and a line of its light stays on it, seen from above behind the enemy too
	SgKit.furrow(SgKit.ground(rim), SgKit.ground(tip), c.GOLD_DEEP, {
		pieces = 1,
		jag = 0,
		width = 0.9,
		run = 0.08,
		seconds = 0.8,
		embers = 0,
		simple = ctx.simple,
	})
	-- what is left of it crumbles and falls straight down
	SgKit.after(0.16, function()
		local mid = rim:Lerp(tip, 0.55)
		Fx.spray(ctx, CFrame.lookAt(mid, mid + look), "spark", c.GOLD, 16, {
			area = V(0.3, 0.3, long * 0.8),
			speed = { 0, 0.6 },
			life = { 0.6, 1 },
			sizeSeq = ns(0, 0.5, 0.7, 0.4, 1, 0),
			alpha = { 0.05, 0.6 },
			accel = V(0, -7, 0),
			to = c.GOLD_DEEP,
		})
	end)
end

return { pieces = pieces }
