--!strict
-- The intro moments of a new character (start-R02, audit "pierwsza godzina": wow P1 / P7, samouczek P5, godzina P3;
-- data Data/Cutscenes.INTRO, rules Logic/Cutscenes, saving IntroService, effects Vfx/IntroFx).
-- The arrival flight: when the server owes it (player attribute INTRO.attribute false, quests.scenes flag false) and
-- the player is idle in the world, the camera flies the INTRO.arrival legs (the snowy horn of the Frost Peaks, low over
-- the Meadows to the gate, over the fields, the east gate and the roofs to the square), the title "Vaelthorn" comes over
-- the walls, a frost gust and the dragon's shadow cross the city with a roar, the town hall's bell tolls and the camera
-- comes down behind the player's back. Legs on other maps are streamed in behind a white frost cut (a leg whose ground
-- never came is left out). Skip: the "Skip" button, Escape or pad B at once; a click, a tap, Space, Enter or pad A asks
-- once more ("Click once more to skip"). At the end, skipped or not, the server hears IntroSeen("arrival") and sets the
-- attribute true (the tutorial starts on it).
-- The omen: after the server's IntroMoment "frostOmen" (enough kills on the Meadows), once the player is idle there
-- and has not been hurt for INTRO.omen.calm s nor fought for Config.Cutscene.calm s: a figure in a grey cloak on the highest visible ground ahead, frosted
-- tracks lead to it, Mira's line, the figure vanishes in frost (7 s, skippable); then IntroSeen("frostOmen").
-- The first kill (a gold flash, a coin flying to the player, a chime) and the first skill (a small title card with the
-- skill's name and a column of the class's light) play when the server sends them.
-- Both scenes take the camera through CameraController (lease "intro", movement locked) and hold the story scenes
-- (CutsceneController.Hold: no story scene starts meanwhile, the music plays the mood of INTRO.*.music); every cleanup
-- step runs on its own, so a failing one never leaves the camera, the movement or the HUD taken.

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Classes = require(Shared.Data.Classes)
local Config = require(Shared.Config)
local CutsceneData = require(Shared.Data.Cutscenes)
local Cutscenes = require(Shared.Logic.Cutscenes)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local Npcs = require(Shared.Data.Npcs)
local Skills = require(Shared.Data.Skills)

local Cinematic = require(script.Parent.Parent.Vfx.Cinematic)
local CutsceneFigure = require(script.Parent.Parent.Vfx.CutsceneFigure)
local CutsceneScreen = require(script.Parent.Parent.UI.Screens.Cutscene)
local Device = require(script.Parent.Parent.UI.Device)
local IntroFx = require(script.Parent.Parent.Vfx.IntroFx)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)

local log = Log.new("IntroController")

local IntroController = {
	Name = "IntroController",
	Deps = {
		"CutsceneController",
		"CameraController",
		"UIController",
		"WindowManager",
		"WorldController",
		"SfxController",
		"SettingsController",
	},
}

type Vec = Cutscenes.Vec
type Flight = CutsceneData.Flight
type FlightLeg = CutsceneData.FlightLeg
type FlightEvent = CutsceneData.FlightEvent

local INTRO = CutsceneData.INTRO
local LEASE = "intro"
local SKIP_ACTION = "VaelthornIntroSkip"
local ASK_ACTION = "VaelthornIntroAsk"
local ASK_WINDOW = 2.5 -- seconds the "once more to skip" stays armed
local POLL = 0.5
local SAFETY = 30
local FROST_BLUE = Color3.fromRGB(150, 200, 240)

local CutsceneController: any
local CameraController: any
local UIController: any
local WindowManager: any
local WorldController: any
local SfxController: any
local SettingsController: any
local Registry: any

local running = false
local triedArrival: string? = nil -- the character whose arrival this session already started (one try a session)
local omenDue = false -- the server sent the omen's turn this session
local lastHurt = 0
local pendingSkill: string? = nil

local function root(): BasePart?
	local character = Players.LocalPlayer.Character
	return character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function low(): boolean
	return State.Get({ "account", "settings", "quality" }) == "low"
end

local function flag(name: string): any
	local scenes = State.Get({ "character", "quests", "scenes" })
	return if type(scenes) == "table" then scenes[name] else nil
end

