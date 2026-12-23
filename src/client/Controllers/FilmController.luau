--!strict
-- Admin /film (promo recordings, 2026-12-10): plays Data/FilmShots with the camera while the owner records the screen
-- in Roblox Player (60 fps, Win+Alt+R). The server's /film sends the shot ids (AdminClient "film"); this controller
-- hides every interface (own HUD and windows, other ScreenGuis, name plates and other billboards, Roblox's core UI,
-- chat bubbles, the mouse), mutes the music group, quiets barks and holds the camera ("film" lease). Per shot: a black
-- screen, AdminRun "film prep <shot>" (hour, teleport, mount, monsters, Admin/Film), SETTLE seconds for streaming,
-- then the first frame for PREROLL seconds, the move (Logic/FilmPath: spline keys, follow or orbit), walking / riding
-- to `to`, attacking and casts on time, HOLD seconds on the last frame and black again. At the end AdminRun "film end"
-- and everything comes back. Damage numbers stay (CombatFxController's own ScreenGui). Escape or /film stop ends it.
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
local TextChatService = game:GetService("TextChatService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Bosses = require(Shared.Data.Bosses)
local FilmPath = require(Shared.Logic.FilmPath)
local FilmShots = require(Shared.Data.FilmShots)
local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local State = require(script.Parent.Parent.UI.State)
local CameraShake = require(script.Parent.Parent.Vfx.CameraShake)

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
	if not (gui:IsA("ScreenGui") or gui:IsA("BillboardGui")) then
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

local function hideInterface()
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
local function black(on: boolean)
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
		overlay = frame
		gui.Parent = playerGui
	end
	local frame = overlay :: Frame
	frame.BackgroundTransparency = if on then 0 else 1
end

local function removeOverlay()
	if overlay then
		local gui = overlay.Parent
		overlay = nil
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

local function start(ids: { string }, delay: number)
	stopCurrent()
	local run: Run = { stop = false, done = false }
	current = run
	task.spawn(function()
		local ok: boolean, err: any = pcall(play, run, ids, delay)
		if not ok then
			log:warn("film failed: %s", tostring(err))
		end
		finish(run)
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
	AnimationController = registry.Get("AnimationController")
end

function FilmController.Start()
	Net.On("AdminClient", function(action: any, arg: any)
		if action ~= "film" then
			return
		end
		if arg == "stop" then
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
		if type(arg) ~= "table" or type(arg.ids) ~= "table" then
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
			task.spawn(start, ids, delay)
		end
	end)
end

return FilmController
