--!strict
-- Chains of Light's pieces (Data/SkillFx/holyChains). The motion is a harpoon: the left fist behind the shoulder at 0.165,
-- thrown at the target's feet at 0.25 (hit), yanked to the hip at 0.42, a second, deeper pull at 0.58. One heavy chain
-- from the fist, three short ones out of the ground, and a hoop that the pulls draw tight.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

-- Seconds since the call (up to `seconds`), read every frame.
local function timer(seconds: number): () -> number
	local now = 0
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	return function(): number
		return now
	end
end

local FLY = 0.08 -- the chain is there
local YANK = 0.17 -- the first pull
local SNAP = 0.33 -- the second: the long chain comes apart
local LINKS = 1.05 -- studs from link to link
local ANCHOR = 5 -- studs from the enemy the short ones are pegged at
local PEGS = { { 35, 1.4 }, { 160, 2.2 }, { 278, 0 } } -- degrees round it, how far over the waist it holds

-- How long the skill holds it (breakpoints lengthen it).
local function heldFor(ctx: Fx.Ctx): number
	local effects = if ctx.skill then ctx.skill.effects else nil
	for _, effect in (effects or {}) :: { any } do
		if effect.kind == "root" then
			local d = effect.duration
			return math.clamp(tonumber(if type(d) == "table" then d[1] else d) or 2, 0.8, 5)
		end
	end
	return 2
end

pieces.holyChains_link = function(ctx: Fx.Ctx)
	local fist = Fx.point(ctx, "l")
	local live = math.max(0.05, ctx.seconds - 0.02)
	-- one great link grows over the fist, turning, light drawn into it
	SgKit.standDisc(fist, "ring", 1.6, c.HOLY_PALE, {
		seconds = live,
		from = 0.15,
		grow = 0.9,
		alpha = 0,
		hold = 1,
		aspect = 0.62,
		roll = 9,
	})
	Fx.stream(ctx, Fx.follow(ctx, "l"), "glow", c.HOLY, 50, live, {
		speed = { 0, 0.3 },
		life = { 0.1, 0.14 },
		size = { 2.6, 1.2 },
		alpha = { 0.4, 1 },
		locked = true,
		emission = 0.6,
	})
	Fx.gather(ctx, Fx.follow(ctx, "l"), "spark", c.HOLY_PALE, 3.6, 70, live * 0.8, {
		life = { 0.12, 0.18 },
		size = { 1.4, 0.5 },
		squash = -0.4,
		parallel = true,
	})
end

pieces.holyChains_throw = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local fist = SgKit.follow(ctx.caster, "l")
	local feet = SgKit.follow(ctx.target, "feet")
	local now = timer(SNAP + 0.1)
	local last = SgKit.ground(at)
	local function ends(): (Vector3?, Vector3?)
		local a, b = fist(), feet()
		if b then
			last = b.Position
		end
		return if a then a.Position else nil, last + UP * (0.5 + 2.2 * math.clamp((now() - YANK + 0.05) / 0.06, 0, 1))
	end
	-- slack until the yank, then taut
	SgKit.chain(ends, c.HOLY_PALE, {
		seconds = YANK,
		hold = 1,
		key = "dustRing",
		link = 1.5,
		gap = LINKS,
		sag = 0.9,
		throw = FLY,
		core = c.HOLY,
		coreWidth = 0.4,
	})
	SgKit.after(YANK, function()
		SgKit.chain(ends, c.HOLY_CREAM, {
			seconds = SNAP - YANK,
			hold = 1,
			key = "dustRing",
			link = 1.4,
			gap = LINKS,
			core = c.HOLY_PALE,
			coreWidth = 0.5,
		})
	end)
	-- a flash runs along it with each pull
	for _, t in { YANK, SNAP - 0.05 } do
		SgKit.after(t, function()
			local a, b = ends()
			if a and b then
				local from, to = a, b
				local u = timer(0.08)
				Fx.stream(
					ctx,
					function(): CFrame?
						return CFrame.new(from:Lerp(to, math.min(1, u() / 0.07)))
					end,
					"glow",
					c.HOLY_CREAM,
					120,
					0.08,
					{ speed = { 0, 0 }, life = { 0.08, 0.12 }, size = { 2.4, 0.8 }, emission = 0.7 }
				)
			end
		end)
	end
	-- it breaks: links drop to the ground
	SgKit.after(SNAP, function()
		local a, b = ends()
		if not a or not b then
			return
		end
		Fx.spray(ctx, CFrame.lookAt(a:Lerp(b, 0.5), b), "ring", c.HOLY_PALE, 12, {
			area = V(0.4, 0.4, (b - a).Magnitude * 0.9),
			speed = { 1, 5 },
			life = { 0.5, 0.8 },
			size = { 1.2, 0.8 },
			alphaSeq = ns(0, 0, 0.6, 0.2, 1, 1),
			accel = V(0, -26, 0),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.6,
		})
	end)
