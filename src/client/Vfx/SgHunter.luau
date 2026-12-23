--!strict
-- The Hunter's skill signatures (owner 2026-12-08: "każda umiejętność inna, dużo particli, nie kwadraty"): the
-- `sgh` pieces named in Data/SkillVfx (castFx while the cast gathers, releaseFx when it is let go, impact lists
-- when the blow lands), described in Data/SgVfxHunter, registered through Vfx/LmPieces. Built only from Vfx/SgKit:
-- textured particles, beams, trails on invisible carriers and glowing ground images (the arrows themselves stay the
-- wooden shafts of Vfx/Library.projectile).
-- The class's look: forest green and brown, wind, wood, feathers and leaves; arrows leave pale streaks; magic light
-- only on the storm, the marks and the traps; the poison school bright green venom, the crossbow school iron brown
-- with heavy impacts. A shot's release piece rides along the shot's path (the server's flight: 90 studs/s, at most
-- Config.Vfx.shotMaxTime) so its streak reaches the target with the arrow.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Library = require(script.Parent.Library)
local LmTypes = require(script.Parent.LmTypes)
local SgKit = require(script.Parent.SgKit)
local SkillFxWave = require(ReplicatedStorage.Shared.Logic.SkillFxWave)

type Ctx = LmTypes.Ctx
type Piece = LmTypes.Piece
type EmitOpts = SgKit.EmitOpts
type Follow = SgKit.Follow

local kp = SgKit.kp
local rng = SgKit.rng
local WHITE = SgKit.WHITE
local UP = Vector3.yAxis

