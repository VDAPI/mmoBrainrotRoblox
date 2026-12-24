--!strict
-- Skill signatures (owner 2026-12-08: "w umiejętnościach zrobione są na jedno kopyto, wszystko podobne, mało
-- particlow ... nie kwadraty pobugowane"): the building blocks of the skills' own pieces (Vfx/SkillFx/<id>,
-- registered through Vfx/LmPieces, described in Data/SkillFx/<id>). Everything here is textured particles,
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
-- Shapes for one skill each (2026-12-23, docs/zespol/animacje/BRIEF-EFEKTY.md; costs in emitters / beams / lights / images):
--   strikePath   a blade's arc through points in the body's frame: a wide band and a hot edge, both of beams, caught up to
--                the blade (`pre`), able to run on outwards after the swing (`grow`). 0 / 2 x beams / 0 / 0
--   standDisc    an image standing in the air (or lying in any plane), seen from both sides, turning round its own axis
--                (`roll`); without `normal` it faces the camera. 0 / 0 / 0 / 1
--   plate        an upright sheet of light rising from the ground, a bright top edge. 0 / 1 (3 with sides) / 0 / 1
--   shell        curved lines through lists of points: cages, domes, ribs, threads (`ribs` makes the lists of a dome).
--                0 / one per list / 0 / 0
--   furrow       a jagged crack running over the ground, embers in it cooling. 1 / 2 x pieces / 0 / 0
--   chain        links along a taut or hanging line between two (moving) points, tiled on a beam so that they never lag
--                behind it. 0 / 2 / 0 / 0
--   zigzag       a broken line of straight pieces with hard kinks and a sharp end. 0 / pieces / 0 / 0
--   spike        a thorn, fang or needle: wide at its root, a sharp point, held to a (moving) point. 0 / 1 (2 with a
--                shoulder, + 1 spine) / 0 / 0
--   rollingBall  one ball gliding along a path for its whole life, whatever the server's waves do. 2 / 0 / 0 / 1
--   flight       a projectile's course of its own with today's exact flight time (arrowFlight: with the arrow's body)
-- Paths: helix (round a moving centre), arc (a lob from a to b), line, curve (smooth through points). Points of a model:
-- hand, tip, foot (a staff's lower end), root, feet, head.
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
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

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
	dir: Vector3?, -- the emit direction in the world (the frame looks along it, emission Front; a stream takes it too)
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
-- it back at once with everything it drew. Both do nothing past the device's limit.
function SgKit.brush(
	key: string,
	color: Color3,
	seconds: number,
	opts: EmitOpts?
): ((frame: CFrame, n: number) -> (), () -> ())
	if preview() then
		local open = true
		return function(frame: CFrame, n: number)
			if open and n > 0 then
				ViewportFx.burst(frame, key, color, n, (opts or {}) :: any)
			end
		end, function()
			open = false
		end
	end
	local holder, e = take(key)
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

local AXES: { { normal: Enum.NormalId, axis: Vector3 } } = {
	{ normal = Enum.NormalId.Top, axis = Vector3.new(0, 1, 0) },
	{ normal = Enum.NormalId.Bottom, axis = Vector3.new(0, -1, 0) },
	{ normal = Enum.NormalId.Front, axis = Vector3.new(0, 0, -1) },
	{ normal = Enum.NormalId.Back, axis = Vector3.new(0, 0, 1) },
	{ normal = Enum.NormalId.Right, axis = Vector3.new(1, 0, 0) },
	{ normal = Enum.NormalId.Left, axis = Vector3.new(-1, 0, 0) },
}

-- (2026-12-23) A stream's `dir` in the world: its frame comes from the moving point, so until now it poured toward the
-- point's own front whatever `dir` said. Along a world axis the frame stays level (a flat `area` stays flat), else it
-- is turned to look along `dir`, like a spray's.
local function aimed(follow: Follow, o: EmitOpts): (Follow, EmitOpts)
	local dir = o.dir
	if not dir or o.normal or dir.Magnitude < 1e-3 then
		return follow, o
	end
	for _, face in AXES do
		if dir.Unit:Dot(face.axis) > 0.9995 then
			local level: EmitOpts = table.clone(o)
			level.dir = nil
			level.normal = face.normal
			return function(): CFrame?
				local f = follow()
				return if f then CFrame.new(f.Position) else nil
			end,
				level
		end
	end
	return function(): CFrame?
		local f = follow()
		return if f then kit.facingFrame(f.Position, dir) else nil
	end, o
end

-- Particles poured at `rate` per second (before the level scaling) for `seconds` at the point `follow` returns (nil
-- stops it early). Returns stop.
function SgKit.stream(
	source: Follow,
	key: string,
	color: Color3,
	rate: number,
	seconds: number,
	opts: EmitOpts?
): () -> ()
	local follow, o = aimed(source, opts or {})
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
	o.spread = o.spread or 0 -- (2026-12-23: the default 180 sent the motes every way instead of in)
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
	band: number?, -- 2026-12-23, beams only: just one flat layer as wide as the ribbon, at this transparency
	-- beams only: the leading end narrowed and faded over this share of the piece it is in instead of cut off square
	-- (0.2 is good; default 0: a ribbon that another one carries on must stay whole at its end)
	head: number?,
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
	local band = o.band
	if band then
		layers = { { width = width, alpha = band, white = o.white or 0, taper = 0.4 } }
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
				emission = if k == 1 and not band then math.max(o.emission or 1, 0.8) else o.emission,
				path = { fn = path, u0 = i / n, u1 = (i + 1) / n, grow = each },
				trail = life,
				to = o.to,
				white = layer.white,
				taper = layer.taper,
				brightness = o.brightness,
				age = if due < 0 then -due else nil,
				tip = o.head,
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
	-- 2026-12-23: the texture repeated every `wrap` studs along the beam whatever its own mode (images of one link, leaf
	-- or thorn as a chain); not on a core or a beam thin enough to be one
	wrap: number?,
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
	-- 2026-12-23, with `path` and `trail`: the leading end fades out over this share of the piece, and the last piece of
	-- the path narrows toward it (RibbonOpts.head)
	tip: number?,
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

-- (2026-12-24) A bent, growing or tapering beam in the skills window (Vfx/ViewportFx.strip); false for a plain straight
-- one, which is a single sprite.
local function windowStrip(a: Vector3, b: Vector3, key: string, core: boolean, color: Color3, o: BeamOpts): boolean
	local path = o.path
	local w0 = o.width or 1
	local w1 = o.width1 or w0
	local c0, c1 = o.curve0 or 0, o.curve1 or 0
	local bent = c0 ~= 0 or c1 ~= 0
	if
		not path
		and not bent
		and not o.wrap
		and not o.ends
		and not o.alphaSeq
		and math.min(w0, w1) > 0.5 * math.max(w0, w1)
	then
		return false
	end
	local follow = o.follow
	local function at(u: number): Vector3?
		if path then
			return path.fn(path.u0 + (path.u1 - path.u0) * u)
		end
		local p: Vector3?, q: Vector3? = a, b
		if follow then
			p, q = follow()
		end
		if not p or not q then
			return nil
		end
		if not bent or (q - p).Magnitude < 0.05 then
			return p:Lerp(q, u)
		end
		-- (a beam leaves and arrives along its attachments' X axes: SgKit.beam `place`)
		local side = CFrame.lookAt(p, q).RightVector
		local m, n = p + side * c0, q - side * c1
		local v = 1 - u
		return p * (v * v * v) + m * (3 * v * v * u) + n * (3 * v * u * u) + q * (u * u * u)
	end
	-- (a wide band in few pieces shows its joints)
	local pieces = if not path and not bent then 10 elseif math.max(w0, w1) > 0.9 then 26 else 14
	local wrap = if core then nil else o.wrap
	if wrap then
		local long, last = 0, at(0)
		for i = 1, 8 do
			local p = at(i / 8)
			if p and last then
				long += (p - last).Magnitude
			end
			last = p
		end
		pieces = math.clamp(math.floor(long / math.max(0.05, wrap) + 0.5), 1, 30)
	end
	return ViewportFx.strip(
		at,
		key,
		SgKit.lighten(color, if o.trail then o.white or 0 else 0),
		pieces,
		if core then "start" elseif wrap then "each" else "part",
		{
			width = w0,
			width1 = w1,
			seconds = math.max(0.05, o.seconds or 0.4),
			hold = math.clamp(o.hold or 0.3, 0, 0.95),
			alpha = o.alpha or 0,
			grow = if path then path.grow else nil,
			age = o.age,
			-- (the light of a world beam hides its cut ends, a plain sprite shows them)
			ends = o.ends or (if core or o.trail or wrap then nil else 0.18),
			alphaSeq = o.alphaSeq,
			trail = o.trail,
			to = o.to,
			taper = o.taper,
			tip = o.tip,
		}
	)
end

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
		if windowStrip(a, b, if core then "trailSoft" else key, core, color, o) then
			return nil
		end
		if
			ViewportFx.line(
				a,
				b,
				if core then "trailSoft" else key,
				color,
				((o.width or 1) + (o.width1 or o.width or 1)) / 2,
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
	local wrap = o.wrap
	if wrap and not core then
		-- (the holder's next user sets its own mode again, Textures.beam)
		beam.TextureMode = Enum.TextureMode.Wrap
		beam.TextureLength = math.max(0.05, wrap)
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
	local tip = math.clamp(o.tip or 0, 0, 0.9)
	local TIP_WIDTH = 0.4 -- the last piece's width at its leading end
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
		local last = spec.u1 >= 0.999
		if tip > 0 and (last or t < spec.grow) then
			local keys = {}
			for _, k in tk do
				if k.Time < 1 - tip - 1e-3 then
					table.insert(keys, k)
				end
			end
			local f = math.clamp((t - (1 - tip) * drawn) / life, 0, 1)
			table.insert(keys, kp(1 - tip, alpha0 + (1 - alpha0) * f ^ 1.4))
			table.insert(keys, kp(1, 1))
			tk = keys
		end
		beam.Transparency = NumberSequence.new(tk)
		beam.Color = ColorSequence.new(ck)
		if taper < 1 or tip > 0 then
			local w = o.width or 1
			local f0 = math.clamp(t / life, 0, 1)
			local f1 = math.clamp((t - drawn) / life, 0, 1)
			beam.Width0 = w * (1 - (1 - taper) * f0)
			beam.Width1 = w * (1 - (1 - taper) * f1) * (if tip > 0 and last then TIP_WIDTH else 1)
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

-- Where an image's bright line lies, a share of its half size (measured on the file): `edge = true` puts that line on the
-- given radius instead of the image's border, so a circle shows the true reach.
local RIM: { [string]: number } = { ring = 0.883, dustRing = 0.8 }
local function rimmed(key: string, radius: number, edge: boolean?): number
	return if edge then radius / (RIM[key] or 1) else radius
end

-- The image turned over left to right (kit.surfaceAt gives every user a whole, unturned one).
local function mirror(image: ImageLabel, key: string)
	local def = VfxTextures.get(key)
	if def then
		image.ImageRectOffset = Vector2.new(def.w, 0)
		image.ImageRectSize = Vector2.new(-def.w, def.h)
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
	mirror: boolean?, -- turned over left to right (a swirl the other way); not in the skills window
	hold: number?, -- share of the life at which it starts to fade (default 0.7; 1: gone at once at the end)
	to: Color3?, -- its colour at the end
	edge: boolean?, -- `radius` is where the ring glows (the true reach), not the image's border
}

-- A glowing ground image of `key` (magicCircle, runeCleric, ring, dustRing, swirl, rays, hitStar...) of `radius`.
function SgKit.disc(at: Vector3, key: string, reach: number, color: Color3, opts: DiscOpts?): () -> ()
	local o: DiscOpts = opts or {}
	local radius = rimmed(key, reach, o.edge)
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
			ViewportFx.disc(
				p,
				key,
				color,
				from,
				radius,
				seconds,
				o.grow or 0.2,
				o.alpha or 0.05,
				o.spin or 0,
				moving,
				o.fadeIn
			)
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
	local fadeAt = seconds * math.clamp(o.hold or 0.7, 0, 1)
	local to = o.to
	if o.mirror then
		mirror(img, key)
	end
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
		local a = if t < fadeIn
			then 1 - (1 - alpha) * (t / fadeIn)
			elseif t > fadeAt then alpha + (1 - alpha) * ((t - fadeAt) / math.max(1e-3, seconds - fadeAt))
			else alpha
		img.ImageTransparency = a
		if to then
			img.ImageColor3 = color:Lerp(to, t / seconds)
		end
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

-- A ticker over `seconds` (u 0..1) on the effect clock, `t` never past `seconds`; `step` returning false stops it early.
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
		local go = step(u, math.min(t, math.max(0, seconds)))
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

-- The hand ("l" / "r"), the weapon's tip ("tip") and lower end ("foot"), "both" hands' middle, the chest ("chest"), the head, the feet.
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
	elseif where == "foot" then
		-- the lower end of the weapon (a staff planted on the ground): as far under the grip as the tip is over it
		local weapon = model:FindFirstChild("VaelthornWeapon")
		local tip = weapon and weapon:FindFirstChild("VaelthornTip")
		if weapon and weapon:IsA("BasePart") and tip and tip:IsA("Attachment") then
			return weapon.Position * 2 - tip.WorldPosition
		end
		local root = SgKit.root(model)
		return if root then kit.ground(root.Position) else nil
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

-- A smooth curve through the points (Catmull-Rom), evenly paced by their distances; the ends keep the bend of the points
-- next to them, so three points of a circle give an arc.
function SgKit.curve(points: { Vector3 }): (u: number) -> Vector3
	local n = #points
	if n < 3 then
		local a, b = points[1], points[n]
		return function(u: number): Vector3
			return a:Lerp(b, u)
		end
	end
	local at = { 0 }
	for i = 2, n do
		at[i] = at[i - 1] + math.max(1e-3, (points[i] - points[i - 1]).Magnitude)
	end
	local first = points[1] * 3 - points[2] * 3 + points[3]
	local last = points[n] * 3 - points[n - 1] * 3 + points[n - 2]
	return function(u: number): Vector3
		local d = math.clamp(u, 0, 1) * at[n]
		local i = 1
		while i < n - 1 and d > at[i + 1] do
			i += 1
		end
		local t = (d - at[i]) / (at[i + 1] - at[i])
		local p0, p1, p2, p3 = points[i - 1] or first, points[i], points[i + 1], points[i + 2] or last
		local t2 = t * t
		return (p1 * 2 + (p2 - p0) * t + (p0 * 2 - p1 * 5 + p2 * 4 - p3) * t2 + (p1 * 3 - p0 - p2 * 3 + p3) * t2 * t)
			/ 2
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

-- Shapes (2026-12-23) --------------------------------------------------------------------------------------------------

export type StrikeOpts = {
	body: Color3, -- the band
	tail: Color3?, -- the band as it fades (default the body)
	edge: Color3?, -- the hot edge (default none: the band alone, half the beams)
	edgeTail: Color3?,
	width: number?, -- the band (default 1.6 studs)
	edgeWidth: number?, -- default 0.35
	life: number?, -- seconds a point of the band lives after the blade passed it (default 0.26; the edge 0.7 of it)
	alpha: number?, -- the band's transparency (default 0.35)
	emission: number?, -- the band's LightEmission (default 0.45: a body of colour, not white light)
	brightness: number?, -- default 1.1
	white: number?, -- the band's head toward white (default 0.15)
	edgeWhite: number?, -- the edge's head toward white (default 0.35)
	pre: number?, -- seconds the swing has already run at the call (default 0.06: called at the hit, mid-swing)
	beams: number?, -- pieces of the arc (default by its turn: one per 100 degrees)
	grow: { number }?, -- { from, to, seconds }: the arc's size round the frame, so it runs on outwards after the swing
	reach: number?, -- scales the points (another weapon's length; default 1)
	head: number?, -- the leading end narrowed and faded over this share of its piece (default 0.2; 0 = cut off square)
	emit: string?, -- particles the edge's head throws (e.g. "spark")
	rate: number?,
	emitOpts: EmitOpts?,
	simple: boolean?,
}

-- The arc of a blade through `points` in the body's frame (x right, y up, -z ahead; `frame` = the HumanoidRootPart's, so
-- the numbers of the motion's own notes fit) over `seconds`:
--   SgKit.strikePath(root.CFrame, { V(1, 4.9, 0.8), V(0.6, 2.7, -4), V(-2.3, -2.1, -2.4) }, 0.1, { body = STEEL, edge = HOT })
function SgKit.strikePath(frame: CFrame, points: { Vector3 }, seconds: number, o: StrikeOpts)
	local base = SgKit.curve(points)
	local turn = 0
	local before: Vector3? = nil
	for i = 1, 16 do
		local d = base(i / 16) - base((i - 1) / 16)
		if d.Magnitude > 1e-3 then
			if before then
				turn += math.acos(math.clamp(before:Dot(d.Unit), -1, 1))
			end
			before = d.Unit
		end
	end
	local beams = o.beams or math.clamp(math.ceil(math.deg(turn) / 100), 1, 4)
	local width = o.width or 1.6
	local life = o.life or 0.26
	local pre = o.pre or 0.06
	local reach = o.reach or 1
	local floor = kit.ground(frame.Position).Y + 0.35
	local born = Clock.now() - math.min(pre, seconds)
	local function path(out: number): (u: number) -> Vector3?
		return function(u: number): Vector3?
			local p = base(u) * reach
			local grow = o.grow
			if grow then
				local g = math.clamp((Clock.now() - born) / math.max(0.01, grow[3] or seconds), 0, 1)
				local s = grow[1] + ((grow[2] or 1) - grow[1]) * (1 - (1 - g) * (1 - g))
				p = Vector3.new(p.X * s, p.Y, p.Z * s)
			end
			if out > 0 and p.Magnitude > 1e-3 then
				p += p.Unit * out
			end
			local w = frame:PointToWorldSpace(p)
			-- a steep blow skims the ground instead of dipping into it
			return if w.Y < floor then Vector3.new(w.X, floor, w.Z) else w
		end
	end
	SgKit.ribbon(path(0), seconds, o.body, {
		width = width,
		life = life,
		to = o.tail,
		white = o.white or 0.15,
		emission = o.emission or 0.45,
		brightness = o.brightness or 1.1,
		beams = beams,
		band = o.alpha or 0.35,
		head = o.head or 0.2,
		pre = pre,
		simple = o.simple,
	})
	local edge = o.edge
	if edge then
		SgKit.ribbon(path(width * 0.45), seconds, edge, {
			-- (a ribbon's core is RIBBON_CORE of its width)
			width = (o.edgeWidth or 0.35) / RIBBON_CORE,
			life = life * 0.7,
			to = o.edgeTail,
			white = o.edgeWhite or 0.35,
			brightness = o.brightness or 1.2,
			beams = beams,
			coreOnly = true,
			head = o.head or 0.2,
			pre = pre,
			emit = o.emit,
			rate = o.rate,
			emitOpts = o.emitOpts,
			simple = o.simple,
		})
	end
end

export type StandOpts = {
	seconds: number?, -- whole life (default 0.6)
	normal: (Vector3 | () -> Vector3?)?, -- the way it faces (both sides show); default the camera
	roll: number?, -- rad/s round its own axis
	angle: number?, -- its turn at the start, degrees round its own axis
	turn: ((t: number) -> number)?, -- its turn (degrees) at t seconds instead of angle + roll (a sweep that stops)
	from: number?, -- start size as a share (default 1)
	grow: number?, -- share of the life it grows over (default 0.2)
	fadeIn: number?, -- seconds (default 0.02: a blow's image is there on its frame)
	alpha: number?, -- transparency at full show (default 0.05)
	aspect: number?, -- height over width (default 1)
	live: (() -> boolean)?, -- false puts it out
	mirror: boolean?, -- turned over left to right, as the camera sees it; not in the skills window
	hold: number?, -- share of the life at which it starts to fade (default 0.6; 1: gone at once at the end)
	to: Color3?, -- its colour at the end
	edge: boolean?, -- `radius` is where the ring glows (the true reach), not the image's border
}

-- The camera an effect is seen by (the skills window's own in a preview).
local function eye(): Vector3?
	local viewport = Pool.viewport()
	local camera = if viewport then viewport.CurrentCamera else workspace.CurrentCamera
	return if camera then camera.CFrame.Position else nil
end

-- An image placed by `pose` every frame (its face along the frame's Y); returns stop.
local function standing(
	key: string,
	color: Color3,
	seconds: number,
	fadeIn: number,
	alpha: number,
	pose: ViewportFx.Pose,
	o: StandOpts?
)
	local first, w0, h0 = pose(0)
	if not first then
		return function() end
	end
	local stopped = false
	local function stop()
		stopped = true
	end
	if preview() then
		ViewportFx.disc(first.Position, key, color, w0, w0, seconds, 0.2, alpha, 0, nil, fadeIn, function(t: number)
			if stopped then
				return first, 0, 0
			end
			return pose(t)
		end)
		return stop
	end
	local holder, image = kit.surfaceAt(key, first, math.max(0.1, w0), color)
	if not holder or not image then
		return stop
	end
	local h, img = holder, image
	h.Size = Vector3.new(math.max(0.1, w0), 0.05, math.max(0.1, h0))
	local fadeAt = seconds * math.clamp(if o then o.hold or 0.6 else 0.6, 0, 1)
	local to = if o then o.to else nil
	if o and o.mirror then
		mirror(img, key)
	end
	local started = Clock.now()
	animate(function(now: number): boolean
		local t = now - started
		local frame, w, l = pose(t)
		if stopped or not frame or t >= seconds then
			Pool.releaseHolder(h)
			return true
		end
		h.Size = Vector3.new(math.max(0.1, w), 0.05, math.max(0.1, l))
		h.CFrame = frame
		local show = if t < fadeIn
			then t / fadeIn
			elseif t > fadeAt then 1 - (t - fadeAt) / math.max(1e-3, seconds - fadeAt)
			else 1
		img.ImageTransparency = 1 - (1 - alpha) * show
		if to then
			img.ImageColor3 = color:Lerp(to, t / seconds)
		end
		return false
	end, function()
		Pool.releaseHolder(h)
	end)
	return stop
end

-- The frame of a standing image at `p` facing `n`, on the side the camera sees, turned by `angle` (radians, as seen from
-- the side `n` points to, + = to the left); its image's top is up (lying flat: toward -Z of the world).
local function standFrame(p: Vector3, n: Vector3, angle: number): CFrame
	local e = eye()
	local side = if e and (e - p):Dot(n) < 0 then -1 else 1
	local y = n * side
	local ref = if math.abs(y.Y) > 0.98 then Vector3.new(0, 0, -1) else Vector3.yAxis
	return CFrame.fromMatrix(p, ref:Cross(y).Unit, y) * CFrame.Angles(0, angle * side, 0)
end

-- An image of `key` (ring, swirl, rays, slashBold, a rune...) of `radius` standing at `at` (a point or a moving one):
--   SgKit.standDisc(chest, "swirl", 3, GOLD, { normal = look, roll = 9, seconds = 0.5, from = 0.4 })
function SgKit.standDisc(
	at: Vector3 | () -> Vector3?,
	key: string,
	reach: number,
	color: Color3,
	opts: StandOpts?
): () -> ()
	local o: StandOpts = opts or {}
	local radius = rimmed(key, reach, o.edge)
	local seconds = o.seconds or 0.6
	local from = o.from or 1
	local grow = math.max(0.01, (o.grow or 0.2) * seconds)
	local facing = o.normal
	return standing(key, color, seconds, o.fadeIn or 0.02, o.alpha or 0.05, function(t: number)
		local p = if type(at) == "function" then at() else at
		if not p or (o.live and not o.live()) then
			return nil, 0, 0
		end
		local n: Vector3? = if type(facing) == "function" then facing() else facing
		if not n then
			local e = eye()
			n = if e then e - p else Vector3.zAxis
		end
		local v = n :: Vector3
		if v.Magnitude < 1e-3 then
			return nil, 0, 0
		end
		local g = math.clamp(t / grow, 0, 1)
		local s = radius * 2 * (from + (1 - from) * (1 - (1 - g) * (1 - g)))
		local angle = if o.turn then math.rad(o.turn(t)) else math.rad(o.angle or 0) + (o.roll or 0) * t
		return standFrame(p, v.Unit, angle), s, s * (o.aspect or 1)
	end, o)
end

export type PlateOpts = {
	seconds: number?, -- whole life (default 0.8)
	rise: number?, -- seconds it takes to shoot up from its base (default 0.08)
	alpha: number?, -- default 0.45
	key: string?, -- texture of the sheet (default beamHoly: upright streaks of light)
	rim: Color3?, -- the bright top edge (default the colour toward white); its width is rimWidth
	rimWidth: number?, -- default 0.16
	sides: boolean?, -- bright side edges too (two beams more)
	live: (() -> boolean)?,
}

-- An upright sheet of light `width` x `height` on `base` (a frame on the ground, facing along its look; or a moving one):
--   SgKit.plate(CFrame.lookAt(g, g + look), 5, 6, GOLD, { seconds = 1, sides = true })
function SgKit.plate(
	base: CFrame | () -> CFrame?,
	width: number,
	height: number,
	color: Color3,
	opts: PlateOpts?
): () -> ()
	local o: PlateOpts = opts or {}
	local seconds = o.seconds or 0.8
	local rise = math.max(0.01, o.rise or 0.08)
	local alpha = o.alpha or 0.45
	local stopped = false
	local started = Clock.now()
	local function frame(): CFrame?
		if stopped or (o.live and not o.live()) then
			return nil
		end
		return if type(base) == "function" then base() else base
	end
	local function high(t: number): number
		local g = math.clamp(t / rise, 0, 1)
		return height * (0.08 + 0.92 * (1 - (1 - g) * (1 - g)))
	end
	local stop = standing(o.key or "beamHoly", color, seconds, 0.02, alpha, function(t: number)
		local f = frame()
		if not f then
			return nil, 0, 0
		end
		local h = high(t)
		-- the texture's streaks run along its width: turned a quarter, they stand
		return standFrame(f.Position + f.UpVector * h / 2, f.LookVector, math.pi / 2), h, width
	end)
	local rim = o.rim or SgKit.lighten(color, 0.4)
	local function edge(ax: number, bx: number, ay: number)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", rim, {
			core = true,
			width = o.rimWidth or 0.16,
			seconds = seconds,
			hold = 0.5,
			brightness = 1.3,
			follow = function(): (Vector3?, Vector3?)
				local f = frame()
				if not f then
					return nil, nil
				end
				local h = high(Clock.now() - started)
				local function point(x: number, y: number): Vector3
					return f.Position + f.RightVector * x * width / 2 + f.UpVector * y * h
				end
				return point(ax, ay), point(bx, 1)
			end,
		})
	end
	edge(-1, 1, 1)
	if o.sides then
		edge(-1, -1, 0)
		edge(1, 1, 0)
	end
	return function()
		stopped = true
		stop()
	end
end

export type ShellOpts = {
	width: number?, -- default 0.18
	seconds: number?, -- whole life (default 1)
	grow: number?, -- seconds each line takes to draw itself from its first point (default 0.12)
	step: number?, -- seconds between the lines' starts (default 0: together)
	hold: number?, -- share of the life at full show (default 0.6)
	alpha: number?,
	brightness: number?, -- default 1.3
	emission: number?,
	simple: boolean?, -- every second line
	live: (() -> boolean)?,
}

-- Curved lines, one beam each, through lists of points in the frame of `at` (a point, a frame, or a moving frame: a cage
-- that follows its prisoner). A list should bend less than half a turn:
--   SgKit.shell(CFrame.new(feet), SgKit.ribs(3, 5, 6), ICE, { grow = 0.15, step = 0.03 })
function SgKit.shell(at: Point | Follow, lists: { { Vector3 } }, color: Color3, opts: ShellOpts?): () -> ()
	local o: ShellOpts = opts or {}
	local seconds = o.seconds or 1
	local grow = math.max(0.01, o.grow or 0.12)
	local stopped = false
	local function frame(): CFrame?
		if stopped or (o.live and not o.live()) then
			return nil
		end
		if type(at) == "function" then
			return at()
		end
		return if typeof(at) == "CFrame" then at else CFrame.new(at :: Vector3)
	end
	local window = preview()
	for i, points in lists do
		if o.simple and i % 2 == 0 then
			continue
		end
		local line = SgKit.curve(points)
		local function world(u: number): Vector3?
			local f = frame()
			return if f then f:PointToWorldSpace(line(u)) else nil
		end
		local look: BeamOpts = {
			core = true,
			width = o.width or 0.18,
			seconds = seconds,
			hold = o.hold or 0.6,
			alpha = o.alpha or 0.05,
			brightness = o.brightness or 1.3,
			emission = o.emission,
		}
		Clock.after((o.step or 0) * (i - 1), function()
			if window then
				-- (the window's lines are straight: a curve in four)
				for k = 1, 4 do
					local piece = table.clone(look)
					piece.follow = function(): (Vector3?, Vector3?)
						return world((k - 1) / 4), world(k / 4)
					end
					SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, piece)
				end
				return
			end
			look.path = { fn = world, u0 = 0, u1 = 1, grow = grow }
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, look)
		end)
	end
	return function()
		stopped = true
	end
end

-- The ribs of a dome for SgKit.shell: `n` lines from the ground at `radius` up to the crown at `height`, closing to `top`
-- (a share of the radius: 1 = the straight bars of a cage), twisted by `twist` degrees on their way.
function SgKit.ribs(radius: number, height: number, n: number, top: number?, twist: number?): { { Vector3 } }
	local lists = {}
	local crown = top or 0.1
	for i = 1, n do
		local list = {}
		for k = 0, 4 do
			local u = k / 4
			local a = (i - 1) / n * math.pi * 2 + math.rad(twist or 0) * u
			local r = radius * (crown + (1 - crown) * math.cos(u * math.pi / 2))
			table.insert(list, Vector3.new(math.cos(a) * r, height * math.sin(u * math.pi / 2), math.sin(a) * r))
		end
		table.insert(lists, list)
	end
	return lists
end

export type FurrowOpts = {
	width: number?, -- of the dark crack (default 0.7); the glow in it is 0.45 of that
	seconds: number?, -- how long the glow lives after it opened (default 1)
	run: number?, -- seconds the crack takes to run from a to b (default 0.12)
	pieces: number?, -- default 3 (two beams each)
	jag: number?, -- sideways, studs (default 0.5)
	crack: Color3?, -- default a dark brown
	cold: Color3?, -- the glow as it dies (default a dark ember)
	embers: number?, -- sparks rising from it while it glows, per second (default 24; 0 = none)
	simple: boolean?,
}

local CRACK = Color3.fromHex("#1C1512")
local COLD = Color3.fromHex("#7A3A18")

-- A jagged crack running over the ground from a to b, glowing with `hot` and cooling:
--   SgKit.furrow(feet, feet + look * 9, EMBER, { pieces = 3, seconds = 1.2 })
function SgKit.furrow(a: Vector3, b: Vector3, hot: Color3, opts: FurrowOpts?)
	local o: FurrowOpts = opts or {}
	local lift = Vector3.new(0, 0.12, 0)
	local pieces = o.pieces or 3
	local side = kit.flat(b - a):Cross(Vector3.yAxis)
	local across = if side.Magnitude > 1e-3 then side.Unit else Vector3.xAxis
	local points = {}
	for i = 0, pieces do
		local off = if i == 0 or i == pieces then 0 else (o.jag or 0.5) * (if i % 2 == 0 then 1 else -1)
		points[i + 1] = kit.ground(a:Lerp(b, i / pieces) + across * off * rng:NextNumber(0.6, 1.1)) + lift
	end
	local seconds = o.seconds or 1
	local run = o.run or 0.12
	local width = o.width or 0.7
	for i = 1, pieces do
		local p, q = points[i], points[i + 1]
		Clock.after(run * (i - 1) / pieces, function()
			local function piece(w: number, color: Color3, to: Color3, emission: number, up: number, life: number)
				SgKit.beam(p, q, "trailSoft", color, {
					core = true,
					width = w,
					seconds = life + run,
					path = {
						fn = function(u: number): Vector3?
							return p:Lerp(q, u) + Vector3.new(0, up, 0)
						end,
						u0 = 0,
						u1 = 1,
						grow = run / pieces,
					},
					trail = life,
					to = to,
					taper = 0.35,
					emission = emission,
					brightness = 1.2,
					hold = 0.6,
				})
			end
			piece(width, o.crack or CRACK, o.crack or CRACK, 0, 0, seconds * 1.25)
			piece(width * 0.45, hot, o.cold or COLD, 0.8, 0.03, seconds)
		end)
	end
	local rate = o.embers or 24
	if rate > 0 then
		local started = Clock.now()
		SgKit.stream(
			function(): CFrame?
				local far = math.clamp((Clock.now() - started) / run, 0.05, 1)
				return CFrame.new(a:Lerp(b, rng:NextNumber(0, far)) + lift)
			end,
			"spark",
			hot,
			rate,
			seconds * 0.7,
			{
				speed = { 1, 4 },
				spread = 30,
				life = { 0.4, 0.8 },
				size = { 0.24, 0 },
				accel = Vector3.new(0, 4, 0),
				simple = o.simple,
			}
		)
	end
end

export type ChainOpts = {
	seconds: number?, -- default 0.8
	link: number?, -- size of a link (default 0.7)
	gap: number?, -- studs between the links' middles (default 0.85 of a link)
	sag: number?, -- studs it hangs in the middle (default 0)
	hold: number?, -- share of the life at full show (default 0.7)
	core: Color3?, -- the line through the links (default the colour); its width is coreWidth
	coreWidth: number?, -- default 0.12
	throw: number?, -- seconds it takes to fly from a to b (default 0: whole at once)
	key: string?, -- the link's texture (default ring); "" = a plain rope
	emission: number?,
	simple: boolean?, -- (nothing more to save: two beams whatever the length)
}

local CHAIN_BEAT = 0.05 -- the skills window: seconds between two drawings of the links (they live a little longer)
local CHAIN_LINKS = 26 -- at most, there

-- Links along a line between two points, moving with them (`ends` answering nil ends it): the link's image tiled along a
-- beam, so the links lie on the line however fast it moves (until 2026-12-23 particles redrawn every 0.05 s, left behind):
--   SgKit.chain(function() return hand(), chest() end, GOLD, { seconds = 1.2, sag = 0.8 })
function SgKit.chain(ends: () -> (Vector3?, Vector3?), color: Color3, opts: ChainOpts?)
	local o: ChainOpts = opts or {}
	local seconds = o.seconds or 0.8
	local link = o.link or 0.7
	local gap = o.gap or link * 0.85
	local throw = o.throw or 0
	local sag = o.sag or 0
	local started = Clock.now()
	local function span(): (Vector3?, Vector3?)
		local a, b = ends()
		if not a or not b then
			return nil, nil
		end
		local g = if throw > 0 then math.clamp((Clock.now() - started) / throw, 0.02, 1) else 1
		return a, a:Lerp(b, g)
	end
	local function on(a: Vector3, b: Vector3, u: number): Vector3
		return a:Lerp(b, u) - Vector3.new(0, sag * 4 * u * (1 - u), 0)
	end
	local window = preview()
	local function draw(key: string, tint: Color3, line: BeamOpts)
		line.seconds = seconds
		line.hold = o.hold or 0.7
		line.brightness = 1.2
		line.emission = o.emission or 0.6
		if sag > 0 and not window then
			line.path = {
				fn = function(u: number): Vector3?
					local a, b = span()
					return if a and b then on(a, b, u) else nil
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			}
		else
			line.follow = span
		end
		SgKit.beam(Vector3.zero, Vector3.zero, key, tint, line)
	end
	draw("trailSoft", o.core or color, { core = true, width = o.coreWidth or 0.12 })
	local key = o.key or "ring"
	if key == "" then
		return
	end
	if not window then
		draw(key, color, { width = link, wrap = gap })
		return
	end
	-- (the window's lines stretch one image over their whole length: single links there)
	local look: EmitOpts = {
		speed = { 0, 0 },
		life = { CHAIN_BEAT * 1.5, CHAIN_BEAT * 1.5 },
		size = { link, link },
		alpha = { 0.05, 0.25 },
		emission = o.emission or 0.6,
	}
	local nextAt = 0
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		local a, b = span()
		if not a or not b then
			return false
		end
		if t < nextAt then
			return nil
		end
		nextAt = t + CHAIN_BEAT
		local n = math.clamp(math.floor((b - a).Magnitude / gap), 1, CHAIN_LINKS)
		for i = 0, n do
			ViewportFx.burst(CFrame.new(on(a, b, i / n)), key, color, 1, look :: any)
		end
		return nil
	end)
end

export type ZigzagOpts = {
	pieces: number?, -- straight pieces, one beam each (default 3; `simple`: at most 2)
	jag: number?, -- studs each kink is thrown to its side (default 0.16 of the length)
	width: number?, -- at the start (default 0.5; it narrows by a third toward the end)
	point: boolean?, -- the last piece runs out to a sharp end (default true)
	seconds: number?, -- default 0.1: lightning is there and gone, strike again instead of holding it
	hold: number?, -- default 0.55
	brightness: number?, -- default 1.15
	emission: number?, -- default 0.65
	simple: boolean?,
}

-- A broken line a -> b with hard kinks, thrown to one side and the other (SgKit.bolt bends softly):
--   SgKit.zigzag(tip, chest, STORM_VIOLET, { pieces = 3, width = 0.6 })
function SgKit.zigzag(a: Vector3, b: Vector3, color: Color3, opts: ZigzagOpts?)
	local o: ZigzagOpts = opts or {}
	local dir = b - a
	if dir.Magnitude < 0.3 then
		return
	end
	local n = math.max(1, math.floor(o.pieces or 3))
	if o.simple then
		n = math.min(n, 2)
	end
	local jag = o.jag or dir.Magnitude * 0.16
	local width = o.width or 0.5
	local side = dir:Cross(Vector3.yAxis)
	side = if side.Magnitude > 1e-3 then side.Unit else Vector3.xAxis
	local sign = if rng:NextNumber() < 0.5 then -1 else 1
	local from = a
	for i = 1, n do
		local to = b
		if i < n then
			local off = (side + Vector3.yAxis * rng:NextNumber(-0.3, 0.9)) * jag * sign * rng:NextNumber(0.8, 1.2)
			to = a + dir * (i / n + rng:NextNumber(-0.06, 0.06)) + off
			sign = -sign
		end
		SgKit.beam(from, to, "trailSoft", color, {
			core = true,
			width = width * (1 - 0.35 * (i - 1) / n),
			width1 = if i == n and o.point ~= false then 0.06 else width * (1 - 0.35 * i / n),
			seconds = o.seconds or 0.1,
			hold = o.hold or 0.55,
			brightness = o.brightness or 1.15,
			emission = o.emission or 0.65,
		})
		from = to
	end
end

export type SpikeOpts = {
	seconds: number?, -- whole life (default 0.5)
	hold: number?, -- share of it at full show (default 0.95: it breaks off, it does not melt)
	grow: number?, -- seconds it takes to shoot out of its root (default 0: there at once)
	from: number?, -- studs along the way its root starts at (default 0)
	shoulder: number?, -- where it is widest, a share of its length (default none: at the root); one beam more
	spine: Color3?, -- a bright line inside it; one beam more
	alpha: number?,
	emission: number?, -- default 0.4: a body of colour
	brightness: number?, -- default 1.1
}

-- A thorn, fang, needle or icicle `length` long and `width` wide, sharp at its end, held to `at` (a point, or a moving one:
-- a body that walks on with it) and pointing along `dir`:
--   SgKit.spike(wound, UP + look * 0.4, 4, 1.1, ICE, { grow = 0.05, seconds = 0.45 })
function SgKit.spike(
	at: Vector3 | () -> Vector3?,
	dir: Vector3 | () -> Vector3?,
	length: number,
	width: number,
	color: Color3,
	opts: SpikeOpts?
)
	local o: SpikeOpts = opts or {}
	local grow = o.grow or 0
	local first = o.from or 0
	local started = Clock.now()
	local function layer(u0: number, u1: number, w0: number, w1: number, tint: Color3, emission: number)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", tint, {
			core = true,
			width = w0,
			width1 = w1,
			seconds = o.seconds or 0.5,
			hold = o.hold or 0.95,
			alpha = o.alpha,
			brightness = o.brightness or 1.1,
			emission = emission,
			follow = function(): (Vector3?, Vector3?)
				local p: Vector3? = if type(at) == "function" then at() else at
				local d: Vector3? = if type(dir) == "function" then dir() else dir
				if not p or not d or d.Magnitude < 1e-3 then
					return nil, nil
				end
				local g = if grow > 0 then math.clamp((Clock.now() - started) / grow, 0.1, 1) else 1
				local along = d.Unit
				return p + along * (first + length * u0 * g), p + along * (first + length * u1 * g)
			end,
		})
	end
	local body = o.emission or 0.4
	local shoulder = o.shoulder
	if shoulder and shoulder > 0 then
		layer(0, shoulder, width * 0.15, width, color, body)
		layer(shoulder, 1, width, 0.04, color, body)
	else
		layer(0, 1, width, 0.04, color, body)
	end
	local spine = o.spine
	if spine then
		layer(0, 0.85, width * 0.22, 0.05, spine, math.max(body, 0.9))
	end
end

export type BallOpts = {
	core: Color3?, -- the light inside (default the colour toward white)
	key: string?, -- texture of the ball's body (default glow; fire, snowflake, spark, star...)
	rate: number?, -- body particles per second (default 40)
	body: EmitOpts?, -- more about the body's particles
	swirl: string?, -- an image turning on its face, always toward the camera (default swirl; "" = none)
	swirlColor: Color3?,
	roll: number?, -- rad/s of that image (default 7)
	swell: number?, -- seconds it takes to grow to its size (default 0.15)
	simple: boolean?,
	live: (() -> boolean)?,
}

-- One ball of `radius` gliding along `path(u)` for `seconds`: made once, by the first wave; later waves add only their
-- own bursts at the ball (the second result follows it):
--   local stop, at = SgKit.rollingBall(SgKit.line(from, to), 4, 1.6, ICE, { key = "snowflake" })
function SgKit.rollingBall(
	path: (u: number) -> Vector3?,
	seconds: number,
	radius: number,
	color: Color3,
	opts: BallOpts?
): (() -> (), () -> Vector3?)
	local o: BallOpts = opts or {}
	local started = Clock.now()
	local stopped = false
	local function at(): Vector3?
		local t = Clock.now() - started
		if stopped or t > seconds or (o.live and not o.live()) then
			return nil
		end
		return path(math.clamp(t / seconds, 0, 1))
	end
	local function follow(): CFrame?
		local p = at()
		return if p then CFrame.new(p) else nil
	end
	local body: EmitOpts = {
		speed = { 0, 0.4 },
		life = { 0.22, 0.34 },
		area = Vector3.one * radius * 1.1,
		shape = "sphere",
		size = { radius * 1.3, radius * 0.7 },
		alpha = { 0.35, 1 },
		rot = { 0, 360 },
		rotSpeed = { -120, 120 },
		locked = true,
		simple = o.simple,
	}
	for k, v in (o.body or {}) :: any do
		(body :: any)[k] = v
	end
	SgKit.stream(follow, "glow", o.core or SgKit.lighten(color, 0.4), 12, seconds, {
		speed = { 0, 0 },
		life = { 0.18, 0.24 },
		size = { radius * 2, radius * 2.3 },
		alpha = { 0.45, 0.9 },
		locked = true,
		emission = 0.7,
		simple = o.simple,
	})
	SgKit.stream(follow, o.key or "glow", color, o.rate or 40, seconds, body)
	local image = o.swirl or "swirl"
	if image ~= "" then
		SgKit.standDisc(at, image, radius * 1.15, o.swirlColor or color, {
			seconds = seconds,
			roll = o.roll or 7,
			from = 0.3,
			grow = math.clamp((o.swell or 0.15) / seconds, 0.01, 1),
			alpha = 0.25,
		})
	end
	return function()
		stopped = true
	end, at
end

-- One shot as `ride` may want to know it.
export type Shot = {
	from: Vector3, -- where it left
	to: Vector3, -- where the target stood then
	path: (u: number) -> Vector3, -- its course between them (u 0..1), as it was at the start
	n: number, -- which shot of the cast (1 = the first): lean, bend or colour every second one the other way
	el: string?, -- the shot's element (SkillFxKit.schoolOf gives its look); nil without one
}

-- What draws a flight. `track(a, b)(u)`: the course from the start to where the target is now (u 0..1 of the flight).
export type Track = (a: Vector3, b: Vector3) -> (u: number) -> Vector3?
export type FlightLook = {
	shape: string?, -- a body of Vfx/Library.projectile ("arrow", "rock"...; default none: `ride` draws everything)
	trail: string?, -- the body's trail texture (default trailSoft)
	size: number?, -- of the body, times the entry's size (default 1)
	color: Color3?, -- default the skill's
	-- called once at the start: `at` is the moving frame (looking along the course), nil from the arrival; `seconds` the
	-- flight's time, `size` the entry's, `shot` the rest (a function without it is fine)
	ride: ((at: Follow, seconds: number, color: Color3, size: number, simple: boolean, shot: Shot) -> ())?,
	arrive: ((at: Vector3, color: Color3) -> ())?, -- extra, just before the skill's impact pieces
}
type FlightOpts = {
	size: number,
	simple: boolean,
	maxTime: number,
	speed: number,
	count: number?,
	n: number?,
	el: string?,
	onArrive: (at: Vector3) -> (),
}

-- A flight for a SkillFx module's `flights` (SkillVfx entry.flight): the course is the skill's own, the time is exactly the
-- plain projectile's (distance / speed, capped), because Library.projectile flies it, so the blow lands with the damage:
--   flights.x_flight = SgKit.flight(function(a, b) return SgKit.arc(a, b, 2) end, { ride = function(at, seconds) ... end })
function SgKit.flight(track: Track?, look: FlightLook)
	return function(from: Vector3, target: Model | Vector3, color: Color3, o: FlightOpts)
		local tint = look.color or color
		local frame: CFrame? = CFrame.new(from)
		local function course(a: Vector3, b: Vector3, u: number): Vector3
			local along = if track then track(a, b) else nil
			local p = (if along then along(u) else nil) or a:Lerp(b, u)
			local q = (if along then along(math.min(1, u + 0.03)) else nil) or b
			frame = if (q - p).Magnitude > 1e-3 then CFrame.lookAt(p, q) else CFrame.new(p)
			return p
		end
		local goal = if typeof(target) == "Vector3" then target else kit.centre(target :: Model)
		local seconds = math.clamp((goal - from).Magnitude / o.speed, 0.05, o.maxTime)
		course(from, goal, 0)
		if look.ride then
			look.ride(
				function(): CFrame?
					return frame
				end,
				seconds,
				tint,
				o.size,
				o.simple,
				{
					from = from,
					to = goal,
					path = function(u: number): Vector3
						local along = if track then track(from, goal) else nil
						return (if along then along(u) else nil) or from:Lerp(goal, u)
					end,
					n = o.n or 1,
					el = o.el,
				}
			)
		end
		Library.projectile(from, target, (look.shape or "orb") :: any, tint, {
			size = o.size * (look.size or 1),
			speed = o.speed,
			simple = o.simple,
			maxTime = o.maxTime,
			trail = look.trail,
			hidden = look.shape == nil,
			path = course,
			onArrive = function(at: Vector3)
				frame = nil
				if look.arrive then
					look.arrive(at, tint)
				end
				o.onArrive(at)
			end,
		})
	end
end

-- The same with the arrow's own body (the Hunter's shots): a course other than the straight line (nil = straight).
function SgKit.arrowFlight(track: Track?, look: FlightLook?)
	local l: FlightLook = if look then table.clone(look) else {}
	l.shape = l.shape or "arrow"
	l.trail = l.trail or "trailStreak"
	return SgKit.flight(track, l)
end

return SgKit
