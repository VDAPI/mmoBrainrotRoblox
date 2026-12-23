--!strict
-- Shield Bash's pieces (Data/SkillFx/shieldBash). The motion: the shield cocked behind the left shoulder (0.115-0.155), flat
-- in the target's face at the hit (0.22), pressed on, drawn back, and pressed again 0.22 s after the hit.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local function face(ctx: Fx.Ctx): Vector3
	return (ctx.at or (Fx.body(ctx) * CFrame.new(0, 0.6, -4)).Position) + UP * 0.9
end

-- A frame whose level is the gong's plane: Y along the blow.
local function gong(at: Vector3, look: Vector3): CFrame
	return CFrame.fromMatrix(at, UP:Cross(look).Unit * -1, look)
end

pieces.shieldBash_cock = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	local live = math.max(0.08, ctx.seconds - 0.06)
	Fx.gather(ctx, hand, "glow", c.GOLD, 3, 70, live - 0.04, { life = { 0.09, 0.14 }, size = { 0.7, 1.1 } })
	-- the gleam runs round the rim
	local a = 0
	Fx.stream(
		ctx,
		function(): CFrame?
			local f = hand()
			a += 0.9
			return if f then CFrame.new(f.Position + V(math.cos(a), math.sin(a), 0) * 1.3) else nil
		end,
		"glow",
		c.GOLD_PALE,
		110,
		live,
		{ speed = { 0, 0 }, life = { 0.07, 0.11 }, size = { 1.1, 0.3 }, alpha = { 0.1, 1 }, emission = 0.8 }
	)
end

pieces.shieldBash_strike = function(ctx: Fx.Ctx)
	local at, look = face(ctx), Fx.look(ctx)
	Fx.pop(ctx, at - look * 1.2, "hitStar", c.GOLD, 6, 0.08)
	Fx.light(ctx, at, c.GOLD, 18, 2.2, 0.35)
end

pieces.shieldBash_gong = function(ctx: Fx.Ctx)
	local at, look = face(ctx), Fx.look(ctx)
	-- three standing rings of sound, one behind another, each larger and darker, all rolling on
	local shades = { c.GOLD_PALE, c.GOLD, c.GOLD_DEEP }
	for i, shade in shades do
		if ctx.simple and i == 2 then
			continue
		end
		SgKit.after(0.05 * (i - 1), function()
			local born = 0
			SgKit.over(0.5, function(u: number): boolean?
				born = u
				return nil
			end)
			SgKit.standDisc(function(): Vector3?
				return at + look * (1.7 * (i - 1) + 2.6 * (1 - (1 - born) ^ 2)) + UP * 0.25 * (i - 1)
			end, "ring", 2.2 + 1.35 * i, shade, { normal = look, seconds = 0.46, from = 0.3, grow = 0.55, alpha = 0 })
		end)
	end
	-- the air bursts out across the shield's face
	local plane = gong(at + look * 0.4, look)
	Fx.spray(ctx, plane, "spark", c.GOLD, 34, {
		colorSeq = Fx.cs(c.GOLD_PALE, c.GOLD, c.GOLD_DEEP, 0.3),
		normal = Enum.NormalId.Front,
		yawSpread = 180,
		spread = 5,
		speed = { 22, 46 },
		drag = 5,
		life = { 0.22, 0.4 },
		sizeSeq = ns(0, 1.3, 0.3, 2.7, 1, 0.4),
		alphaSeq = ns(0, 0, 0.6, 0.2, 1, 1),
		parallel = true,
		squash = -0.55,
	})
	Fx.spray(ctx, plane, "smoke", c.DUST:Lerp(c.STEEL, 0.4), 18, {
		normal = Enum.NormalId.Front,
		yawSpread = 180,
		spread = 6,
		speed = { 14, 24 },
		drag = 5,
		life = { 0.35, 0.6 },
		sizeSeq = ns(0, 1, 0.4, 2.2, 1, 3),
		alphaSeq = ns(0, 0.35, 0.5, 0.6, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
end

pieces.shieldBash_blast = function(ctx: Fx.Ctx)
	local at, look = face(ctx), Fx.look(ctx)
	Fx.spray(ctx, at, "spark", c.SPARK, 22, {
		colorSeq = Fx.cs(c.HOT, c.SPARK, c.GOLD_DEEP, 0.3),
		dir = look + UP * 0.12,
		spread = 18,
		speed = { 26, 60 },
		drag = 4,
		life = { 0.28, 0.5 },
		sizeSeq = ns(0, 1.3, 0.3, 2.8, 1, 0.4),
		alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
		parallel = true,
		squash = -0.5,
		accel = V(0, -18, 0),
	})
	-- the ground behind the enemy is blown clean in a fan
	local g = SgKit.ground(at) + UP * 0.6
	Fx.dust(ctx, CFrame.lookAt(g, g + look), c.DUST, 34, 3.6, {
		normal = Enum.NormalId.Front,
		yawSpread = 38,
		spread = 6,
		speed = { 14, 40 },
		drag = 4.5,
		life = { 0.5, 0.9 },
		alphaSeq = ns(0, 0, 0.5, 0.2, 1, 1),
	})
	Fx.spray(ctx, CFrame.lookAt(g, g + look + UP * 0.6), "debris", c.ROCK, 14, {
		normal = Enum.NormalId.Front,
		spread = 28,
		speed = { 14, 30 },
		life = { 0.5, 0.8 },
		size = { 1.1, 0.7 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = V(0, -46, 0),
		emission = 0,
	})
end

pieces.shieldBash_ring = function(ctx: Fx.Ctx)
	local at, look = face(ctx), Fx.look(ctx)
	SgKit.after(0.22, function()
		-- he presses once more: a lower, duller stroke
		SgKit.standDisc(at + look * 0.6, "ring", 3, c.GOLD_DEEP, {
			normal = look,
			seconds = 0.42,
			from = 0.35,
			grow = 0.6,
			alpha = 0.15,
		})
		-- and the sound settles as gold dust
		Fx.spray(ctx, CFrame.lookAt(at + look * 2.5, at + look * 4), "glow", c.GOLD, 20, {
			area = V(7, 5, 6),
			spread = 180,
			speed = { 0, 1 },
			life = { 0.5, 0.95 },
			sizeSeq = ns(0, 0.8, 0.6, 0.5, 1, 0),
			alphaSeq = ns(0, 1, 0.12, 0.1, 1, 0.8),
			to = c.GOLD_DEEP,
			accel = V(0, -4, 0),
			emission = 0.8,
		})
	end)
end

return { pieces = pieces }
