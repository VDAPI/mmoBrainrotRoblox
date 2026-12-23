--!strict
-- Prayer's pieces (Data/SkillFx/prayer). The motion: he sits down until 0.40, breathes at about 0.80, 1.68 and 2.40, gets up
-- after the channel. The event comes at the cast's start and its `d` is the channel; walking away ends the water at once.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local SEAT = 0.4 -- he sits
local BREATHS = { 0.8, 1.68, 2.4 }
local WIDE = 8 -- the water's radius
local GONE = 0.7 -- seconds it draws together at the end

local WATER = Color3.fromRGB(126, 190, 255)
local PALE = Color3.fromRGB(206, 232, 255)
local GOLD = c.HOLY_PALE

type Still = { at: Vector3, d: number, alive: () -> boolean }

-- Where he sits, how long, and whether he still does.
local function seat(ctx: Fx.Ctx): Still
	local model = ctx.target or ctx.caster
	local first = SgKit.root(model)
	local start = if first then first.Position else ctx.at or Vector3.zero
	return {
		at = SgKit.ground(start),
		d = math.max(0.6, ctx.seconds),
		alive = function(): boolean
			local r = SgKit.root(model)
			return r ~= nil and SgKit.flat(r.Position - start).Magnitude < 2
		end,
	}
end

-- A Follow of a fixed point that ends with the prayer.
local function here(s: Still, up: number): () -> CFrame?
	return function(): CFrame?
		return if s.alive() then CFrame.new(s.at + UP * up) else nil
	end
end

pieces.prayer_water = function(ctx: Fx.Ctx)
	local s = seat(ctx)
	-- drops pushed aside as he goes down
	Fx.ring(ctx, s.at + UP * 0.4, "spark", PALE, 20, 17, {
		drag = 3,
		life = { 0.3, 0.5 },
		size = { 1.8, 0.4 },
		parallel = true,
	})
	local function sheet(key: string, reach: number, color: Color3, alpha: number, spin: number, lift: number)
		return SgKit.disc(s.at, key, reach, color, {
			seconds = s.d + 0.3,
			from = 0.1,
			grow = SEAT / s.d,
			fadeIn = 0.15,
			alpha = alpha,
			hold = s.d / (s.d + 0.3),
			spin = spin,
			lift = lift,
		})
	end
	local stops = {
		sheet("glow", WIDE * 1.35, WATER, 0.05, 0, 0.1),
		sheet("dustRing", WIDE, PALE, 0.6, 0.12, 0.16),
	}
	-- glints that open and close on the water
	Fx.stream(ctx, here(s, 0.35), "spark", PALE, 26, s.d - 0.2, {
		area = V(WIDE * 1.4, 0.05, WIDE * 1.4),
		speed = { 0, 0.2 },
		life = { 0.4, 0.8 },
		sizeSeq = ns(0, 0, 0.5, 2, 1, 0),
		rot = { 88, 92 },
		emission = 0.7,
	})
	Fx.light(ctx, s.at + UP * 3, WATER, 22, 1.3, s.d)
	local ended = false
	local function finish(calm: boolean)
		if ended then
			return
		end
		ended = true
		if not calm then
			for _, stop in stops do
				stop()
			end
		end
		-- it draws together to the middle, or breaks into small waves at once when he was moved
		SgKit.disc(s.at, "ring", if calm then 1 else WIDE, PALE, {
			seconds = if calm then GONE else 0.35,
			from = if calm then WIDE else 0.6,
			grow = 1,
			fadeIn = 0.03,
			alpha = 0.2,
			lift = 0.2,
		})
		Fx.ring(ctx, s.at + UP * 0.4, "spark", PALE, if calm then 14 else 26, if calm then 6 else 18, {
			drag = 2.5,
			life = { 0.4, 0.7 },
			size = { 1.6, 0.3 },
			parallel = true,
		})
	end
	SgKit.over(s.d - 0.05, function(): boolean?
		if not s.alive() then
			finish(false)
			return false
		end
		return nil
	end, function()
		finish(s.alive())
	end)
end