local function idle(): boolean
	if running or State.Get({ "session", "phase" }) ~= "playing" or State.Get({ "death" }) ~= nil then
		return false
	end
	if not root() or WorldController.IsLoading() or CutsceneController.IsPlaying() then
		return false
	end
	return State.Get({ "questUse" }) == nil and not WindowManager.HasModal()
end

local function offsetOf(mapId: string): Vector3
	local map = Maps.get(mapId)
	return if map then Vector3.new(map.offset.x, map.offset.y, map.offset.z) else Vector3.zero
end

-- The terrain's height at a point (rays from high above that see the terrain only: roofs and trees do not count).
local terrainParams = RaycastParams.new()
terrainParams.FilterType = Enum.RaycastFilterType.Include
local function terrainY(point: Vector3): number?
	terrainParams.FilterDescendantsInstances = { Workspace.Terrain }
	local hit =
		Workspace:Raycast(Vector3.new(point.X, point.Y + 1500, point.Z), Vector3.new(0, -3000, 0), terrainParams)
	return if hit then hit.Position.Y else nil
end

local function solidParams(folder: Instance): RaycastParams
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local list: { Instance } = { folder }
	local character = Players.LocalPlayer.Character
	if character then
		table.insert(list, character)
	end
	params.FilterDescendantsInstances = list
	return params
end

local function report(id: string)
	task.spawn(function()
		local ok = Net.Invoke("IntroSeen", id)
		if not ok then
			task.wait(2)
			if not Net.Invoke("IntroSeen", id) then
				log:warn("IntroSeen %s failed", id)
			end
		end
	end)
end

local function v3(t: Vec): Vector3
	return Vector3.new(t.x, t.y, t.z)
end

local function vec(v: Vector3): Vec
	return { x = v.X, y = v.Y, z = v.Z }
end

-- A moment on screen ----------------------------------------------------------------------------------------------

type Moment = {
	scope: any,
	folder: Folder,
	finished: boolean,
	reason: string?,
	black: any,
	frost: any,
	shadow: any,
	speaker: any,
	line: any,
	finish: (reason: string) -> (),
	cleanups: { () -> () },
}

