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
		shieldSweep_dig = spec("body", "cast", { 2, 0, 0, 0 }), -- the board's edge flashes gold as it drops, earth rolls up before it
		shieldSweep_rim = spec("core", "impact", { 1, 0, 1, 0 }), -- the board's fittings flash
		shieldSweep_ramp = spec("body", "impact", { 0, 4, 0, 1 }), -- the board's course over the whole cone: a slanting golden ramp climbing to the left
		shieldSweep_curtain = spec("body", "impact", { 5, 0, 0, 0 }), -- the curtain of earth right behind it, higher and higher to the left, clods and golden grit in it
		shieldSweep_fall = spec("trail", "impact", { 2, 0, 0, 1 }), -- grass mown off, the ground laid flat along the arc, a low bank of dust
	},
}

return fx
