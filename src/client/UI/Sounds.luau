--!strict
-- UI sound effects. S111: every name first asks the router (SfxController: click -> ui.click, error -> ui.error,
-- open -> ui.click quieter, levelUp -> ui.levelup, S120: coin -> ui.coin); a key with a sound plays from Data/Sfx, otherwise the old
-- placeholder below plays. Every Sound goes through the "Interface" sound group (setGroup; audit R01 P7: its own
-- settings.uiVolume option, SettingsController), so nothing here scales by the option any more.
-- Audit R01 P1: one name per kind of done action (Data/Sfx.EVENTS: buy, craft, potion, invite, fishBite...), each its
-- own key; a name without a placeholder below plays the "success" one until the controller routes it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")

local Sfx = require(ReplicatedStorage.Shared.Data.Sfx)

local Sounds = {}

-- Only files shipped with the Roblox client (content/sounds) are used, varied by pitch.
local DEFS: { [string]: { id: string, volume: number, speed: number? } } = {
	click = { id = "rbxasset://sounds/volume_slider.ogg", volume = 0.35 },
	open = { id = "rbxasset://sounds/volume_slider.ogg", volume = 0.25, speed = 0.8 },
	error = { id = "rbxasset://sounds/volume_slider.ogg", volume = 0.45, speed = 0.55 },
	success = { id = "rbxasset://sounds/action_jump_land.mp3", volume = 0.7, speed = 0.6 },
	-- S120: purchases for Dragon Currency (routed to ui.coin; this placeholder only without the router's sound).
	coin = { id = "rbxasset://sounds/action_jump_land.mp3", volume = 0.6, speed = 0.9 },
	-- Gathering and the smith's upgrade ticks (routed to gather.mine / ui.craft.tick since audit R01).
	mine = { id = "rbxasset://sounds/action_jump_land.mp3", volume = 0.3, speed = 1.7 },
	craftTick = { id = "rbxasset://sounds/action_jump_land.mp3", volume = 0.3, speed = 1.7 },
}

-- The placeholder of `name`: its own, or "success" for the other Data/Sfx.EVENTS names.
local function defOf(name: string): { id: string, volume: number, speed: number? }?
	return DEFS[name] or (if Sfx.EVENTS[name] then DEFS.success else nil)
end

local master = 1
local group: SoundGroup? = nil
local router: ((name: string) -> boolean)? = nil
local instances: { [string]: Sound } = {}

local function muted(): boolean
	local g = group
	return master <= 0 or (g ~= nil and g.Volume <= 0)
end

local function getSound(name: string): Sound?
	local existing = instances[name]
	if existing then
		return existing
	end
	local def = defOf(name)
	if not def then
		return nil
	end
	local sound = Instance.new("Sound")
	sound.Name = `UI_{name}`
	sound.SoundId = def.id
	sound.PlaybackSpeed = def.speed or 1
	sound.SoundGroup = group
	sound.Parent = SoundService
	instances[name] = sound
	return sound
end

-- The "Interface" sound group (SettingsController.UiGroup; S111 "Effects" before audit R01 P7) of every sound here.
function Sounds.setGroup(soundGroup: SoundGroup)
	group = soundGroup
	for _, sound in instances do
		sound.SoundGroup = soundGroup
	end
end

-- S111: `fn(name)` returns true when it played the name itself (Data/Sfx through SfxController).
function Sounds.setRouter(fn: (name: string) -> boolean)
	router = fn
end

-- S134f: plays a Data/Sfx interface key (SfxController.Ui) from a UI screen; silent before the controller starts
-- or when the key has no id yet.
local keyPlayer: ((key: string, volumeMul: number?, pitch: number?) -> boolean)? = nil
function Sounds.setKeyPlayer(fn: (key: string, volumeMul: number?, pitch: number?) -> boolean)
	keyPlayer = fn
end

function Sounds.key(key: string, volumeMul: number?): boolean
	local play = keyPlayer
	return play ~= nil and play(key, volumeMul)
end

-- Plays a sound at a custom pitch (upgrade tension, combos): the name's Data/Sfx key at that pitch (audit R01),
-- else the placeholder in a fresh Sound so overlapping plays work.
function Sounds.playPitched(name: string, speed: number)
	local key = Sfx.EVENTS[name]
	local play = keyPlayer
	if key and play and play(key, nil, speed) then
		return
	end
	local def = defOf(name)
	if not def or muted() then
		return
	end
	local sound = Instance.new("Sound")
	sound.SoundId = def.id
	sound.Volume = def.volume * master
	sound.PlaybackSpeed = speed
	sound.SoundGroup = group
	sound.Parent = SoundService
	sound:Play()
	sound.Ended:Once(function()
		sound:Destroy()
	end)
	task.delay(5, function()
		if sound.Parent then
			sound:Destroy()
		end
	end)
end

function Sounds.play(name: string)
	local route = router
	if route and route(name) then
		return
	end
	local def = defOf(name)
	if not def or muted() then
		return
	end
	local sound = getSound(name)
	if sound then
		sound.Volume = def.volume * master
		sound.TimePosition = 0
		sound:Play()
	end
end

return Sounds
