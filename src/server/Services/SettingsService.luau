--!strict
-- Account-wide player settings (options window, S14) and the per-character HUD guide flag.
-- Owner 2026-12-10 ("zapisuje ustawienia między sesjami"): every change is written to the DataStore a few seconds
-- later (not only at the 5-minute autosave or when the session ends, which a Studio Stop or a crash could miss), and
-- the saved language goes out as the player's "VaelLang" attribute so the loading screen speaks it before the UI.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local AccountSchema = require(Shared.Logic.AccountSchema)
local Config = require(Shared.Config)
local FirstTime = require(Shared.Logic.FirstTime)
local HitFx = require(Shared.Data.HitFx)
local Keybinds = require(Shared.Logic.Keybinds)
local HudBar = require(Shared.Logic.HudBar)
local HudLayout = require(Shared.Logic.HudLayout)
local Locale = require(Shared.Util.Locale)
local MapMarkers = require(Shared.Logic.MapMarkers)
local Net = require(Shared.Net)
local Rarities = require(Shared.Data.Rarities)
local SectionFold = require(Shared.Logic.SectionFold)
local SettingsTabs = require(Shared.Data.SettingsTabs)
local TrackerFold = require(Shared.Logic.TrackerFold)

local SettingsService = {
	Name = "SettingsService",
	-- S132: CosmeticService for "Show my Roblox avatar" (nothing depends on this service, so no cycle)
	Deps = { "PlayerStateService", "AdminService", "CosmeticService", "DataService" },
}

local PlayerStateService: any
local AdminService: any
local CosmeticService: any
local DataService: any

function SettingsService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	AdminService = registry.Get("AdminService")
	CosmeticService = registry.Get("CosmeticService")
	DataService = registry.Get("DataService")
end

-- The player attribute the loading screen (src/first/Loading) and UI/Text read before the state snapshot.
SettingsService.LANG_ATTRIBUTE = "VaelLang"

-- Owner 2026-12-10: a changed setting is saved SAVE_DELAY s later (a slider drag or several clicks make one save),
-- and never more often than every SAVE_GAP s per player (DataStore budget).
local SAVE_DELAY = 3
local SAVE_GAP = 12
local saveQueued: { [Player]: boolean } = {}
local lastSave: { [Player]: number } = {}

