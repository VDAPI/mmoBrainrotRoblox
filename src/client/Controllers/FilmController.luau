--!strict
-- Admin /film (promo recordings, 2026-12-10): plays Data/FilmShots with the camera while the owner records the screen
-- in Roblox Player (60 fps, Win+Alt+R). The server's /film sends the shot ids (AdminClient "film"); this controller
-- hides every interface (own HUD and windows, other ScreenGuis, name plates and other billboards, Roblox's core UI,
-- chat bubbles, the mouse), mutes the music group, quiets barks and holds the camera ("film" lease). Per shot: a black
-- screen, AdminRun "film prep <shot>" (hour, teleport, mount, monsters, Admin/Film), SETTLE seconds for streaming,
-- then the first frame for PREROLL seconds, the move (Logic/FilmPath: spline keys, follow or orbit), walking / riding
-- to `to`, attacking and casts on time, HOLD seconds on the last frame and black again. At the end AdminRun "film end"
-- and everything comes back. Damage numbers stay (CombatFxController's own ScreenGui). Escape or /film stop ends it.
-- Scenes (/film <number>, 2026-12-25, Data/FilmScenes, client/Film/Stage): { scene, delay }: a black slate with the scene
-- and take, "film set" (the server's half), the figures, then the takes one after another; the owner's own character is
-- hidden on this client (and never dressed or changed). A `hud` scene keeps the interface and the owner's camera and runs
-- its crowd until /film stop.
-- Crew mode (/film crew, AdminClient "film" { crew }): the character fights the nearest boss by itself (stands round
-- it, steps to another spot now and then, casts Data/FilmShots.crew skills of its class in turn) until "crewStop"; on
-- the leader's client it waits while the camera plays a shot that is not a boss shot.
-- Actors (/film actors, PROMO-AKTORZY 2026-12-15, Admin/FilmActors): { actorCast } plays an actor's skill (the motion
-- and the pieces of VfxController.Preview, on the boss or on an ally for a heal); { actorLine } plays the emote of
-- every figure of the line (AnimationController.Emote).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")
local Lighting = game:GetService("Lighting")
local TextChatService = game:GetService("TextChatService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Bosses = require(Shared.Data.Bosses)
local FilmPath = require(Shared.Logic.FilmPath)
local FilmScenes = require(Shared.Data.FilmScenes)
local FilmShots = require(Shared.Data.FilmShots)
local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local State = require(script.Parent.Parent.UI.State)
local HudCover = require(script.Parent.Parent.UI.HudCover)
local CameraShake = require(script.Parent.Parent.Vfx.CameraShake)
local Pool = require(script.Parent.Parent.Vfx.Pool)
local Stage = require(script.Parent.Parent.Film.Stage)
local Text = require(script.Parent.Parent.UI.Text)

local log = Log.new("FilmController")

local FilmController = {
	Name = "FilmController",
	Deps = {
		"UIController",
		"CameraController",
		"WindowManager",
		"SkillController",
		"TargetController",
		"SettingsController",
		"VfxController",
		"CombatFxController",
		"AnimationController",
	},
}

type Run = { stop: boolean, done: boolean }
type Vec = FilmPath.Vec

local LEASE = "film" -- CameraController owner name
local OVERLAY_NAME = "Vaelthorn_Film"
-- ScreenGuis that stay: the black screen and the damage numbers
local KEEP_GUIS = { [OVERLAY_NAME] = true, Vaelthorn_CombatNumbers = true }
local ATTACK_RANGE = 30
local MOVE_RENEW = 6 -- seconds: Humanoid:MoveTo gives up after 8 s, so a long move is asked again
local FOLLOW_RATE = 10 -- per second: how fast a follow camera catches up with the character (flat)
local FOLLOW_RATE_Y = 3 -- and in height (no bobbing with the mount's gait)
local ORBIT_RATE = 3
local BOSS_RANGE = 400 -- studs: the boss a boss shot circles must be this close
local BOSS_SIZE = 10 -- studs: the boss height the boss orbits are drawn for (a bigger one scales them, up to 4x)

local player = Players.LocalPlayer
local Registry: any
local UIController: any
local CameraController: any
local WindowManager: any
local SkillController: any
local TargetController: any
local SettingsController: any
local VfxController: any
local CombatFxController: any
local AnimationController: any

local current: Run? = nil
local overlay: Frame? = nil
local activeShot: FilmShots.Shot? = nil -- the shot the camera plays now

-- Interface state taken while filming -----------------------------------------------------------------------------

local hidden: { [Instance]: boolean } = {} -- gui -> its Enabled before (or turned on by the game meanwhile)
local hideConnections: { RBXScriptConnection } = {}
local coreBefore: { [Enum.CoreGuiType]: boolean } = {}
local chatBefore: { [Instance]: boolean } = {}
local mouseBefore = true
local musicBefore: number? = nil
local hotkeysBefore = true
local fovBefore: number? = nil
local zoomBefore: number? = nil -- studs the owner's camera stood off before the scene

local function rootPart(): BasePart?
	local character = player.Character
	return character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function humanoid(): Humanoid?
	local character = player.Character
	return character and character:FindFirstChildOfClass("Humanoid")
end

local function vecOf(v: Vector3): Vec
	return { x = v.X, y = v.Y, z = v.Z }
end

local function toVector(v: Vec): Vector3
	return Vector3.new(v.x, v.y, v.z)
end

local function kept(gui: Instance): boolean
	local playerGui = player:FindFirstChildOfClass("PlayerGui")
	if playerGui then
		for name in KEEP_GUIS do
			local keep = playerGui:FindFirstChild(name)
			if keep and (gui == keep or gui:IsDescendantOf(keep)) then
				return true
			end
		end
	end
	return false
end

local function hideGui(gui: Instance)
	if hidden[gui] ~= nil or kept(gui) then
		return
	end
	local outline = gui:IsA("Highlight") and string.find(gui.Name, "Vaelthorn_", 1, true) == 1 -- target, hover
	if not (gui:IsA("ScreenGui") or gui:IsA("BillboardGui") or outline) then
		return
	end
	local g = gui :: any
	hidden[gui] = g.Enabled
	g.Enabled = false
	-- the game may switch it on again (a plate coming into range, a toast layer): it stays off until the end
	table.insert(
		hideConnections,
		gui:GetPropertyChangedSignal("Enabled"):Connect(function()
			if current and g.Enabled then
				hidden[gui] = true
				g.Enabled = false
			end
		end)
	)
end

local interfaceHidden = false

local function hideInterface()
	interfaceHidden = true
	UIController.SetHudHidden(true)
	WindowManager.CloseAll()
	hotkeysBefore = WindowManager.HotkeysEnabled()
	WindowManager.SetHotkeysEnabled(false)
	local playerGui = player:FindFirstChildOfClass("PlayerGui")
	if playerGui then
		for _, gui in playerGui:GetDescendants() do
			hideGui(gui)
		end
		table.insert(hideConnections, playerGui.DescendantAdded:Connect(hideGui))
	end
	for _, gui in Workspace:GetDescendants() do
		if gui:IsA("BillboardGui") then
			hideGui(gui)
		end
	end
	table.insert(
		hideConnections,
		Workspace.DescendantAdded:Connect(function(gui)
			if gui:IsA("BillboardGui") then
				hideGui(gui)
			end
		end)
	)
	for _, kind in Enum.CoreGuiType:GetEnumItems() do
		if kind ~= Enum.CoreGuiType.All then
			local ok, enabled = pcall(function()
				return StarterGui:GetCoreGuiEnabled(kind)
			end)
			if ok then
				coreBefore[kind] = enabled
			end
		end
	end
	pcall(function()
		StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.All, false)
	end)
	pcall(function()
		StarterGui:SetCore("TopbarEnabled", false)
	end)
	for _, className in { "BubbleChatConfiguration", "ChatWindowConfiguration", "ChatInputBarConfiguration" } do
		local config = TextChatService:FindFirstChildOfClass(className) :: any
		if config then
			chatBefore[config] = config.Enabled
			config.Enabled = false
		end
	end
	mouseBefore = UserInputService.MouseIconEnabled
	UserInputService.MouseIconEnabled = false
	CameraShake.EndZoom() -- never remember a FieldOfView closed in by a signature blow
	local camera = Workspace.CurrentCamera
	fovBefore = if camera then camera.FieldOfView else nil
	local music = SettingsController.MusicGroup()
	if music then
		musicBefore = music.Volume
		music.Volume = 0
	end
	local barks = Registry.Get("BarkController")
	if barks then
		barks.SetQuiet("film", true)
	end
end

local function restoreInterface()
	if not interfaceHidden then
		return
	end
	interfaceHidden = false
	for _, connection in hideConnections do
		connection:Disconnect()
	end
	table.clear(hideConnections)
	for gui, enabled in hidden do
		if gui.Parent then
			(gui :: any).Enabled = enabled
		end
	end
	table.clear(hidden)
	for kind, enabled in coreBefore do
		pcall(function()
			StarterGui:SetCoreGuiEnabled(kind, enabled)
		end)
	end
	table.clear(coreBefore)
	pcall(function()
		StarterGui:SetCore("TopbarEnabled", true)
	end)
	for config, enabled in chatBefore do
		if config.Parent then
			(config :: any).Enabled = enabled
		end
	end
	table.clear(chatBefore)
	UserInputService.MouseIconEnabled = mouseBefore
	local music = SettingsController.MusicGroup()
	if music and musicBefore then
		music.Volume = musicBefore
	end
	musicBefore = nil
	local barks = Registry.Get("BarkController")
	if barks then
		barks.SetQuiet("film", false)
	end
	WindowManager.SetHotkeysEnabled(hotkeysBefore)
	UIController.SetHudHidden(false)
end

-- The black screen between shots (its own ScreenGui over everything).
local slate: TextLabel? = nil

local function black(on: boolean, title: string?)
	if not overlay then
		local playerGui = player:FindFirstChildOfClass("PlayerGui")
		if not playerGui then
			return
		end
		local gui = Instance.new("ScreenGui")
		gui.Name = OVERLAY_NAME
		gui.DisplayOrder = 100000
		gui.IgnoreGuiInset = true
		gui.ResetOnSpawn = false
		gui.ScreenInsets = Enum.ScreenInsets.None
		local frame = Instance.new("Frame")
		frame.Size = UDim2.fromScale(1, 1)
		frame.BackgroundColor3 = Color3.new(0, 0, 0)
		frame.BorderSizePixel = 0
		frame.Parent = gui
		local label = Instance.new("TextLabel")
		label.BackgroundTransparency = 1
		label.AnchorPoint = Vector2.new(0.5, 0.5)
		label.Position = UDim2.fromScale(0.5, 0.5)
		label.Size = UDim2.fromScale(0.9, 0.12)
		label.Font = Enum.Font.GothamBold
		label.TextScaled = true
		label.TextColor3 = Color3.new(1, 1, 1)
		label.Text = ""
		label.Parent = frame
		slate = label
		overlay = frame
		gui.Parent = playerGui
	end
	local frame = overlay :: Frame
	frame.BackgroundTransparency = if on then 0 else 1
	if slate then
		slate.Text = if on and title then title else ""
	end
end

local function removeOverlay()
	if overlay then
		local gui = overlay.Parent
		overlay = nil
		slate = nil
		if gui then
			gui:Destroy()
		end
	end
end

-- Waits `seconds` unless the run is stopped; false when stopped.
local function pause(run: Run, seconds: number): boolean
	local deadline = os.clock() + seconds
	while os.clock() < deadline do
		if run.stop then
			return false
		end
		task.wait()
	end
	return not run.stop
end

-- One shot --------------------------------------------------------------------------------------------------------

-- The nearest boss model (Workspace.Monsters, MonsterId of Data/Bosses) within BOSS_RANGE of `from`.
local function nearestBoss(from: Vector3): Model?
	local folder = Workspace:FindFirstChild("Monsters")
	if not folder then
		return nil
	end
	local best: Model? = nil
	local bestDistance = BOSS_RANGE
	for _, model in folder:GetChildren() do
		local id = model:GetAttribute("MonsterId")
		if model:IsA("Model") and type(id) == "string" and Bosses.get(id) then
			local distance = (model:GetPivot().Position - from).Magnitude
			if distance < bestDistance then
				best, bestDistance = model, distance
			end
		end
	end
	return best
end

local function worldKeys(keys: { Vec }, offset: Vec): { Vec }
	local out = {}
	for _, k in keys do
		table.insert(out, { x = k.x + offset.x, y = k.y + offset.y, z = k.z + offset.z })
	end
	return out
end

local function playShotIn(run: Run, shot: FilmShots.Shot)
	local mapId = if shot.here then State.Get({ "character", "location", "map" }) else shot.map
	local map = if type(mapId) == "string" then Maps.get(mapId) else nil
	if not map then
		return
	end
	black(true)
	local ok, err = Net.Invoke("AdminRun", "film", { "prep", shot.id })
	if not ok then
		log:warn("prep %s failed: %s", shot.id, tostring(err))
		return
	end
	if not pause(run, FilmShots.SETTLE) then
		return
	end
	local root = rootPart()
	local hum = humanoid()
	local camera = Workspace.CurrentCamera
	if not root or not hum or not camera then
		return
	end

	local offset: Vec = { x = map.offset.x, y = map.offset.y, z = map.offset.z }
	local posKeys = if shot.pos then worldKeys(shot.pos, offset) else nil
	local lookKeys = if shot.look then worldKeys(shot.look, offset) else nil
	local start = vecOf(root.Position)
	local target: Vec? = if shot.to then { x = shot.to.x + offset.x, y = start.y, z = shot.to.z + offset.z } else nil
	local facePoint: Vec? = if shot.face
		then { x = shot.face.x + offset.x, y = start.y, z = shot.face.z + offset.z }
		else nil
	local moveDir = (target and FilmPath.flatDir(start, target))
		or (facePoint and FilmPath.flatDir(start, facePoint))
		or vecOf((root.CFrame.LookVector * Vector3.new(1, 0, 1)).Unit)
	local faceDir = (facePoint and FilmPath.flatDir(start, facePoint)) or moveDir
	-- a boss shot circles the boss (scaled to its height), facing the filming character
	local boss: Model? = nil
	local orbit = shot.orbit
	if shot.focus == "boss" then
		boss = nearestBoss(root.Position)
		if not boss then
			log:warn("shot %s: no boss within %d studs", shot.id, BOSS_RANGE)
			return
		end
		local bossModel = boss :: Model
		local bossAt = vecOf(bossModel:GetPivot().Position)
		faceDir = FilmPath.flatDir(bossAt, start) or faceDir
		if orbit then
			orbit = FilmPath.scaleOrbit(orbit, math.clamp(bossModel:GetExtentsSize().Y / BOSS_SIZE, 1, 4))
		end
	end
	local function focusPosition(): Vector3?
		if boss then
			return if boss.Parent then boss:GetPivot().Position else nil
		end
		local live = rootPart()
		return if live then live.Position else nil
	end
	local smooth = vecOf(focusPosition() or root.Position)
	-- skills aim at the middle of the shot's monsters (in front of the character)
	local aimAt: Vector3? = nil
	local spawns = shot.spawns
	if spawns and #spawns > 0 then
		local sx, sz = 0, 0
		for _, s in spawns do
			sx += s.dx
			sz += s.dz
		end
		aimAt = Vector3.new(start.x + sx / #spawns, start.y - 3, start.z + sz / #spawns)
	end

	local function frameAt(elapsed: number, dt: number): CFrame
		local p = FilmPath.phase(elapsed, FilmShots.PREROLL, shot.seconds)
		local u = FilmPath.ease(shot.ease, math.clamp(p, 0, 1))
		local r = focusPosition()
		if r then
			local k = 1 - math.exp(-dt * (if orbit then ORBIT_RATE else FOLLOW_RATE))
			local ky = 1 - math.exp(-dt * FOLLOW_RATE_Y)
			smooth = {
				x = smooth.x + (r.X - smooth.x) * k,
				y = smooth.y + (r.Y - smooth.y) * ky,
				z = smooth.z + (r.Z - smooth.z) * k,
			}
		end
		local pos: Vec, look: Vec
		if posKeys and lookKeys and #posKeys > 0 and #lookKeys > 0 then
			pos, look = FilmPath.sample(posKeys, u), FilmPath.sample(lookKeys, u)
		elseif shot.follow then
			pos, look = FilmPath.follow(shot.follow, smooth, moveDir, u)
		elseif orbit then
			pos, look = FilmPath.orbit(orbit, smooth, faceDir, u)
		else
			pos, look = { x = start.x, y = start.y + 6, z = start.z + 12 }, start
		end
		camera.FieldOfView = FilmPath.blend(shot.fov, u, FilmShots.DEFAULT_FOV)
		return CFrame.lookAt(toVector(pos), toVector(look))
	end

	-- the first frame before the screen opens
	CameraController.Claim(LEASE, { lockMovement = true }) -- Scriptable from here
	camera.CFrame = frameAt(0, 0)
	local started = os.clock()
	local last = started
	local writer: RBXScriptConnection? = nil
	writer = RunService.RenderStepped:Connect(function()
		-- an error later in the shot ends the run: the writer goes with it
		if run.done then
			if writer then
				writer:Disconnect()
			end
			return
		end
		local now = os.clock()
		local cam = Workspace.CurrentCamera
		if cam and CameraController.Holder() == LEASE then
			cam.CameraType = Enum.CameraType.Scriptable
			cam.CFrame = frameAt(now - started, now - last)
		end
		last = now
	end)
	RunService.RenderStepped:Wait()
	black(false)

	local moveAt = FilmShots.PREROLL + (shot.moveAt or 0)
	local total = FilmShots.PREROLL + shot.seconds + FilmShots.HOLD
	local moving = false
	local lastMove = 0
	local speedBefore: number? = nil
	local speedSet: number? = nil
	local attacked = false
	local cast: { [number]: boolean } = {}
	local casts: { FilmShots.Cast } = shot.casts or {}
	while not run.stop do
		local elapsed = os.clock() - started
		if elapsed >= total then
			break
		end
		local inMove = elapsed - FilmShots.PREROLL
		if target and elapsed >= moveAt and elapsed < FilmShots.PREROLL + shot.seconds then
			local h = humanoid()
			if h and (not moving or elapsed - lastMove >= MOVE_RENEW) then
				if not moving and shot.walkSpeed and not shot.ride then
					speedBefore = h.WalkSpeed
					speedSet = shot.walkSpeed
					h.WalkSpeed = shot.walkSpeed :: number
				end
				h:MoveTo(toVector(target))
				moving = true
				lastMove = elapsed
			end
		end
		if shot.attack and not attacked and inMove >= 0 then
			attacked = true
			local enemy = TargetController.FindNearest(ATTACK_RANGE, false, false)
			if enemy then
				TargetController.SetTarget(enemy, true)
			end
		end
		for i, c in casts do
			if not cast[i] and inMove >= c.at then
				cast[i] = true
				SkillController.Cast(c.skill, aimAt)
			end
		end
		task.wait()
	end

	-- the end of the shot: black first, then everything stops
	black(true)
	if writer then
		writer:Disconnect()
	end
	local h = humanoid()
	local r = rootPart()
	if moving and h and r then
		h:MoveTo(r.Position)
	end
	if h and speedSet and h.WalkSpeed == speedSet and speedBefore then
		h.WalkSpeed = speedBefore
	end
	if shot.attack then
		TargetController.Clear()
	end
end

-- `activeShot` is set while the shot plays (the leader's crew waits in shots that are not about the boss).
local function playShot(run: Run, shot: FilmShots.Shot)
	activeShot = shot
	local ok: boolean, err: any = pcall(playShotIn, run, shot)
	activeShot = nil
	if not ok then
		error(err, 0)
	end
end

-- A run of shots --------------------------------------------------------------------------------------------------

local function play(run: Run, ids: { string }, delay: number)
	hideInterface()
	black(true)
	CameraController.Claim(LEASE, { lockMovement = true })
	WindowManager.SetEscapeOverride(function()
		run.stop = true
	end)
	if pause(run, delay) then
		for _, id in ids do
			if run.stop then
				break
			end
			local shot = FilmShots.get(id)
			if shot then
				playShot(run, shot)
			end
		end
	end
end

-- A scene (Data/FilmScenes) -----------------------------------------------------------------------------------------

local stage: Stage.Stage? = nil
local SELF_STEP = "VaelthornFilmSelf"
local LOOK_RATE = 9 -- per second: how fast a camera follows its focus in height (no bobbing)
local BLOCK_CHECK = 0.5 -- seconds between two looks whether something stands before the camera

-- The owner's character (and pet) is out of the picture on this client only: its parts are seen through every frame
-- (Roblox's camera script writes the same property), its lights, trails and particles are off until the end.
local selfHidden = false
local selfOff: { [Instance]: boolean } = {}

-- 2026-12-30: and so is everyone who does not belong to the scene: other players with their pets, the hunting ground's own
-- monsters (a boss stays: the scene is about it).
local bossGone: Model? = nil -- the fallen boss of a `win` take, and with it its warnings on the ground
local onTop: { [SurfaceGui]: boolean } = {} -- pooled warnings taken off the top of the picture
local clearParts: { BasePart } = {} -- what stands at FilmScenes.Scene.clear
local hiddenModels: { [Instance]: boolean } = {}
local CLEAR_RADIUS = 2.5 -- studs round a `clear` spot, and how big a thing there may be
local CLEAR_SIZE = 8
local FACE_RATE = 2.5 -- how quickly a portrait follows the boss turning, and its most in radians a second
local FACE_MAX = 1.9
local STRANGERS = 260 -- studs from the camera

local function strangers(into: { Instance })
	local camera = Workspace.CurrentCamera
	local from = if camera then camera.CFrame.Position else Vector3.zero
	for _, other in Players:GetPlayers() do
		if other ~= player and other.Character then
			table.insert(into, other.Character)
		end
	end
	local pets = Workspace:FindFirstChild("VaelthornPets")
	for _, pet in if pets then pets:GetChildren() else {} do
		local owner = pet:GetAttribute("OwnerId")
		if owner ~= nil and owner ~= player.UserId then
			table.insert(into, pet)
		end
	end
	local monsters = Workspace:FindFirstChild("Monsters")
	for _, model in if monsters then monsters:GetChildren() else {} do
		if
			model:IsA("Model")
			and Bosses.get(tostring(model:GetAttribute("MonsterId"))) == nil
			and model:GetAttribute(FilmScenes.TAG_PACK) == nil
			and (model:GetPivot().Position - from).Magnitude < STRANGERS
		then
			table.insert(into, model)
		end
	end
end

local function hideSelf()
	if selfHidden then
		return
	end
	selfHidden = true
	local parts: { any } = {}
	local age = math.huge
	local function gather()
		table.clear(parts)
		local own: { Instance } = {}
		if player.Character then
			player.Character:SetAttribute("FilmHidden", true)
			table.insert(own, player.Character)
		end
		local pets = Workspace:FindFirstChild("VaelthornPets")
		for _, pet in if pets then pets:GetChildren() else {} do
			if pet:GetAttribute("OwnerId") == player.UserId then
				table.insert(own, pet)
			end
		end
		strangers(own)
		if bossGone then
			table.insert(own, bossGone)
			-- and what the fight left on the ground (pooled pieces: seen again when the scene is over)
			for _, piece in Pool.folder():GetChildren() do
				if piece:IsA("BasePart") then
					hiddenModels[piece] = true
					table.insert(parts, piece)
				end
			end
		end
		for _, part in clearParts do
			hiddenModels[part] = true
			table.insert(parts, part)
		end
		for _, model in own do
			hiddenModels[model] = true
			for _, item in model:GetDescendants() do
				if item:IsA("BasePart") or item:IsA("Decal") then
					table.insert(parts, item)
				elseif
					item:IsA("ParticleEmitter")
					or item:IsA("Beam")
					or item:IsA("Trail")
					or item:IsA("Light")
					or item:IsA("Highlight")
				then
					local effect = item :: any
					if effect.Enabled then
						selfOff[item] = true
						effect.Enabled = false
					end
				end
			end
		end
	end
	RunService:BindToRenderStep(SELF_STEP, Enum.RenderPriority.Last.Value, function(dt)
		age += dt
		if age > 0.5 then
			age = 0
			gather()
		end
		for _, part in parts do
			part.LocalTransparencyModifier = 1
		end
		for _, item in Pool.folder():GetChildren() do
			local gui = if item.Name == "TelegraphSurface" then item:FindFirstChildOfClass("SurfaceGui") else nil
			if not gui then
				continue
			end
			if bossGone and gui.Enabled then
				selfOff[gui] = true
				gui.Enabled = false
			end
			-- in the game a warning shows through everyone; in a picture it lies under their feet
			for _, face in item:GetChildren() do
				if face:IsA("SurfaceGui") and face.AlwaysOnTop then
					onTop[face] = true
					face.AlwaysOnTop = false
				end
			end
		end
	end)
end

local function showSelf()
	if not selfHidden then
		return
	end
	selfHidden = false
	bossGone = nil
	table.clear(clearParts)
	for face in onTop do
		face.AlwaysOnTop = true
	end
	table.clear(onTop)
	RunService:UnbindFromRenderStep(SELF_STEP)
	for item in selfOff do
		if item.Parent then
			(item :: any).Enabled = true
		end
	end
	table.clear(selfOff)
	if player.Character then
		player.Character:SetAttribute("FilmHidden", nil)
	end
	local own = table.clone(hiddenModels)
	table.clear(hiddenModels)
	for model in own do
		if model:IsA("BasePart") then
			model.LocalTransparencyModifier = 0
		end
		for _, item in model:GetDescendants() do
			if item:IsA("BasePart") or item:IsA("Decal") then
				(item :: any).LocalTransparencyModifier = 0
			end
		end
	end
end

-- The picture's own light: Scene.exposure or Take.exposure, and Take.haze, put back by unlight.
local lightBefore: { exposure: number, air: Atmosphere?, density: number }? = nil

local function unlight()
	local before = lightBefore
	lightBefore = nil
	if before then
		Lighting.ExposureCompensation = before.exposure
		if before.air then
			before.air.Density = before.density
		end
	end
end

local function light(scene: FilmScenes.Scene, take: FilmScenes.Take)
	unlight()
	local exposure = take.exposure or scene.exposure
	if not exposure and not take.haze then
		return
	end
	local air = Lighting:FindFirstChildOfClass("Atmosphere")
	local before = { exposure = Lighting.ExposureCompensation, air = air, density = if air then air.Density else 0 }
	lightBefore = before
	Lighting.ExposureCompensation = before.exposure + (exposure or 0)
	if air then
		air.Density = before.density * (take.haze or 1)
	end
end

local function dropStage()
	HudCover.Film:set(false)
	CombatFxController.Quiet(false)
	CombatFxController.StandIn(nil)
	unlight()
	showSelf()
	if stage then
		stage:Destroy()
		stage = nil
	end
end

-- The feet of the owner's character.
local function ownFeet(): Vector3
	local root, hum = rootPart(), humanoid()
	if not root then
		return Vector3.zero
	end
	return root.Position - Vector3.new(0, root.Size.Y / 2 + (if hum then hum.HipHeight else 2), 0)
end

-- The flat direction `from` turned toward `to`, softly and never faster than FACE_MAX.
local function turned(from: Vec, to: Vec, dt: number): Vec
	local now = math.atan2(from.x, from.z)
	local off = (math.atan2(to.x, to.z) - now + math.pi) % (2 * math.pi) - math.pi
	now += math.clamp(off * (1 - math.exp(-dt * FACE_RATE)), -FACE_MAX * dt, FACE_MAX * dt)
	return { x = math.sin(now), y = 0, z = math.cos(now) }
end

-- One take: the camera of `take` over the stage's action from its second `from`.
local function playTake(run: Run, scene: FilmScenes.Scene, set: Stage.Stage, take: FilmScenes.Take)
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local boss = if scene.boss then nearestBoss(ownFeet()) else nil
	local from = take.from or 0
	local owner = ownFeet()
	bossGone = if take.win then boss else nil
	set:Place(from, owner, boss, take.win, take.calm)
	local shot = take.camera
	local orbit = shot.orbit
	local bossFocus = shot.focus == "boss" and boss ~= nil
	if bossFocus and orbit then
		orbit = FilmPath.scaleOrbit(orbit, math.clamp((boss :: Model):GetExtentsSize().Y / BOSS_SIZE, 1, 4))
	end
	-- map-local keys; their heights are over the ground where the camera looks first
	local function keys(source: { Vec }?): { Vec }?
		local looks = shot.look
		if not source or not looks or #looks == 0 then
			return nil
		end
		local ground = set:Ground(looks[1].x, looks[1].z)
		local out = {}
		for _, k in source do
			table.insert(out, { x = k.x + set.offset.X, y = k.y + ground, z = k.z + set.offset.Z })
		end
		return out
	end
	local posKeys, lookKeys = keys(shot.pos), keys(shot.look)
	-- a boss turns and steps about: the camera keeps the side it chose, the boss's own bobbing stays out
	local centre = if bossFocus then vecOf((boss :: Model):GetPivot().Position) else nil
	local bossDir = if centre then FilmPath.flatDir(centre, vecOf(owner)) else nil
	local smooth: Vec? = nil
	local followWay: Vec? = nil
	local function frameAt(elapsed: number, dt: number): CFrame?
		local p = FilmPath.phase(elapsed, FilmScenes.PREROLL, take.seconds)
		local u = FilmPath.ease(take.ease, math.clamp(p, 0, 1))
		local pos: Vec, look: Vec
		if posKeys and lookKeys then
			pos, look = FilmPath.sample(posKeys, u), FilmPath.sample(lookKeys, u)
		else
			local at: Vector3?, way = set:Focus()
			if shot.focus == "party" then
				at, way = set:Party()
			end
			if bossFocus then
				at = if (boss :: Model).Parent then (boss :: Model):GetPivot().Position else nil
				-- a portrait goes round with the boss's face (Grimrok ran past the camera: a take of its cape)
				if take.calm and at and bossDir then
					bossDir = turned(bossDir, vecOf((boss :: Model):GetPivot().LookVector), dt)
				end
				way = if bossDir then toVector(bossDir) else way
			end
			if not at and not smooth then
				return nil
			end
			local target = if at then vecOf(at) else smooth :: Vec
			local s = smooth or target
			local ky = 1 - math.exp(-dt * LOOK_RATE)
			local k = if bossFocus or shot.focus == "party" then 1 - math.exp(-dt * ORBIT_RATE) else 1
			s = {
				x = s.x + (target.x - s.x) * k,
				y = s.y + (target.y - s.y) * ky,
				z = s.z + (target.z - s.z) * k,
			}
			smooth = s
			if shot.follow then
				-- round a corner in one soft swing (scene 3: the rider turned and the picture jumped)
				local eased = if followWay then turned(followWay, vecOf(way), dt) else vecOf(way)
				followWay = eased
				pos, look = FilmPath.follow(shot.follow, s, eased, u)
			elseif orbit then
				pos, look = FilmPath.orbit(orbit, s, vecOf(way), u)
			else
				return nil
			end
		end
		-- never under the ground
		local ground = Workspace:Raycast(toVector(pos) + Vector3.new(0, 12, 0), Vector3.new(0, -40, 0), set.params)
		if ground and ground.Instance:IsA("Terrain") and pos.y < ground.Position.Y + 0.6 then
			pos = { x = pos.x, y = ground.Position.Y + 0.6, z = pos.z }
		end
		local fov = FilmPath.blend(take.fov, u, FilmShots.DEFAULT_FOV)
		local size = camera.ViewportSize
		camera.FieldOfView = if size.X > size.Y and not scene.boss
			then FilmPath.lens(fov, FilmScenes.WIDE_LENS)
			else fov
		return CFrame.lookAt(toVector(pos), toVector(look))
	end

	CameraController.Claim(LEASE, { lockMovement = true })
	camera.CameraType = Enum.CameraType.Scriptable
	local first = frameAt(0, 0)
	if first then
		camera.CFrame = first
	end
	-- the place streams in round the camera's first picture
	pcall(function()
		player:RequestStreamAroundAsync(camera.CFrame.Position, 3)
	end)
	if not pause(run, FilmScenes.SETTLE) then
		return
	end
	light(scene, take)
	if not take.win and not take.calm then
		Net.Invoke("AdminRun", "film", { "go", scene.id, tostring(from), if take.still then "still" else "" })
	end
	if run.stop then
		return
	end
	local total = FilmScenes.PREROLL + take.seconds + FilmScenes.HOLD
	local elapsed, checked, blocked = 0, 0, 0
	local done = false
	local failure: string? = nil
	local writer = RunService.RenderStepped:Connect(function(dt)
		if done then
			return
		end
		local ok, err = pcall(function()
			set:Step(dt)
			elapsed += dt
			local before = lightBefore
			if before and before.air and take.haze then
				before.air.Density = before.density * take.haze -- (the weather writes it too)
			end
			local at = frameAt(elapsed, dt)
			local cam = Workspace.CurrentCamera
			if at and cam and CameraController.Holder() == LEASE then
				cam.CameraType = Enum.CameraType.Scriptable
				cam.CFrame = at
				-- a wall or a roof before the lens: said in the console, so a test run finds it
				if elapsed - checked >= BLOCK_CHECK then
					checked = elapsed
					local focus = if posKeys and lookKeys
						then at.Position + at.LookVector * 12
						else toVector(smooth or vecOf(at.Position))
					if Workspace:Raycast(at.Position, (focus - at.Position) * 0.95, set.params) then
						blocked += 1
					end
				end
			end
		end)
		if not ok then
			failure = tostring(err)
			done = true
		end
	end)
	RunService.RenderStepped:Wait()
	black(false)
	while not run.stop and not done and elapsed < total do
		task.wait()
	end
	black(true)
	done = true
	writer:Disconnect()
	if failure then
		error(failure, 0)
	end
	if blocked > 0 then
		log:warn("scene %d (%s): something stood before the camera %d times", scene.n, scene.id, blocked)
	end
end

-- The owner plays, the crowd and the monsters go on until /film stop.
local function playHud(run: Run, scene: FilmScenes.Scene, set: Stage.Stage)
	set:Place(0, ownFeet(), if scene.boss then nearestBoss(ownFeet()) else nil)
	if not pause(run, FilmScenes.HUD_COUNT) then
		return
	end
	if scene.zoom then
		CameraController.SetZoom(scene.zoom)
	end
	HudCover.Film:set(true) -- no reward cards and no DEV button in the picture
	removeOverlay()
	local length = FilmScenes.length(scene)
	local strolling = scene.crowd ~= nil and scene.crowd.plan == "stroll" -- walkers just walk on
	local opened = false
	while not run.stop do
		-- the action over: the fighters start their casts again
		if not opened or (set.time >= length and not strolling) then
			set.time = 0
			opened = true
			Net.Invoke("AdminRun", "film", { "go", scene.id, "0" })
		end
		set:Step(RunService.RenderStepped:Wait())
	end
end

-- The small things standing at the `clear` spots of a scene. The world's decoration answers no spatial query, so all of
-- it is looked through once, behind the slate.
local function findClear(spots: { { number } }, set: Stage.Stage)
	local at: { Vector3 } = {}
	for _, spot in spots do
		local ground = set:Ground(spot[1] + 2, spot[2])
		table.insert(at, Vector3.new(set.offset.X + spot[1], ground + 2.5, set.offset.Z + spot[2]))
	end
	for _, item in Workspace:GetDescendants() do
		if item:IsA("BasePart") and item.Anchored and item.Size.Magnitude < CLEAR_SIZE then
			for _, spot in at do
				if ((item.Position - spot) * Vector3.new(1, 0.5, 1)).Magnitude < CLEAR_RADIUS then
					table.insert(clearParts, item)
				end
			end
		end
	end
	if #clearParts == 0 then
		log:warn("nothing to clear was found")
	end
end

local function playScene(run: Run, scene: FilmScenes.Scene, delay: number, lang: string?)
	local function alive(): boolean
		return not run.stop
	end
	local view, own = Workspace.CurrentCamera, rootPart()
	if view and own then
		zoomBefore = math.clamp((view.CFrame.Position - own.Position).Magnitude, 10, 40)
	end
	WindowManager.CloseAll()
	Text.setFilm(lang) -- behind the slate, so the interface has changed before the picture opens
	local name = Text.now("film.slate", { n = scene.n })
	if lang then
		name ..= ` · {string.upper(lang)}`
	end
	if not scene.hud then
		hideInterface()
		WindowManager.SetEscapeOverride(function()
			run.stop = true
		end)
	end
	black(true, name)
	if not pause(run, delay) then
		return
	end
	if not scene.hud then
		CameraController.Claim(LEASE, { lockMovement = true })
	end
	local function set(): boolean
		local ok, err = Net.Invoke("AdminRun", "film", { "set", scene.id })
		if not ok then
			log:warn("scene %d: %s", scene.n, tostring(err))
		end
		return ok == true and alive()
	end
	if not set() then
		return
	end
	if not scene.hud then
		hideSelf()
	end
	local made = Stage.new(scene, { VfxController = VfxController, AnimationController = AnimationController })
	stage = made
	if not scene.hud then
		CombatFxController.StandIn(function(attacker: Model?): (Model?, number)
			return made:Struck(attacker), math.random(FilmScenes.TAKEN[1], FilmScenes.TAKEN[2])
		end)
	end
	made:Load(alive)
	if run.stop then
		return
	end
	if scene.clear then
		findClear(scene.clear, made)
	end
	if scene.hud then
		playHud(run, scene, made)
		return
	end
	for k, take in scene.takes do
		-- the slate tells the edit which take follows
		black(true, `{name} · {Text.now("film.slate.take", { k = k, of = #scene.takes })}`)
		if (k > 1 and not set()) or not pause(run, FilmScenes.SLATE) then
			return
		end
		if take.win then
			CombatFxController.Quiet(true)
			Net.Invoke("AdminRun", "film", { "go", scene.id, "0", "win" }) -- the fight rests
			if not pause(run, FilmScenes.WIN_CLEAR) then
				return
			end
		end
		black(true)
		playTake(run, scene, made, take)
		if run.stop then
			return
		end
	end
end

local function finish(run: Run)
	local function try(label: string, fn: () -> ())
		local ok: boolean, err: any = pcall(fn)
		if not ok then
			log:warn("cleanup %s failed: %s", label, tostring(err))
		end
	end
	try("server", function()
		Net.Invoke("AdminRun", "film", { "end" })
	end)
	try("escape", function()
		WindowManager.SetEscapeOverride(nil)
	end)
	try("camera", function()
		local camera = Workspace.CurrentCamera
		if camera and fovBefore then
			camera.FieldOfView = fovBefore
		end
		fovBefore = nil
		CameraController.Release(LEASE)
		if zoomBefore then
			CameraController.SetZoom(zoomBefore)
		end
		zoomBefore = nil
	end)
	try("stage", dropStage)
	try("language", function()
		Text.setFilm(nil)
	end)
	try("interface", restoreInterface)
	try("overlay", removeOverlay)
	run.done = true
	if current == run then
		current = nil
	end
end

local function stopCurrent()
	local run = current
	if not run then
		return
	end
	run.stop = true
	local deadline = os.clock() + 10
	while not run.done and os.clock() < deadline do
		task.wait()
	end
end

local ALL_GAP = 1.5 -- seconds between two scenes of /film all, back in the owner's place
local chain: Run? = nil -- the run after which /film all goes on

local function start(body: (Run) -> (), after: (() -> ())?)
	stopCurrent()
	local run: Run = { stop = false, done = false }
	current = run
	chain = if after then run else nil
	task.spawn(function()
		local ok: boolean, err: any = pcall(body, run)
		if not ok then
			log:warn("film failed: %s", tostring(err))
		end
		finish(run)
		-- stopped (Escape, /film stop, another scene): the rest of /film all does not come
		if after and not run.stop then
			task.wait(ALL_GAP)
			if chain == run and not run.stop then
				after()
			end
		end
	end)
end

-- Crew mode -------------------------------------------------------------------------------------------------------

type Crew = { stop: boolean }

local CREW_TICK = 0.2
local CREW_ENGAGE = 2 -- seconds between attempts to (re)start the auto-attack on the boss

local crew: Crew? = nil

-- The leader's crew waits while its camera plays a shot that is not about the boss (skills, rides, views).
local function crewWaits(): boolean
	local shot = activeShot
	return shot ~= nil and shot.focus ~= "boss"
end

-- Radius of a model's body: its root part's footprint (the server's EntityService.Body), 1 without a root.
local function bodyRadius(model: Model): number
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	return if root then math.max(root.Size.X, root.Size.Z) / 2 else 1
end

-- The learned skills of `list` (2026-12-11: an unlearned one only says "not learned" and does nothing on screen).
local function learned(list: { string }?): { string }
	local out = {}
	local ids: { string } = list or {}
	for _, id in ids do
		if SkillController.Rank(id) > 0 then
			table.insert(out, id)
		end
	end
	return out
end

-- A living crew member's character to heal (the healer itself too), at random.
local function healTarget(rng: Random): Model?
	local list = {}
	for _, other in Players:GetPlayers() do
		local character = other.Character
		local hum = character and character:FindFirstChildOfClass("Humanoid")
		if character and hum and hum.Health > 0 and character:GetAttribute("CharName") ~= nil then
			table.insert(list, character)
		end
	end
	return if #list > 0 then list[rng:NextInteger(1, #list)] else nil
end

local function runCrew(state: Crew, slot: number, of: number, seconds: number)
	local class = State.Get({ "character", "class" })
	local role = if type(class) == "string" then FilmShots.crew[class] else nil
	if not role then
		log:warn("crew: no role for class %s", tostring(class))
		return
	end
	local skills, heals = learned(role.skills), learned(role.heals)
	if #skills == 0 then
		log:warn("crew: %s knows none of its crew skills", tostring(class))
	end
	local rng = Random.new()
	local angle = 360 * slot / math.max(of, 1)
	local deadline = os.clock() + seconds
	local nextStep, nextEngage, nextCast = 0, 0, os.clock() + rng:NextNumber(0.3, 1.2)
	local nextHeal = os.clock() + rng:NextNumber(FilmShots.CREW_HEAL_GAP[1], FilmShots.CREW_HEAL_GAP[2])
	local castIndex, healIndex = 1, 1
	local engaged: Model? = nil
	-- A ranged role only selects the boss: the auto-attack would walk it into weapon reach.
	local function engage(boss: Model)
		if role.ranged then
			TargetController.SetTarget(boss, false)
		else
			TargetController.Retaliate(boss)
		end
	end
	while not state.stop and os.clock() < deadline do
		local root, hum = rootPart(), humanoid()
		local boss = if root then nearestBoss(root.Position) else nil
		if root and hum and hum.Health > 0 and boss and not crewWaits() then
			local now = os.clock()
			local bossAt = boss:GetPivot().Position
			if now >= nextStep then
				angle += rng:NextNumber(-FilmShots.CREW_DRIFT, FilmShots.CREW_DRIFT)
				local radius = bodyRadius(boss) + role.radius
				local a = math.rad(angle)
				hum:MoveTo(
					Vector3.new(bossAt.X + math.cos(a) * radius, root.Position.Y, bossAt.Z + math.sin(a) * radius)
				)
				nextStep = now + rng:NextNumber(FilmShots.CREW_STEP[1], FilmShots.CREW_STEP[2])
			end
			if now >= nextEngage and (engaged ~= boss or role.ranged or not TargetController.IsAttacking()) then
				engaged = boss
				nextEngage = now + CREW_ENGAGE
				engage(boss)
			end
			if #heals > 0 and now >= nextHeal then
				local ally = healTarget(rng)
				if ally then
					-- the heal goes to the selected ally; the boss is selected again right after the cast
					TargetController.SetTarget(ally, false)
					SkillController.Cast(heals[healIndex])
					healIndex = healIndex % #heals + 1
					engage(boss)
				end
				nextHeal = now + rng:NextNumber(FilmShots.CREW_HEAL_GAP[1], FilmShots.CREW_HEAL_GAP[2])
				nextCast = math.max(nextCast, now + 0.6)
			elseif #skills > 0 and now >= nextCast then
				-- ground skills land at the boss's feet
				SkillController.Cast(skills[castIndex], Vector3.new(bossAt.X, root.Position.Y - 3, bossAt.Z))
				castIndex = castIndex % #skills + 1
				nextCast = now + rng:NextNumber(FilmShots.CREW_CAST_GAP[1], FilmShots.CREW_CAST_GAP[2])
			end
		end
		task.wait(CREW_TICK)
	end
	if engaged then
		TargetController.Clear()
	end
	local root, hum = rootPart(), humanoid()
	if root and hum then
		hum:MoveTo(root.Position)
	end
end

local function startCrew(slot: number, of: number, seconds: number)
	if crew then
		crew.stop = true
	end
	local state: Crew = { stop = false }
	crew = state
	task.spawn(function()
		local ok: boolean, err: any = pcall(runCrew, state, slot, of, seconds)
		if not ok then
			log:warn("crew failed: %s", tostring(err))
		end
		if crew == state then
			crew = nil
		end
	end)
end

-- Actors -----------------------------------------------------------------------------------------------------------

-- The monster model of an entity id (Workspace.Monsters, attribute EntityId), or nil.
local function monsterModel(entityId: any): Model?
	local folder = Workspace:FindFirstChild("Monsters")
	if type(entityId) ~= "string" or not folder then
		return nil
	end
	for _, model in folder:GetChildren() do
		if model:IsA("Model") and model:GetAttribute("EntityId") == entityId then
			return model
		end
	end
	return nil
end

local function isModel(v: any): boolean
	return typeof(v) == "Instance" and v:IsA("Model") and v.Parent ~= nil
end

-- { m = actor model, s = skill id, t = boss entity id?, a = ally model? }
local function actorCast(data: any)
	if type(data) ~= "table" or not isModel(data.m) or type(data.s) ~= "string" then
		return
	end
	local target = monsterModel(data.t)
	local ally = if isModel(data.a) then data.a else nil
	VfxController.Preview(data.m, data.s, target, ally)
end

-- { models = { Model }, emotes = { string } }: one emote per figure.
local function actorLine(data: any)
	if type(data) ~= "table" or type(data.models) ~= "table" or type(data.emotes) ~= "table" then
		return
	end
	for i, model in data.models do
		local emote = data.emotes[i]
		if isModel(model) and type(emote) == "string" then
			AnimationController.Emote(model, emote)
		end
	end
end

function FilmController.Init(registry)
	Registry = registry
	UIController = registry.Get("UIController")
	CameraController = registry.Get("CameraController")
	WindowManager = registry.Get("WindowManager")
	SkillController = registry.Get("SkillController")
	TargetController = registry.Get("TargetController")
	SettingsController = registry.Get("SettingsController")
	VfxController = registry.Get("VfxController")
	CombatFxController = registry.Get("CombatFxController")
	AnimationController = registry.Get("AnimationController")
end

function FilmController.Start()
	Net.On("AdminClient", function(action: any, arg: any)
		if action ~= "film" then
			return
		end
		if arg == "stop" then
			chain = nil
			local run = current
			if run then
				run.stop = true
			end
			return
		elseif arg == "crewStop" then
			if crew then
				crew.stop = true
			end
			return
		end
		if type(arg) == "table" and arg.actorCast ~= nil then
			actorCast(arg.actorCast)
			return
		elseif type(arg) == "table" and arg.actorLine ~= nil then
			actorLine(arg.actorLine)
			return
		end
		if type(arg) == "table" and type(arg.crew) == "table" then
			local c = arg.crew
			if type(c.slot) == "number" and type(c.of) == "number" and type(c.seconds) == "number" then
				startCrew(c.slot, c.of, math.min(c.seconds, FilmShots.CREW_SECONDS))
			end
			return
		end
		if type(arg) ~= "table" then
			return
		end
		local scene = if type(arg.scene) == "string" then FilmScenes.get(arg.scene) else nil
		if scene then
			local wait = if type(arg.delay) == "number" then math.clamp(arg.delay, 0, FilmShots.MAX_DELAY) else 0
			local lang = if type(arg.lang) == "string" then arg.lang else nil
			task.spawn(
				start,
				function(run)
					playScene(run, scene, wait, lang)
				end,
				if arg.all == true
					then function()
						Net.Invoke("AdminRun", "film", { FilmScenes.ALL, tostring(scene.n + 1) })
					end
					else nil
			)
			return
		end
		if type(arg.ids) ~= "table" then
			return
		end
		local ids: { string } = {}
		for _, id in arg.ids do
			if type(id) == "string" and FilmShots.get(id) then
				table.insert(ids, id)
			end
		end
		local delay = if type(arg.delay) == "number" then math.clamp(arg.delay, 0, FilmShots.MAX_DELAY) else 0
		if #ids > 0 then
			task.spawn(start, function(run)
				play(run, ids, delay)
			end)
		end
	end)
end

return FilmController
