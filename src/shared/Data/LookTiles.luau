--!strict
-- Pictures of the look picker's tiles (UI/Components/LookPicker/Tile; docs/zespol/kreator/okno/OKNO.md, "Miniatury").
-- GENERATED: tools/postac/glowa/atlas.py will write this file with the sheets it renders. Until then every table is
-- empty and a tile shows the choice's name.
--
-- A tile is a few pictures laid over each other: `under` of its frame, the choice's own `layers`, `over` of the frame,
-- in this order. Every layer of one frame has the same size (w x h, the whole tile as the camera saw it), so they lie
-- exactly over each other; a tile of another shape shows a part of it (`focus`). The tinted layers are rendered in the
-- grey BAKED, the picked skin or hair colour multiplies them (Logic/LookTileArt.tint).

export type Layer = {
	sheet: string, -- a file of SHEETS; its id is in Data/UiArtSheets ("" or no row = not uploaded)
	x: number, -- the layer's rectangle on the sheet, in pixels
	y: number,
	w: number,
	h: number,
	tint: ("skin" | "hair" | "paint")?, -- which picked colour it takes; nil = its own colours
}

export type Frame = {
	under: { Layer }, -- the head without the choice (skin, the fixed colours, the brows)
	over: { Layer }, -- what lies over the choice (the short hair of the beards)
	focus: number, -- a lower tile: which part of the picture it keeps, 0 = the top, 1 = the bottom
}

export type Tile = { frame: string, layers: { Layer } }

local LookTiles = {}

-- The sheets in use, e.g. { "ui_looks_01.png", "ui_looks_02.png", "ui_looks_03.png" }.
LookTiles.SHEETS = {} :: { string }

-- frame -> its base. Expected frames: "face" (the choice has all three layers itself), "hair", "beard", "brows"
-- (2:1, a strip of the eyes), "body" (three layers itself), "detail", "paint". Example:
--   hair = {
--       under = {
--           { sheet = "ui_looks_01.png", x = 0, y = 0, w = 146, h = 170, tint = "skin" },
--           { sheet = "ui_looks_01.png", x = 146, y = 0, w = 146, h = 170 },
--           { sheet = "ui_looks_01.png", x = 292, y = 0, w = 146, h = 170, tint = "hair" }, -- the brows
--       },
--       over = {},
--       focus = 0.2,
--   },
LookTiles.frames = {} :: { [string]: Frame }

-- The id of a choice (Data/ClassLooks: "face_calm", "hair_mane", "beard_forked", "brows_1", "detail_feather",
-- "paint_rune"; Data/BodyLooks.presets: "body_slim") -> its frame and its own layers. "hair_shaved" and "beard_none"
-- have none: the base is the picture. Example:
--   hair_mane = {
--       frame = "hair",
--       layers = {
--           { sheet = "ui_looks_01.png", x = 438, y = 0, w = 146, h = 170, tint = "hair" },
--           { sheet = "ui_looks_03.png", x = 0, y = 340, w = 146, h = 170 }, -- its rings
--       },
--   },
LookTiles.tiles = {} :: { [string]: Tile }

-- The tabs' pictures (docs/zespol/kreator/okno/ikony/*.svg): "face", "hair", "beard", "extras", "body" -> one layer.
LookTiles.tabs = {} :: { [string]: Layer }

return table.freeze(LookTiles)
