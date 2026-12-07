--!strict
-- A lasting aura of a status effect on a model (owner 2026-12-07, Data/StatusAuras): built from the style's parts
-- (a rune under the feet, a Blender shell round the body, particle emitters, pieces circling, arcs, a light), it
-- follows the model's root every frame until the returned stop is called, then fades out. The Warrior's and Cleric's
-- loop styles are WkFx's loops (the look the owner liked). Pooled parts and the effect clock (Vfx/Clock) only; far
-- away or on low quality (`simple`) fewer motes (owner 2026-12-07: still visible), no arcs and no light.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Clock = require(script.Parent.Clock)
local Library = require(script.Parent.Library)
local MeshFx = require(script.Parent.MeshFx)
local Pool = require(script.Parent.Pool)
local StatusAuras = require(ReplicatedStorage.Shared.Data.StatusAuras)
local Textures = require(script.Parent.Textures)
local VfxMeshes = require(ReplicatedStorage.Shared.Data.VfxMeshes)
local WkFx = require(script.Parent.WkFx)

local kit = Library.kit
local kp = kit.kp

local StatusAura = {}

local WHITE = Color3.new(1, 1, 1)
local STANDARD_HEIGHT = 5.8 -- studs of a standard character (the styles' sizes are for it)
local FEET = VfxMeshes.pieces.feet

-- The root part a model moves by (characters: HumanoidRootPart; monster looks: their primary part).
local function rootOf(model: Model): BasePart?
	local root = model:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return model.PrimaryPart
end

-- The model's size against a standard character and the drop from its root to its feet (studs).
local function measure(model: Model, root: BasePart): (number, number)
	if model:FindFirstChildOfClass("Humanoid") and model:FindFirstChild("HumanoidRootPart") then
		local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
		local drop = root.Size.Y / 2 + humanoid.HipHeight
		return math.clamp((drop + 2.9) / STANDARD_HEIGHT, 0.7, 4), if drop > 0.5 then drop else FEET
	end
	local ok, frame, size = pcall(function()
		return model:GetBoundingBox()
	end)
	if not ok then
		return 1, FEET
	end
	local bottom = (frame :: CFrame).Position.Y - (size :: Vector3).Y / 2
	local scale = math.clamp((size :: Vector3).Y / STANDARD_HEIGHT, 0.6, 4)
	return scale, math.max(0.5, root.Position.Y - bottom)
end

-- The start colour of a mote: `white` share of white over the aura's colour.
local function tint(color: Color3, white: number?): Color3
	return color:Lerp(WHITE, white or 0)
end

local MOTION: { [string]: { dir: Enum.NormalId, spread: number, accel: Vector3, drag: number } } = {
	rise = { dir = Enum.NormalId.Top, spread = 25, accel = Vector3.new(0, 2, 0), drag = 0.6 },
	fall = { dir = Enum.NormalId.Bottom, spread = 30, accel = Vector3.new(0, -1.5, 0), drag = 0.4 },
	swirl = { dir = Enum.NormalId.Top, spread = 180, accel = Vector3.zero, drag = 1 },
	mist = { dir = Enum.NormalId.Top, spread = 180, accel = Vector3.new(0, 0.3, 0), drag = 1.5 },
	drip = { dir = Enum.NormalId.Bottom, spread = 10, accel = Vector3.new(0, -12, 0), drag = 0 },
	spark = { dir = Enum.NormalId.Top, spread = 180, accel = Vector3.zero, drag = 3 },
}

-- An emitter of `m` on `parent` (texture key; nil when the texture is not loaded, the aura goes on without it).
local function emitter(
	parent: BasePart,
	m: StatusAuras.Motes,
	color: Color3,
	scale: number,
	low: boolean
): ParticleEmitter?
	if not Textures.id(m.key) then
		return nil
	end
	local motion = MOTION[m.motion] or MOTION.rise
	local e = Instance.new("ParticleEmitter")
	e.Color = ColorSequence.new(tint(color, m.white), color)
	e.Rate = m.rate * (if low then 0.5 else 1) * math.sqrt(scale)
	e.Lifetime = NumberRange.new(m.life[1], m.life[2])
	e.Speed = NumberRange.new(m.speed[1] * scale, m.speed[2] * scale)
	e.SpreadAngle = Vector2.new(motion.spread, motion.spread)
	e.Acceleration = motion.accel * scale
	e.Drag = motion.drag
	e.EmissionDirection = motion.dir
	local size = m.size * scale
	e.Size = if m.motion == "mist"
		then NumberSequence.new({ kp(0, size * 0.6), kp(1, size) })
		else NumberSequence.new({ kp(0, 0), kp(0.2, size, size * 0.3), kp(1, 0) })
	e.Transparency = if m.motion == "mist"
		then NumberSequence.new({ kp(0, 1), kp(0.3, 0.55), kp(1, 1) })
		else NumberSequence.new({ kp(0, 0.15), kp(1, 1) })
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = if m.motion == "swirl" or m.motion == "mist"
		then NumberRange.new(-40, 40)
		else NumberRange.new(-90, 90)
	e.LockedToPart = false
	if m.motion == "spark" then
		e.Orientation = Enum.ParticleOrientation.VelocityParallel
	end
	Textures.particle(e, m.key)
	e.Parent = parent
	Clock.track(e)
	return e
end

-- The parts of the hands (R15 / R6), else nil.
local function hands(model: Model): { BasePart }
	local list: { BasePart } = {}
	for _, name in { "RightHand", "LeftHand", "Right Arm", "Left Arm" } do
		local p = model:FindFirstChild(name)
		if p and p:IsA("BasePart") and #list < 2 then
			table.insert(list, p)
		end
	end
	return list
end

local function orbitPiece(shape: string, color: Color3, size: number): BasePart
	if shape == "plate" then
		return Pool.part("Cylinder", color, Vector3.new(0.15, size, size), Enum.Material.ForceField, 0)
	elseif shape == "shard" then
		return Pool.part("Block", color, Vector3.new(size * 0.28, size, size * 0.28), Enum.Material.Glass, 0.25)
	elseif shape == "star" then
		-- a small glowing core that twinkles with star sprites (a bare neon cube read as a white box)
		local core = Pool.part("Ball", color, Vector3.one * size * 0.35, Enum.Material.Neon, 0.1)
		if Textures.id("star") then
			local e = Instance.new("ParticleEmitter")
			e.Color = ColorSequence.new(color:Lerp(WHITE, 0.3), color)
			e.Rate = 7
			e.Lifetime = NumberRange.new(0.25, 0.4)
			e.Speed = NumberRange.new(0)
			e.LockedToPart = true
			e.Size = NumberSequence.new({ kp(0, size * 0.9), kp(1, size * 0.2) })
			e.Transparency = NumberSequence.new({ kp(0, 0.05), kp(1, 1) })
			e.Rotation = NumberRange.new(0, 360)
			e.RotSpeed = NumberRange.new(-120, 120)
			Textures.particle(e, "star")
			e.Parent = core
			Clock.track(e)
		end
		return core
	end
	return Pool.part("Ball", color, Vector3.one * size, Enum.Material.Neon, 0.1)
end

-- Starts the aura `styleName` on `model` in `color`. Returns the stop (fades out, safe to call twice).
function StatusAura.start(model: Model, styleName: string, color: Color3, simple: boolean): () -> ()
	local style = StatusAuras.styles[styleName]
	local root = rootOf(model)
	if not style or not root then
		return function() end
	end
	local paint = if style.color then Color3.fromHex(style.color) else color
	if style.wk then
		return WkFx.loop(model, style.wk, paint, simple)
	end
	local low = kit.lowQuality()
	local scale, drop = measure(model, root)
	local stops: { () -> () } = {}
	local parts: { BasePart } = {}
	local emitters: { ParticleEmitter } = {}
	local handEmitters: { ParticleEmitter } = {} -- on the model's own parts: destroyed after the fade
	local feetFrame = CFrame.new(0, -drop, 0)

	-- the rune under the feet
	local ground = style.ground
	local runeHolder: BasePart?, runeImage: ImageLabel? = nil, nil
	if ground then
		local played = nil
		if ground.mesh then
			played = MeshFx.play("fx_rune", feetFrame * CFrame.new(0, 0.1, 0), {
				measure = ground.radius * scale,
				color = paint,
				seconds = StatusAuras.fadeIn,
				spin = ground.spin,
				follow = root,
				lasting = true,
			})
		end
		if played then
			table.insert(stops, played)
		else
			runeHolder, runeImage = kit.surfaceAt(ground.rune, CFrame.new(), ground.radius * 2 * scale, paint)
			if runeImage then
				runeImage.ImageTransparency = 1
			end
		end
	end

	-- the shell round the body
	local shell = style.shell
	if shell then
		local played = MeshFx.play(shell.mesh, feetFrame, {
			measure = shell.radius * scale,
			height = if shell.height then shell.height * scale else nil,
			color = paint,
			transparency = shell.transparency,
			seconds = StatusAuras.fadeIn,
			spin = shell.spin,
			follow = root,
			optional = true,
			simple = simple,
			lasting = true,
		})
		if played then
			table.insert(stops, played)
		end
	end

	-- emitters: on a holder that follows the root (body, feet, head) or on the hands themselves
	local holders: { { part: BasePart, at: CFrame } } = {}
	local motes: { StatusAuras.Motes } = style.motes or {}
	for _, m in motes do
		if m.where == "hands" then
			local list = hands(model)
			if #list > 0 then
				for _, hand in list do
					local e = emitter(hand, m, paint, scale, low)
					if e then
						table.insert(emitters, e)
						table.insert(handEmitters, e)
					end
				end
				continue
			end
		end
		local size, at
		if m.where == "feet" then
			size, at = Vector3.new(2.6, 0.3, 2.6) * scale, CFrame.new(0, -drop + 0.2, 0)
		elseif m.where == "head" then
			size, at = Vector3.new(1.4, 0.4, 1.4) * scale, CFrame.new(0, 2.2 * scale, 0)
		else
			size, at = Vector3.new(2, 3.6, 2) * scale, CFrame.new(0, -0.2 * scale, 0)
		end
		local holder = Pool.part("Block", WHITE, size, Enum.Material.SmoothPlastic, 1)
		holder.CFrame = root.CFrame * at
		local e = emitter(holder, m, paint, scale, low)
		if e then
			table.insert(emitters, e)
		end
		table.insert(holders, { part = holder, at = at })
		table.insert(parts, holder)
	end

	-- pieces circling
	local orbit = style.orbit
	local pieces: { BasePart } = {}
	if orbit then
		local count = if simple then math.min(orbit.count, 2) else orbit.count
		for _ = 1, count do
			local p = orbitPiece(orbit.shape, paint, orbit.size * scale)
			p.Transparency = 1
			table.insert(pieces, p)
			table.insert(parts, p)
		end
	end
	local baseTransparency: { [BasePart]: number } = {}
	for _, p in pieces do
		baseTransparency[p] = if orbit and orbit.shape == "shard"
			then 0.25
			elseif orbit and orbit.shape == "plate" then 0
			else 0.08
	end

	-- the light (on the first holder, else on its own anchor)
	local lightDef = style.light
	local light: PointLight? = nil
	local lightAnchor: BasePart? = nil
	if lightDef and not simple and not low and Pool.takeLight() then
		lightAnchor = Pool.part("Block", WHITE, Vector3.one * 0.2, Enum.Material.SmoothPlastic, 1)
		local l = Instance.new("PointLight")
		l.Color = paint
		l.Range = lightDef.range * StatusAuras.lightReach * math.sqrt(scale)
		l.Brightness = 0
		l.Shadows = false
		l.Parent = lightAnchor
		light = l
		table.insert(parts, lightAnchor :: BasePart)
	end

	local crackle = if simple then nil else style.crackle
	local nextArc = 0
	local started = Clock.now()
	local stoppedAt: number? = nil
	local finished = false
	local rng = Random.new()

	local function cleanup()
		finished = true
		for _, e in emitters do
			e.Enabled = false
		end
		if runeHolder then
			Pool.releaseHolder(runeHolder)
		end
		if light then
			light:Destroy()
			Pool.dropLight()
		end
		for _, p in parts do
			-- emitter holders keep their particles a moment
			Pool.later(p, 1.6)
		end
		for _, e in handEmitters do
			Clock.after(1.6, function()
				e:Destroy()
			end)
		end
	end

	kit.animate(function(now: number): boolean
		if finished then
			return true
		end
		if not root.Parent or not model.Parent then
			cleanup()
			return true
		end
		local t = now - started
		local alpha = math.clamp(t / StatusAuras.fadeIn, 0, 1)
		local stopAt = stoppedAt
		if stopAt then
			local gone = math.clamp((now - stopAt) / StatusAuras.fadeOut, 0, 1)
			alpha *= 1 - gone
			if gone >= 1 then
				cleanup()
				return true
			end
		end
		local cf = root.CFrame
		local pos = root.Position
		for _, h in holders do
			h.part.CFrame = cf * h.at
		end
		if runeHolder and runeImage and ground then
			local pulse = if ground.pulse and ground.pulse > 0
				then 0.75 + 0.25 * math.sin(t * ground.pulse * math.pi * 2)
				else 1
			runeHolder.CFrame = CFrame.new(pos - Vector3.new(0, drop - 0.08, 0)) * CFrame.Angles(0, t * ground.spin, 0)
			runeImage.ImageTransparency = 1 - 0.7 * alpha * pulse
		end
		if orbit then
			local n = #pieces
			for i, p in pieces do
				local share = (i - 1) / math.max(1, n)
				local a = share * math.pi * 2 + (if orbit.turn ~= 0 then t * math.pi * 2 / orbit.turn else 0)
				local r = orbit.radius * scale
				local bob = (orbit.bob or 0) * scale * math.sin(t * 2.5 + i * 1.7)
				local at = pos + Vector3.new(math.cos(a) * r, orbit.height * scale + bob, math.sin(a) * r)
				if orbit.shape == "plate" then
					local out = Vector3.new(math.cos(a), 0, math.sin(a))
					p.CFrame = CFrame.lookAt(at, at + out) * CFrame.Angles(0, math.pi / 2, 0)
				elseif orbit.shape == "shard" then
					-- standing crystals, leaning out a little
					p.CFrame = CFrame.new(at) * CFrame.Angles(0, -a, 0) * CFrame.Angles(0, 0, math.rad(18))
				else
					p.CFrame = CFrame.new(at) * CFrame.Angles(t * 2, t * 3, math.rad(45))
				end
				p.Transparency = 1 - (1 - baseTransparency[p]) * alpha
			end
		end
		local l = light
		if l and lightDef and lightAnchor then
			lightAnchor.CFrame = CFrame.new(pos)
			local beat = 1
			if lightDef.beat == "heart" then
				beat = 0.4 + 0.6 * math.max(0, math.sin(t * 7)) ^ 4
			elseif lightDef.beat == "breath" then
				beat = 0.65 + 0.35 * math.sin(t * 2.2)
			elseif lightDef.beat == "flicker" then
				beat = 0.6 + 0.4 * rng:NextNumber()
			end
			l.Brightness = lightDef.brightness * StatusAuras.lightGain * beat * alpha
		end
		if crackle and alpha > 0.5 and now >= nextArc then
			nextArc = now + crackle.every * (0.6 + 0.8 * rng:NextNumber())
			local h = 1.2 * scale
			local a0 = pos + Vector3.new(rng:NextNumber(-1, 1), rng:NextNumber(-h, h), rng:NextNumber(-1, 1)) * scale
			local dir = Vector3.new(rng:NextNumber(-1, 1), rng:NextNumber(-1, 1), rng:NextNumber(-1, 1))
			if dir.Magnitude > 0.05 then
				Library.beam(a0, a0 + dir.Unit * crackle.length * scale, paint, 0.12, 0.12, { key = "beamLightning" })
			end
		end
		return false
	end)

	return function()
		if stoppedAt == nil and not finished then
			stoppedAt = Clock.now()
			for _, stop in stops do
				stop()
			end
			for _, e in emitters do
				e.Enabled = false
			end
		end
	end
end

return StatusAura
