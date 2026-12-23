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
		duel_arm = spec("body", "cast", { 2, 0, 0, 0 }), -- embers running down the left arm, the fist catching fire
		duel_point = spec("core", "impact", { 3, 2, 1, 0 }), -- YOU: the gauntlet, a lump of fire thrown from the hand, bursting on the enemy
		duel_line = spec("body", "impact", { 1, 2, 0, 0 }), -- two blades of ember crossed over the challenged one's head, dust off his feet
		duel_circle = spec("body", "impact", { 0, 4, 0, 1 }), -- HERE: the circle catches where it struck and closes, following the Warrior
		duel_rim = spec("trail", "impact", { 7, 0, 0, 0 }), -- flames evenly along the circle, leaping up at both HEREs, dying to embers
	},
}

return fx