end

pieces.holyChains_seize = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local held = heldFor(ctx)
	local whole = math.max(0.4, held - FLY)
	local g = SgKit.ground(at)
	local feet = SgKit.follow(ctx.target, "feet")
	SgKit.after(FLY, function()
		local last = g
		local function waist(): Vector3
			local f = feet()
			if f then
				last = f.Position
			end
			return last + UP * 2.7
		end
		-- the hoop, drawn tighter by the pulls
		SgKit.standDisc(waist, "ring", 2.3, c.HOLY_PALE, {
			normal = V(0.22, 1, 0.3).Unit,
			seconds = whole,
			from = 1.5,
			grow = (SNAP - FLY) / whole,
			alpha = 0,
			hold = 0.7,
			edge = true,
		})
		-- three short chains out of the ground: a taut core and the links on it
		for i, spec in PEGS do
			if ctx.simple and i == 3 then
				continue
			end
			local a = math.rad(spec[1])
			local out = V(math.cos(a), 0, math.sin(a))
			local peg = g + out * ANCHOR - UP * 0.3
			SgKit.chain(
				function(): (Vector3?, Vector3?)
					return peg, waist() + out * 1.2 + UP * spec[2]
				end,
				c.HOLY_PALE,
				{
					seconds = whole,
					hold = 0.7,
					throw = 0.07,
					key = "dustRing",
					link = 1.35,
					gap = LINKS,
					core = c.HOLY,
					coreWidth = 0.42,
				}
			)
		end
		SgKit.disc(g, "cracks", ANCHOR * 1.25, c.HOLY, {
			seconds = whole,
			from = 0.3,
			grow = 0.06,
			fadeIn = 0.02,
			alpha = 0.1,
			hold = 0.5,
			lift = 0.12,
		})
		Fx.stream(
			ctx,
			function(): CFrame?
				local a = SgKit.rng:NextNumber(0, math.pi * 2)
				return CFrame.new(waist() + V(math.cos(a), 0, math.sin(a)) * 2.3)
			end,
			"spark",
			c.HOLY_PALE,
			16,
			whole * 0.8,
			{ speed = { 0.5, 2 }, life = { 0.5, 0.8 }, size = { 1, 0.1 }, accel = V(0, -8, 0) }
		)
	end)
end

pieces.holyChains_bite = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(FLY, function()
		Fx.light(ctx, g + UP * 3, c.HOLY_PALE, 18, 2, 0.4)
		-- the pegs burst out of the ground
		Fx.ring(ctx, g + UP * 0.6, "debris", c.ROCK, 12, 16, {
			spread = 30,
			life = { 0.5, 0.8 },
			size = { 0.9, 0.5 },
			accel = V(0, -30, 0),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0,
		})
		Fx.ring(ctx, g + UP * 0.6, "smoke", c.DUST, 18, 20, {
			life = { 0.45, 0.8 },
			sizeSeq = ns(0, 1, 0.4, 2.4, 1, 3),
			alphaSeq = ns(0, 0.3, 0.4, 0.5, 1, 1),
			drag = 4.5,
			rot = { 0, 360 },
			emission = 0,
		})
	end)
	-- both pulls bite: the second one harder
	for i, t in { YANK, SNAP } do
		SgKit.after(t, function()
			local p = if ctx.target then SgKit.centre(ctx.target) else at
			Fx.pop(ctx, p, "hitStar", c.HOLY_CREAM, 4 + i * 1.8, 0.08)
			Fx.spray(ctx, p, "spark", c.HOLY_PALE, 8 + i * 5, {
				speed = { 14, 30 },
				drag = 3,
				life = { 0.3, 0.5 },
				sizeSeq = ns(0, 1.2, 0.3, 2.6, 1, 0.4),
				squash = -0.45,
				accel = V(0, -30, 0),
				parallel = true,
			})
		end)
	end
end

return { pieces = pieces }