-- Opens a moment: the story scenes held, windows closed, hotkeys and the HUD off, the movement locked, the overlay
-- with its bars and "Skip", the skip inputs. `ask`: a click / tap / Space first asks again (the flight); else it skips.
local function open(name: string, music: string, seconds: number, ask: boolean, onEnd: (reason: string) -> ()): Moment
	local scope = Fusion.scoped(Fusion)
	local hotkeys = WindowManager.HotkeysEnabled()
	local releaseHold = CutsceneController.Hold(music)
	local moment: Moment
	local askedAt = -math.huge
	moment = {
		scope = scope,
		folder = IntroFx.folder("VaelthornIntro"),
		finished = false,
		reason = nil,
		black = scope:Value(0),
		frost = scope:Value(0),
		shadow = scope:Value(nil :: number?),
		speaker = scope:Value(nil :: string?),
		line = scope:Value(nil :: string?),
		cleanups = {},
		finish = function(reason: string)
			if moment.finished then
				return
			end
			moment.finished = true
			moment.reason = reason
			log:info("%s ended (%s)", name, reason)
			task.spawn(function()
				local function try(label: string, fn: () -> ())
					local ok: boolean, err: any = pcall(fn)
					if not ok then
						log:warn("%s: cleanup %s failed: %s", name, label, tostring(err))
					end
				end
				if reason ~= "done" then
					try("fade out", function()
						local from = Fusion.peek(moment.black)
						local start = os.clock()
						while os.clock() - start < 0.3 do
							moment.black:set(from + (1 - from) * (os.clock() - start) / 0.3)
							RunService.RenderStepped:Wait()
						end
						moment.black:set(1)
					end)
				end
				for i = #moment.cleanups, 1, -1 do
					try("step", moment.cleanups[i])
				end
				try("camera", function()
					CameraController.Release(LEASE)
				end)
				try("input", function()
					ContextActionService:UnbindAction(SKIP_ACTION)
					ContextActionService:UnbindAction(ASK_ACTION)
					WindowManager.SetEscapeOverride(nil)
				end)
				try("world", function()
					WorldController.PreviewEnvironment(nil)
					moment.folder:Destroy()
				end)
				try("hud", function()
					UIController.SetHudHidden(false)
					WindowManager.SetHotkeysEnabled(hotkeys)
					Cinematic.hint(nil)
				end)
				try("barks", function()
					local barks = Registry and Registry.Get("BarkController")
					if barks then
						barks.SetQuiet(LEASE, false)
					end
				end)
				try("overlay", function()
					moment.speaker:set(nil)
					moment.line:set(nil)
					moment.shadow:set(nil)
					moment.frost:set(0)
					local start = os.clock()
					while os.clock() - start < 0.35 do
						moment.black:set(1 - (os.clock() - start) / 0.35)
						RunService.RenderStepped:Wait()
					end
					Fusion.doCleanup(scope)
				end)
				releaseHold()
				running = false
				try("report", function()
					onEnd(reason)
				end)
			end)
		end,
	}
	local function skip()
		moment.finish("skipped")
	end
	local function askOrSkip()
		if not ask or os.clock() - askedAt < ASK_WINDOW then
			skip()
			return
		end
		askedAt = os.clock()
		local key = if Fusion.peek(Device.Touch) then "intro.skipAgainTouch" else "intro.skipAgain"
		moment.speaker:set(nil)
		moment.line:set(Text.now(key))
		task.delay(ASK_WINDOW, function()
			if not moment.finished and os.clock() - askedAt >= ASK_WINDOW - 0.05 then
				moment.line:set(nil)
			end
		end)
	end
	local barks = Registry and Registry.Get("BarkController")
	if barks then
		barks.SetQuiet(LEASE, true)
	end
	WindowManager.CloseAll()
	WindowManager.SetHotkeysEnabled(false)
	CameraController.Claim(LEASE, {
		camera = false,
		lockMovement = true,
		ttl = seconds + SAFETY,
		onLost = function()
			moment.finish("lost")
		end,
	})
	CutsceneScreen(scope, {
		Title = nil :: string?,
		Subtitle = nil :: string?,
		Speaker = moment.speaker,
		Line = moment.line,
		Card = false,
		CardDim = Config.Cutscene.cardDim,
		Black = moment.black,
		Frost = moment.frost,
		Shadow = moment.shadow,
		NextVisible = false,
		OnSkip = skip,
		OnNext = askOrSkip,
	}).Parent =
		UIController.GetLayer("Modals")
	WindowManager.SetEscapeOverride(skip)
	ContextActionService:BindActionAtPriority(SKIP_ACTION, function(_, inputState): Enum.ContextActionResult
		if inputState == Enum.UserInputState.Begin then
			skip()
		end
		return Enum.ContextActionResult.Sink
	end, false, 3000, Enum.KeyCode.ButtonB)
	ContextActionService:BindActionAtPriority(ASK_ACTION, function(_, inputState): Enum.ContextActionResult
		if inputState == Enum.UserInputState.Begin then
			askOrSkip()
		end
		return Enum.ContextActionResult.Sink
	end, false, 3000, Enum.KeyCode.Space, Enum.KeyCode.Return, Enum.KeyCode.ButtonA)
	-- a new character, a death or (the omen) damage ends it at once
	local characterId = State.Get({ "character", "id" })
	scope:Observer(State.Value({ "character", "id" })):onChange(function()
		if State.Get({ "character", "id" }) ~= characterId then
			moment.finish("interrupted")
		end
	end)
	scope:Observer(State.Value({ "death" })):onChange(function()
		if State.Get({ "death" }) ~= nil then
			moment.finish("interrupted")
		end
	end)
	return moment
end

local function tweenValue(moment: Moment, value: any, from: number, to: number, seconds: number)
	local start = os.clock()
	while not moment.finished do
		local k = math.clamp((os.clock() - start) / math.max(seconds, 0.01), 0, 1)
		value:set(from + (to - from) * k)
		if k >= 1 then
			return
		end
		RunService.RenderStepped:Wait()
	end
end

-- Streams the area round a far point in (at most Config.Cutscene.streamWait s).
local function streamAround(point: Vector3)
	local r = root()
	if r and (r.Position - point).Magnitude < 400 then
		return
	end
	local done = false
	task.spawn(function()
		pcall(function()
			Players.LocalPlayer:RequestStreamAroundAsync(point)
		end)
		done = true
	end)
	local untilTime = os.clock() + Config.Cutscene.streamWait
	while not done and os.clock() < untilTime do
		task.wait(0.1)
	end
end

-- The arrival flight -------------------------------------------------------------------------------------------------

type Path = { eyes: { Vec }, looks: { Vec }, times: { number } }

