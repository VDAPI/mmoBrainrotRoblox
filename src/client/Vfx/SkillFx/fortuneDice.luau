--!strict
-- Roll of the Dice's pieces (Data/SkillFx/fortuneDice). The motion: 0.12 and 0.17 the left fist rattles the dice behind the
-- hip, 0.25 (release) the long arm rolls them low along the ground, he watches them until 0.50.

local Pool = require(script.Parent.Parent.Pool)

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local SIZE = 2.1
local ROLL = 0.32 -- seconds they roll
local PAUSE = 0.08 -- nobody breathes
-- where they stop, to his left (the hand throws them there) and clear of him for the camera behind: x right, z ahead
local RESTS = { V(-6.6, 0, 4.4), V(-3.4, 0, 7) }

local BRASS = c.BRASS
local LOTS = { c.HEAT, c.ICE, c.HEAL } -- blade, wind, spring
local INK = c.SMOKE

-- The caster's level frame, by the way he stands (an ally's piece would look from him to the ally: Fx.body).
local function stance(ctx: Fx.Ctx): CFrame
	local at = Fx.body(ctx).Position
	return CFrame.lookAt(at, at + SgKit.facing(ctx.caster))
end

-- Where die `i` comes to rest.
local function rest(ctx: Fx.Ctx, i: number): Vector3
	local body = stance(ctx)
	return SgKit.ground((body * CFrame.new(RESTS[i].X, 0, -RESTS[i].Z)).Position) + UP * SIZE / 2
end

-- One brass die with its pips (rods through it: a face and the one behind it alike), placed by the returned function.
local function die(seconds: number): (CFrame, number) -> ()
	local parts: { { part: BasePart, at: CFrame } } = {}
	local function add(shape: string, color: Color3, size: Vector3, at: CFrame)
		local p = Pool.part(shape :: any, color, size, Enum.Material.SmoothPlastic, 0)
		Pool.later(p, seconds)
		table.insert(parts, { part = p, at = at })
	end
	add("Block", BRASS, Vector3.one * SIZE, CFrame.new())
	local long, d, q = SIZE * 1.03, SIZE * 0.25, SIZE * 0.25
	local rod = V(long, d, d)
	local turnY, turnZ = CFrame.Angles(0, 0, math.pi / 2), CFrame.Angles(0, math.pi / 2, 0)
	add("Cylinder", INK, V(long, d * 1.4, d * 1.4), CFrame.new()) -- one
	for _, s in { -1, 1 } do
		add("Cylinder", INK, rod, CFrame.new(s * q, 0, s * q) * turnY) -- two and the outer ones of three
		add("Cylinder", INK, rod, CFrame.new(s * q, -s * q, 0) * turnZ)
	end
	add("Cylinder", INK, rod, turnY)
	return function(frame: CFrame, fade: number)
		for _, p in parts do
			p.part.CFrame = frame * p.at
			p.part.Transparency = fade
		end
	end
end

pieces.fortuneDice_rattle = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	Fx.stream(ctx, hand, "glow", BRASS, 60, math.max(0.05, ctx.seconds - 0.02), {
		speed = { 0, 0.3 },
		life = { 0.09, 0.14 },
		size = { 2.2, 1.2 },
		alpha = { 0.25, 0.9 },
		locked = true,
		emission = 0.6,
	})
	for i, before in { 0.13, 0.08 } do
		Fx.beat(ctx, before, function()
			local h = hand()
			if h then
				Fx.pop(ctx, h.Position, "hitStar", if i == 1 then BRASS else c.HOT, 2.4 + i * 0.6, 0.06)
				Fx.sparks(ctx, h.Position, c.HOT, 6, 12, { life = { 0.12, 0.25 }, size = { 1.2, 0.2 } })
			end
		end)
	end
end

pieces.fortuneDice_roll = function(ctx: Fx.Ctx)
	local hand = SgKit.point(ctx.caster, "l") or Fx.body(ctx).Position
	local g = Fx.feetOf(ctx)
	local start = V(hand.X, math.max(g.Y + SIZE / 2, hand.Y), hand.Z)
	local yaw = stance(ctx).Rotation
	local stay = ROLL + PAUSE + 1.15
	for i = 1, 2 do
		if ctx.simple and i == 2 then
			continue
		end
		local goal = rest(ctx, i)
		local place = die(stay + 0.05)
		local at = start
		local settled = yaw * CFrame.Angles(0, if i == 1 then 0.5 else -0.35, 0)
		local hits, bounce = { 0.36, 0.68, 0.98 }, 1
		SgKit.over(stay, function(_u: number, t: number): boolean?
			local u = math.clamp(t / ROLL, 0, 1)
			local run = 1 - (1 - u) * (1 - u)
			-- three hops, lower and lower
			local h = if u < 0.36
				then 1.5 * math.sin(u / 0.36 * math.pi)
				elseif u < 0.68 then 1.1 * math.sin((u - 0.36) / 0.32 * math.pi)
				elseif u < 0.98 then 0.5 * math.sin((u - 0.68) / 0.3 * math.pi)
				else 0
			at = start:Lerp(goal, run) + UP * h
			local spin = (1 - u) ^ 1.4 * 9
			-- they jump a little with the burst, then fade
			local burst = math.clamp((t - ROLL - PAUSE) / 0.24, 0, 1)
			place(
				CFrame.new(at + UP * 0.9 * math.sin(burst * math.pi))
					* settled
					* CFrame.Angles(-spin, spin * 0.3, spin * 0.2 * (if i == 1 then 1 else -1)),
				math.clamp((t - stay + 0.25) / 0.25, 0, 1)
			)
			if bounce <= 3 and u >= hits[bounce] then
				local strong = 4 - bounce
				bounce += 1
				local foot = at - UP * (SIZE / 2 - 0.2)
				Fx.ring(ctx, foot, "smoke", c.DUST, 6 + strong, 5 + strong * 2, {
					drag = 4,
					life = { 0.25, 0.4 },
					sizeSeq = ns(0, 0.6, 1, 1.6),
					alphaSeq = ns(0, 0.4, 0.5, 0.6, 1, 1),
					rot = { 0, 360 },
					emission = 0,
				})
				if i == 1 then
					Fx.sparks(
						ctx,
						foot,
						c.HOT,
						5 + strong,
						16,
						{ dir = UP, spread = 60, life = { 0.15, 0.3 }, size = { 1.6, 0.2 } }
					)
				end
			end
			return nil
		end)
		-- the light of the lot flickers through its colours on the rolling die
		Fx.stream(
			ctx,
			function(): CFrame?
				return CFrame.new(at)
			end,
			"glow",
			BRASS,
			70,
			ROLL,
			{
				colorSeq = Fx.cs(LOTS[1], LOTS[2], LOTS[3], 0.5),
				speed = { 0, 1 },
				life = { 0.18, 0.28 },
				size = { 2.6, 0.8 },
				alpha = { 0.4, 1 },
				emission = 0.5,
			}
		)
	end
