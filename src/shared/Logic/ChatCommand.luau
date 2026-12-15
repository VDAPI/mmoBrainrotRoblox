--!strict
-- Chat commands of the game (audit czat R01 P1, owner 2026-12-15): "/o" general, "/h" trade, "/p" party, "/g" guild,
-- "/r" the last whisper, "/ign <name>" ignore. A channel command with text sends the text there and makes the channel
-- the chat target; alone it only switches the target. ChatController makes one TextChatCommand per entry of ALIASES
-- (on the client: Triggered fires only for the local player) and reads the typed line with `parse`.

local ChatCommand = {}

export type Action = string -- "general" | "trade" | "party" | "guild" | "reply" | "ignore"

-- Alias (without "/") -> action. One TextChatCommand per action: PrimaryAlias and SecondaryAlias come from here.
local ALIASES: { [Action]: { string } } = {
	general = { "o", "say" },
	trade = { "h", "trade" },
	party = { "p", "party" },
	guild = { "g", "guild" },
	reply = { "r", "reply" },
	ignore = { "ign", "ignore" },
}
ChatCommand.ALIASES = ALIASES

local BY_ALIAS: { [string]: Action } = {}
for action, aliases in ALIASES do
	for _, alias in aliases do
		BY_ALIAS[alias] = action
	end
end

export type Parsed = { action: Action, text: string }

-- The action of a typed line and the rest of it (leading and trailing spaces cut); nil when the line is not one of
-- the game's commands. "/G hi" is "/g hi"; "/gx" is nothing.
function ChatCommand.parse(message: string): Parsed?
	local alias, rest = string.match(message, "^%s*/(%w+)(.*)$")
	if not alias or not rest then
		return nil
	end
	if rest ~= "" and not string.match(rest, "^%s") then
		return nil
	end
	local action = BY_ALIAS[string.lower(alias)]
	if not action then
		return nil
	end
	local text = string.match(rest, "^%s*(.-)%s*$") or ""
	return { action = action, text = text }
end

return ChatCommand