-- The keys of a leg in the world (terrain heights after streaming); nil when none of its ground came in.
local function resolveLeg(leg: FlightLeg, ownMap: boolean): Path?
	local offset = offsetOf(leg.map)
	local path: Path = { eyes = {}, looks = {}, times = {} }
	local hits = 0
	for _, k in leg.keys do
		local eyeAt = offset + Vector3.new(k.x, 0, k.z)
		local lookAt = offset + Vector3.new(k.lx, 0, k.lz)
		local eyeGround, lookGround = terrainY(eyeAt), terrainY(lookAt)
		hits += (if eyeGround then 1 else 0) + (if lookGround then 1 else 0)
		table.insert(path.eyes, { x = eyeAt.X, y = (eyeGround or offset.Y) + k.h, z = eyeAt.Z })
		table.insert(path.looks, { x = lookAt.X, y = (lookGround or offset.Y) + k.lh, z = lookAt.Z })
		table.insert(path.times, k.t)
	end
	if hits == 0 and not ownMap then
		return nil
	end
	return path
end

-- The eye and the point behind the player's back where the flight lands.
local function behindPlayer(): (Vector3?, Vector3?)
	local r = root()
	if not r then
		return nil, nil
	end
	local look = Vector3.new(r.CFrame.LookVector.X, 0, r.CFrame.LookVector.Z)
	look = if look.Magnitude > 0.01 then look.Unit else Vector3.zAxis
	return r.Position - look * 13 + Vector3.new(0, 7, 0), r.Position + look * 6 + Vector3.new(0, 1.5, 0)
end

