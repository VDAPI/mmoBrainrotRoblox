--!strict
-- Brand of Light's pieces (Data/SkillFx/brandOfLight). The motion: the mace warms up low at the right, tips over and is set
-- down on the target from above at the hit (0.25), pressed twice with a twist. The enemy may stand 12 studs off, so the
-- seal is there with him.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local DROP = 0.09 -- seconds the seal falls (before the hit)
local HANG = 6.5 -- studs over the enemy's middle it lights up
local AGAIN = 0.16 -- the second press
local TWIST = 25 -- degrees
local BURN = 1.5 -- seconds the mark stays

pieces.brandOfLight_heat = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	local live = math.max(0.05, ctx.seconds - 0.04)
	Fx.stream(ctx, tip, "fire", c.HOLY, 60, live, {
		colorSeq = Fx.cs(c.HOLY_PALE, c.HOLY, c.GOLD_DEEP, 0.3),
		speed = { 1.5, 4 },
		spread = 12,
		life = { 0.16, 0.28 },
		sizeSeq = ns(0, 1.2, 0.4, 2, 1, 0.5),
		alpha = { 0.15, 1 },
		rot = { -20, 20 },
		emission = 0.5,
	})
	Fx.gather(ctx, tip, "spark", c.HOLY_PALE, 3, 60, live, {
		life = { 0.12, 0.18 },
		size = { 1, 0.4 },
		squash = -0.4,
		parallel = true,
	})
	local aim = ctx.aim
	if not aim then
		return
	end
	local fall = 0
	local function at(): Vector3?
		return if Fx.cut(ctx) then nil else aim + UP * HANG * (1 - fall * fall)
	end
	SgKit.after(math.max(0, ctx.seconds - 0.17), function()
		if Fx.cut(ctx) then
			return
		end
		-- (gone as the mark takes over)
		SgKit.standDisc(at, "ring", 4.8, c.HOLY, { seconds = 0.165, fadeIn = 0.06, alpha = 0.05, angle = -TWIST })
		SgKit.standDisc(at, "rays", 4.8, c.HOLY_PALE, { seconds = 0.165, fadeIn = 0.06, alpha = 0.05, angle = -TWIST })
	end)
	Fx.beat(ctx, DROP, function()
		SgKit.over(DROP, function(u: number): boolean?
			fall = u
			return nil
		end)
		-- the streak of its fall
		Fx.stream(
			ctx,
			function(): CFrame?
				local p = at()
				return if p then CFrame.new(p) else nil
			end,
			"fire",
			c.HOLY,
			160,
			DROP,
			{
				colorSeq = Fx.cs(c.HOLY_PALE, c.HOLY, c.GOLD_DEEP, 0.3),
				area = V(5, 0.4, 3.4),
				speed = { 1, 3 },
				life = { 0.14, 0.26 },
				size = { 2.8, 0.8 },
				alpha = { 0.3, 1 },
				emission = 0.5,
			}
		)
	end)
end

local function chest(ctx: Fx.Ctx): () -> Vector3?
	local target, at = ctx.target, ctx.at
	return function(): Vector3?
		local p = if target and target.Parent then SgKit.centre(target) else at
		return if p then p - UP * 0.4 else nil
	end
end

pieces.brandOfLight_press = function(ctx: Fx.Ctx)
	local where = chest(ctx)
	local at = where()
	if not at then
		return
	end
	local g = SgKit.ground(at)
	Fx.pop(ctx, at, "rays", c.HOLY_CREAM, 8, 0.08)
	Fx.light(ctx, at + UP, c.HOLY, 16, 1.8, 0.5)
	local function sparks(n: number, power: number)
		local p = where() or at
		-- pressed out to the sides, all round
		Fx.ring(ctx, p, "spark", c.HOLY, n, 24 * power, {
			colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.3),
			spread = 14,
			speed = { 14 * power, 27 * power },
			drag = 3,
			life = { 0.3, 0.55 },
			sizeSeq = ns(0, 1.2, 0.3, 2.3, 1, 0.3),
			squash = -0.45,
			accel = V(0, -26, 0),
			parallel = true,
		})
	end
	sparks(30, 1.15)
	-- it hisses: steam to both sides, dust pressed out of the ground
	Fx.smoke(ctx, CFrame.new(at), c.HOLY_CREAM, 9, 2.2, {
		spread = 180,
		speed = { 5, 9 },
		drag = 3.5,
		alphaSeq = ns(0, 0.45, 0.4, 0.6, 1, 1),
		life = { 0.6, 1.1 },
		emission = 0.15,
	})
	Fx.ring(ctx, g + UP * 0.4, "smoke", c.DUST, 14, 13, {
		life = { 0.4, 0.7 },
		sizeSeq = ns(0, 0.9, 1, 2.4),
		alphaSeq = ns(0, 0.35, 0.5, 0.6, 1, 1),
		drag = 4.5,
		rot = { 0, 360 },
		emission = 0,
	})
	SgKit.after(AGAIN, function()
		local p = where()
		if p then
			Fx.pop(ctx, p, "glow", c.HOLY_PALE, 6, 0.12, { emission = 0.6 })
			sparks(16, 0.75)
		end
	end)
end

pieces.brandOfLight_mark = function(ctx: Fx.Ctx)
	local where = chest(ctx)
	if not where() then
		return
	end
	local function turn(t: number): number
		-- the second press twists it
		local u = math.clamp((t - AGAIN) / 0.07, 0, 1)
		return -TWIST + TWIST * u
	end
	-- pressed in: it is squeezed from the falling seal's size into the mark
	SgKit.standDisc(where, "dustRing", 5, c.HOLY_PALE, { seconds = 0.4, from = 0.6, grow = 0.8, alpha = 0.2 })
	SgKit.standDisc(where, "ring", 3.3, c.HOLY, { seconds = BURN, alpha = 0, turn = turn })
	SgKit.standDisc(where, "rays", 3.5, c.HOLY_PALE, { seconds = BURN, alpha = 0, turn = turn })
	SgKit.disc(where() :: Vector3, "cracks", 5, c.HOLY, {
		seconds = BURN,
		from = 0.3,
		grow = 0.06,
		fadeIn = 0.02,
		alpha = 0.15,
		lift = 0.12,
	})
end

pieces.brandOfLight_burn = function(ctx: Fx.Ctx)
	local where = chest(ctx)
	SgKit.after(0.05, function()
		-- the rim burns on
		Fx.stream(
			ctx,
			function(): CFrame?
				local p = where()
				local a = SgKit.rng:NextNumber(0, math.pi * 2)
				return if p then CFrame.new(p + V(math.cos(a) * 2.5, math.sin(a) * 2.5, -math.sin(a) * 1.5)) else nil
			end,
			"fire",
			c.HOLY,
			75,
			BURN - 0.5,
			{
				colorSeq = Fx.cs(c.HOLY_PALE, c.HOLY, c.HEAT, 0.35),
				speed = { 2, 5 },
				spread = 8,
				life = { 0.3, 0.5 },
				sizeSeq = ns(0, 0.9, 0.35, 2, 1, 0.4),
				alpha = { 0.15, 1 },
				rot = { -20, 20 },
				emission = 0.5,
			}
		)
		Fx.stream(
			ctx,
			function(): CFrame?
				local p = where()
				return if p then CFrame.new(p) else nil
			end,
			"spark",
			c.HOLY_PALE,
			26,
			BURN - 0.5,
			{
				area = V(3, 3.5, 3),
				speed = { 3, 7 },
				spread = 25,
				life = { 0.5, 0.9 },
				size = { 0.7, 0.1 },
			}
		)
	end)
end

return { pieces = pieces }
