--!strict
-- The simple starting outfits of every class (owner 2026-12-24: "4-5 simple default outfits for every class; the others
-- are bought"): the class's own outfit (Data/ClassLooks, the first one) and four cuts of it, free for every account, picked in the
-- creator and later in the wardrobe. A cut is that outfit without some of its layers and in its own colours, so it needs
-- no model of its own, only a colour map: tools/postac/starty.py (CUTS there and here say the same).
--   id        its body B look (Data/OutfitsB.outfits; the cuts are added there from this table)
--   cosmetic  its Data/Cosmetics id, nil for the class's own outfit
--   off       the pieces not worn (`lb_<base>_<piece>`)
--   cloth     the colour of its main cloth: the tint of its map (Util/BodyB.dye) until the player wears a dye
-- Names: Locale "look.outfit.<id>". The creator's tiles are flat pictures (tools/postac/kafle_startowe.py).

local Types = require("../Types")

export type Starter = {
	id: string,
	cosmetic: string?,
	base: string,
	off: { string },
	cloth: string?,
}
-- a Data/LookTiles layer in its own colours (`tint` stays nil)
export type Picture = { sheet: string, x: number, y: number, w: number, h: number, tint: ("skin" | "hair" | "paint")? }

local function own(base: string): Starter
	return { id = base, base = base, off = {} }
end

local function cut(base: string, name: string, cloth: string, off: { string }): Starter
	return { id = `{base}_{name}`, cosmetic = `outfit_start_{name}`, base = base, off = off, cloth = cloth }
end

local starters: { [Types.ClassId]: { Starter } } = {
	Warrior = {
		own("baza_wojownik"),
		cut("baza_wojownik", "zbrojny", "#46566E", { "peleryna" }),
		cut("baza_wojownik", "pikinier", "#98783E", { "peleryna", "naramiennik" }),
		cut("baza_wojownik", "goniec", "#384860", { "naramiennik", "napiersnik" }),
		cut("baza_wojownik", "czeladnik", "#7E3330", { "peleryna", "napiersnik" }),
	},
	Mage = {
		own("baza_mag"),
		cut("baza_mag", "zielarz", "#2F5C4A", { "szarfa", "szarfakoniec" }),
		cut("baza_mag", "skryba", "#3A4B68", { "kolnierz" }),
		cut("baza_mag", "zak", "#8A6A42", { "kolnierz" }),
		cut("baza_mag", "wrozbita", "#4A3E60", {}),
	},
	Hunter = {
		own("baza_lowca"),
		cut("baza_lowca", "lucznik", "#4C6040", { "peleryna" }),
		cut("baza_lowca", "traper", "#8E4634", { "peleryna" }),
		cut("baza_lowca", "lesnik", "#A07A38", {}),
		cut("baza_lowca", "zwiadowca", "#465868", {}),
	},
	Cleric = {
		own("baza_kaplan"),
		cut("baza_kaplan", "braciszek", "#80644A", { "stula" }),
		cut("baza_kaplan", "akolita", "#CFC5AC", {}),
		cut("baza_kaplan", "uzdrowiciel", "#7C9A80", {}),
		cut("baza_kaplan", "zakonnik", "#3E4A60", { "stula" }),
	},
}

local StarterOutfits = {}

-- The tiles' sheets: two classes a sheet, a row each, their outfits in order from the left.
StarterOutfits.SHEETS = table.freeze({ "ui_starters_01.png", "ui_starters_02.png" }) :: { string }
-- the same cells with a woman in them (owner 2026-12-25)
StarterOutfits.WOMEN_SHEETS = table.freeze({ "ui_starters_k_01.png", "ui_starters_k_02.png" }) :: { string }
StarterOutfits.ROWS = table.freeze({ "Warrior", "Mage", "Hunter", "Cleric" }) :: { string }
StarterOutfits.CELL = table.freeze({ w = 204, h = 480 })
-- The picture of the creator's "Outfit" tab, under the first sheet's rows (docs/zespol/kreator/okno/ikony/stroj.svg).
StarterOutfits.TAB = table.freeze({ sheet = "ui_starters_01.png", x = 0, y = 960, w = 64, h = 64 }) :: Picture

local byId: { [string]: Starter } = {}
local pictures: { [string]: Picture } = {}
local womenPictures: { [string]: Picture } = {}
for i, classId in StarterOutfits.ROWS do
	for n, entry in starters[classId :: Types.ClassId] do
		byId[entry.id] = entry
		for sheets, list in { [StarterOutfits.SHEETS] = pictures, [StarterOutfits.WOMEN_SHEETS] = womenPictures } do
			list[entry.id] = {
				sheet = sheets[(i - 1) // 2 + 1],
				x = (n - 1) * StarterOutfits.CELL.w,
				y = (i - 1) % 2 * StarterOutfits.CELL.h,
				w = StarterOutfits.CELL.w,
				h = StarterOutfits.CELL.h,
			}
		end
	end
end

function StarterOutfits.of(classId: string): { Starter }
	return starters[classId :: Types.ClassId] or {}
end

function StarterOutfits.get(id: string?): Starter?
	return if id then byId[id] else nil
end

-- The starter of the class that is the cosmetic `cosmetic` (nil: the class's own outfit); nil for any other outfit.
function StarterOutfits.byCosmetic(classId: string, cosmetic: string?): Starter?
	for _, entry in StarterOutfits.of(classId) do
		if entry.cosmetic == cosmetic then
			return entry
		end
	end
	return nil
end

-- An outfit's cell on its sheet, on a man or a woman ("f"); its own colours, so no layer of it is tinted.
function StarterOutfits.picture(id: string, sex: string?): Picture?
	return (if sex == "f" then womenPictures else pictures)[id]
end

return table.freeze(StarterOutfits)
