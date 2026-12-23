--!strict
-- Intercept's pieces (Data/SkillFx/intercept). The motion: a tiger leap, in the air when the server moves him at the hit
-- (0.15), down on the left knee at 0.24, the shield pushed up over the ally at 0.44.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local FLY = 0.09 -- seconds from the hit to the knee on the ground
local SHUT = 0.29 -- the roof is shut
local SWING = 0.13 -- seconds its halves fall
local THIN = 0.5 -- solid until here, then the ally shows through
local OFF, GONE = 1.15, 1.45
local RIDGE = 9.2 -- studs over the ground
local LONG, SLOPE = 7.4, 5.4 -- of a half of the roof
local PITCH = 38 -- degrees

pieces.intercept_coil = function(ctx: Fx.Ctx)
	Fx.stream(ctx, Fx.follow(ctx, "l"), "spark", c.GOLD, 70, ctx.seconds, {
		speed = { 1, 5 },
		life = { 0.12, 0.22 },
		size = { 1.7, 0.4 },
	})
	Fx.dust(ctx, Fx.feetOf(ctx) + UP * 0.4, c.DUST, 12, 2, {
		dir = UP - Fx.look(ctx) * 1.4,
		spread = 35,
		speed = { 8, 18 },
	})
end

local function way(ctx: Fx.Ctx): (Vector3?, Vector3?)
	local at, raw = ctx.at, ctx.data.from
	if not at or typeof(raw) ~= "Vector3" or (at - raw).Magnitude < 1.5 then
		return nil, nil
	end
	return raw, at
end

pieces.intercept_leap = function(ctx: Fx.Ctx)
	local a, b = way(ctx)
	if not a or not b then
		return -- (nobody to leap to: only the roof)
	end
	local path = SgKit.arc(a, b, 4.5)
	SgKit.ribbon(path, FLY, c.GOLD_DEEP, {
		width = 1.9,
		head = 0.3,
		life = 0.45,
		to = c.GOLD_DEEP,
		beams = 3,
		band = 0.15,
		pre = 0.05,
		emission = 0.45,
		simple = ctx.simple,
	})
	if not ctx.simple then
		SgKit.ribbon(path, FLY, c.GOLD_PALE, {
			width = 1.1,
			head = 0.3,
			life = 0.3,
			to = c.GOLD,
			beams = 2,
			coreOnly = true,
			pre = 0.05,
		})
	end
	-- blown off the place he left
	local g = SgKit.ground(a) + UP * 0.4
	Fx.dust(ctx, g, c.DUST, 18, 2.6, { dir = UP * 0.7 - (b - a).Unit, spread = 50, speed = { 8, 22 } })
end

