--!strict
-- Sanctuary's pieces (Data/SkillFx/sanctuary). The motion draws a ring on the ground in one stroke (0.24-0.49, the ring closes at the
-- hit, 0.40) and lifts the light out of it at 0.67. A scepter draws with its head, a staff with its foot. On the ground lies
-- the light of a stained-glass window nobody sees: a rose of curved panes, slanting shafts falling through them.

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

local DRAW = 0.16 -- the line is drawn this long before the hit
local FILL = 0.27 -- seconds from the hit until the floor is lit and the weapon goes up
local FADE = 0.8

local GREEN = c.HEAL
local PALE = c.HEAL:Lerp(c.HOLY_CREAM, 0.6)
-- the shafts: degrees round the middle and share of the radius where they stand, width
local SHAFTS = { { 25, 0.45, 4.6 }, { 150, 0.5, 3.8 }, { 262, 0.42, 4.2 } }
local SLANT = V(0.42, 1, -0.2).Unit

pieces.sanctuary_stroke = function(ctx: Fx.Ctx)
	local tip, foot = Fx.follow(ctx, "tip"), Fx.follow(ctx, "foot")
	-- the end of the weapon that is on the ground
	local function pen(): CFrame?
		local a, b = tip(), foot()
		if not a then
			return nil
		end
		local p = if b and b.Position.Y < a.Position.Y then b.Position else a.Position
		return CFrame.new(SgKit.ground(p) + UP * 0.4)
	end
	Fx.beat(ctx, DRAW, function()
		Fx.stream(ctx, pen, "glow", PALE, 120, DRAW, {
			speed = { 0, 0.2 },
			life = { 0.25, 0.4 },
			size = { 2, 0.8 },
			alpha = { 0.2, 1 },
			emission = 0.7,
		})
		Fx.stream(ctx, pen, "spark", c.HOLY_PALE, 110, DRAW, {
			dir = UP,
			spread = 38,
			speed = { 6, 13 },
			life = { 0.25, 0.45 },
			size = { 1.3, 0.2 },
			accel = V(0, -22, 0),
			parallel = true,
		})
		-- at the same pace the edge draws itself where the sanctuary will be
		local aim = ctx.aim or Fx.feetOf(ctx)
		local g = SgKit.ground(aim) + UP * 0.35
		local r = ctx.radius
		local turn = Fx.body(ctx)
		SgKit.ribbon(
			function(u: number): Vector3?
				if Fx.cut(ctx) then
					return nil
				end
				return g + turn:VectorToWorldSpace(Fx.polar(-90 + 360 * u, r))
			end,
			DRAW - 0.01,
			PALE,
			{
				width = 0.9,
				life = 0.4,
				to = GREEN,
				beams = 4,
				coreOnly = true,
				white = 0,
				brightness = 1.2,
			}
		)
	end)
end

pieces.sanctuary_floor = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local d = math.max(1.2, ctx.seconds)
	local g = SgKit.ground(at)
	SgKit.disc(g, "ring", r, PALE, {
		seconds = d,
		fadeIn = 0.02,
		alpha = 0.4,
		hold = 1 - FADE / d,
		edge = true,
		lift = 0.18,
	})
	-- the panes: two whorls turned against each other cross into a rose, lit one after the other from the edge inward
	local function pane(late: number, key: string, size: number, color: Color3, alpha: number, mirror: boolean)
		SgKit.after(late, function()
			SgKit.disc(g, key, size, color, {
				seconds = d - late - (FILL - late) * 0.4,
				from = 1.15,
				grow = 0.05,
				fadeIn = 0.12,
				alpha = alpha,
				hold = 1 - FADE / d,
				mirror = mirror,
				lift = 0.12 + late * 0.2,
			})
		end)
	end
	pane(0, "swirl", r * 0.98, GREEN, 0.05, false)
	pane(FILL * 0.4, "swirl", r * 0.98, c.HOLY, 0.05, true)
	if not ctx.simple then
		pane(FILL * 0.8, "rays", r * 0.62, c.HOLY_PALE, 0.15, false)
	end
end

pieces.sanctuary_shafts = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local d = math.max(1.2, ctx.seconds) - FILL
	local g = SgKit.ground(at)
	SgKit.after(FILL, function()
		local now = timer(d)
		local function foot(s: { number }): Vector3
			local a = math.rad(s[1] + 10 * now() / d)
			return g + V(math.cos(a), 0, math.sin(a)) * r * s[2]
		end
		for i, s in SHAFTS do
			if ctx.simple and i > 1 then
				continue
			end
			SgKit.beam(Vector3.zero, Vector3.zero, "beamHoly", if i == 2 then c.HOLY_PALE else PALE, {
				width = s[3] * 1.25,
				width1 = s[3] * 0.7,
				seconds = d,
				hold = 1 - FADE / d,
				alpha = 0.2,
				ends = 0.22,
				brightness = 1.2,
				emission = 0.5,
				speed = 0.12,
				follow = function(): (Vector3?, Vector3?)
					local p = foot(s)
					local up = math.clamp(now() / 0.16, 0.1, 1)
					return p - SLANT * 2.5, p + SLANT * 15 * up * (2 - up)
				end,
			})
		end
		-- motes turning in the shafts only
		Fx.stream(
			ctx,
			function(): CFrame?
				local s = SHAFTS[SgKit.rng:NextInteger(1, #SHAFTS)]
				local h = SgKit.rng:NextNumber(0.4, 9)
				local w = s[3] * 0.35
				return CFrame.new(foot(s) + SLANT * h + V(SgKit.rng:NextNumber(-w, w), 0, SgKit.rng:NextNumber(-w, w)))
			end,
			"glow",
			c.HOLY_PALE,
			12,
			d - FADE,
			{
				colorSeq = Fx.cs(PALE, c.HOLY_PALE, GREEN, 0.4),
				speed = { 0.4, 1.2 },
				life = { 1, 1.8 },
				sizeSeq = ns(0, 0.1, 0.2, 0.9, 1, 0.1),
				emission = 0.7,
			}
		)
	end)
end

pieces.sanctuary_lift = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at)
	SgKit.after(FILL - 0.03, function()
		-- the weapon lifts the light out of the ring
		Fx.light(ctx, g + UP * 5, PALE, 30, 1.6, 0.9)
		Fx.stream(
			ctx,
			function(): CFrame?
				local a = SgKit.rng:NextNumber(0, math.pi * 2)
				return CFrame.new(g + V(math.cos(a) * r * 0.98, 1, math.sin(a) * r * 0.98))
			end,
			"spark",
			PALE,
			260,
			0.2,
			{
				colorSeq = Fx.cs(c.HOLY_CREAM, PALE, GREEN, 0.4),
				dir = UP,
				spread = 4,
				speed = { 9, 20 },
				drag = 2,
				life = { 0.45, 0.8 },
				sizeSeq = ns(0, 1.6, 0.3, 4, 1, 1),
				squash = -0.35,
				emission = 0.75,
			}
		)
		Fx.spray(ctx, g + UP * 0.8, "glow", GREEN, 18, {
			area = V(r * 1.4, 0.2, r * 1.4),
			dir = UP,
			spread = 8,
			speed = { 5, 11 },
			drag = 1.5,
			life = { 0.6, 1.1 },
			size = { 1.7, 0.2 },
			alpha = { 0.1, 1 },
			emission = 0.65,
		})
	end)
end

return { pieces = pieces }
