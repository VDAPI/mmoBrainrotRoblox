--!strict
-- Owner 2026-12-09 ("Loading screen zmień ... gdy wczytuje postacie itp"): the game's own loading screen in place of
-- Roblox's default one. It runs from ReplicatedFirst, so it is the first thing a player sees, and stays up through
-- joining, the world's first assets and the character list, then fades out over the character select.
-- Three stages fill one bar: connecting (game.Loaded), the world (ContentProvider's queue drains), the characters
-- (ScreenController sets the player's "VaelUiReady" attribute once the session phase is "select" or "playing").
-- Nothing from ReplicatedStorage exists yet when it starts: the look is ReplicatedFirst/Gate (start-R02 wczytywanie:
-- the same "Gate" as the travel screen, a cool-dusk backdrop, a navy shade, fixed text sizes), the stage texts are its
-- own; the tips come from Util/Locale once Shared has replicated.
-- After TIMEOUT seconds it says the server is slow but stays up; it comes back whenever characters load again.
-- 2026-12-25: when the game's client dies on the way (Gate/Stall) it says so and offers to join again.
-- start-R02 wczytywanie (audit P3, P4, P7): after "Play" it says "Entering the world" and, once the server sends the
-- map (WorldController), shows its name; it fades only when the character stands on streamed ground (ScreenController
-- waits for the map transition to end), so no travel screen flashes after it. A new player reads "Welcome", a returning
-- one "The realm awaits your return" (WorldController's VaelGateReturning); tips come from the beginner pool up to
-- level 15 (VaelGateLevel), touch screens get tips without PC keys. The menu theme plays quietly from the first
-- second and hands its time position to MusicController's menu track.

local ContentProvider = game:GetService("ContentProvider")
local LocalizationService = game:GetService("LocalizationService")
local Players = game:GetService("Players")
local ReplicatedFirst = game:GetService("ReplicatedFirst")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local TeleportService = game:GetService("TeleportService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

ReplicatedFirst:RemoveDefaultLoadingScreen()

script.Parent:WaitForChild("Gate")
local Gate = require(script.Parent.Gate)
local GateData = Gate.Data

local READY_ATTRIBUTE = "VaelUiReady"
local RETURNING_ATTRIBUTE = "VaelGateReturning" -- WorldController: the account has a character
local LEVEL_ATTRIBUTE = "VaelGateLevel" -- WorldController: the highest / the playing character's level
local PHASE_ATTRIBUTE = "VaelGatePhase" -- WorldController: the session phase
local TIMEOUT = 45
local MIN_SHOWN = 1.5 -- never a flash
local REJOIN_WAIT = 30 -- seconds without the teleport: leave by hand
local TAGLINE_FALLBACK = 8 -- no word on the account by then: greet as a new player

-- Owner 2026-12-10: the language saved on the account wins over the Roblox locale. The server puts it on the player
-- as "VaelLang" once the profile loads (SettingsService); until then the Roblox locale.
local LANG_ATTRIBUTE = "VaelLang"
local lang = if string.lower(string.sub(LocalizationService.RobloxLocaleId, 1, 2)) == "pl" then "pl" else "en"
local STAGES = {
	pl = { "Łączenie ze światem…", "Wczytywanie świata…", "Wczytywanie postaci…", "Gotowe" },
	en = { "Connecting…", "Loading the world…", "Loading characters…", "Ready" },
}
local ENTERING = { pl = "Wkraczasz do świata…", en = "Entering the world…" }
local STALLED = {
	pl = "Serwer wczytuje się dłużej…",
	en = "The server is taking longer…",
}
local FAILED = {
	pl = "Nie udało się wczytać gry",
	en = "The game failed to load",
}
local REJOIN = { pl = "Wejdź ponownie", en = "Join again" }
local REJOINING = { pl = "Wchodzisz ponownie…", en = "Joining again…" }
local LEAVE = {
	pl = "Wyjdź z gry i wejdź jeszcze raz",
	en = "Leave the game and join again",
}
local TAGLINE_NEW = { pl = "Witaj w Vaelthorn", en = "Welcome to Vaelthorn" }
local TAGLINE_BACK = { pl = "Kraina czeka na Twój powrót", en = "The realm awaits your return" }
local TIP_LABEL = { pl = "Porada", en = "Tip" }
-- the bar's share reached when a stage ends (stage 1, 2, 3)
local STAGE_END = { 0.3, 0.7, 1 }
local BACKDROP = if GateData.BACKDROP > 0 then GateData.BACKDROP else GateData.FALLBACK_BACKDROP

local player = Players.LocalPlayer
local started = os.clock()

local gate = Gate.new("Vaelthorn_Join", 1000) -- over the character select and the travel screen (100)
Gate.join = gate
gate.setBackdrop(BACKDROP)
gate.setPanel(true, true)
gate.show(0)

-- Texts ----------------------------------------------------------------------------------------------------------

local stage = 1
local stalled = false
local failed: { pl: string, en: string }? = nil -- what stands in the status once the start has failed
local entering = false -- after "Play": the character goes into the world

local function statusText(): string
	if failed then
		return (failed :: any)[lang]
	end
	if stalled then
		return STALLED[lang]
	end
	if entering and stage == 3 then
		return ENTERING[lang]
	end
	return STAGES[lang][math.min(stage, 4)]
end

local function setStage(n: number)
	if n > stage then
		stage = n
		gate.setStatus(statusText())
	end
end
gate.setStatus(statusText())

-- P4: a new player is welcomed, a returning one called back; nothing until the account is known (or 8 s)
local function taglineText(): string?
	local back = player:GetAttribute(RETURNING_ATTRIBUTE)
	if back == nil then
		return if os.clock() - started >= TAGLINE_FALLBACK then TAGLINE_NEW[lang] else nil
	end
	return if back == true then TAGLINE_BACK[lang] else TAGLINE_NEW[lang]
end

local function refreshTagline()
	if gate.mode() == "game" then
		gate.setTagline(taglineText())
	end
end
refreshTagline()
player:GetAttributeChangedSignal(RETURNING_ATTRIBUTE):Connect(refreshTagline)
task.delay(TAGLINE_FALLBACK, refreshTagline)

-- The way out of a failed start: into the game again (another server or this one); by hand when Roblox refuses.
local function rejoin()
	failed = REJOINING
	gate.setStatus(statusText())
	gate.setAction(nil)
	local function refused()
		if failed == REJOINING then
			failed = LEAVE
			gate.setStatus(statusText())
		end
	end
	TeleportService.TeleportInitFailed:Connect(refused)
	if not pcall(TeleportService.Teleport, TeleportService, game.PlaceId, player) then
		refused()
	end
	task.delay(REJOIN_WAIT, refused)
end

-- the saved language arrives (or changes): every text of the screen switches; the next tip comes in it
local function applyLang()
	local saved = player:GetAttribute(LANG_ATTRIBUTE)
	if (saved ~= "pl" and saved ~= "en") or saved == lang then
		return
	end
	lang = saved :: string
	refreshTagline()
	gate.setStatus(statusText())
	if failed == FAILED then
		gate.setAction(REJOIN[lang], rejoin)
	end
	gate.setTip(nil)
end
applyLang()
player:GetAttributeChangedSignal(LANG_ATTRIBUTE):Connect(applyLang)

-- Progress -------------------------------------------------------------------------------------------------------

-- The goal inside the current stage: its start plus a share that creeps up with time (never stands still), plus the
-- asset queue's progress during stage 2.
local stageStart = os.clock()
local queuePeak = 1
local function goal(): number
	if stage > 3 then
		return 1
	end
	local from = if stage == 1 then 0 else STAGE_END[stage - 1]
	local to = STAGE_END[stage]
	local creep = 1 - math.exp(-(os.clock() - stageStart) / 6) -- 0 -> 1, slower and slower
	local share = creep * 0.85
	if stage == 2 then
		local queue = ContentProvider.RequestQueueSize
		queuePeak = math.max(queuePeak, queue)
		share = math.max(share, 1 - queue / queuePeak)
	end
	return from + (to - from) * math.min(share, 0.95)
end
gate.setGoal(goal)

-- Music (P7) -------------------------------------------------------------------------------------------------------

local function ready(): boolean
	return player:GetAttribute(READY_ATTRIBUTE) == true
end

task.spawn(function()
	local sound = Instance.new("Sound")
	sound.Name = "VaelthornJoinMusic"
	sound.SoundId = GateData.MUSIC
	sound.Looped = true
	sound.Volume = 0
	sound.Parent = SoundService
	sound:Play()
	-- quiet at first; the "Music" group's default volume (0.6) applies by hand until SettingsController makes it
	TweenService:Create(sound, TweenInfo.new(3, Enum.EasingStyle.Sine), { Volume = GateData.MUSIC_VOLUME * 0.6 }):Play()
	local function fadeOut()
		local tween = TweenService:Create(sound, TweenInfo.new(1.5, Enum.EasingStyle.Sine), { Volume = 0 })
		tween.Completed:Connect(function()
			sound:Destroy()
		end)
		tween:Play()
	end
	local grouped = false
	local readySince: number? = nil
	while sound.Parent do
		if not grouped then
			local group = SoundService:FindFirstChild("VaelthornMusicGroup")
			if group and group:IsA("SoundGroup") then
				-- the player's music volume from now on (0.4 in a 0.6 group sounds as before)
				grouped = true
				sound.SoundGroup = group
				sound.Volume = GateData.MUSIC_VOLUME
			end
		end
		-- MusicController's menu track has started: it takes over where this one is
		for _, child in SoundService:GetChildren() do
			if
				child ~= sound
				and child:IsA("Sound")
				and string.sub(child.Name, 1, 14) == "VaelthornMusic"
				and child.SoundId == GateData.MUSIC
				and child.IsPlaying
			then
				child.TimePosition = sound.TimePosition
				fadeOut()
				return
			end
		end
		-- straight into the world (no menu): it goes once the screen is gone
		if ready() then
			readySince = readySince or os.clock()
			if os.clock() - (readySince :: number) > 1 then
				fadeOut()
				return
			end
		else
			readySince = nil
		end
		task.wait(0.25)
	end
end)

-- Tips (P4) ------------------------------------------------------------------------------------------------------

task.spawn(function()
	local sharedFolder = ReplicatedStorage:WaitForChild("Shared", TIMEOUT)
	local util = sharedFolder and sharedFolder:WaitForChild("Util", 10)
	local module = util and util:WaitForChild("Locale", 10)
	if not module or not module:IsA("ModuleScript") then
		return
	end
	local ok, Locale = pcall(require, module)
	if not ok then
		return
	end
	local touch = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
	local function has(key: string): boolean
		return Locale.has(key, lang)
	end
	local pool: { string }? = nil
	local order: { string } = {}
	local i = 0
	while true do
		local level = player:GetAttribute(LEVEL_ATTRIBUTE)
		local now = GateData.pool(if type(level) == "number" then level else nil)
		if now ~= pool then
			pool = now
			order = {}
			for _, entry in now do
				table.insert(order, math.random(1, #order + 1), entry)
			end
			i = 0
		end
		local key: string? = nil
		for _ = 1, #order do
			i = i % #order + 1
			key = GateData.tipKey(order[i], touch, has)
			if key then
				break
			end
		end
		if key and gate.isShown() then
			gate.setTip(`{TIP_LABEL[lang]}: {Locale.T(key, nil, lang)}`)
		end
		task.wait(GateData.TIP_EVERY)
	end
end)

-- Stages ---------------------------------------------------------------------------------------------------------

if not game:IsLoaded() then
	game.Loaded:Wait()
end
setStage(2)
stageStart = os.clock()
queuePeak = math.max(1, ContentProvider.RequestQueueSize)
-- the world: wait for the asset queue to drain (or the UI to be up, or 12 s)
local worldFrom = os.clock()
while ContentProvider.RequestQueueSize > 0 and not ready() and os.clock() - worldFrom < 12 do
	task.wait(0.1)
end
setStage(3)
stageStart = os.clock()
-- owner 2026-12-09 (screenshot: a slow Studio server outlived the old 45 s limit and the blurred city with one line
-- showed): the screen never gives up by itself, it says the server is slow and keeps waiting
local watch = Gate.Stall.new()
local waited = 0
while not ready() do
	local step, done, broken =
		player:GetAttribute(Gate.Stall.STEP),
		player:GetAttribute(Gate.Stall.DONE),
		player:GetAttribute(Gate.Stall.FAILED)
	if Gate.Stall.step(watch, waited, step, done, broken) and not failed then
		failed = FAILED
		gate.setStatus(statusText())
		gate.setAction(REJOIN[lang], rejoin)
	end
	if os.clock() - started > TIMEOUT and not stalled then
		stalled = true
		gate.setStatus(statusText())
	end
	waited = task.wait(0.1)
end
stalled = false
failed = nil -- it came through after all
gate.setAction(nil)
setStage(4)
local hold = MIN_SHOWN - (os.clock() - started)
task.wait(math.max(0.35, hold))

-- Fade out, and back in whenever the game is loading characters again (CharacterSelect sets the attribute false) -----

gate.hide(0.8)
player:GetAttributeChangedSignal(READY_ATTRIBUTE):Connect(function()
	if ready() then
		stage = 4
		gate.setStatus(statusText())
		task.wait(0.35)
		if ready() then
			gate.hide(0.8)
		end
	else
		-- "Play" on the select screen (the phase is still "select") or the way back to it
		entering = player:GetAttribute(PHASE_ATTRIBUTE) == "select"
		stalled = false
		stage = 3
		stageStart = os.clock()
		gate.setProgress(STAGE_END[2])
		gate.setGoal(goal)
		gate.setStatus(statusText())
		gate.setBackdrop(BACKDROP)
		gate.setGame(taglineText())
		gate.show(0.8)
	end
end)
