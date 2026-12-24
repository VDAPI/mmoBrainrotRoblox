--!strict
-- Effects of the intro moments (start-R02, IntroController; data Data/Cutscenes.INTRO): the snow stream in front of the
-- flight's camera, the gust's flakes, the dragon's shadow (a dark winged silhouette flying high between the sky's light
-- and the city, so its real shadow crosses the roofs; the overlay's dark band carries it on any lighting), the town
-- bell's glow, the frosted tracks of the omen, the first kill's flash with its coin and the first skill's light. No
-- blood: gold, white and frost colours only. Everything anchored, no collisions, no queries, cleaned up by itself.

local Debris = game:GetService("Debris")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local AudioIds = require(ReplicatedStorage.Shared.Data.AudioIds)
local TextureLoad = require(script.Parent.TextureLoad)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

local Library = require(script.Parent.Library)
local SgKit = require(script.Parent.SgKit)

local IntroFx = {}

local FROST = Color3.fromRGB(214, 234, 252)

local function part(parent: Instance, size: Vector3, cframe: CFrame, color: Color3, material: Enum.Material?): BasePart
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Size = size
	p.CFrame = cframe
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

local function tween(instance: Instance, seconds: number, goal: { [string]: any })
	TweenService:Create(instance, TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), goal):Play()
end

-- A 2D sound of one of the owner's uploads (Data/AudioIds; a missing upload is silence) in the effects group.
function IntroFx.sound(upload: string, volume: number, group: SoundGroup?)
	local id = AudioIds[upload]
	if not id then
		return
	end
	local sound = Instance.new("Sound")
	sound.SoundId = id
	sound.Volume = volume
	sound.SoundGroup = group
	sound.Parent = SoundService
	sound:Play()
	Debris:AddItem(sound, 12)
end

local function flakes(parent: Instance, rate: number, speed: number, spread: number): ParticleEmitter
	local emitter = Instance.new("ParticleEmitter")
	local image = VfxTextures.idOf("snowflake")
	emitter.Texture = image or ""
	TextureLoad.hold(emitter, image)
	emitter.Color = ColorSequence.new(Color3.new(1, 1, 1), FROST)
	emitter.LightEmission = 0.3
	emitter.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 0.15) })
	emitter.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.15, 0.2),
		NumberSequenceKeypoint.new(1, 1),
	})
	emitter.Lifetime = NumberRange.new(1.2, 2)
	emitter.Rate = rate
	emitter.Speed = NumberRange.new(speed * 0.7, speed)
	emitter.SpreadAngle = Vector2.new(spread, spread)
	emitter.RotSpeed = NumberRange.new(-90, 90)
	emitter.Parent = parent
	return emitter
end

export type Stream = { place: (cframe: CFrame) -> (), gust: (seconds: number) -> (), stop: () -> () }

-- Snow drifting past the camera (the holder follows `place` each frame); `gust` blows it hard across for a moment.
function IntroFx.snowStream(folder: Instance, low: boolean): Stream
	local holder = part(folder, Vector3.new(30, 14, 1), CFrame.new(), FROST)
	holder.Transparency = 1
	local emitter = flakes(holder, if low then 25 else 70, 8, 25)
	emitter.EmissionDirection = Enum.NormalId.Back -- towards the camera's side, across the view
	emitter.Acceleration = Vector3.new(0, -2, 0)
	local base = emitter.Rate
	local stream: Stream = {
		place = function(cframe: CFrame)
			holder.CFrame = cframe * CFrame.new(0, 0, -16) * CFrame.Angles(0, math.rad(70), 0)
		end,
		gust = function(seconds: number)
			emitter.Rate = base * 5
			emitter.Speed = NumberRange.new(30, 46)
			task.delay(seconds, function()
				emitter.Rate = base
				emitter.Speed = NumberRange.new(5.6, 8)
			end)
		end,
		stop = function()
			emitter.Enabled = false
			Debris:AddItem(holder, 2.5)
		end,
	}
	return stream
end

-- The direction to the light that casts the shadows now (the sun by day, the moon by night; straight up-ish when
-- both are low).
local function lightDirection(): Vector3
	local sun = Lighting:GetSunDirection()
	if sun.Y > 0.12 then
		return sun
	end
	local moon = Lighting:GetMoonDirection()
	if moon.Y > 0.12 then
		return moon
	end
	return Vector3.new(0.3, 1, 0.25).Unit
end

