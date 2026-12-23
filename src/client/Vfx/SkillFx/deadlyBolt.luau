--!strict
-- Deadly Bolt's pieces (Data/SkillFx/deadlyBolt). The motion: the crossbow goes up over the head like a headsman's axe
-- (0.24), sinks onto the target and hangs (0.37), the bolt leaves at 0.5, the stamp comes 0.17 s later (0.67).

local Clock = require(script.Parent.Parent.Clock)
local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local JUICE = Color3.fromHex("#B4FF5A")
local BLADE = Color3.fromHex("#3C7A1C")
local MURK = c.POISON_DEEP
local HAFT = Color3.fromHex("#26301C")
local PUFF = c.DUST:Lerp(c.VENOM, 0.12)
local HELD = 0.26 -- seconds the axe stays in the ground
local GONE = 0.12

-- The axe: a haft from its pivot along `along`, a blade flaring out toward `edge`. Set once a frame.
type Axe = {
	put: (pivot: Vector3, along: Vector3, edge: Vector3, scale: number, alpha: number, haft: number?) -> (),
	rim: (u: number) -> Vector3?,
	head: () -> CFrame?,
	free: () -> (),
}

local function axe(_simple: boolean): Axe
	local haft = Pool.part("Cylinder", HAFT, Vector3.one, Enum.Material.SmoothPlastic, 0)
	local neck = Pool.part("Block", BLADE, Vector3.one, Enum.Material.SmoothPlastic, 0)
	local horns = {
		Pool.part("Wedge", BLADE, Vector3.one, Enum.Material.SmoothPlastic, 0),
		Pool.part("Wedge", BLADE, Vector3.one, Enum.Material.SmoothPlastic, 0),
	}
	local poll = Pool.part("Wedge", MURK, Vector3.one, Enum.Material.SmoothPlastic, 0)
	local all: { BasePart } = { haft, neck, horns[1], horns[2], poll }
	local f: CFrame? = nil -- the middle of the head: look along the haft, up away from the edge
	local s = 1
	local dead = false
	return {
		put = function(pivot, along, edge, scale, alpha, shaft)
			if dead then
				return
			end
			s = scale
			local up = -edge
			local mid = pivot + along * 6 * s
			f = CFrame.lookAt(mid, mid + along, up)
			local frame = f :: CFrame
			haft.Size = V(7.2 * s, 0.42 * s, 0.42 * s)
			haft.CFrame = CFrame.lookAt(pivot + along * 3.4 * s, pivot + along * 9 * s, up)
				* CFrame.Angles(0, math.pi / 2, 0)
			neck.Size = V(0.32 * s, 3.4 * s, 1.5 * s)
			neck.CFrame = frame * CFrame.new(0, -1.7 * s, 0)
			for i, horn in horns do
				horn.Size = V(0.32 * s, 3.3 * s, 1.75 * s)
				-- (a wedge's right angle lies low at its back)
				horn.CFrame = frame
					* CFrame.Angles(0, if i == 1 then 0 else math.pi, 0)
					* CFrame.new(0, -1.75 * s, -(0.75 + 0.875) * s)
			end
			poll.Size = V(0.32 * s, 1.5 * s, 1.1 * s)
			poll.CFrame = frame * CFrame.Angles(0, 0, math.pi) * CFrame.new(0, -0.75 * s, 0)
			for _, part in all do
				part.Transparency = alpha
			end
			if shaft then
				haft.Transparency = shaft
				poll.Transparency = shaft
			end
		end,
		-- the curved edge, horn to horn
		rim = function(u)
			local frame = f
			if not frame or dead then
				return nil
			end
			local x = u * 2 - 1
			return frame:PointToWorldSpace(V(0, -(3.9 - 0.75 * x * x) * s, x * 2.6 * s))
		end,
		head = function()
			return if dead then nil else f
		end,
		free = function()
			if dead then
				return
			end
			dead = true
			for _, part in all do
				Pool.release(part)
			end
		end,
	}
end

-- `pose` first: the light is drawn from where the axe is now, not where the last frame left it.
local function edgeLight(a: Axe, seconds: number, width: number, pose: (u: number, t: number) -> boolean?)
	local started = Clock.now()
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", JUICE, {
		core = true,
		width = width,
		seconds = seconds,
		hold = 0.8,
		emission = 0.7,
		brightness = 1.3,
		path = {
			fn = function(u: number): Vector3?
				if u == 0 then
					pose(0, Clock.now() - started)
				end
				return a.rim(u)
			end,
			u0 = 0,
			u1 = 1,
			grow = 0,
		},
	})
