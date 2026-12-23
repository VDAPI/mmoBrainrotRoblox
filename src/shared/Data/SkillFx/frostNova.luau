--!strict
-- Frost Nova (E00 efekty-Mage): a seal of ice. The weapon is driven into the ground, frost bites the whole circle at once
-- and a wreath of fangs stands up on its edge, from the right through the front to the left. Pieces:
-- client/Vfx/SkillFx/frostNova.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "frostNova_stab", "frostNova_seal", "frostNova_fangs", "frostNova_thaw" },
		telegraph = "circle",
		shake = 0.35,
		castFx = { "frostNova_rime" },
		sg = true,
	},
	pieces = {
		frostNova_rime = spec("body", "cast", { 2, 0, 0, 0 }), -- frost running down the shaft, then quiet
		frostNova_stab = spec("core", "impact", { 2, 0, 1, 0 }), -- the weapon in the ice: one white frame, splinters
		frostNova_seal = spec("body", "impact", { 1, 0, 0, 2 }), -- the frozen pattern and its cracks over the true circle, mist
		frostNova_fangs = spec("body", "impact", { 2, 7, 0, 0 }), -- seven tall fangs in turn, the wreath between them
		frostNova_thaw = spec("trail", "impact", { 3, 0, 0, 0 }), -- glitter in the air, then the wreath breaks
	},
}

return fx
