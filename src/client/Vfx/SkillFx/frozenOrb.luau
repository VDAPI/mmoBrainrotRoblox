--!strict
-- Frozen Orb's pieces (Data/SkillFx/frozenOrb). The motion: the ball lifted in the left palm (0.06), swung out behind
-- (0.22), laid on the ice ahead of the right foot at the release (0.38), the hand running on along its line.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local R = 1.8 -- the ball
local LUMP = c.ICE:Lerp(c.ICE_WHITE, 0.25)

-- The rolling ball. The server only says where each wave strikes; the ball rolls through those points without a stop: made by
-- the first wave, put right by the later ones, gone when they stop coming.
type Roll = {
	at: Vector3, -- on the ground
	dir: Vector3,
	dist: number,
	base: Vector3,
	since: number,
	t: number,
	off: Vector3,
	first: Vector3,
	gone: boolean,
}
local rolls: { [any]: Roll } = setmetatable({}, { __mode = "k" }) :: any

local function flat(v: Vector3): Vector3
	return V(v.X, 0, v.Z)
end

local function times(ctx: Fx.Ctx): (number, number)
	local n = tonumber(ctx.skill.hits) or 8
	return n, tonumber(ctx.skill.interval) or 0.5
end

local function rollOf(ctx: Fx.Ctx): Roll?
	local at = ctx.at
	if not at then
		return nil
	end
	local key: any = ctx.caster or rolls
	local old = rolls[key]
	local g = SgKit.ground(at)
	if ctx.wave > 1 then
		if old and not old.gone then
			local way = flat(g - old.first)
			if way.Magnitude > 1 then
				old.dir = way.Unit
			end
			old.off = flat(old.at - g)
			old.base = g
			old.since = old.t
		end
		return old
	end
	if old then
		old.gone = true
	end
	local waves, interval = times(ctx)
	local speed = (tonumber(ctx.skill.travel) or 16) / waves / interval
	local root = SgKit.root(ctx.caster)
	local out = if root then flat(g - root.Position) else Vector3.zero
	local roll: Roll = {
		at = g,
		dir = if out.Magnitude > 0.5 then out.Unit else Fx.look(ctx),
		dist = 0,
		base = g,
		since = 0,
		t = 0,
		off = Vector3.zero,
		first = g,
		gone = false,
	}
	rolls[key] = roll
	SgKit.over((waves - 1) * interval + 0.05, function(_u: number, t: number): boolean?
		local dt = t - roll.t
		roll.t = t
		local since = t - roll.since
		if roll.gone or since > interval * 1.8 then
			return false
		end
		roll.dist += speed * dt
		local p = roll.base + roll.dir * speed * since + roll.off * math.max(0, 1 - since / 0.25)
		local q = SgKit.ground(p + UP * 3)
		roll.at = V(p.X, roll.at.Y + (q.Y - roll.at.Y) * math.min(1, dt * 14), p.Z)
		return nil
	end, function()
		roll.gone = true
	end)
	return roll
end

-- The spikes, in the ball's own frame (it rolls round its X axis); uneven, so the roll shows.
local SPIKES = {
	V(0.25, 1, 0.1),
	V(-0.3, 0.35, -1),
	V(0.35, -0.5, -0.85),
	V(-0.2, -1, 0.2),
	V(0.3, -0.35, 0.95),
}

pieces.frozenOrb_palm = function(ctx: Fx.Ctx)
	local hand = Fx.follow(ctx, "l")
	SgKit.after(0.05, function()
		Fx.stream(ctx, hand, "debris", LUMP, 60, ctx.seconds - 0.05, {
			area = Vector3.one * 0.8,
			speed = { 0, 0.3 },
			life = { 0.12, 0.2 },
			size = { 1.5, 1.1 },
			alpha = { 0, 0.6 },
			rot = { 0, 360 },
			locked = true,
			emission = 0.35,
		})
		-- an arc of rime behind the swing
		Fx.stream(ctx, hand, "smoke", c.MIST, 60, ctx.seconds - 0.05, {
			speed = { 0, 0.6 },
			life = { 0.25, 0.4 },
			size = { 1.1, 2.2 },
			alpha = { 0.45, 1 },
			rot = { 0, 360 },
			emission = 0.25,
		})
		Fx.stream(ctx, hand, "snowflake", c.ICE_WHITE, 30, ctx.seconds - 0.05, {
			speed = { 0.5, 2 },
			accel = V(0, -6, 0),
			life = { 0.3, 0.5 },
			size = { 0.8, 0.3 },
			alpha = { 0.05, 0.9 },
			rot = { 0, 360 },
			emission = 0.6,
		})
	end)
end

pieces.frozenOrb_touch = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	Fx.pop(ctx, g + UP * R, "hitStar", c.ICE_WHITE, 5.5, 0.07)
	Fx.light(ctx, g + UP * 3, ctx.color, 15, 1.6, 0.4)
