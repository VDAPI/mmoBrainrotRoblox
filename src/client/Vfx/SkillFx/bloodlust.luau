--!strict
-- Bloodlust's pieces (Data/SkillFx/bloodlust). The motion: the left fist takes hold by the right knee at 0.18 and pulls
-- against it until 0.34; from there to 0.44 (the hit is 0.40) it is ripped slantwise up over the left shoulder.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local HELD = V(3, 0, -4.6) -- where the ground holds the chain (body frame: ahead on the right)
local WHIP = 0.17 -- seconds of the chain's flight over the shoulder
local PRE = 0.04 -- ...of which this much is over at the hit
local LAST = 8 -- studs the wave runs over the ground when it bursts
local BURST = WHIP - PRE -- seconds after the hit
local PITCH = 1.45 -- studs from link to link
local IRON = c.ASH:Lerp(c.EMBER, 0.12)

-- A link of the chain: flat charcoal iron, 1.5 by 1 stud at size 1, its length along Z.
type Link = { BasePart }
local BARS: { { any } } = {
	{ 1.2, CFrame.new(0.36, 0, 0) * CFrame.Angles(0, math.pi / 2, 0) },
	{ 1.2, CFrame.new(-0.36, 0, 0) * CFrame.Angles(0, math.pi / 2, 0) },
	{ 0.9, CFrame.new(0, 0, 0.6) },
	{ 0.9, CFrame.new(0, 0, -0.6) },
}

local function forge(size: number): Link
	local link = {}
	for i, bar in BARS do
		link[i] = Pool.part("Cylinder", IRON, V(bar[1], 0.3, 0.3) * size, Enum.Material.Metal, 0)
	end
	return link
end

local function hold(link: Link, at: CFrame, size: number, clear: number, color: Color3)
	for i, part in link do
		local f: CFrame = BARS[i][2]
		part.CFrame = at * (f.Rotation + f.Position * size)
		part.Transparency = clear
		part.Color = color
	end
end

local function drop(links: { Link })
	for _, link in links do
		for _, part in link do
			Pool.release(part)
		end
	end
end

-- The k-th link at `p` along `way`: every other one stands on its edge, as a chain lies.
local function lying(p: Vector3, way: Vector3, k: number): CFrame
	local ref = if math.abs(way.Unit.Y) > 0.95 then Vector3.zAxis else UP
	return CFrame.lookAt(p, p + way, ref) * CFrame.Angles(0, 0, if k % 2 == 0 then math.pi / 2 else 0.35)
end

-- Calls `step(t)` for as long as the skill's own buff is on him (a breakpoint makes it longer), then `done`.
local function worn(ctx: Fx.Ctx, step: (t: number) -> (), done: () -> ())
	local usual = tonumber(ctx.skill.duration) or 12
	local seen = false
	SgKit.over(usual * 2, function(_u: number, t: number): boolean?
		local model = ctx.caster
		if not model or not model.Parent then
			return false
		end
		local on = EffectStack.decodeSources(model:GetAttribute("EffectSources")).statBuff == "bloodlust"
		if (seen and not on) or (not seen and t > usual) then
			return false
		end
		seen = seen or on
		step(t)
		return nil
	end, done)
end

local function held(ctx: Fx.Ctx): Vector3
	return SgKit.ground((Fx.body(ctx) * CFrame.new(HELD)).Position)
end

