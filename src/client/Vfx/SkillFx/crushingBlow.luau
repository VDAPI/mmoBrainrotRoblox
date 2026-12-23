--!strict
-- Crushing Blow's pieces (Data/SkillFx/crushingBlow). The motion: the shield heaved over the head (0.22, held to 0.31), on
-- the target's helmet face down at the hit (0.40), pressed below the belt by 0.50 and held there.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local R = 4.2 -- studs of the lid
local IRON = c.STEEL_DARK:Lerp(c.ASH, 0.75)
local HANG = 10 -- studs over the ground where it forms
local HELM = 5.6 -- its height at the hit
local DROP = 0.08 -- seconds from the hit to the ground

local function under(ctx: Fx.Ctx): Vector3
	return SgKit.ground(ctx.at or ctx.aim or (Fx.body(ctx) * CFrame.new(0, 0, -5)).Position)
end

-- The iron band round a lid whose middle `where` answers.
local function band(
	where: () -> Vector3?,
	seconds: number,
	alpha: number,
	hold: number,
	high: number,
	color: Color3?,
	r: number?
)
	local reach = r or R
	for i = 0, 2 do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color or c.STEEL_DARK:Lerp(c.ASH, 0.45), {
			core = true,
			width = high,
			seconds = seconds,
			hold = hold,
			alpha = alpha,
			emission = if color then 0.35 else 0,
			path = {
				fn = function(u: number): Vector3?
					local p = where()
					local a = (i + u) / 3 * math.pi * 2
					return if p then p + V(math.cos(a) * reach, 0, math.sin(a) * reach) else nil
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
end

pieces.crushingBlow_raise = function(ctx: Fx.Ctx)
	Fx.beat(ctx, 0.26, function()
		local target = SgKit.centreOf(ctx.target)
		local fallback = under(ctx)
		local t = 0
		SgKit.over(0.26, function(_: number, now: number): boolean?
			t = now
			return nil
		end)
		-- it hangs, then falls with the shield in the last 0.06 s
		local function lid(): Vector3?
			if Fx.cut(ctx) then
				return nil
			end
			local p = if ctx.target then target() else fallback
			if not p then
				return nil
			end
			local fall = math.clamp((t - 0.2) / 0.06, 0, 1)
			return SgKit.ground(p) + UP * (HANG - (HANG - HELM) * fall * fall)
		end
		SgKit.standDisc(lid, "runeWarrior", R, c.GOLD, {
			normal = UP,
			seconds = 0.27,
			from = 0.35,
			grow = 0.6,
			fadeIn = 0.1,
			alpha = 0,
			roll = 2,
		})
		-- grit is lifted off the ground toward it, and gold off the raised shield
		Fx.spray(ctx, CFrame.new(under(ctx) + UP * 0.4), "smoke", c.DUST, 12, {
			area = V(7, 0.2, 7),
			spread = 8,
			speed = { 12, 24 },
			drag = 3,
			life = { 0.2, 0.32 },
			size = { 0.9, 1.6 },
			alpha = { 0.45, 1 },
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.stream(ctx, Fx.follow(ctx, "l"), "glow", c.GOLD, 70, 0.17, {
			area = V(2, 0.4, 2),
			spread = 10,
			speed = { 14, 26 },
			drag = 2,
			life = { 0.14, 0.24 },
			size = { 1, 0.3 },
			alpha = { 0.2, 1 },
			emission = 0.8,
		})
	end)
end

pieces.crushingBlow_clang = function(ctx: Fx.Ctx)
	local g = under(ctx)
	Fx.pop(ctx, g + UP * (HELM - 0.6), "hitStar", c.GOLD, 6, 0.07)
	SgKit.after(DROP, function()
		Fx.light(ctx, g + UP * 3, c.GOLD, 20, 2.4, 0.45)
	end)
end

pieces.crushingBlow_lid = function(ctx: Fx.Ctx)
	local g = under(ctx)
	local high = HELM
	SgKit.over(DROP, function(u: number): boolean?
		high = HELM * (1 - u ^ 1.5) + 0.35
		return nil
	end)
	local function lid(): Vector3?
		return g + UP * high
	end
	local function seal(): Vector3?
		return lid() :: Vector3 + UP * 0.35
	end
	-- dark iron, the seal on it, an iron band for its thickness; the seal lies on the ground and burns out
	if not ctx.simple then
		for i = 1, 2 do
			SgKit.standDisc(lid, "glow", R * (0.95 + 0.6 * i), IRON, { normal = UP, seconds = 0.8, alpha = 0 })
		end
	end
	SgKit.standDisc(seal, "runeWarrior", R, c.GOLD, { normal = UP, seconds = 1.5, alpha = 0 })
	band(lid, 0.6, 0, 0.5, 1.2)
	-- its gold rim and the rivets in it
	if not ctx.simple then
		band(seal, 0.75, 0, 0.6, 0.32, c.GOLD_DEEP, R * 1.02)
	end
	local rivets: { BasePart } = {}
	for i = 1, if ctx.simple then 6 else 12 do
		rivets[i] = Pool.part("Ball", c.GOLD, V(0.6, 0.6, 0.6), Enum.Material.Metal, 0)
	end
	SgKit.over(0.75, function(u: number): boolean?
		local p = lid() :: Vector3
		for i, rivet in rivets do
			local a = i / #rivets * math.pi * 2
			rivet.CFrame = CFrame.new(p + V(math.cos(a) * R * 0.86, 0.15, math.sin(a) * R * 0.86))
			rivet.Transparency = math.clamp((u - 0.7) / 0.3, 0, 1)
		end
		return nil
	end, function()
		for _, rivet in rivets do
			Pool.release(rivet)
		end
	end)
	-- the air it dragged down with it
	Fx.spray(ctx, CFrame.new(g + UP * 9), "spark", c.GOLD, 26, {
		area = V(R * 1.7, 4, R * 1.7),
		normal = Enum.NormalId.Bottom,
		spread = 1,
		speed = { 44, 64 },
		life = { 0.1, 0.17 },
		sizeSeq = ns(0, 2, 0.5, 3.4, 1, 1),
		alphaSeq = ns(0, 0.5, 0.5, 0.1, 1, 0.9),
		to = c.GOLD_DEEP,
		parallel = true,
		squash = -0.75,
		emission = 0.7,
	})
end

pieces.crushingBlow_crater = function(ctx: Fx.Ctx)
	local g = under(ctx)
	SgKit.after(DROP, function()
		SgKit.disc(g, "cracks", 7.5, c.ASH, { seconds = 1.7, from = 0.45, grow = 0.06, fadeIn = 0.02, alpha = 0 })
		-- squeezed out flat from under the rim
		Fx.ring(ctx, g + UP * 0.6, "smoke", c.DUST, 34, 34, {
			drag = 5,
			spread = 5,
			life = { 0.5, 0.85 },
			sizeSeq = ns(0, 1.6, 0.3, 3, 1, 4.2),
			alphaSeq = ns(0, 0.05, 0.45, 0.35, 1, 1),
			accel = V(0, 3, 0),
			rot = { 0, 360 },
			rotSpeed = { -50, 50 },
			emission = 0,
		})
		Fx.ring(ctx, g + UP * 0.5, "spark", c.SPARK, 30, 52, {
			colorSeq = Fx.cs(c.GOLD_PALE, c.GOLD, c.GOLD_DEEP, 0.3),
			drag = 5,
			spread = 4,
			life = { 0.24, 0.4 },
			sizeSeq = ns(0, 1.3, 0.3, 2.6, 1, 0.4),
			alphaSeq = ns(0, 0, 0.6, 0.2, 1, 1),
			parallel = true,
			squash = -0.5,
		})
		-- stones jump straight up round it
		Fx.spray(ctx, CFrame.new(g + UP * 0.4), "debris", c.ROCK, 24, {
			area = V(R * 2.3, 0.2, R * 2.3),
			spread = 9,
			speed = { 16, 34 },
			life = { 0.6, 1 },
			size = { 1.3, 0.8 },
			alphaSeq = ns(0, 0, 0.8, 0, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -260, 260 },
			accel = V(0, -60, 0),
			emission = 0,
		})
		-- soil spurts between them
		Fx.spray(ctx, CFrame.new(g + UP * 0.6), "smoke", c.DUST_DARK, 18, {
			area = V(R * 2, 0.4, R * 2),
			spread = 7,
			speed = { 14, 40 },
			drag = 6,
			life = { 0.4, 0.65 },
			sizeSeq = ns(0, 1.2, 0.3, 2.4, 1, 3),
			alphaSeq = ns(0, 0.05, 0.5, 0.25, 1, 1),
			parallel = true,
			squash = -0.25,
			accel = V(0, -8, 0),
			emission = 0,
		})
	end)
end

pieces.crushingBlow_settle = function(ctx: Fx.Ctx)
	local g = under(ctx)
	SgKit.after(DROP + 0.22, function()
		Fx.smoke(ctx, CFrame.new(g + UP * 0.5), c.DUST, 9, 2.6, {
			area = V(R * 2, 0.2, R * 2),
			alphaSeq = ns(0, 1, 0.2, 0.5, 0.6, 0.65, 1, 1),
			life = { 0.8, 1.3 },
		})
		Fx.embers(ctx, g + UP * 0.3, c.GOLD, 14, R * 1.8, { size = { 0.6, 0 }, life = { 0.6, 1.1 } })
	end)
end

return { pieces = pieces }
