--!strict
-- Charge's pieces (Data/SkillFx/charge). The motion: the push off and one long stride (the event at 0.15 puts the body at the
-- target), the left shoulder driven into it 0.15 s after the event, the weapon trailing low behind on the right.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local RUN = 0.13 -- seconds of the way
local HIT = 0.15 -- the blow after the event (Data: coreDelay, which holds back only the shake and the sound)
local WIDE, TALL = 3.8, 5.4 -- of the corridor's mouth

-- The way: a level frame at its start looking along it, its length, the point of the blow.
local function way(ctx: Fx.Ctx): (CFrame, number, Vector3)
	local body = Fx.body(ctx)
	local to = if typeof(ctx.data.p) == "Vector3" then ctx.data.p :: Vector3 else body.Position
	local from = if typeof(ctx.data.from) == "Vector3" then ctx.data.from :: Vector3 else to - Fx.look(ctx) * 10
	local along = V(to.X - from.X, 0, to.Z - from.Z)
	local long = along.Magnitude
	local dir = if long > 0.5 then along.Unit else Fx.look(ctx)
	local frame = CFrame.lookAt(from, from + dir)
	return frame, math.max(long, 2), to + dir * 1.6 + frame.RightVector * -0.6 + UP * 0.7
end

pieces.charge_push = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local g = SgKit.ground((body * CFrame.new(0.5, 0, 0.8)).Position) + UP * 0.4
	Fx.dust(ctx, g, c.DUST, 14, 2.2, {
		dir = -body.LookVector + UP * 0.35,
		spread = 26,
		speed = { 8, 20 },
		life = { 0.35, 0.6 },
	})
	Fx.spray(ctx, g, "debris", c.ROCK, 12, {
		dir = -body.LookVector + UP * 0.6,
		spread = 24,
		speed = { 12, 24 },
		life = { 0.4, 0.65 },
		size = { 0.9, 0.6 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = V(0, -44, 0),
		emission = 0,
	})
end

pieces.charge_corridor = function(ctx: Fx.Ctx)
	local frame, long, blow = way(ctx)
	-- four lines on the corners of the hole he leaves in the air; they snap shut on the shoulder
	for _, x in { -1, 1 } do
		for _, y in { -0.75, 1 } do
			local start = V(x * WIDE / 2, y * TALL / 2, 0.5)
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.STEEL_DEEP:Lerp(c.STEEL, 0.5), {
				core = true,
				width = 0.75,
				seconds = RUN + 0.34,
				emission = 0.35,
				brightness = 1.15,
				path = {
					fn = function(u: number): Vector3?
						local s = 1 - u ^ 3 * 0.85
						local p = frame:PointToWorldSpace(V(start.X * s, start.Y * s, start.Z - long * u))
						return p:Lerp(blow, u ^ 6)
					end,
					u0 = 0,
					u1 = 1,
					grow = RUN,
				},
				age = 0.05, -- (long at once: he is already under way)
				trail = 0.32,
				to = c.STEEL_DEEP,
				taper = 0.2,
			})
		end
	end
	-- wind torn along inside it
	local run = 0
	SgKit.over(RUN, function(u: number): boolean?
		run = u
		return nil
	end)
	Fx.stream(
		ctx,
		function(): CFrame?
			return frame * CFrame.new(0, 0.3, -long * run)
		end,
		"spark",
		c.STEEL,
		230,
		RUN,
		{
			normal = Enum.NormalId.Front,
			area = V(WIDE, TALL * 0.8, 2.5),
			spread = 2,
			speed = { 20, 44 },
			drag = 3,
			life = { 0.16, 0.3 },
			sizeSeq = ns(0, 1.2, 0.3, 2.4, 1, 0.4),
			alphaSeq = ns(0, 0.2, 0.5, 0.3, 1, 1),
			parallel = true,
			squash = -0.7,
			emission = 0.7,
		}
	)
	-- the wake: the ground is thrown aside on both sides as he passes
	for _, side in { -1, 1 } do
		Fx.stream(
			ctx,
			function(): CFrame?
				local p = SgKit.ground(frame:PointToWorldSpace(V(side * 1.2, 0, -long * run))) + UP * 0.5
				return CFrame.lookAt(p, p + frame:VectorToWorldSpace(V(side, 0.9, 0.35)))
			end,
			"smoke",
			c.DUST,
			230,
			RUN,
			{
				normal = Enum.NormalId.Front,
				area = V(2.6, 0.4, 0.4),
				spread = 12,
				speed = { 7, 20 },
				drag = 4,
				life = { 0.45, 0.8 },
				sizeSeq = ns(0, 1.3, 0.35, 3, 1, 4),
				alphaSeq = ns(0, 0, 0.55, 0.15, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -50, 50 },
				accel = V(0, -4, 0),
				emission = 0,
			}
		)
	end
