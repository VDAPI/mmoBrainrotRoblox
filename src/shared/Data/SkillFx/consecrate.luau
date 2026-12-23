--!strict
-- Consecrate (E00 efekty-Cleric): the foot stamps a seal into the ground, and four times golden light bursts out of its
-- cracks. Pieces: client/Vfx/SkillFx/consecrate.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "consecrate_draw" },
		impact = { "consecrate_stamp", "consecrate_cracks", "consecrate_burst" },
		everyWave = { "consecrate_burst" },
		telegraph = "circle",
		sg = true,
	},
	pieces = {
		consecrate_draw = spec("body", "cast", { 2, 0, 0, 0 }), -- light running over the ground to the place the foot will stamp
		consecrate_stamp = spec("core", "impact", { 2, 0, 1, 0 }), -- a flat flash under the foot, dust pressed out
		consecrate_cracks = spec("trail", "impact", { 1, 0, 0, 1 }), -- the cracks to the true edge, glowing until the last wave, embers over them
		consecrate_burst = spec("body", "impact", { 2, 0, 0, 1 }), -- every wave: blades of light out of the cracks, a pulse to the edge
	},
}

return fx
