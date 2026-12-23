--!strict
-- Shield Wall's pieces (Data/SkillFx/shieldWall). The motion: the shield is heaved over the head (0.29) and its edge driven
-- into the ground at the hit (0.46); 0.20 later something hits the wall and it tips onto him, by 0.31 he has heaved it back.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local OUT = 6.6 -- studs ahead of him the rampart stands
local STEP = 28 -- degrees between the shields
local ORDER = 0.035 -- seconds between one and the next, from the middle outwards
local RISE = 0.09
local SHOCK = 0.2 -- the blow on the wall
local BACK = 0.31
local THIN = 0.24 -- from here the enemy shows through
local SINK = 0.95 -- they go back into the ground...
local GONE = 1.25
local WIDE = 2.9
local RIM = 0.7
local PEAK = 0.15 -- the share of its height that closes to a point

type Shield = { foot: CFrame, tall: number, late: number, parts: { BasePart }, frame: CFrame }

-- A giant's tower shield: a steel board closing to a low point, let into a gold one a little larger (its rim), and the boss.
local function forge(tall: number, wide: number, rim: number): { BasePart }
	local steel = c.STEEL_DARK:Lerp(c.STEEL_DEEP, 0.35)
	local metal = Enum.Material.Metal
	local board, peak = tall * (1 - PEAK), tall * PEAK
	return {
		Pool.part("Block", steel, V(wide, board, 0.6), metal, 0),
		Pool.part("Wedge", steel, V(0.6, peak, wide / 2), metal, 0),
		Pool.part("Wedge", steel, V(0.6, peak, wide / 2), metal, 0),
		Pool.part("Block", c.GOLD_DEEP, V(wide + rim, board, 0.36), metal, 0),
		Pool.part("Wedge", c.GOLD_DEEP, V(0.36, peak, (wide + rim) / 2), metal, 0),
		Pool.part("Wedge", c.GOLD_DEEP, V(0.36, peak, (wide + rim) / 2), metal, 0),
		Pool.part("Ball", c.GOLD, Vector3.one * wide * 0.62, metal, 0),
	}
end

-- Stands it on `f` (the middle of its lower edge, its face along the look).
local function stand(parts: { BasePart }, f: CFrame, tall: number, wide: number, rim: number, clear: number)
	local board, peak = tall * (1 - PEAK) / 2, tall * (1 - PEAK / 2)
	local lift = rim * 0.6 -- the rim stands over the board
	local quarter = (wide + rim) / 4
	local at = {
		CFrame.new(0, board, 0),
		CFrame.new(wide / 4, peak, 0) * CFrame.Angles(0, -math.pi / 2, 0),
		CFrame.new(-wide / 4, peak, 0) * CFrame.Angles(0, math.pi / 2, 0),
		CFrame.new(0, board + lift, 0),
		CFrame.new(quarter, peak + lift, 0) * CFrame.Angles(0, -math.pi / 2, 0),
		CFrame.new(-quarter, peak + lift, 0) * CFrame.Angles(0, math.pi / 2, 0),
		CFrame.new(0, tall * 0.6, 0),
	}
	for k, part in parts do
		part.CFrame = f * at[k]
		-- the gold board behind thins first: through the steel it would be an orange wall
		part.Transparency = if k >= 4 and k <= 6 and clear > 0 then math.min(1, 0.65 + clear) else clear
	end
end

pieces.shieldWall_heave = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	Fx.gather(ctx, Fx.follow(ctx, "l"), "spark", c.GOLD, 5, 70, math.max(0.1, ctx.seconds - 0.18), {
		life = { 0.16, 0.24 },
		size = { 1.4, 0.5 },
		squash = -0.4,
		parallel = true,
	})
	-- the ground trembles where the wall will come up
	Fx.beat(ctx, 0.24, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local p = (body * CFrame.new(Fx.polar(SgKit.rng:NextNumber(-65, 65), OUT))).Position
				return CFrame.new(SgKit.ground(p) + UP * 0.2)
			end,
			"debris",
			c.ROCK,
			110,
			0.18,
			{
				spread = 14,
				speed = { 5, 10 },
				life = { 0.2, 0.32 },
				size = { 0.7, 0.4 },
				rot = { 0, 360 },
				accel = V(0, -34, 0),
				emission = 0,
			}
		)
	end)
end

