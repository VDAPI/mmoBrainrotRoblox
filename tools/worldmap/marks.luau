--!strict
-- The marks of the painted world map as the game places them (Logic/WorldAtlas), for tools/worldmap/preview.py:
--   lune run tools/worldmap/marks.luau <views.json> <out.json> [pl|en]
-- views.json: [{ "scale", "x", "z", "w", "h", "level", "all": bool, "found": ["meadows:*", ...] }]

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local AreaAdvice = require("../../src/shared/Logic/AreaAdvice")
local LevelBand = require("../../src/shared/Logic/LevelBand")
local MapMarkers = require("../../src/shared/Logic/MapMarkers")
local UiPalette = require("../../src/shared/Data/UiPalette")
local WorldAtlas = require("../../src/shared/Logic/WorldAtlas")
local pl = require("../../src/shared/Data/Localization/pl") :: any
local en = require("../../src/shared/Data/Localization/en") :: any

local words = if process.args[3] == "en" then en else pl
local results = {}
for _, view in serde.decode("json", fs.readFile(process.args[1])) do
	local marks = {}
	for _, mark in WorldAtlas.marks() do
		local known = view.all or not mark.secret
		for _, id in view.found or {} do
			known = known or mark.map == id or mark.key == id
		end
		if known then
			table.insert(marks, mark)
		end
	end
	local function nameOf(mark: WorldAtlas.Mark): (string, string?)
		local name = words[mark.nameKey] or mark.nameKey
		local lv = mark.lv
		if mark.kind == "city" then
			return string.upper(words["worldmap.city"] or "Miasto"), nil
		elseif
			lv and (mark.kind == "land" or mark.kind == "area" or mark.kind == "boss" or mark.kind == "worldboss")
		then
			local levels = if lv[1] == lv[2] then `{lv[1]} lvl` else `{lv[1]}–{lv[2]} lvl`
			local party = mark.party
			if party then
				local text = string.gsub(words["worldmap.place.party"], "{min}", tostring(party.min))
				levels ..= " · " .. string.gsub(text, "{max}", tostring(party.max))
			end
			return name, levels
		end
		return name, nil
	end
	local shown = {}
	-- the player and the quest's target keep their room
	local taken = {}
	for _, key in { "you", "quest" } do
		local at = (view.extra or {})[key]
		if at then
			local x, y = (at[1] - view.x) * view.scale + view.w / 2, (at[2] - view.z) * view.scale + view.h / 2
			table.insert(taken, { x0 = x - 18, y0 = y - 20, x1 = x + 18, y1 = y + 20 })
		end
	end
	for _, line in (view.extra or {}).route or {} do
		for i = 1, #line - 1 do
			local a, b = line[i], line[i + 1]
			local n = math.max(1, math.ceil(math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2) * view.scale / 10))
			for k = 0, n do
				local x = (a[1] + (b[1] - a[1]) * k / n - view.x) * view.scale + view.w / 2
				local y = (a[2] + (b[2] - a[2]) * k / n - view.z) * view.scale + view.h / 2
				table.insert(taken, { x0 = x - 4, y0 = y - 4, x1 = x + 4, y1 = y + 4 })
			end
		end
	end
	for _, entry in WorldAtlas.layout(marks, view, nameOf, taken) do
		local mark = entry.mark
		local category = MapMarkers.byId[mark.category or ""]
		local lv = mark.lv
		table.insert(shown, {
			key = mark.key,
			kind = mark.kind,
			x = entry.x,
			y = entry.y,
			icon = entry.icon,
			label = entry.label,
			name = (nameOf(mark)),
			sub = select(2, nameOf(mark)),
			party = mark.party ~= nil,
			more = if entry.more then #entry.more else 0,
			art = mark.art,
			shape = category and category.shape,
			color = category and (UiPalette.map :: any)[category.color],
			band = if lv then LevelBand.of(math.clamp(view.level, lv[1], lv[2]), view.level) else nil,
			good = if mark.kind == "area" and lv and not mark.party then AreaAdvice.fits(lv, view.level) else nil,
			rect = mark.rect,
		})
	end
	table.insert(results, { view = view, tier = WorldAtlas.tierAt(view.scale), shown = shown })
end
fs.writeFile(process.args[2], serde.encode("json", results))
