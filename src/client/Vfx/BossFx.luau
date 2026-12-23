--!strict
-- The bosses' own effects for the peaks of a fight (bossy.efekty, docs/zespol/bossy/R01/walka.md section 4, 1-3): the
-- fury, the dragon's flight, the three great spells and the three rings of phase 3. Data/BossMotions names the piece of
-- an attack (`fx`), Controllers/CombatFxController runs it instead of the shared rings and rocks. Every boss has its own
-- picture: Morvane candles and souls, Azgor slag and furnace fire, Vaelgrath frost blades and icicles, Hrimvald ice
-- pillars and a blizzard, Grimrok (fury only) the beaten earth of the pit.
--   wind   from the telegraph to the blow. A blow that can be dodged builds only ON THE RIM of its area (candles, slag
--          mounds, frost teeth stand on the exact radius), so the ground telegraph and the safe centre stay clear; a
--          channel has no area and its wind is its clock: the last candle, the longest icicle, the eighth pillar = the
--          blow. The returned function ends it: `broken` = the players broke it (it falls apart, no blow).
--   blow   at the server's hit: the area is filled exactly, from the inner to the outer radius (or the strip), then it
--          clears within MAX_AFTER seconds. The fury and the channels strike every fighter where it stands.
-- Only pooled parts, holders and lights (Vfx/Pool, SgKit, LmKit) on the effect clock; a wind ends by itself when the
-- blow never comes or the caster is gone. Budget: LIMITS (tests/bossfx.spec runs every piece and measures it). Low
-- quality and far away (`simple`): the rim keeps `edge` of its pieces, everything inside is cut to the level's share.
-- Looks only: the areas, times and damage are the server's.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BossMotions = require(ReplicatedStorage.Shared.Data.BossMotions)
local BossTuning = require(ReplicatedStorage.Shared.Data.BossTuning)
local Clock = require(script.Parent.Clock)
local Library = require(script.Parent.Library)
local LmKit = require(script.Parent.LmKit)
local Pool = require(script.Parent.Pool)
local SgKit = require(script.Parent.SgKit)

local kit = Library.kit
local kp = kit.kp
local rng = LmKit.rng

export type Ctx = {
	at: Vector3, -- the area's centre on the ground (a strip: its near end)
	area: CFrame,
	r: number,
	ir: number,
	l: number,
	w: number,
	windup: number, -- seconds left to the blow
	caster: Model?,
	simple: boolean,
}
export type Stop = (broken: boolean) -> ()
type Piece = { wind: ((ctx: Ctx) -> Stop)?, blow: (ctx: Ctx) -> () }

local BossFx = {}

-- The most one piece may hold at once (its wind and its blow together), and the seconds after the blow by which
-- everything is back in the pools.
BossFx.LIMITS = table.freeze({
	high = table.freeze({ parts = 90, emitters = 16, surfaces = 6, lights = 5, particles = 420 }),
	low = table.freeze({ parts = 56, emitters = 16, surfaces = 6, lights = 0, particles = 200 }),
})
BossFx.MAX_AFTER = 3

local ARENA = BossTuning.arenaRadius
local UP = Vector3.yAxis
local TAU = math.pi * 2
local RING = 0.88 -- the bright line of ring.png as a share of the image's half width
local WHITE = Color3.new(1, 1, 1)
local ICE_MATERIAL = Enum.Material.Ice
local ROCK = Enum.Material.Basalt

-- Morvane
local WAX = Color3.fromHex("#D8CBA8")
local CANDLE = Color3.fromHex("#FFC46A")
local SOUL = Color3.fromHex("#7FF0DC")
local VIOLET = Color3.fromHex("#A66BFF")
local GRAVE = Color3.fromHex("#5B3F8F")
local ASHES = Color3.fromHex("#8D86A0")
-- Azgor (never a dark red light: gold, orange, charcoal)
local FURNACE = Color3.fromHex("#FFD27A")
local FIRE = Color3.fromHex("#FF9A3A")
local FIRE_END = Color3.fromHex("#FF6A1E")
local SLAG = Color3.fromHex("#2B2624")
local SOOT = Color3.fromHex("#3A3431")
-- Vaelgrath, Hrimvald
local FROST = Color3.fromHex("#BFEBFF")
local BLADE = Color3.fromHex("#8ED2F7")
local DEEP = Color3.fromHex("#4FA3DC")
local SNOW = Color3.fromHex("#EEF6FF")
local GLACIER = Color3.fromHex("#A9CFE8")
-- Grimrok
local EARTH = Color3.fromHex("#7A5F45")
local EARTH_DARK = Color3.fromHex("#4E3B2B")
local DUST = Color3.fromHex("#C9B08A")
local TORCH = Color3.fromHex("#FFB95A")

-- Helpers -------------------------------------------------------------------------------------------------------------

local function lite(simple: boolean): boolean
	return simple or SgKit.low()
end

-- Pieces that show WHERE the blow lands: 0.6 of them stay on low quality and far away.
local function edge(n: number, simple: boolean): number
	return if lite(simple) then math.ceil(n * 0.6) else n
end

local function amount(n: number, simple: boolean): number
	return SgKit.amount(n, simple)
end

local function around(a: number, r: number): Vector3
	return Vector3.new(math.cos(a) * r, 0, math.sin(a) * r)
end

-- `n` points evenly round `at` on radius `r`, each on the ground under it, with the direction outwards.
local function circle(
	at: Vector3,
	n: number,
	r: number,
	phase: number,
	fn: (spot: Vector3, out: Vector3, i: number) -> ()
)
	for i = 1, n do
		local a = phase + (i - 1) / n * TAU
		fn(kit.ground(at + around(a, r)), around(a, 1), i)
	end
end

local function upFrame(p: Vector3): CFrame
	return CFrame.new(p) -- an emitter's default direction is Top
end

local function gone(caster: Model?): boolean
	return caster ~= nil and (caster.Parent == nil or caster:GetAttribute("Dead") == true)
end

-- The middle of the caster's body over the ground (a big boss), else `height` over the area.
local function chest(ctx: Ctx, height: number): Vector3
	return ctx.at + Vector3.new(0, height, 0)
end

-- Runs a wind: `step(u, t)` every frame until the blow, the end (once) through `finish(broken)`.
local function windOver(ctx: Ctx, step: (u: number, t: number) -> (), finish: Stop): Stop
	local ended = false
	local function stop(broken: boolean)
		if not ended then
			ended = true
			finish(broken)
		end
	end
	-- the blow comes a moment after the wind is full (the network): held for GRACE, then it goes out by itself
	local GRACE = 0.6
	local total = ctx.windup + GRACE
	SgKit.over(total, function(_: number, t: number): boolean?
		if ended then
			return false
		end
		if gone(ctx.caster) then
			stop(true)
			return false
		end
		step(math.min(1, t / math.max(0.05, ctx.windup)), t)
		return nil
	end, function()
		stop(true)
	end)
	return stop
end

-- The thin bright line on exactly `radius` (a rim that says "to here").
local function line(at: Vector3, radius: number, color: Color3, seconds: number, from: number?)
	SgKit.disc(at, "ring", radius / RING, color, {
		seconds = seconds,
		from = from or 1,
		grow = if from then 0.8 else 0.05,
		alpha = 0.05,
		lift = 0.35,
	})
end

-- A crystal blade: two wedges back to back thrust out of the ground, leaning `lean` degrees along `out`, gone after
-- `hold` seconds (it shrinks and clears).
local function blade(spot: Vector3, out: Vector3, h: number, lean: number, delay: number, hold: number, tint: Color3)
	Clock.after(delay, function()
		local w = h * rng:NextNumber(0.36, 0.48)
		local tangent = Vector3.new(-out.Z, 0, out.X)
		local frame = CFrame.lookAt(spot, spot + tangent)
			* CFrame.Angles(0, 0, math.rad(lean))
			* CFrame.Angles(0, rng:NextNumber(-0.45, 0.45), 0) -- (thin and a little turned: a spike from every side)
		for side = 0, 1 do
			local p = LmKit.part("Wedge", tint, Vector3.new(w * 0.24, h, w * 0.5), ICE_MATERIAL, 0.08)
			local rest = frame * CFrame.Angles(0, side * math.pi, 0) * CFrame.new(0, 0, -w * 0.25)
			p.CFrame = rest * CFrame.new(0, -h * 0.6, 0)
			kit.tween(
				p,
				0.09,
				{ CFrame = rest * CFrame.new(0, h * 0.42, 0) },
				Enum.EasingStyle.Back,
				Enum.EasingDirection.Out
			)
			Clock.after(hold, function()
				LmKit.fadeOut(p, 0.28, { Size = p.Size * 0.3, CFrame = rest })
			end)
		end
	end)
