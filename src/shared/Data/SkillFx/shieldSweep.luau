--!strict
-- Shield Sweep (E00 efekty-Warrior): the shield scoops the ground up like a shovel and throws a steep curtain of earth
-- ahead, knee-high on the right and over the heads on the left. Pieces: client/Vfx/SkillFx/shieldSweep.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#E8C25A",
		sound = "",
		sg = true,
		castFx = { "shieldSweep_dig" },
		impact = { "shieldSweep_rim", "shieldSweep_ramp", "shieldSweep_curtain", "shieldSweep_fall" },
		telegraph = "cone",
		shake = 0.2,
	},
	pieces = {
		shieldSweep_dig = spec("body", "cast", { 1, 0, 0, 0 }), -- dust slides under the low edge of the board
		shieldSweep_rim = spec("core", "impact", { 1, 0, 1, 0 }), -- the board's fittings flash
		shieldSweep_ramp = spec("body", "impact", { 0, 4, 0, 0 }), -- the board's course: a slanting golden ramp climbing to the left
		shieldSweep_curtain = spec("body", "impact", { 5, 0, 0, 0 }), -- the curtain of earth, step by step from the right, higher and higher, golden grit in it
		shieldSweep_fall = spec("trail", "impact", { 1, 0, 0, 0 }), -- a low bank of dust settling where the enemies are thrown
	},
}

return fx