end

pieces.frozenOrb_ball = function(ctx: Fx.Ctx)
	local roll = rollOf(ctx)
	if not roll then
		return
	end
	local waves, interval = times(ctx)
	local all = (waves - 1) * interval
	local function centre(): CFrame?
		return if roll.gone then nil else CFrame.new(roll.at + UP * R)
	end
	-- its body: one faceted block of ice, whole on every graphics level; a new face of it comes up as it rolls. A darker
	-- one a little behind gives it an edge and a shadow side.
	local full = 100 / SgKit.amount(100, ctx.simple) -- (the level thins emitters out: here it would leave gaps)
	for i, layer in
		{
			{ size = R * 3.5, color = c.ICE_DEEP, z = -0.6, rate = 14, life = 0.3 },
			{ size = R * 2.95, color = c.ICE:Lerp(c.ICE_WHITE, 0.4), z = 1, rate = 9, life = 0.34 },
		}
	do
		Fx.stream(ctx, centre, "debris", layer.color, layer.rate * full, all, {
			speed = { 0, 0 },
			life = { layer.life, layer.life },
			size = { layer.size, layer.size },
			alphaSeq = ns(0, 0, 0.75, 0, 1, 1),
			rot = { 0, 360 },
			rotSpeed = if i == 1 then { 0, 0 } else { -80, -80 },
			locked = true,
			emission = if i == 1 then 0.15 else 0.12,
			zOffset = layer.z,
		})
	end
	for i, dir in SPIKES do
		if ctx.simple and i % 2 == 0 then
			continue
		end
		local d = dir.Unit
		SgKit.beam(
			Vector3.zero,
			Vector3.zero,
			"trailSoft",
			if i % 2 == 0 then ctx.color:Lerp(c.ICE_WHITE, 0.5) else ctx.color:Lerp(c.ICE_DEEP, 0.35),
			{
				core = true,
				width = 0.7,
				width1 = 0.05,
				seconds = all,
				hold = 0.98,
				brightness = 1.05,
				emission = 0.4,
				follow = function(): (Vector3?, Vector3?)
					local f = centre()
					if not f then
						return nil, nil
					end
					local turned = CFrame.lookAt(f.Position, f.Position + roll.dir)
						* CFrame.Angles(-roll.dist / R, 0, 0)
					return turned:PointToWorldSpace(d * R * 0.75), turned:PointToWorldSpace(d * (R + 0.85))
				end,
			}
		)
	end
	local function behind(): CFrame?
		return if roll.gone then nil else CFrame.new(roll.at - roll.dir * R * 0.7 + UP * 0.5)
	end
	Fx.stream(ctx, behind, "smoke", c.MIST, 22, all, {
		area = V(2, 0.3, 2),
		speed = { 0.5, 2 },
		life = { 0.6, 1 },
		size = { 1.6, 4 },
		alpha = { 0.5, 1 },
		rot = { 0, 360 },
		emission = 0.2,
	})
	-- the track: a smooth sheet of ice laid behind, a few crystals standing at its edges
	Fx.stream(ctx, behind, "iceShard", ctx.color:Lerp(c.ICE_WHITE, 0.3), 8, all, {
		area = V(3, 0.1, 3),
		speed = { 0, 0.05 },
		life = { 1, 1.3 },
		sizeSeq = ns(0, 0.2, 0.08, 1.4, 0.85, 1.3, 1, 0),
		alphaSeq = ns(0, 0, 0.8, 0.1, 1, 1),
		rot = { -35, 35 },
		emission = 0.35,
	})
	local start = roll.first
	local trail = 6.5 -- studs of ice behind the ball
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", ctx.color:Lerp(c.ICE_WHITE, 0.35), {
		core = true,
		width = 0.5,
		width1 = 2,
		seconds = all + 0.9,
		hold = all / (all + 0.9),
		alpha = 0.2,
		brightness = 1,
		emission = 0.3,
		follow = function(): (Vector3?, Vector3?)
			local back = roll.at - roll.dir * math.min(trail, (roll.at - start).Magnitude + 0.3)
			return SgKit.ground(back + UP * 3) + UP * 0.12, roll.at + UP * 0.12
		end,
	})
end

