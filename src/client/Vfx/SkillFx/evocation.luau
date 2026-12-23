--!strict
-- Evocation's pieces (Data/SkillFx/evocation). The motion: curled (0.14), pulled up by the chest (0.27), hung 1.3 studs over the
-- ground at the hit (0.40); then a loop of 1.6 s with two breaths (hands to the chest at 0.90, a smaller one at 1.70) until
-- the channel ends, the landing 0.42 s after it. The impact comes with the cast's start (the channel's `d` runs from there).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local BLUE = Color3.fromHex("#6FA8FF")
local PALE = Color3.fromHex("#E2EEFF")
local DEEP = Color3.fromHex("#3E5BE0")
local SEQ = Fx.cs(PALE, BLUE, DEEP, 0.35)

local STREAMS = 6
local RADIUS = 3.4
local POOL = 5 -- the sheet of mana under the mage
local TALL = 13
local GATHER = 0.4 -- the hit
local START = 0.36 -- the streams let go with the body
local LOOP_FROM, LOOP = 0.4, 1.6
local BREATHS = { 0.5, 1.3 } -- seconds into the loop
local STRONG = { 1, 0.65 }

-- The breaths of a channel of `seconds`: when, how strong.
local function breathsOf(seconds: number): { { at: number, k: number } }
	local list = {}
	local from = LOOP_FROM
	while from < seconds do
		for i, into in BREATHS do
			if from + into < seconds - 0.05 then
				table.insert(list, { at = from + into, k = STRONG[i] })
			end
		end
		from += LOOP
	end
	return list
end

local function secondsOf(ctx: Fx.Ctx): number
	return math.clamp(ctx.seconds, 1, 20)
end

local function living(ctx: Fx.Ctx): () -> boolean
	local caster = ctx.caster
	local humanoid = if caster then caster:FindFirstChildOfClass("Humanoid") else nil
	return function(): boolean
		return caster ~= nil and caster.Parent ~= nil and (humanoid == nil or humanoid.Health > 0)
	end
end

local function around(ctx: Fx.Ctx, where: string, up: number): SgKit.Follow
	local live = living(ctx)
	local p = Fx.point(ctx, where, up)
	return function(): CFrame?
		local at = if live() then p() else nil
		return if at then CFrame.new(at) else nil
	end
end

-- (a channel has no cast pieces of its own: the event comes with the cast, so this one plays until the hit)
pieces.evocation_puddle = function(ctx: Fx.Ctx)
	local feet = around(ctx, "feet", 0.25)
	-- drops trembling on the ground, then coming off it
	Fx.stream(ctx, feet, "glow", BLUE, 95, GATHER - 0.05, {
		colorSeq = SEQ,
		shape = "disc",
		area = V(RADIUS * 2, 0.1, RADIUS * 2),
		spread = 4,
		speed = { 0.2, 1 },
		accel = V(0, 14, 0),
		life = { 0.25, 0.4 },
		sizeSeq = ns(0, 0.5, 0.6, 1.5, 1, 0.8),
		alphaSeq = ns(0, 0.5, 0.2, 0.1, 1, 0.8),
	})
	SgKit.after(0.1, function()
		Fx.gather(ctx, around(ctx, "chest", 0.3), "glow", PALE, 5, 60, math.max(0.05, GATHER - 0.17), {
			spread = 0,
			colorSeq = Fx.cs(DEEP, BLUE, PALE),
			life = { 0.16, 0.24 },
			size = { 1.2, 0.5 },
		})
	end)
end

