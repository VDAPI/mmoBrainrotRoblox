--!strict
-- Music (owner 2026-12-08: "podczas cutscenki by była jakaś muzyczka i ogólnie podczas gameplayu"; Data/Music,
-- Logic/MusicPick). Four times a second it reads the situation (a cutscene on screen, a dungeon boss fight, the world
-- boss fight round the player, the character screen, the map) and crossfades to its track: every track heard has a looped
-- Sound of its own (Util/SoundFader), the old one fades out (Music.FADE_OUT) while the new one fades in
-- (Music.FADE_IN, a cutscene's faster), and one that comes back mid-fade just rises again. A map track left for a
-- fight or a scene goes on from where it stopped when it comes back within Music.RESUME_SECONDS. Everything
-- plays through the "Music" sound group (SettingsController.MusicGroup, option settings.musicVolume). A track the owner
-- has not uploaded yet (Data/AudioIds) is silence. Replaces WorldController's map music (S14, never had ids).
-- Open world (S1 prototype, Data/WorldLayout): on a walked way (WorldController.WayBlend) the two maps' tracks play
-- together, crossfaded by the way's weight; off the way (or when a scene or a fight takes over) the usual pick again.
-- In a cave's walk-in passage (AmbienceController.Entrance) the cave's track comes in by the depth the same way.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")

local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Music = require(ReplicatedStorage.Shared.Data.Music)
local MusicPick = require(ReplicatedStorage.Shared.Logic.MusicPick)
local SoundFader = require(script.Parent.Parent.Util.SoundFader)
local SoundMix = require(ReplicatedStorage.Shared.Logic.SoundMix)
local State = require(script.Parent.Parent.UI.State)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)

local MusicController = {
	Name = "MusicController",
	Deps = { "SettingsController", "CutsceneController", "WorldController", "AmbienceController" },
}

local SettingsController: any
local CutsceneController: any
local WorldController: any
local AmbienceController: any

local POLL = 0.25
local KEEP = 10 -- seconds a silent track without `resume` is kept
local MAP_VOLUME = 0.35 -- a map's own `music` id (Data/Maps) has no track entry

-- One track's Sound; `resume`: it goes on where it stopped (else from its start) when it comes back.
type Slot = { fader: SoundFader.Fader, resume: boolean }

local slots: { [string]: Slot } = {} -- by sound id
local made = 0
local currentPick: MusicPick.Pick = {}

local function slotOf(id: string, resume: boolean): Slot
	local slot = slots[id]
	if not slot then
		made += 1
		local sound = Instance.new("Sound")
		sound.Name = `VaelthornMusic{made}` -- the loading screen hands over to it by this name (first/Loading)
		sound.SoundGroup = SettingsController.MusicGroup()
		sound.SoundId = id
		sound.Parent = SoundService
		slot = { fader = SoundFader.new(sound, false), resume = resume }
		slots[id] = slot
	end
	slot.resume = resume
	return slot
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

-- A pick heard at a weight (the weights sum to 1).
type Heard = { pick: MusicPick.Pick, weight: number }

local function play(heard: { Heard }, fadeIn: number)
	local scenes: { SoundMix.Scene } = {}
	local resumes: { [string]: boolean } = {}
	for _, h in heard do
		local id, volume, resume = resolve(h.pick)
		if id then
			table.insert(scenes, { weight = h.weight, parts = { { id = id, volume = volume } } })
			resumes[id] = resume
		end
	end
	local wanted = SoundMix.blend(scenes)
	for id, slot in slots do
		if not wanted[id] then
			SoundFader.to(slot.fader, 0, Music.FADE_OUT)
		end
	end
	for id, volume in wanted do
		local slot = slotOf(id, resumes[id])
		local fader = slot.fader
		if fader.silentAt and not slot.resume then
			fader.sound.TimePosition = 0
		end
		-- a track already heard follows the walk; one that comes in takes its fade
		SoundFader.to(fader, volume, if fader.silentAt or fader.target <= 0 then fadeIn else POLL)
	end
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
	local pick = MusicPick.pick(s)
	local heard: { Heard } = { { pick = pick, weight = 1 } }
	if s.map and MusicPick.same(pick, MusicPick.mapPick(s.map)) then
		local way = WorldController.WayBlend()
		if way then
			-- the two maps' tracks by the way's weight; in a tunnel way the cave's over both by the depth in the rock (S5)
			local w = way.weight
			local d = if way.look then way.dark else 0
			heard = {
				{ pick = MusicPick.mapPick(way.from), weight = (1 - w) * (1 - d) },
				{ pick = MusicPick.mapPick(way.to), weight = w * (1 - d) },
				{ pick = MusicPick.mapPick(way.look), weight = d },
			}
		else
			local depth, cave = AmbienceController.Entrance(s.map)
			if cave and depth > 0 then
				heard = { { pick = pick, weight = 1 - depth }, { pick = MusicPick.mapPick(cave), weight = depth } }
			end
		end
	end
	local loudest = heard[1]
	for _, h in heard do
		if h.weight > loudest.weight then
			loudest = h
		end
	end
	currentPick = loudest.pick
	play(heard, if s.scene then Music.FADE_IN_SCENE else Music.FADE_IN)
end

-- Every frame: the running fades; a track silent for Music.RESUME_SECONDS goes.
local function stepSounds(dt: number)
	local now = os.clock()
	for id, slot in slots do
		local fader = slot.fader
		SoundFader.step(fader, dt)
		if fader.silentAt and now - fader.silentAt > (if slot.resume then Music.RESUME_SECONDS else KEEP) then
			fader.sound:Destroy()
			slots[id] = nil
		end
	end
end

-- The track playing now (Data/Music.tracks key; a map's own id as "id:<id>"), nil = silence (dev panel, AnimLab).
function MusicController.Now(): string?
	if currentPick.track then
		return if resolve(currentPick) then currentPick.track else nil
	end
	return if currentPick.id then `id:{currentPick.id}` else nil
end

function MusicController.Init(registry)
	SettingsController = registry.Get("SettingsController")
	CutsceneController = registry.Get("CutsceneController")
	WorldController = registry.Get("WorldController")
	AmbienceController = registry.Get("AmbienceController")
end

function MusicController.Start()
	local clock = 0
	RunService.Heartbeat:Connect(function(dt)
		stepSounds(dt)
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
