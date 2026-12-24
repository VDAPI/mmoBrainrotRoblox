--!strict
-- Snarefield's pieces (Data/SkillFx/snarefield). The motion ("The compass"): one full low turn to the right, the right leg
-- drawing the ring (0.14-0.45) while the right hand lets the snares go all round (0.20-0.40); 0.45 (the hit) a dead stop.
-- The server lies five snares on the ring, one event each (0.06 s apart on the client). The snares are this file's own (not
-- the shared one), so a trigger takes away the nearest of that hunter.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Clock = require(script.Parent.Parent.Clock)
local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)
local SkillGeom = require(ReplicatedStorage.Shared.Logic.SkillGeom)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local AMBER = Color3.fromHex("#FFB640")
local IRON = Color3.fromHex("#5E4B38") -- old bronze: grey iron was lost on grey ground
local TOOTH = Color3.fromHex("#D8C9A4")
local PALE = c.HOT
local PUFF = c.DUST:Lerp(c.HOT, 0.25)
local EARTH = c.WOOD:Lerp(c.DUST, 0.35)
local CLOD = Color3.fromHex("#5A432C")
local LINK = 0.06 -- seconds between two snares' events (VfxController CHAIN_STEP)
local LYING = 1.75 -- radius of an open snare in the grass
local HELD = 1.5 -- seconds the jaws stay shut on the prey

-- Two half rings of iron with teeth on them, hinged on one line. `open` 0 = shut upright, 90 = lying flat.
type Jaws = { put: (at: CFrame, r: number, open: number, alpha: number, tall: number?) -> (), free: () -> () }
local function jaws(bars: number, teeth: number, thick: number): Jaws
	type Bit = { part: BasePart, s: number, u: number, tooth: boolean }
	local list: { Bit } = {}
	for _, s in { -1, 1 } do
		for i = 1, bars do
			table.insert(list, {
				part = Pool.part("Block", IRON, Vector3.one, Enum.Material.Metal, 0),
				s = s,
				u = (i - 0.5) / bars,
				tooth = false,
			})
		end
		for i = 1, teeth do
			table.insert(list, {
				part = Pool.part("Wedge", TOOTH, Vector3.one, Enum.Material.Metal, 0),
				s = s,
				u = (i - 0.5) / teeth,
				tooth = true,
			})
		end
	end
	local dead = false
	return {
		put = function(at, r, open, alpha, high)
			if dead then
				return
			end
			-- (`high`: how much taller than half its width a jaw is)
			local k = high or 1
			for _, bit in list do
				-- the half ring's own plane: x along the hinge, y out of it
				local plane = at * CFrame.Angles(math.rad(open) * bit.s, 0, 0)
				local a = bit.u * math.pi
				local out = V(math.cos(a), math.sin(a) * k, 0)
				local along = V(-math.sin(a), math.cos(a) * k, 0)
				local w = r * thick
				local part = bit.part
				if bit.tooth then
					local tall = r * 0.32
					part.Size = V(w * 0.7, tall, r * 0.17)
					-- the teeth look at the other jaw
					local p = plane:PointToWorldSpace(out * r * 0.97)
					local into = plane:VectorToWorldSpace(V(-out.X * 0.55, -out.Y * 0.55, -bit.s))
					part.CFrame = CFrame.lookAt(p, p + plane:VectorToWorldSpace(along), into)
						* CFrame.new(0, tall * 0.45, 0)
				else
					part.Size = V(w, w * 1.5, math.pi * r / bars * 1.12 * (if k > 1 then along.Magnitude else 1))
					local p = plane:PointToWorldSpace(out * r)
					part.CFrame = CFrame.lookAt(p, p + plane:VectorToWorldSpace(along), plane.LookVector)
				end
				part.Transparency = alpha
			end
		end,
		free = function()
			if dead then
				return
			end
			dead = true
			for _, bit in list do
				Pool.release(bit.part)
			end
		end,
	}
end

-- The field of a hunter's last cast: the five places, in the order they were let go.
type Field = { middle: Vector3, spots: { Vector3 }, ends: number }
local fields: { [string]: Field } = {}