pieces.evocation_rain = function(ctx: Fx.Ctx)
	local seconds = secondsOf(ctx)
	local feet, chest = around(ctx, "feet", 0.15), around(ctx, "chest", 0.3)
	local breaths = breathsOf(seconds)
	local now = 0
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	-- how far the streams are bent into the chest now: they lean in, are swallowed, and let go again
	local function bent(): number
		local most = 0
		for _, b in breaths do
			local t = now - b.at
			local k = if t < -0.32 or t > 0.45
				then 0
				elseif t < 0 then math.sin((1 + t / 0.32) * math.pi / 2) ^ 2
				else (1 - t / 0.45) ^ 2
			most = math.max(most, k * (0.55 + 0.45 * b.k))
		end
		return most
	end
	local function under(): Vector3?
		local f = feet()
		return if f then f.Position else nil
	end
	-- a sheet of mana: a deep middle, an uneven shore
	for i, key in { "glow", "dustRing" } do
		SgKit.disc(ctx.at or Vector3.zero, key, if i == 1 then POOL * 1.3 else POOL, if i == 1 then DEEP else BLUE, {
			seconds = seconds,
			from = 0.1,
			grow = GATHER / seconds,
			fadeIn = 0.08,
			alpha = if i == 1 then 0.05 else 0.35,
			spin = if i == 1 then 0 else 0.25,
			hold = 0.93,
			follow = under,
			lift = 0.08 + i * 0.04,
		})
	end
	-- waves on it: one runs out as he lets go of the ground and after every breath, one runs in to him with the breath
	local function wave(at: number, inward: boolean)
		SgKit.after(at, function()
			local p = under()
			if not p then
				return
			end
			SgKit.disc(p, "ring", if inward then 0.8 else POOL, PALE, {
				seconds = if inward then 0.4 else 0.75,
				from = if inward then POOL / 0.8 else 0.12,
				grow = 0.95,
				fadeIn = 0.06,
				alpha = 0.35,
				hold = 0.4,
				to = BLUE,
				follow = under,
				edge = true,
				lift = 0.2,
			})
		end)
	end
	wave(0, false)
	for _, b in breaths do
		wave(b.at - 0.4, true)
		wave(b.at + 0.05, false)
	end
	SgKit.after(START, function()
		local left = seconds - START
		for i = 1, STREAMS do
			if ctx.simple and i % 2 == 0 then
				continue
			end
			local base = i / STREAMS * math.pi * 2
			local tall = TALL * (if i % 2 == 0 then 0.78 else 1)
			local function stream(u: number): Vector3?
				local f, heart = feet(), chest()
				if not f or not heart then
					return nil
				end
				local a = base + 0.5 * now
				local out = V(math.cos(a), 0, math.sin(a))
				-- straight up, leaning out a little; or up, over and into the chest
				local free = f.Position + out * RADIUS * (1 + 0.12 * u) + UP * tall * u
				local v = 1 - u
				local turn = f.Position + out * RADIUS * 1.25 + UP * 7.5
				local drunk = (f.Position + out * RADIUS) * v * v + turn * 2 * v * u + heart.Position * u * u
				return free:Lerp(drunk, bent())
			end
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if i % 3 == 0 then PALE else BLUE, {
				-- thinning to nothing at its end
				width = 0.8,
				width1 = 0,
				seconds = left,
				-- drops running up: each a bright head and a thinning tail
				wrap = 3.4,
				speed = 2.6 + 0.35 * (i % 3),
				brightness = 1.35,
				emission = 0.7,
				alphaSeq = ns(0, 1, 0.09, 0.05, 0.85, 0.1, 1, 1),
				path = { fn = stream, u0 = 0, u1 = 1, grow = 0.22 },
			})
		end
	end)
end

