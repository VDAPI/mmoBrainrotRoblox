--!strict
-- Arrow Rain's pieces (Data/SkillFx/arrowRain). The motion: a handful of arrows from the quiver (0.09-0.15), the bow swept up
-- to 48 degrees, the release at 0.30 (the hit). One event brings all the waves; each lands 0.15 s after its beat.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local LAND = 0.15 -- seconds from a wave's beat to its arrows in the ground (entry.coreDelay)
local FALL = 0.13
local HIGH = 21
local LENGTH = 5.2
local PALE = c.WIND:Lerp(SgKit.WHITE, 0.3)
local EARTH = c.WOOD:Lerp(c.DUST, 0.35)
local CLOD = Color3.fromHex("#5A432C")
local TRAIL = 7 -- studs of the streak behind a falling arrow
local PUFF = c.DUST:Lerp(c.HOT, 0.2)
local CLOUD = Color3.fromHex("#33403A")
local SHADOW = Color3.fromHex("#10180F")

local function step(ctx: Fx.Ctx): number
	return (ctx.skill and tonumber(ctx.skill.interval)) or 0.5
end

-- The way every arrow of the cast falls: from the Hunter's side, 25 degrees off the plumb line.
local function slant(ctx: Fx.Ctx, g: Vector3): Vector3
	local root = SgKit.root(ctx.caster)
	local way = if root then V(g.X - root.Position.X, 0, g.Z - root.Position.Z) else Vector3.zero
	local flat = if way.Magnitude > 1 then way.Unit else Fx.look(ctx)
	return (flat * math.tan(math.rad(25)) - UP).Unit
end

local function arrow(vanes: number): ((point: CFrame, alpha: number) -> (), () -> ())
	local shaft = Pool.part("Cylinder", c.WOOD:Lerp(c.HOT, 0.25), V(LENGTH, 0.33, 0.33), Enum.Material.Wood, 0)
	local feathers = {}
	for i = 1, vanes do
		feathers[i] = Pool.part("Wedge", c.LEAF:Lerp(PALE, 0.5), V(0.08, 0.6, 1.25), Enum.Material.SmoothPlastic, 0)
	end
	return function(point: CFrame, alpha: number)
		shaft.CFrame = point * CFrame.new(0, 0, LENGTH / 2) * CFrame.Angles(0, math.pi / 2, 0)
		shaft.Transparency = alpha
		for i, vane in feathers do
			vane.CFrame = point
				* CFrame.new(0, 0, LENGTH - 0.7)
				* CFrame.Angles(0, 0, math.pi * 2 / vanes * i)
				* CFrame.new(0, 0.38, 0)
			vane.Transparency = alpha
		end
	end, function()
		Pool.release(shaft)
		for _, vane in feathers do
			Pool.release(vane)
		end
	end
end

-- Earth torn up: `list` = foot points and the way each clod leans. Plain wedges in pairs, up in a blink, sunk after `stay`.
local function clods(list: { { at: Vector3, out: Vector3 } }, tall: number, stay: number)
	type Clod = { part: BasePart, frame: CFrame, tall: number }
	local all: { Clod } = {}
	for _, spot in list do
		local lean = CFrame.lookAt(spot.at, spot.at + spot.out)
		for k = 1, 2 do
			local h = tall * SgKit.rng:NextNumber(0.75, 1.1) * (if k == 1 then 1 else 0.65)
			local wide = h * SgKit.rng:NextNumber(0.6, 0.85)
			table.insert(all, {
				part = Pool.part(
					"Wedge",
					if k == 1 then CLOD else CLOD:Lerp(EARTH, 0.6),
					V(wide, h, h * 0.7),
					Enum.Material.Ground,
					0
				),
				frame = lean
					* CFrame.new((k - 1.5) * h * 0.7, 0, (k - 1.5) * h * 0.3)
					* CFrame.Angles(math.rad(-24), math.rad(SgKit.rng:NextNumber(-50, 50)), 0),
				tall = h,
			})
		end
	end
	local function pose(_u: number, t: number): boolean?
		local up = math.min(1, t / 0.05)
		local down = math.clamp((t - stay) / 0.25, 0, 1)
		for _, clod in all do
			clod.part.CFrame = clod.frame * CFrame.new(0, clod.tall * (0.4 * up - 0.9 * down - 0.1), 0)
		end
		return nil
	end
	pose(0, 0)
	SgKit.over(stay + 0.25, pose, function()
		for _, clod in all do
			Pool.release(clod.part)
		end
	end)
end

