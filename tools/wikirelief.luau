--!strict
-- Relief pictures under the wiki's region maps (2026-12-09): the reshaped regions (Logic/MapRim) end at a free
-- outline, not at the old square, and the game's world map draws them as a relief of the land (Logic/MapRelief). The
-- wiki shows the same picture under its vector layers. Run from the repository root:
--   lune run tools/wikirelief.luau --out <dir> [--size 1024] [--only meadows,ashen]
-- Writes <dir>/<map>.rgba (size x size RGBA bytes, row 0 = north) and <dir>/manifest.json
-- ({ "<map>": { "size": n } }); scripts/map-relief.mjs turns them into wiki/public/img/maps/<map>-relief.webp.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

if not fs.isDir("src/shared") or not fs.isDir("tools/WikiMaps") then
	print("wikirelief: uruchom z katalogu repozytorium (run it from the repository root)")
	process.exit(2)
end

local MapRelief = require("../src/shared/Logic/MapRelief")
local WikiMap = require("./WikiMaps")

local args = process.args
local outDir: string? = nil
local size = WikiMap.RELIEF.size
local only: { string }? = nil
local i = 1
while i <= #args do
	local a = args[i]
	if a == "--out" then
		outDir = args[i + 1]
		i += 1
	elseif a == "--size" then
		size = math.floor(tonumber(args[i + 1]) or size)
		i += 1
	elseif a == "--only" then
		only = {}
		for name in string.gmatch(args[i + 1] or "", "[^,]+") do
			table.insert(only :: { string }, name)
		end
		i += 1
	else
		print(`wikirelief: unknown argument {a}`)
		process.exit(2)
	end
	i += 1
end
if not outDir then
	print("wikirelief: --out <dir> is required")
	process.exit(2)
end
local dir = outDir :: string
if not fs.isDir(dir) then
	fs.writeDir(dir)
end

local manifest = {}
for _, mapId in WikiMap.reliefMaps() do
	if not only or table.find(only, mapId) then
		local started = os.clock()
		local pixels = MapRelief.render(mapId, size)
		if pixels then
			fs.writeFile(`{dir}/{mapId}.rgba`, pixels)
			manifest[mapId] = { size = size }
			print(string.format("%-12s %5d px  %.1f s", mapId, size, os.clock() - started))
		end
	end
end
fs.writeFile(`{dir}/manifest.json`, serde.encode("json", manifest))
