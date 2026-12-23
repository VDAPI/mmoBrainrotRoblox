--!strict
-- Shield of Faith's pieces (Data/SkillFx/shieldOfFaith). The motion: the left hand takes the light off the weapon's head at
-- 0.09, the forearm stands up like a great shield at the hit (0.20) and the body leans into its weight at 0.27.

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

local WIDE = 4.6 -- the pavise
local TALL = 6.8
local AHEAD = 2.3 -- studs before the shielded one
local FALL = 0.05 -- it drops into its place
local BLOW = 0.12 -- seconds after the hit it takes the test blow
local CLOSE = 0.55 -- it breaks up into the small plates that go round him
local PLATE = 1.75 -- studs, how tall those are
local ROUND = 3 -- how far out they go
local LEAF = Color3.fromRGB(255, 244, 214)

-- One shield: two leaves with a point below, bent back by `bend` degrees from the ridge; `bars`: a brass rim above and along
-- the point. Local frame: its lower point at the origin, X right, Y up, -Z its face.
local function forge(wide: number, tall: number, clear: number, bend: number, bars: boolean): ({ BasePart }, { CFrame })
	local parts, at = {}, {}
	local thick = math.max(0.12, tall * 0.02)
	local function add(shape: string, size: Vector3, f: CFrame)
		parts[#parts + 1] = Pool.part(shape, LEAF, size, Enum.Material.SmoothPlastic, clear)
		at[#at + 1] = f
	end
	local function bar(a: Vector3, b: Vector3)
		local size = V(0.17, 0.17, (b - a).Magnitude + 0.1)
		parts[#parts + 1] = Pool.part("Block", c.BRASS, size, Enum.Material.Metal, 0)
		at[#at + 1] = CFrame.lookAt((a + b) / 2, b, Vector3.zAxis)
	end
	for _, s in { -1, 1 } do
		local bent = CFrame.Angles(0, -s * math.rad(bend), 0)
		add("Block", V(wide / 2, tall * 0.6, thick), bent * CFrame.new(s * wide / 4, tall * 0.7, 0))
		add(
			"Wedge",
			V(thick, tall * 0.4, wide / 2),
			bent * CFrame.fromMatrix(V(s * wide / 4, tall * 0.2, 0), V(0, 0, -s), V(0, -1, 0), V(-s, 0, 0))
		)
		if bars then
			bar(Vector3.zero, (bent * CFrame.new(s * wide / 2, tall * 0.4, 0)).Position)
			bar(V(0, tall, 0), (bent * CFrame.new(s * wide / 2, tall, 0)).Position)
		end
	end
	return parts, at
end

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
	-- it drops the last studs into the ground, gives under the blow and swings back
	local function face(): CFrame?
		local f = base()
		if not f then
			return nil
		end
		local t = now - BLOW
		local lean = if t > 0 and t < 0.3 then math.sin(t / 0.3 * math.pi) else 0
		local up = 3 * (1 - math.clamp(now / FALL, 0, 1)) ^ 2
		return f * CFrame.new(0, up - 0.1, -AHEAD + 0.4 * lean) * CFrame.Angles(math.rad(6) * lean, 0, 0)
	end
	-- the pavise: two pale leaves of light one sees through, flat above, a point below
	local parts, at = forge(WIDE, TALL, 0.7, 16, false)
	local function put(clear: number): boolean
		local f = face()
		if not f then
			return false
		end
		for i, part in parts do
			part.CFrame = f * at[i]
			part.Transparency = clear
		end
		return true
	end
	put(0.7)
	SgKit.over(CLOSE + 0.12, function(_u: number, t: number): boolean?
		-- (brightest as it lands and as the blow strikes)
		local lit = math.max(1 - t / 0.12, if t > BLOW then 1 - (t - BLOW) / 0.15 else 0, 0)
		return if put(0.7 - 0.3 * lit + 0.3 * math.clamp((t - CLOSE) / 0.12, 0, 1)) then nil else false
	end, function()
		for _, part in parts do
			Pool.release(part)
		end
	end)
	-- its rim and its ridge: straight lines with hard corners
	local x, z = WIDE / 2 * math.cos(math.rad(16)), WIDE / 2 * math.sin(math.rad(16))
	local low, shoulder, top = V(0, 0, -0.12), TALL * 0.4, V(0, TALL, -0.12)
	local lines = { { low, top + UP * 0.35 } }
	for _, s in { -1, 1 } do
		table.insert(lines, { low, V(s * x, shoulder, z - 0.12) })
		table.insert(lines, { V(s * x, shoulder - 0.1, z - 0.12), V(s * x, TALL, z - 0.12) })
		table.insert(lines, { V(s * (x + 0.12), TALL, z - 0.12), top })
	end
	for i, line in lines do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if i == 1 then c.HOLY_PALE else c.BRASS, {
			core = true,
			width = if i == 1 then 0.34 else 0.3,
			seconds = CLOSE + 0.08,
			hold = 0.85,
			emission = 0.6,
			brightness = 1.25,
			follow = function(): (Vector3?, Vector3?)
				local f = face()
				if not f then
					return nil, nil
				end
				return f:PointToWorldSpace(line[1]), f:PointToWorldSpace(line[2])
			end,
		})
	end
	-- the test blow: a short ripple, sparks off the ridge
	SgKit.after(BLOW, function()
		local f = face()
		if not f then
			return
		end
		SgKit.standDisc(function(): Vector3?
			local q = face()
			return if q then q.Position + UP * TALL * 0.66 + look * 0.5 else nil
		end, "ring", 1.9, c.HOLY_CREAM, { normal = look, seconds = 0.22, from = 0.2, grow = 0.9, alpha = 0.1 })
		Fx.spray(ctx, f.Position + UP * TALL * 0.66 + look * 0.6, "spark", c.HOLY_PALE, 18, {
			dir = look,
			spread = 70,
			speed = { 12, 26 },
			drag = 3,
			life = { 0.3, 0.55 },
			sizeSeq = ns(0, 1.1, 0.3, 2.2, 1, 0.4),
			squash = -0.45,
			accel = V(0, -20, 0),
			parallel = true,
		})
	end)
end

-- What guards him from then on: small shields of the same make going round him until the last of the ward is spent.
pieces.shieldOfFaith_motes = function(ctx: Fx.Ctx)
	local base = stand(ctx)
	local model = ctx.target or ctx.caster
	local usual = math.max(2, tonumber(ctx.skill.duration) or 8)
	SgKit.after(CLOSE - 0.03, function()
		local first = base()
		if not first or not model then
			return
		end
		local n = if ctx.simple then 3 else 4
		local plates = {}
		for k = 1, n do
			local parts, at = forge(PLATE * 0.75, PLATE, 0.15, 14, true)
			plates[k] = { parts = parts, at = at }
		end
		local seen = false
		local from = first * CFrame.new(0, TALL * 0.4, -AHEAD)
		SgKit.over(usual * 2, function(_u: number, t: number): boolean?
			local f = base()
			if not f then
				return false
			end
			local on = EffectStack.decodeSources(model:GetAttribute("EffectSources")).shield == "shieldOfFaith"
			if (seen and not on) or (not seen and t > usual - CLOSE) then
				return false
			end
			seen = seen or on
			-- out of the broken pavise to their places round him, then slowly on
			local out = 1 - (1 - math.clamp(t / 0.3, 0, 1)) ^ 2
			for k, plate in plates do
				local a = (k - 0.5) / n * math.pi * 2 + t * 1.15
				local seat = f
					* CFrame.Angles(0, a, 0)
					* CFrame.new(0, 2.1 + 0.18 * math.sin(t * 2.2 + k * 1.7), -ROUND)
				local place = from:Lerp(seat, out)
				for i, part in plate.parts do
					part.CFrame = place * plate.at[i]
				end
			end
			return nil
		end, function()
			local f = base()
			for _, plate in plates do
				for _, part in plate.parts do
					Pool.release(part)
				end
			end
			-- spent: they scatter in chips of light
			if f then
				Fx.spray(ctx, f.Position + UP * 3, "spark", c.HOLY_PALE, 16, {
					area = V(5, 1.5, 5),
					speed = { 4, 10 },
					life = { 0.3, 0.55 },
					size = { 1.4, 0.3 },
					accel = V(0, -14, 0),
				})
			end
		end)
	end)
	SgKit.after(CLOSE, function()
		-- chips of the pavise circling up round him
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
			80,
			0.5,
			{
				speed = { 0.5, 2 },
				life = { 0.4, 0.7 },
				size = { 1.1, 0.2 },
				colorSeq = Fx.cs(c.HOLY_CREAM, c.HOLY_PALE, c.HOLY, 0.4),
				accel = V(0, 3, 0),
			}
		)
	end)
end

return { pieces = pieces }