pieces.arrowRain_handful = function(ctx: Fx.Ctx)
	Fx.beat(ctx, 0.2, function()
		local h = SgKit.point(ctx.caster, "r")
		if h then
			Fx.pop(ctx, h + UP * 0.6, "star", PALE, 3.4, 0.14)
		end
		Fx.stream(ctx, Fx.follow(ctx, "l"), "leafOne", c.LEAF, 90, 0.18, {
			area = V(1.6, 1.6, 1.6),
			spread = 60,
			speed = { 3, 9 },
			life = { 0.3, 0.5 },
			size = { 1.1, 0.8 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0.1,
		})
	end)
end

pieces.arrowRain_loose = function(ctx: Fx.Ctx)
	-- (the bow is in the left hand)
	local at = SgKit.point(ctx.caster, "l") or ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local side = look:Cross(UP)
	local up = (look * math.cos(math.rad(48)) + UP * math.sin(math.rad(48))).Unit
	SgKit.standDisc(at + up * 1.4, "ring", 3.2, PALE, {
		normal = up,
		seconds = 0.24,
		from = 0.2,
		grow = 0.6,
		alpha = 0.1,
	})
	Fx.pop(ctx, at + up, "hitStar", PALE, 4, 0.08)
	Fx.spray(ctx, at + up, "spark", PALE, 14, {
		dir = up,
		spread = 20,
		speed = { 30, 60 },
		life = { 0.15, 0.28 },
		size = { 1.8, 0.4 },
		parallel = true,
		squash = -1.4,
	})
	local n = if ctx.simple then 3 else 5
	for i = 1, n do
		local lean = (i - (n + 1) / 2) / n
		local way = (up + side * lean * 0.75 + UP * 0.12 * (1 - math.abs(lean) * 2)).Unit
		local far = at + way * 34
		local put, free = arrow(2)
		SgKit.over(0.26, function(u: number)
			local p = (at + way * LENGTH):Lerp(far, u)
			put(CFrame.lookAt(p, p + way), math.clamp(u * 4 - 3, 0, 1))
			return nil
		end, free)
		if n > 3 and i % 2 == 0 then
			continue
		end
		SgKit.ribbon(
			function(u: number): Vector3?
				return at:Lerp(far, u)
			end,
			0.24,
			PALE,
			{
				beams = 1,
				band = 0.2,
				width = 0.6,
				life = 0.14,
				to = c.LEAF,
				emission = 0.4,
				brightness = 1.2,
				simple = ctx.simple :: boolean?,
			}
		)
	end
end

pieces.arrowRain_curtain = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	local fall = slant(ctx, g)
	local waves = ctx.waves
	for wave = 1, waves do
		SgKit.after((wave - 1) * step(ctx), function()
			local last = wave == waves
			local count = if ctx.simple then 4 + (if last then 2 else 0) else if last then 12 else 5 + 2 * wave
			local stand = if last then 1.5 else 0.75
			local turn = SgKit.rng:NextNumber(0, math.pi * 2)
			local torn = {}
			for i = 1, count do
				-- spread evenly over the whole disc (a sunflower's seeds), never one heap
				local a = turn + i * 2.39996
				local d = r * 0.94 * math.sqrt((i - 0.5) / count)
				local foot = SgKit.ground(g + V(math.cos(a) * d, 0, math.sin(a) * d)) - UP * 0.4
				local tilt = (fall + V(SgKit.rng:NextNumber(-1, 1), 0, SgKit.rng:NextNumber(-1, 1)) * 0.06).Unit
				if #torn < (if ctx.simple then 4 else 8) and (i % 2 == 0 or count < 12) then
					table.insert(torn, {
						at = foot + UP * 0.4 + V(math.cos(a), 0, math.sin(a)) * 0.9,
						out = V(math.cos(a), 0, math.sin(a)),
					})
				end
				local wait = LAND - FALL + (i / count - 0.5) * 0.04
				SgKit.after(wait, function()
					local put, free = arrow(if ctx.simple then 2 else 3)
					local frame = CFrame.lookAt(foot, foot + tilt)
					SgKit.over(FALL + stand, function(_u: number, t: number)
						if t < FALL then
							put(frame - tilt * HIGH * (1 - t / FALL), 0)
						else
							local s = t - FALL
							put(
								frame
									* CFrame.Angles(
										math.rad(7 * math.sin(s * 80 + i) * math.max(0, 1 - s / 0.25)),
										0,
										0
									),
								math.clamp((s - stand + 0.25) / 0.25, 0, 1)
							)
						end
						return nil
					end, free)
				end)
				-- a streak hangs behind the fletching all the way down
				if i <= (if wave == 1 then 5 else 7) and not (ctx.simple and i > 3) then
					SgKit.after(wait, function()
						local clock = 0
						SgKit.over(FALL + 0.07, function(_u: number, t: number)
							clock = t
							return nil
						end)
						SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", PALE, {
							core = true,
							width = 0.6,
							width1 = 0.08,
							seconds = FALL + 0.06,
							hold = 0.75,
							alpha = 0.05,
							emission = 0.4,
							brightness = 1.15,
							follow = function(): (Vector3?, Vector3?)
								local tail = foot - tilt * (HIGH * math.max(0, 1 - clock / FALL) + LENGTH)
								-- (it runs into the standing arrow and is gone)
								local long = TRAIL * math.clamp(1 - (clock - FALL) / 0.07, 0.1, 1)
								return tail, tail - tilt * long
							end,
						})
					end)
				end
			end
			SgKit.after(LAND, function()
				clods(torn, if last then 2 else 1.7, if last then 1.2 else 0.3)
			end)
		end)
	end