-- Palette of the class (the skill's own colour comes with ctx.color).
local WOOD = Color3.fromHex("#8A5F36")
local BARK = Color3.fromHex("#5A3E24")
local LEAF = Color3.fromHex("#6FA83A")
local LEAF_DARK = Color3.fromHex("#3F6B2A")
local WIND = Color3.fromHex("#E4F3E8")
local FEATHER = Color3.fromHex("#EFE6D4")
local DUST = Color3.fromHex("#A8916C")
local IRON = Color3.fromHex("#9A938A")
local GOLD = Color3.fromHex("#FFC24A")
local VENOM = Color3.fromHex("#9BFF4A")
local POISON_DARK = Color3.fromHex("#2F5A12") -- the deep green of a toxic swirl on the ground
local ROPE = Color3.fromHex("#C9B288")

local pieces: { [string]: Piece } = {}

-- Helpers ------------------------------------------------------------------------------------------------------------

local function unitOr(v: Vector3, fallback: Vector3): Vector3
	return if v.Magnitude > 1e-3 then v.Unit else fallback
end

-- A frame whose Y axis is `axis` (a ring thrown out round it lies across it).
local function axisFrame(at: Vector3, axis: Vector3): CFrame
	local up = unitOr(axis, UP)
	local ref = if math.abs(up.Y) > 0.95 then Vector3.xAxis else UP
	local right = ref:Cross(up).Unit
	return CFrame.fromMatrix(at, right, up)
end

-- A ring of particles thrown out across `axis` (a wind ring round a shot, a ring of sparks round a hit).
local function ringAround(
	at: Vector3,
	axis: Vector3,
	key: string,
	color: Color3,
	n: number,
	speed: number,
	opts: EmitOpts?
)
	local o: EmitOpts = table.clone(opts or {})
	o.normal = Enum.NormalId.Front
	o.spreadXY = Vector2.new(o.spread or 4, 180)
	o.speed = o.speed or { speed * 0.85, speed * 1.1 }
	o.drag = o.drag or 3
	SgKit.spray(axisFrame(at, axis), key, color, n, o)
end

-- The flight time of a skill's shot from `from` to `to` (Offense.projectile: 90 studs/s, capped).
local function flightTime(from: Vector3, to: Vector3): number
	return math.clamp((to - from).Magnitude / 90, 0.05, Config.Vfx.shotMaxTime)
end

-- Where the shot is aimed now: the target's centre while it lives, else the aimed point.
local function aimNow(ctx: Ctx): Vector3?
	local target = ctx.target
	if target and target.Parent then
		return SgKit.centre(target)
	end
	return ctx.aim
end

-- The straight path of the shot from where it leaves to the (moving) target.
local function shotPath(ctx: Ctx): ((u: number) -> Vector3?)?
	local from = ctx.at
	if not from or not aimNow(ctx) then
		return nil
	end
	local start: Vector3 = from
	local last: Vector3 = aimNow(ctx) or start
	return function(u: number): Vector3?
		last = aimNow(ctx) or last
		return start:Lerp(last, u)
	end
end

-- The direction of a blow: its facing, else from the caster to the point, else the caster's look.
local function blowDir(ctx: Ctx): Vector3
	if ctx.frame then
		return unitOr(ctx.frame.LookVector, Vector3.new(0, 0, -1))
	end
	local caster = ctx.caster
	if caster and caster.Parent and ctx.at then
		return unitOr(SgKit.flat(ctx.at - SgKit.centre(caster)), SgKit.facing(caster))
	end
	return SgKit.facing(caster)
end

-- The point a self-buff plays on (the caster's centre).
local function selfAt(ctx: Ctx): Vector3?
	local caster = ctx.caster
	if caster and caster.Parent then
		return SgKit.centre(caster)
	end
	return ctx.at
end

-- Whether a cast still gathers (not cut short, the caster still there).
local function live(ctx: Ctx): boolean
	local caster = ctx.caster
	if not caster or not caster.Parent then
		return false
	end
	local cancelled = ctx.cancelled
	return not (cancelled and cancelled())
end

-- The gathering hand of a cast as a Follow (nil once it is cut short: every stream on it stops).
local function handFollow(ctx: Ctx): Follow
	local launch = ctx.launch
	return function(): CFrame?
		if not live(ctx) then
			return nil
		end
		if launch then
			return CFrame.new(launch())
		end
		local p = SgKit.point(ctx.caster, "l")
		return if p then CFrame.new(p) else nil
	end
end

-- A Follow of a model's centre (+ lift) while it lives.
local function modelFollow(model: Model?, lift: number?): Follow
	return function(): CFrame?
		if not model or not model.Parent then
			return nil
		end
		return CFrame.new(SgKit.centre(model) + Vector3.new(0, lift or 0, 0))
	end
end

-- The prey's centre now: the target's, or (the skills window has no target) the point the debuff lands on.
local function preyOf(ctx: Ctx): (() -> Vector3?)?
	local target = ctx.target
	if target then
		return function(): Vector3?
			return if target.Parent then SgKit.centre(target) else nil
		end
	end
	local at = ctx.at
	if at then
		return function(): Vector3?
			return at
		end
	end
	return nil
end

-- A frame on a moving point, `lift` studs over it.
local function pointFollow(point: () -> Vector3?, lift: number?): Follow
	return function(): CFrame?
		local p = point()
		return if p then CFrame.new(p + Vector3.new(0, lift or 0, 0)) else nil
	end
end

-- A one-shot star (hitStar / star) flash at a point.
local function star(at: Vector3, key: string, color: Color3, size: number, life: number?, simple: boolean?)
	SgKit.spray(at, key, color, 1, {
		exact = true,
		speed = { 0, 0 },
		life = { life or 0.12, life or 0.12 },
		sizeSeq = NumberSequence.new({ kp(0, size * 0.5), kp(0.3, size), kp(1, size * 1.2) }),
		alphaSeq = NumberSequence.new({ kp(0, 0), kp(0.5, 0.15), kp(1, 1) }),
		rot = { 0, 360 },
		zOffset = 2,
		simple = simple,
	})
end

-- Leaves torn loose from `at` (lit, tumbling, drifting down).
local function leaves(at: Vector3, n: number, speed: number, simple: boolean?, opts: EmitOpts?)
	local o: EmitOpts = table.clone(opts or {})
	o.speed = o.speed or { speed * 0.4, speed }
	o.life = o.life or { 0.9, 1.6 }
	o.size = o.size or { 0.45, 0.35 }
	o.alpha = o.alpha or { 0, 1 }
	o.rot = o.rot or { 0, 360 }
	o.rotSpeed = o.rotSpeed or { -260, 260 }
	o.drag = o.drag or 3
	o.accel = o.accel or Vector3.new(0, -4, 0)
	o.emission = 0
	o.simple = simple
	SgKit.spray(at, "leaf", LEAF, n, o)
end

-- Wood splinters: thin brown streaks thrown back from a hit (lit, falling).
local function splinters(at: Vector3, dir: Vector3, n: number, simple: boolean?)
	SgKit.spray(at, "spark", WOOD, n, {
		dir = dir,
		spread = 55,
		speed = { 9, 18 },
		life = { 0.35, 0.7 },
		size = { 0.22, 0.12 },
		squash = -1.2,
		parallel = true,
		accel = Vector3.new(0, -50, 0),
		drag = 1.5,
		emission = 0,
		simple = simple,
	})
end

-- Lit smoke or dust (emission 0) at a point.
local function puff(at: Vector3, color: Color3, n: number, size: number, opts: EmitOpts?)
	local o: EmitOpts = table.clone(opts or {})
	o.speed = o.speed or { 1, 4 }
	o.life = o.life or { 0.7, 1.2 }
	o.sizeSeq = o.sizeSeq or NumberSequence.new({ kp(0, size * 0.5), kp(1, size * 1.4) })
	o.alphaSeq = o.alphaSeq or NumberSequence.new({ kp(0, 0.35), kp(0.6, 0.6), kp(1, 1) })
	o.rot = o.rot or { 0, 360 }
	o.rotSpeed = o.rotSpeed or { -40, 40 }
	o.drag = o.drag or 3
	o.emission = o.emission or 0
	SgKit.spray(at, "smoke", color, n, o)
end

-- A pale streak riding the shot from the hand to the target with the arrow.
local function shotStreak(ctx: Ctx, color: Color3, width: number, key: string?, emit: string?, emitOpts: EmitOpts?)
	local path = shotPath(ctx)
	local from, aim = ctx.at, aimNow(ctx)
	if not path or not from or not aim then
		return
	end
	SgKit.ribbon(path, flightTime(from, aim), color, {
		width = width,
		life = 0.3,
		key = key or "trailStreak",
		emit = if ctx.simple then nil else emit,
		rate = 45,
		emitOpts = emitOpts,
		simple = ctx.simple,
	})
end

-- A light, not far away.
local function light(ctx: Ctx, at: Vector3, color: Color3, range: number, brightness: number, seconds: number)
	if not ctx.simple then
		SgKit.flash(at, color, range, brightness, seconds)
	end
end

-- Aimed Shot ---------------------------------------------------------------------------------------------------------
-- A long draw: wind and leaves gather into the bow, a ring of wind bursts round the shot as it leaves and a pale
-- streak rides with it; a crisp white star where it lands, splinters thrown back.

pieces.sghAimedDraw = function(ctx: Ctx)
	local follow = handFollow(ctx)
	local seconds = ctx.seconds
	SgKit.gather(follow, "spark", WIND, 2.8, 36, seconds, {
		size = { 0.2, 0.06 },
		life = { 0.35, 0.5 },
		parallel = true,
		squash = -0.8,
		simple = ctx.simple,
	})
	SgKit.gather(follow, "leaf", LEAF, 3.4, 10, seconds, {
		size = { 0.4, 0.15 },
		life = { 0.45, 0.6 },
		rot = { 0, 360 },
		rotSpeed = { -220, 220 },
		emission = 0,
		simple = ctx.simple,
	})
	SgKit.stream(follow, "glow", ctx.color:Lerp(WIND, 0.5), 12, seconds, {
		speed = { 0, 0 },
		life = { 0.2, 0.3 },
		size = { 0.5, 1.3 },
		alpha = { 0.55, 1 },
		locked = true,
		simple = ctx.simple,
	})
	local feet = SgKit.point(ctx.caster, "feet")
	if feet then
		SgKit.dustRing(feet, 1.4, DUST, 8, ctx.simple)
	end
end

pieces.sghAimedRelease = function(ctx: Ctx)
	local from, aim = ctx.at, aimNow(ctx)
	if not from or not aim then
		return
	end
	local dir = unitOr(aim - from, SgKit.facing(ctx.caster))
	ringAround(from + dir * 0.6, dir, "spark", WIND, 22, 16, {
		life = { 0.18, 0.3 },
		size = { 0.35, 0 },
		parallel = true,
		squash = -1,
		simple = ctx.simple,
	})
	ringAround(from + dir * 3, dir, "smoke", WIND, 12, 9, {
		life = { 0.3, 0.45 },
		sizeSeq = NumberSequence.new({ kp(0, 0.6), kp(1, 1.4) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.55), kp(1, 1) }),
		emission = 0.4,
		simple = ctx.simple,
	})
	shotStreak(ctx, WIND, 0.45, "trailStreak", "spark", {
		speed = { 0.5, 2 },
		life = { 0.15, 0.3 },
		size = { 0.14, 0 },
	})
end

pieces.sghAimedHit = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local dir = blowDir(ctx)
	star(at, "hitStar", WHITE:Lerp(ctx.color, 0.25), 3.6, 0.12, ctx.simple)
	SgKit.core(at, ctx.color, 2.2, 0.2, ctx.simple)
	SgKit.sparks(at, WIND, 16, 30, { dir = dir, spread = 30, simple = ctx.simple })
	light(ctx, at, ctx.color, 10, 3, 0.12)
end

pieces.sghAimedSplinters = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local dir = blowDir(ctx)
	splinters(at, -dir + UP * 0.6, 14, ctx.simple)
	leaves(at, 6, 6, ctx.simple)
	puff(at, DUST, 4, 1.2, { simple = ctx.simple })
end

-- Double Shot ---------------------------------------------------------------------------------------------------------
-- Two quick thin streaks (each shot its own event), twin small stars side by side and a feather of the fletching.

pieces.sghTwinRelease = function(ctx: Ctx)
	local from = ctx.at
	if not from then
		return
	end
	local second = (tonumber(ctx.data.n) or 1) % 2 == 0
	shotStreak(ctx, if second then ctx.color:Lerp(WIND, 0.6) else WIND, 0.3, "trailStreak")
	local aim = aimNow(ctx) or from
	SgKit.spray(from, "spark", WIND, 8, {
		dir = unitOr(aim - from, SgKit.facing(ctx.caster)),
		spread = 18,
		speed = { 10, 18 },
		life = { 0.1, 0.2 },
		size = { 0.2, 0 },
		parallel = true,
		simple = ctx.simple,
	})
end

pieces.sghTwinHit = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local side = blowDir(ctx):Cross(UP)
	local sign = if (tonumber(ctx.data.n) or 1) % 2 == 0 then -1 else 1
	local spot = at + side * 0.35 * sign + Vector3.new(0, 0.2 * sign, 0)
	star(spot, "hitStar", WHITE:Lerp(ctx.color, 0.35), 1.8, 0.09, ctx.simple)
	SgKit.spray(spot, "glow", ctx.color, 2, {
		exact = true,
		speed = { 0, 0 },
		life = { 0.15, 0.2 },
		size = { 1.2, 2 },
		alpha = { 0.3, 1 },
		simple = ctx.simple,
	})
	SgKit.sparks(spot, WIND, 8, 18, { dir = blowDir(ctx), spread = 45, simple = ctx.simple })
	-- (2026-12-09, the thinnest hit of all by count: each arrow's speed runs on through the body in thin streaks, and a
	-- small ring snaps open facing the bow, on the side of its arrow)
	SgKit.spray(spot, "spark", WHITE:Lerp(WIND, 0.4), 10, {
		dir = blowDir(ctx),
		spread = 10,
		speed = { 34, 52 },
		life = { 0.08, 0.14 },
		size = { 0.22, 0 },
		parallel = true,
		squash = -1.2,
		simple = ctx.simple,
	})
	if not ctx.simple then
		local facing = -blowDir(ctx)
		SgKit.disc(spot, "ring", 1.5, WHITE:Lerp(ctx.color, 0.3), {
			seconds = 0.2,
			from = 0.25,
			grow = 0.6,
			alpha = 0.1,
			onGround = false,
			tilt = CFrame.lookAt(Vector3.zero, facing) * CFrame.Angles(-math.pi / 2, 0, 0),
		})
	end
end

pieces.sghTwinChips = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	splinters(at, -blowDir(ctx) + UP * 0.8, 9, ctx.simple)
	puff(at, DUST, 3, 0.9, { simple = ctx.simple })
	SgKit.spray(at, "feather", FEATHER, 2, {
		speed = { 2, 4 },
		life = { 0.9, 1.3 },
		size = { 0.45, 0.4 },
		alpha = { 0, 1 },
		rot = { 0, 360 },
		rotSpeed = { -120, 120 },
		accel = Vector3.new(0, -3, 0),
		drag = 2.5,
		emission = 0,
		simple = ctx.simple,
	})
end

-- Disengage -----------------------------------------------------------------------------------------------------------
-- A backwards leap: leaves and dust burst where the hunter kicks off, a green-and-wind ribbon traces the flip's arc,
-- a dust ring where the hunter lands.

local function leapEnds(ctx: Ctx): (Vector3?, Vector3?)
	local data = ctx.data
	local from: Vector3? = if typeof(data.from) == "Vector3" then data.from else nil
	local to: Vector3? = if typeof(data.p) == "Vector3" then data.p else ctx.at
	return from, to
end

pieces.sghLeapKick = function(ctx: Ctx)
	local from, to = leapEnds(ctx)
	local at = from or to
	if not at then
		return
	end
	local feet = SgKit.ground(at) + Vector3.new(0, 0.4, 0)
	local away = if from and to then unitOr(SgKit.flat(to - from), UP) else UP
	SgKit.core(feet + Vector3.new(0, 1, 0), LEAF:Lerp(WIND, 0.5), 2.4, 0.2, ctx.simple)
	leaves(feet + Vector3.new(0, 0.6, 0), 28, 14, ctx.simple, {
		dir = UP * 0.8 - away * 0.6,
		spread = 70,
	})
	SgKit.dustRing(feet, 2.6, DUST, 14, ctx.simple)
end

pieces.sghLeapArc = function(ctx: Ctx)
	local from, to = leapEnds(ctx)
	if not from or not to then
		return
	end
	local a = from + Vector3.new(0, 0.5, 0)
	local b = to + Vector3.new(0, 0.5, 0)
	SgKit.ribbon(SgKit.arc(a, b, 3.5), 0.42, WIND, {
		width = 0.9,
		life = 0.45,
		key = "trailStreak",
		ease = Enum.EasingStyle.Quad,
		simple = ctx.simple,
	})
	if not ctx.simple then
		SgKit.ribbon(SgKit.arc(a + Vector3.new(0, 1, 0), b + Vector3.new(0, 1, 0), 3), 0.45, LEAF, {
			width = 0.5,
			life = 0.5,
			key = "trailSoft",
			ease = Enum.EasingStyle.Quad,
			emit = "leaf",
			rate = 40,
			emitOpts = {
				speed = { 0.5, 2 },
				life = { 0.6, 1 },
				size = { 0.35, 0.3 },
				rot = { 0, 360 },
				rotSpeed = { -200, 200 },
				accel = Vector3.new(0, -5, 0),
				emission = 0,
			},
		})
	end
end

pieces.sghLeapLand = function(ctx: Ctx)
	local _, to = leapEnds(ctx)
	if not to then
		return
	end
	local land: Vector3 = to
	SgKit.after(0.45, function()
		local g = SgKit.ground(land)
		SgKit.dustRing(g, 2, DUST, 16, ctx.simple)
		leaves(g + Vector3.new(0, 0.5, 0), 14, 6, ctx.simple, { spread = 60 })
		-- a ring of wind running out from the landing (the leap's own wind settling)
		SgKit.disc(g, "ring", 2.6, WIND:Lerp(LEAF, 0.35), { seconds = 0.45, from = 0.2, grow = 0.7, alpha = 0.3 })
	end)
end

-- Arrow Rain ----------------------------------------------------------------------------------------------------------
-- Streaks shot high into the sky; every wave, glints where the arrows bite, dust and leaves thrown up over the circle,
-- a dusty ring marking it while the rain lasts.

local RAIN_FALL = 0.15 -- the first arrows reach the ground (Vfx/Library.projectile from 26 studs at 180 studs/s)

local function wavesOf(ctx: Ctx): (number, number)
	local skill = ctx.skill
	local count = SkillFxWave.of(skill.type, ctx.entry.waves, tonumber(ctx.data.n)).count or skill.hits or 1
	return math.clamp(count, 1, 10), skill.interval or 0.5
end

-- Streaks shot up from the bow (`count`, sweeping `sweep` radians across the aim when given).
local function skyLoose(ctx: Ctx, count: number, sweep: number?)
	local from = ctx.at
	if not from then
		return
	end
	local aim = ctx.aim or from
	local toward = SgKit.flat(aim - from) * 0.35
	local n = SgKit.amount(count, ctx.simple)
	local base = unitOr(SgKit.flat(aim - from), SgKit.facing(ctx.caster))
	for i = 1, n do
		SgKit.after((i - 1) * 0.03, function()
			local spread: Vector3
			if sweep then
				local yaw = -sweep / 2 + sweep * (i - 1) / math.max(1, n - 1)
				spread = (CFrame.Angles(0, yaw, 0) * base) * 6
			else
				spread = Vector3.new(rng:NextNumber(-3, 3), 0, rng:NextNumber(-3, 3))
			end
			local top = from + toward + spread + Vector3.new(0, rng:NextNumber(34, 42), 0)
			SgKit.ribbon(SgKit.line(from, top), 0.3, WIND, {
				width = 0.35,
				life = 0.25,
				key = "trailStreak",
				simple = ctx.simple,
			})
		end)
	end
	SgKit.spray(from, "spark", WIND, 10, {
		spread = 20,
		speed = { 14, 24 },
		life = { 0.15, 0.3 },
		size = { 0.25, 0 },
		parallel = true,
		simple = ctx.simple,
	})
	local feet = SgKit.point(ctx.caster, "feet")
	if feet then
		SgKit.dustRing(feet, 1.6, DUST, 8, ctx.simple)
	end
end

pieces.sghRainLoose = function(ctx: Ctx)
	skyLoose(ctx, 7, nil)
end

pieces.sghRainBite = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local waves, interval = wavesOf(ctx)
	local r = math.max(2, ctx.radius)
	local g = SgKit.ground(at) + Vector3.new(0, 0.5, 0)
	for wave = 1, waves do
		SgKit.after(RAIN_FALL + (wave - 1) * interval, function()
			SgKit.spray(g, "hitStar", WHITE:Lerp(ctx.color, 0.3), 6, {
				area = Vector3.new(r * 1.5, 0.2, r * 1.5),
				speed = { 0, 0 },
				life = { 0.1, 0.16 },
				size = { 1.4, 2 },
				alpha = { 0, 1 },
				rot = { 0, 360 },
				zOffset = 1,
				simple = ctx.simple,
			})
			SgKit.spray(g, "spark", WIND, 18, {
				area = Vector3.new(r * 1.5, 0.2, r * 1.5),
				spread = 35,
				speed = { 6, 14 },
				life = { 0.2, 0.4 },
				size = { 0.2, 0 },
				parallel = true,
				accel = Vector3.new(0, -30, 0),
				simple = ctx.simple,
			})
		end)
	end
end

pieces.sghRainShower = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local waves, interval = wavesOf(ctx)
	local r = math.max(2, ctx.radius)
	local g = SgKit.ground(at) + Vector3.new(0, 0.3, 0)
	SgKit.disc(at, "dustRing", r, DUST, {
		seconds = RAIN_FALL + waves * interval + 0.6,
		from = 0.85,
		alpha = 0.35,
		fadeIn = 0.25,
		spin = 0.2,
	})
	for wave = 1, waves do
		SgKit.after(RAIN_FALL + (wave - 1) * interval, function()
			puff(g, DUST, 10, 1.6, {
				area = Vector3.new(r * 1.4, 0.2, r * 1.4),
				spread = 40,
				speed = { 2, 5 },
				life = { 0.6, 1 },
				simple = ctx.simple,
			})
			leaves(g, 10, 9, ctx.simple, {
				area = Vector3.new(r * 1.4, 0.2, r * 1.4),
				spread = 45,
			})
		end)
	end
end

-- Venom Arrow ---------------------------------------------------------------------------------------------------------
-- A green mist streak dripping venom on its way; a small green pop and a cluster of bubbles rising from the struck.

pieces.sghVenomRelease = function(ctx: Ctx)
	shotStreak(ctx, ctx.color, 0.5, "trailSoft", "poisonBubble", {
		speed = { 0, 1 },
		life = { 0.4, 0.6 },
		size = { 0.25, 0.1 },
		accel = Vector3.new(0, -14, 0),
	})
end

pieces.sghVenomPop = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	SgKit.core(at, ctx.color, 2, 0.22, ctx.simple)
	star(at, "star", VENOM, 2.2, 0.12, ctx.simple)
	SgKit.spray(at, "poisonBubble", ctx.color, 14, {
		speed = { 4, 9 },
		life = { 0.35, 0.55 },
		size = { 0.4, 0.15 },
		drag = 3,
		simple = ctx.simple,
	})
	-- (2026-12-09, one of the thinnest hits: the venom splashes off the body in arcing green drops that fall to the
	-- ground, where a small toxic swirl spreads and turns under the poisoned enemy)
	SgKit.spray(at, "poisonBubble", VENOM, 16, {
		dir = UP,
		spread = 70,
		speed = { 8, 15 },
		life = { 0.5, 0.75 },
		size = { 0.32, 0.12 },
		accel = Vector3.new(0, -45, 0),
		drag = 1,
		simple = ctx.simple,
	})
	if not ctx.simple then
		local target = ctx.target
		local fixed = at
		SgKit.disc(at, "swirl", 1.8, ctx.color:Lerp(POISON_DARK, 0.35), {
			seconds = 1.4,
			from = 0.3,
			grow = 0.35,
			alpha = 0.3,
			spin = 2.5,
			follow = function(): Vector3?
				return if target and target.Parent then SgKit.centre(target) else fixed
			end,
		})
	end
	light(ctx, at, ctx.color, 8, 2, 0.15)
end

pieces.sghVenomBubbles = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	SgKit.stream(modelFollow(ctx.target) :: Follow, "poisonBubble", VENOM, 22, 1.4, {
		area = Vector3.new(1.6, 2.4, 1.6),
		spread = 25,
		speed = { 1, 3 },
		life = { 0.5, 0.9 },
		size = { 0.3, 0.5 },
		simple = ctx.simple,
	})
	puff(at, ctx.color, 6, 1.4, {
		emission = 0.3,
		accel = Vector3.new(0, 1.5, 0),
		life = { 0.8, 1.3 },
		simple = ctx.simple,
	})
end

-- Volley --------------------------------------------------------------------------------------------------------------
-- A wide fan of streaks sweeping with the arrows, a burst of wind at the bow, dust and leaves kicked up on the far arc.

local FAN_STEP = 0.06 -- seconds between two arrows (Offense.cone, VfxController FAN_STEP)

local function fanOf(ctx: Ctx): (CFrame?, number, number)
	local frame = ctx.frame
	local angle = tonumber(ctx.data.a) or ctx.skill.angle or 60
	local count = ctx.skill.hits or 7
	return frame, angle, math.clamp(count, 1, 9)
end

pieces.sghVolleyBurst = function(ctx: Ctx)
	local caster = ctx.caster
	local from = SgKit.point(caster, "tip") or ctx.at
	if not from then
		return
	end
	local dir = blowDir(ctx)
	SgKit.core(from, WIND, 1.8, 0.18, ctx.simple)
	SgKit.spray(from, "spark", WIND, 20, {
		dir = dir,
		spreadXY = Vector2.new(8, 35),
		speed = { 14, 26 },
		life = { 0.15, 0.3 },
		size = { 0.3, 0 },
		parallel = true,
		drag = 2,
		simple = ctx.simple,
	})
	light(ctx, from, ctx.color, 8, 2, 0.12)
end

pieces.sghVolleyStreaks = function(ctx: Ctx)
	local frame, angle, count = fanOf(ctx)
	if not frame then
		return
	end
	local from = SgKit.point(ctx.caster, "tip") or (frame.Position + UP)
	local start: Vector3 = from
	local reach = math.max(6, ctx.radius)
	local n = if ctx.simple then 3 else count
	for i = 1, n do
		local yaw = math.rad(angle / 2 - angle * (i - 0.5) / n)
		local dir = (frame * CFrame.Angles(0, yaw, 0)).LookVector
		SgKit.after((i - 1) * FAN_STEP, function()
			SgKit.ribbon(SgKit.line(start, start + dir * reach), reach / 140, WIND:Lerp(ctx.color, 0.25), {
				width = 0.4,
				life = 0.22,
				key = "trailStreak",
				simple = ctx.simple,
			})
		end)
	end
end

pieces.sghVolleyDust = function(ctx: Ctx)
	local frame, angle = fanOf(ctx)
	if not frame then
		return
	end
	local reach = math.max(6, ctx.radius)
	local spots = if ctx.simple then 1 else 3
	for i = 1, spots do
		local share = if spots > 1 then (i - 1) / (spots - 1) else 0.5
		local yaw = math.rad(angle / 2 - angle * share)
		local dir = (frame * CFrame.Angles(0, yaw, 0)).LookVector
		local spot = SgKit.ground(frame.Position + dir * reach * 0.85) + Vector3.new(0, 0.4, 0)
		SgKit.after(0.12 + (i - 1) * FAN_STEP * 2, function()
			puff(spot, DUST, 6, 1.6, {
				area = Vector3.new(3, 0.2, 3),
				spread = 50,
				speed = { 2, 5 },
				simple = ctx.simple,
			})
			if i == 2 or spots == 1 then
				leaves(spot, 12, 8, ctx.simple, { area = Vector3.new(reach * 0.6, 0.2, 3), spread = 50 })
			end
		end)
	end
end

-- Piercing Arrow ------------------------------------------------------------------------------------------------------
-- A helix of wind winds round the bow while it draws; a line of wind tears through the air with the arrow, rings of
-- wind bursting along it, leaves and dust sucked after it.

pieces.sghPierceDraw = function(ctx: Ctx)
	local follow = handFollow(ctx)
	local seconds = ctx.seconds
	local function centre(): Vector3?
		local f = follow()
		return if f then f.Position else nil
	end
	-- (2026-12-09, after Studio round 12: a trail adds one point a frame, so two and a half turns in the 0.4 s draw
	-- were a jagged polygon even at 60 fps) a turn and a fifth, drawn by beams bent like arcs
	SgKit.ribbon(SgKit.helix(centre, 1.6, 0.3, -0.4, 0.4, 1.2), seconds, WIND, {
		width = 0.4,
		life = 0.3,
		key = "trailStreak",
		simple = ctx.simple,
		beams = 3,
		coreOnly = true,
	})
	SgKit.gather(follow, "spark", WIND, 2.2, 30, seconds, {
		size = { 0.18, 0.05 },
		parallel = true,
		simple = ctx.simple,
	})
end

local function lineOf(ctx: Ctx): (Vector3?, Vector3?, Vector3)
	local frame = ctx.frame
	if not frame then
		return nil, nil, Vector3.new(0, 0, -1)
	end
	local length = tonumber(ctx.data.l) or ctx.skill.length or 20
	local dir = unitOr(frame.LookVector, Vector3.new(0, 0, -1))
	local start = frame.Position + UP
	return start, start + dir * length, dir
end

pieces.sghPierceFlash = function(ctx: Ctx)
	local start, _, dir = lineOf(ctx)
	if not start then
		return
	end
	SgKit.core(start + dir, WIND, 2.4, 0.2, ctx.simple)
	ringAround(start + dir * 1.5, dir, "spark", WIND, 24, 18, {
		life = { 0.18, 0.3 },
		size = { 0.4, 0 },
		parallel = true,
		squash = -1,
		simple = ctx.simple,
	})
	light(ctx, start, ctx.color, 12, 3, 0.15)
end

pieces.sghPierceTear = function(ctx: Ctx)
	local start, finish, dir = lineOf(ctx)
	if not start or not finish then
		return
	end
	local a: Vector3, b: Vector3 = start, finish
	local length = (b - a).Magnitude
	local seconds = length / 160
	local width = math.max(1, (tonumber(ctx.data.w) or 4) * 0.35)
	Library.projectile(
		a,
		b,
		"arrow",
		ctx.color,
		{ speed = 160, size = 1.4, simple = ctx.simple, trail = "trailStreak" }
	)
	SgKit.ribbon(
		SgKit.line(a, b),
		seconds,
		WIND,
		{ width = width, life = 0.45, key = "trailStreak", simple = ctx.simple }
	)
	if not ctx.simple then
		-- a thinner gust winding round the line
		local side = dir:Cross(UP)
		local up = side:Cross(dir)
		SgKit.ribbon(function(u: number): Vector3?
			local t = u * math.pi * 2 * 3
			return a:Lerp(b, u) + (side * math.cos(t) + up * math.sin(t)) * width * 0.6
		end, seconds * 1.1, ctx.color:Lerp(WIND, 0.4), { width = 0.3, life = 0.35, key = "trailSoft" })
	end
	-- rings of wind bursting along the line as the arrow passes
	for i = 1, 3 do
		local u = i / 4
		SgKit.after(seconds * u, function()
			ringAround(a:Lerp(b, u), dir, "smoke", WIND, 10, 8, {
				life = { 0.3, 0.45 },
				sizeSeq = NumberSequence.new({ kp(0, 0.5), kp(1, 1.3) }),
				alphaSeq = NumberSequence.new({ kp(0, 0.5), kp(1, 1) }),
				emission = 0.4,
				simple = ctx.simple,
			})
		end)
	end
end

pieces.sghPierceLeaves = function(ctx: Ctx)
	local start, finish, dir = lineOf(ctx)
	if not start or not finish then
		return
	end
	local length = (finish - start).Magnitude
	local width = tonumber(ctx.data.w) or 4
	local middle = CFrame.lookAt(start:Lerp(finish, 0.5), finish)
	SgKit.after(0.05, function()
		SgKit.spray(middle, "leaf", LEAF, 26, {
			area = Vector3.new(width, 1.5, length * 0.9),
			dir = dir,
			spread = 12,
			speed = { 14, 26 },
			life = { 0.6, 1.1 },
			size = { 0.4, 0.3 },
			alpha = { 0, 1 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			drag = 2.5,
			accel = Vector3.new(0, -3, 0),
			emission = 0,
			simple = ctx.simple,
		})
		puff(SgKit.ground(middle.Position), DUST, 12, 1.4, {
			area = Vector3.new(width, 0.2, length * 0.9),
			dir = dir,
			spread = 20,
			speed = { 4, 9 },
			life = { 0.6, 1 },
			simple = ctx.simple,
		})
	end)
end

-- Draw a Bead ---------------------------------------------------------------------------------------------------------
-- A narrowing crosshair of wind: four streaks close on the prey, wind converges on it and it glints when sighted;
-- pale red motes circle it a moment.

pieces.sghBeadAim = function(ctx: Ctx)
	local follow = handFollow(ctx)
	SgKit.gather(follow, "spark", WIND:Lerp(ctx.color, 0.3), 1.8, 26, ctx.seconds, {
		size = { 0.16, 0.05 },
		parallel = true,
		simple = ctx.simple,
	})
end

local BEAD_CLOSE = 0.55

pieces.sghBeadCross = function(ctx: Ctx)
	local prey = preyOf(ctx)
	local start = if prey then prey() else nil
	if not prey or not start then
		return
	end
	local k = 0
	SgKit.over(BEAD_CLOSE, function(u: number)
		k = 1 - (1 - u) * (1 - u)
		return true
	end)
	local side = blowDir(ctx):Cross(UP)
	local floorY = SgKit.ground(start).Y + 0.3
	-- (Studio review 2026-12-09, round 6: "only 2 vertical beams, no horizontal arms": the far / simple version drew
	-- two, and level arms across the shot run toward a camera looking from the side) always four arms, the level ones
	-- along the camera's own right, so the cross faces whoever looks at it
	for i = 1, 4 do
		local arm = if i == 1 then UP elseif i == 2 then -UP elseif i == 3 then side else -side
		SgKit.beam(Vector3.zero, arm, "trailStreak", WIND:Lerp(ctx.color, 0.3), {
			width = 0.35,
			width1 = 0.08,
			seconds = BEAD_CLOSE + 0.35,
			hold = 0.6,
			faceCamera = true,
			follow = function(): (Vector3?, Vector3?)
				local c = prey()
				if not c then
					return nil, nil
				end
				local outer = 5 - 2.5 * k
				local inner = 2.4 - 1.5 * k
				if i == 2 then
					-- (2026-12-09: the lower arm started two studs under the ground: it closes from just above it)
					local room = math.max(inner + 0.3, c.Y - floorY)
					outer = math.min(outer, room)
				end
				local dir = if i <= 2 then arm else SgKit.viewRight(side) * (if i == 3 then 1 else -1)
				return c + dir * outer, c + dir * inner
			end,
		})
	end
	SgKit.spray(start, "spark", WIND, 24, {
		area = Vector3.one * 9,
		shape = "sphere",
		surface = true,
		inward = true,
		speed = { 9, 11 },
		life = { 0.4, 0.5 },
		size = { 0.25, 0.05 },
		parallel = true,
		simple = ctx.simple,
	})
end

pieces.sghBeadGlint = function(ctx: Ctx)
	local prey = preyOf(ctx)
	if not prey then
		return
	end
	SgKit.after(BEAD_CLOSE, function()
		local c = prey()
		if not c then
			return
		end
		star(c, "star", WHITE:Lerp(ctx.color, 0.4), 3, 0.18, ctx.simple)
		SgKit.spray(c, "glow", ctx.color, 2, {
			exact = true,
			speed = { 0, 0 },
			life = { 0.2, 0.3 },
			size = { 1.5, 3 },
			alpha = { 0.4, 1 },
			simple = ctx.simple,
		})
		light(ctx, c, ctx.color, 8, 2, 0.15)
	end)
end

pieces.sghBeadMotes = function(ctx: Ctx)
	local prey = preyOf(ctx)
	if not prey then
		return
	end
	for i = 1, if ctx.simple then 1 else 2 do
		SgKit.ribbon(SgKit.helix(prey, 2, 1.2, -1.5, 1.8, 1.5, i * math.pi), 1.1, ctx.color:Lerp(WIND, 0.3), {
			width = 0.25,
			life = 0.35,
			key = "trailSoft",
			simple = ctx.simple,
		})
	end
	SgKit.stream(pointFollow(prey), "spark", ctx.color:Lerp(WHITE, 0.3), 18, 1.2, {
		area = Vector3.new(2.5, 3.5, 2.5),
		speed = { 0.3, 1 },
		life = { 0.4, 0.7 },
		size = { 0.18, 0 },
		simple = ctx.simple,
	})
end

-- Storm Arrow ---------------------------------------------------------------------------------------------------------
-- The raised arrow drinks bolts from the sky while it draws; the shot flies wrapped in crackling lightning, a bolt
-- falls on the struck and forks over the ground, sparks crackle on a scorched ring.

pieces.sghStormCall = function(ctx: Ctx)
	local follow = handFollow(ctx)
	local seconds = ctx.seconds
	SgKit.gather(follow, "spark", ctx.color:Lerp(WHITE, 0.4), 2.4, 40, seconds, {
		size = { 0.2, 0.05 },
		parallel = true,
		simple = ctx.simple,
	})
	local strikes = math.clamp(math.floor(seconds / 0.22), 1, 4)
	for i = 1, if ctx.simple then 1 else strikes do
		SgKit.after((i - 1) * 0.22 + 0.05, function()
			local hand = follow()
			if not hand then
				return
			end
			local p = hand.Position
			local sky = p + Vector3.new(rng:NextNumber(-5, 5), rng:NextNumber(12, 16), rng:NextNumber(-5, 5))
			SgKit.bolt(sky, p, ctx.color, { width = 0.35, pieces = 3, flickers = 1, forks = 0, glow = false })
			SgKit.spray(p, "spark", WHITE:Lerp(ctx.color, 0.3), 6, {
				speed = { 6, 12 },
				life = { 0.1, 0.2 },
				size = { 0.2, 0 },
				parallel = true,
				simple = ctx.simple,
			})
		end)
	end
end

pieces.sghStormWrap = function(ctx: Ctx)
	local path = shotPath(ctx)
	local from, aim = ctx.at, aimNow(ctx)
	if not path or not from or not aim then
		return
	end
	local seconds = flightTime(from, aim)
	SgKit.ribbon(path, seconds, ctx.color, {
		width = 0.6,
		life = 0.3,
		key = "trailStreak",
		emit = if ctx.simple then nil else "spark",
		rate = 50,
		emitOpts = { speed = { 3, 8 }, life = { 0.08, 0.18 }, size = { 0.2, 0 }, parallel = true },
		simple = ctx.simple,
	})
	if ctx.simple then
		return
	end
	-- short arcs crawling round the arrow as it flies
	local arcs = math.clamp(math.floor(seconds / 0.08), 1, 6)
	for i = 1, arcs do
		SgKit.after((i - 1) * 0.08, function()
			local u = math.clamp((i - 1) * 0.08 / seconds, 0, 1)
			local p = path(u)
			local q = path(math.clamp(u + 0.12, 0, 1))
			if p and q then
				local jitter =
					Vector3.new(rng:NextNumber(-0.6, 0.6), rng:NextNumber(-0.6, 0.6), rng:NextNumber(-0.6, 0.6))
				SgKit.bolt(
					p + jitter,
					q - jitter,
					ctx.color,
					{ width = 0.25, pieces = 2, flickers = 1, forks = 0, seconds = 0.12, glow = false }
				)
			end
		end)
	end
end

pieces.sghStormBlast = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	SgKit.core(at, ctx.color, 3.4, 0.22, ctx.simple)
	star(at, "star", WHITE:Lerp(ctx.color, 0.3), 4, 0.1, ctx.simple)
	light(ctx, at, ctx.color, 16, 4, 0.2)
end

pieces.sghStormForks = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	SgKit.bolt(at + Vector3.new(rng:NextNumber(-2, 2), 22, rng:NextNumber(-2, 2)), at, ctx.color, {
		width = 0.7,
		pieces = 3,
		flickers = 1,
		forks = 1,
		simple = ctx.simple,
	})
	if ctx.simple then
		return
	end
	local r = math.clamp(ctx.radius, 3, 12)
	local g = SgKit.ground(at) + Vector3.new(0, 0.3, 0)
	SgKit.after(0.08, function()
		local turn = rng:NextNumber(0, math.pi * 2)
		for i = 1, 2 do
			local a = turn + i * math.pi
			local to = g + Vector3.new(math.cos(a) * r * 0.8, 0, math.sin(a) * r * 0.8)
			SgKit.bolt(g, SgKit.ground(to) + Vector3.new(0, 0.3, 0), ctx.color, {
				width = 0.35,
				pieces = 2,
				flickers = 1,
				forks = 0,
				glow = false,
			})
		end
	end)
end

pieces.sghStormCrackle = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = math.clamp(ctx.radius, 3, 12)
	local g = SgKit.ground(at)
	SgKit.disc(
		at,
		"dustRing",
		r * 0.6,
		ctx.color:Lerp(BARK, 0.5),
		{ seconds = 1, from = 0.4, grow = 0.15, alpha = 0.3 }
	)
	SgKit.stream(SgKit.fixedFrame(g + Vector3.new(0, 0.5, 0)), "spark", WHITE:Lerp(ctx.color, 0.4), 40, 0.8, {
		area = Vector3.new(r, 0.3, r),
		spread = 60,
		speed = { 4, 10 },
		life = { 0.08, 0.18 },
		size = { 0.25, 0 },
		parallel = true,
		simple = ctx.simple,
	})
end

-- Heartseeker ---------------------------------------------------------------------------------------------------------
-- A held aim: red and gold motes gather into the bow on a slow heartbeat, a gold thread winds round the hunter; the
-- shot spirals red and gold to the prey and bursts there in a heart of light, a ring of gold, rising motes.

pieces.sghHeartFocus = function(ctx: Ctx)
	local follow = handFollow(ctx)
	local seconds = ctx.seconds
	SgKit.gather(follow, "glow", ctx.color, 3.6, 26, seconds, {
		size = { 0.35, 0.1 },
		life = { 0.6, 0.8 },
		simple = ctx.simple,
	})
	SgKit.gather(follow, "spark", GOLD, 2.6, 22, seconds, {
		size = { 0.2, 0.05 },
		life = { 0.45, 0.6 },
		parallel = true,
		simple = ctx.simple,
	})
	-- the heartbeat: a pulse of red-gold light in the hand every half second
	local beats = math.max(1, math.floor(seconds / 0.5))
	for i = 1, beats do
		SgKit.after((i - 1) * 0.5 + 0.2, function()
			local hand = follow()
			if not hand then
				return
			end
			SgKit.spray(hand, "glow", ctx.color:Lerp(GOLD, 0.3), 2, {
				exact = true,
				speed = { 0, 0 },
				life = { 0.25, 0.3 },
				sizeSeq = NumberSequence.new({ kp(0, 0.6), kp(0.3, 1.8 + i * 0.2), kp(1, 0.4) }),
				alpha = { 0.3, 1 },
				simple = ctx.simple,
			})
		end)
	end
	if not ctx.simple then
		local caster = ctx.caster
		local function centre(): Vector3?
			if not live(ctx) then
				return nil
			end
			return if caster then SgKit.centre(caster) else nil
		end
		SgKit.ribbon(SgKit.helix(centre, 2.2, 1.4, -2.4, 2, math.max(1, seconds * 1.2)), seconds, GOLD, {
			width = 0.22,
			life = 0.5,
			key = "trailSoft",
		})
	end
end

pieces.sghHeartSpiral = function(ctx: Ctx)
	local path = shotPath(ctx)
	local from, aim = ctx.at, aimNow(ctx)
	if not path or not from or not aim then
		return
	end
	local seconds = flightTime(from, aim)
	local route = path
	local axis = unitOr(aim - from, Vector3.new(0, 0, -1))
	local side = unitOr(axis:Cross(UP), Vector3.xAxis)
	local up = side:Cross(axis)
	local colors = { ctx.color, GOLD }
	for i = 1, if ctx.simple then 1 else 2 do
		local phase = i * math.pi
		SgKit.ribbon(function(u: number): Vector3?
			local p = route(u)
			if not p then
				return nil
			end
			local t = phase + u * math.pi * 2 * 3
			local r = 0.8 * (1 - u * 0.7)
			return p + (side * math.cos(t) + up * math.sin(t)) * r
		end, seconds, colors[i], { width = 0.3, life = 0.35, key = "trailSoft", simple = ctx.simple })
	end
	shotStreak(ctx, ctx.color:Lerp(GOLD, 0.4), 0.4, "trailStreak")
end

pieces.sghHeartBurst = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	SgKit.core(at, ctx.color:Lerp(GOLD, 0.25), 4.4, 0.3, ctx.simple)
	SgKit.spray(at, "rays", GOLD, 2, {
		exact = true,
		speed = { 0, 0 },
		life = { 0.35, 0.45 },
		sizeSeq = NumberSequence.new({ kp(0, 2), kp(0.3, 6), kp(1, 7) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.1), kp(0.5, 0.4), kp(1, 1) }),
		rot = { 0, 360 },
		rotSpeed = { -30, 30 },
		simple = ctx.simple,
	})
	light(ctx, at, ctx.color, 16, 4, 0.25)
end

pieces.sghHeartRing = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local dir = blowDir(ctx)
	ringAround(at, dir, "spark", GOLD, 30, 20, {
		life = { 0.25, 0.4 },
		size = { 0.45, 0 },
		parallel = true,
		squash = -0.8,
		simple = ctx.simple,
	})
	ringAround(at, dir, "glow", ctx.color, 14, 9, {
		life = { 0.35, 0.5 },
		size = { 0.9, 0 },
		alpha = { 0.3, 1 },
		simple = ctx.simple,
	})
	SgKit.disc(at, "rays", 3.5, GOLD, { seconds = 0.7, from = 0.3, grow = 0.3, alpha = 0.2, spin = 1.5 })
end

pieces.sghHeartMotes = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	SgKit.embers(at, GOLD, 22, 2.4, { life = { 1, 1.6 }, accel = Vector3.new(0, 4, 0), simple = ctx.simple })
	puff(at, ctx.color, 6, 1.6, {
		emission = 0.4,
		accel = Vector3.new(0, 2, 0),
		life = { 0.8, 1.2 },
		alphaSeq = NumberSequence.new({ kp(0, 0.6), kp(1, 1) }),
		simple = ctx.simple,
	})
end

-- Frost Trap ----------------------------------------------------------------------------------------------------------
-- Arming: frost motes settle on the trap and it blinks three times under a cold ring. Springing: ice crystals bloom
-- out of the ground in a cluster, a ring of shards flies out low, cold mist rolls over the circle with glints.

local function trapAt(ctx: Ctx): Vector3?
	local at = ctx.at
	return if at then SgKit.ground(at) + Vector3.new(0, 0.3, 0) else nil
end

-- Three blinks of `key` over a trap as it arms.
local function blinks(at: Vector3, key: string, color: Color3, size: number, simple: boolean)
	for i = 1, 3 do
		SgKit.after(0.25 + (i - 1) * 0.3, function()
			SgKit.spray(at, key, color, 1, {
				exact = true,
				speed = { 0, 0 },
				life = { 0.18, 0.18 },
				size = { size, size * 0.4 },
				alpha = { 0.1, 1 },
				rot = { 0, 360 },
				simple = simple,
			})
		end)
	end
end

-- The snap of any trap springing (2026-12-09, instead of the shared impact flash): a core and a star in the trap's
-- colour at the plate, a short light.
pieces.sghSnareCore = function(ctx: Ctx)
	local at = trapAt(ctx)
	if not at then
		return
	end
	local p = at + Vector3.new(0, 0.9, 0)
	SgKit.core(p, ctx.color:Lerp(WHITE, 0.2), 3, 0.22, ctx.simple)
	star(p, "hitStar", WHITE:Lerp(ctx.color, 0.35), 2.6, 0.12, ctx.simple)
	light(ctx, p, ctx.color, 12, 3, 0.2)
end

pieces.sghFrostArm = function(ctx: Ctx)
	local at = trapAt(ctx)
	if not at then
		return
	end
	SgKit.spray(at, "iceShard", ctx.color:Lerp(WHITE, 0.4), 14, {
		area = Vector3.one * 5,
		shape = "sphere",
		surface = true,
		inward = true,
		speed = { 5, 6 },
		life = { 0.45, 0.5 },
		size = { 0.35, 0.1 },
		rot = { 0, 360 },
		simple = ctx.simple,
	})
	blinks(at + Vector3.new(0, 0.4, 0), "star", ctx.color:Lerp(WHITE, 0.5), 1.6, ctx.simple)
	SgKit.disc(at, "ring", 1.8, ctx.color, { seconds = 1.3, from = 2, grow = 0.4, alpha = 0.3 })
end

pieces.sghFrostBloom = function(ctx: Ctx)
	local at = trapAt(ctx)
	if not at then
		return
	end
	local r = math.max(2, ctx.radius)
	SgKit.spray(at, "iceShard", ctx.color:Lerp(WHITE, 0.3), 30, {
		spread = 35,
		speed = { 10, 22 },
		life = { 0.5, 0.9 },
		size = { 0.9, 0.4 },
		rot = { 0, 360 },
		rotSpeed = { -200, 200 },
		accel = Vector3.new(0, -40, 0),
		drag = 1,
		simple = ctx.simple,
	})
	SgKit.ring(at, "iceShard", ctx.color:Lerp(WHITE, 0.5), 24, r * 3, {
		life = { 0.3, 0.5 },
		size = { 0.6, 0.2 },
		rot = { 0, 360 },
		spread = 8,
		simple = ctx.simple,
	})
	SgKit.disc(at, "ring", r, ctx.color:Lerp(WHITE, 0.3), { seconds = 0.6, from = 0.15, grow = 0.4, alpha = 0.1 })
end

pieces.sghFrostMist = function(ctx: Ctx)
	local at = trapAt(ctx)
	if not at then
		return
	end
	local r = math.max(2, ctx.radius)
	SgKit.ring(at, "smoke", ctx.color:Lerp(WHITE, 0.6), 16, r * 1.6, {
		life = { 0.9, 1.4 },
		sizeSeq = NumberSequence.new({ kp(0, r * 0.25), kp(1, r * 0.55) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.4), kp(0.6, 0.7), kp(1, 1) }),
		emission = 0.2,
		rot = { 0, 360 },
		rotSpeed = { -30, 30 },
		spread = 5,
		simple = ctx.simple,
	})
	SgKit.stream(SgKit.fixedFrame(at + Vector3.new(0, 0.8, 0)), "star", WHITE, 14, 1, {
		area = Vector3.new(r * 1.4, 1.2, r * 1.4),
		speed = { 0, 0.5 },
		life = { 0.2, 0.35 },
		size = { 0.4, 0 },
		rot = { 0, 360 },
		simple = ctx.simple,
	})
end

-- Venom Snare ---------------------------------------------------------------------------------------------------------
-- Arming: venom wells up at the snare in bubbles over a faint green glow. Springing: a geyser of venom bubbles shoots
-- up, a green mist ring rolls out, and a bubbling pool swirls a moment.

pieces.sghVenomArm = function(ctx: Ctx)
	local at = trapAt(ctx)
	if not at then
		return
	end
	SgKit.stream(SgKit.fixedFrame(at), "poisonBubble", ctx.color, 20, 1, {
		area = Vector3.new(1.4, 0.2, 1.4),
		spread = 20,
		speed = { 1, 3 },
		life = { 0.4, 0.7 },
		size = { 0.25, 0.4 },
		simple = ctx.simple,
	})
	SgKit.disc(at, "glow", 1.6, ctx.color, { seconds = 1.2, from = 0.4, grow = 0.4, alpha = 0.4 })
end

pieces.sghVenomGeyser = function(ctx: Ctx)
	local at = trapAt(ctx)
	if not at then
		return
	end
	local r = math.max(2, ctx.radius)
	SgKit.spray(at, "poisonBubble", VENOM, 34, {
		spread = 18,
		speed = { 12, 24 },
		life = { 0.6, 1 },
		size = { 0.5, 0.25 },
		accel = Vector3.new(0, -35, 0),
		drag = 0.8,
		simple = ctx.simple,
	})
	SgKit.ring(at, "smoke", ctx.color, 14, r * 2, {
		life = { 0.7, 1.1 },
		sizeSeq = NumberSequence.new({ kp(0, 1), kp(1, r * 0.5) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.35), kp(1, 1) }),
		emission = 0.35,
		spread = 6,
		simple = ctx.simple,
	})