end

pieces.charge_scrape = function(ctx: Fx.Ctx)
	local frame, long = way(ctx)
	-- the weapon drags its point behind him on the right
	SgKit.furrow(frame:PointToWorldSpace(V(1.7, 0, -1)), frame:PointToWorldSpace(V(1.5, 0, 0.8 - long)), c.EMBER, {
		pieces = 2,
		jag = 0.3,
		width = 0.6,
		run = RUN,
		seconds = 0.9,
		embers = 50,
		simple = ctx.simple,
	})
end

pieces.charge_ram = function(ctx: Fx.Ctx)
	local frame, _, blow = way(ctx)
	SgKit.after(HIT, function()
		Fx.pop(ctx, blow, "hitStar", c.STEEL, 6.5, 0.09)
		Fx.light(ctx, blow, c.HOT, 17, 2.1, 0.3)
		-- what the ram drove through flies on past the enemy
		Fx.spray(ctx, blow, "spark", c.SPARK, 24, {
			colorSeq = Fx.cs(c.HOT, c.SPARK, c.EMBER, 0.3),
			dir = frame.LookVector + UP * 0.15,
			spread = 24,
			speed = { 24, 54 },
			drag = 4,
			life = { 0.26, 0.46 },
			sizeSeq = ns(0, 1.3, 0.3, 2.6, 1, 0.4),
			alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
			parallel = true,
			squash = -0.5,
			accel = V(0, -20, 0),
		})
	end)
end

pieces.charge_bow = function(ctx: Fx.Ctx)
	local frame, _, blow = way(ctx)
	SgKit.after(HIT, function()
		local g = SgKit.ground(blow) + UP * 0.8
		-- a bow wave: two wings of soil roll off to the sides and ahead, higher than a man
		for _, side in { -1, 1 } do
			local out = frame:VectorToWorldSpace(V(side, 0, -0.55))
			Fx.spray(ctx, CFrame.lookAt(g, g + out), "smoke", c.DUST, 34, {
				normal = Enum.NormalId.Front,
				area = V(1.2, 1.2, 1),
				spreadXY = Vector2.new(24, 34),
				speed = { 16, 46 },
				drag = 5,
				life = { 0.5, 0.9 },
				sizeSeq = ns(0, 1.8, 0.3, 3.8, 1, 5),
				alphaSeq = ns(0, 0, 0.55, 0.1, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -60, 60 },
				accel = V(0, 2, 0),
				emission = 0,
			})
		end
		Fx.spray(ctx, g, "debris", c.ROCK, 20, {
			dir = frame.LookVector + UP * 0.7,
			spread = 42,
			speed = { 14, 32 },
			life = { 0.55, 0.85 },
			size = { 1.3, 0.8 },
			rot = { 0, 360 },
			rotSpeed = { -320, 320 },
			accel = V(0, -48, 0),
			emission = 0,
		})
		SgKit.disc(g, "dustRing", 8.5, c.DUST, { seconds = 0.7, from = 0.25, grow = 0.6, fadeIn = 0.02, alpha = 0.1 })
		SgKit.disc(g, "cracks", 5, c.ASH, { seconds = 1.4, from = 0.4, grow = 0.07, fadeIn = 0.02, alpha = 0.1 })
	end)
end

return { pieces = pieces }
