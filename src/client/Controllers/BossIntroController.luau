--!strict
-- The boss's arrival in its chamber (owner 2026-12-13, "bardziej wow"; Data/BossGates.INTRO). DungeonService sends
-- BossIntro(region, centre, spawnAt) once the party is teleported in. Through the countdown the summoning grows at the
-- arena's centre (a rune circle widening, a ring turning the other way, motes gathering, a pillar of light, a rumble
-- that swells). Lochy R01 (audit "bramy" P2/P3/P9): only at the character's first fight with the boss (the server's
-- `first`, character.bossSeen) the camera flies from the player over the arena to the centre under the letterbox bars
-- (CameraController lease "bossIntro", movement locked, HUD hidden; Space, Esc, a gamepad's B or the "Skip" button on
-- a phone skip it, walking does not). When the boss rises (its phase 1 message, BossAnnounce "boss.<id>.phase1"; a
-- fallback a moment after spawnAt) it bursts out: shockwave, rock and theme burst, flash, roar, a big shake and its
-- title card (Vfx/Cinematic through BossGateController.Title): big with the flight, else a small card at the top under
-- the boss's bar for 2.5 s, nothing over the fight. The camera holds on the boss, then glides back and lets go.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local BossGates = require(Shared.Data.BossGates)
local Bosses = require(Shared.Data.Bosses)
local GateDread = require(Shared.Logic.GateDread)
local Net = require(Shared.Net)

local CameraShake = require(script.Parent.Parent.Vfx.CameraShake)
local Cinematic = require(script.Parent.Parent.Vfx.Cinematic)
local Library = require(script.Parent.Parent.Vfx.Library)
local SgKit = require(script.Parent.Parent.Vfx.SgKit)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)

local BossIntroController = {
	Name = "BossIntroController",
	Deps = { "CameraController", "UIController", "WorldController", "SfxController", "BossGateController" },
}

local CameraController: any
local UIController: any
local WorldController: any
local SfxController: any
local BossGateController: any

local LEASE = "bossIntro"
local I = BossGates.INTRO
local WAIT_ARRIVAL = 6 -- seconds to wait for the character on the chamber's map

local token = 0

type Run = {
	token: number,
	boss: Bosses.BossDef,
	gate: BossGates.Gate,
	centre: Vector3,
	first: boolean, -- the character's first fight with this boss (the flight, the bars, the big card)
	burst: boolean,
	camera: boolean,
	stopCamera: (() -> ())?,
	releaseBars: (() -> ())?,
	stops: { () -> () },
}
local current: Run? = nil

local function low(): boolean
	return State.Get({ "account", "settings", "quality" }) == "low"
end

local function rootPart(): BasePart?
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function color(hexValue: string): Color3
	return Color3.fromHex(hexValue)
end

-- The summoning at the centre until the boss rises (`left` seconds).
local function summon(run: Run, left: number)
	local S = I.summon
	local rune, light = color(run.gate.rune), color(run.gate.light)
	local life = left + 1.2
	local simple = low()
	table.insert(
		run.stops,
		SgKit.disc(run.centre, "magicCircle", S.to, rune, {
			seconds = life,
			from = S.from / S.to,
			grow = math.clamp(left / life, 0.2, 0.95),
			fadeIn = 0.5,
			alpha = 0.08,
			spin = 0.7,
		})
	)
	table.insert(
		run.stops,
		SgKit.disc(run.centre, "ring", S.to * 0.68, light, {
			seconds = life,
			from = 0.3,
			grow = math.clamp(left / life, 0.2, 0.95),
			fadeIn = 0.6,
			alpha = 0.2,
			spin = -1.3,
			lift = 0.12,
		})
	)
	if not simple then
		table.insert(
			run.stops,
			SgKit.gather(SgKit.fixedFrame(run.centre + Vector3.new(0, 4, 0)), "glow", light, S.gather, 36, left, {
				size = { 0.6, 1.1 },
				life = { 0.9, 1.3 },
			})
		)
	end
	Library.pillar(run.centre, 2.6, S.pillar, light, left + 0.4)
	-- the rumble that swells to the rise
	local nextKick = 0
	SgKit.over(left, function(u: number, t: number)
		if run.token ~= token or run.burst then
			return false
		end
		if t >= nextKick then
			nextKick = t + 0.4
			CameraShake.Kick(I.shake.rumble * (0.25 + 0.75 * u))
		end
		return true
	end)
	if SfxController then
		SfxController.Play(`boss.{run.boss.id}.phase`, run.centre, nil, "bossIntro", 1)
		SfxController.Ui("ui.worldboss.spawn", 0.8)
	end
end

local function finishCamera(run: Run)
	local stop = run.stopCamera
	run.stopCamera = nil
	if stop then
		stop()
	end
end

