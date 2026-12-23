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

pieces.chainLightning_draw = function(ctx: Fx.Ctx)
	local tip = Fx.point(ctx, "tip")
	-- the lash's free end follows the tip 0.08 s behind it, hanging
	local past: { { t: number, p: Vector3 } } = {}
	local tail: Vector3? = nil
	local live = ctx.seconds - 0.05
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
	SgKit.after(0.05, function()
		SgKit.chain(function(): (Vector3?, Vector3?)
			local p, q = tip(), tail
			if not p or not q then
				return nil, nil
			end
			-- never shorter than a slack stud and a half
			local d = q - p
			return p, if d.Magnitude < 1.5 then p + V(0, -1.5, 0.05) else q
		end, c.STORM_DEEP, { seconds = live - 0.05, sag = 0.9, key = "", core = c.STORM_VIOLET, coreWidth = 0.35 })
	end)
	Fx.stream(
		ctx,
		function(): CFrame?
			local p, q = tip(), tail
			return if p and q then CFrame.new(p:Lerp(q, rng:NextNumber())) else nil
		end,
		"spark",
		c.STORM_VIOLET,
		60,
		live,
		{
			speed = { 2, 5 },
			life = { 0.1, 0.2 },
			size = { 0.5, 0 },
			parallel = true,
			accel = V(0, -22, 0),
		}
	)
end

-- This link's place in the chain (1 = off the weapon) and whether it is the last.
local function place(ctx: Fx.Ctx): (number, boolean)
	local path = ctx.data.path
	local id = if ctx.target then ctx.target:GetAttribute("EntityId") else nil
	if type(path) == "table" and id ~= nil then
		for i = 2, #path do
			if path[i] == id then
				return i - 1, i == #path
			end
		end
	end
	return 1, true
end

-- The link's two ends: the weapon's tip (the first) or the previous body, and the struck one.
local function ends(ctx: Fx.Ctx, index: number): (Vector3?, Vector3?)
	local to = SgKit.centreOf(ctx.target)()
	local from = if index == 1 then SgKit.point(ctx.caster, "tip") else SgKit.centreOf(ctx.caster)()
	return from, to
end

pieces.chainLightning_crack = function(ctx: Fx.Ctx)
	local index = place(ctx)
	local from, to = ends(ctx, index)
	if not to then
		return
	end
	if index == 1 then
		Fx.pop(ctx, from or to, "hitStar", c.STORM_WHITE, 3.4, 0.07)
		Fx.light(ctx, to, c.STORM_DEEP, 14, 2, 0.25)
	else
		Fx.pop(ctx, to, "hitStar", c.STORM_VIOLET, 2.6, 0.06)
	end
end

pieces.chainLightning_lash = function(ctx: Fx.Ctx)
	local index = place(ctx)
	local a, b = ends(ctx, index)
	if not a or not b or (b - a).Magnitude < 0.5 then
		return
	end
	local span = b - a
	local length = span.Magnitude
	local side = span:Cross(UP)
	side = if side.Magnitude > 1e-3 then side.Unit else Vector3.xAxis
	-- the whip comes round from the right, the next links bend left and right in turn
	local bend = (side * (if index % 2 == 1 then 1 else -1) + UP * 0.35) * math.clamp(length * 0.24, 1.2, 4)
	local function arc(u: number): Vector3
		-- (the belly nearer the far end: a lash thrown, not a bridge)
		return a + span * u + bend * math.sin(math.pi * u ^ 1.25)
	end
	local life = if index == 1 then 0.2 else 0.14
	SgKit.beam(a, b, "trailSoft", c.STORM_DEEP, {
		core = true,
		width = 1.2,
		width1 = 0.5,
		seconds = life,
		hold = 0.35,
		alpha = 0.45,
		emission = 0.5,
		brightness = 1.1,
		path = { fn = arc, u0 = 0, u1 = 1, grow = 0 },
	})
	if ctx.simple then
		return
	end
	local from = a
	local n = if index == 1 then 3 else 2
	for i = 1, n do
		local to = b
		if i < n then
			to = arc(i / n) + (side * rng:NextNumber(-1, 1) + UP * rng:NextNumber(-1, 1)) * math.min(0.8, length * 0.07)
		end
		SgKit.beam(from, to, "trailSoft", c.STORM_VIOLET, {
			core = true,
			width = 0.5 - 0.07 * i,
			seconds = life * 0.8,
			hold = 0.4,
			brightness = 1.2,
			emission = 0.9,
			curve0 = rng:NextNumber(-0.6, 0.6),
			curve1 = rng:NextNumber(-0.6, 0.6),
		})
		from = to
	end
end

pieces.chainLightning_coil = function(ctx: Fx.Ctx)
	local index, last = place(ctx)
	local centre = SgKit.centreOf(ctx.target)
	local at = centre()
	if not at then
		return
	end
	-- the loop tilts with the side the lash came from and is drawn tight
	local side = if index % 2 == 1 then 1 else -1
	SgKit.standDisc(centre, "ring", 1.5, c.STORM_VIOLET, {
		normal = (UP + Fx.look(ctx):Cross(UP) * 0.45 * side).Unit,
		from = 1.9,
		grow = 0.4,
		seconds = 0.24,
		alpha = 0.05,
	})
	SgKit.after(if last then 0.14 else 0.05, function()
		Fx.sparks(ctx, centre() or at, c.STORM_VIOLET, if last then 16 else 7, if last then 26 else 16, {
			size = { 0.5, 0 },
			life = { 0.2, 0.45 },
		})
	end)
end

return { pieces = pieces }