end

pieces.arrowRain_strike = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	for wave = 1, ctx.waves do
		SgKit.after((wave - 1) * step(ctx) + LAND, function()
			local k = 0.75 + 0.25 * wave / ctx.waves
			Fx.spray(ctx, CFrame.new(g + UP * 0.4), "debris", EARTH, math.floor(32 * k), {
				area = V(r * 1.5, 0.2, r * 1.5),
				spread = 26,
				speed = { 12 * k, 28 * k },
				life = { 0.4, 0.7 },
				size = { 1.4, 0.9 },
				accel = V(0, -48, 0),
				rot = { 0, 360 },
				rotSpeed = { -400, 400 },
				emission = 0,
			})
			Fx.spray(ctx, CFrame.new(g + UP * 0.8), "smoke", PUFF, math.floor(32 * k), {
				area = V(r * 1.5, 0.4, r * 1.5),
				spread = 40,
				speed = { 3, 9 },
				drag = 3,
				life = { 0.4, 0.75 },
				sizeSeq = ns(0, 1.8, 0.35, 4.4 * k, 1, 5.4 * k),
				alphaSeq = ns(0, 0, 0.4, 0.3, 1, 1),
				rot = { 0, 360 },
				emission = 0,
			})
			if wave == 1 or wave == ctx.waves then
				Fx.light(ctx, g + UP * 5, c.WIND, r * 2, 1.3, 0.3)
			end
		end)
	end
end

pieces.arrowRain_cloud = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	local fall = slant(ctx, g)
	local live = (ctx.waves - 1) * step(ctx) + LAND
	SgKit.disc(g, "glow", r * 1.35, SHADOW, {
		seconds = live + 0.6,
		from = 0.7,
		grow = 0.15,
		fadeIn = 0.1,
		alpha = 0.45,
	})
	Fx.stream(ctx, SgKit.fixedFrame(g - fall * (HIGH * 0.66)), "smoke", CLOUD, 40, live, {
		area = V(r * 1.7, 1.6, r * 1.5),
		speed = { 0.5, 2 },
		life = { 0.5, 0.8 },
		sizeSeq = ns(0, r * 0.7, 1, r * 1.2),
		alphaSeq = ns(0, 1, 0.25, 0.45, 0.7, 0.55, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -30, 30 },
		emission = 0,
	})
end

pieces.arrowRain_last = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	SgKit.after((ctx.waves - 1) * step(ctx) + LAND, function()
		-- one flash of the whole circle, and dust from its middle to the true edge
		SgKit.disc(
			g,
			"glow",
			r * 1.15,
			PALE,
			{ seconds = 0.2, from = 0.5, grow = 0.4, fadeIn = 0.02, alpha = 0.3, hold = 0.3 }
		)
		SgKit.disc(
			g,
			"dustRing",
			r,
			PUFF,
			{ seconds = 0.8, from = 0.15, grow = 0.35, fadeIn = 0.02, alpha = 0.05, edge = true }
		)
		Fx.ring(ctx, g + UP * 0.7, "smoke", PUFF, 34, r * 3.7, {
			drag = 3,
			spread = 3,
			life = { 0.4, 0.6 },
			sizeSeq = ns(0, 1.4, 0.5, 3, 1, 3.8),
			alphaSeq = ns(0, 0.1, 0.5, 0.4, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.spray(ctx, CFrame.new(g + UP * 1), "leafOne", c.LEAF, 34, {
			area = V(r * 1.5, 1, r * 1.5),
			spread = 35,
			speed = { 10, 26 },
			drag = 2.2,
			life = { 0.9, 1.6 },
			size = { 1.4, 1.1 },
			alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
			accel = V(0, -14, 0),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0.1,
		})
	end)
end

return { pieces = pieces }
