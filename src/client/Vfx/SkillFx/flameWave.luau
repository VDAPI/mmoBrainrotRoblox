--!strict
-- Flame Wave's pieces (Data/SkillFx/flameWave). The motion: the weapon falls out to the right (0.07-0.155), its head comes
-- round at hip height (0.225) and mows the cone from right to left, across the middle at the hit (0.26), past the left
-- edge by 0.37.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local SWEEP = 0.19 -- seconds the scythe takes from the right edge of the cone to the left one
local PRE = 0.05 -- of which these have passed at the hit

local function flame(color: Color3): ColorSequence
	return Fx.cs(color:Lerp(c.FIRE_HOT, 0.4), color, c.FIRE_DEEP, 0.35)
end

-- The cone laid on the ground: point(share of the sweep 0..1, share of the radius) with the frame looking outwards there.
local function field(ctx: Fx.Ctx): ((u: number, out: number) -> CFrame, number, number)
	local body, r, angle = Fx.cone(ctx)
	return function(u: number, out: number): CFrame
		local deg = (u - 0.5) * angle
		local p = SgKit.ground(body:PointToWorldSpace(Fx.polar(deg, r * out)))
		return CFrame.new(p) * body.Rotation * CFrame.Angles(0, math.rad(deg), 0)
	end,
		r,
		angle
end

pieces.flameWave_drag = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	local live = ctx.seconds
	SgKit.after(0.07, function()
		-- the head rakes sparks out of the ground
		Fx.stream(ctx, tip, "spark", c.HEAT, 60, live - 0.07, {
			dir = UP,
			spread = 60,
			speed = { 5, 12 },
			life = { 0.2, 0.4 },
			size = { 1.2, 0.3 },
			accel = V(0, -30, 0),
			parallel = true,
		})
		Fx.stream(ctx, tip, "fire", ctx.color, 70, live - 0.07, {
			colorSeq = flame(ctx.color),
			speed = { 0, 1 },
			life = { 0.14, 0.24 },
			size = { 1.5, 0.6 },
			alpha = { 0.15, 0.9 },
			rot = { 0, 360 },
			emission = 0.6,
		})
	end)
	SgKit.after(0.16, function()
		Fx.stream(ctx, tip, "fire", ctx.color, 110, live - 0.16, {
			colorSeq = flame(ctx.color),
			area = Vector3.one * 0.8,
			speed = { 0, 2 },
			life = { 0.14, 0.22 },
			size = { 2.6, 1 },
			alpha = { 0.1, 0.9 },
			rot = { 0, 360 },
			emission = 0.55,
		})
	end)
end

pieces.flameWave_kindle = function(ctx: Fx.Ctx)
	local at, r = field(ctx)
	Fx.pop(ctx, at(0.45, 0.6).Position + UP * 1.6, "fire", c.HOT, r * 0.4, 0.07, { rot = { 60, 90 } })
	Fx.light(ctx, at(0.5, 0.5).Position + UP * 3, ctx.color, r * 2.4, 2, 0.4)
end

pieces.flameWave_scythe = function(ctx: Fx.Ctx)
	local body, r, angle = Fx.cone(ctx)
	local floor = SgKit.ground(body.Position).Y - body.Position.Y
	local points = {}
	for i = 0, 6 do
		-- at the hip on the right, over the heads as it leaves on the left: the crescent stays clear of the bodies it cuts
		local u = i / 6
		table.insert(points, Fx.polar((u - 0.5) * (angle + 44), r * 0.92, floor + 2.6 + u * 2.6))
	end
	-- the blade: white-hot, the brightest thing here, wide at its head and drawn out to a thread
	SgKit.strikePath(body, points, SWEEP, {
		body = c.SPARK,
		tail = ctx.color,
		edge = c.FIRE_HOT,
		edgeTail = c.SPARK,
		width = 1.7,
		edgeWidth = 0.6,
		life = 0.24,
		alpha = 0,
		emission = 0.6,
		brightness = 1.35,
		white = 0.2,
		pre = PRE,
		beams = 2,
		simple = ctx.simple,
	})
end