-- The dragon's shadow: a dark silhouette (body, neck, tail, two wings that beat slowly) flying `height` studs up the
-- light's direction over `over`, `span` studs across along `across` in `seconds`.
function IntroFx.dragon(folder: Instance, over: Vector3, across: Vector3, seconds: number): () -> ()
	local model = Instance.new("Model")
	model.Name = "DragonShadow"
	local dark = Color3.fromRGB(10, 13, 20)
	local body = part(model, Vector3.new(7, 5, 34), CFrame.new(), dark)
	-- the rigid pieces and where they sit on the body's frame (the body's front is -Z)
	local pieces: { { p: BasePart, at: CFrame } } = {
		{ p = body, at = CFrame.new() },
		{ p = part(model, Vector3.new(3, 3, 18), CFrame.new(), dark), at = CFrame.new(0, 1, -24) }, -- neck and head
		{ p = part(model, Vector3.new(2, 2, 30), CFrame.new(), dark), at = CFrame.new(0, 0, 30) }, -- tail
	}
	local wings: { { p: BasePart, side: number } } = {}
	for _, side in { -1, 1 } do
		local wing = Instance.new("WedgePart")
		wing.Anchored = true
		wing.CanCollide = false
		wing.CanQuery = false
		wing.CanTouch = false
		wing.Size = Vector3.new(1, 36, 26)
		wing.Color = dark
		wing.Material = Enum.Material.SmoothPlastic
		wing.Parent = model
		table.insert(wings, { p = wing :: BasePart, side = side })
	end
	model.PrimaryPart = body
	model.Parent = folder
	local dir = Vector3.new(across.X, 0, across.Z)
	dir = if dir.Magnitude > 0.01 then dir.Unit else Vector3.xAxis
	local up = lightDirection()
	local mid = over + up * 150
	local span = 520
	local started = os.clock()
	local connection: RBXScriptConnection? = nil
	local function stop()
		if connection then
			connection:Disconnect()
			connection = nil
		end
		model:Destroy()
	end
	connection = RunService.RenderStepped:Connect(function()
		local t = (os.clock() - started) / seconds
		if t >= 1 then
			stop()
			return
		end
		local at = mid + dir * span * (t - 0.5)
		local frame = CFrame.lookAt(at, at + dir)
		for _, piece in pieces do
			piece.p.CFrame = frame * piece.at
		end
		local flap = math.sin(t * math.pi * 3) * 0.35
		for _, w in wings do
			local root = frame * CFrame.new(w.side * 3.5, 0.5, -2)
			w.p.CFrame = root
				* CFrame.Angles(0, 0, w.side * (math.rad(90) + flap))
				* CFrame.new(0, w.p.Size.Y / 2, 0)
				* CFrame.Angles(0, if w.side > 0 then 0 else math.pi, 0)
		end
	end)
	return stop
end

-- The bell's toll at the tower: a warm glow and a ring of light that widens round the top.
function IntroFx.bell(at: Vector3)
	local warm = Color3.fromRGB(255, 214, 150)
	SgKit.flash(at, warm, 60, 3, 1.4)
	Library.burst(at, 6, warm, 0.6, false)
end

-- The omen's frosted tracks: prints every `step` studs from `from` to `to`, laid on the ground (`ground` gives the
-- height) from the far end towards the near one over `seconds`.
function IntroFx.frostTrail(folder: Instance, from: Vector3, to: Vector3, ground: (Vector3) -> number?, seconds: number)
	local flat = Vector3.new(to.X - from.X, 0, to.Z - from.Z)
	local length = flat.Magnitude
	if length < 4 then
		return
	end
	local dir = flat.Unit
	local side = Vector3.new(-dir.Z, 0, dir.X)
	local step = 2.6
	local count = math.floor(length / step)
	for i = count, 1, -1 do
		local along = from + dir * (i * step) + side * (if i % 2 == 0 then 0.7 else -0.7)
		local y = ground(along)
		if y then
			local delay = (count - i) / count * seconds
			task.delay(delay, function()
				if not folder.Parent then
					return
				end
				local print = part(
					folder,
					Vector3.new(0.9, 0.08, 1.5),
					CFrame.lookAt(
						Vector3.new(along.X, y + 0.05, along.Z),
						Vector3.new(along.X, y + 0.05, along.Z) + dir
					),
					FROST,
					Enum.Material.Ice
				)
				print.Transparency = 1
				tween(print, 0.5, { Transparency = 0.15 })
			end)
		end
	end
end

-- The first kill: a gold flash and ring where the monster fell, and a coin that leaps up and flies to the player.
function IntroFx.firstKill(folder: Instance, at: Vector3, gold: Color3, coinColor: Color3)
	Library.burst(at + Vector3.new(0, 2, 0), 5, gold, 0.5, false)
	Library.ringWave(at, 7, gold)
	SgKit.flash(at + Vector3.new(0, 3, 0), gold, 22, 3, 0.5)
	local coin = part(
		folder,
		Vector3.new(0.25, 1.6, 1.6),
		CFrame.new(at + Vector3.new(0, 2, 0)),
		coinColor,
		Enum.Material.Metal
	) :: Part
	coin.Shape = Enum.PartType.Cylinder
	coin.Reflectance = 0.25
	local light = Instance.new("PointLight")
	light.Color = gold
	light.Range = 8
	light.Brightness = 2
	light.Parent = coin
	local start = at + Vector3.new(0, 2, 0)
	local began = os.clock()
	local connection: RBXScriptConnection? = nil
	connection = RunService.RenderStepped:Connect(function()
		local t = os.clock() - began
		local character = Players.LocalPlayer.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local spin = CFrame.Angles(0, t * 9, 0)
		if t < 0.7 then
			-- up with a little float
			local k = t / 0.7
			coin.CFrame = CFrame.new(start + Vector3.new(0, 5 * math.sin(k * math.pi / 2), 0)) * spin
		elseif root and t < 1.3 then
			local k = (t - 0.7) / 0.6
			local top = start + Vector3.new(0, 5, 0)
			coin.CFrame = CFrame.new(top:Lerp(root.Position + Vector3.new(0, 1.5, 0), k * k)) * spin
		else
			if connection then
				connection:Disconnect()
				connection = nil
			end
			Library.burst(coin.Position, 2.5, gold, 0.35, true)
			coin:Destroy()
		end
	end)
	Debris:AddItem(coin, 3)
end

-- The first skill: a short column of the class's light round the player.
function IntroFx.skillShow(root: BasePart, color: Color3)
	Library.pillar(root.Position - Vector3.new(0, 2.5, 0), 3, 12, color, 0.9)
	Library.ringWave(root.Position, 6, color)
end

-- The camera-side helper of the omen: the figure model sinks into frost flakes (CutsceneFigure.fade does the fading).
function IntroFx.frostPuff(at: Vector3)
	Library.burst(at, 4, FROST, 0.6, false)
end

-- The folder for one moment's parts (destroyed by the caller).
function IntroFx.folder(name: string): Folder
	local folder = Instance.new("Folder")
	folder.Name = name
	folder.Parent = Workspace
	return folder
end

return IntroFx
