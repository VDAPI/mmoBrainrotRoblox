--!strict
-- The boss gates as an event (owner 2026-12-13: "bardziej wow, dopierdol i się postaraj"; Data/BossGates). On every
-- gate tagged "DungeonEntrance" with a theme (World/Prefabs.dungeonGate) the client adds:
--   * the fire in the obelisks' bowls ("GateFire": a flipbook flame, embers, a flickering light),
--   * the theme's particles round the gate (embers and smoke, wisps and crypt mist, ember storm, ash and heat flames,
--     snow, glitter and frost mist) and motes pulled into the door,
--   * a rune circle of light on the floor before the door turning both ways, a light poured on the floor from over
--     the lintel and the door's own light,
--   * the sounds: the theme's loops at the gate, a low drone of dread and, right at the door, a heartbeat,
--   * the dread (Logic/GateDread): from `dread.far` studs to the door everything grows, the circle and the horns' runes
--     light up, the lights brighten, the portal's core thickens, the pull speeds up, the sounds swell,
--   * the boss's roar through the door now and then (a flare of the door's light; lochy R01: every 30-50 s, no shake,
--     none while the dungeon window is open),
--   * the reveal: the first time in a session a player walks up to a gate (lochy R01: only while the character never
--     fought this boss, character.bossSeen), the letterbox bars and the boss's title card (Vfx/Cinematic), the roar,
--     a shockwave from the door, a flash and the one shake,
--   * lochy R01 (audit "bramy" P1): the gate knows today's attempts (character.bossRuns, Logic/GateDread.mood): an iron
--     plate over the door in one line ("Lv. 20 · tries 1/3 · ⚔ ready", "✓ Defeated · tries today 1/3", "... · new
--     tomorrow"); beaten today it goes quiet (no roar, no heartbeat, less dread), with no attempts left it sleeps (dim
--     runes and lights, no drone).
-- Everything is client-only and dies with the gate's model (streaming). Low graphics: the circle, the particles at the
-- level's share, no lights from the fires.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local CollectionService = game:GetService("CollectionService")
local SoundService = game:GetService("SoundService")

local Shared = ReplicatedStorage.Shared

