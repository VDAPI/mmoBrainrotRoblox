--!strict
-- Shield Sweep's pieces (Data/SkillFx/shieldSweep). The motion: the board low outside the right knee (0.13-0.17), at the
-- target's chest at the hit (0.24), over the left shoulder at 0.33.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local PALE = c.DUST:Lerp(c.GOLD_PALE, 0.3) -- dust the sun shines on: brown is lost on grass
local RAISE = 0.08 -- seconds the earth takes to follow from side to side
local STEPS = 3 -- of the curtain, right to left
local SWEEP = 0.16 -- seconds from side to side...
local PRE = 0.13 -- ...of which this much is over at the hit: the whole cone is swept in its frame

pieces.shieldSweep_dig = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local board = Fx.point(ctx, "l")
	-- its edge catches the light as it drops...
	SgKit.after(0.05, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local p = board()
				return if p then CFrame.new(p + body.LookVector * 0.7 + body.RightVector * 1.3) else nil
			end,
			"star",
			c.GOLD,
			34,
			math.max(0.04, ctx.seconds - 0.1),
			{
				speed = { 0, 0 },
				life = { 0.07, 0.1 },
				size = { 2.2, 4 },
				alpha = { 0.05, 0.9 },
				rot = { 0, 45 },
			}
		)
		-- ...and digs in: earth rolls up before it
		Fx.stream(ctx, SgKit.fixedFrame(body * V(2, -2, -2.2)), "smoke", PALE, 70, math.max(0.04, ctx.seconds - 0.1), {
			dir = body:VectorToWorldSpace(V(0.5, 0.35, 0.6)),
			area = V(2.4, 0.3, 1.5),
			spread = 24,
			speed = { 9, 17 },
			drag = 3,
			life = { 0.2, 0.36 },
			size = { 1.4, 2.8 },
			alpha = { 0.2, 1 },
			rot = { 0, 360 },
			emission = 0,
		})
	end)
end

pieces.shieldSweep_rim = function(ctx: Fx.Ctx)
	local at = (Fx.body(ctx) * CFrame.new(-0.3, 1, -2.2)).Position
	Fx.pop(ctx, at, "star", c.GOLD, 4.4, 0.08, { rot = { 20, 20 } })
	Fx.light(ctx, at, c.GOLD, 16, 1.8, 0.25)
end

pieces.shieldSweep_ramp = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local half = angle / 2 + 12
	local points = {}
	for i = 0, 4 do
		local u = i / 4
		points[i + 1] = Fx.polar(half * (2 * u - 1), r * 0.95, -0.8 + 4.8 * u ^ 1.3)
	end
	SgKit.strikePath(frame, points, SWEEP, {
		body = c.GOLD_DEEP,
		tail = c.DUST_DARK,
		edge = c.GOLD_PALE,
		edgeTail = c.GOLD,
		width = 2.6,
		edgeWidth = 0.5,
		life = 0.3,
		alpha = 0.12,
		emission = 0.35,
		pre = PRE,
		beams = 2,
		simple = ctx.simple,
	})
	-- the painted sweep fills the cone, lying on the same slope
	SgKit.standDisc(frame.Position + UP * 0.9, "slashBold", r * 1.02, c.GOLD, {
		normal = UP + frame.RightVector * 0.35,
		mirror = true,
		seconds = 0.4,
		from = 0.85,
		grow = 0.3,
		alpha = 0.12,
		hold = 0.35,
		to = c.GOLD_DEEP,
		turn = function(t: number): number
			return 90 - half + 2 * half * math.clamp((t + PRE) / SWEEP, 0, 1)
		end,
	})
end