pieces.evocation_breath = function(ctx: Fx.Ctx)
	local seconds = secondsOf(ctx)
	local chest = around(ctx, "chest", 0.3)
	for _, b in breathsOf(seconds) do
		-- the drops round him stop in the air for a moment...
		SgKit.after(b.at - 0.24, function()
			local f = chest()
			if f then
				Fx.spray(ctx, f.Position, "glow", BLUE, 30, {
					colorSeq = ColorSequence.new(PALE, BLUE),
					shape = "sphere",
					surface = true,
					area = Vector3.one * (9 * b.k + 1),
					speed = { 0, 0 },
					life = { 0.11, 0.13 },
					size = { 1.9, 1.9 },
					alphaSeq = ns(0, 0.2, 0.2, 0, 1, 0),
					emission = 0.7,
				})
			end
		end)
		-- ...then all pour into his chest
		SgKit.after(b.at - 0.13, function()
			Fx.gather(ctx, chest, "glow", BLUE, 4.5 * b.k + 0.5, 340, 0.08, {
				spread = 0,
				colorSeq = Fx.cs(BLUE, PALE, PALE),
				life = { 0.1, 0.15 },
				size = { 1.8, 0.8 },
				parallel = true,
				squash = -0.6,
				emission = 0.7,
			})
		end)
		-- ...and swallowed
		SgKit.after(b.at, function()
			local f = chest()
			if not f then
				return
			end
			Fx.pop(ctx, f.Position, "glow", PALE, 8 * b.k, 0.12, { emission = 0.6 })
			Fx.light(ctx, f.Position + UP, ctx.color, 16, 2.2 * b.k, 0.5)
			Fx.spray(ctx, f.Position, "spark", PALE, 16, {
				speed = { 9, 18 },
				life = { 0.3, 0.5 },
				size = { 1.3 * b.k + 0.3, 0.3 },
				to = BLUE,
				parallel = true,
				squash = -0.5,
				drag = 2,
			})
		end)
	end
end

pieces.evocation_drops = function(ctx: Fx.Ctx)
	local seconds = secondsOf(ctx)
	SgKit.after(START, function()
		local left = seconds - START
		local feet = around(ctx, "feet", 0.3)
		-- single drops between the streams
		Fx.stream(ctx, feet, "glow", BLUE, 80, left, {
			colorSeq = SEQ,
			shape = "disc",
			area = V(RADIUS * 2.6, 0.1, RADIUS * 2.6),
			spread = 3,
			speed = { 5, 13 },
			life = { 0.6, 0.95 },
			sizeSeq = ns(0, 0.5, 0.15, 1.5, 1, 0.3),
			alphaSeq = ns(0, 0.2, 0.7, 0.3, 1, 1),
			emission = 0.7,
		})
		Fx.stream(ctx, feet, "spark", PALE, 60, left, {
			shape = "disc",
			area = V(RADIUS * 2.2, 0.1, RADIUS * 2.2),
			spread = 2,
			speed = { 14, 24 },
			life = { 0.4, 0.6 },
			size = { 3, 0.6 },
			to = BLUE,
			parallel = true,
			squash = -0.6,
		})
		-- the mage glows with it
		Fx.stream(ctx, around(ctx, "chest", 0), "glow", BLUE, 16, left, {
			area = V(1, 3, 1),
			speed = { 0, 0.5 },
			life = { 0.3, 0.4 },
			size = { 3.4, 4.4 },
			alphaSeq = ns(0, 1, 0.4, 0.68, 1, 1),
			locked = true,
			emission = 0.5,
		})
	end)
	-- what was still in the air falls back, and splashes
	SgKit.after(seconds, function()
		local f = around(ctx, "feet", 0)()
		if not f then
			return
		end
		Fx.spray(ctx, f.Position + UP * 7, "spark", BLUE, 48, {
			colorSeq = SEQ,
			area = V(RADIUS * 2.3, 6, RADIUS * 2.3),
			dir = -UP,
			spread = 3,
			speed = { 1, 6 },
			accel = V(0, -55, 0),
			life = { 0.35, 0.55 },
			size = { 2.2, 1.5 },
			alpha = { 0, 0.3 },
			parallel = true,
			squash = -0.6,
		})
		SgKit.after(0.36, function()
			Fx.spray(ctx, f.Position + UP * 0.3, "glow", BLUE, 24, {
				colorSeq = SEQ,
				shape = "disc",
				area = V(RADIUS * 2.4, 0.1, RADIUS * 2.4),
				spread = 40,
				speed = { 4, 9 },
				accel = V(0, -30, 0),
				life = { 0.3, 0.5 },
				size = { 1.4, 0.4 },
				alpha = { 0.1, 1 },
			})
		end)
	end)
end

return { pieces = pieces }
