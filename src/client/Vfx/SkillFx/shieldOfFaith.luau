--!strict
-- Shield of Faith's pieces (Data/SkillFx/shieldOfFaith). The motion: the left hand takes the light off the weapon's head at
-- 0.09, the forearm stands up like a great shield at the hit (0.20) and the body leans into its weight at 0.27.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local WIDE = 2.7 -- half the shield
local TALL = 7.6
local AHEAD = 2.3 -- studs before the shielded one
local BLOW = 0.09 -- seconds after the hit it takes the test blow
local CLOSE = 0.42 -- it begins to close into the dome

-- The share (0..1) of `seconds` that has passed since the call, read every frame.
local function clock(seconds: number): () -> number
	local now = 0
	SgKit.over(seconds, function(u: number): boolean?
		now = u
		return nil
	end)
	return function(): number
		return now
	end
end

-- The shielded one's feet, the shield's level frame before him (following him, always the same way).
local function stand(ctx: Fx.Ctx): () -> CFrame?
	local model = ctx.target or ctx.caster
	local look = Fx.look(ctx)
	return function(): CFrame?
		local f = SgKit.point(model, "feet")
		return if f then CFrame.lookAt(f, f + look) else nil
	end
end

pieces.shieldOfFaith_take = function(ctx: Fx.Ctx)
	local tip, hand = Fx.follow(ctx, "tip"), Fx.follow(ctx, "l")
	local taken = clock(math.min(0.09, ctx.seconds * 0.5))
	-- the light slides off the weapon into the hand
	local function light(): CFrame?
		local a, b = tip(), hand()
		return if a and b then a:Lerp(b, taken()) else nil
	end
	local live = math.max(0.05, ctx.seconds - 0.03)
	Fx.stream(ctx, light, "glow", c.HOLY_CREAM, 80, live, {
		speed = { 0, 0.3 },
		life = { 0.1, 0.15 },
		size = { 2, 0.7 },
		alpha = { 0.2, 1 },
		emission = 0.7,
	})
	Fx.stream(ctx, light, "spark", c.HOLY_PALE, 90, live, {
		speed = { 1, 5 },
		life = { 0.18, 0.3 },
		size = { 0.6, 0.1 },
	})
	-- an upright edge grows from the hand
	SgKit.after(0.1, function()
		local grow = clock(math.max(0.05, ctx.seconds - 0.1))
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.HOLY_PALE, {
			core = true,
			width = 0.45,
			width1 = 0.15,
			seconds = math.max(0.05, ctx.seconds - 0.1),
			hold = 0.9,
			follow = function(): (Vector3?, Vector3?)
				local h = hand()
				if not h then
					return nil, nil
				end
				local l = 0.3 + 1.7 * grow()
				return h.Position - UP * l, h.Position + UP * l
			end,
		})
	end)
end

pieces.shieldOfFaith_plant = function(ctx: Fx.Ctx)
	local f = stand(ctx)()
	if not f then
		return
	end
	local foot = (f * CFrame.new(0, 0.5, -AHEAD)).Position
	-- its lower end strikes the ground
	Fx.pop(ctx, foot, "rays", c.HOLY_CREAM, 4.4, 0.08)
	Fx.light(ctx, foot + UP * 2.5, c.HOLY_PALE, 15, 1.6, 0.5)
	Fx.ring(ctx, foot, "smoke", c.DUST:Lerp(c.HOLY_CREAM, 0.3), 16, 13, {
		life = { 0.45, 0.75 },
		sizeSeq = ns(0, 0.9, 1, 2.4),
		alphaSeq = ns(0, 0.35, 0.5, 0.55, 1, 1),
		drag = 4.5,
		rot = { 0, 360 },
		emission = 0.1,
	})
	-- the shielded one lights up
	Fx.spray(ctx, f.Position + UP * 2.9, "glow", c.HOLY_PALE, 1, {
		speed = { 0, 0 },
		life = { 0.55, 0.55 },
		sizeSeq = ns(0, 5, 0.4, 7, 1, 7.4),
		alphaSeq = ns(0, 0.45, 0.4, 0.55, 1, 1),
		exact = true,
		emission = 0.5,
	})
end

