--!strict
-- Duel (E00 efekty-Warrior): an arena for two is burnt into the ground: one line from the Warrior to the challenged, then
-- the circle round them, at its true size. Pieces: client/Vfx/SkillFx/duel.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#FF6A24",
		sound = "",
		sg = true,
		castFx = { "duel_arm" },
		impact = { "duel_point", "duel_line", "duel_circle", "duel_rim" },
		shake = 0.1,
	},
	pieces = {
		duel_arm = spec("body", "cast", { 1, 0, 0, 0 }), -- embers running down the left arm into the finger
		duel_point = spec("core", "impact", { 2, 1, 1, 0 }), -- YOU: a thin ray from the finger to the enemy's chest
		duel_line = spec("body", "impact", { 2, 2, 0, 0 }), -- the line burnt over the ground from one to the other, sparks at his feet
		duel_circle = spec("body", "impact", { 0, 4, 0, 1 }), -- HERE: the circle catches from two opposite points and closes, following the Warrior
		duel_rim = spec("trail", "impact", { 2, 0, 0, 0 }), -- low flames along the circle, leaping once more at the second HERE, dying
	},
}

return fx
