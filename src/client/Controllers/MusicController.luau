--!strict
-- Music (owner 2026-12-08: "podczas cutscenki by była jakaś muzyczka i ogólnie podczas gameplayu"; Data/Music,
-- Logic/MusicPick). Four times a second it reads the situation (a cutscene on screen, a dungeon boss fight, the world
-- boss fight round the player, the character screen, the map) and crossfades to its track: two looped Sounds take turns,
-- the old one fades out (Music.FADE_OUT) while the new one fades in (Music.FADE_IN, a cutscene's faster). A map track
-- left for a fight or a scene goes on from where it stopped when it comes back within Music.RESUME_SECONDS. Everything
-- plays through the "Music" sound group (SettingsController.MusicGroup, option settings.musicVolume). A track the owner
-- has not uploaded yet (Data/AudioIds) is silence. Replaces WorldController's map music (S14, never had ids).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")

local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Music = require(ReplicatedStorage.Shared.Data.Music)
local MusicPick = require(ReplicatedStorage.Shared.Logic.MusicPick)
local State = require(script.Parent.Parent.UI.State)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)

local MusicController = {
	Name = "MusicController",
	Deps = { "SettingsController", "CutsceneController" },
}

local SettingsController: any
local CutsceneController: any

local POLL = 0.25
local MAP_VOLUME = 0.35 -- a map's own `music` id (Data/Maps) has no track entry

type Slot = { sound: Sound, token: number, track: string?, resume: boolean }

local slots: { Slot } = {}
local current: Slot? = nil
local currentPick: MusicPick.Pick = {}
-- where a resumable track stopped: its time position and when (os.clock)
local stoppedAt: { [string]: { position: number, at: number } } = {}

local function slot(i: number): Slot
	local existing = slots[i]
	if existing then
		return existing
	end
	local sound = Instance.new("Sound")
	sound.Name = `VaelthornMusic{i}`
	sound.Looped = true
	sound.Volume = 0
	sound.SoundGroup = SettingsController.MusicGroup()
	sound.Parent = SoundService
	local made: Slot = { sound = sound, token = 0, track = nil, resume = false }
	slots[i] = made
	return made
end

local function fadeOut(s: Slot)
	s.token += 1
	local token = s.token
	if s.track and s.resume and s.sound.IsPlaying then
		stoppedAt[s.track] = { position = s.sound.TimePosition, at = os.clock() }
	end
	TweenService:Create(s.sound, TweenInfo.new(Music.FADE_OUT, Enum.EasingStyle.Sine), { Volume = 0 }):Play()
	task.delay(Music.FADE_OUT + 0.05, function()
		if s.token == token then
			s.sound:Stop()
			s.track = nil
		end
	end)
end

-- The asset id, volume and resume flag of a pick; nil id = silence.
local function resolve(pick: MusicPick.Pick): (string?, number, boolean)
	if pick.id then
		return pick.id, MAP_VOLUME, false
	end
	local trackId = pick.track
	local track = if trackId then Music.tracks[trackId] else nil
	if trackId and track then
		local id = Music.idOf(trackId)
		if id then
			return id, track.volume, track.resume == true
		end
	end
	return nil, 0, false
end

local function switch(pick: MusicPick.Pick, fadeIn: number)
	if MusicPick.same(pick, currentPick) then
		return
	end
	currentPick = pick
	local id, volume, resume = resolve(pick)
	local old = current
	-- the same file under another pick (two maps sharing a track): keep it playing
	if old and id and old.sound.SoundId == id and old.sound.IsPlaying then
		old.track = pick.track
		TweenService:Create(old.sound, TweenInfo.new(fadeIn), { Volume = volume }):Play()
		return
	end
	if old then
		fadeOut(old)
	end
	current = nil
	if not id then
		return
	end
	local nextSlot = if old == slots[1] then slot(2) else slot(1)
	nextSlot.token += 1
	nextSlot.track = pick.track
	nextSlot.resume = resume
	local sound = nextSlot.sound
	sound.SoundGroup = SettingsController.MusicGroup()
	sound.SoundId = id
	sound.Volume = 0
	local from = if pick.track then stoppedAt[pick.track] else nil
	sound.TimePosition = if from and os.clock() - from.at <= Music.RESUME_SECONDS then from.position else 0
	sound:Play()
	TweenService:Create(sound, TweenInfo.new(fadeIn, Enum.EasingStyle.Sine), { Volume = volume }):Play()
	current = nextSlot
end

-- Whether the world boss is up and the player stands in its circle (as Hud/WorldBossPanel sees it).
local function worldBossHere(mapId: string?): boolean
	local branch = State.Get({ "worldBoss" })
	if type(branch) ~= "table" or branch.phase ~= "active" or mapId ~= WorldBoss.Data.map then
		return false
	end
	local map = Maps.get(WorldBoss.Data.map)
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not map or not root then
		return false
	end
	return WorldBoss.inArena(WorldBoss.spot(), root.Position.X - map.offset.x, root.Position.Z - map.offset.z)
end

local function situation(): MusicPick.Situation
	local phase = State.Get({ "session", "phase" })
	local mapId = State.Get({ "character", "location", "map" })
	local map = if type(mapId) == "string" then mapId else nil
	local scene = CutsceneController.Current()
	local bossId = State.Get({ "boss", "id" })
	return {
		phase = if type(phase) == "string" then phase else nil,
		map = map,
		scene = scene,
		bossFight = type(State.Get({ "boss" })) == "table",
		bossId = if type(bossId) == "string" then bossId else nil,
		worldBossHere = worldBossHere(map),
	}
end

local function refresh()
	local s = situation()
	switch(MusicPick.pick(s), if s.scene then Music.FADE_IN_SCENE else Music.FADE_IN)
end

-- The track playing now (Data/Music.tracks key; a map's own id as "id:<id>"), nil = silence (dev panel, AnimLab).
function MusicController.Now(): string?
	if currentPick.track then
		return if current then currentPick.track else nil
	end
	return if currentPick.id then `id:{currentPick.id}` else nil
end

function MusicController.Init(registry)
	SettingsController = registry.Get("SettingsController")
	CutsceneController = registry.Get("CutsceneController")
end

function MusicController.Start()
	local clock = 0
	RunService.Heartbeat:Connect(function(dt)
		clock += dt
		if clock < POLL then
			return
		end
		clock = 0
		refresh()
	end)
	refresh()
end

return MusicController
