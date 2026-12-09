--!strict
-- Which characters Roblox's own fonts can draw (2026-12-09: the owner's screenshots showed the Roblox logo, the fonts'
-- missing-glyph sign, in place of ✕, ✦, ➶, ▾, ▸ and ➤). Reads the `cmap` table of every .ttf / .otf / .ttc in a
-- folder (Roblox's content/fonts, on a machine with Roblox Studio or the player) and writes
-- tests/fixtures/fontglyphs.luau: per font file, the Unicode code points it maps to a real glyph, as hex ranges.
-- tests/glyphs.spec.luau checks every symbol the game shows against it. Run from the repository root:
--   lune run tools/fontcmap.luau "<Roblox>/Versions/version-…/content/fonts" [--version version-…] [--out path]
--     [--only buildersans,merriweather,emoji,symbol]   (only the files whose name holds one of these, any case)
-- The font files stay where they are (they are Roblox's, not ours to commit); only the code point lists are kept.

local fs = require("@lune/fs")
local process = require("@lune/process")

local args = process.args
local dir: string? = nil
local version = "?"
local out = "tests/fixtures/fontglyphs.luau"
local only: { string }? = nil
local i = 1
while i <= #args do
	local a = args[i]
	if a == "--version" then
		version = args[i + 1]
		i += 1
	elseif a == "--out" then
		out = args[i + 1]
		i += 1
	elseif a == "--only" then
		only = string.split(string.lower(args[i + 1]), ",")
		i += 1
	else
		dir = a
	end
	i += 1
end
if not dir or not fs.isDir(dir) then
	print("fontcmap: give the folder with Roblox's fonts (content/fonts)")
	process.exit(2)
end
local folder = dir :: string

local function u16(s: string, at: number): number
	return (string.unpack(">I2", s, at + 1))
end
local function i16(s: string, at: number): number
	return (string.unpack(">i2", s, at + 1))
end
local function u32(s: string, at: number): number
	return (string.unpack(">I4", s, at + 1))
end

-- The offsets of the fonts in a file (a collection holds several).
local function fontOffsets(data: string): { number }
	if string.sub(data, 1, 4) == "ttcf" then
		local n = u32(data, 8)
		local list = {}
		for k = 0, n - 1 do
			table.insert(list, u32(data, 12 + 4 * k))
		end
		return list
	end
	return { 0 }
end

local function cmapOffset(data: string, base: number): number?
	local numTables = u16(data, base + 4)
	for k = 0, numTables - 1 do
		local rec = base + 12 + 16 * k
		if string.sub(data, rec + 1, rec + 4) == "cmap" then
			return u32(data, rec + 8)
		end
	end
	return nil
end

-- Adds the code points a subtable maps to a glyph other than 0 (.notdef) to `set`.
local function readSubtable(data: string, at: number, set: { [number]: boolean })
	local format = u16(data, at)
	if format == 4 then
		local segX2 = u16(data, at + 6)
		local seg = segX2 // 2
		local ends = at + 14
		local starts = ends + segX2 + 2
		local deltas = starts + segX2
		local ranges = deltas + segX2
		for k = 0, seg - 1 do
			local e = u16(data, ends + 2 * k)
			local st = u16(data, starts + 2 * k)
			local delta = i16(data, deltas + 2 * k)
			local rangeAt = ranges + 2 * k
			local rangeOffset = u16(data, rangeAt)
			if st <= e and not (st == 0xFFFF and e == 0xFFFF) then
				for c = st, e do
					local glyph: number
					if rangeOffset == 0 then
						glyph = (c + delta) % 65536
					else
						local g = u16(data, rangeAt + rangeOffset + 2 * (c - st))
						glyph = if g == 0 then 0 else (g + delta) % 65536
					end
					if glyph ~= 0 then
						set[c] = true
					end
				end
			end
		end
	elseif format == 12 or format == 13 then
		local groups = u32(data, at + 12)
		for k = 0, groups - 1 do
			local g = at + 16 + 12 * k
			local st, e, glyph = u32(data, g), u32(data, g + 4), u32(data, g + 8)
			for c = st, e do
				if format == 13 then
					if glyph ~= 0 then
						set[c] = true
					end
				elseif glyph + (c - st) ~= 0 then
					set[c] = true
				end
			end
		end
	elseif format == 0 then
		for c = 0, 255 do
			if string.byte(data, at + 6 + c + 1) ~= 0 then
				set[c] = true
			end
		end
	end
end

-- Every Unicode code point the font file maps (the union of its Unicode subtables).
local function codePoints(data: string): { [number]: boolean }
	local set: { [number]: boolean } = {}
	for _, base in fontOffsets(data) do
		local cmap = cmapOffset(data, base)
		if cmap then
			local n = u16(data, cmap + 2)
			for k = 0, n - 1 do
				local rec = cmap + 4 + 8 * k
				local platform, encoding = u16(data, rec), u16(data, rec + 2)
				local unicode = platform == 0 or (platform == 3 and (encoding == 1 or encoding == 10))
				if unicode then
					readSubtable(data, cmap + u32(data, rec + 4), set)
				end
			end
		end
	end
	return set
end

local function ranges(set: { [number]: boolean }): string
	local list = {}
	for c in set do
		table.insert(list, c)
	end
	table.sort(list)
	local parts = {}
	local k = 1
	while k <= #list do
		local first = list[k]
		local last = first
		while k < #list and list[k + 1] == last + 1 do
			k += 1
			last = list[k]
		end
		table.insert(parts, if first == last then string.format("%X", first) else string.format("%X-%X", first, last))
		k += 1
	end
	return table.concat(parts, " ")
end

local names = {}
local function walk(path: string, rel: string)
	for _, name in fs.readDir(path) do
		local full = `{path}/{name}`
		local relName = if rel == "" then name else `{rel}/{name}`
		if fs.isDir(full) then
			walk(full, relName)
		else
			local ext = string.lower(string.match(name, "%.(%w+)$") or "")
			local wanted = only == nil
			for _, part in only or {} do
				if string.find(string.lower(relName), part, 1, true) then
					wanted = true
				end
			end
			if (ext == "ttf" or ext == "otf" or ext == "ttc") and wanted then
				table.insert(names, relName)
			elseif ext == "ttf" or ext == "otf" or ext == "ttc" then
				print(`{relName}: not read (--only)`)
			end
		end
	end
end
walk(folder, "")
table.sort(names)

local lines = {
	"--!strict",
	"-- Generated by tools/fontcmap.luau from Roblox's content/fonts: the Unicode code points each font file draws (hex",
	"-- ranges; everything else shows Roblox's missing-glyph sign). Do not edit; run the tool again after a Roblox update.",
	"return {",
	`\tversion = "{version}",`,
	"\tfonts = {",
}
for _, name in names do
	local data = fs.readFile(`{folder}/{name}`)
	local ok, set = pcall(codePoints, data)
	if ok then
		table.insert(lines, `\t\t["{name}"] = "{ranges(set)}",`)
		print(`{name}: done`)
	else
		print(`{name}: skipped ({set})`)
	end
end
table.insert(lines, "\t},")
table.insert(lines, "}")
fs.writeFile(out, table.concat(lines, "\n") .. "\n")
print(`fontcmap: {#names} font files -> {out}`)