end

-- Rocks (ice, slag, earth) thrown from `spots` on ballistic arcs.
local function throw(
	spots: { { from: Vector3, vel: Vector3 } },
	size: { number },
	color: Color3,
	to: Color3,
	material: Enum.Material,
	life: { number }
)
	local bodies: { LmKit.Body } = {}
	for _, s in spots do
		local k = rng:NextNumber(size[1], size[2])
		local p = LmKit.part(
			"Block",
			color:Lerp(to, rng:NextNumber(0, 1)),
			Vector3.new(k, k * rng:NextNumber(0.55, 0.9), k * rng:NextNumber(0.8, 1.3)),
			material,
			0
		)
		local rot = LmKit.randomRot()
		p.CFrame = CFrame.new(s.from) * rot
		table.insert(bodies, {
			p = p,
			pos = s.from,
			vel = s.vel,
			rot = rot,
			spin = LmKit.spinVec(7),
			floor = kit.ground(s.from).Y + k * 0.35,
			life = rng:NextNumber(life[1], life[2]),
			bounce = 0.2,
		})
	end
	LmKit.ballistic(bodies, 60)
end

-- One brush for the heads of all the souls of a piece (round lights; the tail is the ribbon), for `seconds`.
type Dab = (frame: CFrame, n: number) -> ()
local function soulHeads(seconds: number, width: number): (Dab, () -> ())
	local dab, stop = SgKit.brush("glow", WHITE:Lerp(SOUL, 0.45), seconds + 0.5, {
		speed = { 0, 0.6 },
		life = { 0.28, 0.42 },
		size = { width * 3.4, width * 0.8 },
		alpha = { 0.2, 1 },
		to = VIOLET,
		brightness = 1.2,
	})
	return dab, stop
end

-- A soul: a pale head with a long tail along `path`.
local function soul(
	path: (u: number) -> Vector3?,
	seconds: number,
	tint: Color3,
	width: number,
	heads: Dab,
	simple: boolean
)
	SgKit.ribbon(path, seconds, tint, {
		width = width,
		life = 0.5,
		white = 0.5,
		to = GRAVE:Lerp(tint, 0.4),
		emission = 0.9,
	})
	local every = if lite(simple) then 0.14 else 0.07
	local due = 0
	SgKit.over(seconds, function(u: number, t: number): boolean?
		local p = if t >= due then path(u) else nil
		if p then
			due = t + every
			heads(upFrame(p), 1)
		end
		return nil
	end)
end

-- The fighters in the boss's reach: the fury and a channel strike each of them where it stands.
local function fighters(at: Vector3, reach: number): { Vector3 }
	local list = {}
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") and kit.flat(root.Position - at).Magnitude <= reach + 6 then
			table.insert(list, kit.ground(root.Position))
		end
	end
	return list
end

local STRIKES: { [string]: (spots: { Vector3 }, simple: boolean) -> () } = {
	-- a soul torn upwards out of the body
	soul = function(spots: { Vector3 }, simple: boolean)
		local dab = SgKit.brush("fire", SOUL, 1.1, {
			speed = { 7, 13 },
			life = { 0.45, 0.8 },
			size = { 3.6, 1.6 },
			spread = 10,
			area = Vector3.new(2, 1, 2),
			to = VIOLET,
			brightness = 1.3,
		})
		for _, p in spots do
			dab(upFrame(p + Vector3.new(0, 1.5, 0)), if lite(simple) then 3 else 6)
		end
	end,
	fire = function(spots: { Vector3 }, simple: boolean)
		local dab = SgKit.brush("fire", FURNACE, 1, {
			speed = { 5, 11 },
			life = { 0.4, 0.7 },
			size = { 2.4, 3.4 },
			alpha = { 0.05, 1 },
			spread = 12,
			area = Vector3.new(2, 0.6, 2),
			to = FIRE_END,
		})
		for _, p in spots do
			dab(upFrame(p + Vector3.new(0, 1, 0)), if lite(simple) then 3 else 6)
		end
	end,
	frost = function(spots: { Vector3 }, simple: boolean)
		local dab = SgKit.brush("iceShard", FROST, 1, {
			speed = { 9, 18 },
			life = { 0.4, 0.8 },
			size = { 1.3, 0.4 },
			alpha = { 0, 0.6 },
			spread = 55,
			accel = Vector3.new(0, -34, 0),
			rot = { 0, 360 },
			rotSpeed = { -240, 240 },
			to = WHITE,
		})
		for _, p in spots do
			dab(upFrame(p + Vector3.new(0, 1.5, 0)), if lite(simple) then 4 else 9)
		end
	end,
	earth = function(spots: { Vector3 }, simple: boolean)
		local dab = SgKit.brush("debris", EARTH, 1, {
			speed = { 9, 17 },
			life = { 0.45, 0.8 },
			size = { 1, 0.5 },
			alpha = { 0, 0.4 },
			spread = 40,
			accel = Vector3.new(0, -45, 0),
			rot = { 0, 360 },
			to = EARTH_DARK,
		})
		for _, p in spots do
			dab(upFrame(p + Vector3.new(0, 0.5, 0)), if lite(simple) then 4 else 8)
		end
	end,
}

-- Low cloud lying in the area from `ir` to `r` (never in the safe centre): dabs on two or three circles.
local function mist(ctx: Ctx, color: Color3, to: Color3, n: number, emission: number, height: number)
	local mid, wide = (ctx.r + ctx.ir) / 2, (ctx.r - ctx.ir) / 2
	local size = wide * 1.35 -- (smoke.png fills half of its frame and fades by itself)
	local dab = SgKit.brush("smoke", color, 1.6, {
		speed = { 0.5, 2 },
		life = { 0.9, 1.4 },
		sizeSeq = NumberSequence.new({ kp(0, size * 0.55), kp(1, size) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.4), kp(0.15, 0.1), kp(1, 0.8) }),
		spread = 30,
		rot = { 0, 360 },
		rotSpeed = { -30, 30 },
		to = to,
		emission = emission,
	})
	local count = amount(n, ctx.simple)
	for i = 1, count do
		local a = i / count * TAU
		local r = mid + (if i % 2 == 0 then 0.42 else -0.38) * wide
		dab(upFrame(ctx.at + around(a, r) + Vector3.new(0, height, 0)), 1)
	end
end

-- Candles -------------------------------------------------------------------------------------------------------------

type Candle = { top: Vector3, body: BasePart, at: number }