local function keyOf(ctx: Fx.Ctx): string
	return tostring(ctx.data.c)
end

local function plan(ctx: Fx.Ctx, middle: Vector3): Field
	local root = SgKit.root(ctx.caster)
	local from = if root then root.Position else middle
	local r = (ctx.skill and tonumber(ctx.skill.ringRadius)) or 8
	local spots = {}
	local angle = SkillGeom.angle(from.X, from.Z, middle.X, middle.Z)
	for i, p in SkillGeom.ringPoints(middle.X, middle.Z, r, math.max(1, math.floor(ctx.waves + 0.5)), angle) do
		spots[i] = SgKit.ground(V(p.x, middle.Y, p.z))
	end
	return { middle = SgKit.ground(middle), spots = spots, ends = Clock.now() + 30 }
end

pieces.snarefield_compass = function(ctx: Fx.Ctx)
	local caster = ctx.caster
	local live = ctx.seconds
	local from = math.min(0.14, live * 0.3)
	local g = Fx.feetOf(ctx)
	local reach = 4.6
	local function foot(): Vector3?
		if Fx.cut(ctx) then
			return nil
		end
		local part = SgKit.partOf(caster, "RightFoot")
		if not part then
			return nil
		end
		local out = V(part.Position.X - g.X, 0, part.Position.Z - g.Z)
		return if out.Magnitude > 0.3 then g + out.Unit * reach + UP * 0.25 else nil
	end
	SgKit.after(from, function()
		-- the turf is scraped open where the foot has passed: an arc of dust, never a closed ring
		local first = foot()
		local base = if first then math.atan2(first.Z - g.Z, first.X - g.X) else 0
		local last, turned = base, 0
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", PUFF, {
			core = true,
			width = 0.1,
			width1 = 1.1,
			seconds = live - from + 0.16,
			hold = 0.55,
			alpha = 0.25,
			emission = 0.05,
			brightness = 1,
			segments = 24,
			path = {
				fn = function(u: number): Vector3?
					local p = foot()
					if not p then
						return if Fx.cut(ctx) then nil else g + V(math.cos(last), 0, math.sin(last)) * reach
					end
					local a = math.atan2(p.Z - g.Z, p.X - g.X)
					local step = (a - last + math.pi) % (math.pi * 2) - math.pi
					turned += step
					last = a
					-- (the last 130 degrees)
					local tail = math.clamp(turned, -2.3, 2.3)
					local b = a - tail * (1 - u)
					return g + V(math.cos(b), 0, math.sin(b)) * reach + UP * 0.25
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
		local function at(): CFrame?
			local p = foot()
			return if p then CFrame.new(p) else nil
		end
		Fx.stream(ctx, at, "smoke", PUFF, 130, live - from + 0.04, {
			spread = 60,
			speed = { 3, 9 },
			drag = 3,
			life = { 0.35, 0.6 },
			sizeSeq = ns(0, 1.2, 0.4, 3, 1, 3.8),
			alphaSeq = ns(0, 0.15, 0.4, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.stream(ctx, at, "leafOne", c.LEAF, 90, live - from, {
			spread = 45,
			speed = { 8, 18 },
			life = { 0.35, 0.7 },
			size = { 1.1, 0.8 },
			accel = V(0, -36, 0),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.1,
		})
	end)
end

pieces.snarefield_throw = function(ctx: Fx.Ctx)
	local aim = ctx.aim
	if not aim then
		return
	end
	local field = plan(ctx, aim)
	fields[keyOf(ctx)] = field
	local live = ctx.seconds
	local n = #field.spots
	local hand = Fx.follow(ctx, "r")
	for i, spot in field.spots do
		local leave = math.min(live - 0.05, live * (0.44 + 0.44 * (i - 1) / math.max(1, n - 1)))
		-- it lands when its own event lays it
		local land = live + (i - 1) * LINK
		SgKit.after(leave, function()
			local h = hand()
			if not h then
				return
			end
			local from = h.Position
			local time = land - leave
			local trap = jaws(3, if ctx.simple then 0 else 2, 0.16)
			local goal = spot + UP * 0.35
			local now = from
			local function course(t: number): Vector3
				local u = math.clamp(t / time, 0, 1)
				return from:Lerp(goal, u) + UP * 4.5 * 4 * u * (1 - u)
			end
			local function pose(_u: number, t: number): boolean?
				now = course(t)
				local u = math.clamp(t / time, 0, 1)
				trap.put(
					CFrame.new(now) * CFrame.Angles(math.sin(t * 9) * 0.5 * (1 - u), t * 13, 0),
					LYING * (0.55 + 0.45 * u),
					78,
					0
				)
				return nil
			end
			pose(0, 0)
			SgKit.over(time, pose, trap.free)
			-- the wire pays out behind it, and lets go of the hand at the stop
			SgKit.beam(from, now + UP, "trailSoft", PALE, {
				core = true,
				width = 0.14,
				width1 = 0.24,
				seconds = math.max(0.06, live - leave),
				hold = 0.9,
				alpha = 0.1,
				emission = 0.6,
				brightness = 1.2,
				follow = function(): (Vector3?, Vector3?)
					local p = hand()
					return if p then p.Position else nil, now + UP * 0.4
				end,
			})
		end)
	end
end

type Lying = { at: Vector3, stop: () -> (), ends: number }
local lying: { [string]: { Lying } } = {}

pieces.snarefield_lay = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local seconds = math.max(1, ctx.seconds)
	local trap = jaws(if ctx.simple then 3 else 5, if ctx.simple then 1 else 3, 0.13)
	local yaw = CFrame.Angles(0, SgKit.rng:NextNumber(0, math.pi), 0)
	local base = CFrame.new(g + UP * 0.22) * yaw
	-- the jaws fall open flat and spring a little
	SgKit.over(0.26, function(u: number)
		trap.put(base, LYING, 40 + 42 * (1 - math.cos(u * 14) * (1 - u) ^ 2), 0)
		return nil
	end, function()
		trap.put(base, LYING, 82, 0)
	end)
	-- (2026-12-24, Studio: a lying field was grey rings and nothing else) The trigger plate is amber in its bronze (plain, never Neon) and
	-- the taut wire runs on to the next snare for as long as this one lies there
	local bed = Pool.part("Cylinder", IRON, V(0.18, LYING * 1.05, LYING * 1.05), Enum.Material.Metal, 0)
	bed.CFrame = CFrame.new(g + UP * 0.16) * CFrame.Angles(0, 0, math.pi / 2)
	local plate = Pool.part("Cylinder", AMBER, V(0.2, LYING * 0.62, LYING * 0.62), Enum.Material.SmoothPlastic, 1)
	plate.CFrame = CFrame.new(g + UP * 0.2) * CFrame.Angles(0, 0, math.pi / 2)
	SgKit.tween(plate, 0.3, { Transparency = 0.1 })
	local kept = { bed, plate }
	local field = fields[keyOf(ctx)]
	local after = if field and #field.spots > 1
		then field.spots[(tonumber(ctx.data.n) or 1) % #field.spots + 1]
		else nil
	if after then
		local from, to = g + UP * 0.3, after + UP * 0.3
		local long = (to - from).Magnitude
		if long > LYING * 2 then
			local wire = Pool.part("Block", AMBER, V(0.09, 0.09, long - LYING * 2), Enum.Material.SmoothPlastic, 1)
			wire.CFrame = CFrame.lookAt((from + to) / 2, to)
			SgKit.after(0.8, function()
				-- (the struck wire fades into the one that stays)
				if wire.Parent then
					SgKit.tween(wire, 0.4, { Transparency = 0.45 })
				end
			end)
			table.insert(kept, wire)
		end
	end
	Fx.ring(ctx, g + UP * 0.4, "smoke", PUFF, 10, 14, {
		drag = 4,
		life = { 0.3, 0.5 },
		sizeSeq = ns(0, 0.9, 0.4, 2, 1, 2.6),
		alphaSeq = ns(0, 0.15, 0.4, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	Fx.pop(ctx, g + UP * 0.8, "star", PALE, 3.6, 0.12)
	local done = false
	local function stop()
		if done then
			return
		end
		done = true
		trap.free()
		for _, part in kept do
			SgKit.tween(part, 0.2, { Transparency = 1 })
			Pool.later(part, 0.25)
		end
	end
	SgKit.after(seconds, stop)
	local function glint()
		if done then
			return
		end
		Fx.pop(
			ctx,
			g + UP * 0.6 + V(SgKit.rng:NextNumber(-1, 1), 0, SgKit.rng:NextNumber(-1, 1)),
			"star",
			AMBER,
			1.8,
			0.35
		)
		SgKit.after(SgKit.rng:NextNumber(1.8, 3), glint)
	end
	SgKit.after(SgKit.rng:NextNumber(1, 2.4), glint)
	local id = ctx.data.c
	if type(id) ~= "string" or SgKit.preview() then
		return
	end
	local list = lying[id] or {}
	local now = Clock.now()
	for i = #list, 1, -1 do
		if list[i].ends <= now then
			table.remove(list, i)
		end
	end
	table.insert(list, { at = g, stop = stop, ends = now + seconds })
	lying[id] = list
end

-- Only the first snare's event of a cast draws what the whole field shares (a snare that grows back brings its number too,
-- but no new cast).
local function shared(ctx: Fx.Ctx): Field?
	local field = fields[keyOf(ctx)]
	if (tonumber(ctx.data.n) or 1) ~= 1 or not ctx.at or not field or field.ends < Clock.now() + 28 then
		return nil
	end
	return field
end

pieces.snarefield_wire = function(ctx: Fx.Ctx)
	local field = shared(ctx)
	if not field then
		return
	end
	local n = #field.spots
	if n < 2 then
		return
	end
	SgKit.after(LINK, function()
		local clock = 0
		SgKit.over(1.1, function(_u: number, t: number)
			clock = t
			return nil
		end)
		for i, a in field.spots do
			if ctx.simple and i % 2 == 0 then
				continue
			end
			local b = field.spots[i % n + 1]
			SgKit.after((i - 1) * 0.03, function()
				SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", AMBER, {
					core = true,
					width = 0.4,
					seconds = 1,
					hold = 0.45,
					alpha = 0,
					emission = 0.55,
					brightness = 1.2,
					path = {
						fn = function(u: number): Vector3?
							-- plucked: it hums, then sinks into the grass
							local hum = math.sin(clock * 90 + i) * 0.9 * math.max(0, 1 - clock / 0.5)
							return a:Lerp(b, u) + UP * (0.7 - 0.55 * math.min(1, clock) + hum * math.sin(math.pi * u))
						end,
						u0 = 0,
						u1 = 1,
						grow = 0.05,
					},
				})
			end)
		end
		-- the light runs round once
		Fx.stream(
			ctx,
			function(): CFrame?
				local u = math.clamp(clock / 0.24, 0, 0.999) * n
				local i = math.floor(u) + 1
				return CFrame.new(field.spots[i]:Lerp(field.spots[i % n + 1], u % 1) + UP * 0.8)
			end,
			"hitStar",
			PALE,
			90,
			0.26,
			{
				speed = { 0, 1 },
				life = { 0.08, 0.2 },
				size = { 3, 0.8 },
				rot = { 0, 360 },
				emission = 0.8,
			}
		)
	end)
	local reach = (field.spots[1] - field.middle).Magnitude + ctx.radius
	SgKit.disc(field.middle, "dustRing", reach, PUFF, {
		seconds = 0.7,
		from = 0.4,
		grow = 0.35,
		fadeIn = 0.02,
		alpha = 0.15,
		edge = true,
	})
end

pieces.snarefield_maw = function(ctx: Fx.Ctx)
	local field = shared(ctx)
	if not field then
		return
	end
	local r = (field.spots[1] - field.middle).Magnitude
	local look = Fx.look(ctx)
	local g = field.middle
	-- hinged across the shot: one half rises on the far side, one on the near side
	local base = CFrame.lookAt(g, g + (look + look:Cross(UP) * 0.35).Unit)
	local maw = jaws(if ctx.simple then 6 else 9, if ctx.simple then 4 else 7, 0.075)
	local SHUT, OVER = 0.13, 0.62
	local function open(t: number): number
		if t < SHUT then
			return 88 - 70 * (t / SHUT) ^ 2
		elseif t < 0.36 then
			local s = t - SHUT
			return 18 + 7 * math.abs(math.sin(s * 26)) * math.max(0, 1 - s / 0.2)
		end
		return 18 + 72 * ((t - 0.36) / (OVER - 0.36)) ^ 1.6
	end
	local clock = 0
	local function pose(_u: number, t: number): boolean?
		clock = t
		-- (never in the way: clear from the start, gone as it falls open)
		maw.put(base, r, open(t), if t < 0.3 then 0.12 else math.clamp(0.12 + (t - 0.3) / 0.3, 0.12, 1))
		return nil
	end
	pose(0, 0)
	SgKit.over(OVER, pose, maw.free)
	-- a hot edge along both halves
	for _, s in { -1, 1 } do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", AMBER, {
			core = true,
			width = 0.5,
			seconds = OVER - 0.12,
			hold = 0.6,
			alpha = 0.05,
			emission = 0.6,
			brightness = 1.25,
			segments = 24,
			path = {
				fn = function(u: number): Vector3?
					local a = math.rad(4 + 172 * u)
					local plane = base * CFrame.Angles(math.rad(open(clock)) * s, 0, 0)
					return plane:PointToWorldSpace(V(math.cos(a), math.sin(a), 0) * r * 1.05)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
	SgKit.after(SHUT, function()
		-- the clap high over the field: sparks along the teeth
		Fx.spray(ctx, CFrame.lookAt(g + UP * r * 0.8, g + UP * r * 0.8 + base.LookVector), "spark", AMBER, 40, {
			area = V(r * 1.5, 2, 1),
			spread = 180,
			speed = { 8, 30 },
			drag = 1,
			life = { 0.3, 0.7 },
			size = { 1.6, 0.3 },
			accel = V(0, -36, 0),
			parallel = true,
			squash = -1,
		})
		Fx.light(ctx, g + UP * 5, AMBER, r * 3, 2, 0.35)
	end)
end

pieces.snarefield_dust = function(ctx: Fx.Ctx)
	local field = shared(ctx)
	if not field then
		return
	end
	local g = field.middle
	local r = (field.spots[1] - g).Magnitude + ctx.radius * 0.6
	Fx.ring(ctx, g + UP * 0.7, "smoke", PUFF, 34, r * 3.3, {
		drag = 3,
		spread = 3,
		life = { 0.4, 0.65 },
		sizeSeq = ns(0, 1.4, 0.5, 3.2, 1, 4),
		alphaSeq = ns(0, 0.1, 0.5, 0.4, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	Fx.ring(ctx, g + UP * 0.5, "leafOne", c.LEAF, 34, r * 2.6, {
		drag = 2.4,
		spread = 22,
		speed = { r * 1.2, r * 3 },
		life = { 0.7, 1.3 },
		size = { 1.5, 1.1 },
		alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
		accel = V(0, -10, 0),
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0.1,
	})
	-- turf jumping along the whole ring as the jaws tear out of it
	Fx.stream(
		ctx,
		function(): CFrame?
			local a = SgKit.rng:NextNumber(0, math.pi * 2)
			return CFrame.new(SgKit.ground(g + V(math.cos(a), 0, math.sin(a)) * r * 0.8) + UP * 0.3)
		end,
		"debris",
		EARTH,
		260,
		0.14,
		{
			spread = 30,
			speed = { 12, 30 },
			life = { 0.45, 0.8 },
			size = { 1.5, 0.9 },
			accel = V(0, -50, 0),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0,
		}
	)
end

-- Who stepped in (the event names only the snare): the nearest monster within its reach, else the snare's own place.
local function preyAt(ctx: Fx.Ctx, g: Vector3): Vector3
	local monsters = workspace:FindFirstChild("Monsters")
	local best, near = g, ctx.radius + 1.5
	for _, one in if monsters then monsters:GetChildren() else {} do
		if one:IsA("Model") then
			local p = SgKit.centre(one)
			local d = SgKit.flat(p - g).Magnitude
			if d < near then
				best, near = SgKit.ground(p), d
			end
		end
	end
	return best
end

local SHUT = 0.08 -- seconds the jaws take to shut on the prey
local BITE_HIGH = 5.6 -- studs the jaws stand when shut

pieces.snarefield_snap = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = preyAt(ctx, SgKit.ground(at))
	SgKit.after(SHUT, function()
		-- iron on iron where the two jaws meet
		local top = g + UP * (BITE_HIGH - 0.6)
		Fx.pop(ctx, top, "hitStar", PALE, 6, 0.1, { zOffset = 3 })
		Fx.sparks(ctx, top, AMBER, 34, 46, { spread = 180, size = { 1.7, 0.3 }, life = { 0.25, 0.55 } })
		Fx.light(ctx, g + UP * 3, AMBER, 20, 2.2, 0.4)
	end)
end

pieces.snarefield_bite = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local list = lying[tostring(ctx.data.c)]
	if list then
		local best, near = nil, ctx.radius + 2
		for i, one in list do
			local d = SgKit.flat(one.at - g).Magnitude
			if d <= near then
				best, near = i, d
			end
		end
		if best then
			local one = table.remove(list, best) :: Lying
			one.stop()
		end
	end
	local prey = preyAt(ctx, g)
	local r = math.min(ctx.radius, 4)
	local high = BITE_HIGH / r
	-- one jaw behind the prey, one before it as the hunter sees them
	local look = Fx.look(ctx)
	local base = CFrame.lookAt(prey + UP * 0.1, prey + UP * 0.1 + (look + look:Cross(UP) * 0.35).Unit)
	local bite = jaws(if ctx.simple then 5 else 8, if ctx.simple then 3 else 6, 0.15)
	local clock = 0
	local function open(t: number): number
		if t < SHUT then
			return 86 - 66 * (t / SHUT) ^ 1.8
		end
		local s = t - SHUT
		return 20 + 9 * math.abs(math.sin(s * 34)) * math.max(0, 1 - s / 0.22)
	end
	local function pose(_u: number, t: number): boolean?
		clock = t
		-- it grows out of the little snare as it swings, wrenches at the prey, then sinks back into the ground
		local grown = 0.6 + 0.4 * math.min(1, t / SHUT)
		local tug = if t > SHUT then math.sin((t - SHUT) * 40) * 0.07 * math.max(0, 1 - t / 0.6) else 0
		bite.put(
			base * CFrame.Angles(0, 0, tug),
			r * grown,
			open(t),
			math.clamp((t - HELD + 0.3) / 0.3, if t > 0.6 then 0.25 else 0, 1),
			high
		)
		return nil
	end
	pose(0, 0)
	SgKit.over(HELD, pose, bite.free)
	for _, s in { -1, 1 } do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", AMBER, {
			core = true,
			width = 0.5,
			seconds = 0.55,
			hold = 0.4,
			alpha = 0.05,
			emission = 0.6,
			brightness = 1.25,
			segments = 24,
			path = {
				fn = function(u: number): Vector3?
					local a = math.rad(4 + 172 * u)
					local plane = base * CFrame.Angles(math.rad(open(clock)) * s, 0, 0)
					return plane:PointToWorldSpace(V(math.cos(a), math.sin(a) * high, 0) * r * 1.07)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
	-- clods of a stud torn out as they shut, turning over and falling back
	type Clod = { part: BasePart, way: Vector3, turn: Vector3 }
	local clods: { Clod } = {}
	local n = if ctx.simple then 5 else 10
	for i = 1, n do
		local a = math.pi * 2 * (i + SgKit.rng:NextNumber(-0.3, 0.3)) / n
		local size = SgKit.rng:NextNumber(0.8, 1.25)
		table.insert(clods, {
			part = Pool.part(
				"Wedge",
				if i % 2 == 0 then EARTH else CLOD,
				V(size, size, size * 1.2),
				Enum.Material.Ground,
				0
			),
			way = V(math.cos(a), 0, math.sin(a)) * SgKit.rng:NextNumber(6, 12) + UP * SgKit.rng:NextNumber(15, 24),
			turn = V(SgKit.rng:NextNumber(-9, 9), SgKit.rng:NextNumber(-9, 9), SgKit.rng:NextNumber(-9, 9)),
		})
	end
	local function fly(_u: number, t: number): boolean?
		for _, clod in clods do
			local p = prey + V(clod.way.X, 0, clod.way.Z).Unit * r * 0.8 + clod.way * t - UP * 26 * t * t
			clod.part.CFrame = CFrame.new(V(p.X, math.max(prey.Y - 0.2, p.Y), p.Z))
				* CFrame.Angles(
					clod.turn.X * math.min(t, 0.8),
					clod.turn.Y * math.min(t, 0.8),
					clod.turn.Z * math.min(t, 0.8)
				)
			clod.part.Transparency = math.clamp((t - 1.2) / 0.3, 0, 1)
		end
		return nil
	end
	SgKit.after(SHUT * 0.5, function()
		fly(0, 0)
		SgKit.over(1.5, fly, function()
			for _, clod in clods do
				Pool.release(clod.part)
			end
		end)
	end)
end

pieces.snarefield_wrench = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	SgKit.after(0.05, function()
		Fx.ring(ctx, g + UP * 0.6, "smoke", PUFF, 28, r * 6, {
			drag = 4,
			life = { 0.4, 0.7 },
			sizeSeq = ns(0, 1.3, 0.4, 3, 1, 4),
			alphaSeq = ns(0, 0.05, 0.4, 0.35, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.spray(ctx, g + UP * 0.4, "debris", EARTH, 26, {
			area = V(r * 1.4, 0.2, r * 1.4),
			dir = UP,
			spread = 30,
			speed = { 16, 34 },
			life = { 0.5, 0.85 },
			size = { 1.6, 1 },
			accel = V(0, -52, 0),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0,
		})
		Fx.spray(ctx, g + UP * 0.6, "leafOne", c.LEAF, 22, {
			area = V(r, 0.3, r),
			dir = UP,
			spread = 50,
			speed = { 8, 24 },
			drag = 2,
			life = { 0.8, 1.4 },
			size = { 1.4, 1 },
			alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
			accel = V(0, -14, 0),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0.1,
		})
		SgKit.disc(g, "cracks", r * 0.95, Color3.fromHex("#2C2418"), {
			seconds = 1.6,
			from = 0.4,
			grow = 0.06,
			fadeIn = 0.02,
			alpha = 0.15,
		})
	end)
	-- the two wires to its neighbours jerk up out of the grass
	local field = fields[keyOf(ctx)]
	if not field or ctx.simple then
		return
	end
	local n = #field.spots
	for i, spot in field.spots do
		if (spot - g).Magnitude < 2 and n > 2 then
			local clock = 0
			SgKit.over(0.5, function(_u: number, t: number)
				clock = t
				return nil
			end)
			for _, k in { i % n + 1, (i - 2) % n + 1 } do
				local other = field.spots[k]
				SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", AMBER, {
					core = true,
					width = 0.4,
					seconds = 0.45,
					hold = 0.4,
					emission = 0.55,
					brightness = 1.2,
					path = {
						fn = function(u: number): Vector3?
							local hum = math.sin(clock * 80) * 1.1 * math.max(0, 1 - clock / 0.4)
							return g:Lerp(other, u) + UP * (0.5 + hum * math.sin(math.pi * u))
						end,
						u0 = 0,
						u1 = 1,
						grow = 0,
					},
				})
			end
			-- a pulse runs down both wires from the sprung snare
			for _, k in { i % n + 1, (i - 2) % n + 1 } do
				local other = field.spots[k]
				SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", SgKit.WHITE:Lerp(PALE, 0.5), {
					core = true,
					width = 0.1,
					width1 = 0.75,
					seconds = 0.2,
					hold = 0.9,
					emission = 0.8,
					brightness = 1.3,
					follow = function(): (Vector3?, Vector3?)
						local u = math.clamp(clock / 0.2, 0, 1)
						return g:Lerp(other, math.max(0, u - 0.4)) + UP * 0.8,
							g:Lerp(other, math.max(0.03, u)) + UP * 0.8
					end,
				})
			end
			break
		end
	end
end

return { pieces = pieces }