function SettingsService.SaveSoon(player: Player)
	if saveQueued[player] then
		return
	end
	saveQueued[player] = true
	local delay = math.max(SAVE_DELAY, (lastSave[player] or -math.huge) + SAVE_GAP - os.clock())
	task.delay(delay, function()
		saveQueued[player] = nil
		if player.Parent ~= Players then
			return -- leaving: the session end saves
		end
		lastSave[player] = os.clock()
		DataService.Save(player)
	end)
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
	-- audit R01 (ustawienia P2, dzwieki P7): the main volume (times each group's), "Mute all" and the interface's own
	masterVolume = function(value)
		return type(value) == "number" and value == value and value >= 0 and value <= 1
	end,
	mute = function(value)
		return type(value) == "boolean"
	end,
	uiVolume = function(value)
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
	-- owner 2026-12-15 (minimap audit P5): the minimap's zoom step (the wheel / rivets; the client clamps to its steps)
	minimapZoom = function(value)
		return type(value) == "number" and value == math.floor(value) and value >= 1 and value <= 8
	end,
	-- S28: camera shake of skills and heavy hits (0 = off, 1 = full). walka-B: "Hit feel" up to HitFx.feelMax (150%).
	shake = function(value)
		return type(value) == "number" and value == value and value >= 0 and value <= HitFx.feelMax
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
	-- elites audit 2026-12-15 (P6): Auto Hunt fights an attacking Elite (true) or stops (false, default)
	autoGrindElite = function(value)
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
	-- R01 znaczniki: full quest guidance (arrow + trail) past the story guide's level (StoryGuideController).
	questGuideFull = function(value)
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
	-- audit 2026-12-15 (handel P6): trade invitations from everyone, friends and guild mates, or nobody (TradeService)
	tradeFrom = function(value)
		return value == "all" or value == "friends" or value == "none"
	end,
	friendAlerts = function(value)
		return type(value) == "boolean"
	end,
	-- audit czat 2026-12-15: speech bubbles, party loot lines in the chat, larger chat text
	chatBubbles = function(value)
		return type(value) == "boolean"
	end,
	chatLoot = function(value)
		return type(value) == "boolean"
	end,
	chatBig = function(value)
		return type(value) == "boolean"
	end,
	-- 2026-12-15 pvp_pojedynek: who may challenge me to a duel (DuelService, Logic/DuelSpot.challengeAllowed)
	duels = function(value)
		return value == "all" or value == "friends" or value == "none"
	end,
	-- S150: appear offline; who may join my server (FriendService reads both when it writes the presence entry).
	appearOffline = function(value)
		return type(value) == "boolean"
	end,
	friendJoin = function(value)
		return value == "friends" or value == "none"
	end,
	-- 2026-12-15: the chat line of a matching party finder listing (PartyFinderService)
	finderChat = function(value)
		return type(value) == "boolean"
	end,
	-- S134f: the low health warning and the after-fight card.
	lowHpWarn = function(value)
		return type(value) == "boolean"
	end,
	fightCard = function(value)
		return type(value) == "boolean"
	end,
	-- owner 2026-12-15: the pet's PD ring on the HUD portrait
	petRing = function(value)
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
	-- start-R02 (Logic/FirstTime): one-time hints and cards shown, and the unlocked HUD views not opened yet
	seen = function(value)
		return FirstTime.validSeen(value)
	end,
	unlockFresh = function(value)
		return FirstTime.validFresh(value)
	end,
	-- S156: the HUD layout (moved and sized elements; {} = the built-in places); HUD R02: per device, with scale and
	-- hiding per element (Logic/HudLayout.valid: known elements, ranges, never hiding life, actions or the menu)
	hud = function(value)
		return HudLayout.valid(value)
	end,
	-- Owner 2026-12-07: the pinned views of the HUD bar in order (Logic/HudBar; {} = the default bar); 2026-12-16: a
	-- versioned record with the fold (HudBar.Saved)
	hudBar = function(value)
		return HudBar.validSaved(value)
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
		SettingsService.SaveSoon(player)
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
		-- HUD R02 (dostosowanie): the layout is kept in its clean per-device form (an old flat save becomes both devices')
		if name == "hud" then
			PlayerStateService.Set(player, { "account", "settings", "hud" }, HudLayout.normalize(value))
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
		SettingsService.SaveSoon(player)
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

	-- Audit R01 (ustawienia P6): "Restore defaults" of one settings tab (Data/SettingsTabs): its settings back to the
	-- AccountSchema defaults (a setting without one is cleared), its key bindings cleared.
	Net.Handle("ResetSettings", function(player: Player, tabId: string): (boolean, string?)
		local tab = SettingsTabs.get(tabId)
		if not tab or not PlayerStateService.HasState(player) then
			return false, "error.badRequest"
		end
		local defaults = AccountSchema.accountTemplate().settings :: any
		for _, name in tab.settings do
			PlayerStateService.Set(player, { "account", "settings", name }, defaults[name])
		end
		if tab.keys then
			PlayerStateService.Set(player, { "account", "settings", "keys" }, {})
		end
		SettingsService.SaveSoon(player)
		return true
	end)

	Net.On("SetLanguage", function(player: Player, lang: string)
		if not Locale.isSupported(lang) or not PlayerStateService.HasState(player) then
			return
		end
		PlayerStateService.Set(player, { "account", "settings", "lang" }, lang)
		player:SetAttribute(SettingsService.LANG_ATTRIBUTE, lang)
		SettingsService.SaveSoon(player)
	end)

	-- the saved language for the loading screen and the UI before the snapshot ("" = never chosen: the Roblox locale)
	DataService.ProfileLoaded:Connect(function(player: Player, data: any)
		local settings = data and data.settings
		local lang = if type(settings) == "table" then settings.lang else nil
		if type(lang) == "string" and Locale.isSupported(lang) then
			player:SetAttribute(SettingsService.LANG_ATTRIBUTE, lang)
		end
	end)

	Players.PlayerRemoving:Connect(function(player: Player)
		saveQueued[player] = nil
		lastSave[player] = nil
	end)
end

return SettingsService
