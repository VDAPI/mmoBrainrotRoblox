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

local STEPS = 3 -- of the curtain, right to left
local SWEEP = 0.16 -- seconds from side to side...
local PRE = 0.07 -- ...of which this much is over at the hit

pieces.shieldSweep_dig = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	Fx.beat(ctx, 0.14, function()
		Fx.dust(ctx, body * CFrame.new(2.6, -1.9, -2.4), c.DUST, 9, 1.5, {
			dir = body:VectorToWorldSpace(V(-0.5, 0.05, 1)),
			area = V(3, 0.3, 1.5),
			spread = 14,
			speed = { 8, 13 },
			life = { 0.16, 0.26 },
		})
	end)
end

pieces.shieldSweep_rim = function(ctx: Fx.Ctx)
	local at = (Fx.body(ctx) * CFrame.new(-0.3, 1, -2.2)).Position
	Fx.pop(ctx, at, "star", c.GOLD, 3.2, 0.08, { rot = { 20, 20 } })
	Fx.light(ctx, at, c.GOLD, 11, 1.5, 0.18)
end

pieces.shieldSweep_ramp = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local half = angle / 2 + 25
	local points = {}
	for i = 0, 4 do
		local u = i / 4
		points[i + 1] = Fx.polar(half * (2 * u - 1), r * 0.9, -1.8 + 5.4 * u ^ 1.3)
	end
	SgKit.strikePath(frame, points, SWEEP, {
		body = c.GOLD_DEEP,
		tail = c.DUST_DARK,
		edge = c.GOLD_PALE,
		edgeTail = c.GOLD,
		width = 1.7,
		edgeWidth = 0.35,
		life = 0.24,
		alpha = 0.2,
		emission = 0.35,
		pre = PRE,
		beams = 2,
		simple = ctx.simple,
	})
end

pieces.shieldSweep_curtain = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local earth = Fx.cs(c.DUST_DARK, c.DUST_DARK:Lerp(c.DUST, 0.6), c.DUST, 0.35)
	local wide = 2 * r * math.sin(math.rad(angle / STEPS / 2)) -- of one step
	for i = 1, STEPS do
		local u = (i - 0.5) / STEPS
		local high = 2 + 5 * u
		SgKit.after(math.max(0, SWEEP * u - PRE), function()
			local p = frame:PointToWorldSpace(Fx.polar(angle * (u - 0.5), r))
			local g = SgKit.ground(p)
			local out = V(p.X - frame.X, 0, p.Z - frame.Z).Unit
			-- plumes of soil shot up and outwards, narrow and tall
			Fx.spray(
				ctx,
				CFrame.lookAt(g + UP * (0.3 + high * 0.2), g + UP * (0.3 + high * 0.2) + out),
				"smoke",
				c.DUST,
				26,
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
	SgKit.over(SWEEP - PRE, function(u: number): boolean?
		at = 1 - (1 - u) ^ 2 -- it lingers on the left, where the curtain is highest
		return nil
	end)
	local function edge(): CFrame?
		local p = frame:PointToWorldSpace(Fx.polar(angle * (at - 0.5), r))
		local g = SgKit.ground(p) + UP * 0.5
		return CFrame.lookAt(g, g + V(p.X - frame.X, 0, p.Z - frame.Z).Unit + UP * (0.9 + 1.2 * at))
	end
	Fx.stream(ctx, edge, "debris", c.DUST, 170, SWEEP - PRE + 0.06, {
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
		260,
		SWEEP - PRE + 0.06,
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
	SgKit.after(0.3, function()
		-- a low bank of dust where the thrown enemies land
		Fx.spray(
			ctx,
			CFrame.lookAt(
				SgKit.ground(frame.Position) + UP * 0.6,
				SgKit.ground(frame.Position) + UP * 0.6 + frame.LookVector
			),
			"smoke",
			c.DUST,
			12,
			{
				normal = Enum.NormalId.Front,
				yawSpread = angle / 2,
				speed = { r * 3.6, r * 4.6 },
				drag = 4,
				life = { 0.5, 0.8 },
				sizeSeq = ns(0, 0.6, 0.5, 2, 1, 2.6),
				alphaSeq = ns(0, 1, 0.3, 0.55, 1, 1),
				rot = { 0, 360 },
				emission = 0,
			}
		)
	end)
end

return { pieces = pieces }
