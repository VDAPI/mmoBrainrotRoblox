--!strict
-- Meteor's pieces (Data/SkillFx/meteor). The motion: the hook is thrown up (0.23-0.31) and bites; he hangs on it (0.4-0.5);
-- at the hit (0.6) it breaks loose and he sits down with it; one more tug at 0.77. The rock lands ctx.seconds after the hit.

local Fx = require(script.Parent.Parent.SkillFxKit)
local MeshFx = require(script.Parent.Parent.MeshFx)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local rng = SgKit.rng

local SNAP = 0.2 -- seconds after the hit the last tug snaps the chain (the motion's 0.77)
local HUSH = 0.05 -- no sparks this long before the landing

type Slab = { foot: CFrame, tall: number, wide: number, late: number, parts: { BasePart } }

local function flame(color: Color3): ColorSequence
	return Fx.cs(color:Lerp(c.FIRE_HOT, 0.45), color, c.FIRE_DEEP, 0.35)
end

local function reach(ctx: Fx.Ctx): number
	return math.clamp(ctx.radius, 5, 16)
end

-- The rift: beyond the target, high, a little to the left, so that the rock comes down toward the mage in full view (a rock
-- from straight above is out of the camera's picture until the last moment).
local function rift(ctx: Fx.Ctx, g: Vector3): Vector3
	local look = Fx.look(ctx)
	return g + look * 25 - look:Cross(UP) * 10 + UP * 13.5
end

-- The chain: long, flattened links with a stroke 0.3 thick (two images of a link, one inside the other) on a dark ember line.
local function links(ends: () -> (Vector3?, Vector3?), seconds: number)
	SgKit.chain(ends, c.HEAT, { seconds = seconds, link = 1.5, gap = 2.5, core = c.EMBER, coreWidth = 0.22, hold = 1 })
	SgKit.beam(Vector3.zero, Vector3.zero, "ring", c.SPARK, {
		width = 1.15,
		wrap = 2.5,
		seconds = seconds,
		hold = 1,
		brightness = 1.3,
		emission = 0.7,
		follow = ends,
	})
end

pieces.meteor_hook = function(ctx: Fx.Ctx)
	local aim = ctx.aim
	if not aim then
		return
	end
	local tip = Fx.point(ctx, "tip")
	local live = ctx.seconds
	local sky = rift(ctx, SgKit.ground(aim))
	-- the weapon's head glows from the start
	Fx.stream(ctx, Fx.follow(ctx, "tip"), "fire", ctx.color, 70, live, {
		colorSeq = flame(ctx.color),
		area = Vector3.one * 0.5,
		speed = { 0, 2 },
		life = { 0.14, 0.26 },
		size = { 1.9, 0.6 },
		alpha = { 0.1, 0.9 },
		rot = { 0, 360 },
		emission = 0.55,
	})
	SgKit.after(0.23, function()
		if Fx.cut(ctx) then
			return
		end
		local born = 0
		SgKit.over(live, function(_u: number, t: number): boolean?
			born = t
			return nil
		end)
		links(function(): (Vector3?, Vector3?)
			local p = tip()
			if not p then
				return nil, nil
			end
			-- thrown up in 0.08 s; it shakes while he hangs on it
			local strain = math.clamp((born - 0.15) / 0.1, 0, 1) * 0.35
			local far = sky + UP * math.sin(born * 70) * strain
			return p, p:Lerp(far, math.clamp(born / 0.08, 0.02, 1))
		end, live - 0.23 + 0.04)
	end)
	SgKit.after(0.31, function()
		-- it bites: a wound in the sky, gravel out of it
		Fx.stream(
			ctx,
			function(): CFrame?
				return if Fx.cut(ctx) then nil else CFrame.new(sky)
			end,
			"fire",
			ctx.color,
			70,
			live - 0.31,
			{
				colorSeq = flame(ctx.color),
				shape = "sphere",
				area = V(7, 5, 7),
				speed = { 1, 5 },
				spread = 180,
				life = { 0.2, 0.4 },
				sizeSeq = ns(0, 1, 0.4, 3, 1, 0.6),
				alpha = { 0.15, 1 },
				rot = { 0, 360 },
				emission = 0.55,
			}
		)
		SgKit.standDisc(sky, "swirl", 6.5, c.HEAT, {
			seconds = live - 0.31,
			from = 0.1,
			grow = 0.7,
			hold = 1,
			roll = 5,
			alpha = 0.1,
			live = function(): boolean
				return not Fx.cut(ctx)
			end,
		})
		Fx.stream(
			ctx,
			function(): CFrame?
				return if Fx.cut(ctx) then nil else CFrame.new(aim + UP * 13)
			end,
			"debris",
			c.ROCK,
			46,
			live - 0.36,
			{
				area = V(12, 1, 12),
				dir = -UP,
				spread = 6,
				speed = { 26, 36 },
				life = { 0.3, 0.42 },
				size = { 0.9, 0.7 },
				rot = { 0, 360 },
				rotSpeed = { -300, 300 },
				emission = 0,
			}
		)
	end)
end

pieces.meteor_fall = function(ctx: Fx.Ctx)
	local g = SgKit.ground(ctx.at or Vector3.zero)
	local r = reach(ctx)
	local fall = math.max(0.15, ctx.seconds)
	local from = rift(ctx, g)
	local wide = math.clamp(r * 0.68, 4, 8) -- the rock's diameter
	local to = g + UP * wide * 0.2
	local along = (to - from).Unit
	local done = false
	local u = 0
	-- it tears itself loose slowly, then nothing holds it
	local function spot(): Vector3
		return from:Lerp(to, u * (0.3 + 0.7 * u * u)) + UP * 1.5 * math.sin(u * math.pi)
	end
	local function at(): CFrame?
		return if done then nil else CFrame.lookAt(spot(), spot() + along)
	end
	local rock = MeshFx.take("fx_meteor", CFrame.new(from), wide / 2, c.ASH)
		or Pool.part("Ball", c.ASH, Vector3.one * wide, Enum.Material.Basalt, 0)
	local tumble = CFrame.Angles(rng:NextNumber(0, 6), rng:NextNumber(0, 6), 0)
	SgKit.over(fall, function(k: number, t: number): boolean?
		u = k
		MeshFx.place(rock, CFrame.new(spot()) * tumble * CFrame.Angles(t * 5, 0, t * 2))
		return nil
	end, function()
		done = true
		Pool.release(rock)
	end)
	local burn = fall - (if fall > 0.4 then HUSH else 0)
	-- its burning face
	Fx.stream(
		ctx,
		function(): CFrame?
			local f = at()
			return if f then f * CFrame.new(0, 0, -wide * 0.2) else nil
		end,
		"fire",
		ctx.color,
		130,
		fall,
		{
			colorSeq = flame(ctx.color),
			shape = "sphere",
			surface = true,
			area = Vector3.one * wide * 1.02,
			speed = { 0, 1.5 },
			life = { 0.12, 0.22 },
			size = { wide * 0.42, wide * 0.2 },
			alpha = { 0.1, 0.95 },
			rot = { 0, 360 },
			locked = true,
			emission = 0.6,
		}
	)
	-- glowing cracks across the face that comes at you
	SgKit.standDisc(
		function(): Vector3?
			local f = at()
			return if f then f.Position + along * wide * 0.54 else nil
		end,
		"cracks",
		wide * 0.52,
		c.HEAT,
		{
			seconds = fall,
			normal = -along,
			roll = 2.5,
			alpha = 0,
			hold = 1,
		}
	)
	-- the tail
	Fx.stream(ctx, at, "fire", ctx.color, 190, burn, {
		colorSeq = flame(ctx.color),
		area = Vector3.one * wide * 0.55,
		speed = { 1, 4 },
		life = { 0.35, 0.7 },
		sizeSeq = ns(0, wide * 0.8, 0.4, wide * 0.6, 1, wide * 0.12),
		alphaSeq = ns(0, 0.15, 0.6, 0.4, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -120, 120 },
		emission = 0.5,
	})
	Fx.stream(ctx, at, "smoke", c.SMOKE, 60, burn, {
		area = Vector3.one * wide * 0.5,
		speed = { 0.5, 2 },
		life = { 0.8, 1.3 },
		sizeSeq = ns(0, wide * 0.5, 1, wide * 1.1),
		alphaSeq = ns(0, 0.8, 0.25, 0.4, 1, 1),
		rot = { 0, 360 },
		emission = 0,
		zOffset = -2,
	})
	Fx.stream(ctx, at, "spark", c.HEAT, 60, burn, {
		area = Vector3.one * wide * 0.7,
		dir = -along,
		spread = 30,
		speed = { 6, 18 },
		life = { 0.4, 0.8 },
		size = { 2, 0.4 },
		accel = V(0, -20, 0),
		parallel = true,
	})
	-- its shadow, and the light it brings
	SgKit.disc(g, "glow", r * 0.85, c.ASH, {
		seconds = fall,
		from = 0.15,
		grow = 1,
		fadeIn = fall * 0.5,
		alpha = 0.25,
		hold = 1,
	})
	SgKit.after(fall * 0.45, function()
		Fx.light(ctx, g + UP * 7, ctx.color, r * 2.6, 1.8, fall * 0.55)
	end)
	-- the rift closes behind it
	SgKit.standDisc(from, "swirl", 7, c.HEAT, {
		seconds = math.min(0.5, fall),
		from = 1,
		roll = 7,
		alpha = 0.05,
		hold = 0.2,
		to = c.FIRE_DEEP,
	})
	Fx.pop(ctx, from, "rays", c.HOT, 18, 0.12)
	-- still on the chain: he drags it down until it snaps
	local tip = Fx.point(ctx, "tip")
	links(function(): (Vector3?, Vector3?)
		local p = tip()
		if not p or done then
			return nil, nil
		end
		return p, spot()
	end, math.min(SNAP, fall * 0.5))
end

pieces.meteor_flash = function(ctx: Fx.Ctx)
	local g, r = SgKit.ground(ctx.at or Vector3.zero), reach(ctx)
	Fx.pop(ctx, g + UP * 2, "rays", c.HOT, r * 2.6, 0.1)
	Fx.pop(ctx, g + UP * 1.5, "glow", c.HEAT, r * 2.4, 0.16, { emission = 0.6 })
	Fx.light(ctx, g + UP * 5, ctx.color, r * 3.6, 3, 0.8)
end

pieces.meteor_crater = function(ctx: Fx.Ctx)
	local g, r = SgKit.ground(ctx.at or Vector3.zero), reach(ctx)
	SgKit.disc(g, "cracks", r, c.HOT, {
		seconds = 2.4,
		from = 0.3,
		grow = 0.05,
		fadeIn = 0.02,
		alpha = 0.05,
		hold = 0.35,
		to = c.FIRE_DEEP,
	})
	-- ten slabs of the ground heave outwards round the hole, one by one sink back
	local slabs: { Slab } = {}
	local n = if ctx.simple then 6 else 10
	for i = 1, n do
		local a = (i + rng:NextNumber(-0.2, 0.2)) / n * math.pi * 2
		local out = V(math.cos(a), 0, math.sin(a))
		local foot = SgKit.ground(g + out * r * rng:NextNumber(0.46, 0.56))
		local tint = c.ROCK:Lerp(c.DUST, rng:NextNumber(0, 0.4))
		local s = rng:NextNumber(0.75, 1.3)
		slabs[i] = {
			foot = CFrame.lookAt(foot, foot + out) * CFrame.Angles(0, rng:NextNumber(-0.35, 0.35), 0),
			tall = r * 0.44 * s,
			wide = r * 0.36 * rng:NextNumber(0.8, 1.15),
			late = rng:NextNumber(0, 0.03),
			parts = {
				Pool.part("Wedge", tint, Vector3.one, Enum.Material.Slate, 0),
				Pool.part("Wedge", tint:Lerp(c.ASH, 0.3), Vector3.one, Enum.Material.Slate, 0),
			},
		}
	end
	local function put(t: number)
		for i, s in slabs do
			local life = t - s.late
			local rise = math.clamp(life / 0.1, 0, 1)
			local down = math.clamp((life - 0.85 - i * 0.03) / 0.45, 0, 1)
			local up = rise * (1 + 0.5 * (1 - rise)) - down * down * 1.25
			local lean = 15 + 30 * rise + 5 * math.sin(i * 2.1)
			local f = s.foot * CFrame.Angles(math.rad(-lean), 0, 0) * CFrame.new(0, s.tall * (up - 1.05), 0)
			local split = 0.6 + 0.14 * math.sin(i * 1.7)
			for k, part in s.parts do
				local side = if k == 1 then 1 else -1
				local w = s.wide * (if k == 1 then split else 1 - split)
				part.Size = V(1.2, s.tall, w)
				part.CFrame = f * CFrame.new(side * w / 2, s.tall / 2, 0) * CFrame.Angles(0, -side * math.pi / 2, 0)
			end
		end
	end
	put(0)
	SgKit.over(1.65, function(_u: number, t: number): boolean?
		put(t)
		return nil
	end, function()
		for _, s in slabs do
			for _, part in s.parts do
				Pool.release(part)
			end
		end
	end)
	Fx.spray(ctx, g + UP * 0.8, "debris", c.ROCK, 34, {
		area = V(r * 0.7, 0.4, r * 0.7),
		spread = 48,
		speed = { 24, 52 },
		accel = V(0, -64, 0),
		life = { 0.8, 1.5 },
		size = { 2, 1.1 },
		rot = { 0, 360 },
		rotSpeed = { -340, 340 },
		emission = 0,
	})
	-- a low wall of dust to the true edge (drag 4: about speed x 0.24)
	Fx.ring(ctx, g + UP * 0.9, "smoke", c.DUST, 34, r * 4, {
		drag = 4,
		spread = 5,
		speed = { r * 3.3, r * 4.1 },
		life = { 0.7, 1.2 },
		sizeSeq = ns(0, r * 0.2, 0.4, r * 0.46, 1, r * 0.6),
		alphaSeq = ns(0, 0, 0.4, 0.25, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -40, 40 },
		emission = 0,
	})
	Fx.ring(ctx, g + UP * 0.7, "fire", ctx.color, 32, r * 3.9, {
		colorSeq = flame(ctx.color),
		drag = 3,
		spread = 3,
		speed = { r * 3.6, r * 4 },
		life = { 0.32, 0.4 },
		sizeSeq = ns(0, 1.2, 0.5, 2.9, 1, 0.8),
		alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
		rot = { -20, 20 },
		emission = 0.5,
	})
end

pieces.meteor_geyser = function(ctx: Fx.Ctx)
	local g, r = SgKit.ground(ctx.at or Vector3.zero), reach(ctx)
	Fx.spray(ctx, g + UP * 0.5, "fire", ctx.color, 44, {
		colorSeq = flame(ctx.color),
		area = V(r * 0.45, 0.5, r * 0.45),
		spread = 11,
		speed = { r * 2.4, r * 6.4 },
		drag = 4,
		life = { 0.5, 0.95 },
		sizeSeq = ns(0, r * 0.22, 0.35, r * 0.5, 1, r * 0.14),
		alphaSeq = ns(0, 0.05, 0.6, 0.3, 1, 1),
		rot = { -25, 25 },
		rotSpeed = { -60, 60 },
		emission = 0.55,
	})
	Fx.smoke(ctx, CFrame.new(g + UP * 1.5), c.SMOKE, 18, r * 0.42, {
		area = V(r * 0.7, 1, r * 0.7),
		spread = 22,
		speed = { r * 1.4, r * 4.2 },
		drag = 3.5,
		alphaSeq = ns(0, 1, 0.15, 0.25, 0.5, 0.4, 1, 1),
		life = { 0.9, 1.6 },
		zOffset = -1,
	})
	-- burning lumps thrown over the edge and falling
	Fx.spray(ctx, g + UP, "spark", c.HEAT, 46, {
		spread = 55,
		speed = { 34, 66 },
		drag = 0.8,
		life = { 0.8, 1.5 },
		size = { 2.6, 0.6 },
		accel = V(0, -62, 0),
		parallel = true,
		squash = -0.5,
	})
end

pieces.meteor_smoulder = function(ctx: Fx.Ctx)
	local g, r = SgKit.ground(ctx.at or Vector3.zero), reach(ctx)
	SgKit.after(0.35, function()
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.5), "fire", ctx.color, 60, 1.4, {
			colorSeq = flame(ctx.color),
			shape = "cylinder",
			area = V(r * 1.1, 0.2, r * 1.1),
			speed = { 1, 4 },
			spread = 8,
			life = { 0.35, 0.6 },
			sizeSeq = ns(0, 0.8, 0.3, 2.3, 1, 0.3),
			alpha = { 0.15, 1 },
			rot = { -20, 20 },
			emission = 0.5,
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP), "smoke", c.SMOKE, 14, 1.3, {
			area = V(r * 0.5, 0.5, r * 0.5),
			speed = { 3, 6 },
			spread = 12,
			accel = V(0, 2, 0),
			life = { 0.9, 1.4 },
			sizeSeq = ns(0, r * 0.2, 1, r * 0.5),
			alphaSeq = ns(0, 0.8, 0.3, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.embers(ctx, g + UP, c.HEAT, 26, r * 1.3, { size = { 1, 0.1 }, speed = { 2, 8 }, life = { 0.9, 1.7 } })
	end)
end

return { pieces = pieces }