-- `n` candles on radius `r`, lit one after another so the last burns at `full` of the wind. Returns a step(t) to light
-- them and an end: the flames go out in smoke and the wax sinks away.
local function candles(ctx: Ctx, n: number, r: number, height: number, full: number, tint: Color3, lights: number)
	local list: { Candle } = {}
	local hold = ctx.windup + 0.7
	local thick = 0.42 * height ^ 0.7
	local phase = math.pi / 2
	circle(ctx.at, n, r, phase, function(spot: Vector3, _: Vector3, i: number)
		local h = height * (0.78 + 0.22 * ((i * 2) % 3))
		local body = LmKit.part("Cylinder", WAX, Vector3.new(h, thick, thick), Enum.Material.SmoothPlastic, 0)
		local rest = CFrame.new(spot + Vector3.new(0, h / 2, 0)) * CFrame.Angles(0, 0, math.pi / 2)
		body.CFrame = rest - Vector3.new(0, h, 0)
		kit.tween(body, 0.3, { CFrame = rest })
		table.insert(
			list,
			{ top = spot + Vector3.new(0, h, 0), body = body, at = 0.2 + (i - 1) / n * full * ctx.windup }
		)
	end)
	-- one long particle each: the flame's flipbook burns by itself, the halo stands
	local flame, stopFlames = SgKit.brush("fire", WHITE:Lerp(tint, 0.35), hold, {
		speed = { 0, 0 },
		life = { hold, hold },
		sizeSeq = NumberSequence.new(thick * 2.1),
		alphaSeq = NumberSequence.new(0),
		brightness = 1.4,
	})
	local halo, stopHalo = SgKit.brush("glow", tint, hold, {
		speed = { 0, 0 },
		life = { hold, hold },
		sizeSeq = NumberSequence.new(thick * 5.5),
		alphaSeq = NumberSequence.new(0.55),
	})
	local lit = 0
	local every = if lights > 0 then math.max(1, math.floor(n / lights)) else math.huge
	local function step(t: number)
		while lit < #list and t >= list[lit + 1].at do
			lit += 1
			local c = list[lit]
			local p = c.top + Vector3.new(0, thick * 0.75, 0)
			flame(upFrame(p), 1)
			halo(upFrame(p), 1)
			if lit % every == 0 and not lite(ctx.simple) then
				kit.flashLight(c.body, tint, 20, 1.6, math.max(0.1, hold - t))
			end
		end
	end
	local function finish(quiet: boolean?)
		stopFlames()
		stopHalo()
		local smoke = SgKit.brush("smoke", ASHES, 1.3, {
			speed = { 2, 4 },
			life = { 0.7, 1.2 },
			size = { thick * 0.8, thick * 2.6 },
			alpha = { 0.35, 1 },
			spread = 8,
			emission = 0,
			rot = { 0, 360 },
		})
		for i, c in list do
			if i <= lit and not quiet then
				smoke(upFrame(c.top), if lite(ctx.simple) then 1 else 2)
			end
			Clock.after(0.55, function()
				LmKit.fadeOut(c.body, 0.35, { CFrame = c.body.CFrame - Vector3.new(0, c.body.Size.X, 0) })
			end)
		end
	end
	return step, finish
end

-- Morvane -------------------------------------------------------------------------------------------------------------

-- The ring of death: candles on the outer edge light round the ring (the full circle = the blow), small cold ones round
-- the safe centre burn from the start; then the dead rise out of the whole ring, swaying round it.
local function deathRing(ctx: Ctx): Stop
	local n = edge(18, ctx.simple)
	local step, finish = candles(ctx, n, ctx.r, 3.4, 0.86, CANDLE, 3)
	local safe, finishSafe = candles(ctx, 8, ctx.ir, 1.3, 0.02, SOUL, 0)
	return windOver(ctx, function(_: number, t: number)
		step(t)
		safe(t)
	end, function(_: boolean)
		finish()
		finishSafe(true)
	end)
end

local function deathRingBlow(ctx: Ctx)
	local simple = ctx.simple
	line(ctx.at, ctx.r, SOUL, 0.7)
	line(ctx.at, ctx.ir, WHITE:Lerp(SOUL, 0.4), 0.9)
	mist(ctx, GRAVE:Lerp(VIOLET, 0.4), GRAVE, 26, 0.25, 1.2)
	-- tongues of cold flame tearing out of the ground, ring by ring
	local dab = SgKit.brush("fire", SOUL, 1.6, {
		speed = { 7, 15 },
		life = { 0.6, 1.05 },
		sizeSeq = NumberSequence.new({ kp(0, 3, 1), kp(0.35, 6.4, 2.2), kp(1, 3, 1) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.1), kp(0.5, 0.3), kp(1, 1) }),
		spread = 6,
		to = VIOLET,
		brightness = 1.2,
	})
	for k, share in { 0.1, 0.5, 0.94 } do
		local r = ctx.ir + (ctx.r - ctx.ir) * share
		Clock.after(0.06 * (k - 1), function()
			circle(ctx.at, edge(6 + 6 * k, simple), r, k * 0.4, function(spot: Vector3)
				dab(upFrame(spot + Vector3.new(0, 1, 0)), 1)
			end)
		end)
	end
	-- the souls themselves: long tails circling up out of the ring
	local heads = soulHeads(1.2, 1.1)
	local count = amount(11, simple)
	for i = 1, count do
		local a0 = i / count * TAU
		local r0 = ctx.ir + 4 + (ctx.r - ctx.ir - 6) * ((i * 0.618) % 1)
		local top = rng:NextNumber(9, 15)
		Clock.after(rng:NextNumber(0, 0.15), function()
			soul(function(u: number): Vector3?
				local a = a0 + u * 0.85
				local r = math.max(ctx.ir + 2, r0 + math.sin(u * 7 + i) * 1.6)
				return ctx.at + around(a, r) + Vector3.new(0, 0.5 + top * u ^ 0.8, 0)
			end, 0.95, if i % 2 == 0 then SOUL else VIOLET, 1.1, heads, simple)
		end)
	end
	SgKit.flash(ctx.at + Vector3.new(0, 6, 0), SOUL, 44, 2.4, 0.5)
end

local REQUIEM_CANDLES = 14 -- the radius of her circle (past the gown and the scythe)
local REQUIEM_CHEST = 13

-- The Requiem: twelve tall candles round her light one by one over the channel; souls are drawn out of the crypt's
-- floor to her chest, more and more of them. Unbroken: the candles blow out and every soul flies at the walls.
local function requiem(ctx: Ctx): Stop
	local simple = ctx.simple
	local step, finish = candles(ctx, edge(12, simple), REQUIEM_CANDLES, 4.6, 0.96, CANDLE, 4)
	local stopSwirl = SgKit.disc(ctx.at, "swirl", REQUIEM_CANDLES + 3, VIOLET, {
		seconds = ctx.windup + 0.6,
		from = 0.4,
		grow = 0.9,
		alpha = 0.45,
		spin = -1.6,
		lift = 0.3,
	})
	local heads, stopHeads = soulHeads(ctx.windup + 1.2, 1)
	local due = 0.15
	local turn = rng:NextNumber(0, TAU)
	return windOver(ctx, function(u: number, t: number)
		step(t)
		if t >= due and u < 0.86 then
			due = t + (if lite(simple) then 0.7 else 0.42 - 0.18 * u)
			turn += 2.4 -- the golden angle: from every side
			local a0 = turn
			local from = ARENA.dungeon * rng:NextNumber(0.62, 0.92)
			soul(function(k: number): Vector3?
				local r = from + (2.5 - from) * k ^ 1.15
				return ctx.at + around(a0 + k * 1.7, r) + Vector3.new(0, 1 + (REQUIEM_CHEST - 1) * k ^ 3, 0)
			end, 1.35, if math.floor(turn) % 2 == 0 then SOUL else VIOLET, 1, heads, simple)
		end
	end, function(broken: boolean)
		finish()
		stopSwirl()
		Clock.after(1.2, stopHeads)
		if broken then
			-- the spell falls apart: the caught souls slip away upwards
			local count = amount(7, simple)
			for i = 1, count do
				local a0 = i / count * TAU
				soul(function(k: number): Vector3?
					return chest(ctx, REQUIEM_CHEST) + around(a0 + k * 2, 2 + 6 * k) + Vector3.new(0, 14 * k, 0)
				end, 0.9, SOUL, 0.8, heads, simple)
			end
		end
	end)
end

local function requiemBlow(ctx: Ctx)
	local simple = ctx.simple
	local reach = ARENA.dungeon
	local heart = chest(ctx, REQUIEM_CHEST)
	SgKit.core(heart, SOUL, 9, 0.35, simple)
	line(ctx.at, reach, SOUL, 0.75, 0.15)
	local heads = soulHeads(0.8, 1.5)
	local count = amount(18, simple)
	for i = 1, count do
		local a0 = i / count * TAU
		local sway = if i % 2 == 0 then 0.35 else -0.35
		soul(function(u: number): Vector3?
			local r = 2 + (reach - 2) * u
			local h = 2.6 + (REQUIEM_CHEST - 2.6) * (1 - u) ^ 3 + math.sin(u * 9 + i) * 0.9
			return ctx.at + around(a0 + sway * math.sin(u * math.pi), r) + Vector3.new(0, h, 0)
		end, 0.75, if i % 2 == 0 then SOUL else VIOLET, 1.5, heads, simple)
	end
	SgKit.ring(ctx.at + Vector3.new(0, 1.5, 0), "smoke", GRAVE:Lerp(VIOLET, 0.5), 40, reach * 1.7, {
		simple = simple,
		life = { 0.8, 1.2 },
		size = { 10, 24 },
		alpha = { 0.25, 0.9 },
		drag = 1.3,
		emission = 0.3,
		to = GRAVE,
		rot = { 0, 360 },
	})
	SgKit.flash(heart, SOUL, 55, 3, 0.55)
	STRIKES.soul(fighters(ctx.at, reach), simple)
