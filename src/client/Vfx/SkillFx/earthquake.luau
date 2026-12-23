--!strict
-- Earthquake's pieces (Data/SkillFx/earthquake). The motion: he shoots up from a coil (0.10) and falls on his right knee; the
-- sword bites the earth at his right (4.1 studs) at the hit (0.48).

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

type Slab = { foot: CFrame, tall: number, wide: number, late: number, parts: { BasePart } }

local SPEED = 62 -- studs/s of the wave
local UPTIME = 0.09
local STAND = 0.3
local FALL = 0.42

-- Where the sword goes in.
local function bite(ctx: Fx.Ctx): Vector3
	return SgKit.ground((Fx.body(ctx) * CFrame.new(3.4, 0, -0.6)).Position)
end

pieces.earthquake_leap = function(ctx: Fx.Ctx)
	local g = Fx.feetOf(ctx)
	SgKit.after(0.1, function()
		if Fx.cut(ctx) then
			return
		end
		-- the ground he leaves
		Fx.ring(ctx, g + UP * 0.4, "smoke", c.DUST, 18, 17, {
			drag = 4,
			spread = 12,
			life = { 0.35, 0.6 },
			sizeSeq = ns(0, 1, 0.4, 2.2, 1, 2.8),
			alphaSeq = ns(0, 0.25, 0.4, 0.4, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
	end)
	-- just before he lands the grit over the whole field lifts and hangs
	Fx.beat(ctx, 0.17, function()
		Fx.spray(ctx, CFrame.new(g + UP * 0.2), "debris", c.ROCK, 30, {
			area = V(ctx.radius * 1.3, 0.1, ctx.radius * 1.3),
			spread = 5,
			speed = { 9, 15 },
			drag = 9,
			life = { 0.17, 0.2 },
			size = { 0.8, 0.8 },
			rot = { 0, 360 },
			emission = 0,
		})
	end)
	Fx.course(ctx, 0.13, function(path)
		SgKit.ribbon(path, 0.08, c.HEAT, {
			beams = 2,
			band = 0.2,
			width = 1.6,
			life = 0.2,
			to = c.FIRE_DEEP,
			emission = 0.5,
			pre = 0.07,
			head = 0.2,
			simple = ctx.simple,
		})
	end)
end

pieces.earthquake_bite = function(ctx: Fx.Ctx)
	local at = bite(ctx)
	Fx.pop(ctx, at + UP * 0.8, "rays", c.HOT, 6, 0.08)
	Fx.light(ctx, at + UP * 3, c.HEAT, 24, 2.4, 0.45)
	Fx.flames(ctx, at + UP * 0.4, c.HEAT, 16, 2.4, { spread = 40, speed = { 8, 18 }, drag = 3, life = { 0.25, 0.45 } })
end

pieces.earthquake_slabs = function(ctx: Fx.Ctx)
	local g, r = Fx.feetOf(ctx), ctx.radius
	local from = bite(ctx)
	local slabs: { Slab } = {}
	local function circle(n: number, share: number, tall: number, wide: number, turn: number)
		for i = 1, n do
			if ctx.simple and i % 2 == 0 then
				continue
			end
			local a = (i + turn) / n * math.pi * 2
			local out = V(math.cos(a), 0, math.sin(a))
			local far = SgKit.ground(g + out * r * share * SgKit.rng:NextNumber(0.93, 1.05))
			local s = SgKit.rng:NextNumber(0.8, 1.2)
			local tint = c.ROCK:Lerp(c.DUST, SgKit.rng:NextNumber(0, 0.35))
			slabs[#slabs + 1] = {
				-- facing outwards, a little askew
				foot = CFrame.lookAt(far, far + out) * CFrame.Angles(0, SgKit.rng:NextNumber(-0.3, 0.3), 0),
				tall = tall * s,
				wide = wide * SgKit.rng:NextNumber(0.85, 1.15),
				late = (far - from).Magnitude / SPEED,
				parts = {
					Pool.part("Wedge", tint, V(1.1, 1, 1), Enum.Material.Slate, 0),
					Pool.part("Wedge", tint:Lerp(c.ASH, 0.25), V(1.1, 1, 1), Enum.Material.Slate, 0),
				},
			}
		end
	end
	circle(7, 0.5, 3.4, 3.4, 0.5)
	circle(11, 0.9, 4.6, 4.2, 0)
	local function put(t: number)
		for i, s in slabs do
			local life = t - s.late
			local u = math.clamp(life / UPTIME, 0, 1)
			local up = u * (1 + 0.6 * (1 - u))
			local down = math.clamp((life - UPTIME - STAND) / FALL, 0, 1)
			up -= down * down * 1.25
			-- it heels over outwards as the wave passes under it
			local lean = 12 + 24 * u + 6 * math.sin(i * 2.1) - 10 * down
			local f = s.foot * CFrame.Angles(math.rad(-lean), 0, 0) * CFrame.new(0, s.tall * (up - 1.05), 0)
			-- the two halves uneven: a broken point, not a roof
			local split = 0.62 + 0.12 * math.sin(i * 1.3)
			for k, part in s.parts do
				local side = if k == 1 then 1 else -1
				local w = s.wide * (if k == 1 then split else 1 - split)
				part.Size = V(1.1, s.tall, w)
				part.CFrame = f * CFrame.new(side * w / 2, s.tall / 2, 0) * CFrame.Angles(0, -side * math.pi / 2, 0)
			end
		end
	end
	put(0)
	local all = r * 1.5 / SPEED + UPTIME + STAND + FALL
	SgKit.over(all, function(_u: number, t: number): boolean?
		put(t)
		return nil
	end, function()
		for _, s in slabs do
			for _, part in s.parts do
				Pool.release(part)
			end
		end
	end)
end

pieces.earthquake_wave = function(ctx: Fx.Ctx)
	local g, r = Fx.feetOf(ctx), ctx.radius
	local from = bite(ctx)
	SgKit.disc(g, "cracks", r, c.ASH, { seconds = 2.2, from = 0.3, grow = 0.08, fadeIn = 0.02, alpha = 0.05 })
	SgKit.disc(from, "glow", r * 0.8, c.EMBER, {
		seconds = 0.9,
		from = 0.3,
		grow = 0.25,
		fadeIn = 0.02,
		alpha = 0.3,
		hold = 0.3,
		to = c.FIRE_DEEP,
	})
	-- the wave itself: earth and stones stand up where it passes, circle after circle
	local reach = 0
	SgKit.over(r / SPEED + 0.05, function(u: number): boolean?
		reach = u
		return nil
	end)
	local function front(): CFrame?
		local a = SgKit.rng:NextNumber(0, math.pi * 2)
		local out = V(math.cos(a), 0, math.sin(a))
		local p = SgKit.ground(from:Lerp(g, reach) + out * r * math.max(0.1, reach) * 0.95) + UP * 0.3
		return CFrame.lookAt(p, p + UP * 1.6 + out)
	end
	local run = r / SPEED + 0.05
	Fx.stream(ctx, front, "smoke", c.DUST, 330, run, {
		normal = Enum.NormalId.Front,
		area = V(2, 0.5, 0.5),
		spread = 18,
		speed = { 9, 22 },
		drag = 3.5,
		life = { 0.5, 0.95 },
		sizeSeq = ns(0, 2.2, 0.35, 4.2, 1, 5.4),
		alphaSeq = ns(0, 0, 0.4, 0.2, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -40, 40 },
		accel = V(0, -9, 0),
		emission = 0,
	})
	Fx.stream(ctx, front, "debris", c.ROCK, 210, run, {
		normal = Enum.NormalId.Front,
		spread = 22,
		speed = { 16, 32 },
		life = { 0.6, 1.1 },
		size = { 1.4, 0.9 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = V(0, -50, 0),
		emission = 0,
	})
	Fx.ring(ctx, g + UP * 0.6, "smoke", c.DUST, 34, r * 4.4, {
		drag = 4,
		spread = 5,
		life = { 0.6, 1 },
		sizeSeq = ns(0, 2.6, 0.4, 5, 1, 6.2),
		alphaSeq = ns(0, 0, 0.4, 0.25, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
end

pieces.earthquake_settle = function(ctx: Fx.Ctx)
	local g, r = Fx.feetOf(ctx), ctx.radius
	-- the slabs go down one after another, each in a puff; grains rain
	SgKit.after(0.55, function()
		Fx.dust(ctx, CFrame.new(g + UP * 0.4), c.DUST, 26, 2.8, {
			area = V(r * 1.6, 0.3, r * 1.6),
			spread = 70,
			speed = { 2, 6 },
			life = { 0.7, 1.3 },
		})
		Fx.spray(ctx, CFrame.new(g + UP * 4), "debris", c.DUST_DARK, 22, {
			area = V(r * 1.6, 2, r * 1.6),
			spread = 180,
			speed = { 0, 2 },
			life = { 0.4, 0.6 },
			size = { 0.6, 0.45 },
			rot = { 0, 360 },
			accel = V(0, -24, 0),
			emission = 0,
		})
	end)
end

return { pieces = pieces }