pieces.shieldSweep_curtain = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local earth = Fx.cs(c.DUST_DARK, c.DUST, PALE, 0.35)
	local wide = 2 * r * math.sin(math.rad(angle / STEPS / 2)) -- of one step
	for i = 1, STEPS do
		local u = (i - 0.5) / STEPS
		local high = 2.6 + 4 * u
		SgKit.after(RAISE * u, function()
			local p = frame:PointToWorldSpace(Fx.polar(angle * (u - 0.5), r))
			local g = SgKit.ground(p)
			local out = V(p.X - frame.X, 0, p.Z - frame.Z).Unit
			-- plumes of soil shot up and outwards, narrow and tall
			Fx.spray(
				ctx,
				CFrame.lookAt(g + UP * (0.3 + high * 0.2), g + UP * (0.3 + high * 0.2) + out),
				"smoke",
				c.DUST,
				24,
				{
					area = V(wide, high * 0.4, 0.8),
					spread = 9,
					normal = Enum.NormalId.Top,
					speed = { high * 2, high * 10 },
					drag = 7,
					life = { 0.4, 0.62 },
					sizeSeq = ns(0, 1.6, 0.25, 2.9 + u, 1, 3.6 + u),
					alphaSeq = ns(0, 0, 0.5, 0, 1, 1),
					colorSeq = earth,
					parallel = true,
					squash = -0.1,
					accel = out * 5 - UP * 5,
					emission = 0,
				}
			)
		end)
	end
	-- clods ride the edge of the curtain
	local at = 0
	SgKit.over(RAISE, function(u: number): boolean?
		at = 1 - (1 - u) ^ 2 -- it lingers on the left, where the curtain is highest
		return nil
	end)
	local function edge(): CFrame?
		local p = frame:PointToWorldSpace(Fx.polar(angle * (at - 0.5), r))
		local g = SgKit.ground(p) + UP * 0.5
		return CFrame.lookAt(g, g + V(p.X - frame.X, 0, p.Z - frame.Z).Unit + UP * (0.9 + 1.2 * at))
	end
	Fx.stream(ctx, edge, "debris", c.DUST, 150, RAISE + 0.04, {
		normal = Enum.NormalId.Front,
		area = V(2, 0.3, 0.6),
		spread = 14,
		speed = { 14, 26 },
		life = { 0.55, 0.8 },
		size = { 1.2, 0.8 },
		rot = { 0, 360 },
		rotSpeed = { -260, 260 },
		accel = V(0, -36, 0),
		emission = 0,
	})
	-- golden grit struck off the board shoots up through the earth: the curtain is seen at night too
	Fx.stream(
		ctx,
		function(): CFrame?
			local f = edge()
			return if f then CFrame.new(f.Position) else nil
		end,
		"spark",
		c.GOLD,
		190,
		RAISE + 0.04,
		{
			normal = Enum.NormalId.Top,
			area = V(3, 1.5, 0.6),
			spread = 8,
			speed = { 16, 46 },
			drag = 5,
			life = { 0.3, 0.55 },
			sizeSeq = ns(0, 1.2, 0.3, 2.6, 1, 0.4),
			alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
			colorSeq = Fx.cs(c.GOLD_PALE, c.GOLD, c.GOLD_DEEP, 0.3),
			parallel = true,
			squash = -0.5,
			accel = V(0, -16, 0),
		}
	)
end

pieces.shieldSweep_fall = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local feet = SgKit.ground(frame.Position)
	local low = CFrame.lookAt(feet + UP * 0.5, feet + UP * 0.5 + frame.LookVector)
	-- blades of grass mown off along the arc and blown on, low over the ground
	local n = 0
	Fx.stream(
		ctx,
		function(): CFrame?
			n += 1
			local p = SgKit.ground(frame:PointToWorldSpace(Fx.polar(angle * ((n * 0.618) % 1 - 0.5), r * 0.8)))
				+ UP * 0.6
			return CFrame.lookAt(p, p + (p - feet) * V(1, 0, 1) - frame.RightVector * 2 + UP)
		end,
		"leaf",
		c.LEAF,
		280,
		0.08,
		{
			normal = Enum.NormalId.Front,
			spread = 22,
			speed = { 7, 17 },
			drag = 1.6,
			life = { 0.6, 1 },
			sizeSeq = ns(0, 0.9, 0.3, 1.4, 1, 1),
			alphaSeq = ns(0, 0, 0.75, 0.1, 1, 1),
			colorSeq = Fx.cs(c.LEAF, c.LEAF, c.LEAF_DEEP, 0.4),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			accel = V(0, -9, 0),
			emission = 0,
		}
	)
	-- the ground laid flat along the arc
	local yaw = math.atan2(-frame.LookVector.X, -frame.LookVector.Z)
	SgKit.disc(feet, "slashBold", r * 1.05, c.ROCK, {
		seconds = 1.05,
		from = 0.95,
		fadeIn = 0.03,
		alpha = 0.1,
		hold = 0.6,
		tilt = CFrame.Angles(0, yaw + math.rad(90), 0),
	})
	SgKit.after(0.22, function()
		-- a low bank of dust where the thrown enemies land
		Fx.spray(ctx, low, "smoke", PALE, 14, {
			normal = Enum.NormalId.Front,
			yawSpread = angle / 2,
			speed = { r * 3.6, r * 4.6 },
			drag = 4,
			life = { 0.5, 0.85 },
			sizeSeq = ns(0, 0.6, 0.5, 2.4, 1, 3),
			alphaSeq = ns(0, 1, 0.3, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
	end)
end

return { pieces = pieces }
