--!strict
-- HUD R02 czat: the chat panel's pure rules (Logic/ChatChannels): channel kinds, tabs, typed commands, the line list.

local ChatChannels = require("../src/shared/Logic/ChatChannels")
local T = require("./Test")

local function line(id: string, kind: any, channel: string?): ChatChannels.Line
	return {
		id = id,
		kind = kind,
		channel = channel or "RBXGeneral",
		speaker = if kind == "system" then nil else "Mira",
		userId = nil,
		text = id,
		at = 0,
		system = kind == "system",
	}
end

T.describe("ChatChannels kinds and tabs", function()
	T.it("reads Roblox's channels and the tagged ones", function()
		T.expect(ChatChannels.kindOf("RBXGeneral", nil)).toBe("general")
		T.expect(ChatChannels.kindOf("RBXSystem", nil)).toBe("system")
		T.expect(ChatChannels.kindOf("RBXWhisper:1_2", nil)).toBe("whisper")
		T.expect(ChatChannels.kindOf("Whisper_1_2", "whisper")).toBe("whisper")
		T.expect(ChatChannels.kindOf("⚖ Trade", "trade")).toBe("trade")
		T.expect(ChatChannels.kindOf("VaelthornParty_4", "party")).toBe("party")
		T.expect(ChatChannels.kindOf("Guild_x", "guild")).toBe("guild")
		T.expect(ChatChannels.kindOf("Other", "junk")).toBeNil()
		T.expect(ChatChannels.kindOf("Other", nil)).toBeNil()
	end)
	T.it("shows only the tabs of channels the player is in", function()
		T.expect(ChatChannels.tabs({})).toEqual({ "all", "general" })
		T.expect(ChatChannels.tabs({ trade = true, guild = true })).toEqual({ "all", "general", "trade", "guild" })
		T.expect(ChatChannels.tabs({ whisper = true, party = true, trade = true, guild = true })).toEqual(
			{ "all", "general", "trade", "party", "guild", "whisper" }
		)
	end)
	T.it("puts system lines under all and in their channel's tab", function()
		T.expect(ChatChannels.inTab("all", "system", "system")).toBe(true)
		T.expect(ChatChannels.inTab("general", "system", "system")).toBe(false)
		T.expect(ChatChannels.inTab("guild", "system", "guild")).toBe(true)
		T.expect(ChatChannels.inTab("party", "party", "party")).toBe(true)
		T.expect(ChatChannels.inTab("guild", "party", "party")).toBe(false)
	end)
	T.it("steps through the channels the player can write in", function()
		T.expect(ChatChannels.cycle("general", {})).toBe("general")
		T.expect(ChatChannels.cycle("general", { party = true, trade = true })).toBe("party")
		T.expect(ChatChannels.cycle("party", { party = true, trade = true })).toBe("trade")
		T.expect(ChatChannels.cycle("trade", { party = true, trade = true })).toBe("general")
		T.expect(ChatChannels.cycle("general", { party = true, trade = true }, -1)).toBe("trade")
		T.expect(ChatChannels.cycle("guild", { trade = true })).toBe("trade") -- left the guild: from the start
	end)
end)

