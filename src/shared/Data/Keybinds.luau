--!strict
-- Rebindable keys (S17). Key names are Enum.KeyCode names, so this table works in Lune too. The player's
-- overrides live in account.settings.keys (action -> key name); Logic/Keybinds resolves and validates them.

export type Action = {
	id: string,
	default: string,
	labelKey: string,
	group: "windows" | "combat" | "world",
	wiki: boolean?, -- S96: false = left out of the wiki key list
}

local actions: { Action } = {
	{ id = "win_inventory", default = "B", labelKey = "hud.menu.inventory", group = "windows" },
	{ id = "win_skills", default = "K", labelKey = "hud.menu.skills", group = "windows" },
	{ id = "win_map", default = "M", labelKey = "hud.menu.map", group = "windows" },
	{ id = "win_quests", default = "L", labelKey = "hud.menu.quests", group = "windows" },
	{ id = "win_guild", default = "G", labelKey = "hud.menu.guild", group = "windows" },
	{ id = "win_party", default = "P", labelKey = "hud.menu.party", group = "windows" },
	{ id = "win_mounts", default = "J", labelKey = "hud.menu.mounts", group = "windows" }, -- S97: mounts window
	-- S124: the Rankings window; on the wiki key list since S125 (the Rankings page)
	{ id = "win_rankings", default = "R", labelKey = "hud.menu.rankings", group = "windows" },
	-- S126: the arena window (on the wiki key list since the arena page, S131)
	{ id = "win_arena", default = "U", labelKey = "hud.menu.arena", group = "windows" },
	-- S133: friends and ignored players
	{ id = "win_friends", default = "Y", labelKey = "hud.menu.friends", group = "windows" },
	-- S151b: the achievements window
	{ id = "win_achievements", default = "N", labelKey = "hud.menu.achievements", group = "windows" },
	-- S152b: the season pass window (C has been free since the backpack window took the character window, FIX
	-- 2026-10-14)
	{ id = "win_season", default = "C", labelKey = "hud.menu.season", group = "windows" },
	-- S68: held, pins the item tooltip so the mouse can point at its lines (details panel)
	{ id = "item_details", default = "LeftAlt", labelKey = "keys.itemDetails", group = "windows" },
	{ id = "skill_1", default = "One", labelKey = "keys.skill.1", group = "combat" },
	{ id = "skill_2", default = "Two", labelKey = "keys.skill.2", group = "combat" },
	{ id = "skill_3", default = "Three", labelKey = "keys.skill.3", group = "combat" },
	{ id = "skill_4", default = "Four", labelKey = "keys.skill.4", group = "combat" },
	{ id = "skill_5", default = "Five", labelKey = "keys.skill.5", group = "combat" },
	{ id = "skill_6", default = "Six", labelKey = "keys.skill.6", group = "combat" },
	{ id = "skill_7", default = "Seven", labelKey = "keys.skill.7", group = "combat" },
	-- S137 (DESIGN-18 §4.1): 8 slots per weapon pool; owner 2026-10-20: 10 again (9 and 0)
	{ id = "skill_8", default = "Eight", labelKey = "keys.skill.8", group = "combat" },
	{ id = "skill_9", default = "Nine", labelKey = "keys.skill.9", group = "combat" },
	{ id = "skill_10", default = "Zero", labelKey = "keys.skill.10", group = "combat" },
	{ id = "potion_hp", default = "Z", labelKey = "keys.potion.hp", group = "combat" },
	-- owner 2026-12-11: one key for the class resource potion (a class has mana or energy, never both), so V is free
	-- for the Cloak of Luring; the old "potion_energy" override is ignored (Logic/Keybinds reads listed actions only)
	{ id = "potion_mana", default = "X", labelKey = "keys.potion.res", group = "combat" },
	{ id = "lure", default = "V", labelKey = "keys.lure", group = "combat" }, -- owner 2026-12-11: Cloak of Luring pull
	{ id = "target_next", default = "Tab", labelKey = "menu.keys.target", group = "combat" },
	{ id = "target_clear", default = "Q", labelKey = "keys.target.clear", group = "combat" },
	-- walka-A (audits walka-autoatak P1, walka-cel P8): attack the selected target; healers' party keys (F1 = you)
	{ id = "attack_target", default = "Backquote", labelKey = "keys.attackTarget", group = "combat" },
	{ id = "target_self", default = "F1", labelKey = "keys.target.self", group = "combat" },
	{ id = "target_party1", default = "F2", labelKey = "keys.target.party1", group = "combat" },
	{ id = "target_party2", default = "F3", labelKey = "keys.target.party2", group = "combat" },
	{ id = "target_party3", default = "F4", labelKey = "keys.target.party3", group = "combat" },
	{ id = "target_party4", default = "F5", labelKey = "keys.target.party4", group = "combat" },
	-- owner 2026-12-25: left Shift instead of Ctrl; Roblox's Shift Lock is off for it (StatService)
	{ id = "sprint", default = "LeftShift", labelKey = "keys.sprint", group = "world" },
	{ id = "interact", default = "E", labelKey = "keys.interact", group = "world" },
	{ id = "pickup", default = "F", labelKey = "keys.pickup", group = "world" },
	{ id = "mount", default = "H", labelKey = "keys.mount", group = "world" }, -- S96: ride / dismount (wiki from S97)
	{ id = "emote_wheel", default = "T", labelKey = "keys.emoteWheel", group = "world" }, -- S123: the emote wheel
}

-- Keys a player may bind. Movement (WASD, arrows, Space), camera (I/O), chat (/), Esc and the
-- Roblox function keys (F9 console, F10 graphics quality, F11 full screen, F12) stay reserved. Audit R01 (sterowanie
-- P3): F10 left the list; a saved F10 falls back to the action's default (Logic/Keybinds.key).
local allowed: { [string]: string } = {} -- key name -> short label
for _, letter in string.split("BCEFGHJKLMNPQRTUVXYZ", "") do
	allowed[letter] = letter
end
local digits = { "Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine" }
for i, name in digits do
	allowed[name] = tostring(i - 1)
	allowed[`Keypad{name}`] = `Num{i - 1}`
end
for i = 1, 8 do
	allowed[`F{i}`] = `F{i}`
end
local symbols: { [string]: string } = {
	Tab = "Tab",
	Minus = "-",
	Equals = "=",
	LeftBracket = "[",
	RightBracket = "]",
	Semicolon = ";",
	Quote = "'",
	Comma = ",",
	Period = ".",
	BackSlash = "\\",
	CapsLock = "Caps",
	LeftShift = "Shift",
	LeftControl = "Ctrl",
	LeftAlt = "Alt",
	Backquote = "`",
}
for name, label in symbols do
	allowed[name] = label
end

local byId: { [string]: Action } = {}
for _, action in actions do
	byId[action.id] = action
end

return table.freeze({
	actions = actions,
	allowed = allowed,
	get = function(id: string): Action?
		return byId[id]
	end,
})
