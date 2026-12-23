--!strict
-- Skill signatures (owner 2026-12-08: "w umiejętnościach zrobione są na jedno kopyto, wszystko podobne, mało
-- particlow ... nie kwadraty pobugowane"): the building blocks of the `sg` pieces (Vfx/SgWarrior, SgCleric, SgHunter,
-- SgMage, registered through Vfx/LmPieces, described in Data/SgVfxPieces). Everything here is textured particles,
-- textured beams, trails on invisible carriers and glowing ground images: no visible neon blocks. Emitters use the
-- ParticleEmitter shapes (a sphere's surface converging on a hand, a flat ring thrown out over the ground, a column),
-- continuous streams that follow a hand, a weapon's tip or a path, and one-shot sprays. Every holder comes from
-- Vfx/Pool (the device limits) and is put back clean (rate, shape and lock reset), every animation runs on the effect
-- clock (AnimLab freezes it), counts scale with the graphics level and halve far away (`simple`).
--   spray     one burst of a texture at a point (or a frame: `dir` aims it), every particle property in the options
--   ring      a flat ring thrown out over the ground (smoke, dust, sparks, frost): one emitter turned in yaw steps
--   brush     one emitter held for `seconds` that dabs particles at any frame when asked (a ring of flames, a strip)
--   stream    particles poured for `seconds` at a point that moves (a hand, a weapon's tip, a path); returns stop
--   gather    motes converging from a sphere's surface on a moving point (a spell gathering); returns stop
--   ribbon    a glowing trail drawn by an invisible carrier moving along a path (spirals, arcs, comets)
--   beam      a textured beam a -> b (curves, scroll, widths), faded in and out
--   bolt      jagged lightning of textured beams with forks and a glow at both ends
--   disc      a glowing ground image (magic circle, rune, ring) that grows, turns and fades
--   flash     a short PointLight within the device's light budget
-- Paths: helix (round a moving centre), arc (a lob from a to b), line. Points of a model: hand, tip, root, feet, head.
-- In the skill window's preview (a ViewportFrame draws no particles, beams or trails) particles, beams and ribbons
-- are 2D sprites with the same textures over the viewport and ground images are decals (Vfx/ViewportFx, 2026-12-09);
-- without a texture a layer falls back to one soft shape of plain parts (`preview`).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Clock = require(script.Parent.Clock)
local GraphicsLevel = require(ReplicatedStorage.Shared.Logic.GraphicsLevel)
local Library = require(script.Parent.Library)
local Pool = require(script.Parent.Pool)
local State = require(script.Parent.Parent.UI.State)
local Textures = require(script.Parent.Textures)
local ViewportFx = require(script.Parent.ViewportFx)

local kit = Library.kit
local kp = kit.kp
local tween = kit.tween

local SgKit = {}

-- kit.animate with a clean-up: a step that errors is reported once and `cleanup` puts its holders back (a stream that
-- kept pouring or a carrier left in the world would otherwise stay for good).
local function animate(step: (now: number) -> boolean, cleanup: () -> ())
	kit.animate(function(now: number): boolean
		local ok, finished = pcall(step, now)
		if not ok then
			warn(`[Vfx.SgKit] {tostring(finished)}`)
			pcall(cleanup)
			return true
		end
		return finished == true
	end)
end

local rng = Random.new()
SgKit.rng = rng
SgKit.WHITE = Color3.new(1, 1, 1)
SgKit.BLACK = Color3.new(0, 0, 0)

-- (Studio round 13) a red lightened toward white is pink: lighten() brightens a red toward warm gold (Vfx/Library)
SgKit.isRed = Library.isRed
SgKit.lighten = Library.lighten
SgKit.kp = kp
SgKit.tween = tween
SgKit.kit = kit

export type Point = Vector3 | CFrame
export type Follow = () -> CFrame?

-- Options of one emitter use. Numbers in studs and seconds; {min, max} pairs.
export type EmitOpts = {
	simple: boolean?,
	speed: { number }?, -- {min, max}, default {2, 6}
	life: { number }?, -- {min, max}, default {0.4, 0.8}
	size: { number }?, -- {start, end} (or a sizeSeq), default {0.6, 0}
	sizeSeq: NumberSequence?,
	alpha: { number }?, -- {start, end} transparency, default {0.05, 1}
	alphaSeq: NumberSequence?,
	to: Color3?, -- colour at the end of life
	colorSeq: ColorSequence?,
	spread: number?, -- degrees both ways (default 180)
	spreadXY: Vector2?, -- the two spread angles apart
	dir: Vector3?, -- the emit direction (the frame looks along it, emission Front)
	normal: Enum.NormalId?, -- emission direction on the frame (default Top, Front when `dir` is given)
	accel: Vector3?,
	drag: number?,
	area: Vector3?, -- the box particles start in (Box shape)
	shape: string?, -- "box" | "sphere" | "cylinder" | "disc"
	surface: boolean?, -- start on the shape's surface instead of its volume
	inward: boolean?, -- move towards the shape's centre (gathering)
	both: boolean?, -- in and out
	parallel: boolean?, -- particles face their flight (streaks)
	squash: number?,
	rot: { number }?, -- {min, max} start rotation (degrees)
	rotSpeed: { number }?, -- {min, max} degrees/s
	emission: number?, -- LightEmission override (0 = lit like smoke)
	brightness: number?,
	zOffset: number?,
	locked: boolean?, -- particles move with the holder (an aura on a hand)
	inherit: number?, -- VelocityInheritance
	exact: boolean?, -- the count as given (no level scaling)
	-- a horizontal fan of this many degrees each side of the frame's look (rings: 180): the one emitter is turned in
	-- yaw steps between Emits (particles keep the direction they left with), so the fan lies flat whatever the
	-- engine's spread axes are; `spread` is then the small symmetric spread of each step
	yawSpread: number?,
}

-- Parts of a piece at this graphics level: `n` on high, x0.7 medium, x1/3 low; the simple version (far away, or any
-- effect on low) at most half. (2026-12-09, Studio round 9: the review account plays on low, where `simple` halved the
-- low level's third again, a sixth of every piece's particles)
function SgKit.amount(n: number, simple: boolean?): number
	local level = GraphicsLevel.get(State.Get({ "account", "settings", "quality" }))
	local share = if simple then math.min(level.particles, 0.5) else level.particles
	return math.max(1, math.floor(n * share + 0.5))
end

function SgKit.low(): boolean
	return kit.lowQuality()
end

local function pair(v: { number }?, a: number, b: number): (number, number)
	if v then
		return v[1] or a, v[2] or v[1] or b
	end
	return a, b
end

local SHAPES = {
	box = Enum.ParticleEmitterShape.Box,
	sphere = Enum.ParticleEmitterShape.Sphere,
	cylinder = Enum.ParticleEmitterShape.Cylinder,
	disc = Enum.ParticleEmitterShape.Disc,
} :: { [string]: Enum.ParticleEmitterShape }

-- Puts a pooled emitter back the way every other user of the pool expects it (Rate 0, a box, not locked).
local function restore(e: ParticleEmitter)
	e.Rate = 0
	e.Shape = Enum.ParticleEmitterShape.Box
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	e.ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward
	e.ShapePartial = 1
	e.LockedToPart = false
	e.VelocityInheritance = 0
	e.Enabled = true
end

-- Every property of one use from the options (the texture and its flipbook come from Vfx/Textures).
local function dress(holder: BasePart, e: ParticleEmitter, key: string, color: Color3, o: EmitOpts)
	local lifeMin, lifeMax = pair(o.life, 0.4, 0.8)
	local speedMin, speedMax = pair(o.speed, 2, 6)
	local size0, size1 = pair(o.size, 0.6, 0)
	local a0, a1 = pair(o.alpha, 0.05, 1)
	holder.Size = o.area or Vector3.new(0.2, 0.2, 0.2)
	e.Color = o.colorSeq or ColorSequence.new(color, o.to or color)
	e.Lifetime = NumberRange.new(lifeMin, lifeMax)
	e.Speed = NumberRange.new(speedMin, speedMax)
	local spread = o.spread or 180
	e.SpreadAngle = o.spreadXY or Vector2.new(spread, spread)
	e.Acceleration = o.accel or Vector3.zero
	e.Drag = o.drag or 0
	e.Size = o.sizeSeq or NumberSequence.new({ kp(0, size0), kp(1, size1) })
	e.Transparency = o.alphaSeq or NumberSequence.new({ kp(0, a0), kp(1, a1) })
	e.EmissionDirection = o.normal or (if o.dir then Enum.NormalId.Front else Enum.NormalId.Top)
	e.Orientation = if o.parallel
		then Enum.ParticleOrientation.VelocityParallel
		else Enum.ParticleOrientation.FacingCamera
	e.Squash = NumberSequence.new(o.squash or 0)
	local r0, r1 = pair(o.rot, 0, 0)
	e.Rotation = NumberRange.new(r0, r1)
	local s0, s1 = pair(o.rotSpeed, 0, 0)
	e.RotSpeed = NumberRange.new(s0, s1)
	e.ZOffset = o.zOffset or 0
	e.Brightness = o.brightness or 1
	e.LockedToPart = o.locked == true
	e.VelocityInheritance = o.inherit or 0
	e.Shape = SHAPES[o.shape or "box"] or Enum.ParticleEmitterShape.Box
	e.ShapeStyle = if o.surface then Enum.ParticleEmitterShapeStyle.Surface else Enum.ParticleEmitterShapeStyle.Volume
	e.ShapeInOut = if o.inward
		then Enum.ParticleEmitterShapeInOut.Inward
		elseif o.both then Enum.ParticleEmitterShapeInOut.InAndOut
		else Enum.ParticleEmitterShapeInOut.Outward
	e.ShapePartial = 1
	e.TimeScale = if Clock.frozen() then 0 else 1
	if not Textures.particle(e, key, o.emission) then
		Textures.plainParticle(e)
		e.LightEmission = o.emission or 0.8
	end
	if o.emission ~= nil then
		e.LightEmission = o.emission
		e.LightInfluence = if o.emission > 0 then 0 else 1
	end
end

local function frameOf(at: Point, dir: Vector3?): CFrame
	if typeof(at) == "CFrame" then
		return at
	end
	if dir and dir.Magnitude > 1e-3 then
		return kit.facingFrame(at, dir)
	end
	return CFrame.new(at)
end

-- A pooled emitter holder of `key` (nil past the device's limit: the layer is skipped).
local function take(key: string): (BasePart?, ParticleEmitter?)
	local holder = Pool.holder("emitter", key)
	if not holder then
		return nil, nil
	end
	local e = Pool.child(holder)
	if not e or not e:IsA("ParticleEmitter") then
		Pool.releaseHolder(holder)
		return nil, nil
	end
	return holder, e
end

local function giveBack(holder: BasePart, e: ParticleEmitter, after: number)
	Clock.after(after, function()
		restore(e)
		Pool.releaseHolder(holder)
	end)
end

-- Skill window preview (Pool.inViewport): a ViewportFrame draws no particles, beams or trails, so there every layer
-- becomes one soft shape of plain pooled parts (what the old pieces drew), enough to read the skill's colour, place and
-- size. Textures lit like the scene stay plastic, the glowing ones are neon.
local LIT = { smoke = true, dust = true, debris = true, leaf = true, feather = true } :: { [string]: boolean }

local function preview(): boolean
	return Pool.inViewport()
end
SgKit.preview = preview

local function firstSize(o: EmitOpts): number
	local seq = o.sizeSeq
	if seq then
		local most = 0
		for _, k in seq.Keypoints do
			most = math.max(most, k.Value)
		end
		return most
	end
	local size = o.size
	return if size then math.max(size[1] or 0, size[2] or 0) else 0.6
end

local function blob(at: Vector3, key: string, color: Color3, size: number, grow: number, seconds: number): BasePart
	local lit = LIT[key] == true
	local p = Pool.part(
		"Ball",
		color,
		Vector3.one * size,
		if lit then Enum.Material.SmoothPlastic else Enum.Material.Neon,
		if lit then 0.45 else 0.25
	)
	p.CFrame = CFrame.new(at)
	tween(p, seconds, { Size = Vector3.one * size * grow, Transparency = 1 })
	Pool.later(p, seconds + 0.05)
	return p
end

local function previewSpray(at: Point, key: string, color: Color3, o: EmitOpts)
	local frame = frameOf(at, o.dir)
	local _, lifeMax = pair(o.life, 0.4, 0.8)
	local _, speedMax = pair(o.speed, 2, 6)
	local size = math.clamp(firstSize(o) * 1.4, 0.3, 6)
	local seconds = math.clamp(lifeMax, 0.15, 0.7)
	-- a directed spray shows where it goes: the blob sits a little along its way
	local ahead = if o.dir then frame.LookVector * math.min(speedMax * seconds * 0.3, 4) else Vector3.zero
	blob(frame.Position + ahead, key, color, size, 1.8, seconds)
end

local function previewDisc(at: Vector3, color: Color3, from: number, to: number, seconds: number, alpha: number)
	local d0 = math.max(0.2, from * 2)
	local p = Pool.part("Cylinder", color, Vector3.new(0.12, d0, d0), Enum.Material.Neon, alpha)
	p.CFrame = CFrame.new(at) * CFrame.Angles(0, 0, math.pi / 2)
	local d1 = math.max(0.2, to * 2)
	tween(p, seconds, { Size = Vector3.new(0.12, d1, d1), Transparency = 1 })
	Pool.later(p, seconds + 0.05)
end

-- A part following `follow` for `seconds` (a stream or a gathering in the preview).
local function previewFollower(follow: Follow, key: string, color: Color3, size: number, seconds: number): () -> ()
	local first = follow()
	if not first then
		return function() end
	end
	local lit = LIT[key] == true
	local p = Pool.part(
		"Ball",
		color,
		Vector3.one * size,
		if lit then Enum.Material.SmoothPlastic else Enum.Material.Neon,
		if lit then 0.5 else 0.3
	)
	p.CFrame = first
	local started = Clock.now()
	local done = false
	local function stop()
		if done then
			return
		end
		done = true
		tween(p, 0.15, { Transparency = 1 })
		Pool.later(p, 0.2)
	end
	animate(function(now: number): boolean
		if done then
			return true
		end
		local frame = follow()
		if not frame or now - started >= seconds then
			stop()
			return true
		end
		p.CFrame = frame
		return false
	end, stop)
	return stop
end

-- One burst of `n` particles (before the level scaling) of texture `key` at `at`.
function SgKit.spray(at: Point, key: string, color: Color3, n: number, opts: EmitOpts?)
	local o: EmitOpts = opts or {}
	if preview() then
		local count = math.max(1, math.floor(if o.exact then n else SgKit.amount(n, o.simple)))
		if not ViewportFx.burst(frameOf(at, o.dir), key, color, count, o :: any) then
			previewSpray(at, key, color, o)
		end
		return
	end
	local holder, e = take(key)
	if not holder or not e then
		return
	end
	local base = frameOf(at, o.dir)
	holder.CFrame = base
	dress(holder, e, key, color, o)
	local count = math.max(1, math.floor(if o.exact then n else SgKit.amount(n, o.simple)))
	local yaw = o.yawSpread
	if yaw and yaw > 0 then
		local steps = math.clamp(math.ceil(yaw / 10), 2, 18)
		local step = (2 * yaw) / steps
		local s = o.spread or math.max(4, step * 0.5)
		e.SpreadAngle = Vector2.new(s, s)
		-- whole particles per step, the remainder spread over the first steps
		local per = count // steps
		local extra = count - per * steps
		local offset = rng:NextNumber(0, step)
		for i = 0, steps - 1 do
			local k = per + (if i < extra then 1 else 0)
			if k > 0 then
				holder.CFrame = base * CFrame.Angles(0, math.rad(-yaw + offset + step * i), 0)
				e:Emit(k)
			end
		end
	else
		e:Emit(count)
	end
	-- the shape only decides where particles start: the next user gets a plain box at once
	local _, lifeMax = pair(o.life, 0.4, 0.8)
	if not o.locked then
		e.Shape = Enum.ParticleEmitterShape.Box
		e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
		e.ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward
	end
	giveBack(holder, e, lifeMax + 0.1)
end

-- A flat ring thrown out over the ground at `at` (a level frame): smoke, dust, frost, sparks rolling outwards (yaw
-- steps of one emitter, EmitOpts.yawSpread). `spread` (default 6) lifts the ring off the plane a little.
function SgKit.ring(at: Vector3, key: string, color: Color3, n: number, speed: number, opts: EmitOpts?)
	local o: EmitOpts = table.clone(opts or {})
	o.dir = Vector3.new(0, 0, -1)
	o.yawSpread = 180
	o.spreadXY = nil
	o.spread = o.spread or 6
	o.speed = o.speed or { speed * 0.85, speed * 1.1 }
	o.drag = o.drag or 3
	if preview() and not ViewportFx.ready() then
		local _, lifeMax = pair(o.life, 0.4, 0.8)
		local reach = math.clamp(speed * lifeMax / (1 + (o.drag or 3) * lifeMax * 0.5), 1, 30)
		previewDisc(at, color, reach * 0.2, reach, math.clamp(lifeMax, 0.2, 0.8), if LIT[key] then 0.55 else 0.35)
		return
	end
	SgKit.spray(CFrame.new(at), key, color, n, o)
end

-- One emitter of `key` held for `seconds` (its particles' life included): `dab(frame, n)` emits exactly `n` particles at
-- a frame (as the yaw steps of `spray` do), so a whole ring of flames or a strip of frost costs one holder; `stop` takes
-- it back at once with everything it drew. Both do nothing past the device's limit or in the skill window's preview.
function SgKit.brush(
	key: string,
	color: Color3,
	seconds: number,
	opts: EmitOpts?
): ((frame: CFrame, n: number) -> (), () -> ())
	local holder: BasePart?, e: ParticleEmitter? = nil, nil
	if not preview() then
		holder, e = take(key)
	end
	if not holder or not e then
		return function() end, function() end
	end
	local h, em = holder, e
	dress(h, em, key, color, opts or {})
	local stopped = false
	local function stop()
		if stopped then
			return
		end
		stopped = true
		restore(em)
		Pool.releaseHolder(h)
	end
	Clock.after(seconds, stop)
	return function(frame: CFrame, n: number)
		if not stopped and n > 0 then
			h.CFrame = frame
			em:Emit(n)
		end
	end,
		stop
end

-- Particles poured at `rate` per second (before the level scaling) for `seconds` at the point `follow` returns (nil
-- stops it early). Returns stop.
function SgKit.stream(
	follow: Follow,
	key: string,
	color: Color3,
	rate: number,
	seconds: number,
	opts: EmitOpts?
): () -> ()
	local o: EmitOpts = opts or {}
	if preview() then
		local stop = ViewportFx.stream(follow, key, color, SgKit.amount(rate, o.simple), seconds, o :: any)
		if stop then
			return stop
		end
		return previewFollower(follow, key, color, math.clamp(firstSize(o) * 1.6, 0.3, 3), seconds)
	end
	local holder, e = take(key)
	local stopped = false
	if not holder or not e then
		return function() end
	end
	local first = follow()
	if not first then
		restore(e)
		Pool.releaseHolder(holder)
		return function() end
	end
	holder.CFrame = first
	dress(holder, e, key, color, o)
	e.Rate = SgKit.amount(rate, o.simple)
	local _, lifeMax = pair(o.life, 0.4, 0.8)
	local h, em = holder, e
	local function stop()
		if stopped then
			return
		end
		stopped = true
		em.Rate = 0
		giveBack(h, em, lifeMax + 0.1)
	end
	local started = Clock.now()
	animate(function(now: number): boolean
		if stopped then
			return true
		end
		local frame = follow()
		if not frame or now - started >= seconds then
			stop()
			return true
		end
		h.CFrame = frame
		return false
	end, stop)
	return stop
end

-- Motes converging on the moving point from a sphere of `radius` for `seconds` (a spell gathering in a hand).
function SgKit.gather(
	follow: Follow,
	key: string,
	color: Color3,
	radius: number,
	rate: number,
	seconds: number,
	opts: EmitOpts?
): () -> ()
	local o: EmitOpts = table.clone(opts or {})
	local life = o.life or { 0.35, 0.5 }
	o.life = life
	o.area = Vector3.one * radius * 2
	o.shape = "sphere"
	o.surface = true
	o.inward = true
	o.locked = if o.locked == nil then true else o.locked
	local travel = radius / ((life[1] + (life[2] or life[1])) / 2)
	o.speed = o.speed or { travel * 0.9, travel * 1.05 }
	o.size = o.size or { 0.25, 0.5 }
	o.alpha = o.alpha or { 0.6, 0 }
	return SgKit.stream(follow, key, color, rate, seconds, o)
end

-- Options of a ribbon: the trail's width, life and texture, and an optional emitter riding the carrier.
export type RibbonOpts = {
	width: number?,
	life: number?, -- the trail's lifetime (default 0.35)
	key: string?, -- trail texture (default trailSoft)
	ease: Enum.EasingStyle?, -- along the path (default linear)
	emit: string?, -- texture of particles the carrier drops
	rate: number?,
	emitOpts: EmitOpts?,
	simple: boolean?,
	to: Color3?, -- the trail's tail colour (default the colour)
	onEnd: ((at: Vector3) -> ())?,
	-- 2026-12-09 (Studio review, round 3: steel and wind streaks "whitish, barely seen" on a light floor): the trail's
	-- LightEmission (default 1, pure added light; lower keeps a body of colour over light ground and sky) and how far
	-- its head is lightened toward white (default 0.45)
	emission: number?,
	white: number?,
	-- 2026-12-09 (Studio round 11: a trail adds one point a frame, so Blade Whirl's sweep, a full turn in 0.28 s, drew a
	-- square at 15 fps and an octagon at 30) a fast curve drawn by this many beams along the path instead of trails,
	-- each bent like an arc of a circle (keep each under half a turn), smooth at any frame rate; `ease` is not used
	beams: number?,
	coreOnly: boolean?, -- only the crisp core (no halo)
	brightness: number?, -- beams only: the beams' Brightness (default 1.5; lower keeps a colour under bloom)
	-- 2026-12-09 (Studio round 12: "Cleave at 0.3 s: only the hit flash", its arc only began at the far edge at the hit,
	-- when the blade was already halfway across) seconds of the ribbon already drawn when it is called: the swing is
	-- caught up to the blade (beams only; the skills window draws it from the start)
	pre: number?,
}

-- (Studio review 2026-12-09, round 4: trailStreak is a few hairlines on a clear image, so a streak of it narrower than
-- about two studs vanished: Windstep's wind, Blade Whirl's sweeps, Heal's spirals) A trailStreak ribbon's body is the
-- soft trailSoft band; on a ribbon at least STREAK_LINES wide its hairlines run over the body as speed lines.
local STREAK_LINES = 1.2
-- (2026-12-09, after round 5: Wind Step's streaks still unseen, the fourth round running) trailSoft is a narrow
-- gaussian across the trail, its bright middle 0.4 of the width, so the 0.2-0.75 stud ribbons of the skills
-- showed a hairline at most. Every ribbon is a crisp untextured core (RIBBON_CORE of its width, kept between the two
-- limits; the look the lightning cores got in round 5) inside a soft trailSoft halo RIBBON_HALO times as wide (at most
-- RIBBON_HALO_MAX studs, never narrower than the ribbon).
local RIBBON_CORE = 0.7
local RIBBON_CORE_MIN = 0.14
local RIBBON_CORE_MAX = 0.6
local RIBBON_HALO = 2.5
local RIBBON_HALO_MAX = 2.4

local function trailOn(p: BasePart, color: Color3, o: RibbonOpts, lite: boolean): { Trail }
	local width = o.width or 0.6
	local function make(w: number, key: string?, head: Color3, alpha: NumberSequence, taper: number): Trail
		local a0 = Instance.new("Attachment")
		a0.Position = Vector3.new(0, w / 2, 0)
		a0.Parent = p
		local a1 = Instance.new("Attachment")
		a1.Position = Vector3.new(0, -w / 2, 0)
		a1.Parent = p
		local t = Instance.new("Trail")
		t.Attachment0 = a0
		t.Attachment1 = a1
		t.FaceCamera = true
		t.Color = ColorSequence.new(head, o.to or color)
		t.LightEmission = o.emission or 1
		t.LightInfluence = 0
		t.Lifetime = o.life or 0.35
		t.Transparency = alpha
		t.WidthScale = NumberSequence.new({ kp(0, 1), kp(1, taper) })
		t.MinLength = 0.05
		if not (key and Textures.trail(t, key)) then
			t.Texture = ""
		end
		t.Parent = p
		Clock.track(t)
		return t
	end
	local key = o.key or "trailSoft"
	local head = SgKit.lighten(color, o.white or 0.45)
	local halo = math.max(width, math.min(width * RIBBON_HALO, RIBBON_HALO_MAX))
	local core = math.clamp(width * RIBBON_CORE, RIBBON_CORE_MIN, RIBBON_CORE_MAX)
	local list = { make(core, nil, head, NumberSequence.new({ kp(0, 0.05), kp(0.5, 0.45), kp(1, 1) }), 0.15) }
	if lite then
		return list
	end
	table.insert(
		list,
		make(
			halo,
			if key == "trailStreak" then "trailSoft" else key,
			head,
			NumberSequence.new({ kp(0, 0), kp(0.6, 0.5), kp(1, 1) }),
			0.1
		)
	)
	if key == "trailStreak" and width >= STREAK_LINES and not o.simple then
		table.insert(
			list,
			make(
				width,
				"trailStreak",
				SgKit.lighten(color, 1 - (1 - (o.white or 0.45)) * 0.5), -- half again toward the same light as the head
				NumberSequence.new({ kp(0, 0.1), kp(0.5, 0.5), kp(1, 1) }),
				0.1
			)
		)
	end
	return list
end

-- A ribbon drawn by beams (RibbonOpts.beams): the crisp core and, unless lite, a translucent body as wide as the
-- ribbon (the trails' soft halo has no beam texture: a beam lays trailSoft along its length, bright at one end only),
-- each in `beams` pieces of the path growing one after another; every point fades like a trail's point.
local RIBBON_BODY_ALPHA = 0.5
local function beamRibbon(path: (u: number) -> Vector3?, seconds: number, color: Color3, o: RibbonOpts, lite: boolean)
	local n = math.max(1, math.floor(o.beams or 1))
	local width = o.width or 0.6
	local life = o.life or 0.35
	local each = seconds / n
	local layers = {
		{
			width = math.clamp(width * RIBBON_CORE, RIBBON_CORE_MIN, RIBBON_CORE_MAX),
			alpha = 0.05,
			white = o.white or 0.45,
			taper = 0.15,
		},
	}
	if not lite then
		table.insert(layers, { width = width, alpha = RIBBON_BODY_ALPHA, white = (o.white or 0.45) * 0.5, taper = 0.4 })
	end
	local pre = math.clamp(o.pre or 0, 0, seconds)
	for k, layer in layers do
		for i = 0, n - 1 do
			local due = each * i - pre -- when this piece starts, from now (< 0: it has already run that long)
			local piece: BeamOpts = {
				width = layer.width,
				seconds = each + life,
				alpha = layer.alpha,
				core = true,
				-- the core is the bright edge even where the body keeps a body of colour (a lower emission)
				emission = if k == 1 then math.max(o.emission or 1, 0.8) else o.emission,
				path = { fn = path, u0 = i / n, u1 = (i + 1) / n, grow = each },
				trail = life,
				to = o.to,
				white = layer.white,
				taper = layer.taper,
				brightness = o.brightness,
				age = if due < 0 then -due else nil,
			}
			-- (core: the key only names a texture for the skills window, which draws a trail instead)
			if due <= 0 then
				if -due < each + life then
					SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, piece)
				end
			else
				Clock.after(due, function()
					SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, piece)
				end)
			end
		end
	end
	local started = Clock.now() - pre
	local function headAt(): Vector3?
		local u = if seconds > 0 then math.clamp((Clock.now() - started) / seconds, 0, 1) else 1
		return path(u)
	end
	if o.emit then
		SgKit.stream(function(): CFrame?
			local p = headAt()
			return if p then CFrame.new(p) else nil
		end, o.emit, color, o.rate or 30, seconds - pre + 0.05, o.emitOpts)
	end
	local onEnd = o.onEnd
	if onEnd then
		Clock.after(seconds - pre, function()
			local p = path(1)
			if p then
				onEnd(p)
			end
		end)
	end
end

-- A glowing ribbon drawn along `path(u)` (u 0..1) over `seconds` by an invisible carrier.
function SgKit.ribbon(path: (u: number) -> Vector3?, seconds: number, color: Color3, opts: RibbonOpts?)
	local o: RibbonOpts = opts or {}
	local start = path(0)
	if not start then
		return
	end
	local inPreview = preview()
	if o.beams and not inPreview then
		beamRibbon(path, seconds, color, o, o.coreOnly == true or (o.simple == true and SgKit.low()))
		return
	end
	-- (2026-12-09: in the preview a stream of glow sprites draws the trail behind an invisible carrier)
	local sprites = inPreview and ViewportFx.ready()
	local carrier = if inPreview and not sprites
		then Pool.part("Ball", color, Vector3.one * math.clamp((o.width or 0.6) * 0.7, 0.3, 2), Enum.Material.Neon, 0.2)
		else Pool.part("Ball", color, Vector3.one * 0.2, Enum.Material.SmoothPlastic, 1)
	carrier.CFrame = CFrame.new(start)
	-- (2026-12-09, Studio round 9: on low graphics a simple ribbon drew no trail at all, so every spiral, sweep and
	-- streak of the skills vanished there, and the review account plays on low) low keeps the crisp core alone
	local trails = if inPreview
		then nil
		else trailOn(carrier, color, o, o.coreOnly == true or (o.simple == true and SgKit.low()))
	local stopEmit: (() -> ())? = nil
	local stopGlow: (() -> ())? = nil
	local last = start
	if sprites then
		local w = o.width or 0.6
		local life = o.life or 0.35
		stopGlow = ViewportFx.stream(
			function(): CFrame?
				return if carrier.Parent then carrier.CFrame else nil
			end,
			"glow",
			SgKit.lighten(color, if o.white then o.white * 0.66 else 0.3),
			90,
			seconds + 0.02,
			{
				speed = { 0, 0 },
				life = { life * 0.7, life },
				size = { w * 1.5, w * 0.3 },
				alpha = { 0.2, 1 },
				to = o.to or color,
			}
		)
	end
	if o.emit then
		stopEmit = SgKit.stream(function(): CFrame?
			return if carrier.Parent then carrier.CFrame else nil
		end, o.emit, color, o.rate or 30, seconds + 0.05, o.emitOpts)
	end
	local started = Clock.now()
	local ease = o.ease
	local ended = false
	-- the carrier goes back once, whatever happens to the path or onEnd
	local function finish()
		if ended then
			return
		end
		ended = true
		if stopEmit then
			stopEmit()
		end
		if stopGlow then
			stopGlow()
		end
		if trails then
			for _, trail in trails do
				trail.Enabled = false
			end
		end
		Pool.later(carrier, (o.life or 0.35) + 0.05)
	end
	animate(function(now: number): boolean
		local u = if seconds > 0 then math.clamp((now - started) / seconds, 0, 1) else 1
		local k = if ease then TweenService:GetValue(u, ease, Enum.EasingDirection.Out) else u
		local p = path(k)
		if p then
			carrier.CFrame = CFrame.new(p)
			last = p
		end
		if u >= 1 or not p then
			finish()
			if o.onEnd then
				o.onEnd(last)
			end
			return true
		end
		return false
	end, finish)
end

export type BeamOpts = {
	width: number?, -- both ends (default 1)
	width1: number?, -- the far end
	seconds: number?, -- the whole life (default 0.4)
	hold: number?, -- share of the life it stays at full show before fading (default 0.3)
	alpha: number?, -- the transparency at full show (default 0)
	curve0: number?,
	curve1: number?,
	speed: number?, -- texture scroll
	length: number?, -- texture repeat length (wrapping textures)
	faceCamera: boolean?, -- default true
	segments: number?,
	brightness: number?,
	alphaSeq: NumberSequence?, -- a fixed shape of transparency (fading is then by switching it off at the end)
	ends: number?, -- 2026-12-09: share of the length at each end fading out (a soft column, no flat cut ends)
	follow: (() -> (Vector3?, Vector3?))?, -- moving ends (a tether)
	emission: number?, -- 2026-12-09: LightEmission instead of the texture's (lower: a body of colour on light ground)
	-- 2026-12-09 (Studio review, rounds 4-5): a crisp untextured band of light (lightning cores, a sword of light), the
	-- key is then ignored in the world; in the skills window a soft sprite (trailSoft's bright head)
	core: boolean?,
	-- 2026-12-09 (Studio round 11): the beam is a piece of a path (a ribbon drawn by beams, SgKit.ribbon `beams`), its
	-- ends and bend set every frame; with `trail` every point of it fades like a trail's point, `trail` seconds after the
	-- head passed it, from the head's colour (lightened toward white by `white`) to `to`, narrowing to `taper` of the width
	path: PathSpec?,
	trail: number?,
	to: Color3?,
	white: number?,
	taper: number?,
	-- 2026-12-09 (Studio round 12): seconds the beam has already run when it is made (a piece of a ribbon that began
	-- before the call: a swing whose blade is halfway across at the hit)
	age: number?,
}

-- A piece of a path: path(u) from u0 to u1, its far end growing from u0 to u1 over `grow` seconds (0: whole at once).
export type PathSpec = {
	fn: (u: number) -> Vector3?,
	u0: number,
	u1: number,
	grow: number,
}

-- A frame whose X axis (an attachment's Axis, along which a beam bends) is `axis`.
local function axisFrame(at: Vector3, axis: Vector3): CFrame
	local ref = if math.abs(axis.Y) < 0.95 then Vector3.yAxis else Vector3.xAxis
	local up = (ref - axis * ref:Dot(axis)).Unit
	return CFrame.fromMatrix(at, axis, up)
end

-- The bend of a beam from p0 to p1 leaving along t0 and arriving along t1 (unit vectors): the handles of a cubic
-- through an arc of a circle with that turn (4/3 tan(turn/4) of the radius), so a circle is exact and any smooth path
-- close; a straight piece gets a third of its length.
local function arcHandle(chord: number, t0: Vector3, t1: Vector3): number
	local turn = math.acos(math.clamp(t0:Dot(t1), -1, 1))
	if turn < 1e-3 then
		return chord / 3
	end
	return 4 / 3 * math.tan(turn / 4) * chord / (2 * math.sin(turn / 2))
end

-- (Studio review 2026-12-09, rounds 4-5) beamLightning and trailStreak are a few hairlines on a mostly clear image: on
-- a beam narrower than 1.2 studs (THIN) they all but vanish (Draw a Bead's arms, the falcon's claw rakes, the net's
-- strands, Lightning Lance's core), so there the beam is a crisp core. A soft texture cannot stand in: a beam lays its
-- texture from Attachment1 back to Attachment0, so a long wrap of trailSoft showed only its clear tail (round 5 probe:
-- Wrap 200 barely visible, Stretch 1 a band bright at one end only).
-- (2026-12-09, after round 5) beamArcane's two waves are lines of a few pixels too, and beamHoly a faint gaussian with
-- streaks: a slit or tether of them under their THIN width was a faint thread, so it is a crisp core as well.
local THIN: { [string]: number } = { beamLightning = 1.2, trailStreak = 1.2, beamArcane = 1.2, beamHoly = 0.6 }
local SOFT_WRAP = 200 -- studs: the skills window's sprite of a core shows only the start of trailSoft (its bright head)
local CORE_KEY = "core" -- the pool tag of untextured core beams (no texture of that name)

-- A textured beam a -> b; returns the holder (nil past the limit).
function SgKit.beam(a: Vector3, b: Vector3, key: string, color: Color3, opts: BeamOpts?): BasePart?
	local o: BeamOpts = opts or {}
	local thin = THIN[key]
	local core = o.core == true or (thin ~= nil and math.max(o.width or 1, o.width1 or 0) < thin)
	local path = o.path
	if path then
		local p, q = path.fn(path.u0), path.fn(path.u1)
		if not p or not q then
			return nil
		end
		a, b = p, q
	elseif o.follow then
		-- 2026-12-09: a moving beam starts where its ends are now; callers may pass placeholder ends (a == b), which
		-- used to return before the first frame (Judgement's crossguard, the whole Hammer of Light never showed).
		local p, q = o.follow()
		if p and q then
			a, b = p, q
		end
	end
	local length = if path then math.max((b - a).Magnitude, 0.1) else (b - a).Magnitude
	if length < 0.05 then
		return nil
	end
	if preview() then
		if
			ViewportFx.line(
				a,
				b,
				if core then "trailSoft" else key,
				color,
				o.width or 1,
				o.seconds or 0.4,
				o.hold or 0.3,
				o.alpha or 0,
				o.follow,
				if core then SOFT_WRAP else nil
			)
		then
			return nil
		end
		local w = math.clamp((o.width or 1) * 0.3, 0.1, 1.5)
		local p = Pool.part("Block", color, Vector3.new(w, w, length), Enum.Material.Neon, 0.3)
		p.CFrame = CFrame.lookAt((a + b) / 2, b)
		local seconds = o.seconds or 0.4
		tween(p, seconds, { Transparency = 1 })
		Pool.later(p, seconds + 0.05)
		return nil
	end
	local holder = Pool.holder("beam", if core then CORE_KEY else key)
	if not holder then
		return nil
	end
	local w = o.width or 1
	local beam = kit.setupBeam(holder, color, w, if o.faceCamera == nil then true else o.faceCamera, false)
	if not beam then
		return nil
	end
	beam.Width1 = o.width1 or w
	beam.CurveSize0 = o.curve0 or 0
	beam.CurveSize1 = o.curve1 or 0
	beam.Segments = o.segments or 12
	beam.Brightness = o.brightness or 1.5
	beam.LightInfluence = 0
	if core or not Textures.beam(beam, key, { speed = o.speed, length = o.length }) then
		beam.Texture = ""
		beam.LightEmission = 1
	end
	if o.emission then
		beam.LightEmission = o.emission
	end
	local a0, a1 = kit.attachments(holder)
	local function place(p: Vector3, q: Vector3)
		local d = (q - p).Magnitude
		if d < 0.05 then
			return
		end
		holder.CFrame = CFrame.lookAt(p, q)
		a0.CFrame = CFrame.new()
		a1.CFrame = CFrame.new(0, 0, -d)
	end
	-- a piece of a path: both ends on it, the attachments' axes along its direction there, bent like an arc of a circle
	-- (arcHandle), so a ring stays round at any frame rate; it grows from u0 over `grow` seconds. False once the path
	-- is gone; `folded` while the piece is too short to place (it is hidden then).
	local folded = false
	local function placePath(spec: PathSpec, t: number): boolean
		local g = if spec.grow > 0 then math.clamp(t / spec.grow, 0, 1) else 1
		local du = (spec.u1 - spec.u0) * math.max(g, 0.02)
		local u1 = spec.u0 + du
		local p0, p1 = spec.fn(spec.u0), spec.fn(u1)
		if not p0 or not p1 then
			return false
		end
		local eps = du * 0.002
		local q0, q1 = spec.fn(spec.u0 + eps), spec.fn(u1 - eps)
		local chord = p1 - p0
		local c = chord.Magnitude
		local d0 = if q0 then q0 - p0 else chord
		local d1 = if q1 then p1 - q1 else chord
		if d0.Magnitude < 1e-6 then
			d0 = chord
		end
		if d1.Magnitude < 1e-6 then
			d1 = chord
		end
		folded = c < 1e-3 or d0.Magnitude < 1e-6 or d1.Magnitude < 1e-6
		if folded then
			return true
		end
		local t0, t1 = d0.Unit, d1.Unit
		local handle = arcHandle(c, t0, t1)
		holder.CFrame = CFrame.new(p0)
		a0.CFrame = axisFrame(Vector3.zero, t0)
		a1.CFrame = axisFrame(chord, t1)
		beam.CurveSize0 = handle
		beam.CurveSize1 = handle
		return true
	end
	-- a trail's look at any frame rate: the point x (0..1) along the drawn piece was drawn x * min(t, grow) seconds after
	-- it started, so it is t minus that old; it fades over `trail` seconds, turns `to` and narrows to `taper`
	local TRAIL_KEYS = 6
	local head = SgKit.lighten(color, o.white or 0)
	local tail = o.to or color
	local taper = o.taper or 1
	local function trailLook(spec: PathSpec, t: number, life: number, alpha0: number)
		local drawn = math.min(t, spec.grow)
		local tk = table.create(TRAIL_KEYS + 1)
		local ck = table.create(TRAIL_KEYS + 1)
		for i = 0, TRAIL_KEYS do
			local x = i / TRAIL_KEYS
			local f = math.clamp((t - x * drawn) / life, 0, 1)
			tk[i + 1] = kp(x, alpha0 + (1 - alpha0) * f ^ 1.4)
			ck[i + 1] = ColorSequenceKeypoint.new(x, head:Lerp(tail, f))
		end
		beam.Transparency = NumberSequence.new(tk)
		beam.Color = ColorSequence.new(ck)
		if taper < 1 then
			local w = o.width or 1
			local f0 = math.clamp(t / life, 0, 1)
			local f1 = math.clamp((t - drawn) / life, 0, 1)
			beam.Width0 = w * (1 - (1 - taper) * f0)
			beam.Width1 = w * (1 - (1 - taper) * f1)
		end
	end
	local age = math.max(0, o.age or 0)
	if path then
		beam.Segments = math.max(beam.Segments, 16)
		placePath(path, age)
		if o.trail and not folded then
			trailLook(path, age, o.trail, o.alpha or 0)
		end
	else
		place(a, b)
	end
	local seconds = o.seconds or 0.4
	local alpha = o.alpha or 0
	local hold = seconds * (o.hold or 0.3)
	local started = Clock.now() - age
	local follow = o.follow
	animate(function(now: number): boolean
		local t = now - started
		if path then
			if not placePath(path, t) then
				Pool.releaseHolder(holder)
				return true
			end
		elseif follow then
			local p, q = follow()
			if not p or not q then
				Pool.releaseHolder(holder)
				return true
			end
			place(p, q)
		end
		if t >= seconds then
			Pool.releaseHolder(holder)
			return true
		end
		if folded then
			beam.Transparency = NumberSequence.new(1)
		elseif path and o.trail then
			trailLook(path, t, o.trail, alpha)
		elseif o.alphaSeq then
			beam.Transparency = o.alphaSeq
		else
			local fade = if t <= hold then 0 else (t - hold) / math.max(0.01, seconds - hold)
			local v = alpha + (1 - alpha) * fade * fade
			local ends = o.ends
			if ends and ends > 0 then
				local e = math.clamp(ends, 0.01, 0.49)
				beam.Transparency = NumberSequence.new({ kp(0, 1), kp(e, v), kp(1 - e, v), kp(1, 1) })
			else
				beam.Transparency = NumberSequence.new(v)
			end
		end
		return false
	end, function()
		Pool.releaseHolder(holder)
	end)
	return holder
end

-- A jagged path of `pieces` points a -> b (sideways jitter `jag`, tapered at the ends).
function SgKit.jagged(a: Vector3, b: Vector3, pieces: number, jag: number): { Vector3 }
	local dir = b - a
	local unit = if dir.Magnitude > 1e-3 then dir.Unit else Vector3.yAxis
	local side = if math.abs(unit.Y) > 0.9 then Vector3.xAxis else unit:Cross(Vector3.yAxis).Unit
	local up = side:Cross(unit).Unit
	local points = { a }
	for i = 1, pieces - 1 do
		local u = i / pieces
		local taper = math.sin(u * math.pi)
		table.insert(points, a + dir * u + (side * rng:NextNumber(-1, 1) + up * rng:NextNumber(-1, 1)) * jag * taper)
	end
	table.insert(points, b)
	return points
end

export type BoltOpts = {
	width: number?,
	seconds: number?,
	forks: number?,
	pieces: number?,
	jag: number?,
	simple: boolean?,
	flickers: number?,
	glow: boolean?, -- sparks and a glow at both ends (default true)
	halo: number?, -- 2026-12-09: a soft glow of the colour itself under the whole bolt (this many times its width)
	-- 2026-12-09 (Studio round 11: Chain Lightning "core white/cream, no violet at the end"): how far the strike's core is
	-- lightened toward white at its start and at its end (default 0.4 both), and its brightness (default 3)
	white: number?,
	whiteEnd: number?,
	brightness: number?,
	-- 2026-12-09 (Studio round 12: Chain Lightning still "white with a slight lavender halo"): the halo's transparency
	-- (default 0.25), LightEmission (default the texture's: lower shows its colour over light ground) and colour
	haloAlpha: number?,
	haloEmission: number?,
	haloColor: Color3?,
}

local FLICKER_GAP = 0.07 -- seconds between the strikes of a bolt
local CORE = 0.4 -- a strike's crisp core, a share of the bolt's width
local CORE_MIN = 0.14 -- studs: the thinnest core still reads as a bright line from the game's camera

-- Lightning a -> b: textured beam segments on a jagged path (two flickers), forks off the middle, a glow and sparks.
function SgKit.bolt(a: Vector3, b: Vector3, color: Color3, opts: BoltOpts?)
	local o: BoltOpts = opts or {}
	local length = (b - a).Magnitude
	if length < 0.3 then
		return
	end
	local width = o.width or 1.2
	local seconds = o.seconds or 0.22
	local pieces = o.pieces or math.clamp(math.floor(length / 5), 2, 6)
	if o.simple then
		pieces = math.max(1, pieces // 2)
	end
	local flickers = if o.simple then 1 else o.flickers or 2
	-- (round 6: Chain Lightning "nearly straight, not jagged, violet barely visible, reads white") a core less white,
	-- the path more jagged, the segments straighter (strongly curved short segments read as crescents), the halo denser
	local w0 = o.white or 0.4
	local w1 = o.whiteEnd or w0
	local white = color:Lerp(SgKit.WHITE, w0)
	-- (Studio review 2026-12-09, round 3: "no bolt at the moment of the hit": the first strike is drawn on the frame
	-- of the call, not a frame later; the halo is ONE soft straight glow under the whole bolt for all its strikes,
	-- not a wide beam under every segment; forks only with the first strike. Round 4: the beamLightning texture is a
	-- hairline zigzag on a mostly clear image, so a bolt of it vanished at any distance and its halo showed no colour:
	-- the strikes are crisp white-hot cores (CORE of the width, untextured: round 5) bent along the jagged path, the
	-- halo a long soft spindle of glow)
	if o.halo and not o.simple then
		SgKit.beam(a, b, "glow", o.haloColor or color, {
			width = width * o.halo,
			seconds = seconds + (flickers - 1) * FLICKER_GAP,
			hold = 0.35,
			alpha = o.haloAlpha or 0.25,
			emission = o.haloEmission,
		})
	end
	local function strike(f: number)
		local points = SgKit.jagged(a, b, pieces, o.jag or math.min(3, length * 0.18))
		for i = 1, #points - 1 do
			local share = (i - 1) / math.max(1, #points - 2)
			SgKit.beam(points[i], points[i + 1], "trailSoft", color:Lerp(SgKit.WHITE, w0 + (w1 - w0) * share), {
				width = math.max(CORE_MIN, width * CORE),
				seconds = seconds,
				hold = 0.2,
				brightness = o.brightness or 3,
				core = true,
				curve0 = rng:NextNumber(-0.3, 0.3),
				curve1 = rng:NextNumber(-0.3, 0.3),
			})
		end
		if not o.simple and f == 1 then
			for _ = 1, o.forks or 1 do
				local from = points[rng:NextInteger(2, math.max(2, #points - 1))]
				local away = (b - a).Unit:Cross(Vector3.yAxis)
				local side = if away.Magnitude > 1e-3 then away.Unit else Vector3.xAxis
				local to = from
					+ (
							(b - a).Unit * 0.4
							+ side * rng:NextNumber(-1, 1)
							+ Vector3.new(0, rng:NextNumber(-0.7, 0.2), 0)
						)
						* length
						* rng:NextNumber(0.15, 0.3)
				SgKit.beam(from, to, "trailSoft", color:Lerp(SgKit.WHITE, (w0 + w1) * 0.375), {
					width = math.max(CORE_MIN * 0.7, width * CORE * 0.6),
					seconds = seconds * 0.8,
					hold = 0.1,
					brightness = 2.5,
					core = true,
					curve0 = rng:NextNumber(-0.5, 0.5),
				})
			end
		end
	end
	strike(1)
	for f = 2, flickers do
		Clock.after((f - 1) * FLICKER_GAP, strike, f)
	end
	if o.glow ~= false then
		SgKit.spray(b, "glow", color, 4, {
			life = { 0.12, 0.2 },
			size = { width * 3, width * 5 },
			speed = { 0, 0 },
			alpha = { 0.2, 1 },
			simple = o.simple,
		})
		SgKit.spray(b, "spark", white, 14, {
			speed = { 12, 26 },
			life = { 0.15, 0.35 },
			size = { 0.35, 0 },
			parallel = true,
			drag = 4,
			accel = Vector3.new(0, -30, 0),
			simple = o.simple,
		})
	end
end

export type DiscOpts = {
	seconds: number?, -- whole life (default 1)
	from: number?, -- start size as a share of the radius (default 1)
	grow: number?, -- share of the life it grows over (default 0.2)
	fadeIn: number?, -- seconds to full show (default 0.1)
	alpha: number?, -- transparency at full show (default 0.05)
	spin: number?, -- rad/s
	lift: number?, -- studs over the ground (default kit.SURFACE_LIFT)
	onGround: boolean?, -- default true: placed on the ground under `at`
	tilt: CFrame?, -- extra turn (a standing disc: CFrame.Angles(math.pi / 2, 0, 0))
	follow: (() -> Vector3?)?, -- the disc moves with this point
}

-- A glowing ground image of `key` (magicCircle, runeCleric, ring, dustRing, swirl, rays, hitStar...) of `radius`.
function SgKit.disc(at: Vector3, key: string, radius: number, color: Color3, opts: DiscOpts?): () -> ()
	local o: DiscOpts = opts or {}
	if preview() then
		local seconds = o.seconds or 1
		local lift = o.lift or kit.SURFACE_LIFT
		local p = if o.onGround == false then at else kit.ground(at) + Vector3.new(0, lift, 0)
		local follow = o.follow
		local moving = if follow
			then function(): Vector3?
				local q = follow()
				if not q then
					return nil
				end
				return if o.onGround == false then q else kit.ground(q) + Vector3.new(0, lift, 0)
			end
			else nil
		local from = radius * (o.from or 1)
		if
			ViewportFx.disc(p, key, color, from, radius, seconds, o.grow or 0.2, o.alpha or 0.05, o.spin or 0, moving)
		then
			return function() end
		end
		previewDisc(p, color, from, radius, math.min(seconds, 1.5), 0.55)
		return function() end
	end
	local base = if o.onGround == false then at else kit.ground(at)
	local lift = o.lift or kit.SURFACE_LIFT
	local size = radius * 2
	local function frameAt(p: Vector3, yaw: number): CFrame
		local f = CFrame.new(p + Vector3.new(0, lift, 0)) * CFrame.Angles(0, yaw, 0)
		return if o.tilt then f * o.tilt else f
	end
	local holder, image = kit.surfaceAt(key, frameAt(base, 0), size * (o.from or 1), color)
	if not holder or not image then
		return function() end
	end
	local seconds = o.seconds or 1
	local fadeIn = o.fadeIn or 0.1
	local alpha = o.alpha or 0.05
	local grow = math.max(0.01, (o.grow or 0.2) * seconds)
	local from = o.from or 1
	local spin = o.spin or 0
	local started = Clock.now()
	local stopped = false
	local h, img = holder, image
	animate(function(now: number): boolean
		local t = now - started
		if stopped or t >= seconds then
			Pool.releaseHolder(h)
			return true
		end
		local g = math.clamp(t / grow, 0, 1)
		local s = size * (from + (1 - from) * (1 - (1 - g) * (1 - g)))
		h.Size = Vector3.new(s, 0.05, s)
		local p = if o.follow then o.follow() or base else base
		h.CFrame = frameAt(if o.follow and o.onGround ~= false then kit.ground(p) else p, spin * t)
		local fadeAt = seconds * 0.7
		local a = if t < fadeIn
			then 1 - (1 - alpha) * (t / fadeIn)
			elseif t > fadeAt then alpha + (1 - alpha) * ((t - fadeAt) / (seconds - fadeAt))
			else alpha
		img.ImageTransparency = a
		return false
	end, function()
		Pool.releaseHolder(h)
	end)
	return function()
		stopped = true
	end
end

-- A short light at `at` (an invisible anchor; nothing past the light budget or on low quality).
function SgKit.flash(at: Vector3, color: Color3, range: number, brightness: number, seconds: number)
	if SgKit.low() or preview() then
		return
	end
	local anchor = Pool.part("Block", color, Vector3.one * 0.2, Enum.Material.SmoothPlastic, 1)
	anchor.CFrame = CFrame.new(at)
	kit.flashLight(anchor, color, range, brightness, seconds)
	Pool.later(anchor, seconds + 0.05)
end

-- A ticker over `seconds` (u 0..1) on the effect clock; `step` returning false stops it early.
function SgKit.over(seconds: number, step: (u: number, t: number) -> boolean?, done: (() -> ())?)
	local started = Clock.now()
	local finished = false
	local function finish()
		if finished then
			return
		end
		finished = true
		if done then
			done()
		end
	end
	animate(function(now: number): boolean
		local t = now - started
		local u = if seconds > 0 then math.clamp(t / seconds, 0, 1) else 1
		local go = step(u, t)
		if u >= 1 or go == false then
			finish()
			return true
		end
		return false
	end, finish)
end

SgKit.after = Clock.after
SgKit.ground = kit.ground
SgKit.centre = kit.centre
SgKit.flat = kit.flat

-- Points of a model -------------------------------------------------------------------------------------------------

local function partOf(model: Model?, name: string): BasePart?
	if not model or not model.Parent then
		return nil
	end
	local p = model:FindFirstChild(name, true)
	return if p and p:IsA("BasePart") then p else nil
end
SgKit.partOf = partOf

function SgKit.root(model: Model?): BasePart?
	return partOf(model, "HumanoidRootPart")
end

-- The hand ("l" / "r"), the weapon's tip ("tip"), "both" hands' middle, the chest ("chest"), the head, the feet.
function SgKit.point(model: Model?, where: string): Vector3?
	if not model or not model.Parent then
		return nil
	end
	if where == "tip" then
		local weapon = model:FindFirstChild("VaelthornWeapon")
		local tip = weapon and weapon:FindFirstChild("VaelthornTip")
		if tip and tip:IsA("Attachment") then
			return tip.WorldPosition
		end
		local hand = partOf(model, "RightHand")
		return if hand then hand.Position else nil
	elseif where == "l" or where == "r" then
		local hand = partOf(model, if where == "l" then "LeftHand" else "RightHand")
		return if hand then hand.Position else nil
	elseif where == "both" then
		local l, r = partOf(model, "LeftHand"), partOf(model, "RightHand")
		if l and r then
			return (l.Position + r.Position) / 2
		end
	elseif where == "head" then
		local head = partOf(model, "Head")
		if head then
			return head.Position
		end
	elseif where == "feet" then
		local root = SgKit.root(model)
		if root then
			return kit.ground(root.Position)
		end
	elseif where == "grip" then
		local weapon = model:FindFirstChild("VaelthornWeapon")
		if weapon and weapon:IsA("BasePart") then
			return weapon.Position
		end
		local hand = partOf(model, "RightHand")
		return if hand then hand.Position else nil
	end
	local root = SgKit.root(model)
	return if root then root.Position + Vector3.new(0, 0.6, 0) else kit.centre(model)
end

-- A Follow of a model's point (nil once the model is gone).
function SgKit.follow(model: Model?, where: string): Follow
	return function(): CFrame?
		local p = SgKit.point(model, where)
		return if p then CFrame.new(p) else nil
	end
end

-- 2026-12-09 (Studio review, round 6: Draw a Bead's level arms ran toward a camera looking from the side and vanished):
-- the level right of the camera looking at the effect (the skills window's own camera in a preview), else `fallback`.
function SgKit.viewRight(fallback: Vector3): Vector3
	local frame = Pool.viewport()
	local camera = if frame then frame.CurrentCamera else workspace.CurrentCamera
	if typeof(camera) == "Instance" and camera:IsA("Camera") then
		local r = camera.CFrame.RightVector
		local level = Vector3.new(r.X, 0, r.Z)
		if level.Magnitude > 0.1 then
			return level.Unit
		end
	end
	return fallback
end

-- The facing of a model (flat look vector), else -Z.
function SgKit.facing(model: Model?): Vector3
	local root = SgKit.root(model)
	if root then
		local look = kit.flat(root.CFrame.LookVector)
		if look.Magnitude > 0.05 then
			return look.Unit
		end
	end
	return Vector3.new(0, 0, -1)
end

-- Paths ------------------------------------------------------------------------------------------------------------

-- A helix round `centre()` from height h0 to h1 (studs over the centre), `turns` turns, radius r0 -> r1.
function SgKit.helix(
	centre: () -> Vector3?,
	r0: number,
	r1: number,
	h0: number,
	h1: number,
	turns: number,
	phase: number?
): (u: number) -> Vector3?
	local start = phase or rng:NextNumber(0, math.pi * 2)
	return function(u: number): Vector3?
		local c = centre()
		if not c then
			return nil
		end
		local a = start + u * turns * math.pi * 2
		local r = r0 + (r1 - r0) * u
		return c + Vector3.new(math.cos(a) * r, h0 + (h1 - h0) * u, math.sin(a) * r)
	end
end

-- A lob from a to b with `height` at the middle.
function SgKit.arc(a: Vector3, b: Vector3, height: number): (u: number) -> Vector3?
	return function(u: number): Vector3?
		return a:Lerp(b, u) + Vector3.new(0, 4 * height * u * (1 - u), 0)
	end
end

function SgKit.line(a: Vector3, b: Vector3): (u: number) -> Vector3?
	return function(u: number): Vector3?
		return a:Lerp(b, u)
	end
end

-- A fixed point as a Follow / centre function.
function SgKit.fixed(p: Vector3): () -> Vector3?
	return function(): Vector3?
		return p
	end
end

function SgKit.fixedFrame(p: Vector3): Follow
	local f = CFrame.new(p)
	return function(): CFrame?
		return f
	end
end

-- The centre of a model as a centre function.
function SgKit.centreOf(model: Model?): () -> Vector3?
	return function(): Vector3?
		local root = SgKit.root(model)
		return if root then root.Position else nil
	end
end

-- Common layers ------------------------------------------------------------------------------------------------------

-- A soft glowing core at a point (a few large glow particles that swell and fade): the heart of a flash. (Studio round
-- 14, 2026-12-09: a red core's haze, crimson swelling to 2.2 times its size, still read as a red-pink ball) a red's
-- haze burns toward warm orange and swells less.
local HAZE_RED = Color3.fromHex("#FF6A24")
function SgKit.core(at: Vector3, color: Color3, size: number, seconds: number?, simple: boolean?)
	local s = seconds or 0.25
	local red = SgKit.isRed(color)
	SgKit.spray(at, "glow", SgKit.lighten(color, 0.5), 3, {
		speed = { 0, 0 },
		life = { s * 0.8, s },
		sizeSeq = NumberSequence.new({ kp(0, size * 0.4), kp(0.25, size), kp(1, size * 1.3) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.1), kp(0.3, 0.15), kp(1, 1) }),
		exact = true,
		zOffset = 1,
		simple = simple,
	})
	SgKit.spray(at, "glow", if red then color:Lerp(HAZE_RED, 0.35) else color, 2, {
		speed = { 0, 0 },
		life = { s * 1.2, s * 1.5 },
		sizeSeq = NumberSequence.new({ kp(0, size), kp(1, size * (if red then 1.6 else 2.2)) }),
		alphaSeq = NumberSequence.new({ kp(0, if red then 0.5 else 0.4), kp(1, 1) }),
		exact = true,
		simple = simple,
	})
end

-- Smoke / dust rolling out over the ground in a ring (the texture lit like the scene).
function SgKit.dustRing(at: Vector3, radius: number, color: Color3, n: number, simple: boolean?)
	local g = kit.ground(at) + Vector3.new(0, 0.4, 0)
	SgKit.ring(g, "smoke", color, n, radius * 2.2, {
		life = { 0.7, 1.2 },
		sizeSeq = NumberSequence.new({ kp(0, radius * 0.25), kp(1, radius * 0.6) }),
		alphaSeq = NumberSequence.new({ kp(0, 0.35), kp(0.5, 0.6), kp(1, 1) }),
		drag = 3.5,
		emission = 0,
		accel = Vector3.new(0, 1.5, 0),
		rot = { 0, 360 },
		rotSpeed = { -40, 40 },
		spread = 4,
		simple = simple,
	})
end

-- Sparks flung from a point (streaks that fall).
function SgKit.sparks(at: Vector3, color: Color3, n: number, speed: number, opts: EmitOpts?)
	local o: EmitOpts = table.clone(opts or {})
	o.speed = o.speed or { speed * 0.5, speed }
	o.life = o.life or { 0.25, 0.55 }
	o.size = o.size or { 0.3, 0 }
	o.parallel = if o.parallel == nil then true else o.parallel
	o.squash = o.squash or -0.6
	o.drag = o.drag or 2.5
	o.accel = o.accel or Vector3.new(0, -40, 0)
	SgKit.spray(at, "spark", SgKit.lighten(color, 0.4), n, o)
end

-- Embers drifting up (fire, rage) from an area.
function SgKit.embers(at: Vector3, color: Color3, n: number, area: number, opts: EmitOpts?)
	local o: EmitOpts = table.clone(opts or {})
	o.area = o.area or Vector3.new(area, 0.4, area)
	o.speed = o.speed or { 1, 4 }
	o.life = o.life or { 0.8, 1.6 }
	o.size = o.size or { 0.22, 0 }
	o.accel = o.accel or Vector3.new(0, 7, 0)
	o.drag = o.drag or 1
	o.spread = o.spread or 40
	SgKit.spray(at, "spark", color, n, o)
end

return SgKit
