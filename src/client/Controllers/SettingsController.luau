--!strict
-- Applies the options (S14) on the client: effects quality (low = particle rates cut to a third on every
-- ParticleEmitter in the world, original rate remembered in an attribute; W01: medium = Config.Graphics factor), music volume (SoundGroup
-- "Music", used by the map music), ambience volume (S26, SoundGroup of AmbienceController's loops), camera
-- sensitivity (UserInputService.MouseDeltaSensitivity), effects volume (S111: SoundGroup "Effects" of every combat,
-- monster and interface sound, SfxController and UI/Sounds; the existing settings.volume row "Effects volume").
-- Audit R01 P7: a "Main" volume (settings.masterVolume) scales all four groups, the interface has its own group
-- (settings.uiVolume, SfxController's 2D keys and UI/Sounds) and Duck() dips the music for a moment (Config.Sfx.duck).
-- Damage numbers, quick cast and confirmations are read where they are used.
-- Audit R01 (ustawienia P2): the main volume (settings.masterVolume) scales the groups, "Mute all" (settings.mute)
-- silences them, and a value the settings window previews (UI/SettingsPreview) applies before the server echoes it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local AutoQuality = require(ReplicatedStorage.Shared.Logic.AutoQuality)
local Config = require(ReplicatedStorage.Shared.Config)
local SfxRules = require(ReplicatedStorage.Shared.Logic.SfxRules)
local GraphicsLevel = require(ReplicatedStorage.Shared.Logic.GraphicsLevel)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Net = require(ReplicatedStorage.Shared.Net)
local SettingsPreview = require(script.Parent.Parent.UI.SettingsPreview)
local State = require(script.Parent.Parent.UI.State)

local SettingsController = {
	Name = "SettingsController",
}

local scope = Fusion.scoped(Fusion)
local musicGroup: SoundGroup
local ambientGroup: SoundGroup
local sfxGroup: SoundGroup
local uiGroup: SoundGroup

-- Audit R01 P7: each group's own option and its default; the group's volume is option * main * (music) duck.
local GROUP_OPTIONS = {
	music = { key = "musicVolume", default = 0.6 },
	ambient = { key = "ambientVolume", default = 0.7 },
	sfx = { key = "volume", default = 0.8 },
	ui = { key = "uiVolume", default = 0.8 },
}
local duckFrom = 0
local duckUntil = -math.huge
local duckFactor = 1
local duckRunning = false

-- Sound group the map music plays through (WorldController).
function SettingsController.MusicGroup(): SoundGroup
	return musicGroup
end

-- Sound group of the area ambience loops (S26, AmbienceController).
function SettingsController.AmbientGroup(): SoundGroup
	return ambientGroup
end

-- S111: sound group of the sound effects (SfxController), volume settings.volume.
function SettingsController.SfxGroup(): SoundGroup
	return sfxGroup
end

-- Audit R01 P7: sound group of the interface (SfxController.Ui, UI/Sounds), volume settings.uiVolume.
function SettingsController.UiGroup(): SoundGroup
	return uiGroup
end

-- Audit R01 (ustawienia P2): the volume settings with their defaults (AccountSchema), read through the preview.
local VOLUMES = { "masterVolume", "volume", "uiVolume", "musicVolume", "ambientVolume", "mute" }
local DEFAULTS: { [string]: number } = {
	masterVolume = 1,
	[GROUP_OPTIONS.music.key] = GROUP_OPTIONS.music.default,
	[GROUP_OPTIONS.ambient.key] = GROUP_OPTIONS.ambient.default,
	[GROUP_OPTIONS.sfx.key] = GROUP_OPTIONS.sfx.default,
	[GROUP_OPTIONS.ui.key] = GROUP_OPTIONS.ui.default,
}

local function setting(name: string): any
	local preview = SettingsPreview.get(name)
	if preview ~= nil then
		return preview
	end
	return State.Get({ "account", "settings", name })
end

local function volume(name: string): number
	local value = setting(name)
	return if type(value) == "number" then value else DEFAULTS[name]
end

local function applyVolumes()
	local master = if setting("mute") == true then 0 else volume("masterVolume")
	musicGroup.Volume = master * volume(GROUP_OPTIONS.music.key) * duckFactor
	ambientGroup.Volume = master * volume(GROUP_OPTIONS.ambient.key)
	sfxGroup.Volume = master * volume(GROUP_OPTIONS.sfx.key)
	uiGroup.Volume = master * volume(GROUP_OPTIONS.ui.key)
end

-- Audit R01 P7: the music dips (Config.Sfx.duck) under a level-up fanfare, legendary loot or a boss's warning; a new
-- dip while one runs only holds it longer.
function SettingsController.Duck()
	local cfg = Config.Sfx.duck
	local now = os.clock()
	if now > duckUntil + cfg.fadeOut then
		duckFrom = now
	end
	duckUntil = now + cfg.hold
	if duckRunning then
		return
	end
	duckRunning = true
	local connection: RBXScriptConnection? = nil
	connection = RunService.Heartbeat:Connect(function()
		local t = os.clock()
		duckFactor = SfxRules.duckFactor(t, duckFrom, duckUntil, cfg)
		applyVolumes()
		if t > duckUntil + cfg.fadeOut then
			duckFactor = 1
			applyVolumes()
			duckRunning = false
			if connection then
				connection:Disconnect()
			end
		end
	end)
end

-- Particle rate factor of the graphics level (W01: low 1/3 as in S14, medium in between, high 1).
local function particleFactor(): number
	return GraphicsLevel.get(State.Get({ "account", "settings", "quality" })).particles
end

local function adjust(emitter: ParticleEmitter)
	-- W29: the ambient controllers (WorldLife, MeadowsLife, FrostWeather) scale their own emitters; scaling them
	-- here too cut them twice
	if emitter:GetAttribute("OwnRate") == true then
		return
	end
	local base = emitter:GetAttribute("VaelthornOriginalRate")
	if type(base) ~= "number" then
		base = emitter.Rate
		emitter:SetAttribute("VaelthornOriginalRate", base)
	end
	local least = emitter:GetAttribute("LeastRate") -- a worn aura stays an aura at every level (Data/CosmeticStyles.LEAST)
	local factor = math.max(particleFactor(), if type(least) == "number" then least else 0)
	emitter.Rate = (base :: number) * factor
end

local function adjustAll()
	for _, descendant in Workspace:GetDescendants() do
		if descendant:IsA("ParticleEmitter") then
			adjust(descendant)
		end
	end
end

local function applySensitivity()
	local value = setting("cameraSens")
	UserInputService.MouseDeltaSensitivity = if type(value) == "number" then value else 1
end

function SettingsController.Init()
	musicGroup = Instance.new("SoundGroup")
	musicGroup.Name = "VaelthornMusicGroup"
	musicGroup.Volume = 0.6
	musicGroup.Parent = SoundService
	ambientGroup = Instance.new("SoundGroup")
	ambientGroup.Name = "VaelthornAmbientGroup"
	ambientGroup.Volume = 0.7
	ambientGroup.Parent = SoundService
	sfxGroup = Instance.new("SoundGroup")
	sfxGroup.Name = "VaelthornSfxGroup"
	sfxGroup.Volume = 0.8
	sfxGroup.Parent = SoundService
	uiGroup = Instance.new("SoundGroup")
	uiGroup.Name = "VaelthornUiGroup"
	uiGroup.Volume = 0.8
	uiGroup.Parent = SoundService
end

-- W29: while the player never chose a level, once a session ask the server for this device's level: the lighter one
-- on a phone or a tablet, back to the default on a keyboard device after a phone's pick (Logic/AutoQuality).
local autoAsked = false
local function autoQuality()
	if autoAsked or State.Get({ "account", "settings", "qualityPicked" }) ~= false then
		return
	end
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local view = camera.ViewportSize
	local touchOnly = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
	local level = AutoQuality.pick(
		touchOnly,
		math.min(view.X, view.Y),
		State.Get({ "account", "settings", "quality" }),
		State.Get({ "account", "settings", "qualityByDevice" }) == true
	)
	autoAsked = true
	if level then
		Net.Send("SetSetting", "qualityAuto", level)
	end
end

function SettingsController.Start()
	scope:Observer(State.Value({ "account", "settings", "quality" })):onBind(adjustAll)
	scope:Observer(State.Value({ "account", "settings", "qualityPicked" })):onBind(autoQuality)
	Workspace.DescendantAdded:Connect(function(descendant)
		if descendant:IsA("ParticleEmitter") and particleFactor() < 1 then
			task.defer(adjust, descendant)
		end
	end)
	-- Audit R01 (ustawienia P2): each group's volume times the main volume, all 0 while "Mute all" is on; a slider's
	-- value previews before the server has it (UI/SettingsPreview)
	for _, name in VOLUMES do
		scope:Observer(State.Value({ "account", "settings", name })):onBind(function()
			SettingsPreview.settle(name, State.Get({ "account", "settings", name }))
			applyVolumes()
		end)
	end
	SettingsPreview.onChange(function(name: string)
		if table.find(VOLUMES, name) or name == "cameraSens" then
			applyVolumes()
			applySensitivity()
		end
	end)
	scope:Observer(State.Value({ "account", "settings", "cameraSens" })):onBind(function()
		SettingsPreview.settle("cameraSens", State.Get({ "account", "settings", "cameraSens" }))
		applySensitivity()
	end)
end

return SettingsController