end

-- Morvane's fury: six arms of souls whirl out of her to the walls.
local function furyMorvane(ctx: Ctx)
	local simple = ctx.simple
	local reach = ctx.r
	SgKit.disc(ctx.at, "swirl", reach * 0.62, VIOLET, { seconds = 0.9, from = 0.15, grow = 0.8, alpha = 0.3, spin = 3 })
	line(ctx.at, reach, VIOLET, 0.75, 0.1)
	local arms = edge(6, simple)
	local heads = soulHeads(0.8, 2)
	local dab = SgKit.brush("fire", SOUL, 1.9, {
		speed = { 4, 9 },
		life = { 0.5, 0.9 },
		size = { 6, 3 },
		alpha = { 0.15, 1 },
		spread = 8,
		to = VIOLET,
		brightness = 1.2,
	})
	for i = 1, arms do
		local a0 = i / arms * TAU
		local function arm(u: number): Vector3
			return ctx.at + around(a0 + u * 2.1, 5 + (reach - 5) * u) + Vector3.new(0, 2 + 4 * math.sin(u * math.pi), 0)
		end
		soul(arm, 0.7, if i % 2 == 0 then SOUL else VIOLET, 2, heads, simple)
		local drops = amount(8, simple)
		for k = 1, drops do
			local u = k / drops
			Clock.after(u * 0.7, function()
				dab(upFrame(kit.ground(arm(u)) + Vector3.new(0, 1, 0)), 1)
			end)
		end
	end
	SgKit.flash(chest(ctx, 8), VIOLET, 50, 2.6, 0.5)
	STRIKES.soul(fighters(ctx.at, reach), simple)
end

-- Azgor ---------------------------------------------------------------------------------------------------------------

-- A ring of furnace flame on radius `r` (`n` tongues), one shared brush.
local function flames(seconds: number, size: number, rise: number): (frame: CFrame, n: number) -> ()
	local dab = SgKit.brush("fire", FURNACE, seconds, {
		speed = { rise * 0.6, rise },
		life = { 0.5, 0.85 },
		-- (every tongue its own height)
		sizeSeq = NumberSequence.new({
			kp(0, size * 0.5, size * 0.15),
			kp(0.3, size * 0.9, size * 0.3),
			kp(1, size * 0.6, size * 0.2),
		}),
		alphaSeq = NumberSequence.new({ kp(0, 0), kp(0.55, 0.15), kp(1, 1) }),
		spread = 7,
		drag = 1,
		to = FIRE_END,
		rot = { -14, 14 },
	})
	return dab
end

local function soot(at: Vector3, r0: number, r1: number, n: number, size: number, simple: boolean)
	local dab = SgKit.brush("smoke", SOOT, 2, {
		speed = { 4, 8 },
		life = { 1, 1.6 },
		size = { size * 0.5, size },
		alphaSeq = NumberSequence.new({ kp(0, 1), kp(0.2, 0.15), kp(1, 0.9) }),
		spread = 14,
		emission = 0,
		rot = { 0, 360 },
		rotSpeed = { -30, 30 },
	})
	local count = amount(n, simple)
	for i = 1, count do
		dab(upFrame(at + around(i * 2.4, r0 + (r1 - r0) * ((i * 0.618) % 1)) + Vector3.new(0, 2.5, 0)), 1)
	end
end

-- Lumps of slag flung up and out of the circle of radius `r`, landing before `limit`.
local function slagThrow(at: Vector3, n: number, r: number, limit: number, simple: boolean)
	local spots = {}
	local count = amount(n, simple)
	for i = 1, count do
		local a = i / count * TAU + rng:NextNumber(-0.2, 0.2)
		local up = rng:NextNumber(22, 32)
		local out = math.min(rng:NextNumber(6, 14), (limit - r) * 60 / (2 * up)) -- 60 = LmKit.ballistic's gravity here
		table.insert(spots, { from = at + around(a, r) + Vector3.new(0, 1, 0), vel = around(a, out) + UP * up })
	end
	throw(spots, { 1.2, 2.3 }, SLAG, SOOT, ROCK, { 1, 1.4 })
end

local FURNACE_SEAMS = 10

