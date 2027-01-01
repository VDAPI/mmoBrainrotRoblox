--!strict
-- How a Blender model of the city is painted (Util/KitAssets.paintNamed, 2026-12-24 after the night tests in the
-- game): the colour of an imported mesh by its name, the tone the engine's materials need, the window panes. Pure.

local KitPaint = {}

-- 2027-01-01 (lagi): a mesh with this word in its name is several meshes of one material joined into one, their shown
-- colours in the vertices (tools/kit/merge_meshes.py): the part itself is white.
KitPaint.MERGED = "zlacz"

-- The colour of the mesh `base` ("<part>" of "<part>__<Material>"). Import 3D names some parts after the GLB's mesh, not
-- its object: the Rynek's planters came in as "ryn_lisc" for "ryn_donicab_lisc" and stood grey. Such a name keeps its
-- first word and its ending, so without an exact entry the shortest one with both answers.
function KitPaint.color(colors: { [string]: string }, base: string): string?
	if string.find(base, KitPaint.MERGED, 1, true) then
		return "#FFFFFF"
	end
	local exact = colors[base]
	if exact then
		return exact
	end
	local head, tail = string.match(base, "^([^_]+_)(.+)$")
	if not head or not tail then
		return nil
	end
	local best: string? = nil
	for name in colors do
		if
			#name > #base
			and string.sub(name, 1, #head) == head
			and string.sub(name, -#tail - 1) == "_" .. tail
			and (best == nil or #name < #best or (#name == #best and name < best))
		then
			best = name
		end
	end
	return if best then colors[best] else nil
end

-- The city's tone: dark wood under the engine's Wood texture turned black at noon, dyed cloth glared.
local WOOD = table.freeze({ Wood = true, WoodPlanks = true }) :: { [string]: boolean }
local WOOD_LIFT = 1.45 -- times the brightness, less for lighter woods
local WOOD_DARK = 0.42 -- the brightness (highest channel) from which wood stays as painted
local CLOTH_SATURATION = 0.72
-- Cool grey stone and iron under the city's blue sky light showed navy (game shots 2026-12-24: the Well of Mist's rock,
-- the coal and tools of the forge's yard): such a grey keeps a third of its blue. Slate roofs stay as painted.
local STONE = table.freeze({
	Slate = true,
	Marble = true,
	Rock = true,
	Basalt = true,
	Concrete = true,
	Cobblestone = true,
	Metal = true,
}) :: { [string]: boolean }
local STONE_GREY = 0.24 -- the most (highest - lowest channel) / highest that still counts as grey
local STONE_BLUE = 0.33
-- Warm lights in Neon: the engine shows a Neon part about 1.6 times brighter, red stays at its top and only green grows,
-- so fires painted #FF9A40 and lanterns #FFB35C burned lemon yellow, day and night (game shots 2026-12-25: 245 245 20).
-- With less green they show the painted orange and amber. Violet, blue and green lights stay. R41 (game shots of the
-- Cathedral): gold glass (red from 0.65) burned lemon too, and embers that were orange already went flat red, so the
-- green never drops below WARM_FLOOR.
local WARM_GREEN = 0.65
local WARM_RED = 0.65 -- the least red of a warm light
local WARM_FLOOR = 0.42
-- R41: leaves, grass and moss under the city's warm grade glared lime (painted #667F47, seen #87AF3F): they lose a part of
-- their colour and a little light. Verdigris copper (blue near its green) is no leaf.
local LEAF = table.freeze({ Grass = true, LeafyGrass = true, SmoothPlastic = true }) :: { [string]: boolean }
local LEAF_SATURATION = 0.68
local LEAF_LIGHT = 0.88

-- The colour (0..1 channels) shown for `r, g, b` on `material`.
function KitPaint.tone(r: number, g: number, b: number, material: string?): (number, number, number)
	if material and WOOD[material] then
		local v = math.max(r, g, b)
		if v < WOOD_DARK then
			local k = 1 + (WOOD_LIFT - 1) * math.min(1, (WOOD_DARK - v) / (WOOD_DARK * 0.4))
			return r * k, g * k, b * k
		end
	elseif material == "Fabric" then
		local grey = 0.3 * r + 0.59 * g + 0.11 * b
		return grey + (r - grey) * CLOTH_SATURATION,
			grey + (g - grey) * CLOTH_SATURATION,
			grey + (b - grey) * CLOTH_SATURATION
	elseif material and STONE[material] and b > r then
		local v = math.max(r, g, b)
		if (v - math.min(r, g, b)) / v <= STONE_GREY then
			local grey = 0.3 * r + 0.59 * g + 0.11 * b
			return grey + (r - grey) * STONE_BLUE, grey + (g - grey) * STONE_BLUE, grey + (b - grey) * STONE_BLUE
		end
	end
	if material and LEAF[material] and g > r and g > b * 1.15 then
		local grey = 0.3 * r + 0.59 * g + 0.11 * b
		return (grey + (r - grey) * LEAF_SATURATION) * LEAF_LIGHT,
			(grey + (g - grey) * LEAF_SATURATION) * LEAF_LIGHT,
			(grey + (b - grey) * LEAF_SATURATION) * LEAF_LIGHT
	end
	if material == "Neon" and r >= WARM_RED and g < 0.9 and r > g and g > b and b <= 0.6 then
		return r, math.min(g, math.max(g * WARM_GREEN, WARM_FLOOR * r)), b
	end
	return r, g, b
end

-- Whether the glowing (Neon) mesh `base` is window glass ("t3f_okna", "dach_okna", "okna_przygaszone"): dark by day,
-- warm at night (TownFxController "pane"). Lanterns, fires and runes keep glowing.
function KitPaint.pane(base: string): boolean
	return string.find(base, "okna", 1, true) ~= nil
end

-- 2026-12-25 (miasto R38): the Cathedral's stained glass: its own colours, but plain glass by day (TownFxController
-- "stained"): as Neon at noon the lancets read as lemon and black stripes.
function KitPaint.stained(base: string): boolean
	return string.find(base, "swiatynia_szklo", 1, true) ~= nil
end

return KitPaint
