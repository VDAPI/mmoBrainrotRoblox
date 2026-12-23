--!strict
-- Hunter's Snare's pieces (Data/SkillFx/huntersSnare). The motion ("Lasso"): the free right hand swings the noose over the
-- shoulder (0.10), throws it (0.14), tears it back to the hip at 0.34 (the hit), drives the pull on (0.41); the rope gives at
-- 0.53. The lying loop is this file's own (not the shared snare: its jaws belong to the iron traps), so the trigger takes away
-- the nearest one of that hunter.

local Clock = require(script.Parent.Parent.Clock)
local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local LEAF = Color3.new(c.LEAF.R * 0.7, c.LEAF.G * 0.7, c.LEAF.B * 0.7) -- a leaf in the shade: the plain one glows at night

local ROPE = Color3.fromHex("#D9B273")
local ROPE_DEEP = Color3.fromHex("#96703E")
local AMBER = Color3.fromHex("#FFB640")
local BARK = Color3.fromHex("#6A4A2C")
local PUFF = c.DUST:Lerp(c.HOT, 0.3)
local THROW, LAND, GIVE = 0.14, 0.34, 0.53
local HOLD = 1.3 -- seconds the noose holds

-- A closed loop in two halves round a live centre; `at` gives the centre, the radius and the loop's two axes.
type Loop = () -> (Vector3?, number, Vector3, Vector3)
local function loop(at: Loop, seconds: number, color: Color3, width: number, hold: number)
	for i = 0, 1 do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, {
			core = true,
			width = width,
			seconds = seconds,
			hold = hold,
			emission = 0.1,
			brightness = 1.1,
			segments = 24,
			path = {
				fn = function(u: number): Vector3?
					local p, r, x, z = at()
					if not p then
						return nil
					end
					local a = (i + u) * math.pi
					return p + x * math.cos(a) * r + z * math.sin(a) * r
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
end

pieces.huntersSnare_lasso = function(ctx: Fx.Ctx)
	local caster, aim = ctx.caster, ctx.aim
	if not caster or not aim then
		return
	end
	local goal = SgKit.ground(aim) + UP * 0.25
	local full = ctx.radius
	local hand = Fx.follow(ctx, "r")
	local clock = 0
	local thrown: Vector3? = nil
	local live = GIVE + 0.12
	SgKit.over(live, function(_u: number, t: number)
		clock = t
		return nil
	end)
	local function noose(): (Vector3?, number, Vector3, Vector3)
		local root = SgKit.root(caster)
		if not root or Fx.cut(ctx) then
			return nil, 0, Vector3.xAxis, Vector3.zAxis
		end
		local over = root.Position + root.CFrame.RightVector * 1 + UP * 3.6
		-- it reels while it turns, flattens on the way and lies level
		local tilt, p, r
		if clock < THROW then
			tilt, p, r = 0.42, over, 1.6 + 1.1 * clock / THROW
		elseif clock < LAND then
			local u = (clock - THROW) / (LAND - THROW)
			local start = thrown or over
			thrown = start
			tilt = 0.42 * (1 - u)
			p = start:Lerp(goal, u) + UP * 3.4 * 4 * u * (1 - u)
			r = 2.7 + (full * 1.05 - 2.7) * u
		else
			-- torn tight against the pegs, a quiver, then lying slack
			local s = clock - LAND
			tilt, p = 0, goal
			r = full * (1.05 - 0.3 * math.min(1, s / 0.06)) + 0.25 * math.sin(s * 70) * math.max(0, 1 - s / 0.15)
		end
		local turn = clock * 26
		local n = V(math.cos(turn) * math.sin(tilt), math.cos(tilt), math.sin(turn) * math.sin(tilt))
		local x = n:Cross(Vector3.zAxis).Unit
		return p, r, x, x:Cross(n)
	end
	loop(noose, live, ROPE, 0.42, 0.85)
	-- the rope to the hand: it hangs in the air, snaps straight at the pull, and lets go of the loop
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", ROPE_DEEP:Lerp(ROPE, 0.5), {
		core = true,
		width = 0.32,
		seconds = live,
		hold = 0.9,
		emission = 0.1,
		brightness = 1.1,
		segments = 20,
		path = {
			fn = function(u: number): Vector3?
				local h = hand()
				local p, r = noose()
				if not h or not p then
					return nil
				end
				local away = h.Position - p
				local flat = V(away.X, 0, away.Z)
				local knot = if flat.Magnitude > r then p + flat.Unit * r else p
				if clock > GIVE then
					knot = knot:Lerp(h.Position, math.min(1, (clock - GIVE) / 0.1) * 0.95)
				end
				local sag = if clock < LAND then -1.6 else 0
				local hum = if clock > LAND and clock < GIVE then math.sin(clock * 130) * 0.18 else 0
				return h.Position:Lerp(knot, u) + UP * (sag + hum) * 4 * u * (1 - u)
			end,
			u0 = 0,
			u1 = 1,
			grow = 0,
		},
	})
	-- amber caught in the turning rope: one emitter running round it
	Fx.stream(
		ctx,
		function(): CFrame?
			local p, r, x, z = noose()
			local a = SgKit.rng:NextNumber(0, math.pi * 2)
			return if p then CFrame.new(p + x * math.cos(a) * r + z * math.sin(a) * r) else nil
		end,
		"spark",
		AMBER,
		130,
		LAND,
		{
			speed = { 0.5, 3 },
			life = { 0.16, 0.32 },
			size = { 0.9, 0.2 },
			accel = V(0, -8, 0),
		}
	)
	Fx.stream(ctx, hand, "leafOne", LEAF, 40, 0.2, {
		speed = { 2, 6 },
		drag = 2,
		life = { 0.4, 0.7 },
		size = { 0.9, 0.7 },
		rot = { 0, 360 },
		rotSpeed = { -240, 240 },
		accel = V(0, -8, 0),
		emission = 0.1,
	})