end

-- The plane the axe swings in: across the shot, turned a little so that it shows from behind and from the side.
local function across(look: Vector3): Vector3
	return (look:Cross(UP).Unit - look * 0.25).Unit
end

pieces.deadlyBolt_raise = function(ctx: Fx.Ctx)
	local live = ctx.seconds
	local right = across(Fx.look(ctx))
	local hand = Fx.follow(ctx, "l")
	local tip = Fx.follow(ctx, "tip")
	Fx.stream(ctx, tip, "glow", c.VENOM, 60, live - 0.1, {
		normal = Enum.NormalId.Bottom,
		spread = 20,
		speed = { 1, 4 },
		life = { 0.3, 0.45 },
		size = { 0.8, 0.3 },
		alpha = { 0, 0.4 },
		accel = V(0, -34, 0),
		parallel = true,
		squash = -0.6,
		emission = 0.5,
	})
	SgKit.after(0.14, function()
		if Fx.cut(ctx) then
			return
		end
		local a = axe(ctx.simple)
		local function pose(_u: number, t: number): boolean?
			local h = hand()
			if not h then
				return false
			end
			-- shoots up with the weapon, then hangs there and leans back for the blow
			local g = math.clamp(t / 0.12, 0, 1)
			local tilt = math.rad(90 + 14 * math.clamp((t - 0.12) / 0.2, 0, 1))
			local along = -right * math.cos(tilt) + UP * math.sin(tilt)
			local edge = -right * math.sin(tilt) - UP * math.cos(tilt)
			a.put(h.Position - along * 1.2, along, edge, 0.25 + 0.5 * g, 0.75 - 0.55 * g)
			return nil
		end
		pose(0, 0)
		SgKit.over(live - 0.14, pose, a.free)
		edgeLight(a, live - 0.16, 0.45, pose)
		Fx.stream(ctx, a.head, "poisonBubble", c.VENOM, 50, live - 0.24, {
			area = V(1, 3, 3),
			spread = 180,
			speed = { 1, 4 },
			life = { 0.2, 0.35 },
			size = { 0.6, 1 },
			alpha = { 0.1, 0.8 },
			rot = { 0, 360 },
			emission = 0.4,
		})
	end)
end

pieces.deadlyBolt_stamp = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	Fx.light(ctx, at + UP * 2, c.VENOM, 12, 1.5, 0.2)
	Fx.spray(ctx, at + look, "glow", c.VENOM, 12, {
		dir = look + UP * 0.3,
		spread = 28,
		speed = { 14, 34 },
		life = { 0.2, 0.32 },
		size = { 0.9, 0.2 },
		alpha = { 0, 0.5 },
		accel = V(0, -30, 0),
		parallel = true,
		squash = -1,
		emission = 0.5,
	})
	SgKit.after(0.17, function()
		if not ctx.caster or not ctx.caster.Parent then
			return
		end
		local body = Fx.body(ctx)
		local foot = SgKit.ground((body * CFrame.new(-0.6, 0, -1.8)).Position)
		Fx.dust(ctx, foot + UP * 0.6, PUFF, 20, 2.4, {
			dir = body.LookVector + UP * 0.15,
			yawSpread = 100,
			spread = 6,
			speed = { 10, 24 },
		})
	end)
end

local function drop(a: Vector3, b: Vector3): (u: number) -> Vector3?
	return SgKit.arc(a, b, 1.6)
end

