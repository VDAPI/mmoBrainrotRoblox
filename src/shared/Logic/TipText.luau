--!strict
-- Short text and details of a tooltip (2026-10-21, owner: descriptions too long, the game unreadable). A tooltip shows
-- its short part and a hint; holding the details key (PC) or the press (touch) adds the details. Pure (Lune):
-- UI/Components/Tooltip composes with it, UI/SkillInfo splits the skill bar tooltip with SKILL_COMPACT;
-- tests/tiptext.spec.

local TipText = {}

export type Part = { kind: string, text: string }

-- The skill bar tooltip (UI/SkillInfo.tooltipParts): what stays in the short part. Everything else (area shape, cast
-- time, blow kind, weapon speed factor, heal on you, reached breakpoints, the full description) is details.
TipText.SKILL_COMPACT = table.freeze({
	name = true, -- "Name · Rank 3/10"
	unlock = true, -- "Unlocks at level N" (rank 0)
	short = true, -- the one sentence (skill.<id>.short)
	cost = true, -- cost · cooldown · range
	element = true, -- the weapon element the skill needs
})

-- At most this many lines in the short part of the skill bar tooltip (tests/tiptext.spec).
TipText.SKILL_MAX_LINES = 5

-- The text a tooltip shows: `short` alone without details; with details the hint under it (collapsed) or the details
-- (expanded).
function TipText.compose(short: string, details: string?, expanded: boolean, hint: string?): string
	if details == nil or details == "" then
		return short
	end
	if expanded then
		return if short == "" then details else `{short}\n{details}`
	end
	if hint and hint ~= "" then
		return if short == "" then hint else `{short}\n{hint}`
	end
	return short
end

-- Splits tagged lines into (short, details): a line whose kind is in `compact` goes to the short part, the rest to
-- the details, each in the given order; empty lines are dropped.
function TipText.split(parts: { Part }, compact: { [string]: boolean }): (string, string)
	local short: { string } = {}
	local details: { string } = {}
	for _, part in parts do
		if part.text ~= "" then
			table.insert(if compact[part.kind] then short else details, part.text)
		end
	end
	return table.concat(short, "\n"), table.concat(details, "\n")
end

-- Number of lines of a text ("" has none).
function TipText.lineCount(text: string): number
	if text == "" then
		return 0
	end
	local _, breaks = string.gsub(text, "\n", "")
	return breaks + 1
end

-- Owner 2026-12-08 (POPRAWKI1 #11, "<b>Ścięcie</b>" on screen): one "<" that opens no tag ("targets < 30% HP") makes
-- Roblox drop the rich text of the whole label and print its tags. Every "<" not followed by a tag ("b>", "/font>",
-- "font color=…", "br />", …) becomes "&lt;"; the tags stay. Callers pass rich text through it before showing it.
local TAGS = { "b", "i", "u", "s", "br", "font", "stroke", "uc", "uppercase", "sc", "smallcaps", "mark", "!--" }
local function opensTag(rest: string): boolean
	local body = string.match(rest, "^/?([%a!%-]+)")
	if not body then
		return false
	end
	body = string.lower(body)
	for _, tag in TAGS do
		if body == tag then
			return string.find(rest, ">", 1, true) ~= nil
		end
	end
	return false
end
function TipText.safeRich(text: string): string
	if not string.find(text, "<", 1, true) then
		return text
	end
	local out = {}
	local i = 1
	while true do
		local at = string.find(text, "<", i, true)
		if not at then
			table.insert(out, string.sub(text, i))
			break
		end
		table.insert(out, string.sub(text, i, at - 1))
		table.insert(out, if opensTag(string.sub(text, at + 1, at + 40)) then "<" else "&lt;")
		i = at + 1
	end
	return table.concat(out)
end

-- Owner 2026-12-08 (POPRAWKI1 #12, his reference tooltip: "Pancerz 76", the name white, the number yellow): every number
-- of `text` ("+3,0%", "14", "11,9", "-6%", "0.4", "1.2k") outside its tags and outside a coloured span (the comparison's
-- "(+2)" keeps its green / red) is wrapped in `<font color="hex">`; the rest keeps the label's colour. Rich text in,
-- rich text out.
local NUMBER = "^[+%-]?%d[%d.,]*%%?[kKmM]?"
function TipText.colorValues(text: string, hex: string): string
	local out = {}
	local i = 1
	local n = #text
	local coloured = 0 -- depth of <font color=…> spans
	while i <= n do
		local c = string.sub(text, i, i)
		if c == "<" then
			local close = string.find(text, ">", i, true)
			if not close then
				table.insert(out, string.sub(text, i))
				break
			end
			local tag = string.sub(text, i, close)
			if string.match(tag, "^<font[^>]*color") then
				coloured += 1
			elseif string.match(tag, "^</font") and coloured > 0 then
				coloured -= 1
			end
			table.insert(out, tag)
			i = close + 1
		elseif c == "&" then
			-- an entity ("&lt;") stays whole
			local semi = string.find(text, ";", i, true)
			local stop = if semi and semi - i <= 6 then semi else i
			table.insert(out, string.sub(text, i, stop))
			i = stop + 1
		else
			local prev = if i > 1 then string.sub(text, i - 1, i - 1) else ""
			-- a number starts a word: not inside one ("x2" in a name stays), a sign only before a digit
			local startsWord = prev == "" or string.match(prev, "[%s%(%[/:·]") ~= nil
			local token = if coloured == 0 and startsWord then string.match(string.sub(text, i), NUMBER) else nil
			if token then
				-- a trailing "," or "." ends the sentence, not the number
				local trimmed = string.match(token, "^(.-)[.,]*$") or token
				table.insert(out, `<font color="{hex}">{trimmed}</font>`)
				i += #trimmed
			else
				table.insert(out, c)
				i += 1
			end
		end
	end
	return table.concat(out)
end

return TipText
