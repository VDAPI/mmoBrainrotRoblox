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
			width = 0.8,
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
				size = { 2.2, 0.5 },
				alpha = { 0.25, 1 },
				emission = 0.8,
			}
		)
	end)
	Fx.beat(ctx, 0.15, function()
		local p = tip()
		if p then
			Fx.pop(ctx, p, "star", c.GOLD, 4.6, 0.08)
		end
	end)
end

pieces.vindicate_pierce = function(ctx: Fx.Ctx)
	local _, hole, _, look = lance(ctx)
	Fx.pop(ctx, hole - look * 0.6, "glow", c.GOLD_PALE, 4.4, 0.08)
	Fx.light(ctx, hole, c.GOLD, 18, 2, 0.35)
	SgKit.standDisc(hole - look * 0.4, "ring", 3.2, c.GOLD, {
		normal = look,
		seconds = 0.3,
		from = 0.4,
		grow = 0.4,
		alpha = 0.05,
	})
	-- the blocks taken before it: a mark of light on the blade for each
	local marks = math.clamp(math.floor(tonumber(ctx.data.bl) or 0), 0, 3)
	if marks > 0 then
		local grip, tip = Fx.point(ctx, "grip"), Fx.point(ctx, "tip")
		local n = 0
		Fx.stream(
			ctx,
			function(): CFrame?
				local a, b = grip(), tip()
				n += 1
				return if a and b then CFrame.new(a:Lerp(b, 0.25 + 0.25 * (n % marks)) + UP * 0.2) else nil
			end,
			"star",
			c.GOLD_PALE,
			30 * marks,
			0.3,
			{
				speed = { 0, 0 },
				life = { 0.1, 0.14 },
				size = { 2, 1.4 },
				alpha = { 0, 0.7 },
				zOffset = 1,
			}
		)
	end
end

pieces.vindicate_lance = function(ctx: Fx.Ctx)
	local rim, _, tip, look = lance(ctx)
	-- mantle and heart: each narrower and whiter, both closing to a point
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
	SgKit.beam(rim + look * 0.4, tip, "trailSoft", c.GOLD_PALE, {
		core = true,
		width = 1,
		ends = 0.12,
		width1 = 0,
		seconds = 0.3,
		hold = 0.4,
		alpha = 0.1,
		emission = 0.6,
		brightness = 1.2,
	})
end

pieces.vindicate_exit = function(ctx: Fx.Ctx)
	local _, hole, _, look = lance(ctx)
	local right = look:Cross(UP)
	-- the light it drives before it breaks to both sides behind the enemy: two wings of blades
	for _, side in { -1, 1 } do
		for k, blade in { { 0.55, 6.2, 1.7 }, { 1.35, 4.6, 1.3 } } do
			if ctx.simple and k == 2 then
				continue
			end
			SgKit.spike(
				hole + look * 0.9 + right * side * 0.3,
				right * side + UP * blade[1] + look * 0.55,
				blade[2],
				blade[3],
				if k == 1 then c.GOLD else c.GOLD_DEEP,
				{ grow = 0.03, seconds = 0.4, hold = 0.45, alpha = 0.08, emission = 0.5, brightness = 1.2 }
			)
		end
	end
	SgKit.after(0.05, function()
		SgKit.standDisc(hole + look * 3.4, "ring", 4.3, c.GOLD_DEEP, {
			normal = look,
			seconds = 0.36,
			from = 0.35,
			grow = 0.5,
			alpha = 0.2,
		})
	end)
	Fx.spray(ctx, hole + look, "spark", c.GOLD, 30, {
		dir = look + UP * 0.25,
		spread = 40,
		speed = { 18, 44 },
		life = { 0.3, 0.6 },
		sizeSeq = ns(0, 1.4, 0.3, 2.8, 1, 0.3),
		alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
		drag = 3,
		accel = V(0, -18, 0),
		parallel = true,
		squash = -0.45,
		to = c.GOLD_DEEP,
	})
	-- splinters of it, turning over as they fall
	Fx.spray(ctx, hole + look, "iceShard", c.GOLD, 12, {
		dir = look + UP * 0.8,
		spread = 55,
		speed = { 10, 22 },
		drag = 1.5,
		life = { 0.55, 0.95 },
		sizeSeq = ns(0, 1.3, 0.7, 1.1, 1, 0.4),
		alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
		colorSeq = Fx.cs(c.GOLD_PALE, c.GOLD, c.GOLD_DEEP, 0.3),
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		accel = V(0, -28, 0),
		emission = 0.5,
	})
end

pieces.vindicate_dust = function(ctx: Fx.Ctx)
	local rim, hole, tip, look = lance(ctx)
	local ground = SgKit.ground(rim:Lerp(tip, 0.5))
	local long = (tip - rim).Magnitude
	-- the ground parts to both sides of the lance's line
	Fx.dust(ctx, CFrame.lookAt(ground + UP * 0.5, ground + UP * 0.5 + look), c.DUST:Lerp(c.GOLD_PALE, 0.3), 26, 3, {
		area = V(1, 0.2, long * 0.85),
		normal = Enum.NormalId.Top,
		spreadXY = Vector2.new(80, 80),
		speed = { 6, 15 },
		life = { 0.5, 0.9 },
		alphaSeq = ns(0, 0.15, 0.5, 0.4, 1, 1),
	})
	-- ...a gash of its light stays on it, sharp at its end, and the ground is cracked where he stood
	SgKit.spike(SgKit.ground(rim) + UP * 0.12, look, long, 1.1, c.GOLD_DEEP, {
		grow = 0.08,
		seconds = 1,
		hold = 0.4,
		emission = 0.7,
	})
	SgKit.disc(SgKit.ground(hole), "cracks", 3.4, c.GOLD_DEEP, {
		seconds = 1.3,
		from = 0.4,
		grow = 0.08,
		fadeIn = 0.02,
		alpha = 0.15,
		hold = 0.5,
	})
	-- what is left of it crumbles and falls straight down
	SgKit.after(0.16, function()
		local mid = rim:Lerp(tip, 0.55)
		Fx.spray(ctx, CFrame.lookAt(mid, mid + look), "spark", c.GOLD, 20, {
			area = V(1.6, 1, long * 0.8),
			speed = { 0, 0.8 },
			life = { 0.6, 1.1 },
			sizeSeq = ns(0, 1.3, 0.7, 0.9, 1, 0),
			alpha = { 0.05, 0.6 },
			accel = V(0, -7, 0),
			to = c.GOLD_DEEP,
		})
	end)
end

return { pieces = pieces }