local function playArrival()
	local flight: Flight = INTRO.arrival
	local total = Cutscenes.flightSeconds(flight)
	running = true
	local moment = open("arrival", flight.music, total + 10, true, function()
		report("arrival")
	end)
	local camera = Workspace.CurrentCamera
	local ownMap = State.Get({ "character", "location", "map" })
	local stream: IntroFx.Stream? = nil
	local writer: RBXScriptConnection? = nil
	table.insert(moment.cleanups, function()
		if writer then
			writer:Disconnect()
		end
		if stream then
			stream.stop()
		end
	end)
	local group = SettingsController.SfxGroup()
	local params = solidParams(moment.folder)
	-- what the frame writer draws
	local current: { path: Path, started: number, seconds: number, toPlayer: boolean }? = nil
	local lift = 0
	local shakeAt, shakeAmp = -math.huge, 0
	local lastFrame = os.clock()
	local lastLook = Vector3.zero

	local function run()
		tweenValue(moment, moment.black, 0, 1, 0.5)
		if moment.finished or not camera then
			return
		end
		UIController.SetHudHidden(true)
		CameraController.Claim(LEASE, {
			lockMovement = true,
			ttl = total + SAFETY,
			onLost = function()
				moment.finish("lost")
			end,
		})
		writer = RunService.RenderStepped:Connect(function()
			local now = os.clock()
			local dt = math.min(now - lastFrame, 0.1)
			lastFrame = now
			local cur = current
			local cam = Workspace.CurrentCamera
			if moment.finished or not cur or not cam or CameraController.Holder() ~= LEASE then
				return
			end
			local u = math.clamp((now - cur.started) / cur.seconds, 0, 1)
			local k = Cutscenes.ease(u)
			local eye = v3(Cutscenes.path(cur.path.eyes, cur.path.times, k))
			local look = v3(Cutscenes.path(cur.path.looks, cur.path.times, k))
			-- over roofs, towers and rocks (not on the landing behind the player)
			local fade = if cur.toPlayer then math.clamp((1 - u) / 0.2, 0, 1) else 1
			local hit = Workspace:Raycast(eye + Vector3.new(0, 60, 0), Vector3.new(0, -60 - INTRO.clearance, 0), params)
			local need = if hit then hit.Position.Y + INTRO.clearance - eye.Y else 0
			lift = math.max(need, lift - dt * 6, 0)
			eye += Vector3.new(0, lift * fade, 0)
			local frame = CFrame.lookAt(eye, look)
			local since = now - shakeAt
			if since < 1.4 then
				local a = shakeAmp * (1 - since / 1.4)
				frame *= CFrame.new(math.noise(now * 9, 1) * a, math.noise(now * 9, 2) * a, 0)
			end
			lastLook = look
			cam.CFrame = frame
		end)

		local shown = false
		for i, leg in flight.legs do
			if moment.finished then
				return
			end
			local sameMap = leg.map == ownMap
			-- the leg's light and its ground (behind the black or white screen)
			if leg.clock or not sameMap then
				WorldController.PreviewEnvironment(leg.map, leg.clock)
			else
				WorldController.PreviewEnvironment(nil)
			end
			local centre = offsetOf(leg.map) + Vector3.new(leg.keys[1].x, 0, leg.keys[1].z)
			streamAround(centre)
			if moment.finished then
				return
			end
			local path = resolveLeg(leg, sameMap)
			if path then
				local toPlayer = false
				if leg.toPlayer and sameMap then
					local eye, look = behindPlayer()
					if eye and look then
						table.insert(path.eyes, vec(eye))
						table.insert(path.looks, vec(look))
						table.insert(path.times, 1)
						-- the last authored key moves to 0.85 of the leg when it was the end
						local n = #path.times
						if n >= 2 and path.times[n - 1] >= 1 then
							path.times[n - 1] = 0.85
						end
						toPlayer = true
					end
				end
				lift = 0
				current = { path = path, started = os.clock(), seconds = leg.seconds, toPlayer = toPlayer }
				-- the events of the leg
				local legStart = os.clock()
				for _, event in (leg.events or {}) :: { FlightEvent } do
					task.delay(event.at, function()
						if moment.finished or os.clock() - legStart > leg.seconds + 0.5 then
							return
						end
						if event.kind == "snow" or (event.kind == "gust" and not stream) then
							if not stream then
								stream = IntroFx.snowStream(moment.folder, low())
							end
						end
						if event.kind == "title" then
							Cinematic.title({
								name = Text.now(flight.title),
								epithet = Text.now(flight.epithet),
								color = FROST_BLUE,
								seconds = 4.4,
								y = 0.42,
								big = true,
							})
						elseif event.kind == "gust" then
							local s = stream
							if s then
								s.gust(1.4)
							end
							shakeAt, shakeAmp = os.clock(), 0.5
							task.spawn(function()
								tweenValue(moment, moment.frost, 0, 0.45, 0.35)
								tweenValue(moment, moment.frost, 0.45, 0, 0.9)
							end)
						elseif event.kind == "dragon" then
							local cam = Workspace.CurrentCamera
							local right = if cam then cam.CFrame.RightVector else Vector3.xAxis
							table.insert(moment.cleanups, IntroFx.dragon(moment.folder, lastLook, right, 2.2))
							IntroFx.sound(INTRO.sounds.roar, 0.9, group)
							shakeAt, shakeAmp = os.clock(), 0.8
							task.spawn(function()
								tweenValue(moment, moment.shadow, -0.7, 1.7, 1.7)
								moment.shadow:set(nil)
							end)
						elseif event.kind == "bell" then
							for toll = 0, 1 do
								task.delay(toll * 1.6, function()
									if not moment.finished then
										IntroFx.sound(INTRO.sounds.bell, 0.8, group)
										IntroFx.bell(lastLook + Vector3.new(0, 4, 0))
									end
								end)
							end
						end
					end)
				end
				-- out of the black (the first leg) or the white cut
				if not shown then
					shown = true
					moment.frost:set(0)
					task.spawn(tweenValue, moment, moment.black, 1, 0, 0.8)
				else
					moment.black:set(0)
					task.spawn(tweenValue, moment, moment.frost, 1, 0, INTRO.cut)
				end
				-- the leg, then into the white cut (not after the last)
				local last = i == #flight.legs
				local hold = leg.seconds - (if last then 0 else INTRO.cut)
				local untilTime = os.clock() + hold
				while not moment.finished and os.clock() < untilTime do
					task.wait(0.05)
				end
				if moment.finished then
					return
				end
				if not last then
					tweenValue(moment, moment.frost, 0, 1, INTRO.cut)
				elseif not toPlayer then
					-- far from the player's map: a black cut back to the player
					tweenValue(moment, moment.black, 0, 1, 0.4)
				end
			end
		end
		moment.finish("done")
	end
	local ok: boolean, err: any = pcall(run)
	if not ok then
		log:warn("arrival failed: %s", tostring(err))
		moment.finish("error")
	end
end

-- The omen on the road ----------------------------------------------------------------------------------------------