-- The camera's flight over the arena to the centre (the first intro of this boss in the session).
local function fly(run: Run, left: number)
	local camera = Workspace.CurrentCamera
	local root = rootPart()
	if not camera or not root then
		return
	end
	local C = I.camera
	local side = Vector3.new(root.Position.X - run.centre.X, 0, root.Position.Z - run.centre.Z)
	side = if side.Magnitude > 1 then side.Unit else Vector3.zAxis
	local start = camera.CFrame
	local began = os.clock()
	local riseAt: number? = nil -- os.clock() of the burst
	local finished = false
	local connections: { RBXScriptConnection } = {}
	local lookUp = 2
	local function shotAt(u: number, push: number): CFrame
		local shot = GateDread.shot(u, C.from, C.to, C.turn)
		local turned = CFrame.Angles(0, math.rad(shot.turn), 0):VectorToWorldSpace(side)
		local pos = run.centre + turned * (shot.distance - push) + Vector3.new(0, shot.height, 0)
		return CFrame.lookAt(pos, run.centre + Vector3.new(0, lookUp, 0))
	end
	local function done()
		if finished then
			return
		end
		finished = true
		for _, c in connections do
			c:Disconnect()
		end
		Cinematic.hint(nil)
		Cinematic.skipButton(nil)
		UIController.SetHudHidden(false)
		-- the bars go with the camera (the fight starts with the HUD clear)
		local release = run.releaseBars
		run.releaseBars = nil
		if release then
			release()
		end
		CameraController.Release(LEASE)
	end
	run.stopCamera = done
	CameraController.Claim(LEASE, {
		camera = true,
		lockMovement = true,
		ttl = I.ttl,
		travel = false,
		onLost = done,
	})
	UIController.SetHudHidden(true)
	run.releaseBars = Cinematic.bars(I.bars)
	if UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled then
		Cinematic.skipButton(Text.now("bossIntro.skipButton"), done)
	else
		Cinematic.hint(Text.now("bossIntro.skip"))
	end
	local back: { from: CFrame, at: number }? = nil
	table.insert(
		connections,
		RunService.RenderStepped:Connect(function()
			if finished then
				return
			end
			if run.token ~= token then
				done()
				return
			end
			local now = os.clock()
			local cam = Workspace.CurrentCamera
			if not cam then
				return
			end
			if back then
				-- the glide back behind the player, then the player's camera again
				local r = rootPart()
				local k = GateDread.ease((now - back.at) / C.back)
				if not r or k >= 1 then
					done()
					return
				end
				local look = Vector3.new(r.Position.X - run.centre.X, 0, r.Position.Z - run.centre.Z)
				look = if look.Magnitude > 1 then -look.Unit else Vector3.zAxis
				local target = CFrame.lookAt(r.Position - look * 14 + Vector3.new(0, 9, 0), r.Position + look * 6)
				cam.CFrame = back.from:Lerp(target, k)
				return
			end
			local u = math.clamp((now - began) / math.max(0.1, left), 0, 1)
			local push = 0
			if riseAt then
				-- after the rise: look up at the boss, push in a little, then go back
				local h = (now - riseAt) / C.hold
				lookUp = 2 + (C.lookUp - 2) * GateDread.ease(h * 2)
				push = 3 * GateDread.ease(h)
				if h >= 1 then
					back = { from = cam.CFrame, at = now }
					return
				end
			end
			local target = shotAt(u, push)
			local blend = GateDread.ease((now - began) / 0.7) -- out of the player's view softly
			cam.CFrame = start:Lerp(target, blend)
		end)
	)
	table.insert(
		connections,
		UserInputService.InputBegan:Connect(function(input: InputObject)
			-- lochy R01 (P9): only Space, Esc or a gamepad's B skip (moving the character out of habit does not)
			local k = input.KeyCode
			if k == Enum.KeyCode.Space or k == Enum.KeyCode.Escape or k == Enum.KeyCode.ButtonB then
				done()
			end
		end)
	)
	run.camera = true
	-- the burst tells the flight to hold on the boss
	table.insert(run.stops, function()
		if not riseAt then
			riseAt = os.clock()
		end
	end)
end

