--!strict
-- Venomous Snare's pieces (Data/SkillFx/venomSnare). The motion ("Skimming stone"): coiled low to the right, the free hand far
-- out by the knee (0.07), the snare skims off it just over the ground (0.14); 0.34 (the hit) the body has unwound as it drops.
-- The puffball is this file's own (thrown, lying, bursting): the event of the spring only says where, so it takes away the
-- nearest one of that hunter.

local Clock = require(script.Parent.Parent.Clock)
local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local VENOM = Color3.fromHex("#A6F24A")
local SKIN = Color3.fromHex("#8FA648")
local SKIN_DARK = Color3.fromHex("#5D7430")
local MURK = c.POISON_DEEP
local THROW, LAND = 0.14, 0.34 -- of the cast
local SWELL = 0.08 -- from the spring to the burst
local GROW = 0.24 -- of the dome

-- A puffball: a round body and a crown. `put(at, size, squash)` moves it.
type Ball = { put: (at: Vector3, size: number, flat: number) -> (), away: (seconds: number) -> () }
local function puffball(): Ball
	local body = Pool.part("Ball", SKIN, Vector3.one, Enum.Material.SmoothPlastic, 0)
	local crown = Pool.part("Ball", VENOM, Vector3.one, Enum.Material.SmoothPlastic, 0.1)
	local done = false
	return {
		put = function(at: Vector3, size: number, flat: number)
			if done then
				return
			end
			-- (a Ball keeps its three sides equal, so flattened means sunk)
			body.Size = Vector3.one * size
			body.CFrame = CFrame.new(at - UP * size * 0.5 * flat)
			crown.Size = Vector3.one * size * 0.5
			crown.CFrame = CFrame.new(at + UP * size * (0.32 - 0.5 * flat))
		end,
		away = function(seconds: number)
			if done then
				return
			end
			done = true
			for _, p in { body, crown } do
				SgKit.tween(p, seconds, { Transparency = 1 })
				Pool.later(p, seconds + 0.05)
			end
		end,
	}
end