pieces.bloodlust_grip = function(ctx: Fx.Ctx)
	local g = held(ctx)
	local hand = Fx.point(ctx, "l")
	local pulling = 0
	SgKit.disc(
		g,
		"cracks",
		3.2,
		c.EMBER,
		{ seconds = ctx.seconds + 0.02, from = 0.3, grow = 0.6, fadeIn = 0.1, alpha = 0.1 }
	)
	SgKit.after(0.1, function()
		local live = ctx.seconds - 0.1
		SgKit.over(live, function(u: number): boolean?
			pulling = u
			return nil
		end)
		-- (from the ground up into the fist, then it shivers harder and harder; the iron takes the heat of the ground)
		local chain = { forge(1), forge(1), forge(1), forge(1) }
		local function point(u: number): Vector3?
			local h = hand()
			if not h then
				return nil
			end
			local out = math.clamp(pulling * live / 0.07, 0.05, 1)
			local shake = 0.3 * pulling * math.sin(u * math.pi)
			return g:Lerp(h, out * u) + V(0, SgKit.rng:NextNumber(-shake, shake), 0)
		end
		SgKit.over(live + 0.02, function(): boolean?
			for k, link in chain do
				local p, q = point((k - 0.5) / 4), hand()
				if not p or not q then
					return false
				end
				hold(link, lying(p, q - g, k), 1, 0, IRON:Lerp(c.EMBER, 0.5 * pulling * (1 - k / 5)))
			end
			return nil
		end, function()
			drop(chain)
		end)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.EMBER, {
			core = true,
			width = 0.5,
			seconds = live,
			hold = 0.95,
			emission = 0.6,
			brightness = 1.3,
			follow = function(): (Vector3?, Vector3?)
				return point(0), point(1)
			end,
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.3), "fire", c.HEAT, 60, live - 0.04, {
			colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.25),
			area = V(2.4, 0.2, 2.4),
			spread = 14,
			speed = { 3, 9 },
			life = { 0.16, 0.3 },
			size = { 1.3, 0.3 },
			alpha = { 0.15, 1 },
			rot = { -20, 20 },
			emission = 0.55,
		})
		-- the heat of the ground runs up his legs
		Fx.gather(ctx, Fx.follow(ctx, "chest"), "spark", c.HEAT, 4.5, 60, live - 0.08, {
			life = { 0.16, 0.22 },
			size = { 1.5, 0.5 },
			squash = -0.4,
			parallel = true,
		})
	end)
end

pieces.bloodlust_snap = function(ctx: Fx.Ctx)
	local g = held(ctx)
	Fx.pop(ctx, g + UP * 0.7, "rays", c.HOT, 7, 0.09)
	Fx.light(ctx, g + UP * 2, c.HEAT, 14, 2, 0.3)
	SgKit.disc(g, "cracks", 4.4, c.EMBER, { seconds = 1.6, from = 0.75, grow = 0.08, fadeIn = 0.02, alpha = 0.2 })
	-- clods torn out along the pull
	Fx.spray(ctx, g + UP * 0.3, "debris", c.ROCK, 14, {
		dir = Fx.body(ctx):VectorToWorldSpace(V(-0.6, 1.3, 0.5)),
		spread = 28,
		speed = { 9, 18 },
		life = { 0.45, 0.75 },
		size = { 1.2, 0.7 },
		accel = V(0, -42, 0),
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0,
	})
end

