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
	-- four lines from the corners of the hole he leaves in the air, whole from where he started to his shoulder, needle
	-- sharp there
	local gone = 0
	SgKit.over(0.6, function(_u: number, t: number): boolean?
		gone = t
		return nil
	end)
	for _, x in { -1, 1 } do
		for _, y in { -0.7, 1 } do
			local start = frame:PointToWorldSpace(V(x * WIDE / 2, y * TALL / 2, 0.5))
			SgKit.beam(start, blow, "trailSoft", c.STEEL, {
				-- (the soft texture: torn air, brightest at his shoulder, gone toward the start)
				width = 1.5,
				width1 = 0.25,
				seconds = RUN + 0.26,
				hold = 0.4,
				alpha = 0.1,
				emission = 0.45,
				brightness = 1.2,
				follow = function(): (Vector3?, Vector3?)
					local far = math.clamp(0.35 + 0.65 * gone / RUN, 0, 1)
					-- the tail is drawn in after him once he has struck
					local near = 0.7 * math.clamp((gone - HIT) / 0.24, 0, 1)
					return start:Lerp(blow, near), start:Lerp(blow, far)
				end,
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
	local from = SgKit.ground(frame:PointToWorldSpace(V(1.7, 0, 0))) + UP * 0.16
	local to = SgKit.ground(frame:PointToWorldSpace(V(1.4, 0, 1 - long))) + UP * 0.16
	SgKit.beam(from, to, "shadowBody", c.ASH, {
		width = 1.9,
		width1 = 0.9,
		seconds = 1.5,
		hold = 0.6,
		alpha = 0.05,
		emission = 0,
		brightness = 1,
		path = {
			fn = function(u: number): Vector3?
				return from:Lerp(to, u)
			end,
			u0 = 0,
			u1 = 1,
			grow = RUN,
		},
	})
	-- grains of heat lie in it, then rise
	local far = 0
	SgKit.over(RUN, function(u: number): boolean?
		far = u
		return nil
	end)
	Fx.stream(
		ctx,
		function(): CFrame?
			return CFrame.new(from:Lerp(to, SgKit.rng:NextNumber(0, math.max(0.05, far))) + UP * 0.1)
		end,
		"glow",
		c.EMBER,
		90,
		0.55,
		{
			colorSeq = Fx.cs(c.SPARK, c.EMBER, c.FIRE_DEEP, 0.3),
			area = V(0.5, 0.1, 0.9),
			spread = 30,
			speed = { 0.2, 2.5 },
			life = { 0.35, 0.75 },
			sizeSeq = ns(0, 0.75, 0.6, 0.55, 1, 0),
			alphaSeq = ns(0, 0.05, 0.7, 0.2, 1, 1),
			accel = V(0, 2, 0),
			emission = 0.6,
		}
	)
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
		local nose = g + frame.LookVector * 2 + UP * 2.4
		-- the bow of a ship: two blades of torn air swept back over the ground from its nose
		for _, side in { -1, 1 } do
			SgKit.spike(
				nose,
				frame:VectorToWorldSpace(V(side * 0.7, -0.26, 0.75)),
				7,
				1.9,
				c.STEEL_DEEP:Lerp(c.STEEL, 0.5),
				{
					seconds = 0.26,
					hold = 0.35,
					grow = 0.05,
					alpha = 0.1,
					emission = 0.4,
				}
			)
			-- and the soil it throws up: one great puff to each side, up at once, long in the air
			local out = frame:VectorToWorldSpace(V(side, 0.42, -0.25))
			Fx.spray(ctx, CFrame.lookAt(g, g + out), "smoke", c.DUST, 20, {
				normal = Enum.NormalId.Front,
				area = V(1.4, 1, 1.4),
				spreadXY = Vector2.new(20, 20),
				speed = { 24, 84 },
				drag = 11,
				life = { 0.8, 1.2 },
				sizeSeq = ns(0, 2.6, 0.08, 4.4, 1, 6),
				alphaSeq = ns(0, 0, 0.45, 0.05, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -50, 50 },
				accel = V(0, -2, 0),
				emission = 0,
			})
		end
		Fx.spray(ctx, g + UP * 1.6 + frame.LookVector * 1.5, "debris", c.ROCK, 10, {
			dir = frame.LookVector + UP * 0.75,
			spread = 34,
			speed = { 20, 36 },
			life = { 0.6, 0.9 },
			sizeSeq = ns(0, 1.9, 1, 1.3), -- (a stone fills two thirds of its image)
			rot = { 0, 360 },
			rotSpeed = { -320, 320 },
			accel = V(0, -48, 0),
			emission = 0,
			exact = not ctx.simple,
		})
		SgKit.disc(g, "cracks", 5, c.ASH, { seconds = 1.2, from = 0.4, grow = 0.07, fadeIn = 0.02, alpha = 0.1 })
	end)
end

return { pieces = pieces }