pieces.venomSnare_skim = function(ctx: Fx.Ctx)
	local aim = ctx.aim
	if not aim then
		return
	end
	local hand = Fx.follow(ctx, "r")
	local goal = SgKit.ground(aim)
	SgKit.after(0.03, function()
		Fx.stream(ctx, hand, "poisonBubble", VENOM, 80, THROW - 0.03, {
			spread = 180,
			speed = { 1, 5 },
			accel = V(0, -26, 0),
			life = { 0.25, 0.45 },
			size = { 1.2, 0.6 },
			rot = { 0, 360 },
		})
	end)
	SgKit.after(THROW, function()
		local from = hand()
		if not from then
			return
		end
		local start = from.Position
		local ball = puffball()
		local fly = LAND - THROW
		-- three hops, shorter and lower: shares of the way and heights
		local hops = { { 0, 0.5, 1.7 }, { 0.5, 0.82, 1.1 }, { 0.82, 1, 0.55 } }
		local flat = V(goal.X - start.X, 0, goal.Z - start.Z)
		local way = if flat.Magnitude > 0.2 then flat.Unit else Fx.look(ctx)
		local function at(u: number): Vector3
			for i, hop in hops do
				if u <= hop[2] or i == #hops then
					local k = math.clamp((u - hop[1]) / (hop[2] - hop[1]), 0, 1)
					local g = SgKit.ground(start:Lerp(goal, u) + UP)
					local high = if i == 1 then math.max(0, start.Y - g.Y) * (1 - k) else 0
					return V(g.X, g.Y + 0.4 + high + 4 * hop[3] * k * (1 - k), g.Z)
				end
			end
			return goal
		end
		local far = 0
		SgKit.over(fly, function(u: number): boolean?
			if Fx.cut(ctx) then
				return false
			end
			far = u
			ball.put(at(u), 1.5, 0)
			return nil
		end, function()
			ball.away(0.02)
		end)
		for i, hop in hops do
			SgKit.after(hop[1] * fly, function()
				if Fx.cut(ctx) then
					return
				end
				if not ctx.simple or i == 1 then
					SgKit.ribbon(
						function(u: number): Vector3?
							return at(hop[1] + 0.001 + (hop[2] - hop[1] - 0.002) * u)
						end,
						(hop[2] - hop[1]) * fly,
						VENOM,
						{
							beams = 1,
							band = 0.1,
							width = 1,
							life = 0.24,
							to = MURK,
							emission = 0.35,
							brightness = 1.15,
							head = 0.4,
						}
					)
				end
			end)
			SgKit.after(hop[2] * fly, function()
				if Fx.cut(ctx) or i == #hops then
					return
				end
				-- a wet slap: a stain and a splash thrown on along the way
				local g = SgKit.ground(at(hop[2]) + UP)
				SgKit.disc(
					g,
					"glow",
					1.9 - 0.3 * i,
					MURK,
					{ seconds = 1, from = 0.4, grow = 0.1, fadeIn = 0.01, alpha = 0.1 }
				)
				Fx.spray(ctx, g + UP * 0.3, "poisonBubble", VENOM, 9, {
					dir = way + UP * 0.9,
					spread = 32,
					speed = { 8, 18 },
					accel = V(0, -44, 0),
					life = { 0.25, 0.45 },
					size = { 1.3, 0.7 },
					rot = { 0, 360 },
				})
			end)
		end
		Fx.stream(
			ctx,
			function(): CFrame?
				return if Fx.cut(ctx) then nil else CFrame.new(SgKit.ground(at(far) + UP) + UP * 0.4)
			end,
			"smoke",
			c.DUST:Lerp(VENOM, 0.25),
			80,
			fly,
			{
				dir = way + UP * 0.3,
				spread = 25,
				speed = { 3, 9 },
				drag = 3,
				life = { 0.3, 0.5 },
				size = { 1, 2 },
				alpha = { 0.35, 1 },
				rot = { 0, 360 },
				emission = 0,
			}
		)
	end)
end

type Lying = { at: Vector3, take: () -> (), ends: number }
local lying: { [string]: { Lying } } = {}