end

pieces.sghVenomPool = function(ctx: Ctx)
	local at = trapAt(ctx)
	if not at then
		return
	end
	local r = math.max(2, ctx.radius)
	SgKit.disc(at, "swirl", r * 0.6, ctx.color, { seconds = 2.4, from = 0.3, grow = 0.25, alpha = 0.3, spin = 1.2 })
	SgKit.stream(SgKit.fixedFrame(at), "poisonBubble", VENOM, 26, 2.2, {
		area = Vector3.new(r, 0.2, r),
		spread = 15,
		speed = { 0.5, 2 },
		life = { 0.5, 0.8 },
		size = { 0.3, 0.5 },
		simple = ctx.simple,
	})
end

-- Snarefield ----------------------------------------------------------------------------------------------------------
-- Every snare glints twice as it lands in a small puff; springing, steel jaws snap shut in two flashes of steel with
-- sparks, dust and leaves kicked up.

pieces.sghFieldArm = function(ctx: Ctx)
	local at = trapAt(ctx)
	if not at then
		return
	end
	puff(at, DUST, 4, 0.9, { speed = { 1, 3 }, simple = ctx.simple })
	for i = 1, 2 do
		SgKit.after(0.2 + (i - 1) * 0.45, function()
			star(at + Vector3.new(0, 0.3, 0), "star", WHITE:Lerp(IRON, 0.3), 1.4, 0.2, ctx.simple)
		end)
	end
	leaves(at + Vector3.new(0, 1, 0), 4, 2, ctx.simple)