pieces.shieldOfFaith_pavise = function(ctx: Fx.Ctx)
	local base = stand(ctx)
	local first = base()
	if not first then
		return
	end
	local look = first.LookVector
	local now = 0
	SgKit.over(1, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	-- it gives under the blow, then swings back
	local function lean(): number
		local t = now - BLOW
		return if t > 0 and t < 0.3 then 0.55 * math.sin(t / 0.3 * math.pi) else 0
	end
	local function face(): CFrame?
		local f = base()
		return if f then f * CFrame.new(0, 0, -AHEAD + lean()) else nil
	end
	-- the almond: two bent sides and a ridge standing out of the middle; an inner border
	local function side(s: number, k: number): { Vector3 }
		local low, high = TALL * (0.5 - 0.5 * k), TALL * (0.5 + 0.5 * k)
		return {
			V(0, low, -0.35),
			V(s * WIDE * 0.62 * k, low + (high - low) * 0.3, -0.1),
			V(s * WIDE * k, low + (high - low) * 0.68, 0.25),
			V(s * WIDE * 0.66 * k, low + (high - low) * 0.93, 0.1),
			V(0, high, -0.35),
		}
	end
	local function border(k: number, width: number, color: Color3, simple: boolean?)
		SgKit.shell(face, { side(-1, k), side(1, k) }, color, {
			width = width,
			seconds = CLOSE,
			grow = 0.11,
			hold = 0.75,
			alpha = 0.02,
			brightness = 1.25,
			emission = 0.8,
			simple = simple,
		})
	end
	border(1, 0.36, c.HOLY_PALE)
	if not ctx.simple then
		border(0.76, 0.2, c.HOLY)
	end
	SgKit.shell(face, { { V(0, 0.6, -0.4), V(0, TALL * 0.5, -0.75), V(0, TALL - 0.4, -0.4) } }, c.HOLY_PALE, {
		width = 0.3,
		seconds = CLOSE,
		grow = 0.11,
		hold = 0.75,
	})
	-- its field (the petal's own shape is a shield, its point down)
	SgKit.standDisc(
		function(): Vector3?
			local f = face()
			return if f then f.Position + UP * TALL * 0.51 else nil
		end,
		"petal",
		TALL * 0.56,
		c.HOLY,
		{
			normal = look,
			seconds = CLOSE + 0.2,
			alpha = 0.35,
			fadeIn = 0.1,
			from = 0.6,
			grow = 0.18,
		}
	)
	-- the test blow: a ripple over its face, sparks off it
	SgKit.after(BLOW, function()
		local f = face()
		if not f then
			return
		end
		SgKit.standDisc(function(): Vector3?
			local q = face()
			return if q then q.Position + UP * TALL * 0.6 + look * 0.5 else nil
		end, "ring", 3.4, c.HOLY_CREAM, { normal = look, seconds = 0.32, from = 0.15, grow = 0.85, alpha = 0.1 })
		Fx.spray(ctx, f.Position + UP * TALL * 0.6 + look * 0.6, "spark", c.HOLY_PALE, 16, {
			dir = look,
			spread = 65,
			speed = { 9, 20 },
			drag = 3,
			life = { 0.3, 0.5 },
			sizeSeq = ns(0, 0.9, 0.3, 1.8, 1, 0.3),
			squash = -0.45,
			accel = V(0, -20, 0),
			parallel = true,
		})
	end)
	-- its sides bend round him and close into a dome (the shield's own loop goes on from here)
	SgKit.after(CLOSE + 0.02, function()
		local lists = {}
		for i = 1, 5 do
			local a = math.rad((i - 3) * 72)
			local list = {}
			for k = 0, 4 do
				local u = k / 4
				local rr = 3 * (0.05 + 0.95 * math.cos(u * math.pi / 2))
				local b = a + math.rad(40) * u
				table.insert(list, V(math.sin(b) * rr, 0.2 + 6.4 * math.sin(u * math.pi / 2), -math.cos(b) * rr))
			end
			lists[i] = list
		end
		SgKit.shell(base, lists, c.HOLY_PALE, {
			width = 0.3,
			seconds = 0.7,
			grow = 0.1,
			hold = 0.45,
			alpha = 0.1,
			emission = 0.7,
			simple = ctx.simple,
		})
	end)
end

pieces.shieldOfFaith_motes = function(ctx: Fx.Ctx)
	local base = stand(ctx)
	SgKit.after(CLOSE, function()
		-- chips of the shield circling up round him
		local turn = clock(0.5)
		Fx.stream(
			ctx,
			function(): CFrame?
				local f = base()
				if not f then
					return nil
				end
				local a = turn() * math.pi * 3 + (if SgKit.rng:NextNumber() < 0.5 then math.pi else 0)
				return f * CFrame.new(math.cos(a) * 2.7, 0.5 + 5 * turn(), math.sin(a) * 2.7)
			end,
			"spark",
			c.HOLY_PALE,
			90,
			0.5,
			{
				speed = { 0.5, 2 },
				life = { 0.45, 0.8 },
				size = { 0.85, 0.1 },
				colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.4),
				accel = V(0, 3, 0),
			}
		)
	end)
end

return { pieces = pieces }