-- The omen's spot ahead of the player: the highest visible ground within the arc (nil: none, try again later).
local function omenSpot(folder: Instance): Vector3?
	local r = root()
	local cam = Workspace.CurrentCamera
	if not r or not cam then
		return nil
	end
	local O = INTRO.omen
	local ahead = Vector3.new(cam.CFrame.LookVector.X, 0, cam.CFrame.LookVector.Z)
	ahead = if ahead.Magnitude > 0.01 then ahead.Unit else Vector3.zAxis
	local params = solidParams(folder)
	local eye = r.Position + Vector3.new(0, 4, 0)
	local spots: { Cutscenes.OmenSpot } = {}
	local points: { Vector3 } = {}
	for _, angle in { -O.arc, -O.arc / 2, 0, O.arc / 2, O.arc } do
		local dir = CFrame.Angles(0, math.rad(angle), 0):VectorToWorldSpace(ahead)
		for _, distance in { O.near, (O.near + O.far) / 2, O.far } do
			local at = r.Position + dir * distance
			local y = terrainY(at)
			if y then
				local top = Vector3.new(at.X, y + 4, at.Z)
				local hit = Workspace:Raycast(eye, top - eye, params)
				local visible = hit == nil or (hit.Position - top).Magnitude < 4
				table.insert(
					spots,
					{ height = y - r.Position.Y, distance = distance, angle = angle, visible = visible }
				)
				table.insert(points, Vector3.new(at.X, y, at.Z))
			end
		end
	end
	local best = Cutscenes.omenPick(spots)
	return if best then points[best] else nil
end

local function playOmen(): boolean
	local O = INTRO.omen
	local probe = IntroFx.folder("VaelthornOmenProbe")
	local spot = omenSpot(probe)
	probe:Destroy()
	local r = root()
	local camera = Workspace.CurrentCamera
	if not spot or not r or not camera then
		return false
	end
	running = true
	local moment = open("omen", O.music, O.seconds + 4, false, function()
		omenDue = false
		report("frostOmen")
	end)
	local start = r.Position
	local function run()
		tweenValue(moment, moment.black, 0, 1, 0.35)
		if moment.finished then
			return
		end
		UIController.SetHudHidden(true)
		local toward = Vector3.new(spot.X - start.X, 0, spot.Z - start.Z)
		local ahead = if toward.Magnitude > 0.01 then toward.Unit else Vector3.zAxis
		local side = Vector3.new(-ahead.Z, 0, ahead.X)
		-- the figure faces the player (the front of a yaw is (-sin, -cos))
		local back = -ahead
		local facing = math.deg(math.atan2(-back.X, -back.Z))
		local figure =
			CutsceneFigure.build(O.look, CFrame.new(spot) * CFrame.Angles(0, math.rad(facing), 0), false, false)
		figure.Parent = moment.folder
		table.insert(moment.cleanups, CutsceneFigure.fade(figure, "frost", O.seconds - 3.2, 2))
		IntroFx.frostTrail(moment.folder, start + ahead * 5, spot, terrainY, 1.6)
		local eye0 = start - ahead * 7 + side * 2.5 + Vector3.new(0, 4.5, 0)
		local look0 = start + ahead * 12
		local eye1 = start - ahead * 5 + side * 1.5 + Vector3.new(0, 6, 0)
		local look1 = spot + Vector3.new(0, 3.5, 0)
		CameraController.Claim(LEASE, {
			lockMovement = true,
			ttl = O.seconds + SAFETY,
			onLost = function()
				moment.finish("lost")
			end,
		})
		local began = os.clock()
		local writer = RunService.RenderStepped:Connect(function()
			local cam = Workspace.CurrentCamera
			if moment.finished or not cam or CameraController.Holder() ~= LEASE then
				return
			end
			local t = os.clock() - began
			local k = Cutscenes.ease(t / 2.4)
			local push = Cutscenes.ease((t - 2.4) / (O.seconds - 2.4)) * 2
			local eye = eye0:Lerp(eye1, k) + ahead * push
			cam.CFrame = CFrame.lookAt(eye, look0:Lerp(look1, k))
		end)
		table.insert(moment.cleanups, function()
			writer:Disconnect()
		end)
		task.spawn(tweenValue, moment, moment.black, 1, 0, 0.5)
		-- Mira's line once the camera has found the figure, the frost puff as it vanishes
		task.delay(2.4, function()
			if not moment.finished then
				local npc = Npcs.get(O.speaker)
				moment.speaker:set(if npc then Text.now(npc.nameKey) else nil)
				moment.line:set(Text.now(O.line))
			end
		end)
		task.delay(O.seconds - 2.6, function()
			if not moment.finished then
				IntroFx.frostPuff(spot + Vector3.new(0, 3, 0))
			end
		end)
		local untilTime = os.clock() + O.seconds
		while not moment.finished and os.clock() < untilTime do
			task.wait(0.05)
		end
		moment.finish("done")
	end
	local ok: boolean, err: any = pcall(run)
	if not ok then
		log:warn("omen failed: %s", tostring(err))
		moment.finish("error")
	end
	return true