flights.deadlyBolt_flight = function(from, target, color, o)
	local function goal(): Vector3
		return if typeof(target) == "Vector3" then target else SgKit.centre(target :: Model)
	end
	local first = goal()
	local seconds = math.clamp((first - from).Magnitude / o.speed, 0.05, o.maxTime)
	local flat = V(first.X - from.X, 0, first.Z - from.Z)
	local ahead = if flat.Magnitude > 1e-3 then flat.Unit else -Vector3.zAxis
	local right = across(ahead)
	-- the axe goes ahead of the bolt and comes down with it
	local a = axe(o.simple)
	local function pose(_u: number, t: number): boolean?
		local u = math.clamp(t / seconds, 0, 1)
		local p = goal()
		local floor = SgKit.ground(p).Y
		-- over the target for most of the way, down in the last of it
		local go = 1 - (1 - math.min(1, u * 1.5)) ^ 2
		local fall = math.clamp((u - 0.3) / 0.7, 0, 1) ^ 2.2
		local angle = 106 - 104 * fall
		-- it bites, rings and stays
		local s = t - seconds
		if s > 0 then
			angle += 7 * math.sin(s * 60) * math.max(0, 1 - s / 0.14)
		end
		local r = math.rad(angle)
		local along = -right * math.cos(r) + UP * math.sin(r)
		local edge = -right * math.sin(r) - UP * math.cos(r)
		local scale = 0.75 + 0.62 * go
		local pivot = (from - UP):Lerp(V(p.X, floor + 3.75 * scale, p.Z) - ahead * 1.8 + right * 6 * scale, go)
		-- the haft is gone at once: what stays standing in the ground is the blade
		a.put(
			pivot,
			along,
			edge,
			scale,
			0.08 + 0.92 * math.clamp((s - HELD) / GONE, 0, 1),
			math.clamp(0.1 + 0.9 * s / 0.08, 0.1, 1)
		)
		return nil
	end
	pose(0, 0)
	SgKit.over(seconds + HELD + GONE, pose, a.free)
	edgeLight(a, seconds + HELD, 0.7, pose)
	-- both flanks of the blade lit too, so that it stands out of the grass once the edge is in the ground
	local started = Clock.now()
	for x = 0, if o.simple then -1 else 1 do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.VENOM, {
			core = true,
			width = 0.4,
			width1 = 0.2,
			seconds = seconds + HELD + 0.04,
			hold = 0.85,
			emission = 0.6,
			brightness = 1.25,
			follow = function(): (Vector3?, Vector3?)
				pose(0, Clock.now() - started)
				local f, p = a.head(), a.rim(x)
				return p, if f then f:PointToWorldSpace(V(0, 0, (x * 2 - 1) * 1)) else nil
			end,
		})
	end
	if not o.simple then
		SgKit.stream(a.head, "glow", c.VENOM, 90, seconds, {
			area = V(1, 3, 4),
			spread = 180,
			speed = { 0, 2 },
			life = { 0.16, 0.28 },
			size = { 1.6, 0.4 },
			alpha = { 0.3, 1 },
			locked = true,
			emission = 0.4,
		})
	end
	SgKit.arrowFlight(drop, {
		color = c.VENOM,
		size = 1.6,
		ride = function(at: SgKit.Follow, time: number, _tint: Color3, _size: number, simple: boolean)
			SgKit.stream(at, "glow", c.VENOM, 80, time, {
				speed = { 0, 1 },
				life = { 0.14, 0.22 },
				size = { 1.1, 0.2 },
				alpha = { 0.1, 0.9 },
				emission = 0.5,
				simple = simple,
			})
		end,
	})(from, target, color, o)
end

pieces.deadlyBolt_bite = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, SgKit.ground(at) + UP * 0.8 - Fx.look(ctx) * 2.2, "hitStar", JUICE, 5.5, 0.08)
	Fx.light(ctx, at + UP, c.VENOM, 20, 2, 0.45)
end