end

pieces.sghFieldSnap = function(ctx: Ctx)
	local at = trapAt(ctx)
	if not at then
		return
	end
	local p: Vector3 = at + Vector3.new(0, 0.4, 0)
	local k = 0
	SgKit.over(0.1, function(u: number)
		k = u
		return true
	end)
	local yaw = rng:NextNumber(0, math.pi * 2)
	local side = Vector3.new(math.cos(yaw), 0, math.sin(yaw))
	local along = side:Cross(UP)
	for _, sign in { 1, -1 } do
		SgKit.beam(p - along * 0.9, p + along * 0.9, "slashNarrow", WHITE:Lerp(IRON, 0.3), {
			width = 0.5,
			seconds = 0.3,
			hold = 0.4,
			follow = function(): (Vector3?, Vector3?)
				-- a jaw swinging up and in from its side to the middle
				local lift = 1.2 * k
				local out = side * sign * (1.4 - 1.3 * k)
				return p + out - along * 0.9 + UP * lift, p + out + along * 0.9 + UP * lift
			end,
		})
	end
	SgKit.after(0.1, function()
		SgKit.sparks(p + UP * 1.2, WHITE:Lerp(IRON, 0.2), 18, 16, { dir = UP, spread = 70, simple = ctx.simple })
		star(p + UP * 1.2, "hitStar", WHITE, 2, 0.1, ctx.simple)
	end)
