--!strict
-- Resurrection (E00 efekty-Cleric): two hands of light, their fingers of different lengths, close round the fallen; a figure
-- of light is lifted out of them and comes down into the body; the hands open into a wave and long streaks of light.
-- Pieces: client/Vfx/SkillFx/resurrection.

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
		resurrection_reach = spec("body", "impact", { 3, 0, 1, 1 }), -- a stamp, light runs from the hands under the body
		resurrection_cradle = spec("body", "impact", { 2, 7, 0, 0 }), -- five fingers round him, the figure of light rising and sinking into the body
		resurrection_dawn = spec("core", "impact", { 4, 0, 1, 1 }), -- a hard flash, a wave to 9 studs, streaks going up
		resurrection_warmth = spec("trail", "impact", { 1, 0, 0, 1 }), -- warm ground, light rising from it
	},
}

return fx
