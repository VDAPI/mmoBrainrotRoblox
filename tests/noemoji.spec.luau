--!strict
-- Owner 2026-12-16 (R02b): "many elements have icons from emoji, and that looks bad, not drawn". Roblox draws every
-- character its font lacks from Twemoji, in colour, so a 👑 or a 🔒 in a label is a cartoon sticker next to the
-- game's painted icons. Two rules, both on the strings of the code (comments are not checked):
--   1. the player's texts (Data/Localization pl and en) hold no character that Roblox draws from the colour emoji
--      font (tests/fixtures/fontglyphs: in TwemojiMozilla, in neither Builder Sans nor Merriweather), so neither
--      🌙 nor ⚔ ⚜ ☠ ↩ in a sentence; a picture next to the text (UI/ArtIcon) stands for them;
--   2. the client (src/client: UI, controllers, effects) holds no emoji-presentation character (U+1F000 and up, the
--      BMP characters with Emoji_Presentation such as ⚡ ⌛ ✋ ❗, anything with the emoji selector U+FE0F) in a
--      string: an icon is a hudicons / map / shop picture with a plain glyph (★ ◆ ▲ ⬢ ◐ ■ » ∴ ≡ ⊙ ♧ ...) for the time
--      its sheet loads. Plain symbols that Twemoji also has (⚔ ⚒ ☠ ⚖ ❄) stay allowed in the client for now (data
--      glyphs of items, skills and map symbols; docs/zespol/hud/R02/EMOJI-INWENTARZ.md lists them as the next step).
-- ALLOWED: the exceptions, a path (file or folder prefix) with the reason. A listed path that is clean fails the test,
-- so an entry leaves with its last fix.

local fs = require("@lune/fs")

local Fonts = require("./fixtures/fontglyphs")
local T = require("./Test")

local ALLOWED: { [string]: string } = {
	-- the skills window (K) and its tree are another thread's (R02b ikony-R01: tree icons and the skills sheets)
	["src/client/UI/Screens/SkillsWindow/"] = "skills window: the ikony-R01 thread replaces its glyphs with pictures",
}

local function ranges(text: string): { [number]: boolean }
	local out: { [number]: boolean } = {}
	for _, part in string.split(text, " ") do
		if part ~= "" then
			local a, b = string.match(part, "^(%x+)%-(%x+)$")
			local lo = tonumber(a or part, 16) :: number
			local hi = tonumber(b or part, 16) :: number
			for code = lo, hi do
				out[code] = true
			end
		end
	end
	return out
end

local builder = ranges(Fonts.fonts["BuilderSans-Regular.otf"])
local merri = ranges(Fonts.fonts["Merriweather-Regular.ttf"])
local twemoji = ranges(Fonts.fonts["TwemojiMozilla.ttf"])

