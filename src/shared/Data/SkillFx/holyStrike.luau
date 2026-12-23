--!strict
-- Holy Strike (E00 efekty-Cleric): the mace swings up from below into the enemy as into a bell, and the tone itself is
-- seen: rings of light standing in the air. Pieces: client/Vfx/SkillFx/holyStrike.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "holyStrike_kindle" },
		impact = { "holyStrike_clang", "holyStrike_swing", "holyStrike_tone", "holyStrike_torch" },
		size = 0.5,
		sg = true,
	},
	pieces = {
		holyStrike_kindle = spec("body", "cast", { 2, 0, 0, 0 }), -- the mace's head glowing at the bottom of its swing, sparks along the ground
		holyStrike_clang = spec("core", "impact", { 1, 0, 1, 0 }), -- one frame of white where the head meets the enemy
		holyStrike_swing = spec("body", "impact", { 0, 2, 0, 0 }), -- the crescent from the ground up through the enemy
		holyStrike_tone = spec("body", "impact", { 2, 0, 0, 0 }), -- the tone: two rings swelling from the enemy
		holyStrike_torch = spec("trail", "impact", { 2, 0, 0, 0 }), -- sparks thrown up after the blow, the head burning out on high
	},
}

return fx
