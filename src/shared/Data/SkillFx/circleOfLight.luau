--!strict
-- Circle of Light (E00 efekty-Cleric): the foot draws a ring like a compass; closed, it runs out as one wave and its hoop is
-- lifted through the bodies of the whole party. Pieces: client/Vfx/SkillFx/circleOfLight.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "heal",
		sound = "",
		castFx = { "circleOfLight_compass" },
		impact = { "circleOfLight_close", "circleOfLight_hoop", "circleOfLight_spring" },
		sg = true,
	},
	pieces = {
		circleOfLight_compass = spec("body", "cast", { 2, 3, 0, 0 }), -- a bright point runs round behind the foot, its line stays
		circleOfLight_close = spec("core", "impact", { 2, 0, 1, 0 }), -- a spark where the line meets, the healer lights up
		circleOfLight_hoop = spec("body", "impact", { 2, 6, 0, 0 }), -- the hoop leaps out and rises, threads of light hanging from it
		circleOfLight_spring = spec("trail", "impact", { 1, 0, 0, 1 }), -- light welling up behind the wave, its edge for a moment; the ground inside stays clear
	},
}

return fx