local BossGates = require(Shared.Data.BossGates)
local BossScaling = require(Shared.Logic.BossScaling)
local Bosses = require(Shared.Data.Bosses)
local Clock = require(Shared.Util.Clock)
local Config = require(Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GateDread = require(Shared.Logic.GateDread)
local GraphicsLevel = require(Shared.Logic.GraphicsLevel)
local Portals = require(Shared.Data.Portals)

local CameraShake = require(script.Parent.Parent.Vfx.CameraShake)
local Cinematic = require(script.Parent.Parent.Vfx.Cinematic)
local Library = require(script.Parent.Parent.Vfx.Library)
local SgKit = require(script.Parent.Parent.Vfx.SgKit)
local State = require(script.Parent.Parent.UI.State)
local Streamed = require(script.Parent.Parent.Util.Streamed)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local Textures = require(script.Parent.Parent.Vfx.Textures)

local BossGateController = {
	Name = "BossGateController",
	Deps = { "SfxController", "SettingsController", "WorldController", "WindowManager", "AmbienceController" },
}

local SfxController: any
local SettingsController: any
local WorldController: any
local WindowManager: any
local AmbienceController: any

local G = BossGates.GATE
local STEP = 0.1 -- seconds between the dread updates

type Emit = { emitter: ParticleEmitter, spec: BossGates.Emitter }
type Fire = { light: PointLight?, base: number }
type Loop = { sound: Sound, volume: number }
type GateFx = {
	model: Model,
	door: BasePart,
	region: string,
	gate: BossGates.Gate,
	boss: Bosses.BossDef,
	base: CFrame,
	floorPos: Vector3,
	floorY: number, -- the floor in the gate's frame
	runes: { BasePart },
	core: BasePart?,
	doorLight: PointLight,
	spot: SpotLight,
	emits: { Emit },
	fires: { Fire },
	loops: { Loop },
	drone: Sound,
	circle: { ImageLabel },
	circleBase: number,
	flare: number, -- extra light after a roar or the reveal (fades)
	dread: number,
	mood: GateDread.GateMood,
	plate: TextLabel?,
	nextRoar: number,
	alive: boolean,
	made: { Instance }, -- everything put into the gate's model here
}

local gates: { [Model]: GateFx } = {}
local revealed: { [string]: boolean } = {} -- regions whose title card showed this session
local heartbeat: Sound? = nil
local rng = Random.new()

local function quality(): string
	local q = State.Get({ "account", "settings", "quality" })
	return if type(q) == "string" then q else "high"
end

local function low(): boolean
	return quality() == "low"
end

local function particleShare(): number
	return GraphicsLevel.get(quality()).particles
end

local function color(hexValue: string): Color3
	return Color3.fromHex(hexValue)
end

local function holder(parent: Instance, name: string, size: Vector3, cf: CFrame): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Transparency = 1
	p.Size = Vector3.new(math.max(0.2, size.X), math.max(0.2, size.Y), math.max(0.2, size.Z))
	p.CFrame = cf
	p.Parent = parent
	return p
end

local DIRECTIONS: { [string]: Enum.NormalId } = {
	up = Enum.NormalId.Top,
	down = Enum.NormalId.Bottom,
	["in"] = Enum.NormalId.Back, -- +z of the gate's frame: into the door
	drift = Enum.NormalId.Top,
}

local function emitter(fx: GateFx, folder: Instance, spec: BossGates.Emitter, index: number)
	local box = holder(
		folder,
		`GateAura{index}`,
		Vector3.new(spec.area[1], spec.area[2], spec.area[3]),
		fx.base * CFrame.new(spec.at[1], spec.at[2], spec.at[3])
	)
	local e = Instance.new("ParticleEmitter")
	e.Name = "GateAura"
	e.Shape = Enum.ParticleEmitterShape.Box
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	e.ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward
	e.EmissionDirection = DIRECTIONS[spec.dir] or Enum.NormalId.Top
	e.SpreadAngle = if spec.dir == "drift" then Vector2.new(180, 180) else Vector2.new(12, 12)
	e.Color = ColorSequence.new(color(spec.color), color(spec.color2 or spec.color))
	e.Size = NumberSequence.new(spec.size[1], spec.size[2])
	e.Lifetime = NumberRange.new(spec.life[1], spec.life[2])
	e.Speed = NumberRange.new(spec.speed[1], spec.speed[2])
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.2, spec.alpha[1]),
		NumberSequenceKeypoint.new(1, spec.alpha[2]),
	})
	e.Acceleration = Vector3.new(0, spec.accel or 0, 0)
	e.Drag = if spec.dir == "drift" then 0.6 else 0
	e.Rotation = NumberRange.new(0, 360)
	local spin = spec.spin or 0
	e.RotSpeed = NumberRange.new(-spin, spin)
	e.LightEmission = spec.emission or 1
	e.LightInfluence = if (spec.emission or 1) > 0.5 then 0 else 1
	e.Rate = 0
	e:SetAttribute("OwnRate", true) -- the dread and the graphics level set it here (SettingsController leaves it)
	if not Textures.particle(e, spec.key, spec.emission) then
		Textures.plainParticle(e)
	end
	e.Parent = box
	table.insert(fx.emits, { emitter = e, spec = spec })
end

