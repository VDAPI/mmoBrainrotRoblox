--!strict
-- The Mage's skill signatures (owner 2026-12-08: "każda umiejętność inna, dużo particli, nie kwadraty"): the
-- `sgm` pieces named in Data/SkillVfx (castFx while the cast gathers, releaseFx when it is let go, impact lists
-- when the blow lands), described in Data/SgVfxMage, registered through Vfx/LmPieces. Built only from Vfx/SgKit:
-- textured particles, beams, trails on invisible carriers and glowing ground images.
-- Four schools that read at a glance: FIRE (looping fire flipbook, white-hot cores, embers, black smoke), ICE (ice
-- shards, frost mist, pale cyan, crystal blooms, snow), LIGHTNING (textured bolts of SgKit.bolt, crackling sparks,
-- violet-white flashes), ARCANE (violet and blue stars, the Mage's rune, magic circles, swirling motes). Every cast
-- gathers in the hands or at the weapon's tip in its own way and grows with the spell (a flick for Fire Bolt, a sun
-- for Pyroblast); the shared cores and trails of a school (sgmHeatFlash / sgmCinders, sgmFrostFlash / sgmRime,
-- sgmStormCore / sgmStatic, sgmArcaneCore / sgmMotes, the element-adaptive sgmElemCore / sgmElemAsh) carry the
-- school, the body piece of each skill its shape. Looks only.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Elements = require(ReplicatedStorage.Shared.Data.Elements)
local LmTypes = require(script.Parent.LmTypes)
local Pool = require(script.Parent.Pool)
local SgKit = require(script.Parent.SgKit)

type Ctx = LmTypes.Ctx
type Piece = LmTypes.Piece
type Opts = SgKit.EmitOpts
type Follow = SgKit.Follow

local pieces: { [string]: Piece } = {}

local kp = SgKit.kp
local rng = SgKit.rng
local WHITE = SgKit.WHITE
local UP = Vector3.yAxis
local DOWN = -Vector3.yAxis

-- Palettes ----------------------------------------------------------------------------------------------------------

local FIRE_HOT = Color3.fromHex("#FFF1C8")
local FIRE_DEEP = Color3.fromHex("#B3260A")
local SMOKE = Color3.fromHex("#1E1814")
local ROCK = Color3.fromHex("#3A2A22")
local DUST = Color3.fromHex("#8A7A66")
local ICE_WHITE = Color3.fromHex("#F2FCFF")
local ICE_DEEP = Color3.fromHex("#3F8FD6")
local MIST = Color3.fromHex("#D8F1FF")
-- (Studio round 15, 2026-12-09: the storm's white (244,240,255), and cores and lights lightened from it, read white,
-- not violet: Thunder Strike, Ball Lightning, Storm Armor) the storm's brightest is a lilac white
local STORM_WHITE = Color3.fromHex("#D0C4FF")
local STORM_VIOLET = Color3.fromHex("#B49BFF")
local STORM_DEEP = Color3.fromHex("#8C6CFF") -- (Studio round 11: lilac under bloom read white) a deeper violet
local CLOUD = Color3.fromHex("#2A2A36")
local ARC_VIOLET = Color3.fromHex("#B07CFF")
local ARC_BLUE = Color3.fromHex("#6FA8FF")
local ARC_PALE = Color3.fromHex("#F0E2FF")
local ARC_DEEP = Color3.fromHex("#5B2FC4") -- the dark body under a bright arcane beam (Arcane Torrent)
local POISON_DEEP = Color3.fromHex("#2F5A12")

local EL: { [string]: Color3 } = {}
for name, hex in Elements.COLORS do
	EL[name] = Color3.fromHex(hex)
end
local FOUR = { EL.fire or FIRE_DEEP, EL.ice or MIST, EL.lightning or STORM_WHITE, ARC_VIOLET }

local function ns(points: { number }): NumberSequence
	local keys = {}
	for i = 1, #points, 2 do
		table.insert(keys, kp(points[i], points[i + 1]))
	end
	return NumberSequence.new(keys)
end

local function cs(a: Color3, b: Color3, c: Color3): ColorSequence
	return ColorSequence.new({
		ColorSequenceKeypoint.new(0, a),
		ColorSequenceKeypoint.new(0.45, b),
		ColorSequenceKeypoint.new(1, c),
	})
end

-- White-hot at birth, the flame's colour, dark red as it dies.
local function fireSeq(color: Color3): ColorSequence
	return cs(FIRE_HOT:Lerp(color, 0.25), color, FIRE_DEEP:Lerp(color, 0.2))
end

local function iceSeq(color: Color3): ColorSequence
	return cs(ICE_WHITE, color:Lerp(ICE_WHITE, 0.3), ICE_DEEP:Lerp(color, 0.4))
end

local function stormSeq(color: Color3): ColorSequence
	return cs(STORM_WHITE, STORM_VIOLET:Lerp(color, 0.35), color)
end

local function arcSeq(): ColorSequence
	return cs(ARC_PALE, ARC_VIOLET, ARC_BLUE)
end

-- The school of a piece's skill: the weapon's element for an element look (adaptive skills), else the skill's own,
-- else arcane.
local function schoolOf(ctx: Ctx): string
	if ctx.entry and ctx.entry.color == "element" then
		local el = ctx.data.el
		if type(el) == "string" and EL[el] then
			return el
		end
	end
	local own = ctx.skill and ctx.skill.element
	return if type(own) == "string" and EL[own] then own else "arcane"
end

-- Small helpers --------------------------------------------------------------------------------------------------------

local function with(base: Opts, extra: Opts?): Opts
	local o: Opts = table.clone(base)
	if extra then
		for k, v in extra :: any do
			(o :: any)[k] = v
		end
	end
	return o
end

local function around(r: number): Vector3
	local a = rng:NextNumber(0, math.pi * 2)
	local d = r * math.sqrt(rng:NextNumber())
	return Vector3.new(math.cos(a) * d, 0, math.sin(a) * d)
end

local function onRing(r: number, a: number): Vector3
	return Vector3.new(math.cos(a) * r, 0, math.sin(a) * r)
end

local function unitOr(v: Vector3, fallback: Vector3): Vector3
	return if v.Magnitude > 1e-3 then v.Unit else fallback
end

local function ground(p: Vector3): Vector3
	return SgKit.ground(p)
end

local function light(ctx: Ctx, at: Vector3, color: Color3, range: number, brightness: number, seconds: number)
	if not ctx.simple then
		SgKit.flash(at, color, range, brightness, seconds)
	end
end

-- Calls `fn(i)` every `step` s for `seconds` on the effect clock (i from 1), stopping early once `live` says no.
local function every(seconds: number, step: number, fn: (i: number) -> (), live: (() -> boolean)?)
	local nextAt = 0
	local i = 0
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		if live and not live() then
			return false
		end
		while t >= nextAt and nextAt < seconds do
			i += 1
			fn(i)
			nextAt += step
		end
		return true
	end)
end

-- The centre of the model the blow is on, else the impact point.
local function bodyOf(ctx: Ctx): Model?
	local t = ctx.target
	if t and t.Parent then
		return t
	end
	local c = ctx.caster
	return if c and c.Parent then c else nil
end

local function centreFn(model: Model?, fallback: Vector3?): () -> Vector3?
	return function(): Vector3?
		local root = SgKit.root(model)
		if root then
			return root.Position
		end
		return fallback
	end
end

-- A glowing image that follows a point (not laid on the ground): flat and turning, or standing with its face along
-- `face()` (a rune before a hand, the tear of a rift). Returns stop.
type RuneOpts = {
	seconds: number,
	spin: number?,
	from: number?, -- start size share
	grow: number?, -- share of the life it grows over
	alpha: number?,
	face: (() -> Vector3?)?,
	live: (() -> boolean)?,
}

local function rune(follow: () -> Vector3?, key: string, radius: number, color: Color3, o: RuneOpts): () -> ()
	local first = follow()
	if not first then
		return function() end
	end
	local size = radius * 2
	local holder, image = SgKit.kit.surfaceAt(key, CFrame.new(first), size * (o.from or 1), color)
	if not holder or not image then
		return function() end
	end
	local h, img = holder, image
	local seconds = o.seconds
	local grow = math.max(0.01, (o.grow or 0.25) * seconds)
	local from = o.from or 1
	local alpha = o.alpha or 0.05
	local spin = o.spin or 0
	local stopped = false
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		local p = follow()
		if stopped or not p or (o.live and not o.live()) then
			return false
		end
		local g = math.clamp(t / grow, 0, 1)
		local s = size * (from + (1 - from) * (1 - (1 - g) * (1 - g)))
		h.Size = Vector3.new(s, 0.05, s)
		local dir = if o.face then o.face() else nil
		local base = if dir and dir.Magnitude > 1e-3
			then CFrame.lookAt(p, p + dir.Unit) * CFrame.Angles(-math.pi / 2, 0, 0)
			else CFrame.new(p)
		h.CFrame = base * CFrame.Angles(0, spin * t, 0)
		local fadeAt = seconds * 0.7
		img.ImageTransparency = if t < 0.08
			then 1 - (1 - alpha) * (t / 0.08)
			elseif t > fadeAt then alpha + (1 - alpha) * ((t - fadeAt) / (seconds - fadeAt))
			else alpha
		return true
	end, function()
		Pool.releaseHolder(h)
	end)
	return function()
		stopped = true
	end
end

-- Particle layers ---------------------------------------------------------------------------------------------------

-- A burst of looping flames (white-hot to deep red), turning, `size` studs at their fullest.
local function flames(at: SgKit.Point, color: Color3, n: number, size: number, s: boolean, extra: Opts?)
	SgKit.spray(
		at,
		"fire",
		color,
		n,
		with({
			colorSeq = fireSeq(color),
			sizeSeq = ns({ 0, size * 0.45, 0.3, size, 1, size * 0.25 }),
			alphaSeq = ns({ 0, 0.1, 0.6, 0.35, 1, 1 }),
			rot = { 0, 360 },
			rotSpeed = { -160, 160 },
			life = { 0.35, 0.7 },
			speed = { 2, 6 },
			emission = 1,
			simple = s,
		}, extra)
	)
end

-- Black smoke, lit like the scene, rolling up and swelling.
local function smoke(at: SgKit.Point, n: number, size: number, s: boolean, extra: Opts?)
	SgKit.spray(
		at,
		"smoke",
		SMOKE,
		n,
		with({
			sizeSeq = ns({ 0, size * 0.5, 1, size * 1.4 }),
			alphaSeq = ns({ 0, 0.45, 0.4, 0.55, 1, 1 }),
			rot = { 0, 360 },
			rotSpeed = { -30, 30 },
			life = { 1, 1.8 },
			speed = { 1, 3 },
			accel = Vector3.new(0, 4, 0),
			drag = 1.5,
			emission = 0,
			simple = s,
		}, extra)
	)
end