end

pieces.sghFieldDust = function(ctx: Ctx)
	local at = trapAt(ctx)
	if not at then
		return
	end
	SgKit.dustRing(at, math.max(2, ctx.radius), DUST, 12, ctx.simple)
	leaves(at + Vector3.new(0, 0.5, 0), 12, 10, ctx.simple, { spread = 50 })
	SgKit.spray(at, "debris", BARK, 8, {
		spread = 45,
		speed = { 6, 12 },
		life = { 0.5, 0.8 },
		size = { 0.3, 0.2 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		accel = Vector3.new(0, -40, 0),
		emission = 0,
		simple = ctx.simple,
	})
end

-- Hunter's Snare (Hunter A, the Trapper) ---------------------------------------------------------------------------
-- The hunter's own snare, both weapons: an amber ring on the ground shows where it catches while green leaves curl in
-- and amber glints blink on the jaws; springing, green vines whip in round the prey and close in a swirl with amber
-- sparks. Green and amber, never the Frost Trap's ice crystals and blue mist.

local SNARE_AMBER = Color3.fromHex("#E0A232")
local SNARE_GREEN = Color3.fromHex("#7DB83E")

pieces.sghHuntArm = function(ctx: Ctx)
	local at = trapAt(ctx)
	if not at then
		return
	end
	local r = math.max(2, ctx.radius)
	SgKit.disc(at, "ring", r, SNARE_AMBER, { seconds = 2.4, from = 1.25, grow = 0.3, alpha = 0.35, spin = 0.4 })
	-- leaves curling in from the ring to the jaws
	SgKit.spray(at + Vector3.new(0, 0.6, 0), "leaf", SNARE_GREEN, 10, {
		area = Vector3.new(r * 2, 0.5, r * 2),
		shape = "cylinder",
		surface = true,
		inward = true,
		speed = { r * 0.9, r * 1.3 },
		life = { 0.7, 0.9 },
		size = { 0.45, 0.25 },
		rot = { 0, 360 },
		rotSpeed = { -260, 260 },
		emission = 0,
		simple = ctx.simple,
	})
	blinks(at + Vector3.new(0, 0.35, 0), "star", SNARE_AMBER:Lerp(WHITE, 0.35), 1.4, ctx.simple)
end

pieces.sghHuntSnap = function(ctx: Ctx)
	local at = trapAt(ctx)
	if not at then
		return
	end
	local r = math.max(2, ctx.radius)
	-- vines: green streaks thrown up and in from the rim, falling on the prey
	SgKit.spray(at + Vector3.new(0, 0.3, 0), "spark", SNARE_GREEN, 16, {
		area = Vector3.new(r * 1.6, 0.3, r * 1.6),
		shape = "cylinder",
		surface = true,
		inward = true,
		speed = { 8, 13 },
		life = { 0.3, 0.45 },
		size = { 0.4, 0.15 },
		squash = -1.5,
		parallel = true,
		accel = Vector3.new(0, 18, 0),
		emission = 0,
		simple = ctx.simple,
	})
	SgKit.disc(at, "swirl", r * 0.9, SNARE_GREEN:Lerp(LEAF_DARK, 0.3), {
		seconds = 1.2,
		from = 1.4,
		grow = 0.5,
		alpha = 0.3,
		spin = -3,
	})
	SgKit.after(0.08, function()
		SgKit.sparks(at + UP * 1, SNARE_AMBER, 14, 12, { dir = UP, spread = 80, simple = ctx.simple })
		leaves(at + UP * 0.6, 8, 8, ctx.simple, { spread = 60 })
	end)
end

-- Camouflage ----------------------------------------------------------------------------------------------------------
-- Leaves are drawn to the crouching hunter, then swirl up round the body in two green spirals while a puff of
-- forest smoke hides it.

pieces.sghCamoGather = function(ctx: Ctx)
	local caster = ctx.caster
	if not caster then
		return
	end
	local function follow(): CFrame?
		if not live(ctx) then
			return nil
		end
		return CFrame.new(SgKit.centre(caster) - Vector3.new(0, 1, 0))
	end
	SgKit.gather(follow, "leaf", LEAF, 4, 30, ctx.seconds, {
		size = { 0.45, 0.25 },
		life = { 0.35, 0.45 },
		rot = { 0, 360 },
		rotSpeed = { -200, 200 },
		emission = 0,
		simple = ctx.simple,
	})
end

pieces.sghCamoSwirl = function(ctx: Ctx)
	local caster = ctx.caster
	if not caster then
		return
	end
	local centre = SgKit.centreOf(caster)
	for i = 1, if ctx.simple then 1 else 2 do
		SgKit.ribbon(SgKit.helix(centre, 2.4, 1.2, -2.6, 2.6, 2, i * math.pi), 0.9, LEAF_DARK:Lerp(ctx.color, 0.5), {
			width = 0.4,
			life = 0.4,
			key = "trailSoft",
			emit = "leaf",
			rate = 30,
			emitOpts = {
				speed = { 1, 3 },
				life = { 0.7, 1.1 },
				size = { 0.4, 0.3 },
				rot = { 0, 360 },
				rotSpeed = { -260, 260 },
				drag = 2,
				emission = 0,
			},
			simple = ctx.simple,
		})
	end
	local at = selfAt(ctx)
	if at then
		leaves(at, 30, 10, ctx.simple, {
			area = Vector3.new(2, 4, 2),
			shape = "cylinder",
			spread = 80,
			accel = Vector3.new(0, 2, 0),
		})
	end
end

pieces.sghCamoSmoke = function(ctx: Ctx)
	local at = selfAt(ctx)
	if not at then
		return
	end
	local grey = Color3.fromHex("#7E8A72"):Lerp(ctx.color, 0.3)
	puff(at, grey, 14, 3.4, {
		area = Vector3.new(2, 3, 2),
		speed = { 1, 3 },
		life = { 1, 1.6 },
		alphaSeq = NumberSequence.new({ kp(0, 0.2), kp(0.5, 0.45), kp(1, 1) }),
		accel = Vector3.new(0, 1, 0),
		simple = ctx.simple,
	})
	SgKit.dustRing(SgKit.ground(at), 2.6, grey, 12, ctx.simple)
end

-- Falcon --------------------------------------------------------------------------------------------------------------
-- Wind gathers on the raised forearm; the bird bursts off it in a gust ring and a spray of feathers, two wind
-- ribbons spiral up after it and feathers drift down. (Its strikes keep Vfx/Library's flash and feathers.)

pieces.sghFalconPerch = function(ctx: Ctx)
	-- 2026-12-23: the bird sits on the right hand (the bow or crossbow is in the left)
	local function follow(): CFrame?
		local p = if live(ctx) then SgKit.point(ctx.caster, "r") else nil
		return if p then CFrame.new(p) else nil
	end
	SgKit.gather(
		follow,
		"spark",
		WIND,
		2.4,
		28,
		ctx.seconds,
		{ size = { 0.18, 0.05 }, parallel = true, simple = ctx.simple }
	)
	SgKit.gather(follow, "feather", FEATHER, 2.6, 6, ctx.seconds, {
		size = { 0.4, 0.2 },
		life = { 0.4, 0.5 },
		rot = { 0, 360 },
		emission = 0,
		simple = ctx.simple,
	})
end

pieces.sghFalconLift = function(ctx: Ctx)
	local caster = ctx.caster
	local arm = SgKit.point(caster, "r") or selfAt(ctx)
	if not arm then
		return
	end
	SgKit.core(arm, ctx.color:Lerp(WIND, 0.5), 2, 0.2, ctx.simple)
	ringAround(arm, UP, "smoke", WIND, 12, 9, {
		life = { 0.35, 0.5 },
		sizeSeq = NumberSequence.new({ kp(0, 0.6), kp(1, 1.6) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.5), kp(1, 1) }),
		emission = 0.4,
		simple = ctx.simple,
	})
	SgKit.spray(arm, "feather", FEATHER:Lerp(ctx.color, 0.3), 16, {
		spread = 70,
		speed = { 6, 12 },
		life = { 0.9, 1.4 },
		size = { 0.5, 0.45 },
		alpha = { 0, 1 },
		rot = { 0, 360 },
		rotSpeed = { -180, 180 },
		drag = 3,
		accel = Vector3.new(0, -3, 0),
		emission = 0,
		simple = ctx.simple,
	})
end

pieces.sghFalconWake = function(ctx: Ctx)
	local caster = ctx.caster
	if not caster then
		return
	end
	local centre = SgKit.centreOf(caster)
	for i = 1, if ctx.simple then 1 else 2 do
		SgKit.ribbon(SgKit.helix(centre, 1.2, 2.6, 0.5, 7, 1.5, i * math.pi), 0.8, WIND:Lerp(ctx.color, 0.3), {
			width = 0.35,
			life = 0.4,
			key = "trailStreak",
			ease = Enum.EasingStyle.Quad,
			simple = ctx.simple,
		})
	end
	local at = selfAt(ctx)
	if at then
		SgKit.after(0.3, function()
			SgKit.spray(at + Vector3.new(0, 5, 0), "feather", FEATHER, 10, {
				area = Vector3.new(4, 1, 4),
				speed = { 0.5, 1.5 },
				life = { 1.4, 2 },
				size = { 0.4, 0.4 },
				alpha = { 0, 1 },
				rot = { 0, 360 },
				rotSpeed = { -90, 90 },
				accel = Vector3.new(0, -2.5, 0),
				drag = 1.5,
				emission = 0,
				simple = ctx.simple,
			})
		end)
	end
end

-- Hunter's Mark -------------------------------------------------------------------------------------------------------
-- A reticle of light: a red ring closes round the prey's feet over the hunter's rune, a red flash on it and a star
-- that hangs over its head; red motes sink round it.

pieces.sghMarkFlash = function(ctx: Ctx)
	local target = ctx.target
	local at = if target and target.Parent then SgKit.centre(target) else ctx.at
	if not at then
		return
	end
	SgKit.core(at, ctx.color, 2.6, 0.2, ctx.simple)
	star(at, "star", WHITE:Lerp(ctx.color, 0.4), 3, 0.14, ctx.simple)
	-- red glints thrown out round the prey as the mark takes
	SgKit.spray(at, "spark", ctx.color:Lerp(WHITE, 0.25), 14, {
		shape = "sphere",
		area = Vector3.new(1.2, 1.2, 1.2),
		speed = { 6, 12 },
		life = { 0.2, 0.35 },
		size = { 0.25, 0 },
		parallel = true,
		drag = 4,
		simple = ctx.simple,
	})
	light(ctx, at, ctx.color, 10, 2.5, 0.15)
end

pieces.sghMarkReticle = function(ctx: Ctx)
	local target = ctx.target
	local fixed = ctx.at
	local function feet(): Vector3?
		if target and target.Parent then
			return SgKit.centre(target)
		end
		return fixed
	end
	local at = feet()
	if not at then
		return
	end
	SgKit.disc(at, "ring", 2.2, ctx.color, { seconds = 2.2, from = 2.2, grow = 0.25, alpha = 0.15, follow = feet })
	SgKit.disc(
		at,
		"runeHunter",
		2.6,
		ctx.color,
		{ seconds = 2.2, from = 0.4, grow = 0.3, alpha = 0.35, spin = -1, follow = feet }
	)
	if target then
		SgKit.stream(modelFollow(target, 3.4), "star", ctx.color:Lerp(WHITE, 0.3), 6, 2.2, {
			speed = { 0, 0 },
			life = { 0.35, 0.4 },
			sizeSeq = NumberSequence.new({ kp(0, 0.4), kp(0.4, 1), kp(1, 0.6) }),
			alpha = { 0.1, 1 },
			rot = { 0, 360 },
			locked = true,
			simple = ctx.simple,
		})
	end
end

pieces.sghMarkMotes = function(ctx: Ctx)
	local prey = preyOf(ctx)
	if not prey then
		return
	end
	SgKit.stream(pointFollow(prey, 2), "spark", ctx.color, 20, 1.6, {
		area = Vector3.new(3, 1, 3),
		speed = { 0.5, 1.5 },
		life = { 0.6, 0.9 },
		size = { 0.2, 0 },
		accel = Vector3.new(0, -4, 0),
		simple = ctx.simple,
	})
end

-- The Drive -----------------------------------------------------------------------------------------------------------
-- Streaks shot up in a sweeping arc; the arrows bite the rim in order, flashing round it, and a wall of dust and
-- leaves runs round the edge, a dusty ring left on it.

pieces.sghDriveLoose = function(ctx: Ctx)
	skyLoose(ctx, 8, math.rad(100))
end

pieces.sghDriveFlashes = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = math.max(2, ctx.radius)
	local n = if ctx.simple then 4 else 8
	for i = 1, n do
		SgKit.after(RAIN_FALL + (i - 1) * 0.05, function()
			local a = (i / n) * math.pi * 2
			local spot = SgKit.ground(at + Vector3.new(math.cos(a) * r, 0, math.sin(a) * r)) + Vector3.new(0, 0.6, 0)
			star(spot, "hitStar", WHITE:Lerp(ctx.color, 0.3), 2, 0.1, ctx.simple)
		end)
	end
	SgKit.after(RAIN_FALL, function()
		light(ctx, SgKit.ground(at) + Vector3.new(0, 2, 0), ctx.color, r * 1.5, 2, 0.3)
	end)
end

pieces.sghDriveWall = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = math.max(2, ctx.radius)
	local g = SgKit.ground(at)
	SgKit.disc(at, "dustRing", r, DUST, { seconds = 1.4, from = 1.1, grow = 0.3, alpha = 0.3 })
	SgKit.after(RAIN_FALL, function()
		for i = 1, if ctx.simple then 1 else 2 do
			local phase = (i - 1) * math.pi
			SgKit.ribbon(
				function(u: number): Vector3?
					local a = phase + u * math.pi
					return g + Vector3.new(math.cos(a) * r, 0.6, math.sin(a) * r)
				end,
				0.45,
				DUST,
				{
					width = 0.8,
					life = 0.4,
					key = "trailSoft",
					emit = "smoke",
					rate = 40,
					emitOpts = {
						spread = 30,
						speed = { 1, 3 },
						life = { 0.6, 1 },
						sizeSeq = NumberSequence.new({ kp(0, 1), kp(1, 2.4) }),
						alphaSeq = NumberSequence.new({ kp(0, 0.4), kp(1, 1) }),
						emission = 0,
					},
					simple = ctx.simple,
				}
			)
		end
		leaves(g + Vector3.new(0, 0.5, 0), 20, 8, ctx.simple, {
			area = Vector3.new(r * 2, 0.2, r * 2),
			spread = 40,
		})
	end)
end

-- Pinning Shot --------------------------------------------------------------------------------------------------------
-- A low streak with a downward gust; stakes of light drive into the ground round the prey's feet with a flash there,
-- a binding ring tightens and leaves are pressed flat.

pieces.sghPinRelease = function(ctx: Ctx)
	local from = ctx.at
	if not from then
		return
	end
	shotStreak(ctx, ctx.color:Lerp(WIND, 0.5), 0.35, "trailStreak")
	SgKit.spray(from, "spark", WIND, 10, {
		dir = Vector3.new(0, -1, 0) + SgKit.facing(ctx.caster),
		spread = 25,
		speed = { 8, 14 },
		life = { 0.12, 0.25 },
		size = { 0.25, 0 },
		parallel = true,
		simple = ctx.simple,
	})
end

local function feetOf(ctx: Ctx): Vector3?
	local target = ctx.target
	local at = if target and target.Parent then SgKit.centre(target) else ctx.at
	return if at then SgKit.ground(at) else nil
end

pieces.sghPinFlash = function(ctx: Ctx)
	local feet = feetOf(ctx)
	local at = ctx.at
	if not feet or not at then
		return
	end
	star(at, "hitStar", WHITE:Lerp(ctx.color, 0.3), 2.4, 0.1, ctx.simple)
	SgKit.core(feet + Vector3.new(0, 0.5, 0), ctx.color, 2.4, 0.22, ctx.simple)
	light(ctx, feet + Vector3.new(0, 1, 0), ctx.color, 8, 2.5, 0.15)
end

pieces.sghPinStakes = function(ctx: Ctx)
	local feet = feetOf(ctx)
	if not feet then
		return
	end
	local g: Vector3 = feet
	local n = if ctx.simple then 2 else 4
	local turn = rng:NextNumber(0, math.pi * 2)
	for i = 1, n do
		local a = turn + (i / n) * math.pi * 2
		local out = Vector3.new(math.cos(a), 0, math.sin(a))
		SgKit.after((i - 1) * 0.05, function()
			local bottom = g + out * 1.3 + Vector3.new(0, 0.1, 0)
			local top = g + out * 2.4 + Vector3.new(0, 3.2, 0)
			SgKit.beam(top, bottom, "beamHoly", ctx.color:Lerp(WHITE, 0.4), {
				width = 0.4,
				width1 = 0.12,
				seconds = 1.4,
				hold = 0.6,
			})
		end)
	end
	SgKit.ring(g + Vector3.new(0, 0.3, 0), "spark", WHITE:Lerp(ctx.color, 0.4), 16, 7, {
		life = { 0.2, 0.35 },
		size = { 0.3, 0 },
		parallel = true,
		spread = 20,
		simple = ctx.simple,
	})
end

pieces.sghPinBind = function(ctx: Ctx)
	local feet = feetOf(ctx)
	if not feet then
		return
	end
	SgKit.disc(feet, "ring", 1.3, ctx.color, { seconds = 1.8, from = 1.8, grow = 0.3, alpha = 0.2, spin = 2 })
	leaves(feet + Vector3.new(0, 0.3, 0), 10, 4, ctx.simple, {
		area = Vector3.new(3, 0.1, 3),
		spread = 30,
		speed = { 0.5, 1.5 },
		accel = Vector3.new(0, -6, 0),
		life = { 0.8, 1.2 },
	})
end

-- Wind Step -----------------------------------------------------------------------------------------------------------
-- A pale push-off at the feet throws a ring of wind over the ground, three gust ribbons sweep round the hunter and a
-- trail of wind motes and leaves follows the feet a moment.

pieces.sghWindPush = function(ctx: Ctx)
	local caster = ctx.caster
	local feet = SgKit.point(caster, "feet") or ctx.at
	if not feet then
		return
	end
	SgKit.core(feet + Vector3.new(0, 0.6, 0), ctx.color, 2, 0.18, ctx.simple)
	SgKit.ring(feet + Vector3.new(0, 0.3, 0), "spark", WIND, 22, 14, {
		life = { 0.2, 0.35 },
		size = { 0.35, 0 },
		parallel = true,
		spread = 6,
		simple = ctx.simple,
	})
end

pieces.sghWindGust = function(ctx: Ctx)
	local caster = ctx.caster
	if not caster then
		return
	end
	local centre = SgKit.centreOf(caster)
	local tone = ctx.color:Lerp(WIND, 0.4)
	for i = 1, if ctx.simple then 1 else 3 do
		SgKit.ribbon(SgKit.helix(centre, 2.6, 1.4, -1.8 + i * 0.6, -0.6 + i * 0.6, 0.8, i * 2.1), 0.5, tone, {
			width = 0.45,
			life = 0.35,
			key = "trailStreak",
			ease = Enum.EasingStyle.Quad,
			simple = ctx.simple,
		})
	end
	-- Studio sweep 2026-12-09 (too faint): streaks of wind rush past the body from ahead to behind (the speed the step
	-- gives) and a whirl of wind turns under the feet
	local here = centre()
	if not here then
		return
	end
	local look = SgKit.facing(caster)
	local side = look:Cross(UP)
	-- (Studio review 2026-12-09, round 2: "only a tiny pale whirl at the feet": more, wider, longer streaks over half a
	-- second, a bigger and stronger whirl in the wind's green)
	local strong = ctx.color:Lerp(LEAF, 0.25)
	local lines = if ctx.simple then 3 else 7
	-- (round 3: "no wind streaks seen" on the light stage: the first streak at once, wider, a body of green under the
	-- added light so they read on light ground and snow too)
	local deep = ctx.color:Lerp(LEAF, 0.45)
	-- (Studio round 10: "flat horizontal bars of equal length, read as stacked planks") every streak its own height,
	-- length, width and pace, bowing out round the body like air parting, rising or sinking a little as it goes
	local heights = { -1.3, 1.2, -0.4, 0.6, -0.9, 1.6, 0.1 }
	local delay = 0
	for i = 1, lines do
		local sign = if i % 2 == 1 then 1 else -1
		local h = heights[i] + rng:NextNumber(-0.2, 0.2)
		local reach = rng:NextNumber(1.1, 1.9)
		local length = rng:NextNumber(6, 11)
		local ahead = rng:NextNumber(3.5, 5.5)
		local bow = rng:NextNumber(0.4, 1.1)
		local rise = rng:NextNumber(-0.5, 0.7)
		local width = rng:NextNumber(0.45, 0.85)
		local pace = rng:NextNumber(0.2, 0.32)
		local function streak()
			local now = centre() or here
			local base = now + side * (sign * reach) + UP * h + look * ahead
			SgKit.ribbon(
				function(u: number): Vector3?
					return base - look * (length * u) + side * (sign * bow * math.sin(math.pi * u)) + UP * (rise * u)
				end,
				pace,
				deep,
				{
					width = width,
					life = pace + 0.12,
					key = "trailStreak",
					to = strong,
					emission = 0.45,
					white = 0.3,
					simple = ctx.simple,
				}
			)
		end
		if i == 1 then
			streak()
		else
			SgKit.after(delay, streak)
		end
		delay += rng:NextNumber(0.03, 0.08)
	end
	local feet = SgKit.point(caster, "feet")
	if feet then
		SgKit.disc(feet, "swirl", 3.2, deep, {
			seconds = 0.9,
			from = 0.4,
			grow = 0.4,
			alpha = 0.1,
			spin = -9,
			follow = function(): Vector3?
				return SgKit.point(caster, "feet")
			end,
		})
	end
end

pieces.sghWindTrail = function(ctx: Ctx)
	local caster = ctx.caster
	if not caster then
		return
	end
	local feet = SgKit.follow(caster, "feet")
	SgKit.stream(feet, "spark", WIND, 36, 1.2, {
		area = Vector3.new(1.8, 0.5, 1.8),
		speed = { 0.5, 2.5 },
		life = { 0.35, 0.6 },
		size = { 0.3, 0 },
		accel = Vector3.new(0, 3, 0),
		simple = ctx.simple,
	})
	SgKit.stream(feet, "leaf", LEAF, 16, 1.2, {
		area = Vector3.new(1.8, 0.5, 1.8),
		spread = 50,
		speed = { 1, 3.5 },
		life = { 0.6, 1.1 },
		size = { 0.45, 0.35 },
		rot = { 0, 360 },
		rotSpeed = { -260, 260 },
		accel = Vector3.new(0, -3, 0),
		emission = 0,
		simple = ctx.simple,
	})
end

-- Heavy Bolt ----------------------------------------------------------------------------------------------------------
-- A braced stance raising dust, iron glints sliding off the crossbow; a smoky recoil and a dark heavy streak; a dull
-- heavy thud with a shock ring, rock debris and a dust crater.

pieces.sghHeavyBrace = function(ctx: Ctx)
	local feet = SgKit.point(ctx.caster, "feet")
	if feet then
		SgKit.dustRing(feet, 1.8, DUST, 10, ctx.simple)
	end
	SgKit.stream(handFollow(ctx), "spark", IRON:Lerp(WHITE, 0.4), 16, ctx.seconds, {
		speed = { 1, 3 },
		life = { 0.15, 0.3 },
		size = { 0.15, 0 },
		accel = Vector3.new(0, -20, 0),
		simple = ctx.simple,
	})
end

pieces.sghHeavyRecoil = function(ctx: Ctx)
	local from, aim = ctx.at, aimNow(ctx)
	if not from or not aim then
		return
	end
	local dir = unitOr(aim - from, SgKit.facing(ctx.caster))
	puff(from + dir * 0.8, IRON, 8, 1.3, {
		dir = dir,
		spread = 25,
		speed = { 4, 9 },
		life = { 0.5, 0.8 },
		simple = ctx.simple,
	})
	SgKit.sparks(from, Color3.fromHex("#FFB060"), 10, 22, { dir = dir, spread = 20, simple = ctx.simple })
	shotStreak(ctx, ctx.color:Lerp(IRON, 0.5), 0.6, "trailStreak")
end

pieces.sghHeavyThud = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local warm = Color3.fromHex("#FFD9A0")
	star(at, "hitStar", warm, 4.4, 0.14, ctx.simple)
	SgKit.core(at, ctx.color:Lerp(warm, 0.5), 3, 0.25, ctx.simple)
	ringAround(at, blowDir(ctx), "smoke", DUST, 12, 10, {
		life = { 0.35, 0.5 },
		sizeSeq = NumberSequence.new({ kp(0, 0.8), kp(1, 1.8) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.4), kp(1, 1) }),
		emission = 0,
		simple = ctx.simple,
	})
	light(ctx, at, warm, 12, 3, 0.15)
	-- (owner 2026-12-08, "few particles": the heaviest Hunter shot hits like a ram) a dull shock ring snapping out round
	-- the hit and the ground cracked under it
	if not ctx.simple then
		SgKit.spray(at, "ring", DUST:Lerp(warm, 0.4), 1, {
			exact = true,
			speed = { 0, 0 },
			life = { 0.28, 0.3 },
			sizeSeq = NumberSequence.new({ kp(0, 1), kp(1, 9) }),
			alphaSeq = NumberSequence.new({ kp(0, 0.2), kp(1, 1) }),
			emission = 0.4,
		})
	end
	SgKit.disc(
		SgKit.ground(at),
		"cracks",
		2.2,
		BARK:Lerp(IRON, 0.2),
		{ seconds = 1.4, from = 0.5, grow = 0.08, alpha = 0.15 }
	)
end

pieces.sghHeavyDebris = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.spray(at, "debris", BARK:Lerp(IRON, 0.3), 16, {
		dir = UP - blowDir(ctx) * 0.5,
		spread = 60,
		speed = { 8, 16 },
		life = { 0.6, 1 },
		size = { 0.45, 0.3 },
		rot = { 0, 360 },
		rotSpeed = { -360, 360 },
		accel = Vector3.new(0, -50, 0),
		drag = 0.5,
		emission = 0,
		simple = ctx.simple,
	})
	SgKit.dustRing(g, 2.4, DUST, 14, ctx.simple)
	SgKit.disc(g, "dustRing", 1.8, BARK, { seconds = 1.4, from = 0.4, grow = 0.15, alpha = 0.2 })
end

-- Net Shot ------------------------------------------------------------------------------------------------------------
-- A thunk and a puff at the crossbow; glinting strands spread out over the circle as they drop to the ground and lie a
-- moment, a puff of dust and fibres where it lands.

pieces.sghNetThunk = function(ctx: Ctx)
	local from = ctx.at
	if not from then
		return
	end
	local aim = ctx.aim or from
	local dir = unitOr(aim - from, SgKit.facing(ctx.caster))
	puff(from, IRON, 5, 1, { dir = dir + UP * 0.6, spread = 25, speed = { 3, 6 }, simple = ctx.simple })
	SgKit.ribbon(
		SgKit.arc(from, aim, 3),
		0.25,
		ROPE,
		{ width = 0.3, life = 0.3, key = "trailSoft", simple = ctx.simple }
	)
end

local NET_DROP = 0.25

pieces.sghNetMesh = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local base = SgKit.ground(at) + Vector3.new(0, 0.2, 0)
	local r = math.max(2, ctx.radius)
	local k = 0
	SgKit.over(NET_DROP, function(u: number)
		k = 1 - (1 - u) * (1 - u)
		return true
	end)
	local strands = if ctx.simple then 2 else 3
	local yaw = rng:NextNumber(0, math.pi)
	for axis = 0, 1 do
		local turn = CFrame.Angles(0, yaw + axis * math.pi / 2, 0)
		local across = turn:VectorToWorldSpace(Vector3.xAxis)
		local along = turn:VectorToWorldSpace(Vector3.zAxis)
		for i = 1, strands do
			local share = (i - 0.5) / strands * 2 - 1
			local half = math.sqrt(math.max(0.05, 1 - share * share))
			SgKit.beam(base, base + along, "trailStreak", ROPE, {
				width = 0.22,
				seconds = 1.5,
				hold = 0.7,
				alpha = 0.15,
				brightness = 1,
				follow = function(): (Vector3?, Vector3?)
					local spread = r * (0.25 + 0.75 * k)
					local height = 4 * (1 - k)
					local mid = base + across * share * spread + Vector3.new(0, height, 0)
					return mid - along * half * spread, mid + along * half * spread
				end,
			})
		end
	end
end

pieces.sghNetCore = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at) + Vector3.new(0, 0.6, 0)
	SgKit.after(NET_DROP, function()
		star(g, "star", WHITE:Lerp(ROPE, 0.3), 2.6, 0.12, ctx.simple)
		SgKit.spray(g, "glow", ROPE, 2, {
			exact = true,
			speed = { 0, 0 },
			life = { 0.2, 0.3 },
			size = { 2, 4 },
			alpha = { 0.5, 1 },
			simple = ctx.simple,
		})
	end)