-- The fire in an obelisk's bowl.
local function fire(fx: GateFx, at: Attachment)
	local tint = color(fx.gate.fire)
	local flame = Instance.new("ParticleEmitter")
	flame.Name = "GateFlame"
	flame.Color = ColorSequence.new(tint:Lerp(Color3.new(1, 1, 1), 0.35), tint)
	flame.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1.6),
		NumberSequenceKeypoint.new(0.5, 2.2),
		NumberSequenceKeypoint.new(1, 0.4),
	})
	flame.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.6),
		NumberSequenceKeypoint.new(0.15, 0.05),
		NumberSequenceKeypoint.new(1, 1),
	})
	flame.Lifetime = NumberRange.new(0.55, 0.9)
	flame.Speed = NumberRange.new(2.5, 4.5)
	flame.SpreadAngle = Vector2.new(10, 10)
	flame.EmissionDirection = Enum.NormalId.Top
	flame.Rotation = NumberRange.new(-15, 15)
	flame.Rate = 26 * particleShare()
	flame:SetAttribute("OwnRate", true)
	if not Textures.particle(flame, "fire") then
		Textures.plainParticle(flame)
	end
	flame.Parent = at
	table.insert(fx.made, flame)
	local embers = Instance.new("ParticleEmitter")
	embers.Name = "GateEmbers"
	embers.Color = ColorSequence.new(tint:Lerp(Color3.new(1, 1, 1), 0.5))
	embers.Size = NumberSequence.new(0.16, 0)
	embers.Lifetime = NumberRange.new(1.2, 2.2)
	embers.Speed = NumberRange.new(3, 6)
	embers.SpreadAngle = Vector2.new(25, 25)
	embers.Acceleration = Vector3.new(0, 2, 0)
	embers.EmissionDirection = Enum.NormalId.Top
	embers.LightEmission = 1
	embers.Rate = 8 * particleShare()
	embers:SetAttribute("OwnRate", true)
	if not Textures.particle(embers, "spark") then
		Textures.plainParticle(embers)
	end
	embers.Parent = at
	table.insert(fx.made, embers)
	local entry: Fire = { light = nil, base = 1.8 }
	if not low() then
		local l = Instance.new("PointLight")
		l.Name = "GateFireLight"
		l.Color = tint
		l.Range = 18
		l.Brightness = entry.base
		l.Shadows = false
		l.Parent = at
		table.insert(fx.made, l)
		entry.light = l
	end
	table.insert(fx.fires, entry)
end

-- The rune circle on the floor: the magic circle turning one way, a ring the other, a soft glow in the middle.
local function circle(fx: GateFx, folder: Instance)
	local C = G.circle
	local size = C.radius * 2
	local p = holder(folder, "GateCircle", Vector3.new(size, 0.2, size), fx.base * CFrame.new(0, fx.floorY + 0.15, C.z))
	local surface = Instance.new("SurfaceGui")
	surface.Name = "GateCircle"
	surface.Face = Enum.NormalId.Top
	surface.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
	surface.CanvasSize = Vector2.new(512, 512)
	surface.LightInfluence = 0
	surface.Brightness = 2.2
	surface.AlwaysOnTop = false
	surface.ZOffset = 1
	surface.Parent = p
	local tint = color(fx.gate.rune)
	local layers = {
		{ key = "magicCircle", size = 1, t = C.far },
		{ key = "ring", size = 0.74, t = C.far },
		{ key = "glow", size = 0.6, t = 1 },
	}
	for _, layer in layers do
		local id = Textures.imageId(layer.key)
		if id then
			local image = Instance.new("ImageLabel")
			image.Name = layer.key
			image.AnchorPoint = Vector2.new(0.5, 0.5)
			image.Position = UDim2.fromScale(0.5, 0.5)
			image.Size = UDim2.fromScale(layer.size, layer.size)
			image.BackgroundTransparency = 1
			image.Image = id
			image.ImageColor3 = tint
			image.ImageTransparency = layer.t
			image.Parent = surface
			table.insert(fx.circle, image)
		end
	end
end

local function loop(parent: Instance, id: string, pitch: number?, roll: { number }?): Sound
	local s = Instance.new("Sound")
	s.Name = "GateLoop"
	s.SoundId = id
	s.Looped = true
	s.Volume = 0
	s.PlaybackSpeed = pitch or 1
	s.RollOffMode = Enum.RollOffMode.InverseTapered
	s.RollOffMinDistance = if roll then roll[1] else G.sound.near
	s.RollOffMaxDistance = if roll then roll[2] else G.sound.far
	local group = SettingsController and SettingsController.AmbientGroup()
	if group then
		s.SoundGroup = group
	end
	s.Parent = parent
	return s