pieces.bloodlust_whip = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local arc = { V(3, -1.8, -4.5), V(4, 2.4, -3.2), V(1, 6.4, -0.9), V(-3.4, 5.6, 1.2), V(-5.4, 2.2, 2.6) }
	local path = SgKit.curve(arc)
	-- a thread of ember down the middle of the chain (the light in its links)
	SgKit.ribbon(
		function(u: number): Vector3?
			return body:PointToWorldSpace(path(u))
		end,
		WHIP,
		c.EMBER,
		{
			beams = 2,
			band = 0.05,
			width = 0.55,
			life = 0.24,
			to = c.FIRE_DEEP,
			emission = 0.6,
			brightness = 1.3,
			pre = PRE,
			head = 0.2,
			simple = ctx.simple,
		}
	)
	-- the chain itself: iron links lying along the arc behind its flying end; when it bursts each goes its own way,
	-- glowing, cools and drops
	local long = 0
	for i = 1, 24 do
		long += (path(i / 24) - path((i - 1) / 24)).Magnitude
	end
	local size = if ctx.simple then 1.8 else 1.25
	local n = math.floor(long / (PITCH * size))
	local links: { Link } = {}
	local at: { CFrame } = {}
	local speed: { Vector3 } = {}
	local spin: { Vector3 } = {}
	local rng = SgKit.rng
	for k = 1, n do
		local u = (k - 0.5) / n
		local p = path(u)
		links[k] = forge(size)
		at[k] = body * lying(p, path(math.min(1, u + 0.03)) - path(math.max(0, u - 0.03)), k)
		local out = V(p.X, 0, p.Z)
		speed[k] = body:VectorToWorldSpace(
			(if out.Magnitude > 0.5 then out.Unit else V(0, 0, 1)) * rng:NextNumber(5, 12)
				+ V(rng:NextNumber(-4, 4), rng:NextNumber(5, 14), rng:NextNumber(-4, 4))
		)
		spin[k] = V(rng:NextNumber(-9, 9), rng:NextNumber(-9, 9), rng:NextNumber(-9, 9))
	end
	local floor = Fx.feetOf(ctx).Y + 0.25
	local last = 0
	local function put(t: number)
		local head = (t + PRE) / WHIP
		local dt = t - last
		last = t
		local heat = math.clamp((t - BURST + 0.03) / 0.03, 0, 1) * (1 - math.clamp((t - BURST) / 0.55, 0, 1))
		for k = 1, n do
			if t > BURST and dt > 0 then
				speed[k] -= UP * 40 * dt
				local p = at[k].Position + speed[k] * dt
				if p.Y < floor then
					p = V(p.X, floor, p.Z)
					speed[k] = V(speed[k].X * 0.4, -speed[k].Y * 0.25, speed[k].Z * 0.4)
					spin[k] *= 0.4
				end
				at[k] = CFrame.new(p) * CFrame.Angles(spin[k].X * dt, spin[k].Y * dt, spin[k].Z * dt) * at[k].Rotation
			end
			local shown = (k - 0.5) / n <= head
			local clear = if shown then math.clamp((t - 0.95) / 0.35, 0, 1) else 1
			hold(links[k], at[k], size, clear, IRON:Lerp(c.HEAT, 0.8 * heat))
		end
	end
	put(0)
	SgKit.over(1.3, function(_u: number, t: number): boolean?
		put(t)
		return nil
	end, function()
		drop(links)
	end)
end

