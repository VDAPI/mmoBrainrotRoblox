--!strict
-- The class scene of the character creator (audit start-R01 "kreator", P1 and P9; owner 2026-12-15): what tells the
-- four classes apart at a glance. Data only, no balance: the bars are a plain-words comparison (1-5) for a new player,
-- never read by combat.
--   bars      damage / survival / difficulty, 1..5 (the three bars under the preview)
--   backdrop  the tint behind the figure (the class's colour, darkened by the scene)
--   look      the class's starting look over Data/ClassLooks.DEFAULT_LOOK (free choices only; tests/classintro.spec):
--             the first preview already looks like a hero of that class, the picker's "Default" brings it back
--   woman     the same class as a woman (owner 2026-12-25: the switch)
-- The figure holds the class's real starting weapon (Data/Items.startingGear) and "Show attack" plays its real first
-- skill (Logic/Skills.startingSkill) with the skill's own motion and effect, so nothing here repeats them.

local Types = require("../Types")

export type Bars = { damage: number, survival: number, difficulty: number }

export type Intro = {
	bars: Bars,
	backdrop: string, -- hex
	look: { [string]: string },
	woman: { [string]: string }, -- a woman's face, hairstyle and brows; the rest of `look` is hers too
}

local BAR_MAX = 5

local intros: { [Types.ClassId]: Intro } = {
	Warrior = {
		bars = { damage = 3, survival = 5, difficulty = 1 },
		backdrop = "#7A2E22",
		look = {
			face = "face_stern",
			skin = "skin_4",
			hair = "hair_warrior",
			hairColor = "hc_brown",
			beard = "beard_short",
			eyes = "ec_darkbrown",
			body = "10,8,4,-4,4,14,0", -- the "heroic" silhouette (Data/BodyLooks.presets)
		},
		woman = { face = "face_k_vera", hair = "hair_k_sidebraid", brows = "brows_k2" },
	},
	Hunter = {
		bars = { damage = 4, survival = 2, difficulty = 2 },
		backdrop = "#2B5A31",
		look = {
			face = "face_sharp",
			skin = "skin_5",
			hair = "hair_ponytail",
			hairColor = "hc_chestnut",
			beard = "beard_stubble",
			eyes = "ec_green",
			body = "16,-3,-3,-4,0,8,4", -- "tall"
		},
		woman = { face = "face_k_runa", hair = "hair_k_highpony", brows = "brows_k3" },
	},
	Mage = {
		bars = { damage = 5, survival = 1, difficulty = 3 },
		backdrop = "#23426E",
		look = {
			face = "face_young",
			skin = "skin_2",
			hair = "hair_long",
			hairColor = "hc_black",
			beard = "beard_none",
			eyes = "ec_blue",
			body = "3,-10,-8,0,-8,6,12", -- "slim"
		},
		woman = { face = "face_k_mila", hair = "hair_k_waves", brows = "brows_k1" },
	},
	Cleric = {
		bars = { damage = 2, survival = 4, difficulty = 2 },
		backdrop = "#6E5A22",
		look = {
			face = "face_calm",
			skin = "skin_3",
			hair = "hair_short",
			hairColor = "hc_blond",
			beard = "beard_none",
			eyes = "ec_hazel",
			body = "0,12,8,0,8,0,0", -- "broad"
		},
		woman = { face = "face_k_sana", hair = "hair_k_chignon", brows = "brows_k4" },
	},
}

local ClassIntro = {}

ClassIntro.BAR_MAX = BAR_MAX
ClassIntro.BARS = table.freeze({ "damage", "survival", "difficulty" })

function ClassIntro.get(classId: string): Intro?
	return intros[classId :: Types.ClassId]
end

return table.freeze(ClassIntro)
