--!strict
-- start-R02 wczytywanie: the data of the loading screens' "Gate" look (src/first/Gate/Data). It lives in
-- ReplicatedFirst (no Shared there yet), so the ids it copies must stay equal to their sources; every tip key exists in
-- both languages and fits one line; a tip that names a PC key has a touch twin or is skipped on a touch screen.

local T = require("./Test")
local AudioIds = require("../src/shared/Data/AudioIds")
local GateData = require("../src/first/Gate/Data")
local MapLooks = require("../src/shared/Data/MapLooks")
local Music = require("../src/shared/Data/Music")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local describe, it, expect = T.describe, T.it, T.expect

-- one line of the panel at 17 px (Gate SIZE.tip) on a phone: the cap of docs/UI-ZASADY loadingTip is 80
local TIP_CHARS = 64

describe("Gate data", function()
	it("copies the fallback backdrop and the menu music from their sources", function()
		local sky = MapLooks.paintedSkies[GateData.FALLBACK_SKY]
		expect(sky ~= nil).toBe(true)
		expect(sky.ids.ft).toBe(GateData.FALLBACK_BACKDROP)
		expect((AudioIds :: any)[GateData.MUSIC_UPLOAD]).toBe(GateData.MUSIC)
		expect(Music.tracks.menu.upload).toBe(GateData.MUSIC_UPLOAD)
		expect(Music.tracks.menu.volume).toBe(GateData.MUSIC_VOLUME)
	end)

	it("picks the beginner pool up to the cut level and when the level is unknown", function()
		expect(GateData.pool(nil)).toBe(GateData.TIPS_BEGINNER)
		expect(GateData.pool(1)).toBe(GateData.TIPS_BEGINNER)
		expect(GateData.pool(GateData.BEGINNER_MAX_LEVEL)).toBe(GateData.TIPS_BEGINNER)
		expect(GateData.pool(GateData.BEGINNER_MAX_LEVEL + 1)).toBe(GateData.TIPS_LATE)
	end)

	it("swaps a keyed tip for its touch twin, or skips it", function()
		local function has(key: string): boolean
			return pl[key] ~= nil
		end
		expect(GateData.tipKey("tip.start.1", true, has)).toBe("tip.start.1")
		expect(GateData.tipKey("tip.start.3", false, has)).toBe("tip.start.3")
		expect(GateData.tipKey("tip.start.3", true, has)).toBe("tip.start.3.touch")
		expect(GateData.tipKey("tip.7", true, has)).toBe(nil)
	end)

	it("has every tip in both languages, one short line each", function()
		local problems = {}
		local function check(key: string)
			for lang, tab in { pl = pl, en = en } :: { [string]: { [string]: string } } do
				local text = tab[key]
				if not text then
					table.insert(problems, `{lang} {key}: missing`)
				elseif (utf8.len(text) or #text) > TIP_CHARS then
					table.insert(problems, `{lang} {key}: {utf8.len(text)} > {TIP_CHARS}`)
				end
			end
		end
		for _, pool in { GateData.TIPS_BEGINNER, GateData.TIPS_LATE } do
			for _, key in pool do
				if pl[`{key}.touch`] or not GateData.KEYED[key] then
					check(key)
				end
				if pl[`{key}.touch`] then
					check(`{key}.touch`)
				end
			end
		end
		table.sort(problems)
		expect(table.concat(problems, "\n")).toBe("")
	end)
end)