end

local function setLoop(s: Sound, volume: number)
	s.Volume = volume
	if volume > 0.005 and not s.IsPlaying then
		s:Play()
	elseif volume <= 0.005 and s.IsPlaying then
		s:Stop()
	end
end

-- Lochy R01 (P1): the iron plate over the door, one line (Logic/GateDread.plate).
local function plate(fx: GateFx, folder: Instance)
	local P = G.plate
	local anchor = holder(folder, "GatePlate", Vector3.one, fx.base * CFrame.new(0, P.y, P.z))
	local board = Instance.new("BillboardGui")
	board.Name = "GatePlate"
	board.Size = UDim2.fromScale(P.w, P.h) -- studs: the plate is part of the gate, not a screen label
	board.MaxDistance = P.far
	board.LightInfluence = 0
	board.AlwaysOnTop = false
	board.ResetOnSpawn = false
	board.Parent = anchor
	local back = Instance.new("Frame")
	back.Size = UDim2.fromScale(1, 1)
	back.BackgroundColor3 = Theme.Iron.Surface
	back.BackgroundTransparency = 0.12
	back.BorderSizePixel = 0
	back.Parent = board
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.18, 0)
	corner.Parent = back
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.Brass.Frame
	stroke.Thickness = 2
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = back
	local label = Instance.new("TextLabel")
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromScale(0.5, 0.5)
	label.Size = UDim2.fromScale(0.94, 0.74)
	label.BackgroundTransparency = 1
	label.TextScaled = true
	label.FontFace = Theme.Fonts.BodyBold
	label.TextColor3 = Theme.Iron.Text
	label.Text = ""
	label.Parent = back
	fx.plate = label
end

-- Today's attempts at the gate's boss: the gate's mood and the plate's line (Logic/GateDread).
local function readMood(fx: GateFx): (GateDread.GateMood, string)
	local runs = State.Get({ "character", "bossRuns" })
	local list = if type(runs) == "table" then runs else nil
	local now = Clock.now()
	local n = BossScaling.runsToday(list, fx.boss.id, now)
	local k = BossScaling.killsToday(list, fx.boss.id, now)
	local limit = Config.Boss.dailyRuns
	local level = State.Get({ "character", "level" })
	local canEnter = type(level) == "number" and level >= BossScaling.requiredLevel(fx.boss.level)
	local mood: GateDread.GateMood = GateDread.mood(n, k, limit)
	local key, args = GateDread.plate(mood, n, k, limit, fx.boss.level, canEnter)
	return mood, Text.now(key, args)
end

-- Whether this character has fought the boss already (character.bossSeen, written by DungeonService).
local function seen(bossId: string): boolean
	return State.Get({ "character", "bossSeen", bossId }) == true
end

local tries: { [Model]: number } = {} -- a gate whose parts or attributes are not there yet tries again
local RETRIES = 10