pieces.shieldWall_edge = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local g = SgKit.ground((body * CFrame.new(-0.8, 0, -1.3)).Position)
	Fx.pop(ctx, g + UP * 0.7, "rays", c.HOT, 6, 0.08)
	Fx.light(ctx, g + UP * 3 + body.LookVector * 3, c.GOLD, 26, 2, 0.4)
end

pieces.shieldWall_rampart = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local shields: { Shield } = {}
	for i = -2, 2 do
		if ctx.simple and math.abs(i) == 1 then
			continue
		end
		local p = SgKit.ground((body * CFrame.new(Fx.polar(-i * STEP, OUT))).Position)
		local out = body:VectorToWorldSpace(Fx.polar(-i * STEP, 1))
		local tall = 10 - math.abs(i) * 1.1
		shields[#shields + 1] = {
			foot = CFrame.lookAt(p, p + out),
			tall = tall,
			late = math.abs(i) * ORDER,
			frame = CFrame.lookAt(p, p + out),
			parts = forge(tall, WIDE, RIM),
		}
	end
	local function put(t: number)
		for i, s in shields do
			local u = math.clamp((t + 0.05 - s.late) / RISE, 0, 1)
			-- out of the ground past its height, back a little
			local up = u * (1 + 0.5 * (1 - u))
			local down = math.clamp((t - SINK - s.late) / (GONE - SINK - 0.08), 0, 1)
			up -= down * down * 1.1
			local tip = if t < SHOCK
				then 0
				elseif t < BACK then 9 * math.sin(math.clamp((t - SHOCK) / (BACK - SHOCK), 0, 1) * math.pi)
				else 1.4 * math.cos((t - BACK) * 60 + i) * math.max(0, 1 - (t - BACK) / 0.18)
			local f = s.foot * CFrame.Angles(math.rad(tip), 0, 0) * CFrame.new(0, s.tall * (up - 1), 0)
			s.frame = f
			-- solid for the blow, then the enemy shows through
			stand(s.parts, f, s.tall, WIDE, RIM, math.clamp((t - THIN) / 0.12, 0, 1) * 0.6)
		end
	end
	put(0)
	SgKit.over(GONE, function(_u: number, t: number): boolean?
		put(t)
		return nil
	end, function()
		for _, s in shields do
			for _, part in s.parts do
				Pool.release(part)
			end
		end
	end)
	-- the gold in them burns while they come up and take the blow
	for _, s in shields do
		SgKit.beam(s.foot.Position, s.foot.Position + UP, "trailSoft", c.GOLD, {
			core = true,
			width = 0.4,
			width1 = 0.4,
			seconds = 0.75,
			hold = 0.5,
			emission = 0.6,
			brightness = 1.3,
			follow = function(): (Vector3?, Vector3?)
				local side = s.frame.LookVector * -0.45
				return s.frame.Position + side, (s.frame * CFrame.new(0, s.tall * 0.9, 0)).Position + side
			end,
		})
	end
	-- earth stands up along the whole arc, the middle first
	local now = 0
	SgKit.over(0.16, function(u: number): boolean?
		now = u
		return nil
	end)
	local function arc(): CFrame?
		local side = if SgKit.rng:NextNumber() < 0.5 then -1 else 1
		local deg = side * math.min(68, now * 60 + SgKit.rng:NextNumber(0, 14))
		local p = SgKit.ground((body * CFrame.new(Fx.polar(deg, OUT))).Position) + UP * 0.3
		return CFrame.lookAt(p, p + UP + body.LookVector * 0.35)
	end
	Fx.stream(ctx, arc, "smoke", c.DUST, 420, 0.16, {
		normal = Enum.NormalId.Front,
		area = V(2, 1, 0.4),
		spread = 24,
		speed = { 8, 24 },
		drag = 3.5,
		life = { 0.5, 0.95 },
		sizeSeq = ns(0, 2.2, 0.35, 4, 1, 5.2),
		alphaSeq = ns(0, 0, 0.4, 0.2, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -40, 40 },
		accel = V(0, -9, 0),
		emission = 0,
	})
	Fx.stream(ctx, arc, "debris", c.ROCK, 190, 0.16, {
		normal = Enum.NormalId.Front,
		area = V(2, 0.4, 0.4),
		spread = 30,
		speed = { 16, 32 },
		life = { 0.6, 1.05 },
		size = { 1.4, 0.9 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = V(0, -52, 0),
		emission = 0,
	})
end

pieces.shieldWall_shock = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local g = SgKit.ground((body * CFrame.new(0, 0, -OUT)).Position)
	SgKit.after(SHOCK, function()
		-- the enemy's whole weight on the middle shield, and it holds
		local hit = g + UP * 5.4 + body.LookVector * 0.8
		Fx.pop(ctx, hit, "rays", c.HOT, 8, 0.1)
		Fx.light(ctx, hit + body.LookVector * 2, c.HOT, 24, 2.4, 0.3)
		SgKit.standDisc(hit, "ring", 6.5, c.GOLD, {
			normal = body.LookVector,
			seconds = 0.4,
			from = 0.15,
			grow = 0.6,
			hold = 0.35,
			to = c.GOLD_DEEP,
		})
		Fx.spray(ctx, CFrame.lookAt(hit, hit + body.LookVector), "spark", c.SPARK, 44, {
			colorSeq = Fx.cs(c.HOT, c.SPARK, c.EMBER, 0.3),
			normal = Enum.NormalId.Front,
			area = V(6, 3, 0.2),
			spread = 80,
			speed = { 18, 42 },
			drag = 3,
			life = { 0.3, 0.6 },
			sizeSeq = ns(0, 1.3, 0.3, 2.6, 1, 0.4),
			alphaSeq = ns(0, 0, 0.6, 0.2, 1, 1),
			squash = -0.5,
			parallel = true,
			accel = V(0, -24, 0),
		})
		-- dust shaken out of the boards and rolled past their feet
		Fx.spray(ctx, CFrame.lookAt(g + UP * 0.6, g + UP * 0.6 - body.LookVector), "smoke", c.DUST, 22, {
			normal = Enum.NormalId.Front,
			area = V(14, 0.6, 2),
			spread = 35,
			speed = { 6, 18 },
			drag = 4,
			life = { 0.5, 0.9 },
			sizeSeq = ns(0, 1.2, 0.4, 2.6, 1, 3.4),
			alphaSeq = ns(0, 0.2, 0.4, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
	end)
end

pieces.shieldWall_settle = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	SgKit.disc(
		SgKit.ground((body * CFrame.new(0, 0, -OUT)).Position),
		"cracks",
		8,
		c.ASH,
		{ seconds = 2, from = 0.5, grow = 0.06, fadeIn = 0.02, alpha = 0.2 }
	)
	SgKit.after(SINK, function()
		local mid = SgKit.ground((body * CFrame.new(0, 0, -OUT + 1)).Position) + UP * 0.4
		Fx.dust(ctx, CFrame.lookAt(mid, mid + body.LookVector), c.DUST, 20, 2.4, {
			area = V(14, 0.3, 2.5),
			spread = 50,
			speed = { 2, 7 },
			life = { 0.6, 1.1 },
		})
	end)
end

-- Every ally the wall guards: a shield of the same make comes up before the body, its light up the body.
pieces.shieldWall_ally = function(ctx: Fx.Ctx)
	local root = SgKit.root(ctx.target)
	if not root then
		return
	end
	local look = Fx.look(ctx)
	local TALL, BROAD, EDGE = 5, 2.2, 0.45
	local parts = forge(TALL, BROAD, EDGE)
	local function put(t: number): boolean?
		if not root.Parent then
			return false
		end
		local u = math.clamp(t / 0.09, 0, 1)
		local down = math.clamp((t - 0.65) / 0.2, 0, 1)
		local at = SgKit.ground(root.Position) + look * 2.2
		local up = u * (1 + 0.5 * (1 - u)) - down * down * 1.2
		stand(
			parts,
			CFrame.lookAt(at, at + look) + UP * TALL * (up - 1),
			TALL,
			BROAD,
			EDGE,
			math.clamp((t - 0.25) / 0.15, 0, 1) * 0.5
		)
		return nil
	end
	put(0)
	SgKit.over(0.85, function(_u: number, t: number): boolean?
		return put(t)
	end, function()
		for _, part in parts do
			Pool.release(part)
		end
	end)
	Fx.stream(
		ctx,
		function(): CFrame?
			return if root.Parent then root.CFrame - UP * 1.8 else nil
		end,
		"spark",
		c.GOLD,
		36,
		0.45,
		{
			area = V(2.8, 0.4, 2.8),
			spread = 6,
			speed = { 7, 12 },
			life = { 0.35, 0.55 },
			size = { 1.4, 0.5 },
			squash = -0.3,
		}
	)
end

return { pieces = pieces }