end

-- The first kill and the first skill ----------------------------------------------------------------------------------

local function firstKill(at: Vector3)
	local K = INTRO.firstKill
	local folder = IntroFx.folder("VaelthornFirstKill")
	IntroFx.firstKill(folder, at, Color3.fromHex(K.color), Color3.fromHex(K.coin))
	SfxController.Ui("ui.loot.rare", 0.9)
	task.delay(1.2, function()
		SfxController.Ui("ui.coin", 1)
	end)
	task.delay(4, function()
		folder:Destroy()
	end)
end

local function firstSkill(skillId: string)
	local def = Skills.get(skillId)
	local r = root()
	if not def or not r then
		return
	end
	local class = Classes.get(State.Get({ "character", "class" }) or "")
	local color = if class then Color3.fromHex(class.color) else FROST_BLUE
	Cinematic.title({
		name = Text.now(def.nameKey),
		epithet = Text.now(INTRO.firstSkill.epithet),
		color = color,
		seconds = INTRO.firstSkill.seconds,
		y = 0.24,
	})
	IntroFx.skillShow(r, color)
	SfxController.Ui("ui.success", 0.8)
end

-- Polling ------------------------------------------------------------------------------------------------------------

local function poll()
	if not idle() then
		return
	end
	local id = State.Get({ "character", "id" })
	if
		Players.LocalPlayer:GetAttribute(INTRO.attribute) == false
		and flag(INTRO.flags.arrival) == false
		and triedArrival ~= id
	then
		triedArrival = id
		task.spawn(playArrival)
		return
	end
	local skill = pendingSkill
	if skill then
		pendingSkill = nil
		firstSkill(skill)
	end
	if
		omenDue
		and flag(INTRO.flags.omen) == false
		and State.Get({ "character", "location", "map" }) == INTRO.omen.map
		and os.clock() - lastHurt >= INTRO.omen.calm
		and CutsceneController.IsCalm() -- owner 2026-12-29: it started in the middle of a hunt (a rabbit rarely hits)
	then
		playOmen()
	end
end

function IntroController.Init(registry)
	Registry = registry
	CutsceneController = registry.Get("CutsceneController")
	CameraController = registry.Get("CameraController")
	UIController = registry.Get("UIController")
	WindowManager = registry.Get("WindowManager")
	WorldController = registry.Get("WorldController")
	SfxController = registry.Get("SfxController")
	SettingsController = registry.Get("SettingsController")
end

function IntroController.Start()
	local scope = Fusion.scoped(Fusion)
	Net.On("IntroMoment", function(kind: any, arg: any)
		if kind == "firstKill" and typeof(arg) == "Vector3" then
			firstKill(arg)
		elseif kind == "firstSkill" and type(arg) == "string" then
			-- shown at once, or after a scene that is on screen
			if CutsceneController.IsPlaying() then
				pendingSkill = arg
			else
				firstSkill(arg)
			end
		elseif kind == "frostOmen" then
			omenDue = true
		end
	end)
	-- the omen waits for a quiet moment (no damage taken for INTRO.omen.calm s)
	local hp = State.Value({ "character", "hp" })
	local lastHp = Fusion.peek(hp)
	scope:Observer(hp):onChange(function()
		local now = Fusion.peek(hp)
		if type(now) == "number" and type(lastHp) == "number" and now < lastHp then
			lastHurt = os.clock()
		end
		lastHp = now
	end)
	scope:Observer(State.Value({ "character", "id" })):onChange(function()
		omenDue = false
		pendingSkill = nil
	end)
	task.spawn(function()
		while true do
			task.wait(POLL)
			local ok: boolean, err: any = pcall(poll)
			if not ok then
				log:warn("poll failed: %s", tostring(err))
			end
		end
	end)
end

return IntroController
