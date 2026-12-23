--!strict
-- Chain Lightning's pieces (Data/SkillFx/chainLightning). The motion: a whip. The weapon is drawn low round the right hip
-- (0.09), its head trails the hand (0.18) and cracks past it at the target (0.26); the lash runs on to the left (0.34).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)
local SkillBolt = require(script.Parent.Parent.SkillBolt)

local c = Fx.colors
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local rng = SgKit.rng

local HEART = Color3.fromHex("#F4F0FF")
local EDGE = Color3.fromHex("#6A3FE8")
local LINK = 0.06 -- seconds between two links (the server's chain)
local AGAIN = 0.05 -- a link strikes anew this often, from where the weapon is now
local BURN = 0.15 -- the whole chain at once, after the last leap

pieces.chainLightning_draw = function(ctx: Fx.Ctx)
	local tip = Fx.point(ctx, "tip")
	-- the lash's free end follows the tip 0.08 s behind it, hanging
	local past: { { t: number, p: Vector3 } } = {}
	local tail: Vector3? = nil
	local live = ctx.seconds - 0.04
	SgKit.over(live, function(_u: number, t: number): boolean?
		local p = tip()
		if not p then
			return false
		end
		table.insert(past, { t = t, p = p })
		while #past > 1 and t - past[1].t > 0.08 do
			table.remove(past, 1)
		end
		tail = past[1].p
		return nil
	end)
	SgKit.after(0.04, function()
		SgKit.chain(function(): (Vector3?, Vector3?)
			local p, q = tip(), tail
			if not p or not q then
				return nil, nil
			end
			-- never shorter than a slack two studs
			local d = q - p
			return p, if d.Magnitude < 2.2 then p + V(0, -2.2, 0.05) else q
		end, EDGE, { seconds = live - 0.04, sag = 1.1, key = "", core = c.STORM_WHITE, coreWidth = 0.6 })
	end)
	Fx.gather(ctx, Fx.follow(ctx, "tip"), "spark", c.STORM_VIOLET, 3.2, 50, live, {
		life = { 0.14, 0.2 },
		size = { 1.7, 0.5 },
		parallel = true,
		squash = -0.3,
	})
	Fx.stream(
		ctx,
		function(): CFrame?
			local p, q = tip(), tail
			return if p and q then CFrame.new(p:Lerp(q, rng:NextNumber())) else nil
		end,
		"spark",
		c.STORM_VIOLET,
		90,
		live,
		{
			speed = { 3, 9 },
			life = { 0.15, 0.3 },
			size = { 1.2, 0.2 },
			parallel = true,
			accel = V(0, -26, 0),
		}
	)
end

-- This link's place in the chain (1 = off the weapon) and how many links there are.
local function place(ctx: Fx.Ctx): (number, number)
	local path = ctx.data.path
	local id = if ctx.target then ctx.target:GetAttribute("EntityId") else nil
	if type(path) == "table" and id ~= nil then
		for i = 2, #path do
			if path[i] == id then
				return i - 1, #path - 1
			end
		end
	end
	return 1, 1
end

-- The link's two ends: the weapon's tip (the first) or the previous body, and the struck one.
local function ends(ctx: Fx.Ctx, index: number): (Vector3?, Vector3?)
	local to = SgKit.centreOf(ctx.target)()
	local from = if index == 1 then SgKit.point(ctx.caster, "tip") else SgKit.centreOf(ctx.caster)()
	return from, to
end

pieces.chainLightning_crack = function(ctx: Fx.Ctx)
	local index, count = place(ctx)
	local _, to = ends(ctx, index)
	if not to then
		return
	end
	-- every next body flares larger
	Fx.pop(ctx, to, "rays", HEART, 2.4 + 1.8 * math.min(index, 4), 0.1)
	Fx.pop(ctx, to, "glow", c.STORM_DEEP, 3 + 2 * math.min(index, 4), 0.16, { emission = 0.6, zOffset = 0 })
	if index == count then
		Fx.light(ctx, to, c.STORM_DEEP, 17, 2.2, 0.3)
	end
end

pieces.chainLightning_lash = function(ctx: Fx.Ctx)
	local index, count = place(ctx)
	-- a thin whip off the weapon, heavier with every leap
	local power = 0.62 + 0.42 * math.min(index - 1, 3)
	local bow = if index % 2 == 1 then 1 else -1
	-- (at most 16 beams for three or four targets, 17 for six: a phone has 20)
	local haze = not ctx.simple and (count <= 4 or index > count - 3)
	local forks = not ctx.simple and index > 1 and index >= (if count <= 4 then count - 1 else count)
	-- dimmer while the lash runs on, then the whole chain burns at once
	local left = LINK * math.max(0, count - index)
	local function strike(width: number, seconds: number, forked: boolean)
		local a, b = ends(ctx, index)
		if not a or not b or (b - a).Magnitude < 0.5 then
			return
		end
		local far = (b - a).Magnitude
		local side = SkillBolt.sideOf(a, b)
		-- one bent stroke, to the other side with every link
		local out = side * bow * math.min(3.4, far * 0.2)
		local mid = a:Lerp(b, 0.5 + rng:NextNumber(-0.06, 0.06)) + out
		local throw = math.clamp(far * 0.04, 0.35, 0.7) * bow
		local w = width * power
		SkillBolt.shard(a, mid, side, throw, w * 0.42, w * 0.55, seconds, HEART, 0.9, 0)
		SkillBolt.shard(mid, b, side, throw, w * 0.55, w * 0.62, seconds, HEART, 0.9, 0)
		if haze then
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", EDGE, {
				width = w * 1.5,
				width1 = w * 2.1,
				seconds = seconds,
				hold = 0.6,
				alpha = 0.2,
				emission = 0.4,
				brightness = 1.25,
				path = {
					fn = function(u: number): Vector3
						return a:Lerp(b, u) + out * 4 * u * (1 - u)
					end,
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			})
		end
		if not forked or not forks then
			return
		end
		local dir = (b - a).Unit
		for i = 1, 2 do
			local p = if i == 1 then mid else b
			local away = (dir * 0.7 + side * bow * (if i == 1 then 1 else -1)).Unit
			SkillBolt.shard(
				p,
				p + away * rng:NextNumber(2.2, 2.8) * power,
				side,
				0.45,
				0.45 * w,
				0,
				seconds,
				c.STORM_VIOLET,
				0.8,
				0
			)
		end
	end
	for t = 0, left - 0.02, AGAIN do
		SgKit.after(t, function()
			strike(1, math.min(AGAIN, left - t) - 0.016, false)
		end)
	end
	-- (a dark frame between the two: the first one's beams are back in the pool before the second)
	for k = 0, 1 do
		SgKit.after(left + k * BURN / 2, function()
			strike(1.2 + 0.25 * k, BURN / 2 - 0.034 * (1 - k), k == 1)
		end)
	end
end

pieces.chainLightning_coil = function(ctx: Fx.Ctx)
	local index, count = place(ctx)
	local centre = SgKit.centreOf(ctx.target)
	local at = centre()
	if not at then
		return
	end
	local last = index == count
	local left = LINK * math.max(0, count - index)
	if last then
		-- the lash ends here: it bursts out of the last body and burns twigs into the ground
		SgKit.standDisc(centre, "cracks", math.min(6.5, 3.2 + 0.9 * index), c.STORM_WHITE, {
			angle = index * 67,
			seconds = 0.28,
			from = 0.4,
			grow = 0.12,
			hold = 0.6,
			alpha = 0,
			to = EDGE,
		})
		SgKit.disc(SgKit.ground(at), "cracks", 2.6 + 0.6 * math.min(index, 4), c.STORM_VIOLET, {
			seconds = 1,
			from = 0.4,
			grow = 0.08,
			fadeIn = 0.02,
			alpha = 0.05,
			hold = 0.55,
			to = EDGE,
		})
	else
		-- a loop of the whip thrown round the body, drawn tight before it leaps on
		local way = if index % 2 == 1 then 0.35 else -0.35
		SgKit.standDisc(
			function(): Vector3?
				local p = centre()
				return if p then p - UP * 0.7 else nil
			end,
			"ring",
			1.7 + 0.35 * math.min(index, 4),
			c.STORM_WHITE,
			{
				normal = (UP + Fx.look(ctx):Cross(UP) * way).Unit,
				seconds = left + 0.3,
				from = 1.5,
				grow = 0.1,
				roll = 12,
				hold = 0.6,
				alpha = 0,
				to = EDGE,
			}
		)
	end
	SgKit.after(left, function()
		local p = centre() or at
		Fx.sparks(ctx, p, c.STORM_VIOLET, 8 + 6 * math.min(index, 4), 24 + 6 * math.min(index, 3), {
			dir = UP,
			spread = 100,
			size = { 1.7, 0.3 },
			life = { 0.35, 0.7 },
		})
		Fx.smoke(ctx, SgKit.ground(p) + UP * 0.6, Color3.fromHex("#4A4260"), 5, 1.9, { life = { 0.6, 1 } })
	end)
	-- it still crackles on them for a moment
	SgKit.after(left + 0.3 + 0.07 * index, function()
		local p = centre()
		if p then
			Fx.pop(ctx, p, "cracks", c.STORM_WHITE, 2.4 + 0.5 * math.min(index, 4), 0.13)
			Fx.sparks(ctx, p, c.STORM_VIOLET, 5, 18, { size = { 1.2, 0.2 }, life = { 0.2, 0.4 } })
		end
	end)
end

return { pieces = pieces }
