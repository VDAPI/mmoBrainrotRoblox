--!strict
-- The painted picture of the one world for the map window (owner 2026-12-25: "mapa to takie powklejane lokacje"):
-- where it lies and its uploaded images. The only place with the frame: change it here together with the pictures
-- (tools/worldmap/paint.py reads it from here). World studs, `x` / `z` = the west and north edge.
--   overview  the whole frame in one image, under everything at every zoom
--   tiles     COLUMNS x ROWS squares of TILE studs, row by row from the north-west: shown from the middle zoom on,
--             only those the view touches (Logic/WorldMapView.tiles)
--   city      one sharper square over the city, for the closest zooms
-- An empty id = not uploaded: without `overview` the window draws the world from its data (UI/Screens/WorldMap/World).

export type Tile = { id: string, x: number, z: number, w: number, h: number }

local FRAME = { x = -3446, z = -5890, w = 8192, h = 10240 }
local TILE = 2048
local COLUMNS, ROWS = 4, 5

local OVERVIEW = ""
-- stylua: ignore
local TILES = {
	"", "", "", "",
	"", "", "", "",
	"", "", "", "",
	"", "", "", "",
	"", "", "", "",
}
local CITY: Tile = { id = "", x = -700, z = -700, w = 1536, h = 1536 }

local tiles: { Tile } = {}
for i, id in TILES do
	local column, row = (i - 1) % COLUMNS, (i - 1) // COLUMNS
	table.insert(tiles, { id = id, x = FRAME.x + column * TILE, z = FRAME.z + row * TILE, w = TILE, h = TILE })
end

return table.freeze({
	FRAME = table.freeze(FRAME),
	TILE = TILE,
	COLUMNS = COLUMNS,
	ROWS = ROWS,
	overview = OVERVIEW,
	tiles = tiles,
	city = CITY,
})