-- Drawn in colour: the emoji font has it and no text font does (ASCII digits, # and * are keycap parts, not emoji).
local function colour(code: number): boolean
	return code >= 0x80
		and twemoji[code] == true
		and not builder[code]
		and not merri[code]
		and code ~= 0x200D
		and code ~= 0x20E3
		and code ~= 0xFE0F
end

-- BMP characters with Emoji_Presentation = Yes (Unicode emoji-data.txt): drawn as emoji even without U+FE0F.
local PRESENTATION: { [number]: boolean } = {}
for _, pair in
	{
		{ 0x231A, 0x231B },
		{ 0x23E9, 0x23EC },
		{ 0x23F0, 0x23F0 },
		{ 0x23F3, 0x23F3 },
		{ 0x25FD, 0x25FE },
		{ 0x2614, 0x2615 },
		{ 0x2648, 0x2653 },
		{ 0x267F, 0x267F },
		{ 0x2693, 0x2693 },
		{ 0x26A1, 0x26A1 },
		{ 0x26AA, 0x26AB },
		{ 0x26BD, 0x26BE },
		{ 0x26C4, 0x26C5 },
		{ 0x26CE, 0x26CE },
		{ 0x26D4, 0x26D4 },
		{ 0x26EA, 0x26EA },
		{ 0x26F2, 0x26F3 },
		{ 0x26F5, 0x26F5 },
		{ 0x26FA, 0x26FA },
		{ 0x26FD, 0x26FD },
		{ 0x2705, 0x2705 },
		{ 0x270A, 0x270B },
		{ 0x2728, 0x2728 },
		{ 0x274C, 0x274C },
		{ 0x274E, 0x274E },
		{ 0x2753, 0x2755 },
		{ 0x2757, 0x2757 },
		{ 0x2795, 0x2797 },
		{ 0x27B0, 0x27B0 },
		{ 0x27BF, 0x27BF },
		{ 0x2B1B, 0x2B1C },
		{ 0x2B50, 0x2B50 },
		{ 0x2B55, 0x2B55 },
	}
do
	for code = pair[1], pair[2] do
		PRESENTATION[code] = true
	end
end

local function sticker(code: number, nextCode: number?): boolean
	if code == 0xFE0F then
		return false
	end
	return code >= 0x1F000 or PRESENTATION[code] == true or (nextCode == 0xFE0F and colour(code))
end

-- The characters inside the strings of a Luau source (comments skipped), each with its line (as tests/glyphs.spec).
local function stringChars(source: string): { { code: number, line: number } }
	local out = {}
	local i, n, line = 1, #source, 1
	local function longOpen(at: number): string?
		local eq = string.match(source, "^%[(=*)%[", at)
		return if eq then `]{eq}]` else nil
	end
	local function take(from: number, to: number)
		local chunk = string.sub(source, from, to)
		local okUtf, _ = pcall(utf8.len, chunk)
		if not okUtf then
			return
		end
		local row = line
		for _, code in utf8.codes(chunk) do
			if code == 10 then
				row += 1
			elseif code >= 0x80 then
				table.insert(out, { code = code, line = row })
			end
		end
	end
	local function skipTo(close: string, from: number): number
		local e = string.find(source, close, from, true)
		return if e then e + #close - 1 else n
	end
	local function countLines(from: number, to: number)
		local _, k = string.gsub(string.sub(source, from, to), "\n", "")
		line += k
	end
	while i <= n do
		local c = string.sub(source, i, i)
		if c == "\n" then
			line += 1
			i += 1
		elseif string.sub(source, i, i + 1) == "--" then
			local close = longOpen(i + 2)
			local stop = if close then skipTo(close, i + 2) else (string.find(source, "\n", i, true) or n + 1) - 1
			countLines(i, stop)
			i = stop + 1
		elseif c == "[" and longOpen(i) then
			local close = longOpen(i) :: string
			local stop = skipTo(close, i + 1)
			take(i, stop)
			countLines(i, stop)
			i = stop + 1
		elseif c == '"' or c == "'" or c == "`" then
			local j = i + 1
			while j <= n do
				local d = string.sub(source, j, j)
				if d == "\\" then
					j += 2
				elseif d == c or (d == "\n" and c ~= "`") then
					break
				else
					j += 1
				end
			end
			take(i, j)
			countLines(i, j)
			i = j + 1
		else
			i += 1
		end
	end
	return out
end

local function luauFiles(dir: string, out: { string })
	for _, name in fs.readDir(dir) do
		local path = `{dir}/{name}`
		if fs.isDir(path) then
			luauFiles(path, out)
		elseif string.sub(name, -5) == ".luau" then
			table.insert(out, path)
		end
	end
end

local function allowedOf(path: string): string?
	for prefix in ALLOWED do
		if string.sub(path, 1, #prefix) == prefix then
			return prefix
		end
	end
	return nil
end

-- Problems of one file under `rule`, and whether an allowed entry covered any.
local function scan(
	path: string,
	rule: (code: number, nextCode: number?) -> boolean,
	problems: { string },
	used: { [string]: boolean }
)
	local hits = stringChars(fs.readFile(path))
	for k, hit in hits do
		local nextHit = hits[k + 1]
		local nextCode = if nextHit and nextHit.line == hit.line then nextHit.code else nil
		if rule(hit.code, nextCode) then
			local allowed = allowedOf(path)
			if allowed then
				used[allowed] = true
			else
				table.insert(problems, `{path}:{hit.line}: {utf8.char(hit.code)} (U+{string.format("%04X", hit.code)})`)
			end
		end
	end
end

T.describe("noemoji: no colour emoji in the player's texts and the client's strings", function()
	T.it("tells the colour emoji from the plain symbols", function()
		for _, code in { 0x1F451, 0x1F512, 0x1F319, 0x26A1, 0x231B, 0x270B } do
			T.expect({ code, sticker(code, nil) }).toEqual({ code, true })
		end
		-- the game's plain glyphs: ★ ◆ ▲ ⬢ ◐ ■ » ∴ ≡ ⊙ ♧ ✓ ›
		for _, code in { 0x2605, 0x25C6, 0x25B2, 0x2B22, 0x25D0, 0x25A0, 0x00BB, 0x2234, 0x2261, 0x2299, 0x2667 } do
			T.expect({ code, sticker(code, nil), colour(code) }).toEqual({ code, false, false })
		end
		-- ⚔ is a colour emoji in Roblox (no text font draws it), allowed in the client, never in a text
		T.expect({ colour(0x2694), sticker(0x2694, nil), sticker(0x2694, 0xFE0F) }).toEqual({ true, false, true })
	end)

	T.it("the localization texts hold no colour emoji", function()
		local problems: { string } = {}
		local used: { [string]: boolean } = {}
		for _, path in { "src/shared/Data/Localization/pl.luau", "src/shared/Data/Localization/en.luau" } do
			scan(path, function(code: number, _nextCode: number?): boolean
				return colour(code)
			end, problems, used)
		end
		if #problems > 0 then
			print("colour emoji in the texts (write the word, or put a picture next to the text):")
			for i = 1, math.min(#problems, 40) do
				print("  " .. problems[i])
			end
		end
		T.expect(#problems).toBe(0)
	end)

	T.it("the client's strings hold no emoji-presentation character", function()
		local files = {}
		luauFiles("src/client", files)
		table.sort(files)
		local problems: { string } = {}
		local used: { [string]: boolean } = {}
		for _, path in files do
			scan(path, sticker, problems, used)
		end
		if #problems > 0 then
			print("colour emoji in the client (use a picture through UI/ArtIcon with a plain glyph):")
			for i = 1, math.min(#problems, 40) do
				print("  " .. problems[i])
			end
		end
		T.expect(#problems).toBe(0)
		local stale: { string } = {}
		for prefix in ALLOWED do
			if not used[prefix] then
				table.insert(stale, prefix)
			end
		end
		table.sort(stale)
		T.expect(stale).toEqual({})
	end)
end)
