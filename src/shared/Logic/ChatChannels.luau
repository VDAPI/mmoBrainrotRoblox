--!strict
-- HUD R02 czat (R01 PYTANIA P8, owner 2026-12-15: our own chat instead of Roblox's window): the pure rules of the chat
-- panel (UI/Screens/Hud/ChatPanel) and its transport (Controllers/ChatController). TextChatService stays the only
-- transport and filter: this module never sends anything, it only says which channel a line belongs to, which tab
-- shows it, what a typed line means (a channel switch, a whisper, a Roblox command or plain text) and how the line
-- list is trimmed. Pure (Lune tests: tests/chatchannels.spec.luau).
--   kinds: general (RBXGeneral, the map's server), trade, party, guild, whisper, system (RBXSystem and lines without
--   a speaker).
--   tabs: all, general, trade, party, guild, whisper (system lines show under "all" and in the tab of their channel).

local ChatChannels = {}

-- Kind: one of KINDS; Tab: one of TABS (plain strings: the analyzer loses string singletons through Fusion values).
export type Kind = string
export type Tab = string

export type Line = {
	id: string, -- TextChatMessage.MessageId (a sending line and its delivered copy share it)
	kind: Kind,
	channel: string, -- TextChannel.Name (whisper lines: which conversation)
	speaker: string?, -- the shown name (character name); nil = a system line
	userId: number?,
	text: string, -- rich text, already safe to draw (ChatChannels.safe for player text)
	at: number, -- os.clock() when it arrived (fading)
	system: boolean,
	seq: number?, -- arrival order (the panel's LayoutOrder)
	pending: boolean?, -- the own line on its way (drawn dimmed until the delivered copy replaces it)
}

export type Command =
	{ action: "send", kind: Kind?, text: string } -- kind nil: the current channel
	| { action: "switch", kind: Kind } -- point the input at a channel
	| { action: "roblox", text: string } -- a slash command for TextChatService (its TextChatCommands: /w, /e, admin)
	| { action: "reply", text: string } -- "/r text" with no whisper to answer
	| { action: "none" }

ChatChannels.KINDS = table.freeze({ "general", "trade", "party", "guild", "whisper", "system" } :: { Kind })
-- The tabs in their order; a tab of a channel the player is not in is left out (ChatChannels.tabs).
ChatChannels.TABS = table.freeze({ "all", "general", "trade", "party", "guild", "whisper" } :: { Tab })
-- The channels a player can write in, in the order Tab steps through them (ChatChannels.cycle).
ChatChannels.SENDABLE = table.freeze({ "general", "party", "guild", "trade", "whisper" } :: { Kind })

-- Roblox's own limit on one chat message (TextChannel:SendAsync), in characters.
ChatChannels.MAX_TEXT = 200
-- Lines the panel keeps (the oldest go first).
ChatChannels.MAX_LINES = 120
-- Collapsed panel: a new line floats over the one-line pill this many seconds, its last FADE seconds fading.
ChatChannels.FLOAT_SECONDS = 6
ChatChannels.FADE_SECONDS = 1.5
-- Collapsed panel: the floating lines over the pill at most.
ChatChannels.FLOAT_LINES = 3
-- An open panel nobody types in folds back after this many seconds without the mouse over it (never while pinned).
ChatChannels.IDLE_FOLD = 8

-- Typed channel switches: "/g text" writes once to the guild, "/g" alone points the input there.
local ALIASES: { [string]: Kind } = {
	["/s"] = "general",
	["/o"] = "general",
	["/say"] = "general",
	["/general"] = "general",
	["/ogolny"] = "general",
	["/ogólny"] = "general",
	["/mapa"] = "general",
	["/p"] = "party",
	["/party"] = "party",
	["/grupa"] = "party",
	["/g"] = "guild",
	["/guild"] = "guild",
	["/gildia"] = "guild",
	["/t"] = "trade",
	["/h"] = "trade",
	["/trade"] = "trade",
	["/handel"] = "trade",
}
ChatChannels.ALIASES = table.freeze(ALIASES)

local REPLY: { [string]: boolean } = { ["/r"] = true, ["/reply"] = true, ["/odp"] = true }

-- The kind of a TextChannel from its name and its "VaelthornChannel" attribute (servers tag their channels).
function ChatChannels.kindOf(name: string, tagged: any): Kind?
	if type(tagged) == "string" then
		for _, kind in ChatChannels.KINDS do
			if kind == tagged then
				return kind
			end
		end
	end
	if name == "RBXGeneral" then
		return "general"
	elseif name == "RBXSystem" then
		return "system"
	elseif string.sub(name, 1, 10) == "RBXWhisper" or string.sub(name, 1, 8) == "Whisper_" then
		return "whisper"
	end
	return nil
end

-- The tab of a channel kind (system lines have none of their own: they show under "all").
function ChatChannels.tabOf(kind: Kind): Tab?
	if kind == "system" then
		return nil
	end
	return kind :: any
end

-- Whether a line of `kind` shows in `tab`. A system line also shows in the tab of the channel it was posted in
-- (`channelKind`: a guild notice in the guild channel shows under "guild").
function ChatChannels.inTab(tab: Tab, kind: Kind, channelKind: Kind?): boolean
	if tab == "all" then
		return true
	end
	if kind == "system" then
		return channelKind ~= nil and channelKind ~= "system" and ChatChannels.tabOf(channelKind) == tab
	end
	return ChatChannels.tabOf(kind) == tab
end

-- The tabs to show: "all" and "general" always, the others while the player is in such a channel (`present[kind]`).
function ChatChannels.tabs(present: { [string]: boolean }): { Tab }
	local list = {}
	for _, tab in ChatChannels.TABS do
		if tab == "all" or tab == "general" or present[tab] == true then
			table.insert(list, tab)
		end
	end
	return list
end

-- The next channel to write in after `current` (Tab key), among the ones the player is in; `dir` -1 goes back.
function ChatChannels.cycle(current: Kind?, present: { [string]: boolean }, dir: number?): Kind
	local list = {}
	for _, kind in ChatChannels.SENDABLE do
		if kind == "general" or present[kind] == true then
			table.insert(list, kind)
		end
	end
	local at = table.find(list, current or "general") or 1
	local step = if dir and dir < 0 then -1 else 1
	return list[((at - 1 + step) % #list) + 1]
end

-- Whitespace trimmed and cut to MAX_TEXT characters (whole UTF-8 characters; an invalid string gives "").
function ChatChannels.clip(text: string): string
	local trimmed = string.match(text, "^%s*(.-)%s*$") or ""
	local length = utf8.len(trimmed)
	if length == nil then
		return ""
	end
	if length <= ChatChannels.MAX_TEXT then
		return trimmed
	end
	local cut = utf8.offset(trimmed, ChatChannels.MAX_TEXT + 1)
	return string.sub(trimmed, 1, (cut or #trimmed + 1) - 1)
end

-- What a typed line means. `lastWhisper` = the name to answer with "/r" (nil: nobody whispered yet).
function ChatChannels.parse(raw: string, lastWhisper: string?): Command
	local text = ChatChannels.clip(raw)
	if text == "" then
		return { action = "none" }
	end
	if string.sub(text, 1, 1) ~= "/" then
		return { action = "send", kind = nil, text = text }
	end
	local word, rest = string.match(text, "^(%S+)%s*(.*)$")
	local alias = string.lower(word or "")
	local kind = ALIASES[alias]
	if kind then
		if rest == nil or rest == "" then
			return { action = "switch", kind = kind }
		end
		return { action = "send", kind = kind, text = rest }
	end
	if REPLY[alias] then
		if lastWhisper == nil or lastWhisper == "" then
			return { action = "reply", text = rest or "" }
		end
		return { action = "roblox", text = ChatChannels.clip(`/w {lastWhisper} {rest or ""}`) }
	end
	-- every other slash command (whispers "/w name text", emotes, admin commands, Roblox's own) goes to
	-- TextChatService exactly as Roblox's input bar would send it
	return { action = "roblox", text = text }
end

-- Rich text from a player's line: Roblox may hand it over escaped or not; both come out escaped exactly once.
function ChatChannels.safe(text: string): string
	local plain = string.gsub(text, "&(%a+);", { lt = "<", gt = ">", quot = '"', apos = "'", amp = "&" })
	return (string.gsub(plain, "[<>&]", { ["<"] = "&lt;", [">"] = "&gt;", ["&"] = "&amp;" }))
end

-- A name or tag for rich text (escaped).
function ChatChannels.escape(text: string): string
	return (string.gsub(text, "[<>&]", { ["<"] = "&lt;", [">"] = "&gt;", ["&"] = "&amp;" }))
end

-- Text without rich text tags (the collapsed pill measures and shows plain text).
function ChatChannels.plain(text: string): string
	local stripped = string.gsub(text, "<[^>]*>", "")
	return (string.gsub(stripped, "&(%a+);", { lt = "<", gt = ">", quot = '"', apos = "'", amp = "&" }))
end

-- `list` with `line` added (a line with the same id replaces the old one in place: the sending copy becomes the
-- delivered one), trimmed to `max` (default MAX_LINES) from the oldest. Returns a new table.
function ChatChannels.add(list: { Line }, line: Line, max: number?): { Line }
	local out = table.clone(list)
	for i, old in out do
		if old.id == line.id and line.id ~= "" then
			out[i] = line
			return out
		end
	end
	table.insert(out, line)
	local limit = max or ChatChannels.MAX_LINES
	while #out > limit do
		table.remove(out, 1)
	end
	return out
end

-- The lines of `tab`, oldest first, at most `count` of the newest (nil = all).
function ChatChannels.visible(list: { Line }, tab: Tab, count: number?, channelKinds: { [string]: Kind }?): { Line }
	local out = {}
	for i = #list, 1, -1 do
		local line = list[i]
		local channelKind = if channelKinds then channelKinds[line.channel] else nil
		if ChatChannels.inTab(tab, line.kind, channelKind) then
			table.insert(out, 1, line)
			if count and #out >= count then
				break
			end
		end
	end
	return out
end

-- Unread counters after a new line of `kind` arrived while `open` tab was shown (nil: the panel is folded). The
-- shown tab and "all" never count; system lines count nowhere. Returns a new table.
function ChatChannels.bump(counts: { [string]: number }, kind: Kind, open: Tab?): { [string]: number }
	local out = table.clone(counts)
	local tab = ChatChannels.tabOf(kind)
	if tab == nil or open == "all" or tab == open then
		return out
	end
	out[tab] = (out[tab] or 0) + 1
	return out
end

-- Opacity of a floating line `age` seconds old over the folded pill (1 = solid, 0 = gone).
function ChatChannels.floatAlpha(age: number): number
	if age < 0 then
		return 1
	end
	local fadeFrom = ChatChannels.FLOAT_SECONDS - ChatChannels.FADE_SECONDS
	if age <= fadeFrom then
		return 1
	end
	if age >= ChatChannels.FLOAT_SECONDS then
		return 0
	end
	return 1 - (age - fadeFrom) / ChatChannels.FADE_SECONDS
end

return ChatChannels
