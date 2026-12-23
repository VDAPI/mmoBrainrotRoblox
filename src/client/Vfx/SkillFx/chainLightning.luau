--!strict
-- Chain Lightning's pieces (Data/SkillFx/chainLightning). The motion: a whip. The weapon is drawn low round the right hip
-- (0.09), its head trails the hand (0.18) and cracks past it at the target (0.26); the lash runs on to the left (0.34).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local rng = SgKit.rng

-- A lightning line a -> b with hard kinks, two to a beam: a beam of three straight segments bent like an S is a zigzag
-- (`throw`: studs each kink stands off the line). `kinks` are the joints between the beams, so two layers can share them.
local function joints(a: Vector3, b: Vector3, beams: number, throw: number): { Vector3 }
	local list = { a }
	for i = 1, beams - 1 do
		local p = a:Lerp(b, (i + rng:NextNumber(-0.15, 0.15)) / beams)
		table.insert(list, p + UP * throw * rng:NextNumber(0.4, 1) * (if i % 2 == 0 then -1 else 1))
	end
	table.insert(list, b)
	return list
end

local function lightning(
	points: { Vector3 },
	throw: number,
	width: number,
	seconds: number,
	color: Color3,
	o: { point: boolean?, emission: number?, hold: number?, under: number? }?
)
	local n = #points - 1
	local down = UP * -((o and o.under) or 0) -- (two layers in one plane would fight)
	for i = 1, n do
		local bend = throw / 0.222 * (if i % 2 == 0 then -0.8 else 1)
		SgKit.beam(points[i] + down, points[i + 1] + down, "trailSoft", color, {
			core = true,
			segments = 3,
			curve0 = bend,
			curve1 = bend,
			width = width,
			width1 = if o and o.point and i == n then 0.06 else width,
			seconds = seconds,
			hold = (o and o.hold) or 0.6,
			brightness = 1.2,
			emission = (o and o.emission) or 0.6,
		})
	end
end

local HEART = Color3.fromHex("#F4F0FF")
local EDGE = Color3.fromHex("#6A3FE8")
local LINK = 0.06 -- seconds between two links (the server's chain)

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
	Fx.pop(ctx, to, "rays", HEART, 5 + 1.6 * math.min(index, 4), 0.1)
	if index == 1 or index == count then
		Fx.light(ctx, to, c.STORM_DEEP, 17, 2.2, 0.3)
	end
end

pieces.chainLightning_lash = function(ctx: Fx.Ctx)
	local index, count = place(ctx)
	local a, b = ends(ctx, index)
	if not a or not b or (b - a).Magnitude < 0.5 then
		return
	end
	local length = (b - a).Magnitude
	local n = if index == 1 and not ctx.simple then 3 else 1
	local throw = math.clamp(length * 0.09, 0.6, 1.2)
	-- dim while the lash runs on, then the whole chain burns at once
	local left = LINK * math.max(0, count - index)
	local points = joints(a, b, n, throw)
	if left > 0.02 then
		if not ctx.simple then
			lightning(points, throw, 0.95, left, EDGE, { emission = 0.2, hold = 1, under = 0.25 })
		end
		lightning(points, throw, 0.45, left, c.STORM_WHITE, { emission = 0.8, hold = 1 })
	end
	SgKit.after(left, function()
		local final = joints(a, b, n, throw)
		if not ctx.simple then
			lightning(final, -throw, 1.35, 0.17, EDGE, { emission = 0.25, under = 0.25 })
		end
		lightning(final, -throw, 0.6, 0.17, HEART, { emission = 0.9 })
	end)
end

pieces.chainLightning_coil = function(ctx: Fx.Ctx)
	local index, count = place(ctx)
	local centre = SgKit.centreOf(ctx.target)
	local at = centre()
	if not at then
		return
	end
	-- forks burst out of the body, wider with every leap
	local left = LINK * math.max(0, count - index)
	SgKit.standDisc(centre, "cracks", math.min(5.2, 3 + 0.7 * index), c.STORM_WHITE, {
		angle = index * 67,
		seconds = left + 0.2,
		from = 0.4,
		grow = 0.2,
		hold = 0.6,
		alpha = 0,
		to = EDGE,
	})
	SgKit.after(left, function()
		local p = centre() or at
		Fx.sparks(ctx, p, c.STORM_VIOLET, 14 + 3 * math.min(index, 3), 34, {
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
			SgKit.standDisc(
				p,
				"cracks",
				2.8,
				c.STORM_WHITE,
				{ angle = index * 50, seconds = 0.13, hold = 0.6, alpha = 0 }
			)
			Fx.sparks(ctx, p, c.STORM_VIOLET, 5, 18, { size = { 1.2, 0.2 }, life = { 0.2, 0.4 } })
		end
	end)
end

return { pieces = pieces }
