--!strict
-- Owner 2026-12-09: Roblox's logo (its fonts' missing-glyph sign) stood where the game meant ✕, ✦, ➶, ▾, ▸ or ➤: on
-- every window's close button, the class icons, the tracker's arrows and many skill glyphs. Every character inside a
-- string of the game's code must be one a Roblox font draws: Builder Sans, Merriweather or the colour emoji font
-- (tests/fixtures/fontglyphs, read from Roblox's own fonts by tools/fontcmap.luau) or the CJK fallback list
-- (tests/fixtures/fontfallback). Comments are not checked. Safe picks for a symbol: × ‹ › « » ← ↑ → ↓ ▲ ▼ ▶ ◆ ◊ ■ □
<<<<<<< HEAD
-- ▣ ● ○ ◎ ◉ ★ ☆ ✓ ✽ ❖ ※ ≡ ⇄ ♥ ☀ ⚒ ☘ … and the colour emoji (⚔ 🛡 👑 ⚡ 🔥 ❄ 🌙 🏆 💰).
=======
-- ▣ ● ○ ◎ ◉ ★ ☆ ✓ ✚ ✽ ❖ ※ ≡ ⇄ … and the colour emoji (⚔ 🛡 👑 ⚡ 🔥 ❄ 🌙 🏆 💰).
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)

local fs = require("@lune/fs")

local Fallback = require("./fixtures/fontfallback")
local Fonts = require("./fixtures/fontglyphs")
local T = require("./Test")

-- Files another thread is still clearing (path prefixes; empty since the map's own symbols were fixed, 1b33fb2). The
-- test fails once a listed file or folder is clean, so an entry goes with its last fix.
local PENDING: { string } = {}

<<<<<<< HEAD
-- Owner's rule (2026-12-09, again 2026-12-15): no real religious symbols anywhere in the game. Crosses (✚ was the
-- Cleric's, the heal's and the relic's glyph), the star of David, the crescent, the ankh, the dharma wheel, the om and
-- the eye in a triangle never stand in a string; heals use ♥, holy light ☀, the Cleric's hammer ⚒.
local RELIGIOUS: { [number]: boolean } = {}
for _, code in
	{
		0x271A,
		0x2719,
		0x271B,
		0x271C,
		0x271D,
		0x271E,
		0x271F,
		0x2720,
		0x2721,
		0x2626,
		0x2627,
		0x2628,
		0x2629,
		0x262A,
		0x262B,
		0x262C,
		0x262E,
		0x262F,
		0x2638,
		0x2625,
		0x0950,
		0x1F549,
		0x1F54E,
		0x1F6D0,
	}
do
	RELIGIOUS[code] = true
end

=======
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
-- Never drawn by themselves: the emoji presentation selector, the joiner of emoji sequences and the keycap mark.
local JOINERS = { [0xFE0E] = true, [0xFE0F] = true, [0x200D] = true, [0x20E3] = true }

local drawable: { [number]: boolean } = {}
local function addRanges(text: string)
	for _, part in string.split(text, " ") do
		if part ~= "" then
			local a, b = string.match(part, "^(%x+)%-(%x+)$")
			local lo = tonumber(a or part, 16) :: number
			local hi = tonumber(b or part, 16) :: number
			for code = lo, hi do
				drawable[code] = true
			end
		end
	end
end
for _, ranges in Fonts.fonts do
	addRanges(ranges)
end
addRanges(Fallback.cjk)
addRanges(Fallback.seen)

-- The characters inside the strings of a Luau source (comments skipped), each with its line.
local function stringChars(source: string): { { code: number, line: number } }
	local out = {}
	local i, n, line = 1, #source, 1
	-- the closing of a long bracket opened at `at` ("[", "=" * level, "["), or nil when it is not one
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

local function pendingOf(path: string): string?
	for _, entry in PENDING do
		if string.sub(path, 1, #entry) == entry then
			return entry
		end
	end
	return nil
end

T.describe("glyphs: every symbol the game shows is drawn by a Roblox font", function()
	T.it("reads the font lists", function()
		-- Builder Sans draws Polish letters and the arrows; the emoji font the swords; the CJK fallback the star
		for _, code in { 0x0105, 0x0142, 0x2192, 0x25B2, 0x2694, 0x2605, 0x25C8 } do
			T.expect({ code, drawable[code] == true }).toEqual({ code, true })
		end
		-- the window's old ✕ and the class's ✦ have no font
		for _, code in { 0x2715, 0x2726, 0x27B6, 0x25B8, 0x25BE } do
			T.expect({ code, drawable[code] == true }).toEqual({ code, false })
		end
	end)

	T.it("skips comments and finds strings of every kind", function()
		local found =
			stringChars('-- ✕ in a comment\nlocal a = "×" --[[ ✦ ]] local b = `‹{x}›`\nlocal c = [[✓]]')
		local codes = {}
		for _, hit in found do
			table.insert(codes, hit.code)
		end
		T.expect(codes).toEqual({ 0x00D7, 0x2039, 0x203A, 0x2713 })
		T.expect(found[4].line).toBe(3)
	end)

	T.it("no string in src holds a character without a font", function()
		local files = {}
		luauFiles("src", files)
		table.sort(files)
		local problems: { string } = {}
		local dirty: { [string]: boolean } = {}
		for _, path in files do
			local source = fs.readFile(path)
			for _, hit in stringChars(source) do
				if not drawable[hit.code] and not JOINERS[hit.code] then
					local pending = pendingOf(path)
					if pending then
						dirty[pending] = true
					else
						table.insert(
							problems,
							`{path}:{hit.line} {utf8.char(hit.code)} U+{string.format("%04X", hit.code)}`
						)
					end
				end
			end
		end
		T.expect(problems).toEqual({})
		local clean: { string } = {}
		for _, entry in PENDING do
			if not dirty[entry] then
				table.insert(clean, entry)
			end
		end
		-- a cleared file leaves PENDING
		T.expect(clean).toEqual({})
	end)
<<<<<<< HEAD

	T.it("no string in src holds a real religious symbol", function()
		local files = {}
		luauFiles("src", files)
		table.sort(files)
		local problems: { string } = {}
		for _, path in files do
			for _, hit in stringChars(fs.readFile(path)) do
				if RELIGIOUS[hit.code] then
					table.insert(
						problems,
						`{path}:{hit.line} {utf8.char(hit.code)} U+{string.format("%04X", hit.code)}`
					)
				end
			end
		end
		T.expect(problems).toEqual({})
	end)
=======
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
end)

return nil