pieces.prayer_breath = function(ctx: Fx.Ctx)
	local s = seat(ctx)
	local function out(at: number, reach: number, first: boolean)
		if at > s.d - 0.25 then
			return
		end
		SgKit.after(at, function()
			if not s.alive() then
				return
			end
			-- the circle that a breath sends over the water
			SgKit.disc(s.at, "ring", reach, PALE:Lerp(WATER, 0.5), {
				seconds = 0.72,
				from = 0.1,
				grow = 0.95,
				fadeIn = 0.03,
				alpha = 0.02,
				hold = 0.4,
				to = WATER,
				lift = 0.24,
			})
			if first then
				Fx.pop(ctx, s.at + UP * 1, "glow", PALE, 7, 0.2, { emission = 0.5, zOffset = 0 })
				return
			end
			-- a low crest of light goes with it and falls back
			Fx.ring(ctx, s.at + UP * 0.4, "spark", PALE, 34, reach * 1.5, {
				colorSeq = Fx.cs(c.HOLY_CREAM, PALE, WATER, 0.4),
				normal = Enum.NormalId.Front,
				drag = 1.2,
				spread = 8,
				accel = V(0, -4, 0),
				life = { 0.6, 0.85 },
				sizeSeq = ns(0, 1.2, 0.5, 2.6, 1, 0.8),
				emission = 0.6,
			})
			-- the light in him at the breath
			Fx.spray(ctx, s.at + UP * 2.6, "glow", GOLD, 1, {
				speed = { 0, 0 },
				life = { 0.8, 0.8 },
				sizeSeq = ns(0, 3, 0.35, 7, 1, 8),
				alphaSeq = ns(0, 0.6, 0.35, 0.45, 1, 1),
				exact = true,
				emission = 0.5,
			})
		end)
	end
	out(SEAT, WIDE * 0.7, true)
	for i, at in BREATHS do
		out(at, WIDE * (1.05 + i * 0.12), false)
		-- breathing in, before it: the water lets its drops go up
		if at < s.d then
			SgKit.after(at - 0.36, function()
				Fx.stream(ctx, here(s, 0.4), "spark", PALE, 90, 0.4, {
					colorSeq = Fx.cs(WATER, PALE, GOLD, 0.45),
					area = V(WIDE * 1.5, 0.1, WIDE * 1.5),
					dir = UP,
					spread = 3,
					speed = { 5, 11 },
					drag = 1.3,
					life = { 0.7, 1.2 },
					sizeSeq = ns(0, 0.8, 0.3, 2, 1, 0.5),
					alphaSeq = ns(0, 0.2, 0.6, 0.2, 1, 1),
					parallel = true,
					emission = 0.65,
				})
			end)
		end
	end
end

pieces.prayer_hands = function(ctx: Fx.Ctx)
	local s = seat(ctx)
	local model = ctx.target or ctx.caster
	for _, side in { "l", "r" } do
		local hand = SgKit.follow(model, side)
		local function palm(): CFrame?
			return if s.alive() then hand() else nil
		end
		SgKit.after(SEAT, function()
			Fx.stream(ctx, palm, "glow", GOLD, 26, s.d - SEAT - 0.1, {
				colorSeq = Fx.cs(PALE, GOLD, GOLD, 0.5),
				speed = { 0, 0.6 },
				life = { 0.2, 0.32 },
				size = { 1.7, 0.8 },
				alpha = { 0.3, 1 },
				locked = true,
				emission = 0.6,
			})
		end)
		-- with every breath in a thread of light winds from the water's edge into the palm
		for i, at in BREATHS do
			if at < s.d and not ctx.simple then
				local a = (if side == "l" then math.pi else 0) + (i - 2) * 0.9
				SgKit.after(at - 0.36, function()
					SgKit.ribbon(
						function(u: number): Vector3?
							local p = palm()
							if not p then
								return nil
							end
							local turn = a + u * 1.5
							local r = WIDE * 0.75 * (1 - u) ^ 1.3
							local away = s.at + V(math.cos(turn) * r, 0.3 + 2.6 * u * u, math.sin(turn) * r)
							return away:Lerp(p.Position, u * u)
						end,
						0.42,
						PALE,
						{
							beams = 1,
							band = 0.15,
							width = 0.5,
							life = 0.45,
							to = GOLD,
							emission = 0.6,
							brightness = 1.2,
							head = 0.3,
						}
					)
				end)
			end
		end
	end
end

return { pieces = pieces }