end

-- The loops lying on the ground per hunter: the trigger's event only says where one sprang.
type Lying = { at: Vector3, stop: () -> (), ends: number }
local lying: { [string]: { Lying } } = {}

pieces.huntersSnare_lay = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius * 0.75
	local seconds = math.max(1, ctx.seconds)
	Fx.ring(ctx, g + UP * 0.4, "smoke", PUFF, 20, 20, {
		drag = 4,
		life = { 0.35, 0.6 },
		sizeSeq = ns(0, 0.9, 0.4, 2.2, 1, 2.8),
		alphaSeq = ns(0, 0.15, 0.4, 0.45, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	Fx.sparks(ctx, g + UP * 0.5, AMBER, 14, 26, { dir = UP, spread = 70, size = { 0.8, 0.1 }, life = { 0.25, 0.45 } })
	Fx.light(ctx, g + UP * 1.5, AMBER, 12, 1.3, 0.3)
	local put = SgKit.disc(g, "ring", r * 1.12, ROPE, {
		-- (an image fades over the last third of its life: longer, and `stop` takes it away on time)
		seconds = seconds * 1.45,
		from = 1.3,
		grow = 0.05 / seconds,
		fadeIn = 0.02,
		alpha = 0.2,
	})
	local pegs: { BasePart } = {}
	for i = 1, if ctx.simple then 2 else 4 do
		local a = i * math.pi / 2 + math.pi / 4
		local out = V(math.cos(a), 0, math.sin(a))
		local foot = SgKit.ground(g + out * r)
		local peg = Pool.part("Cylinder", BARK, V(1.3, 0.3, 0.3), Enum.Material.Wood, 0)
		local rest = CFrame.lookAt(foot, foot + UP * 1.6 + out) * CFrame.Angles(0, math.pi / 2, 0)
		peg.CFrame = rest + UP * 1.4
		SgKit.over(0.05 + 0.02 * i, function(u: number)
			peg.CFrame = rest + UP * (0.35 + 1.4 * (1 - u))
			return nil
		end)
		pegs[i] = peg
	end
	local done = false
	local function stop()
		if done then
			return
		end
		done = true
		put()
		for _, peg in pegs do
			SgKit.tween(peg, 0.25, { Transparency = 1 })
			Pool.later(peg, 0.3)
		end
	end
	SgKit.after(seconds, stop)
	-- a glint runs over it now and then
	local function glint()
		if done then
			return
		end
		local a = SgKit.rng:NextNumber(0, math.pi * 2)
		Fx.pop(ctx, g + V(math.cos(a) * r, 0.5, math.sin(a) * r), "star", AMBER, 1.8, 0.35)
		SgKit.after(2, glint)
	end
	SgKit.after(1.2, glint)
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

pieces.huntersSnare_snap = function(ctx: Fx.Ctx)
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
	SgKit.after(0.07, function()
		Fx.pop(ctx, g + UP * 2, "hitStar", c.HOT, 6.5, 0.1)
		Fx.pop(ctx, g + UP * 2, "glow", AMBER, 7, 0.2, { emission = 0.4 })
		Fx.light(ctx, g + UP * 3, AMBER, 16, 1.8, 0.35)
	end)
end

-- Which side the sapling stands on, across the way from the hunter: always beside the prey, never in front of it.
local function across(ctx: Fx.Ctx, g: Vector3): Vector3
	local root = SgKit.root(ctx.caster)
	local way = if root then V(g.X - root.Position.X, 0, g.Z - root.Position.Z) else Vector3.zero
	return if way.Magnitude > 1 then way.Unit:Cross(UP) else Vector3.xAxis
end

pieces.huntersSnare_noose = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local full = ctx.radius
	local side = across(ctx, g)
	local clock = 0
	SgKit.over(HOLD + 0.1, function(_u: number, t: number)
		clock = t
		return nil
	end)
	local function tight(high: number, small: number, lean: number): Loop
		return function(): (Vector3?, number, Vector3, Vector3)
			local u = math.clamp(clock / 0.1, 0, 1)
			local k = 1 - (1 - u) * (1 - u)
			local tremble = math.sin(clock * 85) * 0.12 * math.max(0, 1 - clock / 0.5)
			-- it loosens and slips down at the end
			local slip = math.clamp((clock - HOLD + 0.35) / 0.35, 0, 1)
			local n = (UP + side * lean * k).Unit
			local x = n:Cross(Vector3.zAxis).Unit
			return g + UP * (0.25 + (high - 0.25) * k * (1 - 0.6 * slip)),
				full * (1 - k) + (small + tremble + slip * 0.9) * k,
				x,
				x:Cross(n)
		end
	end
	loop(tight(1.5, 1.15, 0.25), HOLD, ROPE, 0.5, 0.7)
	if ctx.simple then
		return
	end
	SgKit.after(0.03, function()
		loop(tight(3.3, 1.35, -0.3), HOLD - 0.05, ROPE, 0.42, 0.7)
	end)
	-- the end of the line, taut to the far peg
	local peg = SgKit.ground(g - side * full * 1.2) + UP * 0.5
	SgKit.beam(peg, g + UP * 1.5, "trailSoft", ROPE_DEEP, {
		core = true,
		width = 0.3,
		seconds = HOLD - 0.1,
		hold = 0.75,
		emission = 0.2,
		brightness = 1.1,
		follow = function(): (Vector3?, Vector3?)
			return peg, g + UP * (1.5 + math.sin(clock * 110) * 0.15 * math.max(0, 1 - clock / 0.4)) - side * 1.1
		end,
	})
end

pieces.huntersSnare_sapling = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local side = across(ctx, g)
	local base = SgKit.ground(g + side * (ctx.radius + 1))
	local clock = 0
	local live = HOLD + 0.35
	SgKit.over(live, function(_u: number, t: number)
		clock = t
		return nil
	end)
	-- 0 = bent down over the loop, 1 = upright; it shoots past and sways back
	local function spring(): number
		if clock < 0.11 then
			return (clock / 0.11) ^ 1.6 * 1.12
		end
		local s = clock - 0.11
		return 0.92 + 0.2 * math.cos(s * 17) * math.exp(-s * 4)
	end
	local function tip(): Vector3
		local a = math.rad(-8 + 88 * spring())
		return base + (-side * math.cos(a) + UP * math.sin(a)) * 10.5
	end
	local function bend(): Vector3
		return base + UP * 6 - side * 0.6
	end
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", BARK, {
		core = true,
		width = 0.85,
		width1 = 0.2,
		seconds = live,
		hold = 0.75,
		emission = 0,
		brightness = 1.2,
		segments = 20,
		path = {
			fn = function(u: number): Vector3?
				local m, t = bend(), tip()
				return base:Lerp(m, u):Lerp(m:Lerp(t, u), u)
			end,
			u0 = 0,
			u1 = 1,
			grow = 0,
		},
	})
	-- the rope from its tip to the noose
	SgKit.beam(Vector3.zero, UP, "trailSoft", ROPE, {
		core = true,
		width = 0.3,
		seconds = HOLD,
		hold = 0.75,
		emission = 0.1,
		brightness = 1.1,
		follow = function(): (Vector3?, Vector3?)
			return tip(), g + UP * math.min(3.3, 0.3 + clock * 30) + side * 1.2
		end,
	})
	-- its crown of leaves comes along and is shaken out
	Fx.stream(
		ctx,
		function(): CFrame?
			return CFrame.new(tip())
		end,
		"leafOne",
		LEAF,
		170,
		0.55,
		{
			area = V(2.6, 1.8, 2.6),
			spread = 180,
			speed = { 2, 8 },
			drag = 2,
			life = { 0.5, 1.1 },
			size = { 1.9, 1.4 },
			alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			accel = V(0, -8, 0),
			emission = 0.1,
		}
	)
end

pieces.huntersSnare_fray = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	Fx.ring(ctx, g + UP * 0.5, "smoke", PUFF, 32, ctx.radius * 7, {
		drag = 4,
		life = { 0.4, 0.7 },
		sizeSeq = ns(0, 1.4, 0.4, 3.4, 1, 4.4),
		alphaSeq = ns(0, 0, 0.4, 0.3, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	Fx.spray(ctx, g + UP * 0.4, "debris", BARK:Lerp(c.DUST, 0.35), 30, {
		area = V(ctx.radius, 0.2, ctx.radius),
		dir = UP,
		spread = 30,
		speed = { 16, 32 },
		drag = 1.2,
		life = { 0.5, 0.85 },
		size = { 1.6, 1 },
		alpha = { 0, 0.5 },
		accel = V(0, -52, 0),
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0,
	})
	SgKit.after(0.09, function()
		-- fibres off the tightening knot
		Fx.sparks(ctx, g + UP * 2.2, AMBER, 34, 55, { spread = 180, size = { 1.2, 0.2 }, life = { 0.3, 0.6 } })
	end)
	SgKit.after(0.35, function()
		Fx.spray(ctx, g + UP * 7, "leafOne", LEAF, 16, {
			area = V(9, 2, 9),
			dir = -UP,
			spread = 30,
			speed = { 1, 3 },
			accel = V(0, -5, 0),
			life = { 1, 1.5 },
			size = { 1.2, 0.9 },
			alphaSeq = ns(0, 1, 0.15, 0, 0.75, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
			emission = 0.1,
		})
	end)
end

return { pieces = pieces }