pieces.bloodlust_links = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	SgKit.after(BURST, function()
		-- the whole man is a pillar of ember for a moment...
		local g = Fx.feetOf(ctx)
		SgKit.beam(g - UP * 0.4, g + UP * 9, "beamHoly", c.HEAT, {
			width = 5.4,
			width1 = 3,
			seconds = 0.42,
			hold = 0.25,
			alpha = 0.15,
			ends = 0.3,
			emission = 0.6,
			brightness = 1.2,
		})
		Fx.flames(ctx, CFrame.new(g + UP * 0.6), c.HEAT, 26, 2.8, {
			area = V(3, 0.6, 3),
			spread = 6,
			speed = { 9, 26 },
			drag = 3,
			life = { 0.35, 0.6 },
			emission = 0.55,
		})
		Fx.light(ctx, g + UP * 4, c.HEAT, 24, 2.2, 0.5)
		-- ...and what held him runs off over the ground
		Fx.ring(ctx, g + UP * 0.7, "fire", c.HEAT, 34, LAST * 3.6, {
			colorSeq = Fx.cs(c.HOT, c.HEAT, c.FIRE_DEEP, 0.3),
			drag = 3.5,
			spread = 3,
			life = { 0.34, 0.46 },
			sizeSeq = ns(0, 0.9, 0.4, 2.2, 1, 0.5),
			alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
			rot = { -20, 20 },
			emission = 0.55,
		})
		Fx.ring(ctx, g + UP * 0.5, "smoke", c.DUST_DARK, 22, LAST * 3.6, {
			drag = 4,
			spread = 4,
			life = { 0.6, 1 },
			sizeSeq = ns(0, 1, 0.4, 2.6, 1, 3.4),
			alphaSeq = ns(0, 0.25, 0.5, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		local at = body * CFrame.new(-0.4, 5.2, 0)
		Fx.sparks(
			ctx,
			at.Position,
			c.HEAT,
			24,
			28,
			{ spread = 120, size = { 1.3, 0.1 }, squash = -0.45, life = { 0.4, 0.8 } }
		)
	end)
end

pieces.bloodlust_arm = function(ctx: Fx.Ctx)
	local chest = Fx.follow(ctx, "chest")
	local hand = Fx.point(ctx, "l")
	local root = SgKit.root(ctx.caster)
	SgKit.after(0.4, function()
		-- what is left of the fetter hangs from his left fist and swings as he moves: one link round the wrist, the rest under it
		local size = 0.9
		local chain: { Link } = {}
		for k = 1, if ctx.simple then 3 else 4 do
			chain[k] = forge(size)
		end
		local hang = -UP
		local before: Vector3? = nil
		local clock = 0
		-- tongues of fire on both shoulders, blown back like a mane, one emitter, now here, now there
		local side = 1
		local usual = (tonumber(ctx.skill.duration) or 12) * 2
		local stopFire = Fx.stream(
			ctx,
			function(): CFrame?
				local f = chest()
				if not f or not root then
					return nil
				end
				side = if SgKit.rng:NextNumber() < 0.5 then 1 else -1
				local turn = root.CFrame.Rotation
				local p = f.Position + turn:VectorToWorldSpace(V(side * SgKit.rng:NextNumber(0.9, 1.7), 0.75, 0.3))
				return CFrame.lookAt(p, p + turn:VectorToWorldSpace(V(side * 0.35, 1.5, 0.7)))
			end,
			"fire",
			c.HEAT,
			20,
			usual,
			{
				normal = Enum.NormalId.Front,
				colorSeq = Fx.cs(c.SPARK, c.HEAT, c.FIRE_DEEP, 0.3),
				spread = 8,
				speed = { 2, 3.6 },
				life = { 0.32, 0.45 },
				sizeSeq = ns(0, 0.9, 0.3, 1.7, 1, 0.5), -- (the flame fills two thirds of its image)
				alphaSeq = ns(0, 0.05, 0.6, 0.3, 1, 1),
				rot = { -15, 15 },
				emission = 0.55,
			}
		)
		-- grains of ember rising round him
		local stopGrains = Fx.stream(ctx, Fx.follow(ctx, "feet"), "glow", c.EMBER, 9, usual, {
			colorSeq = Fx.cs(c.SPARK, c.EMBER, c.FIRE_DEEP, 0.3),
			area = V(4.5, 0.4, 4.5),
			spread = 8,
			speed = { 3, 5.5 },
			life = { 0.7, 1.1 },
			size = { 0.75, 0.1 },
			alpha = { 0.1, 0.9 },
			emission = 0.8,
		})
		worn(ctx, function(t: number)
			local h = hand()
			if not h then
				return
			end
			local dt = math.max(1 / 240, t - clock)
			clock = t
			local v = if before then (h - before) / dt else Vector3.zero
			before = h
			local want = -UP - v * 0.05 + V(math.sin(t * 2.3), 0, math.cos(t * 1.9)) * 0.12
			hang = hang:Lerp(want.Unit, math.clamp(dt * 9, 0, 1))
			local glow = 0.65 + 0.2 * math.sin(t * 5)
			local show = 1 - math.clamp(t / 0.15, 0, 1)
			for k, link in chain do
				local f = if k == 1
					then CFrame.new(h) * CFrame.Angles(math.pi / 2, 0, 0) * CFrame.Angles(0.3, 0, 0)
					else lying(h + hang * (k - 1.4) * 1.05 * size, hang, k)
				hold(link, f, size, show, IRON:Lerp(c.EMBER, glow * (k / #chain)))
			end
		end, function()
			drop(chain)
			stopFire()
			stopGrains()
		end)
	end)
end

return { pieces = pieces }