local decorate: (instance: Instance) -> ()
decorate = function(instance: Instance)
	if not instance:IsA("Model") or gates[instance] then
		return
	end
	local model = instance
	local region = model:GetAttribute("DungeonRegion")
	local door = model.PrimaryPart
	local gate = if type(region) == "string" then BossGates.get(region) else nil
	local boss = if type(region) == "string" then Bosses.forRegion(region) else nil
	if type(region) ~= "string" or not door or model:GetAttribute("GateTheme") == nil then
		local n = (tries[model] or 0) + 1
		tries[model] = n
		if n <= RETRIES and model.Parent then
			task.delay(0.5, decorate, model)
		end
		return
	end
	tries[model] = nil
	if not gate or not boss then
		return
	end
	local base = door.CFrame * CFrame.new(0, -Portals.GATE.door.y, 0)
	local floorY = Portals.GATE.sill.y + Portals.GATE.sill.h / 2 - Portals.GATE.rise
	local folder = Instance.new("Folder")
	folder.Name = "VaelthornGateFx"
	folder.Parent = model
	local doorLight = Instance.new("PointLight")
	doorLight.Name = "VaelthornGateLight"
	doorLight.Color = color(gate.light)
	doorLight.Range = G.light.range
	doorLight.Brightness = G.light.far
	doorLight.Shadows = false
	doorLight.Parent = door
	-- the light poured on the floor from over the lintel, a little in front of the door
	local over = holder(
		folder,
		"GateSpot",
		Vector3.one,
		base * CFrame.new(0, Portals.GATE.height + 2, -3) * CFrame.Angles(math.rad(-70), 0, 0)
	)
	local spot = Instance.new("SpotLight")
	spot.Color = color(gate.light)
	spot.Range = G.light.spot
	spot.Angle = G.light.angle
	spot.Brightness = G.light.spotFar
	spot.Face = Enum.NormalId.Front
	spot.Shadows = false
	spot.Enabled = not low()
	spot.Parent = over
	local runes: { BasePart } = {}
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and (d.Name == "HornRune" or d.Name == "HornRim") then
			table.insert(runes, d)
		end
	end
	local core = model:FindFirstChild("Core", true)
	local fx: GateFx = {
		model = model,
		door = door,
		region = region,
		gate = gate,
		boss = boss,
		base = base,
		floorPos = (base * CFrame.new(0, floorY, 0)).Position,
		floorY = floorY,
		runes = runes,
		core = if core and core:IsA("BasePart") then core else nil,
		doorLight = doorLight,
		spot = spot,
		emits = {},
		fires = {},
		loops = {},
		drone = loop(door, BossGates.DRONE.id, 0.9, { 8, 90 }),
		circle = {},
		circleBase = 0,
		flare = 0,
		dread = 0,
		mood = "ready",
		plate = nil,
		nextRoar = os.clock() + 6,
		alive = true,
		made = { folder, doorLight },
	}
	table.insert(fx.made, fx.drone)
	for i, spec in gate.emitters do
		emitter(fx, folder, spec, i)
	end
	for _, d in model:GetDescendants() do
		if d:IsA("Attachment") and d.Name == "GateFire" then
			fire(fx, d)
		end
	end
	circle(fx, folder)
	plate(fx, folder)
	for _, spec in gate.loops do
		local sound = loop(door, spec.id, spec.pitch)
		table.insert(fx.loops, { sound = sound, volume = spec.volume })
		table.insert(fx.made, sound)
	end
	gates[model] = fx
	Streamed.untilGone(model, {}, function()
		fx.alive = false
		if gates[model] == fx then
			gates[model] = nil
		end
		for _, item in fx.made do
			item:Destroy()
		end
	end)
end

local function bossName(boss: Bosses.BossDef): (string, string?)
	return GateDread.splitName(Text.now(boss.nameKey))
end