end

pieces.sghNetLand = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local r = math.max(2, ctx.radius)
	SgKit.after(NET_DROP, function()
		SgKit.dustRing(g, r * 0.8, DUST, 14, ctx.simple)
		SgKit.spray(g + Vector3.new(0, 0.4, 0), "spark", ROPE, 14, {
			area = Vector3.new(r * 1.4, 0.2, r * 1.4),
			spread = 40,
			speed = { 2, 5 },
			life = { 0.4, 0.7 },
			size = { 0.15, 0 },
			parallel = true,
			accel = Vector3.new(0, -10, 0),
			emission = 0,
			simple = ctx.simple,
		})
	end)
end

-- Executioner's Bolt (deadlyBolt) -------------------------------------------------------------------------------------
-- Venom drips off the bolt while the hunter aims; a heavy green streak dripping venom; a big crown splash of venom
-- with a pool on the ground, toxic fumes rising a while.

pieces.sghDeadlyCoat = function(ctx: Ctx)
	local follow = handFollow(ctx)
	SgKit.stream(follow, "poisonBubble", VENOM, 18, ctx.seconds, {
		speed = { 0, 0.5 },
		life = { 0.4, 0.6 },
		size = { 0.2, 0.3 },
		accel = Vector3.new(0, -16, 0),
		simple = ctx.simple,
	})
	SgKit.gather(follow, "glow", ctx.color, 2, 20, ctx.seconds, { size = { 0.3, 0.1 }, simple = ctx.simple })