pieces.flameWave_stubble = function(ctx: Fx.Ctx)
	local at, r, angle = field(ctx)
	local steps = if ctx.simple then 3 else 6
	local wide = math.rad(angle) * r * 0.7 / steps
	for i = 1, steps do
		local u = (i - 0.5) / steps
		SgKit.after(math.max(0, u * SWEEP - PRE + 0.05), function()
			-- a wave of tongues behind the blade, each higher than the one before; pushed back, they never cover it
			local size = (2.4 + 1.6 * u) * r / 8 * (if ctx.simple then 1.2 else 1)
			local f = at(u, 0.6) * CFrame.new(0, size * 0.35, 0)
			Fx.flames(ctx, f * CFrame.Angles(0, 0, 0.3), ctx.color, 66 // steps, size, {
				area = V(wide, 0.2, r * 0.6),
				speed = { 6 + 5 * u, 18 + 10 * u },
				spread = 8,
				drag = 3,
				life = { 0.32, 0.52 },
				sizeSeq = ns(0, size * 0.35, 0.35, size, 0.7, size * 0.7, 1, size * 0.15),
				alphaSeq = ns(0, 0.05, 0.75, 0.15, 1, 1),
				rot = { 5, 25 },
				zOffset = -0.8,
				emission = 0.3,
			})
		end)
	end
	-- what the blade tears off flies on with it, to the left and out
	local look = Fx.look(ctx)
	local left = UP:Cross(look)
	SgKit.after(SWEEP * 0.7 - PRE, function()
		Fx.spray(ctx, at(0.75, 0.9).Position + UP * 3, "fire", ctx.color, 10, {
			colorSeq = flame(ctx.color),
			area = V(2, 1, 2),
			dir = left + look * 0.4 + UP * 0.35,
			spread = 16,
			speed = { 16, 30 },
			drag = 2.2,
			life = { 0.3, 0.5 },
			size = { 1.8, 0.4 },
			alphaSeq = ns(0, 0.1, 0.7, 0.25, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
			emission = 0.25,
		})
	end)
	Fx.spray(ctx, at(0.5, 0.8).Position + UP * 2.4, "spark", c.HEAT, 34, {
		area = V(r * 0.7, 1, r * 0.5),
		dir = left + look * 0.7 + UP * 0.45,
		spread = 26,
		speed = { 18, 38 },
		drag = 1.6,
		life = { 0.4, 0.9 },
		size = { 2.2, 0.5 },
		accel = V(0, -26, 0),
		parallel = true,
		squash = -0.5,
	})
end

pieces.flameWave_embers = function(ctx: Fx.Ctx)
	local at, r = field(ctx)
	-- the true edge and an inner swath
	for i, out in { 0.95, 0.42 } do
		-- two halves, wide where they meet and drawn out to nothing at both ends
		for half = 0, 1 do
			local wide = if i == 1 then 1 else 0.85
			SgKit.after(math.max(0, (half / 2) * SWEEP - PRE), function()
				SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.HEAT, {
					core = true,
					width = if half == 0 then 0.03 else wide,
					width1 = if half == 0 then wide else 0.03,
					seconds = 1.5,
					trail = 1.5,
					to = c.FIRE,
					white = 0.25,
					emission = 0.75,
					brightness = 1.3,
					path = {
						fn = function(u: number): Vector3?
							return at(u, out).Position + UP * 0.15
						end,
						u0 = half / 2,
						u1 = (half + 1) / 2,
						grow = SWEEP / 2,
					},
				})
			end)
		end
		if ctx.simple then
			break
		end
	end
	SgKit.after(0.2, function()
		Fx.smoke(ctx, at(0.55, 0.6) * CFrame.new(0, 2.4, 0), c.SMOKE, 14, r * 0.36, {
			area = V(r * 1.1, 1, r * 0.6),
			alphaSeq = ns(0, 1, 0.2, 0.25, 0.6, 0.5, 1, 1),
			life = { 0.8, 1.4 },
			speed = { 1, 4 },
		})
		Fx.embers(ctx, at(0.5, 0.6).Position + UP * 0.5, c.HEAT, 22, r, { size = { 0.9, 0.1 }, life = { 0.7, 1.4 } })
	end)
	-- burning stubble: one emitter jumping along the cut, the first cut burnt out first
	local started = 0
	SgKit.over(1.3, function(u: number): boolean?
		started = u
		return nil
	end)
	SgKit.after(0.15, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				return at(SgKit.rng:NextNumber(started * 0.8, 1), SgKit.rng:NextNumber(0.35, 0.95))
					* CFrame.new(0, 0.5, 0)
			end,
			"fire",
			ctx.color,
			55,
			1.05,
			{
				colorSeq = flame(ctx.color),
				area = V(0.8, 0.1, 0.8),
				speed = { 1, 3 },
				spread = 8,
				life = { 0.3, 0.45 },
				sizeSeq = ns(0, 0.6, 0.3, 1.5, 1, 0.2),
				alpha = { 0.15, 1 },
				emission = 0.55,
			}
		)
	end)
end

return { pieces = pieces }
