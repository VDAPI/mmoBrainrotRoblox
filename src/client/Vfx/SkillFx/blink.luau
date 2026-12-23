--!strict
-- Blink's pieces (Data/SkillFx/blink). The motion: folds into a ball until the hit (0.10, the server moves the body), bursts
-- out chest first (0.15), the feet bite and it skids (0.22), deepest at 0.31, stands at 0.51.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local TALL = 9
local WIDE = 4
local INSIDE = Color3.fromHex("#24124F")
local SEQ = Fx.cs(c.ARC_PALE, c.ARC_VIOLET, c.ARC_DEEP, 0.35)

-- Where it leaves and where it comes out (on the ground) and the way between; nil without the leaving point.
local function way(ctx: Fx.Ctx): (Vector3?, Vector3, Vector3)
	local from, to = ctx.data.from, ctx.at or Vector3.zero
	local g = SgKit.ground(to)
	if typeof(from) ~= "Vector3" then
		return nil, g, Fx.look(ctx)
	end
	local flat = V(to.X - from.X, 0, to.Z - from.Z)
	return SgKit.ground(from), g, if flat.Magnitude > 0.1 then flat.Unit else Fx.look(ctx)
end

-- A seam in the air on the ground at `g`, across `look`: two bright lips round a dark inside. `open(t)` = how wide (0-1),
-- `tall(t)` = how much of its height is still open.
local function seam(
	_ctx: Fx.Ctx,
	g: Vector3,
	look: Vector3,
	seconds: number,
	open: (number) -> number,
	tall: (number) -> number
)
	local side = look:Cross(UP).Unit
	local middle = g + UP * (TALL / 2 + 0.2)
	local t = 0
	SgKit.over(seconds, function(_u: number, now: number): boolean?
		t = now
		return nil
	end)
	SgKit.standDisc(middle, "glow", WIDE * 0.75, INSIDE, {
		normal = -look,
		aspect = TALL / WIDE * 1.25,
		seconds = seconds,
		from = 0.5,
		grow = 0.25,
		alpha = 0,
		hold = 0.55,
	})
	for _, s in { -1, 1 } do
		SgKit.beam(
			Vector3.zero,
			Vector3.zero,
			"trailSoft",
			if s > 0 then c.ARC_VIOLET:Lerp(c.ARC_PALE, 0.5) else c.ARC_VIOLET,
			{
				core = true,
				width = 0.5,
				width1 = 0.5,
				seconds = seconds,
				hold = 0.7,
				brightness = 1.15,
				emission = 0.65,
				alphaSeq = ns(0, 0.9, 0.25, 0.05, 0.75, 0.05, 1, 0.9),
				path = {
					fn = function(u: number): Vector3?
						local y = (u - 0.5) * TALL * math.max(0.03, tall(t))
						return middle + UP * y + side * s * math.sin(u * math.pi) * WIDE / 2 * open(t)
					end,
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			}
		)
	end
end

pieces.blink_fold = function(ctx: Fx.Ctx)
	local chest = Fx.follow(ctx, "chest")
	local body = Fx.body(ctx)
	local g = Fx.feetOf(ctx)
	Fx.gather(ctx, chest, "glow", c.ARC_VIOLET, 4.5, 130, ctx.seconds, {
		colorSeq = Fx.cs(c.ARC_DEEP, c.ARC_VIOLET, c.ARC_PALE),
		life = { 0.07, 0.11 },
		size = { 1.8, 0.7 },
	})
	-- one upright line
	Fx.spray(ctx, body.Position + UP * 1.2, "spark", c.ARC_PALE, 3, {
		speed = { 0, 0 },
		life = { ctx.seconds, ctx.seconds + 0.03 },
		sizeSeq = ns(0, 2, 0.6, TALL, 1, TALL),
		alphaSeq = ns(0, 0.6, 0.6, 0, 1, 0.4),
		squash = -0.4,
		exact = true,
		zOffset = 1,
	})
	Fx.dust(ctx, CFrame.new(g + UP * 0.3), c.DUST, 8, 1.8, { inward = true, speed = { 1, 3 } })
end

pieces.blink_entry = function(ctx: Fx.Ctx)
	local from, _, look = way(ctx)
	if not from then
		return
	end
	-- wide open for a frame, then sewn shut from both ends
	seam(ctx, from, look, 0.24, function(t: number): number
		return math.clamp(1 - (t - 0.05) / 0.16, 0, 1)
	end, function(t: number): number
		return 1 - math.clamp((t - 0.06) / 0.17, 0, 1) ^ 2
	end)
	SgKit.after(0.2, function()
		Fx.pop(ctx, from + UP * (TALL / 2), "hitStar", c.ARC_PALE, 3.6, 0.09)
		Fx.spray(ctx, from + UP * (TALL / 2), "glow", c.ARC_VIOLET, 14, {
			colorSeq = SEQ,
			area = V(0.6, 5, 0.6),
			speed = { 1, 4 },
			life = { 0.4, 0.8 },
			sizeSeq = ns(0, 0.9, 1, 0.2),
			accel = V(0, -5, 0),
		})
	end)
end

pieces.blink_threads = function(ctx: Fx.Ctx)
	local from, to, look = way(ctx)
	if not from then
		return
	end
	local side = look:Cross(UP).Unit
	local length = (to - from).Magnitude
	for i = -1, 1 do
		-- they leave the seam's foot apart, cross and meet at the other one
		local line = SgKit.curve({
			from + UP * 0.5,
			from + look * length * 0.33 + side * (i * 2.2) + UP * (0.8 + 1.4 * (1 - math.abs(i))),
			from + look * length * 0.7 - side * (i * 1.3) + UP * 0.9,
			to + UP * 0.6,
		})
		SgKit.ribbon(line, 0.09, if i == 0 then c.ARC_VIOLET:Lerp(c.ARC_PALE, 0.4) else c.ARC_VIOLET, {
			width = if i == 0 then 0.6 else 0.4,
			head = 0.25,
			life = 0.3,
			band = 0.1,
			beams = 1,
			to = c.ARC_DEEP,
			emission = 0.7,
			brightness = 1.1,
			pre = 0.02,
			simple = ctx.simple,
		})
	end
	local t = 0
	SgKit.over(0.11, function(_u: number, now: number): boolean?
		t = now
		return nil
	end)
	Fx.stream(
		ctx,
		function(): CFrame?
			return CFrame.new(from:Lerp(to, math.clamp(t / 0.1, 0, 1)) + UP * 2.2)
		end,
		"glow",
		c.ARC_VIOLET,
		260,
		0.11,
		{
			colorSeq = SEQ,
			area = V(1.4, 2.6, 1.4),
			dir = look,
			spread = 12,
			speed = { 2, 9 },
			drag = 2,
			life = { 0.25, 0.55 },
			sizeSeq = ns(0, 1.3, 1, 0.2),
			alphaSeq = ns(0, 0.15, 0.6, 0.4, 1, 1),
			emission = 0.6,
		}
	)
end

pieces.blink_exit = function(ctx: Fx.Ctx)
	local _, to, look = way(ctx)
	-- behind him: he is already through
	local g = SgKit.ground(to - look * 1.2 + UP)
	seam(ctx, g, look, 0.36, function(t: number): number
		return math.clamp((t + 0.03) / 0.05, 0, 1) * (1 - math.clamp((t - 0.16) / 0.18, 0, 1) ^ 2)
	end, function(_t: number): number
		return 1
	end)
	local at = g + UP * 3.4
	Fx.pop(ctx, at + look * 0.8, "rays", c.ARC_PALE, 8, 0.08)
	Fx.light(ctx, at + look * 2, ctx.color, 18, 2.2, 0.35)
	-- the shreds of the air, out with him
	Fx.spray(ctx, at, "glow", c.ARC_VIOLET, 34, {
		colorSeq = SEQ,
		area = V(1.6, 5, 0.4),
		dir = look + UP * 0.35,
		spread = 50,
		speed = { 14, 30 },
		drag = 4,
		life = { 0.35, 0.65 },
		sizeSeq = ns(0, 1, 0.25, 2.7, 1, 0.3),
		alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
		emission = 0.6,
	})
	Fx.spray(ctx, at, "spark", c.ARC_PALE, 24, {
		area = V(1.6, 5, 0.4),
		dir = look + UP * 0.2,
		spread = 48,
		speed = { 24, 46 },
		drag = 2,
		life = { 0.2, 0.4 },
		size = { 2.2, 0.4 },
		to = c.ARC_VIOLET,
		parallel = true,
		squash = -0.5,
	})
	Fx.dust(ctx, CFrame.lookAt(g + UP * 0.4, g + look + UP * 0.4), c.DUST, 16, 2.6, {
		normal = Enum.NormalId.Front,
		yawSpread = 80,
		spread = 14,
		speed = { 8, 17 },
	})
end

pieces.blink_skid = function(ctx: Fx.Ctx)
	local _, to, look = way(ctx)
	local feet = Fx.point(ctx, "feet", 0.3)
	local t = 0
	SgKit.over(0.42, function(_u: number, now: number): boolean?
		t = now
		return nil
	end)
	-- the feet plough on for three studs
	SgKit.after(0.06, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local f = feet() or (to + UP * 0.3)
				return CFrame.new(f + look * (0.6 + 2.6 * math.clamp(t / 0.3, 0, 1)))
			end,
			"smoke",
			c.DUST,
			80,
			0.3,
			{
				area = V(1.6, 0.1, 1.6),
				dir = look + UP * 0.5,
				spread = 40,
				speed = { 5, 12 },
				drag = 4,
				life = { 0.4, 0.75 },
				sizeSeq = ns(0, 0.8, 1, 2.8),
				alphaSeq = ns(0, 0.35, 0.4, 0.55, 1, 1),
				rot = { 0, 360 },
				emission = 0,
			}
		)
	end)
	-- the light still clings to him
	Fx.stream(ctx, Fx.follow(ctx, "chest"), "glow", c.ARC_VIOLET, 60, 0.36, {
		colorSeq = SEQ,
		area = V(1.6, 3.6, 1.6),
		speed = { 0.5, 2 },
		accel = V(0, 5, 0),
		life = { 0.3, 0.6 },
		sizeSeq = ns(0, 1.4, 1, 0.2),
		alphaSeq = ns(0, 0.2, 0.6, 0.45, 1, 1),
		emission = 0.6,
	})
end

return { pieces = pieces }
