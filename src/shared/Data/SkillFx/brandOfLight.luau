--!strict
-- Brand of Light (E00 efekty-Cleric): a red-hot seal falls on the enemy, is pressed in twice and leaves a burning mark.
-- Pieces: client/Vfx/SkillFx/brandOfLight.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "brandOfLight_heat" },
		impact = { "brandOfLight_press", "brandOfLight_mark", "brandOfLight_burn" },
		size = 0.5,
		sg = true,
	},
	pieces = {
		brandOfLight_heat = spec("body", "cast", { 3, 0, 0, 2 }), -- the mace grows hot, the seal lights up over the enemy and falls
		brandOfLight_press = spec("core", "impact", { 6, 0, 1, 0 }), -- two presses: sparks squeezed out all round, steam, dust
		brandOfLight_mark = spec("body", "impact", { 0, 0, 0, 4 }), -- the sun of the seal on his body, twisted by the second press
		brandOfLight_burn = spec("trail", "impact", { 2, 0, 0, 0 }), -- its rim burning on
	},
}

return fx
