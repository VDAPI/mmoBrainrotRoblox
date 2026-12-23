--!strict
-- 2026-12-23 (miasto-plynnosc): the static load of the city of Vaelthorn (tools/TownCells), no Studio.
--   lune run tools/town_perf.luau           eight points at graphics level low (phones) and high, the city's sums
--   lune run tools/town_perf.luau co        plus what costs most, by kind and by model
-- Columns: części = every BasePart a client holds (also invisible), siatki = drawn model meshes, różne = different
-- meshes among them, trójkąty = the measured models' full detail (`?` = models without a measured GLB), światła =
-- PointLights in range (Config.Graphics.levels[*].lights shine at once), cień = parts and meshes that cast a shadow
-- (level low has shadows off), kolizje = colliding parts, niewid. = invisible parts.

local process = require("@lune/process")

local TownCells = require("./TownCells")

local detail = table.find(process.args, "co") ~= nil

local function pad(text: any, width: number): string
	local s = tostring(text)
	return string.rep(" ", math.max(0, width - (utf8.len(s) or #s))) .. s
end

local function row(name: string, s: TownCells.Sum)
	print(table.concat({
		name .. string.rep(" ", math.max(0, 34 - (utf8.len(name) or #name))),
		pad(s.parts, 7),
		pad(s.meshes, 7),
		pad(s.kinds, 6),
		pad(s.tris, 9),
		pad(s.unknown, 6),
		pad(s.lights, 8),
		pad(s.shadows, 7),
		pad(s.collide, 8),
		pad(s.invisible, 8),
	}, " "))
end

local items = TownCells.items()
for _, quality in { "low", "high" } do
	row(`{quality}:  części siatki różne trójkąty ? światła cień kolizje niewid.`, TownCells.sum({}))
	for _, p in TownCells.POINTS do
		row(`{p.name} ({math.floor(p.x)}, {math.floor(p.z)})`, TownCells.at(items, p.x, p.z, quality))
	end
end
row("całe miasto", TownCells.sum(items))
row(
	"  zawsze u klienta (Persistent)",
	TownCells.sum(items, function(i)
		return i.lod == "always"
	end)
)

if detail then
	for _, field in { "what", "model" } do
		local groups: { [string]: { any } } = {}
		for _, item in items do
			local key = (item :: any)[field]
			if key then
				key = `{key} [{item.lod}]`
				groups[key] = groups[key] or {}
				table.insert(groups[key], item)
			end
		end
		local rows = {}
		for key, list in groups do
			table.insert(rows, { key = key, n = #list, sum = TownCells.sum(list) })
		end
		table.sort(rows, function(a, b)
			return a.sum.parts * 100 + a.sum.tris > b.sum.parts * 100 + b.sum.tris
		end)
		print(`\nby {field}`)
		for i = 1, math.min(45, #rows) do
			row(`{rows[i].key} x{rows[i].n}`, rows[i].sum)
		end
	end
end