pieces.venomSnare_lie = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local seconds = math.max(1, ctx.seconds)
	local balls: { { ball: Ball, at: Vector3, size: number, phase: number } } = {}
	for i = 0, if ctx.simple then 1 else 4 do
		local a = i * 1.7 + 0.4
		local out = if i == 0 then 0 else 1.25 + 0.3 * (i % 2)
		table.insert(balls, {
			ball = puffball(),
			at = SgKit.ground(g + V(math.cos(a) * out, 0, math.sin(a) * out)),
			size = if i == 0 then 1.9 else 0.95 - 0.12 * (i % 3),
			phase = i * 1.3,
		})
	end
	local done = false
	local function stop(fade: number)
		if done then
			return
		end
		done = true
		for _, b in balls do
			b.ball.away(fade)
		end
	end
	-- it plumps down, its little ones pop up round it; then it breathes
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		if done then
			return false
		end
		for i, b in balls do
			local up = math.clamp((t - (i - 1) * 0.05) / 0.12, 0.05, 1)
			local plump = if t < 0.5 then 1 + 0.25 * math.sin(t * 28) * (1 - t / 0.5) else 1
			b.ball.put(b.at + UP * b.size * 0.42, b.size * up * plump * (1 + 0.06 * math.sin(t * 2.6 + b.phase)), 0.1)
		end
		return nil
	end, function()
		stop(0.25)
	end)
	local pool = SgKit.disc(g, "swirl", 2.6, MURK, {
		seconds = seconds * 1.45,
		from = 0.3,
		grow = 0.3 / seconds,
		fadeIn = 0.05,
		alpha = 0.15,
		spin = 0.5,
	})
	Fx.spray(ctx, g + UP * 0.4, "poisonBubble", VENOM, 14, {
		spread = 60,
		speed = { 8, 17 },
		accel = V(0, -40, 0),
		life = { 0.35, 0.6 },
		size = { 1.4, 0.8 },
		rot = { 0, 360 },
	})
	Fx.ring(ctx, g + UP * 0.4, "smoke", c.DUST:Lerp(VENOM, 0.3), 14, 13, {
		drag = 4,
		life = { 0.35, 0.6 },
		sizeSeq = ns(0, 0.8, 0.4, 2, 1, 2.6),
		alphaSeq = ns(0, 0.2, 0.4, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	Fx.light(ctx, g + UP * 1.5, VENOM, 10, 1.1, 0.3)
	local function breathe()
		if done then
			return
		end
		Fx.spray(ctx, g + UP * 1.8, "glow", VENOM, 5, {
			spread = 40,
			speed = { 1, 3 },
			life = { 0.9, 1.5 },
			size = { 0.7, 0.3 },
			alpha = { 0.15, 1 },
			emission = 0.4,
			exact = true,
		})
		SgKit.after(1.6, breathe)
	end
	SgKit.after(0.8, breathe)
	local function take()
		stop(0.02)
		pool()
	end
	SgKit.after(seconds, pool)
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
	table.insert(list, { at = g, take = take, ends = now + seconds })
	lying[id] = list
end

pieces.venomSnare_swell = function(ctx: Fx.Ctx)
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
			(table.remove(list, best) :: Lying).take()
		end
	end
	local ball = puffball()
	SgKit.over(SWELL, function(u: number): boolean?
		local size = 1.9 + 2.6 * u * u
		ball.put(g + UP * size * 0.42, size, 0.1)
		return nil
	end, function()
		ball.away(0.03)
	end)
	SgKit.after(SWELL, function()
		Fx.pop(ctx, g + UP * 2, "hitStar", VENOM:Lerp(SgKit.WHITE, 0.45), 8, 0.1)
		Fx.pop(ctx, g + UP * 1.8, "glow", VENOM, 9, 0.22, { emission = 0.35 })
		Fx.light(ctx, g + UP * 3, VENOM, 20, 1.9, 0.6)
	end)
end

pieces.venomSnare_dome = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	SgKit.after(SWELL, function()
		local clock = 0
		local live = 1.15
		SgKit.over(live, function(_u: number, t: number): boolean?
			clock = t
			return nil
		end)
		-- the ribs of the dome: broad soft gores from the crown to the rim, rising, then sinking flat
		local n = if ctx.simple then 3 else 6
		for i = 1, n do
			local a = i / n * math.pi * 2 + 0.3
			local out = V(math.cos(a), 0, math.sin(a))
			local across = V(-math.sin(a), 0, math.cos(a))
			SgKit.beam(Vector3.zero, UP, "trailSoft", if i % 2 == 0 then VENOM else c.VENOM:Lerp(MURK, 0.35), {
				core = true,
				width = r * 0.4,
				width1 = 0.2,
				seconds = live,
				hold = 0.18,
				alpha = 0.3,
				emission = 0.25,
				brightness = 1.1,
				segments = 18,
				path = {
					fn = function(u: number): Vector3?
						local k = math.clamp(clock / GROW, 0.03, 1)
						k = 1 - (1 - k) * (1 - k)
						local sink = math.clamp((clock - GROW) / (live - GROW), 0, 1)
						local high = r * 0.68 * k * (1 - 0.75 * sink * sink)
						local s = math.sin(u * math.pi / 2)
						return g
							+ out * r * k * s
							+ across * r * 0.22 * k * math.sin(u * math.pi) * (1 + sink)
							+ UP * (0.25 + high * math.cos(u * math.pi / 2))
					end,
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			})
		end
		SgKit.disc(g, "ring", r, VENOM, {
			seconds = 1.2,
			from = 0.15,
			grow = GROW / 1.2,
			fadeIn = 0.02,
			alpha = 0.1,
			hold = 0.4,
			to = MURK,
			edge = true,
		})
		-- the cloud inside it: dark below, light on top (drag 5: a fifth of the speed is the way)
		Fx.ring(ctx, g + UP * 0.8, "smoke", MURK:Lerp(VENOM, 0.25), 30, r * 4.4, {
			drag = 5,
			speed = { r * 1.4, r * 4.6 },
			spread = 5,
			life = { 0.8, 1.3 },
			sizeSeq = ns(0, 1.8, 0.25, 4.4, 1, 5.6),
			alphaSeq = ns(0, 0, 0.3, 0.1, 0.55, 0.45, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -40, 40 },
			emission = 0,
		})
		-- the mist that fills it between the ribs, seen through
		Fx.spray(ctx, CFrame.new(g + UP * r * 0.24), "smoke", VENOM:Lerp(MURK, 0.1), 30, {
			area = V(r * 0.9, r * 0.35, r * 0.9),
			normal = Enum.NormalId.Top,
			spread = 80,
			speed = { r * 0.4, r * 1.8 },
			drag = 5,
			life = { 0.75, 1.1 },
			sizeSeq = ns(0, r * 0.2, 0.28, r * 0.7, 1, r * 0.8),
			alphaSeq = ns(0, 0.6, 0.25, 0.4, 0.65, 0.5, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -50, 50 },
			emission = 0.12,
		})
	end)
end

pieces.venomSnare_spores = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	SgKit.after(SWELL, function()
		Fx.spray(ctx, CFrame.new(g + UP * 1.5), "poisonBubble", VENOM, 20, {
			spread = 42,
			speed = { 20, 40 },
			accel = V(0, -56, 0),
			life = { 0.6, 1.05 },
			size = { 1.9, 1 },
			rot = { 0, 360 },
			rotSpeed = { -120, 120 },
		})
		Fx.spray(ctx, CFrame.new(g + UP * 1.5), "debris", SKIN_DARK, 14, {
			spread = 60,
			speed = { 18, 34 },
			accel = V(0, -56, 0),
			life = { 0.5, 0.9 },
			size = { 1.5, 0.9 },
			alpha = { 0, 0.4 },
			rot = { 0, 360 },
			rotSpeed = { -500, 500 },
			emission = 0,
		})
		-- spores hang over the whole reach and past it
		Fx.spray(ctx, CFrame.new(g + UP * 1.5), "glow", VENOM, 40, {
			spread = 85,
			speed = { r * 1.5, r * 5.5 },
			drag = 4,
			accel = V(0, -0.6, 0),
			life = { 0.9, 1.7 },
			sizeSeq = ns(0, 0.5, 0.2, 0.85, 1, 0.3),
			alphaSeq = ns(0, 0, 0.6, 0.2, 1, 1),
			emission = 0.45,
		})
	end)
end

pieces.venomSnare_mist = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = ctx.radius
	SgKit.after(SWELL + GROW, function()
		SgKit.disc(
			g,
			"swirl",
			r * 0.55,
			MURK,
			{ seconds = 1.8, from = 0.4, grow = 0.2, fadeIn = 0.05, alpha = 0.1, spin = 1.2, hold = 0.5 }
		)
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.5), "smoke", MURK:Lerp(VENOM, 0.4), 18, 1.1, {
			area = V(r * 1.4, 0.3, r * 1.4),
			spread = 70,
			speed = { 0.4, 1.6 },
			life = { 0.8, 1.2 },
			size = { 2.2, 3.6 },
			alphaSeq = ns(0, 1, 0.2, 0.4, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -20, 20 },
			emission = 0,
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.3), "poisonBubble", VENOM, 12, 1.3, {
			area = V(r * 0.8, 0.1, r * 0.8),
			spread = 12,
			speed = { 1.5, 4 },
			life = { 0.5, 0.9 },
			size = { 1.3, 1.6 },
			rot = { 0, 360 },
			exact = not ctx.simple,
		})
	end)
end

return { pieces = pieces }