-- Ice shards tumbling out and falling.
local function shards(at: SgKit.Point, color: Color3, n: number, speed: number, size: number, s: boolean, extra: Opts?)
	SgKit.spray(
		at,
		"iceShard",
		color,
		n,
		with({
			colorSeq = iceSeq(color),
			size = { size, size * 0.3 },
			speed = { speed * 0.5, speed },
			life = { 0.4, 0.75 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			accel = Vector3.new(0, -32, 0),
			drag = 1.5,
			emission = 0.7,
			simple = s,
		}, extra)
	)
end

-- Frost mist: pale smoke with a faint glow, low and slow.
local function mist(at: SgKit.Point, color: Color3, n: number, size: number, s: boolean, extra: Opts?)
	SgKit.spray(
		at,
		"smoke",
		MIST:Lerp(color, 0.25),
		n,
		with({
			sizeSeq = ns({ 0, size * 0.5, 1, size * 1.5 }),
			alphaSeq = ns({ 0, 0.55, 0.4, 0.6, 1, 1 }),
			rot = { 0, 360 },
			rotSpeed = { -25, 25 },
			life = { 0.8, 1.4 },
			speed = { 1, 3 },
			drag = 2,
			emission = 0.25,
			simple = s,
		}, extra)
	)
end

-- Twinkling stars (arcane motes, ice glitter).
local function stars(at: SgKit.Point, color: Color3, n: number, speed: number, size: number, s: boolean, extra: Opts?)
	SgKit.spray(
		at,
		"star",
		color,
		n,
		with({
			sizeSeq = ns({ 0, 0, 0.15, size, 0.5, size * 0.6, 0.75, size, 1, 0 }),
			alpha = { 0, 1 },
			speed = { speed * 0.4, speed },
			life = { 0.5, 1 },
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
			drag = 3,
			simple = s,
		}, extra)
	)
end

-- A soft glow (a still core): `n` glows of `size` living `life`.
local function glowAt(at: SgKit.Point, color: Color3, size: number, life: number, s: boolean, extra: Opts?)
	SgKit.spray(
		at,
		"glow",
		color,
		2,
		with({
			speed = { 0, 0 },
			life = { life * 0.85, life },
			sizeSeq = ns({ 0, size * 0.6, 0.3, size, 1, size * 1.2 }),
			alphaSeq = ns({ 0, 0.15, 0.6, 0.35, 1, 1 }),
			exact = true,
			simple = s,
		}, extra)
	)
end

-- Short jagged lightning a -> b (textured beams): `pieces` segments, one flicker, no glow at the ends; `look` sets how
-- far its core is lightened toward white and its brightness (SgKit.BoltOpts white / brightness). (Studio round 13,
-- 2026-12-09: "core (217,204,235) at brightness 3", "segments make a white streak": a bolt's default core 0.4 toward
-- white at brightness 3 clips to white under bloom) by default a quarter toward white at 1.6, which keeps the violet.
type ArcLook = { white: number?, brightness: number?, life: number? }
local function arc(a: Vector3, b: Vector3, color: Color3, width: number, s: boolean, pieces: number?, look: ArcLook?)
	SgKit.bolt(a, b, color, {
		width = width,
		pieces = pieces or 2,
		flickers = 1,
		forks = 0,
		seconds = if look and look.life then look.life else 0.14,
		jag = math.min(1.2, (b - a).Magnitude * 0.25),
		glow = false,
		white = if look and look.white then look.white else 0.25,
		brightness = if look and look.brightness then look.brightness else 1.6,
		simple = s,
	})
end

-- Crackling sparks: fast short streaks.
local function crackle(at: SgKit.Point, color: Color3, n: number, speed: number, s: boolean, extra: Opts?)
	SgKit.spray(
		at,
		"spark",
		STORM_WHITE:Lerp(color, 0.4),
		n,
		with({
			speed = { speed * 0.5, speed },
			life = { 0.08, 0.22 },
			size = { 0.35, 0 },
			parallel = true,
			squash = -0.5,
			drag = 6,
			simple = s,
		}, extra)
	)
end

-- Casting ------------------------------------------------------------------------------------------------------------

-- The hand a cast gathers in when the entry has no `launch` (that is for projectiles only): the motion's working hand.
local HAND: { [string]: string } = {
	chainLightning = "r",
	meteor = "both",
	firewall = "tip",
	meteorStorm = "both",
	flameWave = "both",
	combustion = "r",
	immolate = "tip",
	hailstorm = "tip",
	frozenOrb = "r",
	deepFreeze = "both",
	shatter = "r",
	blizzard = "both",
	staticShock = "l",
	thunderStrike = "tip",
	ballLightning = "both",
	lightningLance = "both",
	tempest = "both",
	cataclysm = "both",
}

type Cast = {
	follow: Follow, -- the gathering point (nil once cut short)
	at: (where: string) -> Follow, -- another point of the caster (a hand, the feet)
	live: () -> boolean,
	seconds: number,
	watch: (stop: () -> ()) -> (), -- put out when the cast is cut short
}

local function castOf(ctx: Ctx): Cast?
	local caster = ctx.caster
	if not caster or not caster.Parent then
		return nil
	end
	local launch = ctx.launch
	local cancelled = ctx.cancelled
	local function live(): boolean
		if not caster.Parent then
			return false
		end
		return not (cancelled and cancelled())
	end
	local function follow(): CFrame?
		if not live() then
			return nil
		end
		local p = if launch and ctx.entry.launch then launch() else SgKit.point(caster, HAND[ctx.skill.id] or "tip")
		return if p then CFrame.new(p) else nil
	end
	local function at(where: string): Follow
		return function(): CFrame?
			if not live() then
				return nil
			end
			local p = SgKit.point(caster, where)
			return if p then CFrame.new(p) else nil
		end
	end
	local seconds = math.max(0.12, ctx.seconds)
	local stops: { () -> () } = {}
	SgKit.over(seconds + 1.5, function(): boolean?
		if not live() then
			for _, stop in stops do
				stop()
			end
			return false
		end
		return true
	end)
	return {
		follow = follow,
		at = at,
		live = live,
		seconds = seconds,
		watch = function(stop: () -> ())
			table.insert(stops, stop)
		end,
	}
end

local function pos(f: Follow): () -> Vector3?
	return function(): Vector3?
		local cf = f()
		return if cf then cf.Position else nil
	end
end

-- A ground image under the caster's feet that follows him while the cast gathers (put out when cut short).
local function feetRune(ctx: Ctx, k: Cast, key: string, radius: number, color: Color3, seconds: number, spin: number)
	local caster = ctx.caster
	local p = SgKit.point(caster, "feet")
	if not p then
		return
	end
	k.watch(SgKit.disc(p, key, radius, color, {
		seconds = seconds,
		from = 0.2,
		grow = 0.6,
		spin = spin,
		alpha = 0.15,
		follow = function(): Vector3?
			local root = SgKit.root(caster)
			return if root then root.Position else nil
		end,
	}))
end

-- A stream at the gathering point whose size grows in `stages` (a sun swelling in the hands).
local function growing(k: Cast, f: Follow, key: string, color: Color3, rate: number, sizes: { number }, extra: Opts?)
	local n = #sizes
	local share = k.seconds / n
	for i, size in sizes do
		SgKit.after((i - 1) * share, function()
			if not k.live() then
				return
			end
			SgKit.stream(
				f,
				key,
				color,
				rate,
				share + 0.04,
				with({
					speed = { 0, 0.4 },
					life = { 0.12, 0.2 },
					sizeSeq = ns({ 0, size * 0.8, 1, size }),
					alpha = { 0.1, 1 },
					locked = true,
					rot = { 0, 360 },
					rotSpeed = { -90, 90 },
				}, extra)
			)
		end)
	end
end

-- Projectiles: the shot's flight as the controller flies it (Library.projectile: homing, `speed`, capped).
type Shot = { from: Vector3, goal: () -> Vector3, seconds: number }

local function shotOf(ctx: Ctx): Shot?
	local from, aim = ctx.at, ctx.aim
	if not from or not aim then
		return nil
	end
	local target = ctx.target
	local fixed: Vector3 = aim
	local function goal(): Vector3
		if target and target.Parent then
			return SgKit.centre(target)
		end
		return fixed
	end
	local circle = ctx.skill.type == "circleTarget"
	local speed = if circle then 140 else 90
	local cap = if circle then 0.8 else Config.Vfx.shotMaxTime
	return { from = from, goal = goal, seconds = math.clamp((goal() - from).Magnitude / speed, 0.05, cap) }
end

local function homing(shot: Shot): (u: number) -> Vector3?
	return function(u: number): Vector3?
		return shot.from:Lerp(shot.goal(), u)
	end
end

-- School cores and trails ---------------------------------------------------------------------------------------------

-- The size of a skill's core flash (studs).
local CORE: { [string]: number } = {
	firebolt = 2.2,
	fireball = 5,
	meteor = 7,
	meteorStorm = 4,
	flameWave = 3,
	emberShield = 3.5,
	pyroblast = 7.5,
	combustion = 5,
	immolate = 3.5,
	iceShard = 2.2,
	glacialSpike = 4.5,
	frostNova = 5,
	hailstorm = 3,
	blizzard = 4,
	iceBarrier = 3.5,
	frozenOrb = 2.5,
	deepFreeze = 4,
	shatter = 5,
	lightningBolt = 2.4,
	chainLightning = 1.6, -- (Studio round 10: the white core swallowed the bolt)
	staticShock = 3,
	stormArmor = 4,
	thunderStrike = 3.5, -- (Studio round 16: a 6.5 core under the bolt's own glow whited out the frame)
	firewall = 3.5,
	ballLightning = 3,
	lightningLance = 4,
	tempest = 4,
	blink = 3,
	manaShield = 4,
	evocation = 3.5,
	arcaneDischarge = 2.5,
	counterspell = 2, -- drzewka 2.0
	arcaneTorrent = 1.6,
	elementalVortex = 4,
	cataclysm = 6,
}

local function coreSize(ctx: Ctx): number
	return CORE[ctx.skill.id] or (2 + 1.5 * ctx.scale)
end

local function coreFire(ctx: Ctx, at: Vector3)
	local size, s, color = coreSize(ctx), ctx.simple, ctx.color
	SgKit.core(at, FIRE_HOT:Lerp(color, 0.3), size, 0.22, s)
	flames(at, color, 8, size * 0.7, s, { speed = { 3, 7 }, life = { 0.18, 0.34 }, drag = 5 })
	light(ctx, at, color, size * 4, 5, 0.3)
end

local function coreIce(ctx: Ctx, at: Vector3)
	local size, s, color = coreSize(ctx), ctx.simple, ctx.color
	SgKit.core(at, ICE_WHITE:Lerp(color, 0.25), size, 0.2, s)
	stars(at, ICE_WHITE, 6, size * 2, size * 0.35, s, { life = { 0.25, 0.45 } })
	light(ctx, at, color, size * 3.5, 4, 0.28)
end

-- (Studio round 11: Chain Lightning "core white/cream, no violet tint at the end") a violet core where the chain strikes;
-- (round 15: the other storm cores and their second flash, (244,240,255) at 4, read white) every core a third violet
local CORE_TINT: { [string]: number } = { chainLightning = 0.7, lightningBolt = 0.5 }

local function coreStorm(ctx: Ctx, at: Vector3)
	local size, s, color = coreSize(ctx), ctx.simple, ctx.color
	SgKit.core(at, STORM_WHITE:Lerp(STORM_DEEP, CORE_TINT[ctx.skill.id] or 0.3), size, 0.14, s)
	crackle(at, color, 18, size * 7, s)
	light(ctx, at, STORM_VIOLET:Lerp(color, 0.3), size * 4, 4, 0.12)
	if not ctx.simple then
		SgKit.after(0.13, light, ctx, at, STORM_WHITE, size * 3, 3, 0.08)
	end
end

local function coreArcane(ctx: Ctx, at: Vector3)
	local size, s = coreSize(ctx), ctx.simple
	SgKit.core(at, ARC_PALE:Lerp(ctx.color, 0.3), size, 0.24, s)
	stars(at, ARC_PALE, 8, size * 2.5, size * 0.3, s, { colorSeq = arcSeq(), life = { 0.3, 0.55 } })
	light(ctx, at, ctx.color, size * 3.5, 4, 0.3)
end

local function trailFire(ctx: Ctx, at: Vector3, size: number)
	local s, color = ctx.simple, ctx.color
	smoke(at + Vector3.new(0, size * 0.3, 0), 6, size * 0.8, s, { area = Vector3.new(size, 0.5, size) })
	SgKit.embers(at, color:Lerp(FIRE_HOT, 0.3), 16, size * 1.2, { simple = s, life = { 1, 1.8 } })
	flames(ground(at) + Vector3.new(0, 0.4, 0), color, 6, size * 0.45, s, {
		area = Vector3.new(size * 1.2, 0.2, size * 1.2),
		speed = { 0.5, 1.5 },
		accel = Vector3.new(0, 4, 0),
		life = { 0.5, 0.9 },
	})
end

local function trailIce(ctx: Ctx, at: Vector3, size: number, frost: boolean)
	local s, color = ctx.simple, ctx.color
	local g = ground(at)
	mist(g + Vector3.new(0, 0.6, 0), color, 6, size * 0.7, s, {
		area = Vector3.new(size * 1.4, 0.3, size * 1.4),
		speed = { 0.3, 1 },
		life = { 1.2, 1.8 },
	})
	SgKit.spray(at + Vector3.new(0, 1.5, 0), "spark", ICE_WHITE, 18, {
		area = Vector3.new(size * 1.5, 1.5, size * 1.5),
		speed = { 0.2, 0.8 },
		life = { 1, 1.6 },
		size = { 0.2, 0.05 },
		accel = Vector3.new(0, -2.5, 0),
		drag = 1,
		simple = s,
	})
	if frost then
		SgKit.disc(g, "hitStar", size * 0.9, MIST:Lerp(color, 0.3), {
			seconds = 1.6,
			from = 0.3,
			grow = 0.15,
			alpha = 0.35,
			spin = 0,
		})
	end
end

local function trailStorm(ctx: Ctx, at: Vector3, size: number)
	local s, color = ctx.simple, ctx.color
	SgKit.spray(at, "spark", STORM_WHITE:Lerp(color, 0.5), 14, {
		area = Vector3.new(size, size, size),
		speed = { 0.5, 2 },
		life = { 0.3, 0.7 },
		size = { 0.3, 0 },
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		simple = s,
	})
	SgKit.spray(at, "glow", STORM_VIOLET, 6, {
		area = Vector3.new(size, size * 0.6, size),
		speed = { 0.3, 1 },
		life = { 0.5, 0.9 },
		sizeSeq = ns({ 0, 0.2, 0.2, 0.7, 1, 0 }),
		accel = Vector3.new(0, 2, 0),
		simple = s,
	})
	-- a flicker of tiny sparks crawling a moment later
	SgKit.after(0.25, function()
		crackle(at, color, 8, 8, s, { area = Vector3.new(size, size * 0.5, size), life = { 0.05, 0.12 } })
	end)
end

local function trailArcane(ctx: Ctx, at: Vector3, size: number)
	local s = ctx.simple
	stars(at, ARC_PALE, 12, 2, 0.45, s, {
		colorSeq = arcSeq(),
		area = Vector3.new(size, size * 0.5, size),
		life = { 0.8, 1.5 },
		accel = Vector3.new(0, 2.5, 0),
	})
	SgKit.spray(at, "glow", ARC_BLUE, 8, {
		area = Vector3.new(size, size * 0.4, size),
		speed = { 0.2, 1 },
		life = { 0.7, 1.2 },
		sizeSeq = ns({ 0, 0.1, 0.3, 0.6, 1, 0 }),
		accel = Vector3.new(0, 3, 0),
		drag = 1,
		simple = s,
	})
end

local function trailPoison(ctx: Ctx, at: Vector3, size: number)
	local s, color = ctx.simple, ctx.color
	SgKit.spray(at, "poisonBubble", color, 14, {
		area = Vector3.new(size, 0.5, size),
		speed = { 0.5, 2 },
		life = { 0.7, 1.3 },
		size = { 0.3, 0.6 },
		accel = Vector3.new(0, 3, 0),
		simple = s,
	})
	SgKit.spray(ground(at) + Vector3.new(0, 0.5, 0), "smoke", POISON_DEEP:Lerp(color, 0.5), 6, {
		area = Vector3.new(size, 0.3, size),
		sizeSeq = ns({ 0, size * 0.4, 1, size }),
		alphaSeq = ns({ 0, 0.5, 1, 1 }),
		speed = { 0.3, 1 },
		life = { 1, 1.5 },
		emission = 0.2,
		simple = s,
	})
end

local function centreOfBlow(ctx: Ctx): Vector3?
	return ctx.at
end

-- the flash of a fire blow: a white-hot core, a puff of flame and its light
pieces.sgmHeatFlash = function(ctx: Ctx)
	local at = centreOfBlow(ctx)
	if at then
		coreFire(ctx, at)
	end
end

-- what a fire blow leaves: black smoke rolling up, embers drifting, small flames licking the ground
pieces.sgmCinders = function(ctx: Ctx)
	local at = centreOfBlow(ctx)
	if at then
		trailFire(ctx, at, math.clamp(coreSize(ctx) * 0.6, 1.2, 5))
	end
end

-- the flash of an ice blow: a pale core, star glints, a cold light
pieces.sgmFrostFlash = function(ctx: Ctx)
	local at = centreOfBlow(ctx)
	if at then
		coreIce(ctx, at)
	end
end

-- what an ice blow leaves: low frost mist, snow glitter falling, a frost star on the ground
pieces.sgmRime = function(ctx: Ctx)
	local at = centreOfBlow(ctx)
	if at then
		trailIce(ctx, at, math.clamp(coreSize(ctx) * 0.6, 1.2, 5), true)
	end
end

-- the flash of a lightning blow: a violet-white core, crackling sparks, a double flicker of light
pieces.sgmStormCore = function(ctx: Ctx)
	local at = centreOfBlow(ctx)
	if at then
		coreStorm(ctx, at)
	end
end

-- what a lightning blow leaves: sparks spinning a moment, violet motes, a late flicker of tiny crackles
pieces.sgmStatic = function(ctx: Ctx)
	local at = centreOfBlow(ctx)
	if at then
		trailStorm(ctx, at, math.clamp(coreSize(ctx) * 0.5, 1, 4))
	end
end

-- the flash of an arcane blow: a violet core, a burst of stars, a violet light
pieces.sgmArcaneCore = function(ctx: Ctx)
	local at = centreOfBlow(ctx)
	if at then
		coreArcane(ctx, at)
	end
end

-- what an arcane blow leaves: stars and blue motes drifting up
pieces.sgmMotes = function(ctx: Ctx)
	local at = centreOfBlow(ctx)
	if at then
		trailArcane(ctx, at, math.clamp(coreSize(ctx) * 0.6, 1.2, 5))
	end
end

-- the flash of an element-adaptive blow in the weapon's school
pieces.sgmElemCore = function(ctx: Ctx)
	local at = centreOfBlow(ctx)
	if not at then
		return
	end
	local school = schoolOf(ctx)
	if school == "fire" then
		coreFire(ctx, at)
	elseif school == "ice" then
		coreIce(ctx, at)
	elseif school == "lightning" then
		coreStorm(ctx, at)
	else
		coreArcane(ctx, at)
	end
end

-- what an element-adaptive blow leaves, in the weapon's school
pieces.sgmElemAsh = function(ctx: Ctx)
	local at = centreOfBlow(ctx)
	if not at then
		return
	end
	local school = schoolOf(ctx)
	local size = math.clamp(ctx.radius * 0.4, 1.5, 5)
	if school == "fire" then
		trailFire(ctx, at, size)
	elseif school == "ice" then
		trailIce(ctx, at, size, true)
	elseif school == "lightning" then
		trailStorm(ctx, at, size)
	elseif school == "poison" then
		trailPoison(ctx, at, size)
	else
		trailArcane(ctx, at, size)
	end
end

-- FIRE ---------------------------------------------------------------------------------------------------------------

-- Fire Bolt: a quick flick, a flame licking the tip, a small fire comet, a splash of fire.
pieces.sgmFireboltCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	SgKit.stream(k.follow, "fire", color, 45, k.seconds + 0.05, {
		colorSeq = fireSeq(color),
		speed = { 0.5, 2 },
		life = { 0.15, 0.28 },
		sizeSeq = ns({ 0, 0.3, 0.4, 0.7, 1, 0.1 }),
		accel = Vector3.new(0, 6, 0),
		rot = { 0, 360 },
		simple = s,
	})
	SgKit.gather(k.follow, "spark", FIRE_HOT, 1.4, 40, k.seconds, { simple = s, size = { 0.18, 0.3 } })
end

pieces.sgmFireboltShot = function(ctx: Ctx)
	local shot = shotOf(ctx)
	if not shot then
		return
	end
	local s, color = ctx.simple, ctx.color
	local dir = unitOr(shot.goal() - shot.from, UP)
	flames(shot.from, color, 8, 0.9, s, { dir = dir, spread = 25, speed = { 4, 9 }, life = { 0.12, 0.25 }, drag = 6 })
	SgKit.ribbon(homing(shot), shot.seconds, color, {
		width = 0.6,
		life = 0.18,
		key = "trailStreak",
		emit = "fire",
		rate = 70,
		emitOpts = {
			colorSeq = fireSeq(color),
			speed = { 0.3, 1.2 },
			life = { 0.14, 0.26 },
			sizeSeq = ns({ 0, 0.9, 1, 0.15 }),
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
			simple = s,
		},
		simple = s,
	})
end

pieces.sgmFireboltHit = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	flames(at, color, 14, 1.4, s, { speed = { 6, 12 }, drag = 5, life = { 0.25, 0.45 } })
	SgKit.sparks(at, color:Lerp(FIRE_HOT, 0.3), 16, 22, { simple = s })
	smoke(at, 3, 1.2, s, { life = { 0.6, 1 } })
end

-- Fireball's old look, kept for Elemental Burst only until that has a file of its own (Vfx/SkillFx; Fireball has): fire
-- gathered at the hip between both hands over a burning rune, a big flaming orb, a fire mushroom.
pieces.sgmFireballCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	SgKit.gather(k.follow, "spark", FIRE_HOT:Lerp(color, 0.4), 2.6, 45, k.seconds, { simple = s })
	growing(k, k.follow, "fire", color, 30, { 0.8, 1.4, 2 }, { colorSeq = fireSeq(color), simple = s })
	SgKit.stream(k.follow, "glow", FIRE_HOT, 12, k.seconds, {
		speed = { 0, 0 },
		life = { 0.1, 0.16 },
		size = { 1.2, 1.6 },
		locked = true,
		simple = s,
	})
	feetRune(ctx, k, "runeMage", 2.4, FIRE_DEEP:Lerp(color, 0.5), k.seconds + 0.3, 1.5)
end

pieces.sgmFireballShot = function(ctx: Ctx)
	local shot = shotOf(ctx)
	if not shot then
		return
	end
	local s, color = ctx.simple, ctx.color
	local dir = unitOr(shot.goal() - shot.from, UP)
	flames(shot.from, color, 12, 1.6, s, { dir = dir, spread = 40, speed = { 4, 8 }, life = { 0.2, 0.35 }, drag = 5 })
	smoke(shot.from, 4, 1.4, s, { dir = -dir, spread = 50, life = { 0.6, 1 } })
	SgKit.ribbon(homing(shot), shot.seconds, color, {
		width = 1.2,
		life = 0.28,
		emit = "fire",
		rate = 60,
		emitOpts = {
			colorSeq = fireSeq(color),
			speed = { 0.5, 1.5 },
			life = { 0.2, 0.4 },
			sizeSeq = ns({ 0, 1.6, 1, 0.4 }),
			rot = { 0, 360 },
			rotSpeed = { -180, 180 },
			simple = s,
		},
		simple = s,
	})
end

pieces.sgmFireballBlast = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local r = math.clamp(ctx.radius, 4, 14)
	local g = ground(at)
	-- the stem: a column of flame punching up
	flames(g + Vector3.new(0, 0.8, 0), color, 22, 3.2, s, {
		area = Vector3.new(r * 0.25, 0.5, r * 0.25),
		dir = UP,
		spread = 12,
		speed = { 12, 20 },
		drag = 3,
		life = { 0.45, 0.75 },
	})
	-- the cap: a rolling ball of fire and smoke on top
	SgKit.after(0.12, function()
		local cap = g + Vector3.new(0, r * 0.75, 0)
		flames(cap, color, 20, 4.2, s, {
			area = Vector3.new(r * 0.4, 0.8, r * 0.4),
			speed = { 4, 10 },
			accel = Vector3.new(0, 3, 0),
			drag = 3,
			life = { 0.55, 0.95 },
		})
		smoke(cap + Vector3.new(0, 1, 0), 12, r * 0.45, s, {
			area = Vector3.new(r * 0.4, 1, r * 0.4),
			speed = { 2, 6 },
			life = { 1.4, 2.2 },
		})
	end)
	-- the base: fire and dust rolling out over the ground
	SgKit.ring(g + Vector3.new(0, 0.6, 0), "fire", color, 26, r * 2.2, {
		colorSeq = fireSeq(color),
		life = { 0.4, 0.6 },
		sizeSeq = ns({ 0, 1.2, 0.4, 2.6, 1, 0.6 }),
		rot = { 0, 360 },
		simple = s,
	})
	SgKit.dustRing(g, r * 0.7, DUST, 14, s)
	SgKit.sparks(g + Vector3.new(0, 1, 0), color:Lerp(FIRE_HOT, 0.4), 30, 40, {
		dir = UP,
		spread = 50,
		life = { 0.6, 1.1 },
		accel = Vector3.new(0, -25, 0),
		simple = s,
	})
	SgKit.disc(g, "ring", r, FIRE_HOT:Lerp(color, 0.4), { seconds = 0.7, from = 0.15, grow = 0.35, alpha = 0.2 })
end

-- Meteor: a long call with fire spiralling up round the caster, a burning rift in the sky, a crater of fire.
pieces.sgmMeteorCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local body = centreFn(ctx.caster, nil)
	for i = 0, 1 do
		SgKit.ribbon(SgKit.helix(body, 2.4, 0.8, -2.5, 9, 1.6, i * math.pi), k.seconds, color, {
			width = 0.5,
			life = 0.3,
			emit = "fire",
			rate = 35,
			emitOpts = { colorSeq = fireSeq(color), speed = { 0, 1 }, life = { 0.2, 0.35 }, size = { 1, 0.2 } },
			simple = s,
		})
	end
	SgKit.stream(k.at("both"), "fire", color, 30, k.seconds, {
		colorSeq = fireSeq(color),
		speed = { 2, 5 },
		accel = Vector3.new(0, 12, 0),
		life = { 0.25, 0.4 },
		size = { 1, 0.2 },
		rot = { 0, 360 },
		simple = s,
	})
	feetRune(ctx, k, "runeMage", 3, FIRE_DEEP:Lerp(color, 0.5), k.seconds + 0.2, 1)
	local aim = ctx.aim
	if aim then
		k.watch(SgKit.disc(aim, "magicCircle", math.clamp(ctx.radius, 4, 14), color, {
			seconds = k.seconds + 1.2,
			from = 0.1,
			grow = 0.5,
			spin = 0.8,
			alpha = 0.3,
		}))
	end
end

-- A burning tear in the sky at `spot` facing `dir` for `seconds`: the swirl, flames and smoke pouring out, a glow.
local function skyRift(ctx: Ctx, spot: Vector3, dir: Vector3, size: number, seconds: number, color: Color3)
	local s = ctx.simple
	local face = function(): Vector3?
		return dir -- the image's face looks down the fall, at the players under it
	end
	rune(SgKit.fixed(spot), "swirl", size, color, { seconds = seconds, from = 0.1, grow = 0.15, spin = 3, face = face })
	local frame = CFrame.lookAt(spot, spot + dir)
	local hold = function(): CFrame?
		return frame
	end
	local school = schoolOf(ctx)
	local key = if school == "ice" then "iceShard" elseif school == "lightning" then "spark" else "fire"
	SgKit.stream(hold, key, color, 40, seconds, {
		colorSeq = if key == "fire" then fireSeq(color) elseif key == "iceShard" then iceSeq(color) else stormSeq(color),
		area = Vector3.new(size * 1.4, size * 1.4, 0.5),
		normal = Enum.NormalId.Front,
		spread = 25,
		speed = { 8, 16 },
		life = { 0.3, 0.6 },
		sizeSeq = ns({ 0, size * 0.25, 0.5, size * 0.35, 1, 0.1 }),
		rot = { 0, 360 },
		rotSpeed = { -150, 150 },
		parallel = key == "spark",
		simple = s,
	})
	SgKit.stream(hold, "smoke", SMOKE, 8, seconds, {
		area = Vector3.new(size * 1.6, size * 1.6, 0.5),
		sizeSeq = ns({ 0, size * 0.5, 1, size }),
		alphaSeq = ns({ 0, 0.5, 1, 1 }),
		speed = { 0.5, 2 },
		life = { 1, 1.4 },
		rot = { 0, 360 },
		rotSpeed = { -40, 40 },
		emission = 0,
		simple = s,
	})
	glowAt(
		spot,
		color:Lerp(FIRE_HOT, 0.3),
		size * 2.2,
		seconds,
		s,
		{ alphaSeq = ns({ 0, 0.6, 0.2, 0.3, 0.8, 0.4, 1, 1 }) }
	)
	light(ctx, spot, color, 30, 3, seconds)
end

-- Where Library.meteor's rock starts (it falls from there to the landing).
local METEOR_FROM = Vector3.new(-16, 42, -8)

pieces.sgmMeteorRift = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local landing = ground(at)
	local spot = landing + METEOR_FROM * 1.05
	local size = math.clamp(ctx.radius * 0.55, 3, 7)
	skyRift(ctx, spot, unitOr(landing - spot, DOWN), size, math.clamp(ctx.seconds, 0.3, 3) + 0.3, ctx.color)
end

pieces.sgmMeteorCrash = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local r = math.clamp(ctx.radius, 5, 16)
	local g = ground(at)
	flames(g + Vector3.new(0, 1, 0), color, 30, 4.5, s, {
		area = Vector3.new(r * 0.35, 1, r * 0.35),
		speed = { 6, 18 },
		accel = Vector3.new(0, 6, 0),
		drag = 3,
		life = { 0.5, 0.9 },
	})
	SgKit.spray(g + Vector3.new(0, 1, 0), "debris", ROCK, 22, {
		speed = { 18, 34 },
		dir = UP,
		spread = 55,
		life = { 0.8, 1.3 },
		size = { 1.1, 0.7 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = Vector3.new(0, -60, 0),
		emission = 0,
		simple = s,
	})
	SgKit.sparks(g + Vector3.new(0, 1, 0), color:Lerp(FIRE_HOT, 0.3), 36, 45, {
		dir = UP,
		spread = 60,
		life = { 0.6, 1.2 },
		size = { 0.45, 0 },
		simple = s,
	})
	SgKit.dustRing(g, r * 0.9, DUST, 18, s)
	-- the crater keeps burning
	flames(g + Vector3.new(0, 0.5, 0), color, 14, 2, s, {
		area = Vector3.new(r * 0.8, 0.3, r * 0.8),
		speed = { 0.5, 2 },
		accel = Vector3.new(0, 5, 0),
		life = { 0.8, 1.4 },
	})
	SgKit.disc(g, "ring", r * 1.2, FIRE_HOT:Lerp(color, 0.3), { seconds = 0.6, from = 0.1, grow = 0.3, alpha = 0.15 })
end

-- Rain of Meteors: arms sweep fire up into the sky, a huge rift opens over the circle, every rock blows a small crater.
pieces.sgmMeteorStormCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	for _, hand in { "l", "r" } do
		SgKit.stream(k.at(hand), "fire", color, 28, k.seconds, {
			colorSeq = fireSeq(color),
			speed = { 1, 3 },
			accel = Vector3.new(0, 9, 0),
			life = { 0.25, 0.4 },
			size = { 0.9, 0.15 },
			rot = { 0, 360 },
			simple = s,
		})
	end
	local body = centreFn(ctx.caster, nil)
	for i = 0, 2 do
		SgKit.ribbon(SgKit.helix(body, 3, 1, -2, 14, 1.2, i * math.pi * 2 / 3), k.seconds + 0.1, color, {
			width = 0.45,
			life = 0.35,
			simple = s,
		})
	end
	feetRune(ctx, k, "magicCircle", 3.4, FIRE_DEEP:Lerp(color, 0.5), k.seconds + 0.3, -1.2)
end

pieces.sgmStormRift = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = ground(at)
	local r = math.clamp(ctx.radius, 6, 20)
	local spot = g + Vector3.new(0, 26, 0)
	local seconds = math.clamp(ctx.seconds, 0.5, 6) + 0.6
	skyRift(ctx, spot, DOWN, r * 0.5, seconds, ctx.color)
	-- the circle glows red under it, where the rocks will fall
	SgKit.disc(g, "magicCircle", r, FIRE_DEEP:Lerp(ctx.color, 0.4), {
		seconds = seconds,
		from = 0.6,
		grow = 0.15,
		spin = 0.5,
		alpha = 0.45,
	})
end

pieces.sgmStormRock = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local r = math.clamp(ctx.radius, 3, 7)
	local g = ground(at)
	flames(g + Vector3.new(0, 1, 0), color, 16, 3, s, {
		area = Vector3.new(r * 0.4, 0.5, r * 0.4),
		speed = { 5, 12 },
		accel = Vector3.new(0, 6, 0),
		drag = 3,
		life = { 0.4, 0.7 },
	})
	SgKit.ring(g + Vector3.new(0, 0.5, 0), "fire", color, 14, r * 2.4, {
		colorSeq = fireSeq(color),
		life = { 0.3, 0.45 },
		sizeSeq = ns({ 0, 1, 0.4, 1.8, 1, 0.4 }),
		rot = { 0, 360 },
		simple = s,
	})
	SgKit.spray(g + Vector3.new(0, 0.8, 0), "debris", ROCK, 10, {
		speed = { 12, 24 },
		dir = UP,
		spread = 60,
		life = { 0.6, 1 },
		size = { 0.8, 0.5 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = Vector3.new(0, -55, 0),
		emission = 0,
		simple = s,
	})
	SgKit.dustRing(g, r * 0.7, DUST, 10, s)
end

-- Flame Wave: palms drawn back burning, then a rolling wall of flame sweeping through the cone.
pieces.sgmFlameWaveCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	for _, hand in { "l", "r" } do
		SgKit.stream(k.at(hand), "fire", color, 35, k.seconds + 0.05, {
			colorSeq = fireSeq(color),
			speed = { 0.5, 2 },
			accel = Vector3.new(0, 7, 0),
			life = { 0.18, 0.32 },
			sizeSeq = ns({ 0, 0.4, 0.4, 0.9, 1, 0.1 }),
			rot = { 0, 360 },
			simple = s,
		})
	end
	SgKit.gather(k.at("both"), "spark", FIRE_HOT:Lerp(color, 0.3), 2.2, 35, k.seconds, { simple = s })
end

pieces.sgmFlameWave = function(ctx: Ctx)
	local frame = ctx.frame
	if not frame then
		return
	end
	local s, color = ctx.simple, ctx.color
	local reach = math.clamp(tonumber(ctx.data.r) or ctx.radius, 4, 16)
	local half = math.rad(math.clamp(tonumber(ctx.data.a) or 70, 20, 180) / 2)
	local look = unitOr(Vector3.new(frame.LookVector.X, 0, frame.LookVector.Z), Vector3.new(0, 0, -1))
	local origin = ground(frame.Position)
	local width = math.max(2, 2 * reach * 0.65 * math.tan(math.min(half, math.rad(75))))
	local seconds = 0.5
	local t0 = 0
	local function front(): CFrame?
		t0 = math.min(1, t0)
		local d = reach * (0.12 + 0.88 * t0)
		local p = origin + look * d + Vector3.new(0, 1.2, 0)
		return CFrame.lookAt(p, p + look)
	end
	SgKit.over(seconds, function(u: number): boolean?
		t0 = 1 - (1 - u) * (1 - u)
		return true
	end)
	SgKit.stream(front, "fire", color, 60, seconds, {
		colorSeq = fireSeq(color),
		area = Vector3.new(width, 1.5, 0.8),
		speed = { 3, 7 },
		spread = 25,
		accel = Vector3.new(0, 5, 0) + look * 6,
		life = { 0.35, 0.6 },
		sizeSeq = ns({ 0, 1.2, 0.3, 2.6, 1, 0.6 }),
		rot = { 0, 360 },
		rotSpeed = { -160, 160 },
		simple = s,
	})
	SgKit.stream(front, "smoke", SMOKE, 14, seconds, {
		area = Vector3.new(width, 1, 0.8),
		speed = { 1, 3 },
		accel = Vector3.new(0, 5, 0),
		life = { 0.9, 1.4 },
		sizeSeq = ns({ 0, 1.5, 1, 4 }),
		alphaSeq = ns({ 0, 0.55, 1, 1 }),
		rot = { 0, 360 },
		emission = 0,
		simple = s,
	})
	SgKit.stream(front, "spark", color:Lerp(FIRE_HOT, 0.4), 30, seconds, {
		area = Vector3.new(width, 1, 0.8),
		speed = { 4, 10 },
		spread = 40,
		accel = Vector3.new(0, 6, 0),
		life = { 0.6, 1.1 },
		size = { 0.25, 0 },
		simple = s,
	})
	-- the first tongues leap out of the hands in a fan
	SgKit.spray(origin + Vector3.new(0, 1.4, 0), "spark", color:Lerp(FIRE_HOT, 0.5), 24, {
		dir = look,
		spreadXY = Vector2.new(math.deg(half), 8),
		speed = { 20, 32 },
		life = { 0.18, 0.3 },
		size = { 0.6, 0.1 },
		parallel = true,
		squash = -0.8,
		drag = 3,
		simple = s,
	})
end

-- Ember Shield: embers drawn round the crossed arms, then a ring of fire whirling round the body.
pieces.sgmEmberShieldCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	SgKit.gather(k.at("chest"), "spark", color:Lerp(FIRE_HOT, 0.3), 4, 50, k.seconds, {
		simple = s,
		size = { 0.2, 0.35 },
	})
	SgKit.stream(k.at("feet"), "fire", color, 25, k.seconds, {
		colorSeq = fireSeq(color),
		area = Vector3.new(3, 0.2, 3),
		speed = { 1, 3 },
		accel = Vector3.new(0, 6, 0),
		life = { 0.2, 0.35 },
		size = { 0.7, 0.1 },
		rot = { 0, 360 },
		simple = s,
	})
	feetRune(ctx, k, "runeMage", 2, color, k.seconds + 0.2, 2)
end

pieces.sgmEmberRing = function(ctx: Ctx)
	local model = bodyOf(ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local centre = centreFn(model, at)
	for i = 0, 2 do
		SgKit.ribbon(
			SgKit.helix(centre, 2.6, 2.4, -1.2 + i * 0.6, -0.2 + i * 0.6, 2.4, i * math.pi * 2 / 3),
			1.4,
			color,
			{
				width = 0.6,
				life = 0.3,
				emit = "fire",
				rate = 40,
				emitOpts = {
					colorSeq = fireSeq(color),
					speed = { 0, 0.5 },
					life = { 0.18, 0.32 },
					sizeSeq = ns({ 0, 1.1, 1, 0.2 }),
					rot = { 0, 360 },
					accel = Vector3.new(0, 4, 0),
				},
				simple = s,
			}
		)
	end
	local g = ground(at)
	SgKit.ring(g + Vector3.new(0, 0.5, 0), "fire", color, 24, 14, {
		colorSeq = fireSeq(color),
		life = { 0.3, 0.45 },
		sizeSeq = ns({ 0, 0.8, 0.4, 1.8, 1, 0.3 }),
		rot = { 0, 360 },
		simple = s,
	})
	flames(g + Vector3.new(0, 0.5, 0), color, 16, 2, s, {
		area = Vector3.new(2, 0.3, 2),
		dir = UP,
		spread = 20,
		speed = { 8, 14 },
		drag = 3,
		life = { 0.4, 0.6 },
	})
	SgKit.disc(
		g,
		"ring",
		3,
		color:Lerp(FIRE_HOT, 0.3),
		{ seconds = 1.2, from = 0.3, grow = 0.2, spin = 2, alpha = 0.2 }
	)
end

-- Pyroblast: a long focus, a sun swelling over the hands with a rune burning under the feet, a heavy comet, a great
-- detonation with a heat ring.
pieces.sgmPyroblastCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	growing(k, k.follow, "glow", FIRE_HOT, 14, { 0.8, 1.6, 2.6, 3.6 }, { simple = s })
	growing(k, k.follow, "fire", color, 30, { 1, 1.8, 2.8, 3.8 }, { colorSeq = fireSeq(color), simple = s })
	SgKit.gather(k.follow, "spark", FIRE_HOT:Lerp(color, 0.3), 4.5, 50, k.seconds, {
		simple = s,
		life = { 0.45, 0.6 },
		size = { 0.2, 0.4 },
	})
	SgKit.stream(k.follow, "smoke", SMOKE, 6, k.seconds, {
		speed = { 1, 2 },
		accel = Vector3.new(0, 6, 0),
		life = { 0.8, 1.2 },
		sizeSeq = ns({ 0, 1, 1, 2.6 }),
		alphaSeq = ns({ 0, 0.6, 1, 1 }),
		rot = { 0, 360 },
		emission = 0,
		simple = s,
	})
	feetRune(ctx, k, "magicCircle", 3.6, FIRE_DEEP:Lerp(color, 0.5), k.seconds + 0.25, 2.2)
	SgKit.after(math.max(0, k.seconds - 0.08), function()
		local cf = k.follow()
		if cf then
			light(ctx, cf.Position, color, 18, 4, 0.3)
		end
	end)
end

pieces.sgmPyroblastShot = function(ctx: Ctx)
	local shot = shotOf(ctx)
	if not shot then
		return
	end
	local s, color = ctx.simple, ctx.color
	local dir = unitOr(shot.goal() - shot.from, UP)
	flames(shot.from, color, 20, 2.6, s, { dir = dir, spread = 35, speed = { 6, 12 }, life = { 0.2, 0.4 }, drag = 4 })
	light(ctx, shot.from, color, 16, 4, 0.25)
	local path = homing(shot)
	SgKit.ribbon(path, shot.seconds, color, {
		width = 2,
		life = 0.35,
		emit = "fire",
		rate = 80,
		emitOpts = {
			colorSeq = fireSeq(color),
			speed = { 0.5, 2 },
			life = { 0.25, 0.45 },
			sizeSeq = ns({ 0, 2.6, 1, 0.6 }),
			rot = { 0, 360 },
			rotSpeed = { -180, 180 },
			simple = s,
		},
		simple = s,
	})
	SgKit.ribbon(path, shot.seconds, SMOKE, {
		width = 0.2,
		life = 0.1,
		emit = "smoke",
		rate = 25,
		emitOpts = {
			speed = { 0.2, 1 },
			life = { 0.6, 1 },
			sizeSeq = ns({ 0, 1.5, 1, 3.5 }),
			alphaSeq = ns({ 0, 0.5, 1, 1 }),
			rot = { 0, 360 },
			emission = 0,
			simple = s,
		},
		simple = true,
	})
end

pieces.sgmPyroblastBlast = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local g = ground(at)
	flames(at, color, 34, 5, s, { speed = { 6, 16 }, drag = 4, life = { 0.5, 0.9 }, accel = Vector3.new(0, 4, 0) })
	SgKit.disc(g, "ring", 10, FIRE_HOT, { seconds = 0.55, from = 0.08, grow = 0.4, alpha = 0.1 })
	SgKit.disc(g, "rays", 6, FIRE_HOT:Lerp(color, 0.3), { seconds = 0.4, from = 0.4, grow = 0.3, spin = 1 })
	SgKit.ring(g + Vector3.new(0, 0.6, 0), "fire", color, 30, 22, {
		colorSeq = fireSeq(color),
		life = { 0.35, 0.55 },
		sizeSeq = ns({ 0, 1.4, 0.4, 3, 1, 0.6 }),
		rot = { 0, 360 },
		simple = s,
	})
	SgKit.dustRing(g, 6, SMOKE, 16, s)
	SgKit.sparks(at, color:Lerp(FIRE_HOT, 0.4), 40, 48, { life = { 0.5, 1 }, size = { 0.45, 0 }, simple = s })
	SgKit.after(0.15, function()
		smoke(
			at + Vector3.new(0, 2, 0),
			14,
			4,
			s,
			{ area = Vector3.new(3, 2, 3), speed = { 2, 5 }, life = { 1.4, 2.2 } }
		)
	end)
end

-- Combustion: fingers ready to snap in a flicker of flame while embers rise from the target, then the flames erupt
-- from inside it.
pieces.sgmCombustionCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local hand = k.at("l")
	SgKit.stream(hand, "fire", color, 30, k.seconds + 0.05, {
		colorSeq = fireSeq(color),
		speed = { 0.5, 1.5 },
		accel = Vector3.new(0, 6, 0),
		life = { 0.12, 0.24 },
		sizeSeq = ns({ 0, 0.2, 0.4, 0.6, 1, 0.05 }),
		rot = { 0, 360 },
		simple = s,
	})
	SgKit.gather(hand, "spark", FIRE_HOT, 1.2, 30, k.seconds, { simple = s, size = { 0.15, 0.25 } })
	local target = ctx.target
	if target then
		SgKit.stream(
			function(): CFrame?
				local root = SgKit.root(target)
				return if root and k.live() then root.CFrame else nil
			end,
			"spark",
			color:Lerp(FIRE_HOT, 0.3),
			25,
			k.seconds + 0.05,
			{
				area = Vector3.new(2, 3, 2),
				speed = { 1, 3 },
				accel = Vector3.new(0, 6, 0),
				life = { 0.4, 0.7 },
				size = { 0.25, 0 },
				simple = s,
			}
		)
	end
end

pieces.sgmCombustion = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	glowAt(at, FIRE_HOT, 5, 0.35, s)
	-- tongues of fire bursting out of the body in every direction
	flames(at, color, 26, 1.8, s, {
		speed = { 18, 28 },
		drag = 6,
		life = { 0.25, 0.45 },
		sizeSeq = ns({ 0, 0.8, 0.3, 2, 1, 0.4 }),
	})
	SgKit.sparks(at, color:Lerp(FIRE_HOT, 0.4), 30, 36, { simple = s })
	-- then the fire licking up the body
	SgKit.after(0.1, function()
		flames(at - Vector3.new(0, 1, 0), color, 18, 2.4, s, {
			area = Vector3.new(2, 3, 2),
			speed = { 2, 5 },
			accel = Vector3.new(0, 10, 0),
			life = { 0.4, 0.7 },
		})
	end)
	local g = ground(at)
	local r = math.clamp(ctx.radius, 3, 10)
	SgKit.ring(g + Vector3.new(0, 0.5, 0), "fire", color, 22, r * 2, {
		colorSeq = fireSeq(color),
		life = { 0.3, 0.45 },
		sizeSeq = ns({ 0, 0.8, 0.4, 2, 1, 0.3 }),
		rot = { 0, 360 },
		simple = s,
	})
	SgKit.disc(g, "hitStar", 3, color, { seconds = 0.9, from = 0.3, grow = 0.15, alpha = 0.2 })
end

-- Immolate: the weapon swept up streaming flame, a rune catching fire under the target, a pillar of fire.
pieces.sgmImmolateCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	SgKit.stream(k.follow, "fire", color, 45, k.seconds + 0.05, {
		colorSeq = fireSeq(color),
		speed = { 0.2, 1 },
		life = { 0.2, 0.32 },
		sizeSeq = ns({ 0, 0.5, 0.4, 1, 1, 0.1 }),
		rot = { 0, 360 },
		simple = s,
	})
	local aim = ctx.aim
	if aim then
		local g = ground(aim)
		k.watch(SgKit.disc(g, "runeMage", 2, color, { seconds = k.seconds + 0.9, from = 0.2, grow = 0.3, spin = 3 }))
		SgKit.stream(SgKit.fixedFrame(g + Vector3.new(0, 0.3, 0)), "spark", color:Lerp(FIRE_HOT, 0.3), 25, k.seconds, {
			area = Vector3.new(3, 0.2, 3),
			speed = { 2, 5 },
			accel = Vector3.new(0, 4, 0),
			life = { 0.4, 0.7 },
			size = { 0.25, 0 },
			simple = s,
		})
	end
end

pieces.sgmImmolatePillar = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local g = ground(at)
	local base = SgKit.fixedFrame(g + Vector3.new(0, 0.3, 0))
	SgKit.stream(base, "fire", color, 60, 1, {
		colorSeq = fireSeq(color),
		area = Vector3.new(2.4, 0.4, 2.4),
		speed = { 16, 24 },
		spread = 8,
		drag = 1,
		life = { 0.45, 0.65 },
		sizeSeq = ns({ 0, 1.6, 0.4, 2.4, 1, 0.6 }),
		rot = { 0, 360 },
		rotSpeed = { -160, 160 },
		simple = s,
	})
	SgKit.stream(base, "glow", FIRE_HOT, 22, 0.8, {
		area = Vector3.new(1, 0.4, 1),
		speed = { 18, 26 },
		spread = 4,
		life = { 0.35, 0.45 },
		size = { 1.6, 0.6 },
		simple = s,
	})
	SgKit.ribbon(SgKit.helix(SgKit.fixed(g), 1.8, 0.6, 0.3, 11, 2, nil), 0.6, color, {
		width = 0.6,
		life = 0.35,
		emit = "fire",
		rate = 30,
		emitOpts = { colorSeq = fireSeq(color), speed = { 0, 1 }, life = { 0.2, 0.35 }, size = { 1, 0.2 } },
		simple = s,
	})
	SgKit.ring(g + Vector3.new(0, 0.5, 0), "fire", color, 16, 12, {
		colorSeq = fireSeq(color),
		life = { 0.3, 0.4 },
		size = { 1.4, 0.3 },
		rot = { 0, 360 },
		simple = s,
	})
	SgKit.disc(
		g,
		"ring",
		2.6,
		color:Lerp(FIRE_HOT, 0.3),
		{ seconds = 1.2, from = 0.4, grow = 0.15, spin = 2, alpha = 0.15 }
	)
	light(ctx, g + Vector3.new(0, 5, 0), color, 18, 4, 0.9)
end

-- ICE ----------------------------------------------------------------------------------------------------------------

-- Ice Shard: frost mist and little shards drawn between the hands, a frosty shard flying, a small shard burst.
pieces.sgmIceShardCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	SgKit.gather(k.follow, "smoke", MIST:Lerp(color, 0.3), 2, 18, k.seconds, {
		simple = s,
		emission = 0.3,
		sizeSeq = ns({ 0, 1, 1, 0.3 }),
		alpha = { 0.7, 0.4 },
	})
	SgKit.gather(k.follow, "iceShard", color, 1.5, 25, k.seconds, {
		simple = s,
		colorSeq = iceSeq(color),
		size = { 0.4, 0.2 },
		rot = { 0, 360 },
		rotSpeed = { -200, 200 },
		emission = 0.7,
	})
	SgKit.stream(k.follow, "star", ICE_WHITE, 6, k.seconds, {
		speed = { 0, 0.3 },
		life = { 0.15, 0.25 },
		sizeSeq = ns({ 0, 0, 0.5, 0.8, 1, 0 }),
		rot = { 0, 360 },
		simple = s,
	})
end

pieces.sgmIceShardShot = function(ctx: Ctx)
	local shot = shotOf(ctx)
	if not shot then
		return
	end
	local s, color = ctx.simple, ctx.color
	local dir = unitOr(shot.goal() - shot.from, UP)
	mist(shot.from, color, 4, 1.2, s, { dir = dir, spread = 40, speed = { 2, 4 }, life = { 0.4, 0.7 } })
	shards(shot.from, color, 8, 10, 0.5, s, { dir = dir, spread = 25, life = { 0.2, 0.35 }, accel = Vector3.zero })
	SgKit.ribbon(homing(shot), shot.seconds, MIST:Lerp(color, 0.4), {
		width = 0.45,
		life = 0.22,
		key = "trailStreak",
		emit = "iceShard",
		rate = 30,
		emitOpts = {
			colorSeq = iceSeq(color),
			speed = { 1, 3 },
			life = { 0.3, 0.5 },
			size = { 0.45, 0.15 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			accel = Vector3.new(0, -10, 0),
			emission = 0.7,
			simple = s,
		},
		simple = s,
	})
end

pieces.sgmIceShardBurst = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	shards(at, color, 18, 18, 0.7, s)
	mist(at, color, 5, 1.6, s, { speed = { 1, 3 }, life = { 0.6, 1 } })
	stars(at, ICE_WHITE, 6, 6, 0.5, s, { life = { 0.4, 0.8 } })
end

-- Glacial Spike: a crystal swelling in the cocked hands under falling snow, a heavy trail of shards, a big shard burst
-- with crystals jutting out of the ground.
pieces.sgmGlacialSpikeCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	growing(k, k.follow, "iceShard", color, 12, { 0.7, 1.2, 1.8 }, {
		colorSeq = iceSeq(color),
		emission = 0.7,
		rotSpeed = { -30, 30 },
		simple = s,
	})
	SgKit.gather(k.follow, "iceShard", color, 3.5, 35, k.seconds, {
		simple = s,
		colorSeq = iceSeq(color),
		size = { 0.5, 0.25 },
		life = { 0.4, 0.55 },
		rot = { 0, 360 },
		emission = 0.7,
	})
	SgKit.stream(k.follow, "smoke", MIST:Lerp(color, 0.3), 8, k.seconds, {
		speed = { 0.5, 1.5 },
		life = { 0.5, 0.8 },
		sizeSeq = ns({ 0, 0.8, 1, 2 }),
		alphaSeq = ns({ 0, 0.6, 1, 1 }),
		rot = { 0, 360 },
		emission = 0.25,
		simple = s,
	})
	local head = k.at("head")
	SgKit.stream(
		function(): CFrame?
			local cf = head()
			return if cf then cf + Vector3.new(0, 3, 0) else nil
		end,
		"spark",
		ICE_WHITE,
		20,
		k.seconds,
		{
			area = Vector3.new(8, 0.5, 8),
			speed = { 0.2, 0.6 },
			accel = Vector3.new(0, -4, 0),
			life = { 0.9, 1.3 },
			size = { 0.2, 0.08 },
			simple = s,
		}
	)
	feetRune(ctx, k, "magicCircle", 3, MIST:Lerp(color, 0.2), k.seconds + 0.25, -1)
end

pieces.sgmGlacialSpikeShot = function(ctx: Ctx)
	local shot = shotOf(ctx)
	if not shot then
		return
	end
	local s, color = ctx.simple, ctx.color
	local dir = unitOr(shot.goal() - shot.from, UP)
	shards(shot.from, color, 16, 22, 0.9, s, { dir = dir, spread = 25, life = { 0.2, 0.35 }, accel = Vector3.zero })
	mist(shot.from, color, 6, 2, s, { dir = dir, spread = 60, speed = { 3, 6 } })
	local path = homing(shot)
	SgKit.ribbon(path, shot.seconds, MIST:Lerp(color, 0.3), {
		width = 1,
		life = 0.3,
		emit = "iceShard",
		rate = 45,
		emitOpts = {
			colorSeq = iceSeq(color),
			speed = { 1, 4 },
			life = { 0.35, 0.6 },
			size = { 0.9, 0.3 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			accel = Vector3.new(0, -14, 0),
			emission = 0.7,
			simple = s,
		},
		simple = s,
	})
	SgKit.ribbon(path, shot.seconds, MIST, {
		width = 0.2,
		life = 0.1,
		emit = "smoke",
		rate = 16,
		emitOpts = {
			speed = { 0.2, 0.8 },
			life = { 0.5, 0.8 },
			sizeSeq = ns({ 0, 1, 1, 2.4 }),
			alphaSeq = ns({ 0, 0.6, 1, 1 }),
			rot = { 0, 360 },
			emission = 0.25,
			simple = s,
		},
		simple = true,
	})
end

-- Crystals jutting out of an area for `life` s (big still shards that grow in a blink and melt away).
local function crystals(at: SgKit.Point, color: Color3, n: number, size: number, life: number, s: boolean, extra: Opts?)
	SgKit.spray(
		at,
		"iceShard",
		color,
		n,
		with({
			colorSeq = iceSeq(color),
			speed = { 0, 0.3 },
			life = { life * 0.85, life },
			sizeSeq = ns({ 0, 0, 0.08, size, 0.85, size * 0.9, 1, 0 }),
			alphaSeq = ns({ 0, 0.1, 0.85, 0.25, 1, 1 }),
			rot = { -35, 35 },
			emission = 0.55,
			zOffset = 0.5,
			simple = s,
		}, extra)
	)
end

pieces.sgmGlacialBurst = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local g = ground(at)
	shards(at, color, 30, 26, 1.2, s, { life = { 0.5, 0.9 }, accel = Vector3.new(0, -35, 0) })
	crystals(g + Vector3.new(0, 1.2, 0), color, 10, 2.6, 1.5, s, { area = Vector3.new(3.5, 1.5, 3.5) })
	SgKit.ring(g + Vector3.new(0, 0.4, 0), "iceShard", color, 18, 16, {
		colorSeq = iceSeq(color),
		life = { 0.4, 0.6 },
		size = { 0.8, 0.2 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0.7,
		simple = s,
	})
	SgKit.ring(g + Vector3.new(0, 0.6, 0), "smoke", MIST:Lerp(color, 0.3), 10, 9, {
		sizeSeq = ns({ 0, 2, 1, 4 }),
		alphaSeq = ns({ 0, 0.5, 1, 1 }),
		life = { 0.8, 1.2 },
		rot = { 0, 360 },
		emission = 0.25,
		simple = s,
	})
	stars(at, ICE_WHITE, 12, 8, 0.6, s, { life = { 0.6, 1.2 }, accel = Vector3.new(0, -2, 0) })
	SgKit.disc(g, "hitStar", 3.5, MIST:Lerp(color, 0.2), { seconds = 1.6, from = 0.2, grow = 0.1, alpha = 0.2 })
end

-- Frost Nova: the hands raised drawing frost, cold mist sucked to the feet, then a frost bloom bursting over the ground
-- with crystals standing on its rim.
pieces.sgmFrostNovaCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	SgKit.gather(k.at("both"), "iceShard", color, 2, 30, k.seconds, {
		simple = s,
		colorSeq = iceSeq(color),
		size = { 0.4, 0.2 },
		rot = { 0, 360 },
		emission = 0.7,
	})
	SgKit.gather(k.at("feet"), "smoke", MIST:Lerp(color, 0.3), 4, 16, k.seconds, {
		simple = s,
		emission = 0.25,
		sizeSeq = ns({ 0, 2, 1, 0.6 }),
		alpha = { 0.75, 0.5 },
		locked = false,
	})
	feetRune(ctx, k, "hitStar", 2.5, MIST:Lerp(color, 0.2), k.seconds + 0.15, 0)
end

pieces.sgmFrostNova = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local r = math.clamp(ctx.radius, 4, 16)
	local g = ground(at)
	-- (Studio sweep 2026-12-09: the frost star and the running ring were nearly white; now they are ice)
	SgKit.disc(
		g,
		"hitStar",
		r * 0.95,
		color:Lerp(ICE_DEEP, 0.3),
		{ seconds = 1.8, from = 0.05, grow = 0.18, alpha = 0.12 }
	)
	SgKit.disc(g, "ring", r, color:Lerp(ICE_WHITE, 0.25), { seconds = 0.55, from = 0.1, grow = 0.6, alpha = 0.1 })
	SgKit.ring(g + Vector3.new(0, 0.4, 0), "iceShard", color, 36, r * 2.4, {
		colorSeq = iceSeq(color),
		life = { 0.35, 0.5 },
		size = { 0.9, 0.3 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0.7,
		simple = s,
	})
	SgKit.ring(g + Vector3.new(0, 0.5, 0), "smoke", MIST:Lerp(color, 0.3), 18, r * 1.8, {
		sizeSeq = ns({ 0, 2, 1, 5 }),
		alphaSeq = ns({ 0, 0.5, 1, 1 }),
		life = { 0.8, 1.3 },
		rot = { 0, 360 },
		emission = 0.25,
		simple = s,
	})
	-- the bloom's rim grows crystals
	SgKit.after(0.3, function()
		crystals(CFrame.new(g + Vector3.new(0, 1, 0)), color, 22, 2.2, 1.3, s, {
			area = Vector3.new(r * 1.7, 0.4, r * 1.7),
			shape = "disc",
			surface = true,
		})
	end)
end

-- Hailstorm: cold mist rising from the raised hands into a grey cloud over the circle, then hail falling in waves and
-- splintering on the ground.
pieces.sgmHailCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	for _, hand in { "l", "r" } do
		SgKit.stream(k.at(hand), "smoke", MIST:Lerp(color, 0.3), 10, k.seconds, {
			dir = UP,
			spread = 15,
			speed = { 6, 10 },
			life = { 0.5, 0.8 },
			sizeSeq = ns({ 0, 0.5, 1, 1.6 }),
			alphaSeq = ns({ 0, 0.5, 1, 1 }),
			rot = { 0, 360 },
			emission = 0.25,
			simple = s,
		})
	end
	local aim = ctx.aim
	if aim then
		local r = math.clamp(ctx.radius, 4, 12)
		SgKit.stream(
			SgKit.fixedFrame(ground(aim) + Vector3.new(0, 15, 0)),
			"smoke",
			CLOUD:Lerp(color, 0.25),
			8,
			k.seconds,
			{
				area = Vector3.new(r * 1.4, 1, r * 1.4),
				speed = { 0.2, 0.6 },
				life = { 1.2, 1.6 },
				sizeSeq = ns({ 0, r * 0.4, 1, r * 0.6 }),
				alphaSeq = ns({ 0, 1, 0.3, 0.35, 1, 1 }),
				rot = { 0, 360 },
				emission = 0,
				simple = s,
			}
		)
	end
end

pieces.sgmHail = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local r = math.clamp(ctx.radius, 3, 14)
	local g = ground(at)
	if ctx.wave == 1 then
		local hits = tonumber(ctx.skill.hits) or 3
		local interval = tonumber(ctx.skill.interval) or 0.5
		SgKit.stream(
			SgKit.fixedFrame(g + Vector3.new(0, 15, 0)),
			"smoke",
			CLOUD:Lerp(color, 0.25),
			6,
			hits * interval + 0.3,
			{
				area = Vector3.new(r * 1.5, 1, r * 1.5),
				speed = { 0.2, 0.6 },
				life = { 1.2, 1.6 },
				sizeSeq = ns({ 0, r * 0.45, 1, r * 0.65 }),
				alphaSeq = ns({ 0, 1, 0.3, 0.3, 1, 1 }),
				rot = { 0, 360 },
				emission = 0,
				simple = s,
			}
		)
	end
	local sky = g + Vector3.new(0, 15, 0)
	local area = Vector3.new(r * 1.6, 1, r * 1.6)
	shards(sky, color, 30, 58, 0.6, s, {
		area = area,
		dir = DOWN,
		spread = 4,
		speed = { 48, 58 },
		life = { 0.27, 0.3 },
		accel = Vector3.zero,
		drag = 0,
		rotSpeed = { -500, 500 },
	})
	SgKit.spray(sky, "spark", ICE_WHITE, 20, {
		area = area,
		dir = DOWN,
		spread = 4,
		speed = { 50, 60 },
		life = { 0.25, 0.3 },
		size = { 0.25, 0.2 },
		parallel = true,
		squash = -1,
		simple = s,
	})
	SgKit.after(0.28, function()
		shards(g + Vector3.new(0, 0.3, 0), color, 24, 8, 0.35, s, {
			area = area,
			dir = UP,
			spread = 70,
			life = { 0.3, 0.5 },
		})
		mist(g + Vector3.new(0, 0.5, 0), color, 8, 1.4, s, { area = area, speed = { 0.5, 1.5 }, life = { 0.6, 0.9 } })
	end)
end

-- Blizzard: snow whirling round the sweeping arms while a frost circle forms on the target, then a swirling snow storm
-- over a turning ice spiral, a new gust every wave.
pieces.sgmBlizzardCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local body = centreFn(ctx.caster, nil)
	for i = 0, 1 do
		SgKit.ribbon(SgKit.helix(body, 2.6, 1.8, -2, 3, 1.5, i * math.pi), k.seconds, MIST, {
			width = 0.35,
			life = 0.35,
			emit = "spark",
			rate = 30,
			emitOpts = { speed = { 0.3, 1 }, life = { 0.5, 0.8 }, size = { 0.2, 0.05 }, accel = Vector3.new(0, -2, 0) },
			simple = s,
		})
	end
	local aim = ctx.aim
	if aim then
		k.watch(SgKit.disc(aim, "magicCircle", math.clamp(ctx.radius, 4, 16) * 0.8, MIST:Lerp(color, 0.3), {
			seconds = k.seconds + 0.4,
			from = 0.1,
			grow = 0.8,
			spin = 1.2,
			alpha = 0.3,
		}))
	end
end

pieces.sgmBlizzard = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local r = math.clamp(ctx.radius, 5, 18)
	local g = ground(at)
	local interval = tonumber(ctx.skill.interval) or 0.75
	if ctx.wave == 1 then
		local hits = tonumber(ctx.skill.hits) or 8
		SgKit.disc(g, "swirl", r, MIST:Lerp(color, 0.3), {
			seconds = hits * interval + 0.4,
			from = 0.3,
			grow = 0.1,
			spin = 1.4,
			alpha = 0.45,
		})
	end
	local seconds = interval + 0.1
	local turn = ctx.wave * 1.3
	for i = 0, 2 do
		SgKit.ribbon(
			SgKit.helix(SgKit.fixed(g), r * 0.3, r * 0.9, 0.8 + i, 2.5 + i, 0.55, turn + i * math.pi * 2 / 3),
			seconds,
			MIST,
			{
				width = 0.4,
				life = 0.4,
				emit = "spark",
				rate = 40,
				emitOpts = {
					speed = { 0.5, 2 },
					life = { 0.5, 0.9 },
					size = { 0.25, 0.1 },
					accel = Vector3.new(0, -3, 0),
					drag = 1,
				},
				simple = s,
			}
		)
	end
	local wind = Vector3.new(math.cos(turn), 0, math.sin(turn)) * 8
	SgKit.spray(g + Vector3.new(0, 3, 0), "glow", ICE_WHITE, 40, {
		area = Vector3.new(r * 1.8, 5, r * 1.8),
		speed = { 2, 5 },
		accel = wind + Vector3.new(0, -3, 0),
		life = { 0.8, 1.2 },
		size = { 0.3, 0.15 },
		simple = s,
	})
	mist(g + Vector3.new(0, 0.8, 0), color, 6, r * 0.35, s, {
		area = Vector3.new(r * 1.6, 1, r * 1.6),
		accel = wind * 0.3,
		speed = { 0.5, 1.5 },
		life = { 1.1, 1.5 },
	})
end

-- Ice Barrier: frost drawn up from the ground into the kneeling hands, then ice crystals orbiting the body as the shell
-- closes.
pieces.sgmIceBarrierCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	SgKit.stream(k.at("feet"), "smoke", MIST:Lerp(color, 0.3), 14, k.seconds, {
		area = Vector3.new(4, 0.3, 4),
		dir = UP,
		spread = 20,
		speed = { 3, 5 },
		life = { 0.5, 0.8 },
		sizeSeq = ns({ 0, 0.6, 1, 1.6 }),
		alphaSeq = ns({ 0, 0.5, 1, 1 }),
		rot = { 0, 360 },
		emission = 0.25,
		simple = s,
	})
	SgKit.gather(k.at("both"), "iceShard", color, 2, 25, k.seconds, {
		simple = s,
		colorSeq = iceSeq(color),
		size = { 0.35, 0.2 },
		rot = { 0, 360 },
		emission = 0.7,
	})
	feetRune(ctx, k, "hitStar", 2.6, MIST:Lerp(color, 0.2), k.seconds + 0.2, 0.5)
end

pieces.sgmIceBarrier = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local centre = centreFn(bodyOf(ctx), at)
	for i = 0, 2 do
		SgKit.ribbon(SgKit.helix(centre, 2.5, 2.2, -1.5 + i * 1.2, -1 + i * 1.2, 2, i * math.pi * 2 / 3), 1.8, MIST, {
			width = 0.3,
			life = 0.25,
			emit = "iceShard",
			rate = 22,
			emitOpts = {
				colorSeq = iceSeq(color),
				speed = { 0, 0.2 },
				life = { 0.25, 0.4 },
				size = { 0.8, 0.5 },
				rot = { 0, 360 },
				emission = 0.7,
			},
			simple = s,
		})
	end
	SgKit.spray(at, "iceShard", color, 24, {
		colorSeq = iceSeq(color),
		area = Vector3.one * 7,
		shape = "sphere",
		surface = true,
		inward = true,
		speed = { 8, 10 },
		life = { 0.3, 0.38 },
		size = { 0.6, 0.3 },
		rot = { 0, 360 },
		emission = 0.7,
		simple = s,
	})
	stars(at, ICE_WHITE, 10, 1, 0.6, s, { area = Vector3.new(3, 4, 3), life = { 0.5, 1 } })
	SgKit.disc(ground(at), "ring", 3.2, MIST:Lerp(color, 0.2), { seconds = 1.2, from = 0.5, grow = 0.2, spin = -1.5 })
end

-- Frozen Orb: an icy orb forming in the swung hand, then a slowly spinning orb rolling away and shedding shards.
pieces.sgmFrozenOrbCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local hand = k.at("l")
	SgKit.stream(hand, "glow", MIST:Lerp(color, 0.3), 14, k.seconds, {
		speed = { 0, 0 },
		life = { 0.12, 0.18 },
		size = { 1.2, 1.4 },
		locked = true,
		simple = s,
	})
	SgKit.gather(hand, "iceShard", color, 2, 30, k.seconds, {
		simple = s,
		colorSeq = iceSeq(color),
		size = { 0.35, 0.2 },
		rot = { 0, 360 },
		emission = 0.7,
	})
	SgKit.stream(hand, "smoke", MIST, 10, k.seconds, {
		speed = { 0.2, 1 },
		life = { 0.4, 0.6 },
		sizeSeq = ns({ 0, 0.5, 1, 1.4 }),
		alphaSeq = ns({ 0, 0.6, 1, 1 }),
		emission = 0.25,
		simple = s,
	})
end

pieces.sgmFrozenOrb = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local p = ground(at) + Vector3.new(0, 2.2, 0)
	local interval = tonumber(ctx.skill.interval) or 0.4
	local life = interval + 0.1
	glowAt(p, MIST:Lerp(color, 0.3), 3, life, s)
	glowAt(p, ICE_WHITE, 1.5, life, s)
	local phase = ctx.wave * 0.8 * math.pi
	for i = 0, 1 do
		SgKit.ribbon(SgKit.helix(SgKit.fixed(p), 1.4, 1.4, -0.3, 0.3, 0.4, phase + i * math.pi), interval, MIST, {
			width = 0.3,
			life = 0.25,
			emit = "iceShard",
			rate = 30,
			emitOpts = {
				colorSeq = iceSeq(color),
				speed = { 0, 0.5 },
				life = { 0.2, 0.3 },
				size = { 0.6, 0.3 },
				rot = { 0, 360 },
				emission = 0.7,
			},
			simple = s,
		})
	end
	shards(
		p,
		color,
		10,
		14,
		0.6,
		s,
		{ spreadXY = Vector2.new(180, 25), life = { 0.4, 0.7 }, accel = Vector3.new(0, -12, 0) }
	)
	mist(p - Vector3.new(0, 1.5, 0), color, 3, 2, s, { speed = { 0.3, 1 }, life = { 0.7, 1 } })
end

-- Deep Freeze: frost threads drawn from both hands to the target while mist closes round it, then the target encased in
-- big crystals that hold and melt away.
pieces.sgmDeepFreezeCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local target = ctx.target
	local caster = ctx.caster
	every(k.seconds, 0.09, function(i: number)
		local hand = SgKit.point(caster, if i % 2 == 0 then "l" else "r")
		local to = if target and target.Parent then SgKit.centre(target) else ctx.aim
		if hand and to then
			SgKit.ribbon(
				SgKit.line(hand, to),
				0.16,
				MIST:Lerp(color, 0.3),
				{ width = 0.25, life = 0.22, key = "trailStreak" }
			)
		end
	end, k.live)
	if target then
		local on: Follow = function(): CFrame?
			local root = SgKit.root(target)
			return if root and k.live() then root.CFrame else nil
		end
		SgKit.gather(on, "smoke", MIST:Lerp(color, 0.3), 3.5, 16, k.seconds + 0.05, {
			simple = s,
			emission = 0.25,
			sizeSeq = ns({ 0, 2, 1, 0.8 }),
			alpha = { 0.75, 0.45 },
			locked = false,
		})
		SgKit.gather(on, "iceShard", color, 3, 24, k.seconds + 0.05, {
			simple = s,
			colorSeq = iceSeq(color),
			size = { 0.4, 0.2 },
			rot = { 0, 360 },
			emission = 0.7,
			locked = false,
		})
	end
end

pieces.sgmDeepFreeze = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local hold = 2.8
	crystals(at, color, 16, 2.6, hold, s, { area = Vector3.new(2.4, 4.5, 2.4) })
	crystals(at, color, 22, 1.4, hold * 0.95, s, { area = Vector3.new(2, 4.5, 2) })
	glowAt(at, MIST:Lerp(color, 0.4), 5, hold, s, { alphaSeq = ns({ 0, 0.5, 0.8, 0.6, 1, 1 }) })
	SgKit.spray(at, "smoke", MIST:Lerp(color, 0.3), 12, {
		area = Vector3.one * 7,
		shape = "sphere",
		surface = true,
		inward = true,
		speed = { 9, 11 },
		life = { 0.28, 0.34 },
		sizeSeq = ns({ 0, 2.5, 1, 1 }),
		alphaSeq = ns({ 0, 0.6, 1, 1 }),
		emission = 0.25,
		simple = s,
	})
	shards(at, color, 14, 16, 0.6, s, { life = { 0.35, 0.6 } })
	SgKit.disc(
		ground(at),
		"hitStar",
		3,
		MIST:Lerp(color, 0.2),
		{ seconds = hold, from = 0.4, grow = 0.05, alpha = 0.25 }
	)
end

-- Shatter: frost gathering on the drawn-back fist while the frozen target glints, then it explodes into glittering
-- shards.
pieces.sgmShatterCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local fist = k.at("r")
	SgKit.gather(fist, "iceShard", color, 1.6, 30, k.seconds, {
		simple = s,
		colorSeq = iceSeq(color),
		size = { 0.3, 0.15 },
		rot = { 0, 360 },
		emission = 0.7,
	})
	SgKit.stream(fist, "star", ICE_WHITE, 10, k.seconds, {
		speed = { 0, 0.5 },
		life = { 0.15, 0.3 },
		sizeSeq = ns({ 0, 0, 0.5, 0.6, 1, 0 }),
		rot = { 0, 360 },
		simple = s,
	})
	local target = ctx.target
	if target then
		SgKit.stream(
			function(): CFrame?
				local root = SgKit.root(target)
				return if root and k.live() then root.CFrame else nil
			end,
			"star",
			ICE_WHITE,
			10,
			k.seconds + 0.05,
			{
				area = Vector3.new(2.5, 4, 2.5),
				speed = { 0, 0.2 },
				life = { 0.2, 0.4 },
				sizeSeq = ns({ 0, 0, 0.5, 0.9, 1, 0 }),
				rot = { 0, 360 },
				simple = s,
			}
		)
	end
end

pieces.sgmShatter = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	shards(at, color, 40, 32, 1, s, { life = { 0.5, 0.9 }, accel = Vector3.new(0, -45, 0), drag = 1.5 })
	stars(at, ICE_WHITE, 30, 12, 0.6, s, { life = { 0.6, 1.4 }, accel = Vector3.new(0, -3, 0) })
	SgKit.sparks(at, MIST, 24, 30, { simple = s })
	mist(at, color, 8, 2, s, { speed = { 3, 6 }, life = { 0.6, 0.9 } })
	local g = ground(at)
	SgKit.ring(g + Vector3.new(0, 0.4, 0), "iceShard", color, 16, 14, {
		colorSeq = iceSeq(color),
		life = { 0.3, 0.5 },
		size = { 0.6, 0.2 },
		rot = { 0, 360 },
		emission = 0.7,
		simple = s,
	})
	SgKit.disc(g, "ring", 5, ICE_WHITE, { seconds = 0.45, from = 0.1, grow = 0.6, alpha = 0.1 })
end

-- LIGHTNING ----------------------------------------------------------------------------------------------------------

-- Crackling arcs flicking off a moving point every `step` s for the cast (a charged hand or tip).
-- (Studio round 14: "slivers remain beside the head" after the release: an arc stays where it was drawn while the hand
-- swings on, so an arm thrown from the sky to the target left them hanging) the hand's arcs live as long as the step
-- between them and a little more; (rounds 15-16: an arc drawn 0.10 s into a 0.16 s cast still hung 3-4 studs off the
-- hand at the release, the arm whipping forward in its last few hundredths) every arc ends HAND_ARC_CLEAR before the
-- release, and one that would live less than HAND_ARC_SHORT is not drawn; the hand's glow and sparks follow it on.
local HAND_ARC_CLEAR = 0.04
local HAND_ARC_SHORT = 0.03
local function handArcs(k: Cast, f: Follow, color: Color3, reach: number, step: number, s: boolean, look: ArcLook?)
	every(k.seconds, step, function(i: number)
		local life = math.min(step + 0.03, k.seconds - HAND_ARC_CLEAR - (i - 1) * step)
		local cf = f()
		if cf and life >= HAND_ARC_SHORT then
			local o: ArcLook = {
				white = look and look.white,
				brightness = look and look.brightness,
				life = life,
			}
			local p = cf.Position
			arc(p, p + rng:NextUnitVector() * reach * rng:NextNumber(0.6, 1), color, 0.3, s, nil, o)
		end
	end, k.live)
end

-- (Studio round 12: Lightning Bolt's charge arcs "float 1-2 studs behind the caster's back, detached from the hand":
-- with the arm thrust up to the sky a held weapon points back over the shoulder) the weapon's tip while it is not
-- behind the body, else the right hand.
local function chargePoint(ctx: Ctx, k: Cast): Follow
	local caster = ctx.caster
	local hand = k.at("r")
	return function(): CFrame?
		local tip = k.follow()
		local root = SgKit.root(caster)
		if tip and root then
			local look = SgKit.facing(caster)
			local off = tip.Position - root.Position
			if Vector3.new(off.X, 0, off.Z):Dot(look) > -0.3 then
				return tip
			end
		end
		return hand() or tip
	end
end

-- Lightning Bolt: two fingers pointed crackling at the tip, a bolt chased by lightning along its flight, forks into the
-- ground where it lands.
pieces.sgmLightningBoltCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s = ctx.simple
	-- (Studio round 12: "thin cream arcs") violet like the bolt it lets go (the element's yellow made them cream)
	local charge = chargePoint(ctx, k)
	SgKit.stream(charge, "spark", STORM_VIOLET, 40, k.seconds + 0.05, {
		speed = { 4, 9 },
		life = { 0.06, 0.14 },
		size = { 0.25, 0 },
		parallel = true,
		simple = s,
	})
	SgKit.stream(charge, "glow", STORM_DEEP, 18, k.seconds + 0.05, {
		speed = { 0, 0 },
		life = { 0.08, 0.12 },
		size = { 0.8, 1.1 },
		alpha = { 0.35, 0.8 },
		emission = 0.8,
		locked = true,
		simple = s,
	})
	handArcs(k, charge, STORM_DEEP:Lerp(STORM_VIOLET, 0.35), 1.2, 0.05, s)
end

pieces.sgmLightningBoltShot = function(ctx: Ctx)
	local shot = shotOf(ctx)
	if not shot then
		return
	end
	local s = ctx.simple
	-- (Studio round 13: "two segments (223,212,255) make a white streak") violet lightning chasing the bolt, a violet
	-- glow where it leaves
	glowAt(shot.from, STORM_VIOLET, 2, 0.12, s, { emission = 0.7 })
	light(ctx, shot.from, STORM_VIOLET, 12, 4, 0.12)
	local last = shot.from
	local path = homing(shot)
	every(shot.seconds, 0.05, function(i: number)
		local u = math.min(1, (i * 0.05) / shot.seconds)
		local p = path(u)
		if p then
			arc(last, p, STORM_DEEP:Lerp(STORM_VIOLET, 0.3), 0.75, s, 2, { white = 0.2, brightness = 1.5 })
			last = p
		end
	end)
	-- (Studio round 10: "the bolt small in flight") a wider crackling streak and a violet glow riding its head
	SgKit.ribbon(path, shot.seconds, STORM_VIOLET, {
		width = 0.65,
		life = 0.14,
		key = "trailStreak",
		to = STORM_DEEP,
		emission = 0.9,
		white = 0.15,
		emit = "spark",
		rate = 60,
		emitOpts = { speed = { 3, 9 }, life = { 0.06, 0.16 }, size = { 0.3, 0 }, parallel = true },
		simple = s,
	})
	local head: Vector3? = shot.from
	local headU = 0
	SgKit.over(shot.seconds, function(u: number): boolean?
		headU = u
		head = path(u)
		return true
	end)
	-- (Studio round 11: "in flight a bright white-lilac glow ball, no streak readable from the side; the head glow reads
	-- white, not violet") a violet bolt stretched behind the head (a beam: a whole line at any frame rate, where a 0.2 s
	-- trail was two or three points) in a violet glow, and a deeper, dimmer glow on the head
	local function streak(): (Vector3?, Vector3?)
		return path(math.max(0, headU - 0.35)), path(math.max(headU, 0.12))
	end
	SgKit.beam(shot.from, shot.from, "trailSoft", STORM_DEEP:Lerp(STORM_VIOLET, 0.3), {
		width = 0.42,
		seconds = shot.seconds + 0.08,
		hold = 0.75,
		brightness = 1.6,
		core = true,
		follow = streak,
	})
	if not s then
		SgKit.beam(shot.from, shot.from, "glow", STORM_DEEP, {
			width = 1.8,
			seconds = shot.seconds + 0.08,
			hold = 0.75,
			alpha = 0.3,
			follow = streak,
		})
	end
	SgKit.stream(
		function(): CFrame?
			return if head then CFrame.new(head) else nil
		end,
		"glow",
		STORM_DEEP,
		30,
		shot.seconds,
		{
			speed = { 0, 0 },
			life = { 0.06, 0.1 },
			size = { 1.1, 1.6 },
			alpha = { 0.4, 0.8 },
			emission = 0.8,
			locked = true,
			simple = s,
		}
	)
end

pieces.sgmLightningBoltHit = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s = ctx.simple
	local g = ground(at)
	-- (round 6: "visible but small") a short crack of lightning down onto the struck and three wider forks running out
	-- over the ground; (round 10: "modest") a longer, wider crack and a scorch of glowing cracks left on the ground.
	-- (Studio round 13: "landed, all cream-white": the element's yellow lightened toward white at brightness 3) a violet
	-- crack in a violet halo like Chain Lightning's, violet forks and sparks
	SgKit.bolt(at + Vector3.new(rng:NextNumber(-1.5, 1.5), 8, rng:NextNumber(-1.5, 1.5)), at, STORM_DEEP, {
		width = 1.15,
		pieces = 2,
		flickers = 1,
		forks = 0,
		seconds = 0.18,
		halo = 2,
		haloAlpha = 0.15,
		haloEmission = 0.55,
		haloColor = STORM_DEEP:Lerp(ARC_DEEP, 0.3),
		white = 0.25,
		whiteEnd = 0.1,
		brightness = 1.5,
		glow = false,
		simple = s,
	})
	for _ = 1, 3 do
		arc(at, g + around(5.5), STORM_DEEP:Lerp(STORM_VIOLET, 0.35), 0.8, s, 2)
	end
	crackle(at, STORM_DEEP, 34, 36, s)
	glowAt(at, STORM_DEEP, 3.6, 0.22, s, { emission = 0.6 })
	SgKit.disc(g, "cracks", 2.6, STORM_DEEP, { seconds = 1.1, from = 0.5, grow = 0.12, alpha = 0.3 })
end

-- Chain Lightning: the arm thrown back with a crackling ball in the hand, thick violet-white bolts leaping from body to
-- body.
pieces.sgmChainLightningCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s = ctx.simple
	local hand = k.at("r")
	-- (Studio round 13: "core (217,204,235) at brightness 3" still lit at the hit: these arcs, lilac and yellow lightened
	-- toward white) a violet ball and violet arcs like Lightning Bolt's charge
	SgKit.stream(hand, "glow", STORM_DEEP, 16, k.seconds, {
		speed = { 0, 0 },
		life = { 0.08, 0.14 },
		size = { 0.9, 1.2 },
		alpha = { 0.3, 0.8 },
		emission = 0.8,
		locked = true,
		simple = s,
	})
	SgKit.stream(hand, "spark", STORM_VIOLET, 30, k.seconds, {
		speed = { 4, 8 },
		life = { 0.06, 0.12 },
		size = { 0.25, 0 },
		parallel = true,
		simple = s,
	})
	handArcs(k, hand, STORM_DEEP:Lerp(STORM_VIOLET, 0.35), 1.6, 0.07, s)
end

pieces.sgmChainLink = function(ctx: Ctx)
	local b = ctx.target
	if not b or not b.Parent then
		return
	end
	local s = ctx.simple
	local a = ctx.caster
	local to = SgKit.centre(b)
	local from = (a and (SgKit.point(a, "r") or (a.Parent and SgKit.centre(a)))) or ctx.at
	if not from then
		return
	end
	-- (Studio review 2026-12-09: "thin, pale, barely seen on a light floor": one thick bolt with a violet halo, a
	-- bigger glow and crackling sparks on the struck body; round 3: "no bolt at the hit": it strikes on the hit's frame
	-- and strikes again on a new path a moment later, under one halo that lasts both)
	-- (Studio round 11: "core white/cream, no violet tint at the end": the element's yellow halfway to lilac, lightened
	-- to white again for the core, read cream) a violet bolt, its core white only at the caster's end
	-- (Studio round 12: "violet only faint, on screen white with a slight lavender halo": the core at brightness 2.4
	-- clipped to white under bloom, the element's yellow greyed the violet, the halo was 75% clear) a pure violet core
	-- at a brightness that keeps its colour, a deeper, denser halo that shows its colour over light ground
	SgKit.bolt(from, to, STORM_DEEP, {
		width = 1.5,
		pieces = 3,
		flickers = 2,
		forks = 1,
		seconds = 0.3,
		halo = 2.4,
		haloAlpha = 0.1,
		haloEmission = 0.55,
		haloColor = STORM_DEEP:Lerp(ARC_DEEP, 0.3),
		white = 0.2,
		whiteEnd = 0,
		brightness = 1.4,
		jag = math.min(2.5, (to - from).Magnitude * 0.22), -- (round 6: "nearly straight")
		-- (Studio round 10: "a huge white bloom ball at the target swallows the bolt": the bolt's own end glow is
		-- 3-5x its width, 4.5-7.5 studs here) no end glow; a small violet glow and the crackle on the struck body
		glow = false,
		simple = s,
	})
	glowAt(to, STORM_DEEP, 2.2, 0.2, s, { emission = 0.6 })
	crackle(to, STORM_DEEP, 16, 18, s)
end

-- Static Shock: the charged right hand at the hip and arcs round the thrust palm, quick zaps palm to target and small
-- arcs crawling over the stunned body.
pieces.sgmStaticShockCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	SgKit.stream(k.at("r"), "spark", color, 30, k.seconds, {
		speed = { 3, 7 },
		life = { 0.06, 0.12 },
		size = { 0.25, 0 },
		parallel = true,
		simple = s,
	})
	SgKit.gather(k.at("l"), "spark", STORM_WHITE, 1.5, 35, k.seconds, { simple = s, size = { 0.15, 0.25 } })
	handArcs(k, k.at("l"), STORM_VIOLET:Lerp(color, 0.3), 1, 0.08, s)
end

pieces.sgmStaticShock = function(ctx: Ctx)
	local target = ctx.target
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local caster = ctx.caster
	for i = 0, 2 do
		SgKit.after(i * 0.08, function()
			local from = SgKit.point(caster, "l")
			local to = if target and target.Parent then SgKit.centre(target) else at
			if from then
				arc(from, to, STORM_WHITE:Lerp(STORM_VIOLET, 0.3), 0.7 - i * 0.15, s, 3)
			end
		end)
	end
	local stun = 0.8
	every(stun, 0.1, function()
		if target and target.Parent then
			local c = SgKit.centre(target)
			arc(
				c + rng:NextUnitVector() * 1.4,
				c + rng:NextUnitVector() * 1.4,
				STORM_WHITE:Lerp(color, 0.4),
				0.25,
				s,
				2
			)
		end
	end)
	crackle(at, color, 16, 18, s, { area = Vector3.new(2, 3, 2) })
	if not s then
		every(0.3, 0.1, function()
			light(ctx, at, STORM_VIOLET, 10, 3, 0.05)
		end)
	end
end

-- Storm Armor: static gathering on the chest with arcs from the ground to the fists, then bolts leaping up from the
-- ground into the body while electric ribbons wind up round it.
pieces.sgmStormArmorCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	SgKit.gather(k.at("chest"), "spark", STORM_WHITE:Lerp(color, 0.3), 3, 40, k.seconds, { simple = s })
	local caster = ctx.caster
	every(k.seconds, 0.09, function()
		local fist = SgKit.point(caster, "both")
		local feet = SgKit.point(caster, "feet")
		if fist and feet then
			arc(feet + around(2.5), fist, STORM_VIOLET:Lerp(color, 0.2), 0.3, s, 2)
		end
	end, k.live)
	feetRune(ctx, k, "ring", 2.2, STORM_VIOLET, k.seconds + 0.15, 3)
end

pieces.sgmStormArmor = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local model = bodyOf(ctx)
	local centre = centreFn(model, at)
	local g = ground(at)
	for i = 0, 3 do
		SgKit.after(i * 0.05, function()
			local c = centre() or at
			arc(
				g + onRing(4, i * math.pi / 2 + rng:NextNumber(-0.4, 0.4)),
				c,
				STORM_WHITE:Lerp(STORM_VIOLET, 0.3),
				0.6,
				s,
				2
			)
		end)
	end
	for i = 0, 1 do
		SgKit.ribbon(
			SgKit.helix(centre, 1.8, 1.4, -2.5, 2.5, 2, i * math.pi),
			0.6,
			STORM_WHITE:Lerp(STORM_VIOLET, 0.3),
			{
				width = 0.3,
				life = 0.2,
				key = "trailStreak",
				white = 0.2, -- (round 15: the head 0.45 toward white read white)
				emit = "spark",
				rate = 40,
				emitOpts = { speed = { 2, 5 }, life = { 0.06, 0.14 }, size = { 0.25, 0 }, parallel = true },
				simple = s,
			}
		)
	end
	crackle(at, color, 30, 26, s)
	glowAt(at, STORM_VIOLET, 5, 0.3, s, { alphaSeq = ns({ 0, 0.5, 1, 1 }) })
	SgKit.disc(g, "ring", 3.5, STORM_VIOLET, { seconds = 0.5, from = 0.2, grow = 0.5, alpha = 0.1 })
end

-- Thunder Strike: the weapon raised crackling to the sky while a dark cloud gathers over the target, a sigil crackling
-- under it, then a massive bolt from the sky with arcs running out over the ground.
pieces.sgmThunderStrikeCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	every(k.seconds, 0.11, function()
		local cf = k.follow()
		if cf then
			local p = cf.Position
			arc(
				p,
				p + Vector3.new(rng:NextNumber(-2, 2), rng:NextNumber(5, 8), rng:NextNumber(-2, 2)),
				STORM_WHITE:Lerp(STORM_VIOLET, 0.3),
				0.35,
				s,
				3
			)
		end
	end, k.live)
	SgKit.stream(k.follow, "spark", color, 30, k.seconds, {
		speed = { 3, 7 },
		life = { 0.06, 0.14 },
		size = { 0.3, 0 },
		parallel = true,
		simple = s,
	})
	local aim = ctx.aim
	if aim then
		SgKit.stream(SgKit.fixedFrame(ground(aim) + Vector3.new(0, 14, 0)), "smoke", CLOUD, 7, k.seconds + 0.5, {
			area = Vector3.new(6, 1, 6),
			speed = { 0.2, 0.6 },
			life = { 1, 1.4 },
			sizeSeq = ns({ 0, 4, 1, 6 }),
			alphaSeq = ns({ 0, 1, 0.3, 0.3, 1, 1 }),
			rot = { 0, 360 },
			emission = 0,
			simple = s,
		})
	end
end

pieces.sgmThunderMark = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local g = ground(at)
	local seconds = math.clamp(ctx.seconds, 0.2, 2) + 0.15
	SgKit.disc(
		g,
		"runeMage",
		2.6,
		STORM_VIOLET:Lerp(color, 0.2),
		{ seconds = seconds, from = 0.3, grow = 0.5, spin = 5 }
	)
	SgKit.stream(SgKit.fixedFrame(g + Vector3.new(0, 0.3, 0)), "spark", STORM_WHITE:Lerp(color, 0.3), 35, seconds, {
		area = Vector3.new(4, 0.2, 4),
		speed = { 3, 8 },
		dir = UP,
		spread = 30,
		life = { 0.08, 0.2 },
		size = { 0.3, 0 },
		parallel = true,
		simple = s,
	})
	every(seconds, 0.2, function()
		arc(
			g + around(2.5) + Vector3.new(0, 0.3, 0),
			g + around(2.5) + Vector3.new(0, 0.3, 0),
			STORM_VIOLET,
			0.25,
			s,
			2
		)
	end)
end

pieces.sgmThunderStrike = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local g = ground(at)
	local sky = g + Vector3.new(rng:NextNumber(-3, 3), 34, rng:NextNumber(-3, 3))
	-- (round 15: its core (239,233,255) at 3 read white) a fifth toward white at 2; (round 16: its end glow, 7 to 12
	-- studs, over the storm core and two lights whited out target, caster and floor) no glow at its end: the storm core
	-- (sgmStormCore) and the crackle mark the blow
	SgKit.bolt(sky, at, STORM_WHITE:Lerp(STORM_VIOLET, 0.25), {
		width = 2.4,
		pieces = 3,
		flickers = 2,
		forks = 0,
		seconds = 0.25,
		jag = 3,
		white = 0.2,
		brightness = 2,
		glow = false,
		simple = s,
	})
	SgKit.spray(g + Vector3.new(0, 15, 0), "glow", STORM_WHITE, 8, {
		area = Vector3.new(1, 30, 1),
		speed = { 0, 0 },
		life = { 0.15, 0.22 },
		size = { 3, 1 },
		simple = s,
	})
	SgKit.after(0.3, function()
		for i = 0, 2 do
			local a = i * math.pi * 2 / 3 + rng:NextNumber(-0.4, 0.4)
			arc(
				g + Vector3.new(0, 0.3, 0),
				g + onRing(6, a) + Vector3.new(0, 0.3, 0),
				STORM_VIOLET:Lerp(color, 0.3),
				0.5,
				s,
				2
			)
		end
	end)
	crackle(g + Vector3.new(0, 0.5, 0), color, 40, 40, s, { dir = UP, spread = 70 })
	SgKit.dustRing(g, 4, DUST, 14, s)
	SgKit.disc(
		g,
		"hitStar",
		3.5,
		STORM_WHITE:Lerp(STORM_VIOLET, 0.4),
		{ seconds = 1.1, from = 0.3, grow = 0.1, alpha = 0.15 }
	)
	-- (round 15: a white light at 8 over 40 studs) the strike lights the scene violet, softer; (round 16: walls turned
	-- lilac) nearer
	light(ctx, g + Vector3.new(0, 6, 0), STORM_WHITE:Lerp(STORM_VIOLET, 0.4), 24, 3.5, 0.2)
end

-- Thunderstorm (firewall): arcs climbing from the raised tip into the gathering cloud, then rain and a faint sigil under
-- the cloud, every bolt from the cloud thick, forked, splashing sparks.
pieces.sgmThunderstormCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	every(k.seconds, 0.1, function()
		local cf = k.follow()
		if cf then
			local p = cf.Position
			arc(
				p,
				p + Vector3.new(rng:NextNumber(-3, 3), rng:NextNumber(7, 10), rng:NextNumber(-3, 3)),
				STORM_VIOLET,
				0.3,
				s,
				3
			)
		end
	end, k.live)
	SgKit.stream(k.at("l"), "spark", color, 25, k.seconds, {
		speed = { 3, 6 },
		life = { 0.06, 0.12 },
		size = { 0.25, 0 },
		parallel = true,
		simple = s,
	})
	local aim = ctx.aim
	if aim then
		local r = math.clamp(ctx.radius, 5, 16)
		SgKit.stream(
			SgKit.fixedFrame(ground(aim) + Vector3.new(0, Config.Vfx.cloudHeight, 0)),
			"smoke",
			CLOUD,
			8,
			k.seconds + 0.3,
			{
				area = Vector3.new(r * 1.2, 1, r * 1.2),
				speed = { 0.2, 0.6 },
				life = { 1, 1.4 },
				sizeSeq = ns({ 0, r * 0.35, 1, r * 0.55 }),
				alphaSeq = ns({ 0, 1, 0.3, 0.35, 1, 1 }),
				rot = { 0, 360 },
				emission = 0,
				simple = s,
			}
		)
	end
end

pieces.sgmThunderstormField = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local r = math.clamp(ctx.radius, 5, 18)
	local g = ground(at)
	local seconds = math.clamp(ctx.seconds, 1, 10) + 0.5
	SgKit.disc(g, "magicCircle", r, STORM_VIOLET:Lerp(color, 0.2), {
		seconds = seconds,
		from = 0.5,
		grow = 0.08,
		spin = 0.4,
		alpha = 0.55,
	})
	-- the rain falling out of the cloud
	SgKit.stream(SgKit.fixedFrame(g + Vector3.new(0, Config.Vfx.cloudHeight - 1, 0)), "spark", MIST, 45, seconds, {
		area = Vector3.new(r * 1.6, 0.5, r * 1.6),
		dir = DOWN,
		spread = 3,
		speed = { 40, 48 },
		life = { 0.28, 0.32 },
		size = { 0.15, 0.12 },
		parallel = true,
		squash = -1.5,
		alpha = { 0.4, 0.6 },
		simple = s,
	})
end

pieces.sgmThunderstormBolt = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local g = ground(at)
	local sky = g + Vector3.new(rng:NextNumber(-2, 2), Config.Vfx.cloudHeight, rng:NextNumber(-2, 2))
	SgKit.bolt(sky, at, STORM_WHITE:Lerp(color, 0.2), {
		width = 1.4,
		pieces = 3,
		flickers = 2,
		forks = 1,
		seconds = 0.2,
		jag = 2,
		white = 0.25,
		brightness = 2,
		simple = s,
	})
	SgKit.ring(g + Vector3.new(0, 0.3, 0), "spark", STORM_WHITE:Lerp(color, 0.4), 18, 18, {
		life = { 0.15, 0.3 },
		size = { 0.35, 0 },
		parallel = true,
		simple = s,
	})
	SgKit.dustRing(g, 2.5, DUST, 8, s)
end

-- Ball Lightning: a crackling sphere spun between the hands, then a ball of light rolling away, zapping the ground
-- round it every wave.
pieces.sgmBallLightningCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local both = k.at("l")
	SgKit.stream(both, "glow", STORM_WHITE:Lerp(STORM_VIOLET, 0.3), 16, k.seconds, {
		speed = { 0, 0 },
		life = { 0.1, 0.16 },
		size = { 1.3, 1.5 },
		locked = true,
		simple = s,
	})
	SgKit.stream(both, "spark", color, 30, k.seconds, {
		shape = "sphere",
		surface = true,
		area = Vector3.one * 1.6,
		speed = { 1, 3 },
		life = { 0.08, 0.16 },
		size = { 0.25, 0 },
		parallel = true,
		simple = s,
	})
	local caster = ctx.caster
	every(k.seconds, 0.08, function()
		local l, r = SgKit.point(caster, "l"), SgKit.point(caster, "r")
		if l and r then
			arc(l, r, STORM_WHITE:Lerp(color, 0.3), 0.3, s, 2)
		end
	end, k.live)
end

pieces.sgmBallLightning = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local g = ground(at)
	local p = g + Vector3.new(0, 1.6, 0)
	local interval = tonumber(ctx.skill.interval) or 0.5
	glowAt(p, STORM_VIOLET:Lerp(color, 0.3), 2.8, interval + 0.05, s)
	glowAt(p, STORM_WHITE, 1.3, interval + 0.05, s)
	SgKit.spray(p, "spark", STORM_WHITE:Lerp(color, 0.3), 14, {
		shape = "sphere",
		surface = true,
		area = Vector3.one * 2,
		speed = { 2, 5 },
		life = { 0.08, 0.16 },
		size = { 0.3, 0 },
		parallel = true,
		simple = s,
	})
	local r = math.clamp(ctx.radius, 2, 8)
	for _ = 1, if s then 1 else 3 do
		arc(p, g + around(r) + Vector3.new(0, 0.2, 0), STORM_WHITE:Lerp(color, 0.2), 0.45, s, 2)
	end
	SgKit.ring(g + Vector3.new(0, 0.3, 0), "spark", color, 12, 8, {
		life = { 0.15, 0.3 },
		size = { 0.25, 0 },
		parallel = true,
		simple = s,
	})
	light(ctx, p, STORM_VIOLET, 12, 3, 0.2)
end

-- Lightning Lance: a lance of sparks forming between the hands along the aim, then a straight thick lance of lightning
-- down the line with sparks streaking along it.
pieces.sgmLightningLanceCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local caster = ctx.caster
	SgKit.gather(k.follow, "spark", STORM_WHITE, 2, 40, k.seconds, { simple = s })
	SgKit.stream(k.follow, "glow", STORM_WHITE:Lerp(STORM_VIOLET, 0.3), 14, k.seconds, {
		speed = { 0, 0 },
		life = { 0.1, 0.14 },
		size = { 0.9, 1.2 },
		locked = true,
		simple = s,
	})
	every(k.seconds, 0.08, function()
		local cf = k.follow()
		if cf then
			local ahead = SgKit.facing(caster)
			arc(cf.Position, cf.Position + ahead * 2.8, STORM_WHITE:Lerp(color, 0.3), 0.35, s, 2)
		end
	end, k.live)
end

pieces.sgmLightningLance = function(ctx: Ctx)
	local frame = ctx.frame
	if not frame then
		return
	end
	local s, color = ctx.simple, ctx.color
	local length = math.clamp(tonumber(ctx.data.l) or 26, 6, 60)
	local width = math.clamp(tonumber(ctx.data.w) or 3, 1, 10)
	local look = unitOr(frame.LookVector, Vector3.new(0, 0, -1))
	local a = frame.Position + look * 1 + Vector3.new(0, 0.6, 0)
	local b = a + look * length
	SgKit.beam(a, b, "beamLightning", STORM_WHITE:Lerp(STORM_VIOLET, 0.35), {
		width = width,
		width1 = width * 0.5,
		seconds = 0.38,
		hold = 0.35,
		speed = 14,
		length = width * 2,
	})
	SgKit.beam(
		a,
		b,
		"beamLightning",
		STORM_WHITE,
		{ width = width * 0.35, seconds = 0.26, hold = 0.4, speed = -18, length = width }
	)
	SgKit.bolt(a, b, color:Lerp(STORM_WHITE, 0.2), {
		width = 0.6,
		pieces = 3,
		flickers = 1,
		forks = 0,
		seconds = 0.22,
		jag = width * 0.6,
		glow = false,
		simple = s,
	})
	local mid = CFrame.lookAt((a + b) / 2, b)
	SgKit.spray(mid, "spark", STORM_WHITE:Lerp(color, 0.3), 40, {
		area = Vector3.new(width, 1, length),
		normal = Enum.NormalId.Front,
		spread = 8,
		speed = { 20, 40 },
		life = { 0.15, 0.3 },
		size = { 0.4, 0 },
		parallel = true,
		squash = -0.8,
		simple = s,
	})
	SgKit.spray(CFrame.lookAt(ground((a + b) / 2) + Vector3.new(0, 0.4, 0), ground(b)), "glow", STORM_VIOLET, 10, {
		area = Vector3.new(width, 0.3, length),
		speed = { 0, 0.5 },
		life = { 0.35, 0.5 },
		size = { 2.2, 1 },
		alpha = { 0.4, 1 },
		simple = s,
	})
	crackle(b, color, 20, 20, s)
	light(ctx, (a + b) / 2, STORM_WHITE:Lerp(STORM_VIOLET, 0.4), 26, 4, 0.25)
end

-- Tempest: wind and static whirling round the caster while the sky darkens, then the eye of the storm turning on the
-- ground with gusts round its edge, every bolt a violet double strike.
pieces.sgmTempestCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local body = centreFn(ctx.caster, nil)
	for i = 0, 1 do
		-- (2026-12-09, after Studio round 12: two turns in the 0.55 s cast, a polygon at 30 fps) a turn and a fifth
		SgKit.ribbon(
			SgKit.helix(body, 2.6, 2, -2, 3.5, 1.2, i * math.pi),
			k.seconds,
			-- (Studio round 14: "near-white lavender") the storm's violet, a fifth toward white
			STORM_VIOLET,
			{
				width = 0.35,
				life = 0.3,
				key = "trailStreak",
				white = 0.2,
				emit = "spark",
				rate = 30,
				emitOpts = { speed = { 2, 4 }, life = { 0.06, 0.14 }, size = { 0.2, 0 }, parallel = true },
				simple = s,
			}
		)
	end
	SgKit.stream(k.at("both"), "spark", color, 30, k.seconds, {
		speed = { 3, 7 },
		life = { 0.06, 0.12 },
		size = { 0.25, 0 },
		parallel = true,
		simple = s,
	})
	local aim = ctx.aim
	if aim then
		local r = math.clamp(ctx.radius, 5, 16)
		SgKit.stream(
			SgKit.fixedFrame(ground(aim) + Vector3.new(0, Config.Vfx.cloudHeight, 0)),
			"smoke",
			CLOUD,
			8,
			k.seconds + 0.3,
			{
				area = Vector3.new(r * 1.4, 1, r * 1.4),
				speed = { 0.2, 0.6 },
				life = { 1, 1.4 },
				sizeSeq = ns({ 0, r * 0.4, 1, r * 0.6 }),
				alphaSeq = ns({ 0, 1, 0.3, 0.35, 1, 1 }),
				rot = { 0, 360 },
				emission = 0,
				simple = s,
			}
		)
	end
end

pieces.sgmTempestEye = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local r = math.clamp(ctx.radius, 5, 18)
	local g = ground(at)
	local seconds = math.clamp(ctx.seconds, 1, 10) + 0.5
	SgKit.disc(
		g,
		"swirl",
		r,
		STORM_VIOLET:Lerp(color, 0.25),
		{ seconds = seconds, from = 0.4, grow = 0.1, spin = -1.6, alpha = 0.4 }
	)
	every(seconds - 0.4, 0.45, function(i: number)
		SgKit.ribbon(SgKit.helix(SgKit.fixed(g), r * 0.95, r * 0.8, 0.5, 3, -0.45, i * 1.9), 0.6, STORM_VIOLET, {
			width = 0.4,
			life = 0.35,
			key = "trailStreak",
			white = 0.25,
			simple = s,
		})
	end)
	-- sleet driven sideways through the storm
	SgKit.stream(SgKit.fixedFrame(g + Vector3.new(0, Config.Vfx.cloudHeight - 1, 0)), "spark", MIST, 35, seconds, {
		area = Vector3.new(r * 1.6, 0.5, r * 1.6),
		dir = Vector3.new(0.5, -1, 0.2),
		spread = 4,
		speed = { 36, 44 },
		life = { 0.3, 0.36 },
		size = { 0.15, 0.12 },
		parallel = true,
		squash = -1.5,
		alpha = { 0.4, 0.6 },
		simple = s,
	})
	SgKit.stream(SgKit.fixedFrame(g + Vector3.new(0, 0.5, 0)), "dust", DUST, 8, seconds, {
		area = Vector3.new(r * 1.6, 0.3, r * 1.6),
		speed = { 2, 4 },
		accel = Vector3.new(4, 1, 2),
		life = { 0.8, 1.2 },
		sizeSeq = ns({ 0, 1, 1, 2.5 }),
		alphaSeq = ns({ 0, 0.6, 1, 1 }),
		rot = { 0, 360 },
		rotSpeed = { -60, 60 },
		emission = 0,
		simple = s,
	})
end

pieces.sgmTempestBolt = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local g = ground(at)
	for i = 0, 1 do
		local side = if i == 0 then -1 else 1
		local sky = g + Vector3.new(side * rng:NextNumber(2, 4), Config.Vfx.cloudHeight, rng:NextNumber(-2, 2))
		SgKit.after(i * 0.05, function()
			SgKit.bolt(sky, at, STORM_VIOLET:Lerp(STORM_WHITE, 0.3 + i * 0.3), {
				width = 1 - i * 0.3,
				pieces = 3,
				flickers = 1,
				forks = 0,
				seconds = 0.2,
				jag = 2.4,
				glow = i == 0,
				simple = s,
			})
		end)
	end
	SgKit.disc(g, "ring", 3, STORM_VIOLET:Lerp(color, 0.2), { seconds = 0.35, from = 0.1, grow = 0.7, alpha = 0.1 })
	SgKit.ring(g + Vector3.new(0, 0.3, 0), "dust", DUST, 8, 10, {
		life = { 0.5, 0.8 },
		sizeSeq = ns({ 0, 1, 1, 2.2 }),
		alphaSeq = ns({ 0, 0.5, 1, 1 }),
		rot = { 0, 360 },
		emission = 0,
		simple = s,
	})
end

-- ARCANE -------------------------------------------------------------------------------------------------------------

-- Blink: motes collapsing onto the hunched body over a flashing rune, an arcane tear opening at both ends of the jump
-- with a streak of stars between them.
pieces.sgmBlinkCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s = ctx.simple
	SgKit.gather(k.at("chest"), "star", ARC_PALE, 3, 60, k.seconds + 0.05, {
		simple = s,
		colorSeq = arcSeq(),
		size = { 0.3, 0.5 },
		rot = { 0, 360 },
	})
	feetRune(ctx, k, "runeMage", 2, ctx.color, k.seconds + 0.25, 4)
end

-- An arcane tear standing at `p`: a slit of light, stars blooming out (or in) and a turning swirl under it.
local function tear(ctx: Ctx, p: Vector3, inward: boolean)
	local s, color = ctx.simple, ctx.color
	local g = ground(p)
	SgKit.beam(g + Vector3.new(0, 0.2, 0), g + Vector3.new(0, 4.5, 0), "beamArcane", ARC_PALE:Lerp(color, 0.4), {
		width = 0.4,
		width1 = 0.4,
		seconds = 0.5,
		hold = 0.3,
		speed = 6,
		curve0 = 1.2,
		curve1 = -1.2,
	})
	SgKit.spray(g + Vector3.new(0, 2.2, 0), "star", color, 20, {
		colorSeq = arcSeq(),
		area = if inward then Vector3.one * 6 else Vector3.new(0.6, 3.5, 0.6),
		shape = if inward then "sphere" else nil,
		surface = inward,
		inward = inward,
		speed = if inward then { 9, 11 } else { 4, 10 },
		drag = if inward then 0 else 3,
		life = if inward then { 0.28, 0.33 } else { 0.5, 0.9 },
		sizeSeq = ns({ 0, 0.2, 0.3, 0.6, 1, 0 }),
		rot = { 0, 360 },
		rotSpeed = { -200, 200 },
		simple = s,
	})
	SgKit.disc(
		g,
		"swirl",
		2.2,
		color,
		{ seconds = 0.7, from = if inward then 1 else 0.2, grow = 0.3, spin = if inward then 6 else -6 }
	)
end

pieces.sgmBlink = function(ctx: Ctx)
	local to = ctx.at
	if not to then
		return
	end
	local s, color = ctx.simple, ctx.color
	local from = ctx.data.from
	if typeof(from) == "Vector3" then
		tear(ctx, from, true)
		SgKit.ribbon(
			SgKit.line(from + Vector3.new(0, 1.5, 0), to + Vector3.new(0, 1.5, 0)),
			0.12,
			ARC_PALE:Lerp(color, 0.3),
			{
				width = 1,
				life = 0.3,
				key = "trailStreak",
				emit = "star",
				rate = 60,
				emitOpts = {
					colorSeq = arcSeq(),
					speed = { 0.5, 2 },
					life = { 0.3, 0.6 },
					sizeSeq = ns({ 0, 0.5, 1, 0 }),
					rot = { 0, 360 },
					drag = 2,
				},
				simple = s,
			}
		)
	end
	tear(ctx, to, false)
end

-- Mana Shield: arms raised under a rune forming overhead with stars drawn up, then a hex sphere of turning runes and
-- stars closing round the body.
pieces.sgmManaShieldCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local head = k.at("head")
	local over = function(): Vector3?
		local cf = head()
		return if cf then cf.Position + Vector3.new(0, 1.8, 0) else nil
	end
	k.watch(
		rune(
			over,
			"runeMage",
			1.6,
			color,
			{ seconds = k.seconds + 0.25, from = 0.1, grow = 0.7, spin = 3, live = k.live }
		)
	)
	for _, hand in { "l", "r" } do
		SgKit.gather(
			k.at(hand),
			"star",
			ARC_PALE,
			1.6,
			25,
			k.seconds,
			{ simple = s, colorSeq = arcSeq(), rot = { 0, 360 } }
		)
	end
end

pieces.sgmManaShield = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local centre = centreFn(bodyOf(ctx), at)
	local seconds = 1.8
	for i = 0, 1 do
		local base = i * math.pi
		local t0 = 0
		local function spot(): Vector3?
			local c = centre()
			if not c then
				return nil
			end
			return c + Vector3.new(math.cos(base + t0) * 2.7, 0.4 + (i - 0.5) * 1.4, math.sin(base + t0) * 2.7)
		end
		SgKit.over(seconds, function(_u: number, t: number): boolean?
			t0 = t * 2.4
			return true
		end)
		rune(spot, "runeMage", 1.2, ARC_PALE:Lerp(color, 0.3), {
			seconds = seconds,
			from = 0.2,
			grow = 0.2,
			face = function(): Vector3?
				local c, p = centre(), spot()
				return if c and p then p - c else nil
			end,
		})
	end
	SgKit.disc(
		ground(at),
		"magicCircle",
		3,
		color,
		{ seconds = seconds, from = 0.3, grow = 0.25, spin = 1.5, alpha = 0.2 }
	)
	stars(at, ARC_PALE, 40, 0.2, 0.5, s, {
		colorSeq = arcSeq(),
		shape = "sphere",
		surface = true,
		area = Vector3.one * 6,
		life = { 0.8, 1.3 },
	})
	SgKit.spray(at, "glow", ARC_BLUE, 12, {
		shape = "sphere",
		surface = true,
		area = Vector3.one * 5.6,
		speed = { 0, 0 },
		life = { 0.25, 0.35 },
		size = { 1.2, 0.6 },
		alpha = { 0.3, 1 },
		simple = s,
	})
end

-- Evocation (channel, its one event at the start lasts the channel): a magic circle turning at the feet, two runes
-- orbiting the body, stars drawn into the chest every half second and mana rising from the ground.
pieces.sgmEvocation = function(ctx: Ctx)
	local caster = bodyOf(ctx)
	local at = ctx.at
	if not caster or not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local seconds = math.clamp(ctx.seconds, 0.5, 20)
	local humanoid = caster:FindFirstChildOfClass("Humanoid")
	local function live(): boolean
		return caster.Parent ~= nil and (humanoid == nil or humanoid.Health > 0)
	end
	local centre = centreFn(caster, nil)
	local stops: { () -> () } = {}
	table.insert(
		stops,
		SgKit.disc(at, "magicCircle", 3.4, color, {
			seconds = seconds,
			from = 0.2,
			grow = math.min(0.2, 0.6 / seconds),
			spin = 1,
			alpha = 0.15,
			follow = function(): Vector3?
				return if live() then centre() else nil
			end,
		})
	)
	for i = 0, 1 do
		local t0 = 0
		local dir = if i == 0 then 1 else -1
		local function spot(): Vector3?
			local c = if live() then centre() else nil
			if not c then
				return nil
			end
			local a = i * math.pi + t0 * dir
			return c + Vector3.new(math.cos(a) * 2.5, 0.8 - i * 1.2, math.sin(a) * 2.5)
		end
		SgKit.over(seconds, function(_u: number, t: number): boolean?
			t0 = t * 1.8
			return true
		end)
		table.insert(
			stops,
			rune(spot, "runeMage", 1, ARC_PALE:Lerp(color, 0.2), {
				seconds = seconds,
				from = 0.1,
				grow = math.min(0.2, 0.5 / seconds),
				face = function(): Vector3?
					local c, p = centre(), spot()
					return if c and p then p - c else nil
				end,
				live = live,
			})
		)
	end
	every(seconds, 0.5, function()
		local c = centre()
		if not c then
			return
		end
		SgKit.spray(c, "star", ARC_PALE, 14, {
			colorSeq = arcSeq(),
			area = Vector3.one * 9,
			shape = "sphere",
			surface = true,
			inward = true,
			speed = { 8, 10 },
			life = { 0.45, 0.55 },
			sizeSeq = ns({ 0, 0.2, 0.5, 0.6, 1, 0.1 }),
			rot = { 0, 360 },
			simple = s,
		})
		SgKit.spray(c, "glow", ARC_BLUE, 6, {
			area = Vector3.one * 7,
			shape = "sphere",
			surface = true,
			inward = true,
			speed = { 6, 8 },
			life = { 0.45, 0.55 },
			size = { 0.5, 0.2 },
			simple = s,
		})
	end, live)
	SgKit.stream(
		function(): CFrame?
			local c = if live() then centre() else nil
			return if c then CFrame.new(ground(c) + Vector3.new(0, 0.3, 0)) else nil
		end,
		"star",
		color,
		12,
		seconds,
		{
			colorSeq = arcSeq(),
			area = Vector3.new(3, 0.2, 3),
			dir = UP,
			spread = 10,
			speed = { 3, 5 },
			life = { 0.8, 1.1 },
			sizeSeq = ns({ 0, 0.2, 0.5, 0.45, 1, 0 }),
			rot = { 0, 360 },
			simple = s,
		}
	)
	SgKit.over(seconds, function(): boolean?
		if not live() then
			for _, stop in stops do
				stop()
			end
			return false
		end
		return true
	end)
end

-- Arcane Discharge: the charges orbiting the upright weapon drawn into its tip, a volley of arcane missiles (more with
-- every charge spent) curving to the target, a nova of stars over a flashing rune.
pieces.sgmArcaneDischargeCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local charges = math.clamp(math.floor(tonumber(ctx.data.ch) or 3), 1, 6)
	local tip = pos(k.follow)
	for i = 1, charges do
		-- (2026-12-09, after Studio round 12: one and a half turns in the 0.4 s cast, a polygon at 30 fps) under a turn
		SgKit.ribbon(
			SgKit.helix(tip, 1.8, 0.2, -0.3, 0.3, 0.8, i * math.pi * 2 / charges),
			k.seconds,
			ARC_PALE:Lerp(color, 0.3),
			{
				width = 0.35,
				life = 0.25,
				key = "trailStreak",
				simple = s,
			}
		)
	end
	SgKit.gather(k.follow, "star", ARC_PALE, 1.8, 30, k.seconds, { simple = s, colorSeq = arcSeq(), rot = { 0, 360 } })
	SgKit.stream(k.follow, "glow", color, 12, k.seconds, {
		speed = { 0, 0 },
		life = { 0.1, 0.15 },
		size = { 0.8, 1.1 },
		locked = true,
		simple = s,
	})
end

pieces.sgmArcaneMissiles = function(ctx: Ctx)
	local shot = shotOf(ctx)
	if not shot then
		return
	end
	local s, color = ctx.simple, ctx.color
	local charges = math.clamp(math.floor(tonumber(ctx.data.ch) or 0), 0, 5)
	local count = if s then 2 else 2 + charges
	local dir = unitOr(shot.goal() - shot.from, UP)
	local side = unitOr(dir:Cross(UP), Vector3.xAxis)
	local distance = (shot.goal() - shot.from).Magnitude
	stars(shot.from, ARC_PALE, 12, 8, 0.5, s, { colorSeq = arcSeq(), dir = dir, spread = 35, life = { 0.25, 0.45 } })
	for i = 1, count do
		local share = if count > 1 then (i - 1) / (count - 1) * 2 - 1 else 0
		local bend = side * share * math.min(5, distance * 0.35) + Vector3.new(0, rng:NextNumber(0.5, 3), 0)
		local function path(u: number): Vector3?
			local to = shot.goal()
			local mid = (shot.from + to) / 2 + bend
			return shot.from:Lerp(mid, u):Lerp(mid:Lerp(to, u), u)
		end
		SgKit.ribbon(path, shot.seconds, ARC_PALE:Lerp(color, 0.25), {
			width = 0.4,
			life = 0.2,
			key = "trailStreak",
			emit = if i <= 2 then "star" else nil,
			rate = 30,
			emitOpts = {
				colorSeq = arcSeq(),
				speed = { 0, 0.5 },
				life = { 0.15, 0.3 },
				size = { 0.5, 0 },
				rot = { 0, 360 },
			},
			simple = s,
		})
	end
end

pieces.sgmArcaneBurst = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local scale = math.clamp(ctx.scale, 0.6, 2.5)
	stars(
		at,
		ARC_PALE,
		math.floor(16 + 10 * scale),
		8 + 6 * scale,
		0.7,
		s,
		{ colorSeq = arcSeq(), life = { 0.4, 0.8 } }
	)
	SgKit.sparks(at, color, math.floor(12 + 8 * scale), 24, { simple = s, accel = Vector3.new(0, -10, 0) })
	glowAt(at, ARC_BLUE, 2.5 * scale, 0.3, s)
	SgKit.disc(
		ground(at),
		"runeMage",
		1.4 + 1.2 * scale,
		color,
		{ seconds = 0.6, from = 0.3, grow = 0.3, spin = 6, alpha = 0.1 }
	)
end

-- Arcane Torrent (beam, every tick): a thick arcane beam from the tip widening each tick, stars spiralling round it.
pieces.sgmArcaneTorrent = function(ctx: Ctx)
	local target = ctx.target
	local launch = ctx.launch
	if not target or not launch then
		return
	end
	local s, color = ctx.simple, ctx.color
	local n = math.max(1, ctx.wave)
	local interval = tonumber(ctx.skill.interval) or 0.5
	local seconds = interval + 0.08
	local function ends(): (Vector3?, Vector3?)
		if not target.Parent then
			return nil, nil
		end
		return launch(), SgKit.centre(target)
	end
	local a, b = ends()
	if not a or not b then
		return
	end
	-- (Studio review 2026-12-09: "rather thin"; round 3: "still pale and thin from afar": wider from the first tick and a
	-- deep violet body with little added light under the bright core, so it reads on light ground too)
	local width = math.min(3.8, 2 + 0.3 * (n - 1))
	-- (round 6: "the main ray barely visible, a gap between" the swirls at the hand and the target: beamArcane is two
	-- waves of a few pixels and some dots, so even 2-4 studs wide it was a faint thread) a soft violet glow round a
	-- translucent deep violet body (untextured), the scrolling waves over it and the pale core in the middle
	SgKit.beam(a, b, "glow", ARC_VIOLET:Lerp(ARC_DEEP, 0.3), {
		width = width * 1.8,
		seconds = seconds,
		hold = 0.8,
		alpha = 0.45,
		follow = ends,
	})
	SgKit.beam(a, b, "beamArcane", ARC_DEEP:Lerp(color, 0.35), {
		width = width * 0.75,
		seconds = seconds,
		hold = 0.8,
		alpha = 0.3,
		brightness = 1.5,
		emission = 0.5,
		core = true,
		follow = ends,
	})
	SgKit.beam(a, b, "beamArcane", color, { width = width, seconds = seconds, hold = 0.8, speed = 6, follow = ends })
	-- (2026-12-09) the pale middle is a crisp core at every width (beamArcane's waves are hairlines on a narrow beam)
	SgKit.beam(a, b, "beamArcane", ARC_PALE, {
		width = width * 0.35,
		seconds = seconds,
		hold = 0.8,
		brightness = 2,
		core = true,
		follow = ends,
	})
	for i = 0, 1 do
		local function path(u: number): Vector3?
			local p, q = ends()
			if not p or not q then
				return nil
			end
			local axis = unitOr(q - p, UP)
			local side = unitOr(axis:Cross(UP), Vector3.xAxis)
			local up = side:Cross(axis)
			local angle = i * math.pi + u * math.pi * 6
			local r = width * 0.6 + 0.3
			return p:Lerp(q, u) + (side * math.cos(angle) + up * math.sin(angle)) * r
		end
		SgKit.ribbon(path, interval, ARC_PALE, {
			width = 0.25,
			life = 0.2,
			key = "trailStreak",
			emit = "star",
			rate = 25,
			emitOpts = {
				colorSeq = arcSeq(),
				speed = { 0, 0.4 },
				life = { 0.2, 0.35 },
				size = { 0.45, 0 },
				rot = { 0, 360 },
			},
			simple = s,
		})
	end
	stars(b, ARC_PALE, 8, 6, 0.5, s, { colorSeq = arcSeq(), life = { 0.3, 0.5 } })
	-- the weapon's tip burns where the torrent leaves it, brighter every tick
	glowAt(a, color:Lerp(ARC_PALE, 0.4), math.min(2.6, 1.2 + 0.2 * n), seconds, s)
end

-- ELEMENT-ADAPTIVE ---------------------------------------------------------------------------------------------------

-- The particle of a school and its colour sequence.
local function schoolKey(school: string, color: Color3): (string, ColorSequence)
	if school == "fire" then
		return "fire", fireSeq(color)
	elseif school == "ice" then
		return "iceShard", iceSeq(color)
	elseif school == "lightning" then
		return "spark", stormSeq(color)
	elseif school == "poison" then
		return "poisonBubble", cs(color:Lerp(WHITE, 0.3), color, POISON_DEEP)
	end
	return "star", arcSeq()
end

-- Elemental Vortex: four-colour motes circling the hands at the waist, then a vortex of fire, ice, lightning and arcane
-- ribbons winding up round the caster every wave over a turning spiral, the weapon's element flung out.
pieces.sgmVortexCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local hands = pos(k.at("both"))
	-- (2026-12-09, after Studio round 12: a trail adds one point a frame, so two turns in the 0.3 s cast were a jagged
	-- polygon even at 60 fps) under half a turn each, one beam bent like an arc
	for i, c in FOUR do
		SgKit.ribbon(SgKit.helix(hands, 0.9, 0.5, -0.3, 0.3, 0.45, i * math.pi / 2), k.seconds, c, {
			width = 0.4,
			life = 0.2,
			key = "trailStreak",
			simple = s,
			beams = 1,
			coreOnly = true,
		})
	end
	local key, seq = schoolKey(schoolOf(ctx), color)
	SgKit.gather(k.at("both"), key, color, 2, 30, k.seconds, {
		simple = s,
		colorSeq = seq,
		size = { 0.4, 0.2 },
		rot = { 0, 360 },
		parallel = key == "spark",
	})
end

pieces.sgmVortex = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local caster = ctx.caster
	local r = math.clamp(ctx.radius, 3, 14)
	local centre = centreFn(caster, at)
	local interval = tonumber(ctx.skill.interval) or 0.4
	if ctx.wave == 1 then
		local hits = tonumber(ctx.skill.hits) or 10
		SgKit.disc(at, "swirl", r, color, {
			seconds = hits * interval + 0.3,
			from = 0.3,
			grow = 0.1,
			spin = 3,
			alpha = 0.4,
			follow = function(): Vector3?
				return centre()
			end,
		})
	end
	local key, seq = schoolKey(schoolOf(ctx), color)
	local phase = ctx.wave * 0.9
	for i, c in FOUR do
		local mine = i <= 2
		SgKit.ribbon(SgKit.helix(centre, 1.4, r * 0.8, -2.5, 3.5, 1, phase + i * math.pi / 2), interval + 0.05, c, {
			width = 0.5,
			life = 0.3,
			emit = if mine then key else nil,
			rate = 30,
			emitOpts = {
				colorSeq = seq,
				speed = { 0.5, 2 },
				life = { 0.2, 0.4 },
				size = { 0.8, 0.2 },
				rot = { 0, 360 },
				parallel = key == "spark",
			},
			simple = s,
		})
	end
	local c = centre() or at
	SgKit.ring(ground(c) + Vector3.new(0, 1, 0), key, color, 14, r * 2, {
		colorSeq = seq,
		life = { 0.3, 0.45 },
		size = { 0.8, 0.2 },
		rot = { 0, 360 },
		parallel = key == "spark",
		simple = s,
	})
end

-- Cataclysm: the weapon's element drawn in from far round both raised hands while a circle forms on the target, a low
-- rift tearing open over it, every wave a burning rock and a blow of the element with rock thrown out.
pieces.sgmCataclysmCast = function(ctx: Ctx)
	local k = castOf(ctx)
	if not k then
		return
	end
	local s, color = ctx.simple, ctx.color
	local key, seq = schoolKey(schoolOf(ctx), color)
	SgKit.gather(k.at("both"), key, color, 6, 50, k.seconds, {
		simple = s,
		colorSeq = seq,
		life = { 0.5, 0.65 },
		size = { 0.6, 0.3 },
		rot = { 0, 360 },
		parallel = key == "spark",
	})
	local body = centreFn(ctx.caster, nil)
	for i = 0, 1 do
		SgKit.ribbon(SgKit.helix(body, 3, 1.2, -2.5, 4, 1.5, i * math.pi), k.seconds, color, {
			width = 0.45,
			life = 0.35,
			simple = s,
		})
	end
	feetRune(ctx, k, "magicCircle", 3.6, color, k.seconds + 0.3, -1.5)
	local aim = ctx.aim
	if aim then
		k.watch(SgKit.disc(aim, "magicCircle", math.clamp(ctx.radius, 4, 18), color, {
			seconds = k.seconds + 0.6,
			from = 0.1,
			grow = 0.7,
			spin = 1,
			alpha = 0.3,
		}))
	end
end

pieces.sgmCataclysmRift = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local landing = ground(at)
	local spot = landing + METEOR_FROM * 1.05
	local hits = tonumber(ctx.skill.hits) or 5
	local interval = tonumber(ctx.skill.interval) or 0.6
	local size = math.clamp(ctx.radius * 0.6, 4, 9)
	skyRift(ctx, spot, unitOr(landing - spot, DOWN), size, hits * interval + 0.4, ctx.color)
end

pieces.sgmCataclysmBlow = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local r = math.clamp(ctx.radius, 4, 18)
	local g = ground(at)
	local school = schoolOf(ctx)
	if school == "fire" then
		flames(g + Vector3.new(0, 1, 0), color, 26, 4, s, {
			area = Vector3.new(r * 0.4, 1, r * 0.4),
			speed = { 6, 16 },
			accel = Vector3.new(0, 6, 0),
			drag = 3,
			life = { 0.5, 0.85 },
		})
	elseif school == "ice" then
		shards(g + Vector3.new(0, 1, 0), color, 30, 26, 1.1, s, { dir = UP, spread = 70 })
		crystals(g + Vector3.new(0, 1.2, 0), color, 12, 2.6, 1.2, s, { area = Vector3.new(r * 0.6, 1.2, r * 0.6) })
	elseif school == "lightning" then
		SgKit.bolt(g + Vector3.new(0, 24, 0), g, STORM_WHITE:Lerp(color, 0.3), {
			width = 1.6,
			pieces = 3,
			flickers = 1,
			forks = 1,
			simple = s,
		})
		crackle(g + Vector3.new(0, 0.5, 0), color, 36, 36, s, { dir = UP, spread = 70 })
	elseif school == "poison" then
		SgKit.spray(g + Vector3.new(0, 1, 0), "poisonBubble", color, 30, {
			area = Vector3.new(r * 0.5, 1, r * 0.5),
			speed = { 6, 14 },
			dir = UP,
			spread = 60,
			accel = Vector3.new(0, -12, 0),
			life = { 0.6, 1 },
			size = { 0.6, 1 },
			simple = s,
		})
	else
		stars(g + Vector3.new(0, 1, 0), ARC_PALE, 30, 20, 0.8, s, { colorSeq = arcSeq() })
	end
	SgKit.spray(g + Vector3.new(0, 1, 0), "debris", ROCK, 16, {
		speed = { 16, 30 },
		dir = UP,
		spread = 55,
		life = { 0.7, 1.1 },
		size = { 1, 0.6 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = Vector3.new(0, -60, 0),
		emission = 0,
		simple = s,
	})
	SgKit.dustRing(g, r * 0.6, DUST, 14, s)
	SgKit.disc(g, "ring", r * 0.9, color:Lerp(WHITE, 0.3), { seconds = 0.5, from = 0.1, grow = 0.4, alpha = 0.15 })
end

-- EXTRA EVENTS --------------------------------------------------------------------------------------------------------
-- The skill's own look of its extra events (SkillVfx extras) instead of the shared flash, sparks and ring.

-- Combustion's detonation (detonate): the burns on the target erupt, bigger with more stacks (`n`, 1-5): a white-hot
-- heart, tongues of fire flung out, a ring of fire racing over the ground, sparks and black smoke climbing.
pieces.sgmCombustionBurst = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local n = math.clamp(tonumber(ctx.data.n) or 1, 1, 5)
	local k = 0.7 + 0.15 * n
	glowAt(at, FIRE_HOT, 3 * k + 1, 0.3, s)
	flames(at, color, 12 + 4 * n, 1.4 * k, s, { speed = { 10 * k, 18 * k }, drag = 6, life = { 0.25, 0.45 } })
	SgKit.sparks(at, color:Lerp(FIRE_HOT, 0.4), 14 + 4 * n, 26 * k, { simple = s })
	local g = ground(at)
	local r = math.clamp(ctx.radius, 2.5, 8)
	SgKit.ring(g + Vector3.new(0, 0.4, 0), "fire", color, 10 + 3 * n, r * 2.2, {
		colorSeq = fireSeq(color),
		life = { 0.28, 0.4 },
		sizeSeq = ns({ 0, 0.6, 0.4, 1.6, 1, 0.2 }),
		rot = { 0, 360 },
		simple = s,
	})
	smoke(at + Vector3.new(0, 1, 0), 4 + n, 1.5 * k, s, { accel = Vector3.new(0, 4, 0), life = { 0.8, 1.3 } })
	light(ctx, at, color, 14 + 2 * n, 3, 0.25)
end

-- Ball Lightning's finale (finale): the rolling ball bursts: a violet-white flash, bolts lashing down into the ground
-- all round, a crackling shell of sparks and a ring of static.
pieces.sgmBallFinale = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local r = math.clamp(ctx.radius, 2, 8)
	local core = at + Vector3.new(0, 1.2, 0)
	glowAt(core, STORM_WHITE, 4, 0.25, s)
	local g = ground(at)
	local n = if s then 2 else 4
	for i = 1, n do
		local a = (i / n) * math.pi * 2 + rng:NextNumber(-0.4, 0.4)
		SgKit.bolt(core, g + onRing(r * rng:NextNumber(0.6, 1), a), STORM_VIOLET:Lerp(color, 0.4), {
			width = 0.7,
			seconds = 0.2,
			forks = if i <= 2 then 1 else 0,
			glow = i <= 2,
			simple = s,
		})
	end
	crackle(core, color, 26, 28, s)
	SgKit.disc(g, "ring", r, STORM_VIOLET:Lerp(color, 0.4), { seconds = 0.45, from = 0.3, grow = 0.5, alpha = 0.25 })
	light(ctx, core, STORM_VIOLET, 16, 4, 0.2)
end

-- Shatter's break (shatter): the ice on the target bursts apart: a white frost flash, ice shards flung out and falling,
-- glitter hanging in a puff of cold mist, a rime star over the ground.
pieces.sgmShatterBreak = function(ctx: Ctx)
	local target = ctx.target
	local at = if target and target.Parent then SgKit.centre(target) else ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	glowAt(at, ICE_WHITE, 3.5, 0.2, s)
	shards(at, color, 22, 22, 0.6, s, { accel = Vector3.new(0, -35, 0), drag = 2, life = { 0.5, 0.9 } })
	stars(at, ICE_WHITE, 18, 6, 0.3, s, { life = { 0.6, 1.1 } })
	mist(at, MIST, 5, 2.2, s, { life = { 0.8, 1.3 } })
	SgKit.disc(
		ground(at),
		"hitStar",
		3,
		ICE_DEEP:Lerp(color, 0.5),
		{ seconds = 0.7, from = 0.4, grow = 0.2, alpha = 0.3 }
	)
	light(ctx, at, MIST, 12, 2.5, 0.2)
end

-- (Studio rounds 11-13, 2026-12-09: the lightning element's yellow mixed into the storm's whites read cream: "thin cream
-- arcs", "core white/cream", "landed, all cream-white") every piece draws the lightning element's colour as the
-- storm's violet; the UI keeps the element's yellow. (Round 14) the skill's colour already comes violet from the
-- controller (VfxController ELEMENT_COLORS.lightning, about STORM_TINT); this catches the element's own yellow.
local LIGHTNING = EL.lightning
local STORM_TINT = STORM_DEEP:Lerp(STORM_VIOLET, 0.35)
for name, piece in pieces do
	pieces[name] = function(ctx: Ctx)
		if LIGHTNING and ctx.color == LIGHTNING then
			ctx.color = STORM_TINT
		end
		piece(ctx)
	end
end

return {
	pieces = pieces,
}
