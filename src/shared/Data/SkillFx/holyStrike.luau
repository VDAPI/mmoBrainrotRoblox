--!strict
-- Holy Strike (E00 efekty-Cleric): the mace swings up from below into the enemy as into a bell, and the tone itself is
-- seen: a bell of light rings out over him once and breaks. Pieces: client/Vfx/SkillFx/holyStrike.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "holyStrike_kindle" },
		impact = { "holyStrike_clang", "holyStrike_swing", "holyStrike_tone", "holyStrike_shards" },
		size = 0.5,
		sg = true,
	},
	pieces = {
		holyStrike_kindle = spec("body", "cast", { 2, 0, 0, 0 }), -- the mace's head glowing at the bottom of its swing, sparks along the ground
		holyStrike_clang = spec("core", "impact", { 1, 0, 1, 0 }), -- one bright frame where the head meets the enemy
		holyStrike_swing = spec("body", "impact", { 0, 2, 0, 0 }), -- the crescent from the ground up through the enemy
		holyStrike_tone = spec("body", "impact", { 1, 6, 0, 1 }), -- a bell of light over the enemy, whole for a blink, breaking in three; the cracked ground
		holyStrike_shards = spec("trail", "impact", { 2, 0, 0, 0 }), -- streaks and pieces of the bell thrown up with the swing, coming down
	},
}

return fx