T.describe("ChatChannels typed lines", function()
	T.it("sends plain text to the current channel", function()
		T.expect(ChatChannels.parse("  hej  ", nil)).toEqual({ action = "send", text = "hej" })
		T.expect(ChatChannels.parse("   ", nil)).toEqual({ action = "none" })
	end)
	T.it("switches or writes once with a channel alias", function()
		T.expect(ChatChannels.parse("/g", nil)).toEqual({ action = "switch", kind = "guild" })
		T.expect(ChatChannels.parse("/P kto idzie?", nil)).toEqual({ action = "send", kind = "party", text = "kto idzie?" })
		T.expect(ChatChannels.parse("/handel sprzedam miecz", nil)).toEqual(
			{ action = "send", kind = "trade", text = "sprzedam miecz" }
		)
		T.expect(ChatChannels.parse("/s", nil)).toEqual({ action = "switch", kind = "general" })
	end)
	T.it("hands whispers and other commands to TextChatService unchanged", function()
		T.expect(ChatChannels.parse("/w Mira hej", nil)).toEqual({ action = "roblox", text = "/w Mira hej" })
		T.expect(ChatChannels.parse("/e wave", nil)).toEqual({ action = "roblox", text = "/e wave" })
		T.expect(ChatChannels.parse("/gold 100", nil)).toEqual({ action = "roblox", text = "/gold 100" })
	end)
	T.it("answers the last whisper with /r", function()
		T.expect(ChatChannels.parse("/r już idę", "Ewa")).toEqual({ action = "roblox", text = "/w Ewa już idę" })
		T.expect(ChatChannels.parse("/r już idę", nil)).toEqual({ action = "reply", text = "już idę" })
	end)
	T.it("cuts a line to Roblox's limit on whole characters", function()
		local long = string.rep("ż", ChatChannels.MAX_TEXT + 20)
		local clipped = ChatChannels.clip(long)
		T.expect(utf8.len(clipped)).toBe(ChatChannels.MAX_TEXT)
		T.expect(ChatChannels.clip("\255\254")).toBe("")
	end)
end)

T.describe("ChatChannels text and lines", function()
	T.it("escapes player text exactly once", function()
		T.expect(ChatChannels.safe("<b>hi</b> & co")).toBe("&lt;b&gt;hi&lt;/b&gt; &amp; co")
		T.expect(ChatChannels.safe("&lt;b&gt; &amp;")).toBe("&lt;b&gt; &amp;")
		T.expect(ChatChannels.plain('<font color="#fff">a &amp; b</font>')).toBe("a & b")
	end)
	T.it("replaces a sending line by its delivered copy and trims the oldest", function()
		local list = {}
		for i = 1, 5 do
			list = ChatChannels.add(list, line(`m{i}`, "general"), 4)
		end
		T.expect(#list).toBe(4)
		T.expect(list[1].id).toBe("m2")
		local delivered = line("m3", "general")
		delivered.text = "done"
		list = ChatChannels.add(list, delivered, 4)
		T.expect(#list).toBe(4)
		T.expect(list[2].text).toBe("done")
	end)
	T.it("lists the newest lines of a tab", function()
		local list = {}
		list = ChatChannels.add(list, line("a", "general"))
		list = ChatChannels.add(list, line("b", "party", "P"))
		list = ChatChannels.add(list, line("c", "system", "G"))
		list = ChatChannels.add(list, line("d", "party", "P"))
		local kinds = { P = "party", G = "guild" } :: { [string]: ChatChannels.Kind }
		local party = ChatChannels.visible(list, "party", nil, kinds)
		T.expect(#party).toBe(2)
		T.expect(party[2].id).toBe("d")
		T.expect(#ChatChannels.visible(list, "guild", nil, kinds)).toBe(1)
		local last = ChatChannels.visible(list, "all", 2, kinds)
		T.expect(last[1].id).toBe("c")
		T.expect(last[2].id).toBe("d")
	end)
	T.it("counts unread lines outside the shown tab", function()
		local counts = ChatChannels.bump({}, "party", "general")
		T.expect(counts.party).toBe(1)
		T.expect(ChatChannels.bump(counts, "party", "party").party).toBe(1)
		T.expect(ChatChannels.bump(counts, "party", "all").party).toBe(1)
		T.expect(ChatChannels.bump(counts, "system", nil).system).toBeNil()
		T.expect(ChatChannels.bump(counts, "guild", nil).guild).toBe(1)
	end)
	T.it("fades a floating line over its last seconds", function()
		T.expect(ChatChannels.floatAlpha(0)).toBe(1)
		T.expect(ChatChannels.floatAlpha(ChatChannels.FLOAT_SECONDS)).toBe(0)
		local mid = ChatChannels.floatAlpha(ChatChannels.FLOAT_SECONDS - ChatChannels.FADE_SECONDS / 2)
		T.expect(mid).toBeNear(0.5, 0.001)
	end)
end)
