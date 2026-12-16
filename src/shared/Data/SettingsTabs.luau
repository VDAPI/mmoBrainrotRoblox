--!strict
-- The tabs of the settings window (audit R01 ustawienia P1, owner 2026-12-15): their order, label and the account
-- settings each one owns. UI/Screens/GameMenu draws one tab per entry (`pcOnly`: not on touch, no keyboard there);
-- SettingsService's ResetSettings puts the tab's `settings` back to their AccountSchema defaults (a name without one
-- is cleared: its readers fall back to their own default) and `keys = true` clears the key bindings.

export type Tab = {
	id: string,
	labelKey: string,
	settings: { string },
	keys: boolean?, -- the tab's reset clears settings.keys
	pcOnly: boolean?,
}

local TABS: { Tab } = {
	{
		id = "general",
		labelKey = "menu.tab.general",
		-- the language is not reset (it is the player's own choice, not a default)
		settings = {
			"minimapRotate",
			"mapCloseOnWalk",
			"questGuideFull",
			"petRing",
			"hud",
			"lootHideBelow",
			"lootAutoFrom",
			"bindConfirm",
			"sellConfirm",
		},
	},
	{
		id = "graphics",
		labelKey = "menu.tab.graphics",
		-- qualityPicked / qualityByDevice: back to the device's automatic pick (Logic/AutoQuality) next session
		settings = { "quality", "qualityPicked", "qualityByDevice", "decor" },
	},
	{
		id = "sound",
		labelKey = "menu.tab.sound",
		settings = { "mute", "masterVolume", "volume", "uiVolume", "musicVolume", "ambientVolume" },
	},
	{
		id = "camera",
		labelKey = "menu.tab.camera",
		settings = { "cameraMode", "cameraSens", "clickMove" },
	},
	{
		id = "combat",
		labelKey = "menu.tab.combat",
		settings = { "quickCast", "autoTarget", "groupRings", "dmgMode", "dmgNumbers", "shake", "autoGrindElite" },
	},
	{
		id = "alerts",
		labelKey = "menu.tab.alerts",
		settings = { "betterItem", "achToasts", "barks", "friendAlerts", "lowHpWarn", "fightCard" },
	},
	{
		id = "social",
		labelKey = "menu.tab.social",
		settings = { "whispers", "duels", "appearOffline", "friendJoin" },
	},
	{ id = "keys", labelKey = "menu.tab.keys", settings = {}, keys = true, pcOnly = true },
}

local byId: { [string]: Tab } = {}
for _, tab in TABS do
	byId[tab.id] = tab
end

return table.freeze({
	tabs = TABS,
	get = function(id: string): Tab?
		return byId[id]
	end,
})
