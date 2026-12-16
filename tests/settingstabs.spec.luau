--!strict
-- Audit R01 (ustawienia P1, P6): the settings tabs own real settings, each at most once, and the server accepts them.
local fs = require("@lune/fs")

local AccountSchema = require("../src/shared/Logic/AccountSchema")
local SettingsTabs = require("../src/shared/Data/SettingsTabs")
local T = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

-- settings a tab may reset that have no AccountSchema default (their readers fall back to their own)
local NO_DEFAULT = { dmgMode = true }
-- set by the server, not by SetSetting (the automatic graphics level)
local SERVER_ONLY = { qualityPicked = true, qualityByDevice = true }

T.describe("Settings tabs", function()
	T.it("every tab has a label in both languages and a unique id", function()
		local seen: { [string]: boolean } = {}
		for _, tab in SettingsTabs.tabs do
			T.expect(seen[tab.id]).toBeNil()
			seen[tab.id] = true
			T.expect(type((pl :: any)[tab.labelKey])).toBe("string")
			T.expect(type((en :: any)[tab.labelKey])).toBe("string")
		end
	end)

	T.it("a setting belongs to one tab and has a default or is known to have none", function()
		local defaults = AccountSchema.accountTemplate().settings :: any
		local owner: { [string]: string } = {}
		for _, tab in SettingsTabs.tabs do
			for _, name in tab.settings do
				T.expect(`{name} {owner[name]}`).toBe(`{name} nil`)
				owner[name] = tab.id
				T.expect(`{name} {defaults[name] ~= nil or NO_DEFAULT[name] == true}`).toBe(`{name} true`)
			end
		end
	end)

	T.it("the server validates every setting a tab shows", function()
		local src = fs.readFile("src/server/Services/SettingsService.luau")
		for _, tab in SettingsTabs.tabs do
			for _, name in tab.settings do
				if not SERVER_ONLY[name] then
					local found = string.find(src, `\n\t{name} = function`, 1, true) ~= nil
					T.expect(`{name} {found}`).toBe(`{name} true`)
				end
			end
		end
	end)
end)