pieces.deadlyBolt_halves = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local g = SgKit.ground(at)
	-- the two halves part to both sides of the cut
	for _, s in { -1, 1 } do
		local out = (look:Cross(UP) * s * 0.9 - look * 0.25 * s).Unit
		Fx.spray(ctx, g + UP * 1.6 + out * 0.6, "glow", c.VENOM, 18, {
			colorSeq = Fx.cs(JUICE, c.VENOM, MURK, 0.35),
			dir = out + UP * 1.05,
			spread = 24,
			speed = { 12, 36 },
			drag = 0.8,
			life = { 0.45, 0.75 },
			size = { 1.5, 0.5 },
			alpha = { 0, 0.4 },
			accel = V(0, -56, 0),
			parallel = true,
			squash = -0.8,
			emission = 0.35,
		})
		Fx.spray(ctx, g + UP * 1.4 + out, "poisonBubble", JUICE, 8, {
			dir = out + UP * 0.8,
			spread = 40,
			speed = { 8, 24 },
			drag = 2,
			life = { 0.45, 0.8 },
			size = { 1.2, 1.9 },
			alphaSeq = ns(0, 0, 0.7, 0.2, 1, 1),
			accel = V(0, -26, 0),
			rot = { 0, 360 },
			emission = 0.35,
		})
		-- the half itself: a sheet four studs high curling over, its rim lit
		local function sheet(lift: number, width: number, tint: Color3, to: Color3, emission: number)
			SgKit.ribbon(
				SgKit.curve({
					g + UP * 0.4 + out * 2,
					g + out * (3.2 + lift * 0.3) + UP * (3.4 + lift),
					g + out * (5 + lift) + UP * (4.2 + lift),
					g + out * (6.6 + lift) + UP * 1.4,
				}),
				0.1,
				tint,
				{
					beams = 1,
					band = 0.08,
					width = width,
					life = 0.42,
					to = to,
					emission = emission,
					brightness = 1.15,
					pre = 0.04,
					head = 0.5,
					simple = ctx.simple,
				}
			)
		end
		if not ctx.simple then
			sheet(0, 2.6, c.VENOM:Lerp(BLADE, 0.4), MURK, 0.2)
		end
		sheet(0.7, 0.8, JUICE, c.VENOM, 0.6)
	end
end

pieces.deadlyBolt_gash = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local g = SgKit.ground(at)
	local right = across(look)
	-- the cut: open in the middle, closing to nothing at both ends, a dark green border round the light
	local function slit(width: number, tint: Color3, seconds: number, emission: number, up: number, half: number)
		for _, s in { -1, 1 } do
			SgKit.beam(g + UP * up, g + UP * up + right * s * half, "trailSoft", tint, {
				core = true,
				width = width,
				width1 = 0.03,
				seconds = seconds,
				hold = 0.4,
				emission = emission,
				brightness = 1.15,
			})
		end
	end
	if not ctx.simple then
		slit(1.9, Color3.fromHex("#17300C"), 1.6, 0, 0.12, 3.3)
	end
	slit(0.9, c.VENOM, 1.35, 0.5, 0.2, 2.6)
	SgKit.disc(g, "glow", 5.5, MURK, { seconds = 1.6, from = 0.4, grow = 0.08, fadeIn = 0.02, alpha = 0.25 })
	Fx.dust(ctx, g + UP * 0.7, PUFF, 24, 3, { spread = 80, dir = UP, speed = { 8, 22 } })
	Fx.spray(ctx, CFrame.lookAt(g + UP * 0.3, g + UP * 0.3 + look), "debris", c.WOOD:Lerp(c.DUST, 0.35), 24, {
		area = V(5, 0.2, 1),
		spread = 35,
		speed = { 14, 32 },
		life = { 0.5, 0.85 },
		size = { 1.5, 0.9 },
		accel = V(0, -52, 0),
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0,
	})
	SgKit.after(0.12, function()
		local along = CFrame.fromMatrix(g + UP * 0.4, right, UP)
		Fx.stream(
			ctx,
			function(): CFrame?
				return along
			end,
			"smoke",
			MURK:Lerp(c.VENOM, 0.35),
			26,
			1,
			{
				area = V(5, 0.2, 0.6),
				spread = 14,
				speed = { 2, 6 },
				life = { 0.6, 1 },
				size = { 1.6, 3.2 },
				alphaSeq = ns(0, 0.6, 0.2, 0.45, 1, 1),
				rot = { 0, 360 },
				accel = V(0, 3, 0),
				emission = 0.15,
			}
		)
		Fx.stream(
			ctx,
			function(): CFrame?
				return along
			end,
			"poisonBubble",
			JUICE,
			24,
			1.1,
			{
				area = V(5, 0.2, 0.6),
				spread = 12,
				speed = { 2, 5 },
				life = { 0.4, 0.8 },
				size = { 0.6, 1.1 },
				emission = 0.4,
			}
		)
	end)
end

return { pieces = pieces, flights = flights }
