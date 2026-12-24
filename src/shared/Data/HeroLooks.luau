--!strict
-- Ready-made heroes of the character creator (owner 2026-12-24: "a few characters to choose from for every class, 4-5"):
-- five looks per class, each a person of their own. The first one is the class's starting look. A pick fills the whole
-- look and everything stays the player's to change. Free choices only (tests/herolooks.spec); what a look leaves out is
-- Data/ClassLooks.DEFAULT_LOOK. Names: Locale "look.hero.<id>".
-- The tiles are flat pictures, never 3D: tools/postac/glowa/bohaterowie.py renders them from this very table in the
-- class's own clothes. A changed look needs its sheet rendered and uploaded again.

local Types = require("../Types")

export type HeroLook = { id: string, look: { [string]: string } }
-- a Data/LookTiles layer in its own colours (`tint` stays nil)
export type Picture = { sheet: string, x: number, y: number, w: number, h: number, tint: ("skin" | "hair" | "paint")? }

local function hero(id: string, look: { [string]: string }): HeroLook
	return { id = id, look = look }
end

local heroes: { [Types.ClassId]: { HeroLook } } = {
	Warrior = {
		hero("hero_warrior_1", {
			face = "face_stern",
			skin = "skin_4",
			hair = "hair_warrior",
			hairColor = "hc_brown",
			brows = "brows_2",
			beard = "beard_short",
			eyes = "ec_darkbrown",
			body = "10,8,4,-4,4,14,0", -- "heroic" (Data/BodyLooks.presets)
		}),
		hero("hero_warrior_2", {
			face = "face_scarred",
			skin = "skin_2",
			hair = "hair_braid",
			hairColor = "hc_blond",
			brows = "brows_1",
			eyes = "ec_ice",
			paint = "paint_band",
			paintColor = "pc_woad",
			body = "16,-3,-3,-4,0,8,4", -- "tall"
		}),
		hero("hero_warrior_3", {
			face = "face_bearded",
			skin = "skin_3",
			hair = "hair_shaved",
			hairColor = "hc_red",
			brows = "brows_6",
			beard = "beard_bushy",
			eyes = "ec_blue",
			body = "0,12,8,0,8,0,0", -- "broad"
		}),
		hero("hero_warrior_4", {
			face = "face_calm",
			skin = "skin_9",
			hair = "hair_slicked",
			hairColor = "hc_black",
			brows = "brows_1",
			beard = "beard_short",
			eyes = "ec_amber",
			paint = "paint_stripes",
			paintColor = "pc_white",
			body = "10,8,4,-4,4,14,0",
		}),
		hero("hero_warrior_5", {
			face = "face_sharp",
			skin = "skin_1",
			hair = "hair_bob",
			hairColor = "hc_chestnut",
			brows = "brows_3",
			eyes = "ec_green",
			detail = "detail_headband",
			body = "0,12,8,0,8,0,0",
		}),
	},
	Hunter = {
		hero("hero_hunter_1", {
			face = "face_calm",
			skin = "skin_5",
			hair = "hair_ponytail",
			hairColor = "hc_chestnut",
			brows = "brows_1",
			beard = "beard_stubble",
			eyes = "ec_green",
			body = "16,-3,-3,-4,0,8,4",
		}),
		hero("hero_hunter_2", {
			face = "face_young",
			skin = "skin_2",
			hair = "hair_twinbraids",
			hairColor = "hc_paleblond",
			brows = "brows_5",
			eyes = "ec_blue",
			detail = "detail_headband",
			body = "3,-10,-8,0,-8,6,12", -- "slim"
		}),
		hero("hero_hunter_3", {
			face = "face_bearded",
			skin = "skin_3",
			hair = "hair_mane",
			hairColor = "hc_grey",
			brows = "brows_6",
			beard = "beard_full",
			eyes = "ec_grey",
			body = "-14,10,12,4,8,0,0", -- "stocky"
		}),
		hero("hero_hunter_4", {
			face = "face_stern",
			skin = "skin_10",
			hair = "hair_curls",
			hairColor = "hc_black",
			brows = "brows_2",
			beard = "beard_goatee",
			eyes = "ec_darkbrown",
			paint = "paint_cheeks",
			paintColor = "pc_ochre",
			body = "0,0,0,0,0,0,0",
		}),
		hero("hero_hunter_5", {
			face = "face_sharp",
			skin = "skin_6",
			hair = "hair_sidetail",
			hairColor = "hc_black",
			brows = "brows_3",
			eyes = "ec_amber",
			paint = "paint_stripes",
			paintColor = "pc_moss",
			body = "16,-3,-3,-4,0,8,4",
		}),
	},
	Mage = {
		hero("hero_mage_1", {
			face = "face_calm",
			skin = "skin_2",
			hair = "hair_charmer",
			hairColor = "hc_black",
			brows = "brows_1",
			eyes = "ec_blue",
			body = "3,-10,-8,0,-8,6,12",
		}),
		hero("hero_mage_2", {
			face = "face_weary",
			skin = "skin_3",
			hair = "hair_long",
			hairColor = "hc_white",
			brows = "brows_4",
			beard = "beard_long",
			eyes = "ec_ice",
			body = "3,-10,-8,0,-8,6,12",
		}),
		hero("hero_mage_3", {
			face = "face_sharp",
			skin = "skin_8",
			hair = "hair_mane",
			hairColor = "hc_black",
			brows = "brows_3",
			eyes = "ec_amber",
			paint = "paint_cheeks",
			paintColor = "pc_white",
			body = "16,-3,-3,-4,0,8,4",
		}),
		hero("hero_mage_4", {
			face = "face_stern",
			skin = "skin_11",
			hair = "hair_slicked",
			hairColor = "hc_dark",
			brows = "brows_2",
			beard = "beard_vandyke",
			eyes = "ec_hazel",
			body = "-14,10,12,4,8,0,0",
		}),
		hero("hero_mage_5", {
			face = "face_young",
			skin = "skin_4",
			hair = "hair_sidetail",
			hairColor = "hc_red",
			brows = "brows_3",
			eyes = "ec_green",
			body = "0,0,0,0,0,0,0",
		}),
	},
	Cleric = {
		hero("hero_cleric_1", {
			face = "face_calm",
			skin = "skin_3",
			hair = "hair_short",
			hairColor = "hc_blond",
			brows = "brows_1",
			eyes = "ec_hazel",
			body = "0,0,0,0,0,0,0",
		}),
		hero("hero_cleric_2", {
			face = "face_young",
			skin = "skin_5",
			hair = "hair_long",
			hairColor = "hc_chestnut",
			brows = "brows_5",
			eyes = "ec_brown",
			body = "3,-10,-8,0,-8,6,12",
		}),
		hero("hero_cleric_3", {
			face = "face_weary",
			skin = "skin_2",
			hair = "hair_shaved",
			hairColor = "hc_grey",
			brows = "brows_4",
			beard = "beard_full",
			eyes = "ec_grey",
			body = "-14,10,12,4,8,0,0",
		}),
		hero("hero_cleric_4", {
			face = "face_stern",
			skin = "skin_9",
			hair = "hair_fringe",
			hairColor = "hc_black",
			brows = "brows_2",
			beard = "beard_moustache",
			eyes = "ec_darkbrown",
			body = "10,8,4,-4,4,14,0",
		}),
		hero("hero_cleric_5", {
			face = "face_sharp",
			skin = "skin_1",
			hair = "hair_bun",
			hairColor = "hc_white",
			brows = "brows_3",
			eyes = "ec_ice",
			body = "16,-3,-3,-4,0,8,4",
		}),
	},
}