end

pieces.sghDeadlyRelease = function(ctx: Ctx)
	local from = ctx.at
	if not from then
		return
	end
	shotStreak(ctx, ctx.color:Lerp(IRON, 0.3), 0.6, "trailStreak", "poisonBubble", {
		speed = { 0, 1 },
		life = { 0.4, 0.6 },
		size = { 0.3, 0.15 },
		accel = Vector3.new(0, -16, 0),
	})
	puff(from, ctx.color, 5, 1, { speed = { 2, 5 }, emission = 0.3, simple = ctx.simple })
end

pieces.sghDeadlyBurst = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	SgKit.core(at, ctx.color:Lerp(VENOM, 0.4), 3.6, 0.25, ctx.simple)
	SgKit.spray(at, "rays", VENOM, 1, {
		exact = true,
		speed = { 0, 0 },
		life = { 0.3, 0.3 },
		sizeSeq = NumberSequence.new({ kp(0, 2), kp(0.3, 5.5), kp(1, 6) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.15), kp(1, 1) }),
		rot = { 0, 360 },
		simple = ctx.simple,
	})
	light(ctx, at, ctx.color, 14, 3, 0.2)
end

pieces.sghDeadlySplash = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	-- a crown of venom: drops thrown up and out in a ring that falls back
	ringAround(at, UP, "poisonBubble", VENOM, 30, 12, {
		spread = 35,
		life = { 0.6, 0.9 },
		size = { 0.6, 0.3 },
		accel = Vector3.new(0, -30, 0),
		drag = 0.6,
		simple = ctx.simple,
	})
	SgKit.spray(at, "poisonBubble", ctx.color, 16, {
		spread = 25,
		speed = { 12, 20 },
		life = { 0.5, 0.8 },
		size = { 0.5, 0.2 },
		accel = Vector3.new(0, -40, 0),
		simple = ctx.simple,
	})
	SgKit.disc(g, "swirl", 2.6, ctx.color, { seconds = 2, from = 0.2, grow = 0.2, alpha = 0.3, spin = -0.8 })
