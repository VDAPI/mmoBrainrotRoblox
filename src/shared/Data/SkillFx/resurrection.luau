--!strict
-- Resurrection (E00 efekty-Cleric): two arms of light go under the fallen, lift him with the Cleric's own effort and open
-- into a dawn. Pieces: client/Vfx/SkillFx/resurrection.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		impact = { "resurrection_reach", "resurrection_cradle", "resurrection_dawn", "resurrection_warmth" },
		shake = 0.1,
		size = 1.4,
		sg = true,
	},
	pieces = {
		resurrection_reach = spec("body", "impact", { 1, 2, 1, 1 }), -- a stamp, light runs from the hands under the body
		resurrection_cradle = spec("body", "impact", { 2, 4, 0, 0 }), -- the arms scoop him up, strain, dip, throw open
		resurrection_dawn = spec("core", "impact", { 3, 0, 1, 2 }), -- half a sun over the ground behind him
		resurrection_warmth = spec("trail", "impact", { 1, 0, 0, 1 }), -- warm ground, light rising from it
	},
}

return fx
