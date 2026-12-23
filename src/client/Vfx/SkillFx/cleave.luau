--!strict
-- Cleave's pieces (Data/SkillFx/cleave). The motion: the blade lies flat behind the left hip until 0.195, crosses the
-- middle level at the hit (0.27) and stops far right at 0.36. The sickle is that sweep, 25 degrees past the cone on both
-- sides, leaving the blade (5 studs) for the cone's edge.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local V = Vector3.new
local pieces: { [string]: Fx.Piece } = {}

local BLADE = 5 -- studs the blade itself reaches
local OVER = 25 -- degrees past the cone at each side
local SWEEP = 0.17 -- seconds from side to side...
local PRE = 0.07 -- ...of which this much is over at the hit
local RUN = 0.26 -- seconds the sickle takes to the edge of the cone

pieces.cleave_draw = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	Fx.beat(ctx, 0.15, function()
		-- the grass and dust in front lean toward the blade
		Fx.dust(ctx, body * CFrame.new(-1.5, -2.4, -2.5), c.DUST, 9, 1.5, {
			dir = body:VectorToWorldSpace(V(-1, 0.05, 0.9)),
			area = V(5, 0.4, 2),
			spread = 14,
			speed = { 9, 15 },
			life = { 0.18, 0.28 },
		})
		Fx.stream(ctx, Fx.follow(ctx, "tip"), "glow", c.STEEL, 60, 0.09, {
			speed = { 0, 0.5 },
			life = { 0.08, 0.12 },
			size = { 0.9, 0.2 },
			alpha = { 0.3, 1 },
		})
	end)
end

pieces.cleave_glint = function(ctx: Fx.Ctx)
	local at = (Fx.body(ctx) * CFrame.new(0, 0.4, -BLADE)).Position
	Fx.pop(ctx, at, "hitStar", c.HOT, 3.2, 0.07)
	Fx.light(ctx, at, c.HOT, 11, 1.6, 0.16)
end

-- The sweep at `r` studs, left to right, dipping a little in the middle.
local function sweep(half: number, r: number, up: number): { Vector3 }
	local points = {}
	for i = 0, 4 do
		points[i + 1] = Fx.polar(half * (1 - i / 2), r, up + 0.35 * math.abs(1 - i / 2))
	end
	return points
end

pieces.cleave_sickle = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local half = angle / 2 + OVER
	SgKit.strikePath(frame, sweep(half, r - 0.6, 0.2), SWEEP, {
		body = c.STEEL_DEEP:Lerp(c.STEEL, 0.25),
		tail = c.STEEL_DARK,
		edge = c.HOT,
		edgeTail = c.SPARK,
		width = 2.3,
		edgeWidth = 0.5,
		life = 0.3,
		alpha = 0.22,
		pre = PRE,
		grow = { BLADE / r, 1, RUN },
		emit = "spark",
		rate = 260,
		emitOpts = {
			dir = frame.RightVector,
			spread = 24,
			speed = { 8, 18 },
			life = { 0.25, 0.5 },
			size = { 0.34, 0 },
			parallel = true,
			squash = -0.6,
			drag = 2,
			accel = V(0, -26, 0),
			simple = ctx.simple,
		},
		simple = ctx.simple,
	})
	-- the painted crescent under them, lying in the plane of the sweep, its head at the blade
	local yaw = math.deg(math.atan2(-frame.LookVector.X, -frame.LookVector.Z))
	local share = 1 - (1 - PRE / RUN) ^ 2 -- of its way out already behind it, as the arcs' (grow, pre)
	SgKit.standDisc(frame.Position, "slashBold", r, c.STEEL:Lerp(c.STEEL_DEEP, 0.35), {
		normal = Vector3.yAxis,
		seconds = 0.42,
		from = BLADE / r + (1 - BLADE / r) * share,
		grow = (RUN - PRE) / 0.42,
		alpha = 0.12,
		turn = function(t: number): number
			local u = math.clamp((t + PRE) / SWEEP, 0, 1)
			-- (the image's head is at its bottom)
			return yaw + half - 2 * half * u - 180
		end,
	})
end

pieces.cleave_swath = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local ground = SgKit.ground(frame.Position).Y + 0.5
	local started: number? = nil
	-- the dust is raised where the sickle passes, one place after another from the left, and lies down to the right
	SgKit.over(0.2, function(u: number): boolean?
		started = u
		return nil
	end)
	local function along(out: number): () -> CFrame?
		return function(): CFrame?
			local deg = angle / 2 * (1 - 2 * (started or 0))
			local p = frame:PointToWorldSpace(Fx.polar(deg, r * out))
			local at = V(p.X, ground, p.Z)
			return CFrame.lookAt(at, at + frame.RightVector * 2 + frame.LookVector + V(0, 0.35, 0))
		end
	end
	Fx.stream(ctx, along(0.95), "smoke", c.DUST:Lerp(c.STEEL, 0.35), 190, 0.2, {
		normal = Enum.NormalId.Front,
		area = V(2.2, 0.4, 2.2),
		spread = 12,
		speed = { 5, 9 },
		drag = 4,
		life = { 0.5, 0.8 },
		sizeSeq = Fx.ns(0, 1, 0.4, 2.8, 1, 3.6),
		alphaSeq = Fx.ns(0, 0.2, 0.4, 0.4, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -40, 40 },
		emission = 0,
	})
	Fx.stream(ctx, along(0.8), "debris", c.ROCK, 90, 0.2, {
		normal = Enum.NormalId.Front,
		spread = 26,
		speed = { 7, 14 },
		life = { 0.35, 0.6 },
		size = { 0.32, 0.15 },
		accel = V(0, -32, 0),
		rot = { 0, 360 },
		rotSpeed = { -240, 240 },
		emission = 0,
	})
end

return { pieces = pieces }