pieces.frozenOrb_wave = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local roll = if ctx.wave > 1 then rollOf(ctx) else rolls[ctx.caster or rolls :: any]
	local waves = times(ctx)
	local r = math.clamp(ctx.radius, 3, 10)
	local g = if roll and not roll.gone then roll.at else SgKit.ground(at)
	local last = ctx.wave >= waves
	-- shards off the ball, flat and straight to the true edge
	Fx.ring(ctx, g + UP * 1.3, "iceShard", ctx.color:Lerp(c.ICE_WHITE, 0.4), if last then 22 else 12, r / 0.2, {
		speed = { r / 0.23, r / 0.2 },
		drag = 0.5,
		spread = 2,
		life = { 0.2, 0.24 },
		size = if last then { 3, 2 } else { 2, 1.5 },
		alphaSeq = ns(0, 0, 0.8, 0.1, 1, 1),
		parallel = true,
		squash = -0.3,
		emission = 0.4,
	})
	SgKit.disc(g, "snowflake", r, ctx.color:Lerp(c.ICE_DEEP, 0.2), {
		seconds = if last then 1.3 else 0.36,
		from = 0.4,
		grow = if last then 0.08 else 0.35,
		fadeIn = 0.02,
		alpha = 0.25,
		tilt = CFrame.Angles(0, ctx.wave * 0.5, 0),
	})
	if not last then
		return
	end
	-- it splits: long splinters thrown out of the broken shell, the rest falls apart
	if roll then
		roll.gone = true
	end
	SgKit.after(0.03, function()
		local turn = SgKit.rng:NextNumber(0, math.pi)
		for i = 1, if ctx.simple then 3 else 6 do
			local a = turn + i / 6 * math.pi * 2
			local out = V(math.cos(a), if i % 2 == 0 then 1.25 else 0.5, math.sin(a)).Unit
			SgKit.beam(
				g + UP * 0.4 + out * 0.6,
				g + UP * 0.4 + out * r * (if i % 2 == 0 then 1 else 0.85),
				"trailSoft",
				if i % 2 == 0 then ctx.color else ctx.color:Lerp(c.ICE_WHITE, 0.6),
				{
					core = true,
					width = 1.4,
					width1 = 0.05,
					seconds = 0.7,
					hold = 0.9,
					brightness = 1.05,
					emission = 0.4,
				}
			)
		end
	end)
	-- its two halves, rolled apart
	local right = SgKit.viewRight(Vector3.xAxis)
	for _, side in { -1, 1 } do
		Fx.spray(ctx, g + UP * 1.6 + right * side * 0.9, "debris", c.ICE:Lerp(c.ICE_WHITE, 0.5), 1, {
			dir = right * side + UP * 0.7,
			spread = 0,
			speed = { 9, 9 },
			drag = 3.5,
			accel = V(0, -16, 0),
			life = { 0.95, 0.95 },
			size = { R * 2.2, R * 2 },
			alphaSeq = ns(0, 0, 0.8, 0, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -side * 110, -side * 110 },
			exact = true,
			emission = 0.35,
			zOffset = 1,
		})
	end
	-- plates of its shell, tumbling
	Fx.spray(ctx, g + UP * R, "iceShard", ctx.color:Lerp(c.ICE_WHITE, 0.45), 10, {
		area = Vector3.one * R,
		dir = UP,
		spread = 60,
		speed = { 16, 27 },
		accel = V(0, -55, 0),
		life = { 0.7, 1 },
		size = { 2.6, 1.9 },
		alphaSeq = ns(0, 0, 0.85, 0.05, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -380, 380 },
		exact = true,
		emission = 0.3,
	})
	Fx.spray(ctx, g + UP * R, "debris", LUMP, 20, {
		area = Vector3.one * R,
		dir = UP,
		spread = 70,
		speed = { 14, 30 },
		accel = V(0, -60, 0),
		life = { 0.5, 0.9 },
		size = { 1.7, 0.7 },
		alphaSeq = ns(0, 0, 0.8, 0.05, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0.35,
	})
	Fx.ring(ctx, g + UP * 0.8, "smoke", c.MIST, 16, r * 2.6, {
		life = { 0.6, 1 },
		sizeSeq = ns(0, 1.4, 1, 4.4),
		alphaSeq = ns(0, 0.4, 0.5, 0.6, 1, 1),
		rot = { 0, 360 },
		emission = 0.2,
	})
	Fx.pop(ctx, g + UP * R, "hitStar", c.ICE_WHITE, 7, 0.08)
	Fx.light(ctx, g + UP * 3, ctx.color, 18, 1.8, 0.35)
end

pieces.frozenOrb_cold = function(ctx: Fx.Ctx)
	-- snow hanging where it has been
	local roll = rolls[ctx.caster or rolls :: any]
	if not roll then
		return
	end
	local waves, interval = times(ctx)
	Fx.stream(
		ctx,
		function(): CFrame?
			return if roll.gone then nil else CFrame.new(roll.at + UP * 2.2)
		end,
		"snowflake",
		c.ICE_WHITE,
		18,
		(waves - 1) * interval,
		{
			area = V(5, 3, 5),
			speed = { 0.3, 1.5 },
			accel = V(0, -2, 0),
			life = { 0.8, 1.3 },
			sizeSeq = ns(0, 0, 0.2, 0.75, 1, 0.3),
			alphaSeq = ns(0, 0.1, 0.6, 0.3, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -60, 60 },
			emission = 0.6,
		}
	)
end

return { pieces = pieces }
