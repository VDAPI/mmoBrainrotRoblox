--!strict
-- Blinding Light (E00 efekty-Cleric): a hidden light is bared with one whip, a fan of blades of light, an afterimage stays.
-- Pieces: client/Vfx/SkillFx/blindingLight.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#FFF6D0",
		sound = "",
		castFx = { "blindingLight_hide" },
		impact = { "blindingLight_bare", "blindingLight_fan", "blindingLight_afterimage" },
		telegraph = "cone",
		sg = true,
	},
	pieces = {
		blindingLight_hide = spec("body", "cast", { 2, 0, 0, 0 }), -- a thin warm rim behind the hip, out before the blow
		blindingLight_bare = spec("core", "impact", { 3, 0, 1, 0 }), -- the light bared at the head of the weapon
		blindingLight_fan = spec("body", "impact", { 2, 6, 0, 1 }), -- six low blades of light opening to the true edge, soft at their ends
		blindingLight_afterimage = spec("trail", "impact", { 6, 0, 0, 0 }), -- a bar left before the eyes of each enemy, drifting motes
	},
}

return fx
