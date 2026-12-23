--!strict
-- Order to Advance's pieces (Data/SkillFx/advanceOrder). The motion: the left hand flat up in the "ready" signal until 0.10
-- before the hit, at the hit (0.54) it chops down at the enemy and the weapon is driven into the earth on the right;
-- 0.30 later the hand is thrown forward again.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

-- where the spearmen stand (studs right of him, studs behind the leader's line)
local ROW: { { number } } = { { -9, 2.2 }, { -6, 1.2 }, { -3, 0.4 }, { 0, -1.6 }, { 3, 0.4 }, { 6, 1.2 }, { 9, 2.2 } }
local SPEAR = 9 -- studs; the leader's is half as long again
local BACK = 3 -- studs behind him the row falls in
local CHARGE = 0.3 -- the second order: the last leap
local LEAP = 0.09

pieces.advanceOrder_ready = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local hand = Fx.point(ctx, "l", 1)
	-- one calm star over the raised hand
	local live = math.max(0.1, ctx.seconds - 0.1 - 0.14)
	SgKit.after(0.14, function()
		SgKit.standDisc(hand, "star", 2.4, c.GOLD, { seconds = live, from = 0.2, grow = 0.4, alpha = 0.1, hold = 0.85 })
		Fx.gather(ctx, Fx.follow(ctx, "l"), "spark", c.GOLD, 4, 50, live * 0.8, {
			life = { 0.16, 0.24 },
			size = { 1.3, 0.5 },
			squash = -0.4,
			parallel = true,
		})
	end)
	-- behind him the row falls in, one spear after another from the middle, upright and dim
	Fx.beat(ctx, 0.34, function()
		for _, man in ROW do
			local at = SgKit.ground((body * CFrame.new(man[1], 0, BACK + man[2])).Position)
			SgKit.after(math.abs(man[1]) / 3 * 0.03, function()
				SgKit.spike(
					function(): Vector3?
						return if Fx.cut(ctx) then nil else at
					end,
					UP,
					if man[1] == 0 then SPEAR * 1.35 else SPEAR,
					0.6,
					c.GOLD_DEEP,
					{ grow = 0.1, seconds = 0.3 - math.abs(man[1]) / 3 * 0.03, hold = 0.95, alpha = 0.45 }
				)
			end)
		end
		Fx.dust(ctx, body * CFrame.new(0, -2.2, BACK + 1), c.DUST, 16, 1.8, {
			area = V(19, 0.2, 2),
			spread = 60,
			speed = { 1, 4 },
		})
	end)
end

pieces.advanceOrder_strike = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local g = SgKit.ground((body * CFrame.new(2.9, 0, 0)).Position)
	Fx.pop(ctx, g + UP * 0.8, "rays", c.HOT, 5, 0.08)
	Fx.light(ctx, body.Position + UP * 2, c.GOLD, 26, 2, 0.45)
	-- the order rolls over the ground to everyone it reaches
	SgKit.disc(Fx.feetOf(ctx), "ring", tonumber(ctx.skill.radius) or 30, c.GOLD, {
		edge = true,
		seconds = 0.6,
		from = 0.1,
		grow = 0.85,
		fadeIn = 0.02,
		alpha = 0.55,
		hold = 0.5,
	})
	Fx.dust(ctx, g + UP * 0.3, c.DUST, 12, 2, { dir = UP, spread = 75, speed = { 6, 14 } })
end

pieces.advanceOrder_line = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local floor = SgKit.ground(body.Position).Y
	local reach = math.max(6, ctx.radius) -- (the leader's point stops at the edge of the blow)
	local now = 0
	SgKit.over(CHARGE + LEAP + 0.1, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	-- the way of the row ahead: a march that gathers speed, a held breath, the leap (their points then stand at the edge)
	local whole = BACK + reach - SPEAR * 0.95 + 1.5
	local function ahead(): number
		local march = math.clamp(now / (CHARGE - 0.04), 0, 1)
		local leap = math.clamp((now - CHARGE) / LEAP, 0, 1)
		return -BACK + whole * (0.5 * march ^ 1.3 + 0.5 * (1 - (1 - leap) ^ 2))
	end
	local function lean(): number
		return math.rad(20 + 48 * math.clamp(now / 0.16, 0, 1) + 14 * math.clamp((now - CHARGE) / LEAP, 0, 1))
	end
	local run = CHARGE + LEAP
	local shafts: { { part: BasePart, foot: () -> Vector3, dir: () -> Vector3, long: number } } = {}
	for i, man in ROW do
		if ctx.simple and i % 2 == 1 then
			continue
		end
		local lead = man[1] == 0
		local long = if lead then SPEAR * 1.35 else SPEAR
		local function foot(): Vector3
			-- (they step: the shafts bob in turn)
			local step = 0.35 * math.abs(math.sin(now * 22 + i * 1.7))
			local p = (body * CFrame.new(man[1], 0, man[2] - ahead())).Position
			return V(p.X, floor + 1.2 + step, p.Z)
		end
		local function dir(): Vector3
			local a = lean()
			return body.LookVector * math.sin(a) + UP * math.cos(a)
		end
		shafts[#shafts + 1] = {
			part = Pool.part("Cylinder", c.GOLD_DEEP, V(long, 0.3, 0.3), Enum.Material.Metal, 0),
			foot = foot,
			dir = dir,
			long = long,
		}
		-- the head: a broad leaf of light, a third of the spear
		SgKit.spike(
			foot,
			dir,
			long * 0.42,
			if lead then 1.5 else 1.05,
			if lead then c.GOLD:Lerp(c.GOLD_PALE, 0.4) else c.GOLD,
			{
				from = long * 0.72,
				shoulder = if lead then 0.25 else nil, -- (one beam more)
				seconds = run + 0.08,
				hold = 0.85,
				emission = 0.6,
				brightness = 1.3,
			}
		)
	end
	local function put()
		for _, s in shafts do
			local d = s.dir()
			local mid = s.foot() + d * s.long / 2
			s.part.CFrame = CFrame.lookAt(mid, mid + d) * CFrame.Angles(0, math.pi / 2, 0)
		end
	end
	put()
	SgKit.over(run + 0.06, function(): boolean?
		put()
		return nil
	end, function()
		for _, s in shafts do
			Pool.release(s.part)
		end
	end)
	local function row(back: number, up: number): () -> CFrame?
		return function(): CFrame?
			local p = (body * CFrame.new(0, 0, back - ahead())).Position
			local at = V(p.X, floor + up, p.Z)
			return CFrame.lookAt(at, at + body.LookVector)
		end
	end
	local function points(): CFrame?
		-- where the middle of the row has its heads
		local out = SPEAR * 0.8 * math.sin(lean())
		local p = (body * CFrame.new(0, 0, 1.2 - ahead() - out)).Position
		local at = V(p.X, floor + 1.4 + SPEAR * 0.8 * math.cos(lean()), p.Z)
		return CFrame.lookAt(at, at + body.LookVector)
	end
	-- pennants of fire behind the points, the earth under their boots
	Fx.stream(ctx, points, "fire", c.GOLD_DEEP, 130, run, {
		colorSeq = Fx.cs(c.GOLD_PALE, c.GOLD_DEEP, c.EMBER, 0.3),
		normal = Enum.NormalId.Back,
		area = V(18, 1.4, 0.6),
		spread = 12,
		speed = { 4, 10 },
		life = { 0.18, 0.34 },
		sizeSeq = ns(0, 1, 0.3, 2.1, 1, 0.4),
		alphaSeq = ns(0, 0.15, 0.6, 0.4, 1, 1),
		rot = { -30, 30 },
		emission = 0.5,
	})
	Fx.stream(ctx, row(1.5, 0.8), "smoke", c.DUST, 190, run, {
		normal = Enum.NormalId.Back,
		area = V(20, 0.4, 1),
		spread = 35,
		speed = { 3, 9 },
		drag = 3,
		life = { 0.5, 0.95 },
		sizeSeq = ns(0, 2, 0.4, 4, 1, 5.2),
		alphaSeq = ns(0, 0, 0.4, 0.25, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -40, 40 },
		emission = 0,
	})
	Fx.stream(ctx, row(0, 0.4), "debris", c.ROCK, 60, run, {
		area = V(19, 0.2, 1),
		spread = 30,
		speed = { 8, 18 },
		life = { 0.4, 0.7 },
		size = { 0.9, 0.5 },
		rot = { 0, 360 },
		rotSpeed = { -260, 260 },
		accel = V(0, -44, 0),
		emission = 0,
	})
	-- the ground lights up under the front and goes with it
	SgKit.disc(Fx.feetOf(ctx), "glow", 10, c.GOLD_DEEP, {
		seconds = run + 0.35,
		from = 0.7,
		fadeIn = 0.03,
		alpha = 0.3,
		follow = function(): Vector3?
			return (body * CFrame.new(0, 0, -4 - ahead())).Position
		end,
	})
end

pieces.advanceOrder_break = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local g = SgKit.ground(body.Position)
	local reach = math.max(6, ctx.radius)
	SgKit.after(CHARGE + LEAP * 0.6, function()
		local at = g + body.LookVector * (reach - 1) + UP * 2.6
		local front = CFrame.lookAt(at, at + body.LookVector + UP * 0.12)
		Fx.light(ctx, at + UP, c.HOT, 26, 2.4, 0.35)
		-- the row hits home: the light goes on without the spears
		Fx.spray(ctx, front, "spark", c.GOLD, 48, {
			colorSeq = Fx.cs(c.GOLD_PALE, c.GOLD, c.EMBER, 0.35),
			normal = Enum.NormalId.Front,
			area = V(19, 2.5, 0.5),
			spread = 14,
			speed = { 24, 52 },
			drag = 4,
			life = { 0.28, 0.5 },
			sizeSeq = ns(0, 2, 0.3, 4, 1, 0.8),
			alphaSeq = ns(0, 0, 0.6, 0.2, 1, 1),
			squash = -0.45,
			parallel = true,
		})
		Fx.spray(ctx, front - UP * 2, "smoke", c.DUST, 26, {
			normal = Enum.NormalId.Front,
			area = V(20, 0.6, 1),
			spread = 20,
			speed = { 10, 26 },
			drag = 4,
			life = { 0.55, 1 },
			sizeSeq = ns(0, 2.4, 0.4, 4.6, 1, 5.8),
			alphaSeq = ns(0, 0.1, 0.4, 0.35, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
	end)
	SgKit.after(CHARGE + LEAP + 0.08, function()
		-- splinters of the spears sink where they broke
		local over = g + body.LookVector * reach * 0.85 + UP * 4
		Fx.spray(ctx, CFrame.lookAt(over, over + body.LookVector), "foil", c.GOLD, 24, {
			area = V(20, 3, 5),
			spread = 180,
			speed = { 0, 1.5 },
			life = { 0.8, 1.4 },
			sizeSeq = ns(0, 0.9, 1, 0.5),
			alphaSeq = ns(0, 0.1, 0.7, 0.2, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -140, 140 },
			accel = V(0, -4.5, 0),
		})
	end)
end

-- Everyone the order reaches: a spear of light at the shoulder, thrown the way of the attack, its light on the body.
pieces.advanceOrder_ally = function(ctx: Fx.Ctx)
	local root = SgKit.root(ctx.target)
	if not root then
		return
	end
	local look = Fx.look(ctx)
	local right = look:Cross(UP)
	local now = 0
	SgKit.over(0.8, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	local LONG = 7.5
	local function foot(): Vector3?
		return if root.Parent then root.Position + right * 1.7 - UP * 2 + look * 3 * math.max(0, now - 0.4) else nil
	end
	local function dir(): Vector3
		local a = math.rad(5 + 60 * math.clamp((now - 0.3) / 0.12, 0, 1))
		return look * math.sin(a) + UP * math.cos(a)
	end
	local shaft = Pool.part("Cylinder", c.GOLD_DEEP, V(LONG, 0.26, 0.26), Enum.Material.Metal, 1)
	SgKit.over(0.8, function(u: number): boolean?
		local p, d = foot(), dir()
		if not p then
			return false
		end
		local mid = p + d * LONG / 2
		shaft.CFrame = CFrame.lookAt(mid, mid + d) * CFrame.Angles(0, math.pi / 2, 0)
		shaft.Transparency = math.clamp((u - 0.75) / 0.25, 0, 1)
		return nil
	end, function()
		Pool.release(shaft)
	end)
	SgKit.spike(foot, dir, LONG * 0.42, 0.95, c.GOLD, { from = LONG * 0.72, seconds = 0.8, hold = 0.7, emission = 0.6 })
	Fx.stream(
		ctx,
		function(): CFrame?
			return if root.Parent then root.CFrame - UP * 1.8 else nil
		end,
		"spark",
		c.GOLD,
		40,
		0.5,
		{
			area = V(2.6, 0.4, 2.6),
			spread = 6,
			speed = { 7, 13 },
			life = { 0.35, 0.55 },
			size = { 1.5, 0.5 },
			squash = -0.3,
		}
	)
end

return { pieces = pieces }
