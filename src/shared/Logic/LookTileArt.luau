--!strict
-- The pictures of the look picker's tiles (Data/LookTiles, the starting outfits of Data/StarterOutfits): which layers a choice has, the part of them a tile of
-- another shape shows and the colour each layer is multiplied by (docs/zespol/kreator/okno/OKNO.md, "Miniatury").
-- Colours are three numbers 0..1, pure (UI/Components/LookPicker/Tile makes a Color3 of them).

local StarterOutfits = require("../Data/StarterOutfits")
local LookTiles = require("../Data/LookTiles")
local LookTilesK = require("../Data/LookTilesK")

local LookTileArt = {}

export type Layer = LookTiles.Layer
export type Rgb = { number }

-- The grey the tinted layers are rendered in (#DCDCDC), so their light parts are not clipped.
LookTileArt.BAKED = 0xDC / 0xFF
-- The strands' own greys lie over the hair colour in the model and dull it; a product cannot, so the tint is dulled.
LookTileArt.HAIR_SHARE = 0.72
LookTileArt.HAIR_GREY = table.freeze({ 0.57, 0.57, 0.6 })

-- Every layer of a choice from the bottom up, on a man or a woman (`sex` = "f"), nil while the atlas has no picture of it.
function LookTileArt.layers(id: string, sex: string?, data: any?): ({ Layer }?, number)
	local starter = if data then nil else StarterOutfits.picture(id, sex)
	if starter then
		return { starter }, 0
	end
	local source: any = data or if sex == "f" then LookTilesK else LookTiles
	local tile = source.tiles[id]
	local frame = tile and source.frames[tile.frame]
	if not tile or not frame then
		return nil, 0
	end
	local out: { Layer } = {}
	for _, list in { frame.under, tile.layers, frame.over } do
		for _, layer in list do
			table.insert(out, layer)
		end
	end
	return if #out > 0 then out else nil, frame.focus
end

-- The part of a layer that fills a tile `w` x `h` without stretching: x, y, w, h on its sheet. A wider tile loses the
-- picture's top and bottom (`focus`: 0 keeps the top, 1 the bottom), a narrower one its sides.
function LookTileArt.crop(layer: Layer, w: number, h: number, focus: number): (number, number, number, number)
	local shape = w / math.max(h, 1)
	if shape >= layer.w / layer.h then
		local high = layer.w / shape
		return layer.x, layer.y + (layer.h - high) * focus, layer.w, high
	end
	local wide = layer.h * shape
	return layer.x + (layer.w - wide) / 2, layer.y, wide, layer.h
end

-- What a layer is multiplied by for the picked colour.
function LookTileArt.tint(kind: string?, color: Rgb): Rgb
	if kind == nil then
		return { 1, 1, 1 }
	end
	local out: Rgb = {}
	for i = 1, 3 do
		local baked = color[i] / LookTileArt.BAKED
		if kind == "hair" then
			baked = LookTileArt.HAIR_SHARE * baked + (1 - LookTileArt.HAIR_SHARE) * LookTileArt.HAIR_GREY[i]
		end
		out[i] = math.min(1, baked)
	end
	return out
end

return table.freeze(LookTileArt)
