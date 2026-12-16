--!strict
-- Shop audit 2026-12-15 (P1): an NPC that sells says what (`npc.<id>.offer` under its name), a shop's button and window
-- are named by its goods (`shop.name.<shop>`) and the map search knows only its real goods
-- (`worldmap.search.shop.<shop>`), in both languages.

local Npcs = require("../src/shared/Data/Npcs")
local Shops = require("../src/shared/Data/Shops")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")
local T = require("./Test")

T.describe("What an NPC sells (shop audit 2026-12-15)", function()
	T.it("every shop NPC names its goods and every offer has its line", function()
		local missing: { string } = {}
		local function need(key: string)
			for lang, texts in { pl = pl, en = en } :: { [string]: { [string]: string } } do
				if type(texts[key]) ~= "string" or texts[key] == "" then
					table.insert(missing, `{lang} {key}`)
				end
			end
		end
		for _, def in Npcs.list do
			if def.offer then
				need(`npc.{def.id}.offer`)
			end
			if table.find(def.services, "shop") then
				T.expect({ def.id, def.shop ~= nil and Shops.get(def.shop :: string) ~= nil }).toEqual({ def.id, true })
				need(`shop.name.{def.shop}`)
				need(`worldmap.search.shop.{def.shop}`)
			end
		end
		T.expect(missing).toEqual({})
	end)

	T.it("the line under the name stays short", function()
		for _, def in Npcs.list do
			if def.offer then
				for lang, texts in { pl = pl, en = en } :: { [string]: { [string]: string } } do
					local text = texts[`npc.{def.id}.offer`] or ""
					T.expect({ lang, def.id, utf8.len(text) :: number <= 36 }).toEqual({ lang, def.id, true })
				end
			end
		end
	end)
end)
