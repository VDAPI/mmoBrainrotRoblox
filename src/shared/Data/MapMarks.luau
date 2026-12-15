--!strict
-- Own map marks (S25, DESIGN §23): up to Config.Nav.maxMarks per character, saved in `character.mapMarks` as
-- { map, x, z, icon }. No text typed by the player (no chat filter needed). Audit R01 P8 (owner 2026-12-15): each
-- entry is a short name from a fixed list with its own icon ("Cel", "Spotkanie", "Surowce", "Elita", "Skrzynia",
-- "Uwaga"); the id doubles as the name's id, so the server checks one list (Services/MapMarkService) and old saves keep
-- their marks. The name shows on hover and on the mark's card; the card's title is still the nearest NPC or area.
-- The ids stay the S25 icon ids: the silhouettes are keyed by them (Logic/UiArt.mark). Order = the picker's order.

export type Icon = { id: string, glyph: string, color: string, nameKey: string }

local LIST: { Icon } = {
	{ id = "flag", glyph = "🚩", color = "#E8C25A", nameKey = "worldmap.mark.flag" }, -- Cel / Goal
	{ id = "star", glyph = "★", color = "#F2E28A", nameKey = "worldmap.mark.star" }, -- Spotkanie / Meet up
	{ id = "pick", glyph = "⛏", color = "#C9CED6", nameKey = "worldmap.mark.pick" }, -- Surowce / Resources
	{ id = "skull", glyph = "☠", color = "#D8D2E8", nameKey = "worldmap.mark.skull" }, -- Elita / Elite
	{ id = "gold", glyph = "💰", color = "#E8C25A", nameKey = "worldmap.mark.gold" }, -- Skrzynia / Chest
	{ id = "cross", glyph = "×", color = "#E0564A", nameKey = "worldmap.mark.cross" }, -- Uwaga / Danger
}

local byId: { [string]: Icon } = {}
for _, icon in LIST do
	byId[icon.id] = icon
end

return table.freeze({
	list = LIST,
	get = function(id: string): Icon?
		return byId[id]
	end,
})
