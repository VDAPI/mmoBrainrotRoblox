--!strict
-- The class scene of the character creator (audit start-R01 "kreator", P1 and P9; owner 2026-12-15): what tells the
-- four classes apart at a glance. Data only, no balance: the bars are a plain-words comparison (1-5) for a new player,
-- never read by combat.
--   bars      damage / survival / difficulty, 1..5 (the three bars under the preview)
--   backdrop  the tint behind the figure (the class's colour, darkened by the scene)
-- The class's starting look is the first of its ready-made heroes (Data/HeroLooks).
-- The figure holds the class's real starting weapon (Data/Items.startingGear) and "Show attack" plays its real first
-- skill (Logic/Skills.startingSkill) with the skill's own motion and effect, so nothing here repeats them.

local Types = require("../Types")

export type Bars = { damage: number, survival: number, difficulty: number }

export type Intro = {
	bars: Bars,
	backdrop: string, -- hex
}

local BAR_MAX = 5

local intros: { [Types.ClassId]: Intro } = {
	Warrior = {
		bars = { damage = 3, survival = 5, difficulty = 1 },
		backdrop = "#7A2E22",
	},
	Hunter = {
		bars = { damage = 4, survival = 2, difficulty = 2 },
		backdrop = "#2B5A31",
	},
	Mage = {
		bars = { damage = 5, survival = 1, difficulty = 3 },
		backdrop = "#23426E",
	},
	Cleric = {
		bars = { damage = 2, survival = 4, difficulty = 2 },
		backdrop = "#6E5A22",
	},
}

local ClassIntro = {}

ClassIntro.BAR_MAX = BAR_MAX
ClassIntro.BARS = table.freeze({ "damage", "survival", "difficulty" })

function ClassIntro.get(classId: string): Intro?
	return intros[classId :: Types.ClassId]
end

return table.freeze(ClassIntro)
