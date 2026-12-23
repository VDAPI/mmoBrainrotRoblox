--!strict
-- Consecrate's pieces (Data/SkillFx/consecrate). The motion: the right knee is high at 0.17, the foot stamps at the hit
-- (0.25) with the mace beside it, and stamps again with the second wave (0.75).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local COOL = 0.8 -- seconds the cracks glow on after the last wave
-- The branches of the `cracks` image (shares of its half size, x right, y down): start, bend, end.
local BRANCHES = {
	{ 0.05, -0.18, 0.08, -0.45, 0.08, -0.78 },
	{ 0.1, -0.15, 0.24, -0.42, 0.38, -0.66 },
	{ 0.2, -0.03, 0.45, -0.08, 0.81, 0.16 },
	{ 0.13, 0.12, 0.42, 0.3, 0.48, 0.66 },
	{ 0.02, 0.18, 0.05, 0.48, 0.17, 0.74 },
	{ -0.08, 0.13, -0.3, 0.33, -0.59, 0.59 },
	{ -0.18, -0.1, -0.4, -0.31, -0.74, -0.32 },
	{ -0.12, -0.14, -0.27, -0.42, -0.46, -0.66 },
}
local TIP = 0.8 -- the share its branches reach

-- Where the foot comes down.
local function foot(ctx: Fx.Ctx): Vector3
	return SgKit.ground((Fx.body(ctx) * CFrame.new(0.6, 0, -1)).Position)
end

pieces.consecrate_draw = function(ctx: Fx.Ctx)
	local centre = foot(ctx) + UP * 0.35
	local live = Fx.follow(ctx, "feet")
	local far = 4.5
	local function rim(): CFrame?
		if not live() then
			return nil
		end
		local a = SgKit.rng:NextNumber(0, math.pi * 2)
		local p = centre + V(math.cos(a), 0, math.sin(a)) * far
		return CFrame.lookAt(p, centre)
	end
	-- (the last of them arrive just before the stamp)
	Fx.stream(ctx, rim, "spark", c.HOLY_PALE, 110, math.max(0.05, ctx.seconds - 0.16), {
		normal = Enum.NormalId.Front,
		spread = 3,
		speed = { far / 0.14, far / 0.13 },
		life = { 0.12, 0.13 },
		size = { 1.6, 0.9 },
		alpha = { 0.35, 0.05 },
		squash = -0.25,
		parallel = true,
		emission = 0.8,
	})
	SgKit.after(0.08, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				return if live() then CFrame.new(centre) else nil
			end,
			"glow",
			c.HOLY,
			40,
			math.max(0.04, ctx.seconds - 0.16),
			{
				speed = { 0, 0.2 },
				life = { 0.06, 0.08 },
				size = { 1.2, 1.8 },
				alpha = { 0.45, 1 },
				emission = 0.6,
			}
		)
	end)
end

pieces.consecrate_stamp = function(ctx: Fx.Ctx)
	local p = foot(ctx)
	Fx.pop(ctx, p + UP * 0.6, "rays", c.HOLY_CREAM, 5, 0.08)
	Fx.light(ctx, p + UP * 1.5, c.HOLY_PALE, 14, 1.8, 0.35)
	Fx.ring(ctx, p + UP * 0.4, "smoke", c.DUST, 14, 13, {
		life = { 0.4, 0.65 },
		sizeSeq = ns(0, 0.8, 1, 2.4),
		alphaSeq = ns(0, 0.35, 0.5, 0.6, 1, 1),
		drag = 4.5,
		rot = { 0, 360 },
		emission = 0,
	})
end

pieces.consecrate_cracks = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	local skill = ctx.skill
	local lasts = ((tonumber(skill.hits) or 4) - 1) * (tonumber(skill.interval) or 0.5) + COOL
	SgKit.disc(g, "cracks", r / TIP, c.HOLY:Lerp(c.HOLY_PALE, 0.35), {
		seconds = lasts,
		from = 0.15,
		grow = 0.18 / lasts,
		fadeIn = 0.02,
		alpha = 0.05,
		lift = 0.12,
	})
	SgKit.after(0.15, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				return CFrame.new(g + UP * 0.3)
			end,
			"spark",
			c.HOLY,
			22,
			lasts - 0.6,
			{
				area = V(r * 1.3, 0.2, r * 1.3),
				speed = { 1, 3 },
				spread = 20,
				life = { 0.6, 1 },
				size = { 0.4, 0 },
				accel = V(0, 3, 0),
			}
		)
	end)
end

pieces.consecrate_burst = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	local hits = tonumber(ctx.skill.hits) or 4
	-- the first, the second (the foot stamps again) and the last are the strong ones
	local power = if ctx.wave >= hits then 1.3 elseif ctx.wave == 2 then 1.1 elseif ctx.wave == 1 then 1 else 0.85
	local started = 0
	SgKit.over(0.14, function(u: number): boolean?
		started = u
		return nil
	end)
	-- blades of light run out along the branches with the pulse: one emitter jumping from branch to branch (not
	-- near the middle: there they would hide the Cleric)
	local i = SgKit.rng:NextInteger(1, #BRANCHES)
	local function onBranch(): CFrame?
		i = i % #BRANCHES + 1
		local b = BRANCHES[i]
		local u = math.clamp(0.4 + started * 0.6 + SgKit.rng:NextNumber(-0.2, 0.1), 0.35, 1) * 2
		local k = if u < 1 then 1 else 3
		local f = u - (k - 1) / 2
		local x, z = b[k] + (b[k + 2] - b[k]) * f, b[k + 1] + (b[k + 3] - b[k + 1]) * f
		return CFrame.new(g + V(x, 0, z) * r / TIP + UP * 1.4 * power)
	end
	Fx.stream(ctx, onBranch, "spark", c.HOLY_PALE, 300, 0.17, {
		colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.35),
		speed = { 3, 6 },
		spread = 4,
		life = { 0.24, 0.4 },
		sizeSeq = ns(0, 2 * power, 0.35, 4.4 * power, 1, 1.8),
		alphaSeq = ns(0, 0.1, 0.5, 0.35, 1, 1),
		squash = -0.15,
		emission = 0.7,
	})
	Fx.stream(ctx, onBranch, "glow", c.HOLY, 90, 0.14, {
		speed = { 0, 1 },
		life = { 0.18, 0.3 },
		size = { 2 * power, 0.8 },
		alpha = { 0.55, 1 },
		emission = 0.5,
	})
	SgKit.disc(g, "dustRing", r * 1.12, c.HOLY, {
		seconds = 0.36,
		from = 0.12,
		grow = 0.6,
		fadeIn = 0.02,
		alpha = if power > 1 then 0.25 else 0.4,
		lift = 0.2,
	})
end

return { pieces = pieces }
