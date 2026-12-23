--!strict
-- Disengage (E00 efekty-Hunter): the enemy strikes a Hunter made of leaves; the real one already lands fifteen studs
-- away. Pieces: client/Vfx/SkillFx/disengage.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		impact = { "disengage_decoy", "disengage_arc", "disengage_land", "disengage_ready" },
		sg = true,
	},
	pieces = {
		disengage_decoy = spec("core", "impact", { 7, 0, 1, 1 }), -- a figure of leaves where he stood, light behind it, blown apart at the enemy
		disengage_arc = spec("body", "impact", { 2, 5, 0, 0 }), -- one low arc of wind to the landing, leaves torn along it, the grass pressed under it
		disengage_land = spec("trail", "impact", { 4, 0, 0, 1 }), -- three points hit the ground: left foot, right foot, right palm
		disengage_ready = spec("trail", "impact", { 2, 0, 0, 0 }), -- leaves off the ground follow the hand onto the weapon, a glint at its tip
	},
}

return fx
