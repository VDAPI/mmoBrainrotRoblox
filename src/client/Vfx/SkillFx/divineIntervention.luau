--!strict
-- Divine Intervention's pieces (Data/SkillFx/divineIntervention). The motion: 0.34 a leap, the left hand takes the edge of a
-- curtain of light overhead, 0.45 (hit) he hangs on it, 0.77 he lands and holds its hem to the ground until 0.90. The
-- curtain hangs between the party and the enemy; its fall sends light through the whole area.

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

local WIDE = 20 -- the curtain, from side to side
local TALL = 12.5 -- the line it hangs from
local AHEAD = 3.2 -- studs in front of him
local SHEETS = 6
local LAND = 0.32 -- seconds from the hit until its hem is on the ground
local LIFT = 0.5 -- then it rises and thins
local LIFE = 1.4

local PALE = c.HOLY_CREAM

-- The curtain's frame: on the ground ahead of him, along his blow.
local function stage(ctx: Fx.Ctx): CFrame
	local body = Fx.body(ctx)
	return body.Rotation + SgKit.ground(ctx.at or body.Position) + body.LookVector * AHEAD
end

pieces.divineIntervention_line = function(ctx: Fx.Ctx)
	local frame = stage(ctx)
	local hand = Fx.point(ctx, "l")
	local live = math.max(0.05, ctx.seconds - 0.16)
	SgKit.after(ctx.seconds - live, function()
		if Fx.cut(ctx) then
			return
		end
		local now = timer(live)
		local held = math.max(0, live - 0.11)
		-- the fold of light high up, bending where the hand takes it
		local function line(u: number): Vector3?
			local h = hand()
			if not h then
				return nil
			end
			local x = (u - 0.5) * WIDE * math.clamp(now() / 0.12, 0.05, 1)
			local p = frame:PointToWorldSpace(V(x, TALL - 1.4 * (1 - (2 * u - 1) ^ 2), 0))
			local pull = math.clamp((now() - held) / 0.05, 0, 1) * math.max(0, 1 - math.abs(u - 0.5) * 2.6) ^ 2
			return p:Lerp(h, pull * 0.85)
		end
		for i, l in
			{
				{ width = 0.4, color = PALE, alpha = 0 },
				{ width = 1.7, color = c.HOLY, alpha = 0.55 },
			}
		do
			if i == 2 and ctx.simple then
				continue
			end
			for k = 0, 1 do
				SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", l.color, {
					core = true,
					width = l.width,
					seconds = live,
					hold = 1,
					alpha = l.alpha,
					brightness = 1.2,
					emission = 0.6,
					path = { fn = line, u0 = k / 2, u1 = (k + 1) / 2, grow = 0 },
				})
			end
		end
		-- threads of light drawn up into it until the hush before the pull
		Fx.stream(
			ctx,
			function(): CFrame?
				local p = line(SgKit.rng:NextNumber(0, 1))
				return if p then CFrame.new(p) else nil
			end,
			"spark",
			c.HOLY_PALE,
			110,
			math.max(0.04, held),
			{
				dir = -UP,
				spread = 10,
				speed = { 6, 16 },
				life = { 0.18, 0.3 },
				sizeSeq = ns(0, 1.6, 0.4, 3, 1, 1),
				squash = -0.4,
				parallel = true,
			}
		)
	end)
	Fx.gather(ctx, Fx.follow(ctx, "l"), "glow", c.HOLY_PALE, 4, 40, math.max(0.05, ctx.seconds - 0.08), {
		life = { 0.14, 0.2 },
		size = { 1.2, 0.4 },
		emission = 0.7,
	})
end

pieces.divineIntervention_curtain = function(ctx: Fx.Ctx)
	local frame = stage(ctx)
	local now = timer(LIFE)
	-- how far down the cloth is at x (-1..1): the middle first, the sides after it
	local function hem(x: number): number
		local t = now()
		local late = 0.1 * math.abs(x)
		local u = math.clamp((t - late) / (LAND - 0.1), 0, 1)
		local up = math.clamp((t - LIFT) / (LIFE - LIFT), 0, 1)
		return TALL * (1 - u * u) + 4 * up * up
	end
	local function top(x: number): number
		local t = now()
		return TALL + 0.7 * math.abs(x) + 1.5 * math.clamp((t - LIFT) / (LIFE - LIFT), 0, 1)
	end
	local function sway(x: number, low: boolean): Vector3
		local t = now()
		local w = if low then 1 else 0.25
		return V(math.sin(t * 7 + x * 5) * 0.35 * w, 0, math.sin(t * 9 + x * 8) * 0.8 * w - (1 - x * x) * 1.2)
	end
	for i = 1, SHEETS do
		if ctx.simple and i % 2 == 0 then
			continue
		end
		local x = (i - 0.5) / SHEETS * 2 - 1
		local wide = WIDE / SHEETS * (if ctx.simple then 1.6 else 1.75)
		SgKit.beam(Vector3.zero, Vector3.zero, "beamHoly", if i % 2 == 0 then c.HOLY_PALE else c.HOLY, {
			width = wide * 0.9,
			width1 = wide * 1.15,
			seconds = LIFE,
			hold = 0.32,
			alpha = 0.12,
			ends = 0.06,
			brightness = 1.3,
			emission = 0.5,
			speed = 1.5,
			follow = function(): (Vector3?, Vector3?)
				local a = V(x * WIDE / 2, top(x), 0) + sway(x, false)
				local b = V(x * WIDE / 2, math.min(hem(x), top(x) - 0.4), 0) + sway(x, true)
				return frame:PointToWorldSpace(a), frame:PointToWorldSpace(b)
			end,
		})
	end
	-- the hem: a bright line falling with it
	local function hemAt(u: number): Vector3?
		local x = u * 2 - 1
		return frame:PointToWorldSpace(V(x * WIDE / 2, hem(x) + 0.15, 0) + sway(x, true))
	end
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", PALE, {
		core = true,
		width = 0.55,
		seconds = LIFT + 0.12,
		hold = 0.6,
		brightness = 1.25,
		emission = 0.7,
		path = { fn = hemAt, u0 = 0, u1 = 1, grow = 0 },
	})
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = hemAt(SgKit.rng:NextNumber(0, 1))
			return if p then CFrame.new(p) else nil
		end,
		"spark",
		c.HOLY_PALE,
		170,
		LAND,
		{
			dir = UP,
			spread = 14,
			speed = { 2, 7 },
			life = { 0.3, 0.55 },
			size = { 1.4, 0.2 },
			emission = 0.8,
		}
	)