-- The boss rises: shockwave, rocks, the theme's burst, a flash, the roar, a big shake and the title card.
local function burst(run: Run)
	if run.burst or run.token ~= token then
		return
	end
	run.burst = true
	-- (the last stop of a flying camera marks the rise; the summoning pieces end on their own)
	for _, stop in run.stops do
		stop()
	end
	local rune, light = color(run.gate.rune), color(run.gate.light)
	local simple = low()
	local c = run.centre
	Library.shockwave(c + Vector3.new(0, 0.3, 0), 26, rune, 0.9, simple)
	Library.shockwave(c + Vector3.new(0, 0.3, 0), 16, light, 0.6, simple)
	Library.rockBurst(c, 10, 1.4, color(run.gate.stone.color), { simple = simple })
	local theme = run.gate.theme
	if theme == "inferno" then
		Library.fireBlast(c + Vector3.new(0, 2, 0), 12, light, { simple = simple })
	elseif theme == "frost" then
		Library.frostBlast(c + Vector3.new(0, 2, 0), 12, light, { simple = simple })
	elseif theme == "crypt" then
		Library.arcBurst(c + Vector3.new(0, 3, 0), 10, rune, { simple = simple })
		Library.smokePuff(c + Vector3.new(0, 1, 0), 10, color("#3A2456"), { simple = simple })
	else
		Library.warCry(c, 16, rune, { simple = simple })
		Library.burst(c + Vector3.new(0, 3, 0), 9, light, 0.7, simple)
	end
	SgKit.flash(c + Vector3.new(0, 8, 0), light, 70, 6, 1.2)
	CameraShake.Kick(I.shake.burst)
	if SfxController then
		SfxController.Play(`boss.{run.boss.id}.roar`, c, nil, "bossIntroRise", 1)
	end
	if BossGateController then
		-- lochy R01 (P2): the big card in the middle only with the flight; else a small one at the top, 2.5 s
		if run.camera then
			BossGateController.Title(run.boss.id, "big", I.title)
		else
			BossGateController.Title(run.boss.id, "small", I.small.seconds)
		end
	end
	-- the bars (only with the flight) go the moment the boss rises (P2)
	local release = run.releaseBars
	run.releaseBars = nil
	if release then
		release()
	end
end

local function play(region: string, centre: Vector3, spawnAt: number, first: boolean)
	local gate = BossGates.get(region)
	local boss = Bosses.forRegion(region)
	if not gate or not boss or State.Get({ "death" }) ~= nil then
		return
	end
	token += 1
	local myToken = token
	local old = current
	if old then
		finishCamera(old)
		if old.releaseBars then
			old.releaseBars()
		end
	end
	local run: Run = {
		token = myToken,
		boss = boss,
		gate = gate,
		centre = centre,
		first = first,
		burst = false,
		camera = false,
		stopCamera = nil,
		releaseBars = nil,
		stops = {},
	}
	current = run
	-- wait for the character in the chamber and the loading screen gone
	local deadline = os.clock() + WAIT_ARRIVAL
	while os.clock() < deadline do
		if token ~= myToken then
			return
		end
		local root = rootPart()
		if root and not WorldController.IsLoading() and (root.Position - centre).Magnitude < 200 then
			break
		end
		task.wait(0.1)
	end
	if token ~= myToken then
		return
	end
	local left = spawnAt - Workspace:GetServerTimeNow()
	local mode = GateDread.plan(left, I.minFlight, GateDread.arrival(first).flight)
	if mode == "late" then
		burst(run)
		return
	end
	summon(run, left)
	if mode == "full" then
		fly(run, left)
	end
	-- a fallback when the rise's message never comes (lost, or the run ended)
	task.delay(left + 1.5, function()
		if token == myToken and not run.burst then
			burst(run)
		end
	end)
	task.delay(left + I.ttl, function()
		if current == run then
			finishCamera(run)
		end
	end)
end

function BossIntroController.Init(registry)
	CameraController = registry.Get("CameraController")
	UIController = registry.Get("UIController")
	WorldController = registry.Get("WorldController")
	SfxController = registry.Get("SfxController")
	BossGateController = registry.Get("BossGateController")
end

function BossIntroController.Start()
	Net.On("BossIntro", function(region: any, centre: any, spawnAt: any, first: any)
		if type(region) ~= "string" or typeof(centre) ~= "Vector3" or type(spawnAt) ~= "number" then
			return
		end
		task.spawn(play, region, centre, spawnAt, first == true)
	end)
	Net.On("BossAnnounce", function(key: any)
		local run = current
		if run and not run.burst and type(key) == "string" and key == `boss.{run.boss.id}.phase1` then
			burst(run)
		end
	end)
	-- Studio check 2026-12-27 (killed in the first moments: the scene played on over the death screen): a death ends the
	-- whole scene, its card included; the body stays, so CharacterRemoving below comes only with the respawn
	local scope = Fusion.scoped(Fusion)
	scope:Observer(State.Value({ "death" })):onChange(function()
		local run = current
		if not run or State.Get({ "death" }) == nil then
			return
		end
		current = nil
		token += 1 -- the rise, the rumble and the fallback of this scene are off
		finishCamera(run)
		local release = run.releaseBars
		run.releaseBars = nil
		if release then
			release()
		end
		Cinematic.clearTitle()
	end)
	-- a teleport out mid-scene gives the camera back at once
	Players.LocalPlayer.CharacterRemoving:Connect(function()
		local run = current
		if run then
			finishCamera(run)
		end
	end)
end

return BossIntroController
