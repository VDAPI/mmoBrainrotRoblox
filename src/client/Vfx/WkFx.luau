--!strict
-- The buff loops and the small basic-attack pieces of walka-wk (owner 2026-10-20), built from Vfx/Library.kit (the pooled
-- holders, the device limits, the effect clock, the low-quality halving) and plain pooled parts, so AnimLab freezes them
-- like every other effect and nothing is created per frame. (The skill pieces that lived here are gone: every skill draws
-- its own look, Vfx/SkillFx/<id>.)
--   crit       a critical blow (basic attacks and skills): a big star, radial streaks and a small ring
--   chips      a few rock chunks knocked out of the ground by a heavy head
--   holyTap    a small gold ring of light facing the attacker (basic attacks of holy weapons)
--   loop       a buff loop that lasts until the returned stop (Data/StatusAuras styles with `wk`, client/Vfx/StatusAura):
--              rage: embers rising, a red rune under the feet, a light pulsing like a heartbeat; holy: motes of light
--              rising, the Cleric's rune turning under the feet, a soft light; guard: shield plates orbiting the body
-- Owner 2026-12-07 (Data/VfxMeshes, Vfx/MeshFx): Blender meshes first where they are imported (the standing ring fx_ring,
-- the loops' rune, flames, spiral and dome); the old look stays without them.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Clock = require(script.Parent.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local Library = require(script.Parent.Library)
local MeshFx = require(script.Parent.MeshFx)
local Pool = require(script.Parent.Pool)
local Textures = require(script.Parent.Textures)
local VfxMeshes = require(ReplicatedStorage.Shared.Data.VfxMeshes)

local kit = Library.kit
local kp = kit.kp
local tween = kit.tween

local WkFx = {}

local rng = Random.new()
local WHITE = Color3.new(1, 1, 1)
local ROCK = Color3.fromHex("#6E6256")
local ROCK_DARK = Color3.fromHex("#4A4038")
local GRAVITY = 70 -- studs/s² of the rock chunks (heavier than the particle chips: they read as stone)
local MESH = VfxMeshes.pieces

-- Low quality (Library's rule: settings.quality == "low").
local function low(): boolean
	return kit.lowQuality()
end

local function lerpWhite(color: Color3, share: number): Color3
	return color:Lerp(WHITE, share)
end

local function rootOf(model: Model?): BasePart?
	if not model or not model.Parent then
		return nil
	end
	local root = model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- Rock chunks ------------------------------------------------------------------------------------------------------

-- `count` chunks thrown from `base` (on the ground) up and out on ballistic arcs: they tumble, hit the ground once,
-- bounce low, roll a moment and sink away. Plain parts on the shared ticker.
local function chunks(base: Vector3, count: number, power: number, spread: number, tint: Color3)
	local floor = base.Y
	for _ = 1, count do
		local size = rng:NextNumber(0.35, 0.85) * math.clamp(power, 0.6, 1.6)
		local color = ROCK:Lerp(ROCK_DARK, rng:NextNumber()):Lerp(tint, 0.08)
		local p = Pool.part(
			"Block",
			color,
			Vector3.new(size, size * rng:NextNumber(0.6, 1), size * rng:NextNumber(0.7, 1.2)),
			Enum.Material.Slate,
			0
		)
		local a = rng:NextNumber(0, math.pi * 2)
		local out = Vector3.new(math.cos(a), 0, math.sin(a))
		local pos = base + out * rng:NextNumber(0, spread * 0.4) + Vector3.new(0, size * 0.5, 0)
		local vel = out * rng:NextNumber(5, 13) * power + Vector3.new(0, rng:NextNumber(14, 24) * power, 0)
		local spin = Vector3.new(rng:NextNumber(-12, 12), rng:NextNumber(-12, 12), rng:NextNumber(-12, 12))
		local turn = CFrame.Angles(rng:NextNumber(0, 6), rng:NextNumber(0, 6), rng:NextNumber(0, 6))
		local bounced = false
		local last = Clock.now()
		local started = last
		local resting: number? = nil
		p.CFrame = CFrame.new(pos) * turn
		kit.animate(function(now: number): boolean
			if not p.Parent then
				return true
			end
			local dt = math.min(0.05, now - last)
			last = now
			if resting then
				if now - resting > 0.5 then
					tween(p, 0.35, { Transparency = 1, Size = p.Size * 0.4 })
					Pool.later(p, 0.4)
					return true
				end
				return false
			end
			vel -= Vector3.new(0, GRAVITY * dt, 0)
			pos += vel * dt
			turn = turn * CFrame.Angles(spin.X * dt, spin.Y * dt, spin.Z * dt)
			if pos.Y <= floor + p.Size.Y * 0.5 and vel.Y < 0 then
				pos = Vector3.new(pos.X, floor + p.Size.Y * 0.5, pos.Z)
				if bounced or now - started > 1.6 then
					resting = now
				else
					bounced = true
					vel = Vector3.new(vel.X * 0.45, -vel.Y * 0.3, vel.Z * 0.45)
					spin *= 0.4
				end
			end
			p.CFrame = CFrame.new(pos) * turn
			return false
		end)
	end
end

-- A ring of force standing up at `at`, its face towards `towards` (the attacker / the camera side).
local function standingRing(at: Vector3, towards: Vector3, size: number, color: Color3, seconds: number, key: string?)
	-- owner 2026-12-07: the Blender ring stood up facing the attacker (its band where the image's band was)
	if
		(key == nil or key == "ring")
		and MeshFx.play("fx_ring", MeshFx.facing(at, towards), {
			measure = size * 0.4,
			color = color,
			seconds = seconds,
		})
	then
		return
	end
	local d = towards - at
	local look = if d.Magnitude > 0.05 then d.Unit else Vector3.zAxis
	-- the holder's top face (the image) turned to look at the attacker: +Y onto `look`
	local frame = CFrame.lookAt(at, at - look) * CFrame.Angles(math.pi / 2, 0, 0)
	local holder, image = kit.surfaceAt(key or "ring", frame, size * 0.25, color)
	if not holder or not image then
		return
	end
	image.ImageTransparency = 0.05
	tween(holder, seconds, { Size = Vector3.new(size, 0.05, size) }, Enum.EasingStyle.Quart, Enum.EasingDirection.Out)
	tween(image, seconds, { ImageTransparency = 1 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
	Pool.holderLater(holder, seconds + 0.05)
end

-- The core of a critical blow at `at` (towards = the attacker): a big star, radial streaks and a small standing ring.
function WkFx.crit(at: Vector3, towards: Vector3?, color: Color3, simple: boolean)
	Library.impactFlash(at, 4.2, lerpWhite(color, 0.15), { simple = simple, key = "hitStar" })
	local count = if simple or low() then 4 else 9
	local turn = rng:NextNumber(0, math.pi * 2)
	local face = if towards then towards - at else Vector3.zAxis
	local look = if face.Magnitude > 0.05 then face.Unit else Vector3.zAxis
	local frame = CFrame.lookAt(at, at + look)
	for i = 1, count do
		local a = turn + (i / count) * math.pi * 2
		local out = (frame.RightVector * math.cos(a) + frame.UpVector * math.sin(a) + look * 0.35).Unit
		local streak = Pool.part("Block", lerpWhite(color, 0.4), Vector3.new(0.1, 0.1, 0.6), Enum.Material.Neon, 0)
		streak.CFrame = CFrame.lookAt(at + out * 0.4, at + out * 2)
		local length = rng:NextNumber(2.2, 3.6)
		tween(streak, 0.18, {
			CFrame = CFrame.lookAt(at + out * (1 + length * 0.6), at + out * (2 + length)),
			Size = Vector3.new(0.05, 0.05, length),
			Transparency = 1,
		}, Enum.EasingStyle.Quart, Enum.EasingDirection.Out)
		Pool.later(streak, 0.22)
	end
	if towards then
		standingRing(at, towards, 5.5, lerpWhite(color, 0.3), 0.22)
	end
end

-- Basic attacks (CombatFxController): a few chips knocked out of the ground under `at` by a heavy head.
function WkFx.chips(at: Vector3, count: number)
	chunks(kit.ground(at), count, 0.6, 1.5, ROCK)
end

-- Basic attacks of holy weapons: a small gold ring of light at `at` facing the attacker.
local HOLY_TAP = Color3.fromHex("#FFE7A0")
function WkFx.holyTap(at: Vector3, towards: Vector3, simple: boolean)
	if simple then
		return
	end
	standingRing(at, towards, 4, HOLY_TAP, 0.25)
end

-- Loops -------------------------------------------------------------------------------------------------------------

-- A part that follows the model's root every frame for `seconds` (then `finish` takes everything down). Returns the
-- part (anchored, invisible) or nil without a root.
local function follower(
	model: Model?,
	seconds: number,
	step: ((root: BasePart, t: number, holder: BasePart) -> ())?,
	finish: () -> (),
	ended: { stop: boolean }?
): BasePart?
	local root = rootOf(model)
	if not root then
		return nil
	end
	local holder = Pool.part("Block", WHITE, Vector3.new(2.5, 4, 2.5), Enum.Material.SmoothPlastic, 1)
	holder.CFrame = root.CFrame
	local started = Clock.now()
	kit.animate(function(now: number): boolean
		local t = now - started
		if not root.Parent or not holder.Parent or t >= seconds or (ended and ended.stop) then
			finish()
			if holder.Parent then
				-- emitters stop and their particles live out before the part goes back
				for _, child in holder:GetChildren() do
					if child:IsA("ParticleEmitter") then
						child.Enabled = false
					elseif child:IsA("PointLight") then
						child:Destroy()
						Pool.dropLight()
					end
				end
				Pool.later(holder, 1.6)
			end
			return true
		end
		holder.CFrame = root.CFrame
		if step then
			step(root, t, holder)
		end
		return false
	end)
	return holder
end

-- A rate emitter of a loop on `holder` (none far away / on low quality); the texture when it loaded.
local function loopEmitter(
	holder: BasePart,
	key: string,
	color: Color3,
	rate: number,
	o: { [string]: any }
): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Color = ColorSequence.new(color, o.to or color)
	e.Rate = rate * (if low() then Config.Vfx.lowParticles else 1)
	e.Lifetime = NumberRange.new(o.lifeMin or 0.6, o.lifeMax or 1.1)
	e.Speed = NumberRange.new(o.speedMin or 1, o.speedMax or 3)
	e.SpreadAngle = Vector2.new(o.spread or 20, o.spread or 20)
	e.Acceleration = o.accel or Vector3.zero
	e.Drag = o.drag or 0
	e.Size = o.sizeSeq or NumberSequence.new(0.4, 0)
	e.Transparency = o.transparency or NumberSequence.new(0.2, 1)
	e.Rotation = o.rotation or NumberRange.new(0)
	e.RotSpeed = o.rotSpeed or NumberRange.new(0)
	e.EmissionDirection = Enum.NormalId.Top
	e.LightEmission = 1
	e.LightInfluence = 0
	e.LockedToPart = false
	if o.orient == "parallel" then
		e.Orientation = Enum.ParticleOrientation.VelocityParallel
	end
	Textures.particle(e, key, o.emission)
	e.Parent = holder
	Clock.track(e)
	return e
end

-- A pulsing light on a loop's holder (the device budget; none on low quality / far away).
local function loopLight(holder: BasePart, color: Color3, range: number): PointLight?
	if low() or not Pool.takeLight() then
		return nil
	end
	local l = Instance.new("PointLight")
	l.Color = color
	l.Range = range
	l.Brightness = 1
	l.Shadows = false
	l.Parent = holder
	return l
end

-- A rune under the feet that follows and turns, fading in and out. Returns (holder, image) or nil.
local function footRune(key: string, size: number, color: Color3): (BasePart?, ImageLabel?)
	local holder, image = kit.surfaceAt(key, CFrame.new(), size, color)
	if image then
		image.ImageTransparency = 1
	end
	return holder, image
end

-- Owner 2026-12-07: a loop on `model` that lasts until the returned stop is called (as long as the buff,
-- client/Vfx/StatusAura): the stop fades it out over 0.4 s.
function WkFx.loop(model: Model, style: string, color: Color3, simple: boolean): () -> ()
	if style ~= "rage" and style ~= "holy" and style ~= "guard" then
		return function() end
	end
	local full = not simple and not low()
	-- the loop runs "forever" and fades out from the stop on
	local ended = { stop = false }
	local stoppedAt: number? = nil
	local meshStops: { () -> () } = {}
	local rune: BasePart?, runeImage: ImageLabel? = nil, nil
	-- owner 2026-12-07: the Blender rune under the feet, flames (rage), spiral (holy) or dome (guard) round the body
	-- (they end by themselves when the root goes)
	local runeStop: (() -> ())? = nil
	local root = rootOf(model)
	if root then
		local feet = CFrame.new(0, -MESH.feet, 0)
		local loop = MESH.loop
		if style ~= "guard" then
			runeStop = MeshFx.play("fx_rune", feet * CFrame.new(0, 0.1, 0), {
				measure = loop.rune,
				color = color,
				seconds = 0.35,
				spin = if style == "rage" then -0.8 else 0.5,
				follow = root,
				lasting = true,
			})
			if runeStop then
				table.insert(meshStops, runeStop)
			end
		end
		local name = if style == "rage" then "fx_flames" elseif style == "holy" then "fx_spiral" else "fx_shield"
		local shellStop = MeshFx.play(name, feet, {
			measure = if style == "rage" then loop.flames elseif style == "holy" then loop.spiral else loop.dome,
			height = if style == "rage" then loop.flameHeight elseif style == "holy" then loop.spiralHeight else nil,
			color = color,
			seconds = 0.35,
			spin = if style == "guard" then 0 else 1.2,
			follow = root,
			optional = true,
			simple = simple,
			lasting = true,
		})
		if shellStop then
			table.insert(meshStops, shellStop)
		end
	end
	if style ~= "guard" and not runeStop then
		rune, runeImage = footRune(if style == "rage" then "runeWarrior" else "runeCleric", 5, color)
	end
	local plates: { BasePart } = {}
	if style == "guard" then
		for _ = 1, if full then 3 else 2 do
			local plate = Pool.part("Cylinder", color, Vector3.new(0.15, 1.6, 1.6), Enum.Material.ForceField, 0)
			table.insert(plates, plate)
		end
	end
	local light: PointLight? = nil
	local holder = follower(model, math.huge, function(root: BasePart, t: number, _holder: BasePart)
		local fadeIn = math.clamp(t / 0.3, 0, 1)
		local fadeOut = 1
		local stopAt = stoppedAt
		if stopAt then
			local gone = math.clamp((Clock.now() - stopAt) / 0.4, 0, 1)
			fadeOut = 1 - gone
			if gone >= 1 then
				ended.stop = true
			end
		end
		local alpha = fadeIn * fadeOut
		if rune and runeImage then
			local feet = root.Position - Vector3.new(0, 2.9, 0)
			rune.CFrame = CFrame.new(feet) * CFrame.Angles(0, t * (if style == "rage" then -0.8 else 0.5), 0)
			local pulse = if style == "rage" then 0.5 + 0.5 * math.abs(math.sin(t * 4)) else 0.7 + 0.3 * math.sin(t * 2)
			runeImage.ImageTransparency = 1 - 0.75 * alpha * pulse
		end
		for i, plate in plates do
			local a = t * 2.4 + (i / #plates) * math.pi * 2
			local pos = root.Position
				+ Vector3.new(math.cos(a) * 2.4, 0.4 + 0.3 * math.sin(t * 3 + i), math.sin(a) * 2.4)
			-- the plate's face (the cylinder's axis) points out from the body
			plate.CFrame = CFrame.lookAt(pos, pos + (pos - root.Position)) * CFrame.Angles(0, math.pi / 2, 0)
			plate.Transparency = 1 - alpha
		end
		local l = light
		if l then
			-- rage: a heartbeat (two beats a second); holy and guard: a slow breath
			local beat = if style == "rage" then math.max(0, math.sin(t * 7)) ^ 4 else 0.5 + 0.5 * math.sin(t * 2.2)
			l.Brightness = (0.6 + 1.4 * beat) * alpha
		end
	end, function()
		if rune then
			Pool.releaseHolder(rune)
		end
		for _, plate in plates do
			Pool.release(plate)
		end
	end, ended)
	local function stop()
		if stoppedAt == nil then
			stoppedAt = Clock.now()
			for _, meshStop in meshStops do
				meshStop()
			end
			if not holder then
				ended.stop = true
			end
		end
	end
	if not holder then
		if rune then
			Pool.releaseHolder(rune)
		end
		for _, plate in plates do
			Pool.release(plate)
		end
		return stop
	end
	-- owner 2026-12-07: the motes show on low quality and far away too (fewer: loopEmitter scales them), so a buff is
	-- always visible while it lasts; only the light needs the full look
	do
		if style == "rage" then
			loopEmitter(holder, "spark", lerpWhite(color, 0.35), 18, {
				to = color,
				lifeMin = 0.5,
				lifeMax = 0.9,
				speedMin = 3,
				speedMax = 6,
				spread = 30,
				accel = Vector3.new(0, 4, 0),
				drag = 1,
				orient = "parallel",
				sizeSeq = NumberSequence.new({ kp(0, 0.18), kp(1, 0.04) }),
				transparency = NumberSequence.new({ kp(0, 0.1), kp(1, 1) }),
			})
		elseif style == "holy" then
			loopEmitter(holder, "glow", lerpWhite(color, 0.4), 10, {
				to = color,
				lifeMin = 0.9,
				lifeMax = 1.5,
				speedMin = 1,
				speedMax = 2.4,
				spread = 25,
				accel = Vector3.new(0, 1.2, 0),
				drag = 0.6,
				sizeSeq = NumberSequence.new({ kp(0, 0), kp(0.25, 0.45, 0.15), kp(1, 0) }),
				transparency = NumberSequence.new({ kp(0, 0.1), kp(1, 1) }),
			})
		else
			loopEmitter(holder, "glow", lerpWhite(color, 0.4), 5, {
				to = color,
				lifeMin = 0.7,
				lifeMax = 1.1,
				speedMin = 0.5,
				speedMax = 1.5,
				spread = 40,
				sizeSeq = NumberSequence.new({ kp(0, 0.35), kp(1, 0) }),
			})
		end
		if not simple then
			light = loopLight(holder, color, if style == "guard" then 8 else 12)
		end
	end
	return stop
end

return WkFx
