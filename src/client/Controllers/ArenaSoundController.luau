--!strict
-- 2026-12-15 arena_bryla (audit arena_wyglad P5): the sound of an arena match round the player, on the Ristalle and on
-- the arena servers alike: the crowd's loop (Data/Ambience ARENA_CROWD) swells while a match the player fights or
-- watches is on and fades after it, a horn starts every round's fight and the crowd cheers the decided match
-- (Data/Sfx ui.arena.horn / ui.arena.cheer). What plays when: Logic/ArenaSound, from the state arenaLive.match.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")

local Ambience = require(ReplicatedStorage.Shared.Data.Ambience)
local ArenaSound = require(ReplicatedStorage.Shared.Logic.ArenaSound)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local State = require(script.Parent.Parent.UI.State)

local ArenaSoundController = {
	Name = "ArenaSoundController",
	Deps = { "SfxController", "SettingsController" },
}

local FADE = 2.5 -- s from silence to the full crowd and back
local LOUD = 0.55 -- the crowd's volume at level 1 (before the Ambience volume option)

local scope = Fusion.scoped(Fusion)
local SfxController: any
local SettingsController: any

local function snapshotOf(value: any): ArenaSound.Snapshot?
	local match = if type(value) == "table" then value.match else nil
	if type(match) ~= "table" then
		return nil
	end
	return {
		id = if type(match.id) == "string" then match.id else nil,
		phase = if type(match.phase) == "string" then match.phase else nil,
		round = tonumber(match.round),
		side = tonumber(match.side),
		winner = tonumber(match.winner),
	}
end

function ArenaSoundController.Init(registry)
	SfxController = registry.Get("SfxController")
	SettingsController = registry.Get("SettingsController")
end

function ArenaSoundController.Start()
	local crowd = Instance.new("Sound")
	crowd.Name = "ArenaCrowd"
	crowd.SoundId = Ambience.ARENA_CROWD.id
	crowd.Looped = true
	crowd.Volume = 0
	crowd.SoundGroup = SettingsController.AmbientGroup()
	crowd.Parent = SoundService
	local level, target = 0, 0
	local live = State.Value({ "arenaLive" })
	local last: ArenaSound.Snapshot? = snapshotOf(Fusion.peek(live))
	target = ArenaSound.crowd(last)
	scope:Observer(live):onChange(function()
		local now = snapshotOf(Fusion.peek(live))
		for _, cue in ArenaSound.cues(last, now) do
			SfxController.Ui(ArenaSound.key(cue))
		end
		target = ArenaSound.crowd(now)
		last = now
	end)
	RunService.Heartbeat:Connect(function(dt: number)
		if level == target then
			return
		end
		local step = dt / FADE
		level = if level < target then math.min(target, level + step) else math.max(target, level - step)
		crowd.Volume = LOUD * level
		if level > 0 and not crowd.IsPlaying and crowd.SoundId ~= "" then
			crowd:Play()
		elseif level == 0 and crowd.IsPlaying then
			crowd:Stop()
		end
	end)
end

return ArenaSoundController
