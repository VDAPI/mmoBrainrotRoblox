--!strict
-- Account-wide player settings (options window, S14) and the per-character HUD guide flag.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Config = require(Shared.Config)
local Keybinds = require(Shared.Logic.Keybinds)
local HudBar = require(Shared.Logic.HudBar)
local HudLayout = require(Shared.Logic.HudLayout)
local Locale = require(Shared.Util.Locale)
local MapMarkers = require(Shared.Logic.MapMarkers)
local Net = require(Shared.Net)
local Rarities = require(Shared.Data.Rarities)
local SectionFold = require(Shared.Logic.SectionFold)
local TrackerFold = require(Shared.Logic.TrackerFold)

local SettingsService = {
	Name = "SettingsService",
	-- S132: CosmeticService for "Show my Roblox avatar" (nothing depends on this service, so no cycle)
	Deps = { "PlayerStateService", "AdminService", "CosmeticService" },
}

local PlayerStateService: any
local AdminService: any
local CosmeticService: any

function SettingsService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	AdminService = registry.Get("AdminService")
	CosmeticService = registry.Get("CosmeticService")
end

local MAX_PINS = 12

-- Settings a client may change, with their validators.
local SETTINGS: { [string]: (value: any, player: Player) -> boolean } = {
	dmgNumbers = function(value)
		return type(value) == "boolean"
	end,
	-- S29: "Damage numbers: all / mine and received / off" (replaces the dmgNumbers switch).
	dmgMode = function(value)
		return value == "all" or value == "mine" or value == "off"
	end,
	quickCast = function(value)
		return type(value) == "boolean"
	end,
	bindConfirm = function(value)
		return type(value) == "boolean"
	end,
	volume = function(value)
		return type(value) == "number" and value == value and value >= 0 and value <= 1
	end,
	musicVolume = function(value)
		return type(value) == "number" and value == value and value >= 0 and value <= 1
	end,
	ambientVolume = function(value)
		return type(value) == "number" and value == value and value >= 0 and value <= 1
	end,
	quality = function(value)
		return value == "high" or value == "medium" or value == "low" -- W01: medium
	end,
	-- W29: the client's device pick (Logic/AutoQuality); applied only while the player has not chosen a level.
	qualityAuto = function(value)
		return value == "high" or value == "medium" or value == "low"
	end,
	-- W01: the camera: free (the Roblox camera) or from above at an angle (CameraController).
	cameraMode = function(value)
		return value == "free" or value == "top"
	end,
	minimapRotate = function(value)
		return type(value) == "boolean"
	end,
	-- S28: camera shake of skills and heavy hits (0 = off, 1 = full).
	shake = function(value)
		return type(value) == "number" and value == value and value >= 0 and value <= 1
	end,
	cameraSens = function(value)
		return type(value) == "number" and value == value and value >= 0.2 and value <= 3
	end,
	sellConfirm = function(value)
		return type(value) == "boolean"
	end,
	autoTarget = function(value)
		return type(value) == "boolean"
	end,
	-- owner 2026-12-09: walking with a left click on the ground (ClickMoveController)
	clickMove = function(value)
		return type(value) == "boolean"
	end,
	groupRings = function(value)
		return type(value) == "boolean"
	end,
	mapCloseOnWalk = function(value)
		return type(value) == "boolean"
	end,
	-- Owner 2026-10-20 "Mapa": the world map's hidden symbol categories (filter chips)
	mapHide = function(value)
		return MapMarkers.validHidden(value)
	end,
	betterItem = function(value)
		return type(value) == "boolean"
	end,
	-- S101b: NPC comments during quests (BarkController).
	barks = function(value)
		return type(value) == "boolean"
	end,
	-- S132: the player's Roblox avatar in standard proportions instead of the class look (CosmeticService).
	robloxAvatar = function(value)
		return type(value) == "boolean"
	end,
	-- S133: whispers from everyone or only from friends and guild mates; the "<name> is in the game" toast.
	whispers = function(value)
		return value == "all" or value == "friends"
	end,
	friendAlerts = function(value)
		return type(value) == "boolean"
	end,
	-- S150: appear offline; who may join my server (FriendService reads both when it writes the presence entry).
	appearOffline = function(value)
		return type(value) == "boolean"
	end,
	friendJoin = function(value)
		return value == "friends" or value == "none"
	end,
	-- S134f: the low health warning and the after-fight card.
	lowHpWarn = function(value)
		return type(value) == "boolean"
	end,
	fightCard = function(value)
		return type(value) == "boolean"
	end,
	-- S151: achievement toasts (off: one line in the system chat)
	achToasts = function(value)
		return type(value) == "boolean"
	end,
	-- S151b: the one-time tracking hint of the achievements window was shown (only ever set to true)
	achHint = function(value)
		return value == true
	end,
	-- S156: the HUD layout (moved and sized elements; {} = the built-in places)
	hud = function(value)
		return HudLayout.valid(value)
	end,
	-- Owner 2026-12-07: the pinned views of the HUD bar in order (Logic/HudBar; {} = the default bar)
	hudBar = function(value)
		return HudBar.valid(value)
	end,
	-- Owner 2026-10-21: the folded groups of the quest tracker (Logic/TrackerFold)
	trackerFold = function(value)
		return TrackerFold.valid(value)
	end,
	-- Owner 2026-11-10: the open and folded sections of the windows (Logic/SectionFold, UI/Components/Section)
	sections = function(value)
		return SectionFold.valid(value)
	end,
	-- S30 ladder: hide below Unique (2) or Heroic (3); Legendary+ is always shown.
	lootHideBelow = function(value)
		return type(value) == "number" and value == math.floor(value) and value >= 0 and value <= Rarities.HEROIC
	end,
	lootAutoFrom = function(value)
		return type(value) == "number" and value == math.floor(value) and value >= 0 and value <= Rarities.MAX
	end,
	decor = function(value)
		return value == "low" or value == "mid" or value == "high"
	end,
	-- S23: dev panel favourites (admins only): up to MAX_PINS command names.
	devPins = function(value, player)
		if not AdminService.IsAdmin(player) or type(value) ~= "table" or #value > MAX_PINS then
			return false
		end
		for key, name in value do
			if
				type(key) ~= "number"
				or type(name) ~= "string"
				or #name > 24
				or not string.match(name, "^%l[%l%d]*$")
			then
				return false
			end
		end
		return true
	end,
}