end

pieces.divineIntervention_pull = function(ctx: Fx.Ctx)
	local frame = stage(ctx)
	-- the line bursts alight as he hangs on it
	Fx.spray(ctx, frame.Position + UP * TALL, "spark", PALE, 30, {
		area = V(WIDE, 0.3, 0.3),
		dir = -UP,
		spread = 5,
		speed = { 8, 26 },
		life = { 0.16, 0.3 },
		sizeSeq = ns(0, 3, 0.4, 5.5, 1, 2),
		squash = -0.45,
		parallel = true,
		emission = 0.6,
	})
	Fx.light(ctx, frame.Position + UP * 8 - frame.LookVector * 3, c.HOLY_PALE, 34, 2, 0.5)
end

pieces.divineIntervention_landing = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local frame = stage(ctx)
	local g = frame.Position
	SgKit.after(LAND, function()
		Fx.light(ctx, g + UP * 3, PALE, 40, 2.6, 0.8)
		Fx.spray(ctx, CFrame.new(g + UP * 1) * frame.Rotation, "rays", PALE, 5, {
			area = V(WIDE * 0.9, 0.2, 0.2),
			speed = { 0, 0 },
			life = { 0.1, 0.14 },
			size = { 5, 6.5 },
			alpha = { 0.05, 1 },
			rot = { 0, 360 },
			exact = true,
			emission = 0.7,
		})
		-- the wave to the true edge
		SgKit.disc(g, "dustRing", r * 1.08, c.HOLY_PALE, {
			seconds = 0.75,
			from = 0.12,
			grow = 0.55,
			fadeIn = 0.02,
			alpha = 0.05,
			lift = 0.25,
		})
		SgKit.disc(g, "glow", r * 0.75, c.HOLY, {
			seconds = 1.3,
			from = 0.3,
			grow = 0.25,
			fadeIn = 0.02,
			alpha = 0.5,
			lift = 0.1,
		})
		Fx.ring(ctx, g + UP * 1, "spark", c.HOLY_PALE, 40, r * 3.4, {
			drag = 3,
			spread = 3,
			life = { 0.34, 0.46 },
			sizeSeq = ns(0, 3, 0.4, 6, 1, 2),
			colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.35),
			squash = -0.35,
			parallel = true,
		})
		Fx.ring(ctx, g + UP * 0.8, "smoke", c.DUST:Lerp(c.HOLY_PALE, 0.4), 34, r * 2.2, {
			drag = 3.2,
			life = { 0.6, 1.1 },
			sizeSeq = ns(0, 1.6, 0.4, 3.6, 1, 4.8),
			alphaSeq = ns(0, 0.3, 0.4, 0.5, 1, 1),
			rot = { 0, 360 },
			emission = 0.2,
		})
	end)
end

pieces.divineIntervention_threads = function(ctx: Fx.Ctx)
	local frame = stage(ctx)
	SgKit.after(LIFT, function()
		Fx.stream(ctx, SgKit.fixedFrame(frame.Position + UP * 4), "spark", c.HOLY_PALE, 60, 0.7, {
			area = V(WIDE * 0.9, 7, 5),
			colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.4),
			speed = { 2, 6 },
			spread = 12,
			life = { 0.7, 1.2 },
			size = { 1.1, 0.1 },
		})
	end)
end

-- On everybody it covers: a band of light from head to foot at once, a second one as the wave passes.
pieces.divineIntervention_ward = function(ctx: Fx.Ctx)
	local chest = SgKit.follow(ctx.target, "chest")
	local function band(size: number)
		local at = chest()
		if at then
			Fx.spray(ctx, at, "glow", c.HOLY_PALE, 2, {
				speed = { 0, 0 },
				life = { 0.45, 0.45 },
				sizeSeq = ns(0, size * 0.8, 0.3, size, 1, size * 1.1),
				alphaSeq = ns(0, 0.2, 0.4, 0.4, 1, 1),
				squash = -0.45,
				exact = true,
				emission = 0.55,
			})
		end
	end
	band(5)
	local at = chest()
	local away = if at then (at.Position - Fx.feetOf(ctx)).Magnitude else 0
	SgKit.after(LAND + 0.4 * math.clamp(away / math.max(1, ctx.radius), 0, 1), function()
		band(8)
	end)
end

return { pieces = pieces }