-- The infernal ring: mounds of slag on the outer edge heat up from black to glowing, seams of melt run from the safe
-- centre out to them in the last half; then the furnace opens: three walls of fire between the two radii.
local function inferno(ctx: Ctx): Stop
	local simple = ctx.simple
	local parts: { BasePart } = {}
	local cores: { BasePart } = {}
	circle(ctx.at, edge(14, simple), ctx.r, 0, function(spot: Vector3, out: Vector3, i: number)
		local k = 2 + 0.7 * (i % 3)
		local turn = CFrame.Angles(0.3 * (i % 4), i, 0.25 * (i % 3))
		local shell = LmKit.part("Block", SLAG, Vector3.new(k * 1.2, k * 0.8, k), ROCK, 0)
		shell.CFrame = CFrame.new(spot + Vector3.new(0, k * 0.15, 0)) * turn
		local core = LmKit.part("Block", FIRE, Vector3.new(k * 0.75, k * 0.9, k * 0.7), Enum.Material.Neon, 1)
		core.CFrame = CFrame.new(spot - out * 0.3 + Vector3.new(0, k * 0.28, 0)) * turn * CFrame.Angles(0.5, 0.6, 0)
		table.insert(parts, shell)
		table.insert(parts, core)
		table.insert(cores, core)
	end)
	local seams: { { p: BasePart, a: number } } = {}
	local wide = ctx.r - ctx.ir
	for i = 1, edge(FURNACE_SEAMS, simple) do
		local a = i / edge(FURNACE_SEAMS, simple) * TAU + 0.2
		local p = LmKit.part("Block", FIRE, Vector3.new(0.35, 0.1, 0.1), Enum.Material.Neon, 1)
		table.insert(seams, { p = p, a = a })
		table.insert(parts, p)
	end
	local sparks = SgKit.brush("spark", FURNACE, ctx.windup + 1.2, {
		speed = { 6, 12 },
		life = { 0.4, 0.8 },
		size = { 0.5, 0 },
		spread = 25,
		accel = Vector3.new(0, -14, 0),
		parallel = true,
		to = FIRE,
	})
	local due = 0.3
	return windOver(ctx, function(u: number, t: number)
		for _, core in cores do
			core.Transparency = 1 - 0.95 * u
			core.Color = FIRE_END:Lerp(FURNACE, u)
		end
		local run = math.clamp((u - 0.45) / 0.5, 0, 1)
		if run > 0 then
			for _, s in seams do
				local length = wide * run
				s.p.Size = Vector3.new(0.35, 0.1, length)
				s.p.CFrame = CFrame.lookAt(Vector3.zero, around(s.a, 1))
					+ kit.ground(ctx.at + around(s.a, ctx.ir + length / 2))
					+ Vector3.new(0, 0.38, 0)
				s.p.Transparency = 0.25
			end
		end
		if t >= due then
			due = t + (if lite(simple) then 0.3 else 0.12)
			sparks(upFrame(cores[rng:NextInteger(1, #cores)].Position), 2)
		end
	end, function(broken: boolean)
		for _, p in parts do
			Clock.after(if broken then 0 else 0.7, function()
				LmKit.fadeOut(p, 0.45)
			end)
		end
	end)
end

local function infernoBlow(ctx: Ctx)
	local simple = ctx.simple
	line(ctx.at, ctx.r, FURNACE, 0.7)
	line(ctx.at, ctx.ir, FURNACE, 0.7)
	local dab = flames(1.3, 11, 15)
	for k, share in { 0.09, 0.52, 0.97 } do
		local r = ctx.ir + (ctx.r - ctx.ir) * share
		Clock.after(0.07 * (k - 1), function()
			-- the outer wall is closed: a tongue every six studs, each as wide, two high
			circle(ctx.at, edge(6 + 9 * k, simple), r, k * 0.3, function(spot: Vector3)
				dab(upFrame(spot + Vector3.new(0, 3.2, 0)), if k == 3 and not lite(simple) then 2 else 1)
			end)
		end)
	end
	soot(ctx.at, ctx.ir + 3, ctx.r, 22, 17, simple)
	slagThrow(ctx.at, 12, (ctx.r + ctx.ir) / 2, ctx.r, simple)
	SgKit.embers(ctx.at + around(0, ctx.r * 0.6) + UP, FURNACE, 14, 14, { simple = simple })
	SgKit.embers(ctx.at + around(math.pi, ctx.r * 0.6) + UP, FURNACE, 14, 14, { simple = simple })
	SgKit.flash(ctx.at + Vector3.new(0, 7, 0), FIRE, 48, 3, 0.6)
end

-- Azgor's fury: the furnace blasts out: walls of fire run ring after ring to the edge of the hall.
local FURY_RUN = 0.6 -- seconds from the boss to the walls
local function furyAzgor(ctx: Ctx)
	local simple = ctx.simple
	local reach = ctx.r
	SgKit.core(chest(ctx, 5), FURNACE, 9, 0.35, simple)
	line(ctx.at, reach, FURNACE, FURY_RUN + 0.2, 0.1)
	local dab = flames(FURY_RUN + 1.1, 11, 13)
	for k = 1, 5 do
		local r = reach * (0.16 + 0.2 * (k - 1)) + 1
		Clock.after(FURY_RUN * r / reach, function()
			circle(ctx.at, edge(4 + 8 * k, simple), math.min(r, reach), k * 0.5, function(spot: Vector3)
				dab(upFrame(spot + Vector3.new(0, 3.2, 0)), 1)
			end)
		end)
	end
	slagThrow(ctx.at, 16, 9, reach, simple)
	Clock.after(0.25, soot, ctx.at, 8, reach * 0.8, 18, 16, simple)
	SgKit.flash(chest(ctx, 6), FIRE, 55, 3.2, 0.6)
	STRIKES.fire(fighters(ctx.at, reach), simple)
end

-- Vaelgrath -----------------------------------------------------------------------------------------------------------

local function shards(seconds: number, simple: boolean): (frame: CFrame, n: number) -> ()
	local dab = SgKit.brush("iceShard", FROST, seconds, {
		speed = { 8, 20 },
		life = { 0.45, 0.85 },
		size = { 1.2, 0.4 },
		alpha = { 0, 0.5 },
		spread = 65,
		accel = Vector3.new(0, -38, 0),
		rot = { 0, 360 },
		rotSpeed = { -260, 260 },
		to = WHITE,
		simple = simple,
	})
	return dab
end

-- The glacial ring: teeth of frost grow on the outer edge; then three rings of blades break out, the tallest on the edge.
local GLACIAL = {
	{ share = 0.1, n = 8, h = 4.4, delay = 0 },
	{ share = 0.5, n = 11, h = 6, delay = 0.07 },
	{ share = 0.96, n = 17, h = 7.6, delay = 0.14 },
}
local function glacialRing(ctx: Ctx): Stop
	local simple = ctx.simple
	local teeth: { { p: BasePart, frame: CFrame, h: number } } = {}
	circle(ctx.at, edge(16, simple), ctx.r, 0.1, function(spot: Vector3, out: Vector3, i: number)
		local h = 1.9 + 0.8 * (i % 3)
		local p = LmKit.part("Wedge", BLADE:Lerp(WHITE, 0.15 * (i % 3)), Vector3.new(0.9, 0.1, 1.5), ICE_MATERIAL, 0.05)
		local tangent = Vector3.new(-out.Z, 0, out.X) * (if i % 2 == 0 then 1 else -1)
		table.insert(teeth, { p = p, frame = CFrame.lookAt(spot, spot + tangent), h = h })
	end)
	return windOver(ctx, function(u: number)
		for i, tooth in teeth do
			-- one after another, all full at 0.95 of the wind
			local k = math.clamp((u * 1.35 - i / #teeth * 0.35) / 0.93, 0.03, 1)
			tooth.p.Size = Vector3.new(0.9, tooth.h * k, 1.5)
			tooth.p.CFrame = tooth.frame * CFrame.new(0, tooth.h * k / 2, 0)
		end
	end, function(_: boolean)
		for _, tooth in teeth do
			LmKit.fadeOut(tooth.p, 0.15)
		end
	end)
end

local function glacialRingBlow(ctx: Ctx)
	local simple = ctx.simple
	line(ctx.at, ctx.r, FROST, 0.7)
	line(ctx.at, ctx.ir, WHITE, 0.9)
	mist(ctx, SNOW, FROST, 30, 0.15, 1)
	local dab = shards(2.2, simple)
	for k, ring in GLACIAL do
		local r = ctx.ir + (ctx.r - ctx.ir) * ring.share
		circle(ctx.at, edge(ring.n, simple), r, k * 0.35, function(spot: Vector3, out: Vector3, i: number)
			local h = ring.h * rng:NextNumber(0.85, 1.12)
			local hold = 0.95 + 0.05 * (i % 4)
			blade(spot, out, h, rng:NextNumber(10, 22), ring.delay, hold, BLADE:Lerp(WHITE, rng:NextNumber(0, 0.35)))
			Clock.after(ring.delay, dab, upFrame(spot + UP), if lite(simple) then 1 else 2)
			if i % 2 == 0 then
				Clock.after(ring.delay + hold, dab, upFrame(spot + UP * h * 0.5), if lite(simple) then 1 else 3)
			end
		end)
	end
	SgKit.flash(ctx.at + Vector3.new(0, 6, 0), DEEP:Lerp(WHITE, 0.3), 46, 2.6, 0.45)
end

-- Absolute Zero: the air of the whole hall freezes: icicles hang over everyone and grow as long as the spell gathers,
-- the snow stands still. Unbroken: they all come down at once and stand in the floor; broken: they crumble up there.
local ZERO = { count = 18, height = 19, length = 9.5 }
type Icicle = { parts: { BasePart }, spot: Vector3, yaw: number, h: number, w: number, top: number }
local zeroIcicles: { Icicle } = {} -- the last wind's, for its blow

local CROWN = 0.28 -- the short point on top, a share of the length
local function placeIcicle(c: Icicle, k: number, tipAt: number)
	-- a long point down (1, 2) and a short one up (3, 4), each two wedges back to back: `k` of the size, the lower tip
	-- at height `tipAt` over the floor
	local h, w = math.max(0.1, c.h * k), c.w * (0.45 + 0.55 * k)
	local waist = CFrame.new(c.spot + Vector3.new(0, tipAt + h, 0)) * CFrame.Angles(0, c.yaw, 0)
	for i, p in c.parts do
		local up = i > 2
		local tall = if up then h * CROWN else h
		p.Size = Vector3.new(w * 0.34, tall, w * 0.5)
		p.CFrame = waist
			* CFrame.Angles(0, (i % 2) * math.pi, 0)
			* CFrame.new(0, if up then tall / 2 else -tall / 2, -w * 0.25)
			* CFrame.Angles(0, 0, if up then 0 else math.pi)
	end
end

local function shatter(c: Icicle, shrink: number)
	for _, p in c.parts do
		LmKit.fadeOut(p, 0.25, { Size = p.Size * shrink })
	end
end

local function absoluteZero(ctx: Ctx): Stop
	local simple = ctx.simple
	local list: { Icicle } = {}
	local n = edge(ZERO.count, simple)
	for i = 1, n do
		-- a sunflower over the hall, outside the dragon's own body
		local r = 13 + (ARENA.dungeon - 16) * math.sqrt((i - 0.5) / n)
		local spot = kit.ground(ctx.at + around(i * 2.39996 + 0.6, r))
		local h = ZERO.length * rng:NextNumber(0.75, 1.1)
		local tint = BLADE:Lerp(WHITE, rng:NextNumber(0, 0.4))
		local parts = {}
		for k = 1, 4 do
			parts[k] = LmKit.part("Wedge", tint, Vector3.one, ICE_MATERIAL, 0.05)
		end
		local c: Icicle = {
			parts = parts,
			spot = spot,
			yaw = rng:NextNumber(0, TAU),
			h = h,
			w = h * 0.3,
			top = ZERO.height + rng:NextNumber(-1, 3),
		}
		table.insert(list, c)
	end
	local stopFlake = SgKit.disc(ctx.at, "snowflake", 17, FROST, {
		seconds = ctx.windup + 0.6,
		from = 0.25,
		grow = 0.95,
		alpha = 0.3,
		lift = 0.3,
	})
	-- snow that barely moves
	local stopSnow = SgKit.stream(SgKit.fixedFrame(ctx.at + Vector3.new(0, 9, 0)), "snowflake", SNOW, 26, ctx.windup, {
		simple = simple,
		area = Vector3.new(ARENA.dungeon * 1.7, 14, ARENA.dungeon * 1.7),
		speed = { 0.1, 0.5 },
		life = { 1.6, 2.2 },
		size = { 0.6, 0.6 },
		alphaSeq = NumberSequence.new({ kp(0, 1), kp(0.2, 0.15), kp(0.8, 0.2), kp(1, 1) }),
		rot = { 0, 360 },
	})
	zeroIcicles = list
	return windOver(ctx, function(u: number)
		for i, c in list do
			local k = math.clamp(u * 1.2 - 0.2 * i / n, 0.02, 1)
			placeIcicle(c, k, c.top - c.h * k)
		end
	end, function(broken: boolean)
		stopFlake()
		stopSnow()
		if not broken then
			return -- the blow brings them down
		end
		zeroIcicles = {}
		local dab = shards(1.4, simple)
		for _, c in list do
			dab(upFrame(c.spot + Vector3.new(0, c.top - 2, 0)), if lite(simple) then 1 else 4)
			shatter(c, 1)
		end
	end)
end

local function absoluteZeroBlow(ctx: Ctx)
	local simple = ctx.simple
	local list = zeroIcicles
	zeroIcicles = {}
	local reach = ARENA.dungeon
	SgKit.core(chest(ctx, 9), FROST, 10, 0.3, simple)
	line(ctx.at, reach, FROST, 0.6, 0.2)
	local DROP = 0.16
	local dab = shards(2.4, simple)
	local puff = SgKit.brush("smoke", SNOW, 2, {
		speed = { 2, 5 },
		life = { 0.6, 1.1 },
		size = { 6, 13 },
		alpha = { 0.2, 0.9 },
		spread = 60,
		emission = 0.1,
		rot = { 0, 360 },
	})
	local landed = false
	SgKit.over(DROP, function(u: number): boolean?
		for _, c in list do
			placeIcicle(c, 1, (c.top - c.h) * (1 - u * u) - c.h * 0.12 * u)
		end
		if u >= 1 and not landed then
			landed = true
			for i, c in list do
				dab(upFrame(c.spot + UP), if lite(simple) then 2 else 5)
				puff(upFrame(c.spot + UP), 1)
				Clock.after(0.8 + 0.02 * i, function()
					dab(upFrame(c.spot + Vector3.new(0, c.h * 0.5, 0)), if lite(simple) then 1 else 4)
					shatter(c, 0.4)
				end)
			end
		end
		return nil
	end)
	SgKit.flash(chest(ctx, 10), DEEP:Lerp(WHITE, 0.35), 55, 3, 0.5)
	STRIKES.frost(fighters(ctx.at, reach), simple)
end

-- The dragon's fury: seven rows of blades run out from it to the walls, taller and taller.
local function furyVaelgrath(ctx: Ctx)
	local simple = ctx.simple
	local reach = ctx.r
	line(ctx.at, reach, FROST, FURY_RUN + 0.2, 0.1)
	SgKit.ring(ctx.at + UP, "smoke", SNOW, 34, reach * 1.6, {
		simple = simple,
		life = { 0.7, 1.1 },
		size = { 8, 19 },
		alpha = { 0.2, 0.9 },
		drag = 1.4,
		emission = 0.1,
		rot = { 0, 360 },
	})
	local dab = shards(FURY_RUN + 1.7, simple)
	local rows, per = 7, if lite(simple) then 3 else 6
	for i = 1, rows do
		local a = i / rows * TAU + 0.2
		for k = 1, per do
			local r = 9 + (reach - 10) * (k - 0.5) / (per - 0.5)
			local out = around(a, 1)
			local spot = kit.ground(ctx.at + out * r)
			local h = 3.2 + 4.6 * k / per
			local delay = FURY_RUN * r / reach
			blade(spot, out, h, 26, delay, 0.75, BLADE:Lerp(WHITE, rng:NextNumber(0, 0.35)))
			Clock.after(delay, dab, upFrame(spot + UP), if lite(simple) then 1 else 2)
		end
	end
	SgKit.flash(chest(ctx, 7), DEEP:Lerp(WHITE, 0.3), 52, 2.8, 0.5)
	STRIKES.frost(fighters(ctx.at, reach), simple)
end

-- The flight's strip: the whole strip whitens at the hit (that is when it hurts), fins of ice stand on both of its
-- edges, and the dragon's breath pours down on it as it flies along.
local PASS_SPEED = 70 -- studs/s: BossScripts/vaelgrath PASS_SPEED (only the breath's follow-through)
local function flightPass(ctx: Ctx)
	local simple = ctx.simple
	local function on(x: number, d: number): Vector3
		return kit.ground((ctx.area * CFrame.new(x, 0, -d)).Position)
	end
	local cloud = SgKit.brush("smoke", SNOW, 1.9, {
		speed = { 0.5, 2.5 },
		life = { 1, 1.6 },
		sizeSeq = NumberSequence.new({ kp(0, ctx.w * 0.8), kp(1, ctx.w * 1.3) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.1), kp(0.5, 0.2), kp(1, 0.9) }),
		spread = 25,
		emission = 0.15,
		rot = { 0, 360 },
	})
	-- the frozen floor: exactly the strip, thawing at once after the hit
	local sheet = LmKit.part("Block", SNOW, Vector3.new(ctx.w, 0.12, ctx.l), ICE_MATERIAL, 0.1)
	sheet.CFrame = ctx.area.Rotation + on(0, ctx.l / 2) + UP * 0.3
	Clock.after(0.6, LmKit.fadeOut, sheet, 0.5)
	local clouds = edge(20, simple)
	for i = 1, clouds do
		local x = (if i % 2 == 0 then 0.22 else -0.22) * ctx.w
		cloud(upFrame(on(x, (i - 0.5) / clouds * ctx.l) + UP * 0.8), 1)
	end
	local fins = edge(13, simple)
	local right = ctx.area.RightVector
	for side = -1, 1, 2 do
		for i = 1, fins do
			local d = (i - 0.5) / fins * ctx.l
			local h = 4.4 + 2.2 * ((i + (if side > 0 then 1 else 0)) % 2)
			local spot = on(side * (ctx.w / 2 - 0.3), d)
			blade(spot, right * side, h, 20, 0.2 * d / ctx.l, 1.15, BLADE:Lerp(WHITE, rng:NextNumber(0, 0.35)))
		end
	end
	-- the breath from under the dragon (its own place when it is here, else the pace of the pass)
	local caster = ctx.caster
	local root = if caster then SgKit.root(caster) else nil
	local dab = shards(ctx.l / PASS_SPEED + 1.3, simple)
	local seconds = ctx.l / PASS_SPEED
	local jet = SgKit.brush("smoke", FROST, seconds + 1, {
		dir = -UP,
		speed = { 30, 44 },
		life = { 0.32, 0.5 },
		size = { 3.5, 13 },
		alpha = { 0.05, 0.9 },
		spread = 10,
		emission = 0.55,
		rot = { 0, 360 },
		to = SNOW,
	})
	local due = 0
	SgKit.over(seconds, function(u: number, t: number): boolean?
		if t < due then
			return nil
		end
		due = t + (if lite(simple) then 0.1 else 0.05)
		local d = u * ctx.l
		local from = on(0, d) + Vector3.new(0, 13, 0)
		if root and root.Parent then
			local rel = ctx.area:PointToObjectSpace(root.Position)
			d = math.clamp(-rel.Z, 0, ctx.l)
			from = root.Position + ctx.area.LookVector * 7 + UP * 2 -- (its throat, over the root)
		end
		local ground = on(rng:NextNumber(-0.3, 0.3) * ctx.w, d)
		jet(kit.facingFrame(from, ground - from), if lite(simple) then 1 else 3)
		dab(upFrame(ground + UP), if lite(simple) then 1 else 2)
		return nil
	end)
	SgKit.flash(on(0, ctx.l / 2) + UP * 6, DEEP:Lerp(WHITE, 0.3), 40, 2, 0.4)
end

-- The landing: snow falls only round the rim of the circle, the dragon comes down and the floor bursts into a crown of
-- blades leaning out on the exact edge, over white cracks; lumps of ice instead of rock.
local function landingWind(ctx: Ctx): Stop
	local fall = 18
	local dab, stopSnow = SgKit.brush("snowflake", SNOW, ctx.windup + 1, {
		dir = -UP,
		speed = { 15, 19 },
		life = { 0.95, 1.15 },
		size = { 0.9, 0.7 },
		alphaSeq = NumberSequence.new({ kp(0, 1), kp(0.2, 0.1), kp(0.9, 0.2), kp(1, 1) }),
		spread = 2,
		rot = { 0, 360 },
		rotSpeed = { -90, 90 },
	})
	local due = 0
	return windOver(ctx, function(u: number, t: number)
		if t >= due and u < 1 then
			due = t + (if lite(ctx.simple) then 0.16 else 0.07)
			for _ = 1, if lite(ctx.simple) then 1 else 2 do
				local p = ctx.at + around(rng:NextNumber(0, TAU), ctx.r) + Vector3.new(0, fall, 0)
				dab(kit.facingFrame(p, -UP), 1)
			end
		end
	end, function(_: boolean)
		Clock.after(0.5, stopSnow)
	end)
end

local function landingBlow(ctx: Ctx)
	local simple = ctx.simple
	line(ctx.at, ctx.r, WHITE, 0.6)
	Library.cracks(ctx.at, ctx.r * 0.85, FROST, 1.7, simple)
	local ring = edge(16, simple)
	local dab = shards(2.3, simple)
	circle(ctx.at, ring, ctx.r - 0.6, 0.15, function(spot: Vector3, out: Vector3, i: number)
		local h = 5.2 + 1.8 * (i % 2)
		blade(spot, out, h, 34, 0.02, 1.05, BLADE:Lerp(WHITE, rng:NextNumber(0, 0.35)))
		Clock.after(0.02, dab, upFrame(spot + UP), if lite(simple) then 1 else 3)
		Clock.after(1.07, dab, upFrame(spot + UP * 2), if lite(simple) then 1 else 2)
	end)
	circle(ctx.at, edge(8, simple), ctx.r * 0.55, 0.3, function(spot: Vector3, out: Vector3)
		blade(spot, out, 3.4, 28, 0, 0.9, BLADE:Lerp(WHITE, 0.3))
	end)
	local spots = {}
	local count = amount(12, simple)
	for i = 1, count do
		local a = i / count * TAU
		table.insert(spots, {
			from = ctx.at + around(a, ctx.r * 0.4) + UP,
			vel = around(a, rng:NextNumber(5, 10)) + UP * rng:NextNumber(20, 30),
		})
	end
	throw(spots, { 0.9, 1.7 }, FROST, WHITE, ICE_MATERIAL, { 0.9, 1.3 })
	SgKit.ring(ctx.at + UP, "smoke", SNOW, 26, ctx.r * 2.4, {
		simple = simple,
		life = { 0.7, 1.2 },
		size = { 7, 15 },
		alpha = { 0.2, 0.9 },
		drag = 3,
		emission = 0.1,
		rot = { 0, 360 },
	})
	SgKit.flash(ctx.at + UP * 4, DEEP:Lerp(WHITE, 0.4), 34, 2.6, 0.45)
end

-- Hrimvald ------------------------------------------------------------------------------------------------------------

-- The Endless Winter: eight pillars of glacier ice rise round the giant one after another while a blizzard turns
-- faster round them. Unbroken: the pillars burst and a wall of snow runs over the whole field.
local WINTER = { pillars = 8, radius = 31, height = 21, width = 5 }
type Pillar = { parts: { { p: BasePart, off: CFrame } }, base: Vector3, h: number, at: number }

local function endlessWinter(ctx: Ctx): Stop
	local simple = ctx.simple
	local list: { Pillar } = {}
	local n = WINTER.pillars
	circle(ctx.at, n, WINTER.radius, math.pi / 8, function(spot: Vector3, out: Vector3, i: number)
		local h = WINTER.height * (0.82 + 0.18 * (i % 3) / 2)
		local w = WINTER.width
		local parts = {}
		local tint = GLACIER:Lerp(WHITE, 0.12 * (i % 3))
		local lean = CFrame.Angles(0, i, 0) * CFrame.Angles(math.rad(3), 0, 0)
		-- a six-sided shaft of three slabs, two broken points on top
		for k = 0, 2 do
			local p = LmKit.part("Block", tint, Vector3.new(w, h, w * 0.577), ICE_MATERIAL, 0.04)
			table.insert(parts, { p = p, off = lean * CFrame.Angles(0, k * math.pi / 3, 0) })
		end
		for side = 0, 1 do
			local tip = h * (0.22 + 0.1 * side)
			local p =
				LmKit.part("Wedge", tint:Lerp(WHITE, 0.25), Vector3.new(w * 0.7, tip, w * 0.45), ICE_MATERIAL, 0.04)
			local turn = lean * CFrame.new(0, h / 2 + tip / 2, 0) * CFrame.Angles(0, side * math.pi, 0)
			table.insert(parts, { p = p, off = turn * CFrame.new(0, 0, -w * 0.22) })
		end
		for _, piece in parts do
			piece.p.CFrame = CFrame.new(spot - Vector3.new(0, h, 0)) * piece.off
		end
		table.insert(list, { parts = parts, base = spot - out * 0, h = h, at = (i - 1) / n * 0.94 })
	end)
	local puff, stopPuff = SgKit.brush("smoke", SNOW, ctx.windup + 1.8, {
		speed = { 4, 9 },
		life = { 0.7, 1.1 },
		size = { 9, 20 },
		alpha = { 0.15, 0.9 },
		spread = 70,
		emission = 0.1,
		rot = { 0, 360 },
	})
	local risen: { [number]: boolean } = {}
	-- the blizzard: two drifts of snow running round between the pillars and the giant
	local stops = {}
	for k = 0, 1 do
		local started = Clock.now()
		table.insert(
			stops,
			SgKit.stream(
				function(): CFrame?
					local t = Clock.now() - started
					local a = k * math.pi + t * 1.1 + t * t * 0.16
					return upFrame(
						ctx.at + around(a, WINTER.radius - 5) + Vector3.new(0, 6 + 4 * math.sin(t * 2 + k), 0)
					)
				end,
				"smoke",
				SNOW,
				24,
				ctx.windup + 0.5,
				{
					simple = simple,
					speed = { 1, 4 },
					life = { 1, 1.5 },
					size = { 14, 30 },
					alpha = { 0.3, 0.9 },
					area = Vector3.new(6, 10, 6),
					emission = 0.1,
					rot = { 0, 360 },
				}
			)
		)
	end
	local due = 0.2
	local turn = 0
	return windOver(ctx, function(u: number, t: number)
		for i, pillar in list do
			local k = math.clamp((u - pillar.at) / 0.06, 0, 1)
			if k > 0 then
				local ease = 1 - (1 - k) * (1 - k)
				local base = CFrame.new(pillar.base + Vector3.new(0, pillar.h * (ease - 0.5 - 0.04), 0))
				for _, piece in pillar.parts do
					piece.p.CFrame = base * piece.off
				end
				if not risen[i] then
					risen[i] = true
					puff(upFrame(pillar.base + UP), if lite(simple) then 2 else 5)
				end
			end
		end
		if t >= due and u < 0.92 then
			-- the wind made visible: long white streaks round the giant, closer together towards the end
			due = t + (if lite(simple) then 1.1 else 0.75 - 0.4 * u)
			turn += 2.4
			local a0, h0, r0 = turn, rng:NextNumber(4, 26), WINTER.radius + rng:NextNumber(-7, 7)
			SgKit.ribbon(function(k: number): Vector3?
				return ctx.at + around(a0 + k * 2.6, r0) + Vector3.new(0, h0 + 5 * k, 0)
			end, 0.95, SNOW, { width = 2.2, life = 0.6, emission = 0.5, white = 0.6 })
		end
	end, function(broken: boolean)
		for _, stop in stops do
			stop()
		end
		Clock.after(1.2, stopPuff)
		local rubble = {}
		for i, pillar in list do
			if risen[i] then
				puff(upFrame(pillar.base + Vector3.new(0, pillar.h * 0.5, 0)), if lite(simple) then 1 else 4)
			end
			for k = 1, if lite(simple) then 1 else 3 do
				local out = kit.flat(pillar.base - ctx.at).Unit
				local up = if broken then rng:NextNumber(2, 8) else rng:NextNumber(14, 30)
				local push = if broken then rng:NextNumber(1, 5) else rng:NextNumber(18, 34)
				table.insert(rubble, {
					from = pillar.base + Vector3.new(0, pillar.h * (0.2 + 0.25 * k), 0),
					vel = out * push + UP * up + around(rng:NextNumber(0, TAU), 4),
				})
			end
			for _, piece in pillar.parts do
				LmKit.fadeOut(piece.p, if broken then 0.5 else 0.12)
			end
		end
		throw(rubble, { 2.2, 4 }, GLACIER, WHITE, ICE_MATERIAL, { 1.3, 1.8 })
	end)
end

local function endlessWinterBlow(ctx: Ctx)
	local simple = ctx.simple
	local reach = ARENA.world
	line(ctx.at, reach, SNOW, 0.8, 0.45)
	-- a wall of snow, three layers high, running from the pillars to the edge of the field
	for k, h in { 2, 7, 13 } do
		local wall = SgKit.brush("smoke", SNOW, 2.1, {
			dir = Vector3.new(0, 0, -1),
			speed = { 58 - 4 * k, 66 - 4 * k },
			life = { 1.1, 1.6 },
			sizeSeq = NumberSequence.new({ kp(0, 14), kp(0.5, 26), kp(1, 36) }),
			alphaSeq = NumberSequence.new({ kp(0, 0.15), kp(0.55, 0.1), kp(1, 0.9) }),
			spread = 7,
			drag = 1.1,
			emission = 0.12,
			rot = { 0, 360 },
			rotSpeed = { -50, 50 },
		})
		circle(ctx.at, amount(26 - 4 * k, simple), WINTER.radius - 6, k * 0.3, function(spot: Vector3, out: Vector3)
			local p = spot + Vector3.new(0, h, 0)
			wall(CFrame.lookAt(p, p + out), 1)
		end)
	end
	local flakes = SgKit.brush("snowflake", WHITE, 2.4, {
		dir = Vector3.new(0, 0, -1),
		speed = { 26, 60 },
		life = { 0.9, 1.7 },
		size = { 1.1, 0.7 },
		alpha = { 0.05, 1 },
		spread = 18,
		drag = 1.2,
		accel = Vector3.new(0, -5, 0),
		area = Vector3.new(6, 12, 2),
		rot = { 0, 360 },
		rotSpeed = { -200, 200 },
	})
	circle(ctx.at, edge(20, simple), WINTER.radius, 0, function(spot: Vector3, out: Vector3)
		local p = spot + Vector3.new(0, 7, 0)
		flakes(CFrame.lookAt(p, p + out), if lite(simple) then 1 else 4)
	end)
	local streaks = amount(12, simple)
	for i = 1, streaks do
		local a0 = i / streaks * TAU
		SgKit.ribbon(function(u: number): Vector3?
			return ctx.at
				+ around(a0 + u * 0.55, WINTER.radius - 6 + (reach - WINTER.radius + 6) * u)
				+ Vector3.new(0, 3 + (i % 3) * 3, 0)
		end, 0.7, SNOW, { width = 2.4, life = 0.45, emission = 0.5, white = 0.6 })
	end
	SgKit.flash(ctx.at + UP * 14, DEEP:Lerp(WHITE, 0.5), 60, 2.4, 0.5)
	STRIKES.frost(fighters(ctx.at, reach), simple)
end

-- Grimrok -------------------------------------------------------------------------------------------------------------

-- His fury: the pit itself jumps: four rings of torn earth run out to the palisade under a wall of dust.
local function furyGrimrok(ctx: Ctx)
	local simple = ctx.simple
	local reach = ctx.r
	line(ctx.at, reach, TORCH, FURY_RUN + 0.2, 0.1)
	Library.cracks(ctx.at, 15, DUST, 1.9, simple)
	SgKit.ring(ctx.at + UP, "smoke", DUST, 40, reach * 1.7, {
		simple = simple,
		life = { 0.8, 1.3 },
		size = { 8, 20 },
		alpha = { 0.1, 0.9 },
		drag = 1.4,
		emission = 0,
		rot = { 0, 360 },
	})
	local dab = SgKit.brush("debris", EARTH, FURY_RUN + 1.2, {
		speed = { 10, 20 },
		life = { 0.5, 0.9 },
		size = { 1.3, 0.6 },
		alpha = { 0, 0.4 },
		spread = 30,
		accel = Vector3.new(0, -48, 0),
		rot = { 0, 360 },
		to = EARTH_DARK,
	})
	for k, share in { 0.25, 0.5, 0.75, 0.97 } do
		local r = reach * share
		Clock.after(FURY_RUN * share, function()
			local spots = {}
			circle(ctx.at, amount(6 + 3 * k, simple), r, k * 0.45, function(spot: Vector3, out: Vector3)
				table.insert(spots, { from = spot + UP * 0.6, vel = out * 3 + UP * rng:NextNumber(15, 24) })
			end)
			throw(spots, { 2.2, 4.2 }, EARTH, EARTH_DARK, Enum.Material.Slate, { 0.85, 1.05 })
			circle(ctx.at, edge(6 + 3 * k, simple), r, 0, function(spot: Vector3)
				dab(upFrame(spot + UP * 0.4), 1)
			end)
		end)
	end
	SgKit.sparks(ctx.at + UP * 2, TORCH, 30, 34, { simple = simple, life = { 0.5, 0.9 }, size = { 0.7, 0 } })
	SgKit.flash(chest(ctx, 5), TORCH, 46, 2.6, 0.5)
	STRIKES.earth(fighters(ctx.at, reach), simple)
end

-- The pieces ----------------------------------------------------------------------------------------------------------

BossFx.pieces = table.freeze({
	furyGrimrok = { blow = furyGrimrok },
	furyMorvane = { blow = furyMorvane },
	furyAzgor = { blow = furyAzgor },
	furyVaelgrath = { blow = furyVaelgrath },
	flightPass = { blow = flightPass },
	landing = { wind = landingWind, blow = landingBlow },
	requiem = { wind = requiem, blow = requiemBlow },
	absoluteZero = { wind = absoluteZero, blow = absoluteZeroBlow },
	endlessWinter = { wind = endlessWinter, blow = endlessWinterBlow },
	deathRing = { wind = deathRing, blow = deathRingBlow },
	inferno = { wind = inferno, blow = infernoBlow },
	glacialRing = { wind = glacialRing, blow = glacialRingBlow },
} :: { [string]: Piece })

-- What a "tele" / "blow" event says about the area.
function BossFx.ctx(event: { [string]: any }, windup: number, caster: Model?, simple: boolean): Ctx
	local area = event.cf :: CFrame
	return {
		at = kit.ground(area.Position),
		area = area,
		r = tonumber(event.r) or 10,
		ir = tonumber(event.ir) or 0,
		l = tonumber(event.l) or 0,
		w = tonumber(event.w) or 0,
		windup = math.max(0.05, windup),
		caster = caster,
		simple = simple,
	}
end

-- The winds running now, by the attack ("caster|attack"): the blow or a cancel ends them.
local winds: { [string]: Stop } = {}

-- The boss's own effect of a telegraph event (Data/BossMotions `fx` / `events`) and its shake.
function BossFx.of(event: { [string]: any }, bossId: string?): (string?, number)
	if bossId and type(event.a) == "string" and typeof(event.cf) == "CFrame" then
		return BossMotions.fx(bossId, event.a)
	end
	return nil, 0
end

function BossFx.wind(name: string, key: string, ctx: Ctx)
	local piece = BossFx.pieces[name]
	local wind = piece and piece.wind
	BossFx.cancel(key)
	if wind and not Pool.inViewport() then
		winds[key] = wind(ctx)
	end
end

function BossFx.blow(name: string, key: string, ctx: Ctx)
	local stop = winds[key]
	winds[key] = nil
	if stop then
		stop(false)
	end
	local piece = BossFx.pieces[name]
	if piece and not Pool.inViewport() then
		piece.blow(ctx)
	end
end

-- The spell was broken (or its caster fell): the wind falls apart without a blow.
function BossFx.cancel(key: string)
	local stop = winds[key]
	winds[key] = nil
	if stop then
		stop(true)
	end
end

return BossFx
