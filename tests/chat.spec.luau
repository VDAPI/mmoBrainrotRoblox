--!strict
-- Audit czat R01 (2026-12-15): chat commands (Logic/ChatCommand) and party loot lines (Logic/ChatLoot).

local ChatCommand = require("../src/shared/Logic/ChatCommand")
local ChatLoot = require("../src/shared/Logic/ChatLoot")
local Config = require("../src/shared/Config")
local Rarities = require("../src/shared/Data/Rarities")
local T = require("./Test")

T.describe("ChatCommand", function()
	T.it("reads the channel commands with and without text", function()
		T.expect(ChatCommand.parse("/g hello all")).toEqual({ action = "guild", text = "hello all" })
		T.expect(ChatCommand.parse("/p")).toEqual({ action = "party", text = "" })
		T.expect(ChatCommand.parse("  /H   wts sword  ")).toEqual({ action = "trade", text = "wts sword" })
		T.expect(ChatCommand.parse("/o hi")).toEqual({ action = "general", text = "hi" })
		T.expect(ChatCommand.parse("/r ok")).toEqual({ action = "reply", text = "ok" })
		T.expect(ChatCommand.parse("/ign Borys")).toEqual({ action = "ignore", text = "Borys" })
		T.expect(ChatCommand.parse("/guild x")).toEqual({ action = "guild", text = "x" })
	end)

	T.it("leaves other lines alone", function()
		T.expect(ChatCommand.parse("hello /g")).toBeNil()
		T.expect(ChatCommand.parse("/gx hello")).toBeNil()
		T.expect(ChatCommand.parse("/w Ala hi")).toBeNil()
		T.expect(ChatCommand.parse("/e wave")).toBeNil()
		T.expect(ChatCommand.parse("")).toBeNil()
	end)

	T.it("every alias belongs to one action", function()
		local seen: { [string]: boolean } = {}
		for _, aliases in ChatCommand.ALIASES do
			T.expect(#aliases).toBe(2)
			for _, alias in aliases do
				T.expect(seen[alias]).toBeNil()
				seen[alias] = true
			end
		end
	end)
end)

T.describe("ChatLoot", function()
	T.it("own lines from Unique up", function()
		T.expect(Config.Chat.lootLineFrom).toBe(Rarities.UNIQUE)
		T.expect(ChatLoot.ownLine(Rarities.COMMON, Config.Chat.lootLineFrom)).toBe(false)
		T.expect(ChatLoot.ownLine(nil, Config.Chat.lootLineFrom)).toBe(false)
		T.expect(ChatLoot.ownLine(Rarities.UNIQUE, Config.Chat.lootLineFrom)).toBe(true)
		T.expect(ChatLoot.ownLine(Rarities.MYTHIC, Config.Chat.lootLineFrom)).toBe(true)
	end)

	T.it("counts lesser loot per member in order and empties on flush", function()
		local batch = ChatLoot.newBatch()
		T.expect(ChatLoot.add(batch, "b")).toBe(true)
		T.expect(ChatLoot.add(batch, "a")).toBe(false)
		T.expect(ChatLoot.add(batch, "b")).toBe(false)
		T.expect(ChatLoot.flush(batch)).toEqual({ { member = "b", count = 2 }, { member = "a", count = 1 } })
		T.expect(ChatLoot.flush(batch)).toEqual({})
		T.expect(ChatLoot.add(batch, "a")).toBe(true)
	end)
end)