end

pieces.fortuneDice_result = function(ctx: Fx.Ctx)
	local a, b = rest(ctx, 1), rest(ctx, 2)
	local right = stance(ctx).RightVector
	SgKit.after(ROLL + PAUSE, function()
		local mid = a:Lerp(b, 0.5)
		local g = mid - UP * SIZE / 2
		Fx.pop(ctx, mid + UP * 1.2, "rays", c.HOT, 11, 0.1, { emission = 0.7 })
		Fx.light(ctx, mid + UP * 2, BRASS, 22, 1.9, 0.6)
		SgKit.disc(g, "ring", 6, BRASS, {
			seconds = 0.5,
			from = 0.2,
			grow = 0.7,
			fadeIn = 0.02,
			alpha = 0.05,
			lift = 0.2,
		})
		SgKit.disc(g, "glow", 7.5, BRASS, { seconds = 1.2, from = 0.5, grow = 0.15, fadeIn = 0.02, alpha = 0.25 })
		-- a fountain in each lot's colour, side by side
		for i, lot in LOTS do
			Fx.spray(ctx, mid + right * (i - 2) * 1.3 + UP * 0.4, "spark", lot, 18, {
				dir = UP + right * (i - 2) * 0.45,
				spread = 9,
				speed = { 22, 40 },
				accel = V(0, -44, 0),
				life = { 0.5, 0.85 },
				size = { 5.2, 1.6 },
				parallel = true,
				emission = 0.6,
			})
		end
	end)
end

-- The three lots leap from the dice to `who`, one over another (low enough for a single beam each).
local function leap(ctx: Fx.Ctx, who: Model?)
	local chest = SgKit.follow(who, "chest")
	local from = rest(ctx, 1):Lerp(rest(ctx, 2), 0.5) + UP * 0.6
	SgKit.after(ROLL + PAUSE + 0.05, function()
		for i, lot in LOTS do
			SgKit.after((i - 1) * 0.06, function()
				local ran = 0
				SgKit.over(0.6, function(_u: number, t: number): boolean?
					ran = t
					return nil
				end)
				-- a comet of light: v = 0 its head, 1 its end, both soft
				SgKit.beam(from, from + UP, "trailSoft", lot, {
					width = 2.2,
					width1 = 0.6,
					seconds = 0.46,
					emission = 0.55,
					brightness = 1.3,
					alphaSeq = ns(0, 1, 0.12, 0, 0.6, 0.1, 1, 1),
					path = {
						fn = function(v: number): Vector3?
							local to = chest()
							local u = math.clamp((ran + 0.03) / 0.26 - 0.7 * v, 0, 1)
							return if to
								then SgKit.arc(from, to.Position, (to.Position - from).Magnitude * (0.18 + i * 0.07))(u)
								else nil
						end,
						u0 = 0,
						u1 = 1,
						grow = 0,
					},
				})
			end)
		end
		SgKit.after(0.32, function()
			local at = chest()
			if at then
				Fx.spray(ctx, at.Position, "glow", BRASS, 1, {
					speed = { 0, 0 },
					life = { 0.5, 0.5 },
					sizeSeq = ns(0, 4, 0.3, 6.5, 1, 7),
					alphaSeq = ns(0, 0.35, 0.4, 0.55, 1, 1),
					exact = true,
					emission = 0.5,
				})
				Fx.spray(ctx, at.Position - UP, "spark", c.HOT, 12, {
					colorSeq = Fx.cs(c.HOT, BRASS, BRASS, 0.5),
					area = V(3, 2, 3),
					dir = UP,
					spread = 12,
					speed = { 6, 13 },
					drag = 1,
					life = { 0.45, 0.85 },
					size = { 1.8, 0.3 },
					parallel = true,
				})
			end
		end)
	end)
end

pieces.fortuneDice_luck = function(ctx: Fx.Ctx)
	leap(ctx, ctx.caster)
end

pieces.fortuneDice_leap = function(ctx: Fx.Ctx)
	if ctx.target and ctx.target ~= ctx.caster then
		leap(ctx, ctx.target)
	end
end

return { pieces = pieces }