end

pieces.sghDeadlyFumes = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at) + Vector3.new(0, 0.5, 0)
	SgKit.stream(SgKit.fixedFrame(g), "smoke", ctx.color, 10, 1.8, {
		area = Vector3.new(2.4, 0.3, 2.4),
		spread = 15,
		speed = { 2, 4 },
		life = { 1, 1.5 },
		sizeSeq = NumberSequence.new({ kp(0, 1), kp(1, 2.6) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.5), kp(0.5, 0.65), kp(1, 1) }),
		rot = { 0, 360 },
		rotSpeed = { -30, 30 },
		emission = 0.35,
		simple = ctx.simple,
	})
	SgKit.stream(SgKit.fixedFrame(g), "poisonBubble", VENOM, 14, 1.8, {
		area = Vector3.new(2.4, 0.3, 2.4),
		spread = 20,
		speed = { 1, 2.5 },
		life = { 0.5, 0.8 },
		size = { 0.25, 0.4 },
		simple = ctx.simple,
	})
end

-- Falcon strikes ------------------------------------------------------------------------------------------------------
-- The falcon's strikes (falconStrike / falconDive, SkillVfx extras; the bird itself is Vfx/Library.falcon, a bird of
-- light): a gust snaps round the prey, three claw streaks rake across it on the hunter's side, feathers burst off and
-- drift down; a dive adds the streak of the stoop from above, a gust ring and dust over the ground.

-- The prey's chest (a strike's point), else the event's point.
local function preyAt(ctx: Ctx): Vector3?
	local target = ctx.target
	if target and target.Parent then
		return SgKit.centre(target) + Vector3.new(0, 0.6, 0)
	end
	return ctx.at
end

pieces.sghFalconStrike = function(ctx: Ctx)
	local at = preyAt(ctx)
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	SgKit.core(at, color:Lerp(WIND, 0.5), 1.6, 0.14, s)
	local dir = blowDir(ctx)
	local right = unitOr(dir:Cross(UP), Vector3.xAxis)
	local rake = right * 0.9 - UP * 1.1
	local across = (right + UP).Unit
	for i = -1, 1 do
		local off = across * (i * 0.32) - dir * 0.6
		SgKit.beam(at - rake * 0.5 + off, at + rake * 0.5 + off, "trailStreak", WHITE:Lerp(color, 0.35), {
			width = 0.45,
			width1 = 0.15,
			seconds = 0.24,
			hold = 0.25,
		})
	end
	SgKit.spray(at, "feather", FEATHER:Lerp(color, 0.25), 9, {
		speed = { 4, 8 },
		life = { 0.9, 1.4 },
		size = { 0.45, 0.4 },
		alpha = { 0, 1 },
		rot = { 0, 360 },
		rotSpeed = { -200, 200 },
		drag = 3,
		accel = Vector3.new(0, -4, 0),
		emission = 0,
		simple = s,
	})
	SgKit.sparks(at, WHITE:Lerp(color, 0.5), 8, 14, { simple = s })
	ringAround(at, dir, "smoke", WIND, 8, 7, {
		life = { 0.25, 0.35 },
		sizeSeq = NumberSequence.new({ kp(0, 0.4), kp(1, 1.2) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.55), kp(1, 1) }),
		emission = 0.4,
		simple = s,
	})
end

pieces.sghFalconDive = function(ctx: Ctx)
	local at = preyAt(ctx)
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local g = SgKit.ground(at)
	SgKit.beam(at + Vector3.new(0, 8, 0), at, "trailStreak", WIND:Lerp(color, 0.4), {
		width = 0.7,
		width1 = 0.25,
		seconds = 0.2,
		hold = 0.2,
	})
	SgKit.dustRing(g, 3, DUST, 12, s)
	SgKit.disc(g, "ring", 3.2, WIND:Lerp(color, 0.3), { seconds = 0.4, from = 0.2, grow = 0.7, alpha = 0.35 })
end

return {
	pieces = pieces,
}