function SettingsService.Start()
	Net.On("SetSetting", function(player: Player, name: string, value: any)
		local validate = SETTINGS[name]
		if not validate or not validate(value, player) or not PlayerStateService.HasState(player) then
			return
		end
		if name == "robloxAvatar" then
			CosmeticService.SetRobloxAvatar(player, value) -- S132: writes the setting and refreshes the appearance
			return
		end
		-- W29: the automatic level follows the device (2026-12-09: before, the first pick stuck to the account, so a
		-- phone session left the PC on low); a choice in the menu ends the automatic pick for good
		if name == "qualityAuto" then
			if PlayerStateService.Get(player, { "account", "settings", "qualityPicked" }) ~= true then
				PlayerStateService.Set(player, { "account", "settings", "quality" }, value)
				PlayerStateService.Set(
					player,
					{ "account", "settings", "qualityByDevice" },
					value ~= Config.Graphics.default
				)
			end
			return
		end
		if name == "quality" then
			PlayerStateService.Set(player, { "account", "settings", "qualityPicked" }, true)
			PlayerStateService.Set(player, { "account", "settings", "qualityByDevice" }, false)
		end
		PlayerStateService.Set(player, { "account", "settings", name }, value)
	end)

	-- S17: rebinding. action "*" restores every default; key nil restores one. Keys in use swap.
	Net.Handle("SetKeybind", function(player: Player, action: string, key: string?): (boolean, string?)
		if not PlayerStateService.HasState(player) then
			return false, "error.internal"
		end
		if action == "*" then
			PlayerStateService.Set(player, { "account", "settings", "keys" }, {})
			return true
		end
		local current = PlayerStateService.Get(player, { "account", "settings", "keys" })
		local result = Keybinds.assign(if type(current) == "table" then current else nil, action, key)
		if not result then
			return false, "keys.reserved"
		end
		PlayerStateService.Set(player, { "account", "settings", "keys" }, result)
		return true
	end)

	Net.On("SetLanguage", function(player: Player, lang: string)
		if not Locale.isSupported(lang) or not PlayerStateService.HasState(player) then
			return
		end
		PlayerStateService.Set(player, { "account", "settings", "lang" }, lang)
	end)
end

return SettingsService