local HeroLooks = {}

-- The tiles' sheets: two classes a sheet, a row each, their heroes in order from the left.
HeroLooks.SHEETS = table.freeze({ "ui_heroes_01.png", "ui_heroes_02.png" }) :: { string }
HeroLooks.ROWS = table.freeze({ "Warrior", "Mage", "Hunter", "Cleric" }) :: { string }
HeroLooks.CELL = table.freeze({ w = 204, h = 480 })
-- The picture of the creator's "Hero" tab, under the first sheet's rows (docs/zespol/kreator/okno/ikony/postac.svg).
HeroLooks.TAB = table.freeze({ sheet = "ui_heroes_01.png", x = 0, y = 960, w = 64, h = 64 }) :: Picture

local pictures: { [string]: Picture } = {}
for i, classId in HeroLooks.ROWS do
	for n, entry in heroes[classId :: Types.ClassId] do
		pictures[entry.id] = {
			sheet = HeroLooks.SHEETS[(i - 1) // 2 + 1],
			x = (n - 1) * HeroLooks.CELL.w,
			y = (i - 1) % 2 * HeroLooks.CELL.h,
			w = HeroLooks.CELL.w,
			h = HeroLooks.CELL.h,
		}
	end
end

function HeroLooks.of(classId: string): { HeroLook }
	return heroes[classId :: Types.ClassId] or {}
end

-- A hero's cell on its sheet; its own colours, so no layer of it is tinted.
function HeroLooks.picture(id: string): Picture?
	return pictures[id]
end

return table.freeze(HeroLooks)