pieces.intercept_land = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(FLY, function()
		Fx.pop(ctx, g + UP * 0.9, "rays", c.HOT, 5.5, 0.08)
		SgKit.disc(g, "cracks", 4.6, c.ASH, { seconds = 1.5, from = 0.5, grow = 0.06, fadeIn = 0.02, alpha = 0.15 })
		Fx.ring(ctx, g + UP * 0.5, "smoke", c.DUST, 24, 26, {
			drag = 4,
			spread = 6,
			life = { 0.45, 0.8 },
			sizeSeq = ns(0, 1.5, 0.4, 3, 1, 4),
			alphaSeq = ns(0, 0.1, 0.4, 0.4, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.spray(ctx, CFrame.new(g + UP * 0.3), "debris", c.ROCK, 12, {
			area = V(3, 0.2, 3),
			spread = 40,
			speed = { 12, 24 },
			life = { 0.5, 0.85 },
			size = { 1.1, 0.6 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			accel = V(0, -50, 0),
			emission = 0,
		})
	end)
end

-- Half of the roof: a steel board let into a gold one, two gold bands and a boss, as on his shield.
local function forge(): { { part: BasePart, at: CFrame } }
	local metal = Enum.Material.Metal
	local steel = c.STEEL_DARK:Lerp(c.STEEL_DEEP, 0.4)
	return {
		{ part = Pool.part("Block", steel, V(SLOPE - 0.6, 0.55, LONG - 0.6), metal, 1), at = CFrame.identity },
		{ part = Pool.part("Block", c.GOLD_DEEP, V(SLOPE, 0.35, LONG), metal, 1), at = CFrame.identity },
		{
			part = Pool.part("Block", c.GOLD_DEEP, V(SLOPE - 0.4, 0.7, 0.4), metal, 1),
			at = CFrame.new(0, 0, LONG * 0.27),
		},
		{
			part = Pool.part("Block", c.GOLD_DEEP, V(SLOPE - 0.4, 0.7, 0.4), metal, 1),
			at = CFrame.new(0, 0, -LONG * 0.27),
		},
		{ part = Pool.part("Ball", c.GOLD, Vector3.one * 1.7, metal, 1), at = CFrame.identity },
	}
end

-- Over the guarded ally (the event's target, every ally of `al`; himself when there is nobody): two halves of a roof fall
-- shut like gates.
pieces.intercept_roof = function(ctx: Fx.Ctx)
	local ally = ctx.target or ctx.caster
	local root = SgKit.root(ally)
	if not ally or not root then
		return
	end
	local a, b = way(ctx)
	local ahead = if a and b then (b - a) * V(1, 0, 1) else Fx.look(ctx)
	ahead = if ahead.Magnitude > 0.1 then ahead.Unit else V(0, 0, -1)
	local halves = { { side = 1, parts = forge() }, { side = -1, parts = forge() } }
	local function ridge(): CFrame?
		if not root.Parent then
			return nil
		end
		local p = SgKit.ground(root.Position) + UP * RIDGE
		return CFrame.lookAt(p, p + ahead)
	end
	local function put(t: number): boolean?
		local f = ridge()
		if not f then
			return false
		end
		local u = math.clamp((t - SHUT + SWING) / SWING, 0, 1)
		local jolt = if t > SHUT then 5 * math.exp(-(t - SHUT) * 16) * math.sin((t - SHUT) * 60) else 0
		local angle = 82 - (82 + PITCH) * u * u + jolt
		local clear = if t < SHUT - SWING - 0.06
			then 1
			elseif t < OFF then 0.45 * math.clamp((t - THIN) / 0.2, 0, 1)
			else 0.45 + 0.55 * math.clamp((t - OFF) / (GONE - OFF), 0, 1)
		for _, half in halves do
			local h = f * CFrame.Angles(0, 0, math.rad(angle) * half.side) * CFrame.new(half.side * SLOPE / 2, 0, 0)
			for i, one in half.parts do
				one.part.CFrame = h * one.at
				-- (the gold board under the steel would show through it)
				one.part.Transparency = if i == 2 and clear > 0 then math.min(1, 0.65 + clear) else clear
			end
		end
		return nil
	end
	put(0)
	SgKit.over(GONE, function(_u: number, t: number): boolean?
		return put(t)
	end, function()
		for _, half in halves do
			for _, one in half.parts do
				Pool.release(one.part)
			end
		end
	end)
	SgKit.after(SHUT, function()
		local f = ridge()
		if not f then
			return
		end
		-- it shuts: the ridge burns, sparks and light slide off both slopes
		Fx.light(ctx, f.Position, c.GOLD, 22, 2.2, 0.5)
		SgKit.beam(f.Position, f.Position + UP, "trailSoft", c.GOLD, {
			core = true,
			width = 0.5,
			seconds = 0.8,
			hold = 0.25,
			ends = 0.12,
			brightness = 1.3,
			emission = 0.8,
			follow = function(): (Vector3?, Vector3?)
				local r = ridge()
				if not r then
					return nil, nil
				end
				return (r * CFrame.new(0, 0.4, LONG / 2 + 0.6)).Position,
					(r * CFrame.new(0, 0.4, -LONG / 2 - 0.6)).Position
			end,
		})
		for _, side in { 1, -1 } do
			local out = (f.RightVector * side - UP * 0.35).Unit
			Fx.spray(ctx, CFrame.lookAt(f.Position + UP * 0.5, f.Position + UP * 0.5 + out), "spark", c.SPARK, 18, {
				colorSeq = Fx.cs(c.HOT, c.GOLD, c.GOLD_DEEP, 0.35),
				normal = Enum.NormalId.Front,
				area = V(LONG, 0.3, 0.3),
				spread = 16,
				speed = { 14, 34 },
				drag = 2.5,
				life = { 0.3, 0.6 },
				sizeSeq = ns(0, 1.3, 0.3, 2.6, 1, 0.4),
				alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
				squash = -0.5,
				parallel = true,
				accel = V(0, -30, 0),
			})
		end
	end)
end

pieces.intercept_bond = function(ctx: Fx.Ctx)
	local caster, ally = ctx.caster, ctx.target
	local root = SgKit.root(ally or caster)
	if not root then
		return
	end
	-- light falls from the eaves round the guarded one
	SgKit.after(SHUT + 0.05, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				return if root.Parent then CFrame.new(SgKit.ground(root.Position) + UP * 5.4) else nil
			end,
			"glow",
			c.GOLD,
			44,
			0.7,
			{
				area = V(7, 0.4, 6.5),
				dir = -UP,
				spread = 5,
				speed = { 2, 5 },
				life = { 0.6, 1 },
				size = { 1, 0.2 },
				alpha = { 0.05, 0.9 },
				emission = 0.7,
			}
		)
	end)
	if not caster or not ally or caster == ally then
		return
	end
	SgKit.after(FLY, function()
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.GOLD, {
			core = true,
			width = 0.3,
			seconds = 1.1,
			hold = 0.5,
			ends = 0.15,
			emission = 0.7,
			follow = function(): (Vector3?, Vector3?)
				return SgKit.point(caster, "chest"), SgKit.point(ally, "chest")
			end,
		})
	end)
end

return { pieces = pieces }