-- The roar through the door: the boss's voice and a flare of the door's light (lochy R01: no shake, only the reveal's).
local function roar(fx: GateFx, strength: number)
	if SfxController then
		SfxController.Play(
			`boss.{fx.boss.id}.roar`,
			fx.door.Position,
			nil,
			`gate_{fx.region}`,
			G.roar.volume * strength
		)
	end
	fx.flare = math.max(fx.flare, 1.6 * strength)
end

-- The reveal: the bars, the title card, the roar, a wave from the door and a flash.
local function reveal(fx: GateFx)
	revealed[fx.region] = true
	local name, epithet = bossName(fx.boss)
	local line = `{Text.now("bossGate.level", { level = fx.boss.level })}  ·  {Text.now(fx.gate.tagKey)}`
	local release = Cinematic.bars(0.07)
	Cinematic.title({
		name = name,
		epithet = epithet,
		line = line,
		color = color(fx.gate.light),
		seconds = G.reveal.seconds,
		y = 0.7,
	})
	task.delay(G.reveal.seconds, release)
	roar(fx, 1.4)
	CameraShake.Kick(G.reveal.shake)
	local tint = color(fx.gate.rune)
	Library.shockwave(fx.floorPos + Vector3.new(0, 0.2, 0), 16, tint, 0.9, low())
	SgKit.flash(fx.door.Position, color(fx.gate.light), 40, 5, 0.8)
	fx.flare = 3
end

local function update(fx: GateFx, dt: number, now: number): (number, number)
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local distance = if root and root:IsA("BasePart") then (root.Position - fx.door.Position).Magnitude else math.huge
	local flat = if root and root:IsA("BasePart")
		then Vector3.new(root.Position.X - fx.floorPos.X, 0, root.Position.Z - fx.floorPos.Z).Magnitude
		else math.huge
	-- lochy R01 (P1): today's attempts quiet the gate (beaten) or put it to sleep (none left)
	local mood: GateDread.GateMood, line: string = readMood(fx)
	fx.mood = mood
	local label = fx.plate
	if label and label.Text ~= line then
		label.Text = line
	end
	local S = G.sleep
	local target = GateDread.level(distance, G.dread.near, G.dread.far)
	if mood == "spent" then
		target = 0
	elseif mood == "beaten" then
		target = math.min(target, S.beatenDread)
	end
	local dim = if mood == "spent" then S.light else 1
	-- the dread follows the distance softly (a step closer never jumps the sounds)
	fx.dread += (target - fx.dread) * math.min(1, dt * 3)
	local d = fx.dread
	fx.flare = math.max(0, fx.flare - dt * 1.8)
	local share = particleShare()
	for _, e in fx.emits do
		e.emitter.Rate = GateDread.mix(e.spec.rate[1], e.spec.rate[2], d)
			* share
			* (if distance < G.dread.far * 1.3 then 1 else 0)
	end
	local pulse = GateDread.pulse(now, 2.4 - d, d)
	fx.doorLight.Brightness = (GateDread.mix(G.light.far, G.light.near, d) * (0.85 + 0.3 * pulse) + fx.flare) * dim
	fx.spot.Brightness = (GateDread.mix(G.light.spotFar, G.light.spotNear, d) + fx.flare * 0.6) * dim
	local runeT = GateDread.mix(G.runes.far, G.runes.near, d) * (1 - 0.4 * pulse)
	if mood == "spent" then
		runeT = math.max(runeT, S.runes)
	end
	for _, r in fx.runes do
		r.Transparency = math.clamp(runeT - fx.flare * 0.2, 0, 1)
	end
	if fx.core then
		fx.core.Transparency = math.clamp(GateDread.mix(G.core.far, G.core.near, d) - fx.flare * 0.1, 0, 1)
	end
	for _, f in fx.fires do
		local l = f.light
		if l then
			l.Brightness = (f.base * (0.8 + 0.4 * rng:NextNumber()) * (0.8 + 0.5 * d) + fx.flare * 0.5) * dim
		end
	end
	for _, l in fx.loops do
		setLoop(l.sound, l.volume * dim * (if distance < G.sound.far then 0.4 + 0.6 * d else 0))
	end
	setLoop(fx.drone, BossGates.DRONE.volume * d ^ 1.5)
	-- the boss's roar through the door: only at a gate still waiting for its fight today, never while the party reads
	-- the dungeon window (lochy R01, P4)
	if distance < G.roar.within and now >= fx.nextRoar then
		fx.nextRoar = now + GateDread.nextRoar(G.roar.every, d, rng:NextNumber())
		local reading = WindowManager ~= nil and Fusion.peek(WindowManager.IsOpen("dungeon"))
		if mood == "ready" and not reading then
			roar(fx, 0.6 + 0.6 * d)
		end
	end
	if
		not revealed[fx.region]
		and distance < G.reveal.within
		and not WorldController.IsLoading()
		and not seen(fx.boss.id)
	then
		reveal(fx)
	end
	-- the heartbeat: only at a ready gate, within the last few studs of the door (P4)
	local beat = if mood == "ready" then GateDread.level(flat, 2.5, G.sound.heartbeatWithin) else 0
	return d, beat
end

local spinAt = 0
local stepAt = 0
local function frame(dt: number)
	local now = os.clock()
	spinAt += dt
	-- the circle turns every frame (cheap: rotations of three images per gate)
	for _, fx in gates do
		local d = fx.dread
		local C = G.circle
		local images = fx.circle
		local t = GateDread.mix(C.far, C.near, d)
		local pulse = GateDread.pulse(now, 2.4 - d, d)
		for _, image in images do
			if image.Name == "magicCircle" then
				image.Rotation = (spinAt * C.spin * (1 + d)) % 360
				image.ImageTransparency = math.clamp(t - 0.15 * pulse - fx.flare * 0.2, 0, 1)
			elseif image.Name == "ring" then
				image.Rotation = (spinAt * C.inner * (1 + d)) % 360
				image.ImageTransparency = math.clamp(t + 0.1 - 0.2 * pulse - fx.flare * 0.2, 0, 1)
			else
				image.ImageTransparency = math.clamp(1 - d * 0.7 * pulse - fx.flare * 0.2, 0, 1)
			end
		end
	end
	if now < stepAt then
		return
	end
	local stepDt = STEP + (now - stepAt)
	stepAt = now + STEP
	local strongest = 0
	for model, fx in gates do
		if not fx.alive or not model.Parent then
			gates[model] = nil
			continue
		end
		local _, beat = update(fx, math.min(stepDt, 0.5), now)
		strongest = math.max(strongest, beat)
	end
	-- the heartbeat right at a door (2D); a cave with a heartbeat of its own keeps that one (two are out of step)
	local hb = heartbeat
	if hb then
		local own = AmbienceController.Playing(BossGates.HEARTBEAT.id)
		setLoop(hb, if own then 0 else BossGates.HEARTBEAT.volume * strongest)
	end
end

-- For BossIntroController: the title card of a boss (also marks its gate as revealed). `size` "big" = the first
-- fight's card in the middle, "small" = every later fight's card at the top under the boss's bar (lochy R01, P2).
function BossGateController.Title(bossId: string, size: "big" | "small", seconds: number)
	local boss = Bosses.get(bossId)
	local gate = BossGates.ofBoss(bossId)
	if not boss or not gate then
		return
	end
	revealed[gate.region] = true
	local name, epithet = bossName(boss)
	Cinematic.title({
		name = name,
		epithet = epithet,
		line = `{Text.now("bossGate.level", { level = boss.level })}  ·  {Text.now(gate.tagKey)}`,
		color = color(gate.light),
		seconds = seconds,
		y = if size == "big" then 0.5 else BossGates.INTRO.small.y,
		big = size == "big",
		small = size == "small",
	})
end

function BossGateController.Init(registry)
	SfxController = registry.Get("SfxController")
	SettingsController = registry.Get("SettingsController")
	WorldController = registry.Get("WorldController")
	WindowManager = registry.Get("WindowManager")
	AmbienceController = registry.Get("AmbienceController")
end

function BossGateController.Start()
	local hb = Instance.new("Sound")
	hb.Name = "VaelthornGateHeartbeat"
	hb.SoundId = BossGates.HEARTBEAT.id
	hb.Looped = true
	hb.Volume = 0
	local group = SettingsController.AmbientGroup()
	if group then
		hb.SoundGroup = group
	end
	hb.Parent = SoundService
	heartbeat = hb
	for _, instance in CollectionService:GetTagged("DungeonEntrance") do
		task.spawn(decorate, instance)
	end
	CollectionService:GetInstanceAddedSignal("DungeonEntrance"):Connect(function(instance)
		-- the model streams in whole (Atomic); its attributes and parts are there a frame later at worst
		task.delay(0.2, decorate, instance)
	end)
	RunService.Heartbeat:Connect(frame)
end

return BossGateController
