--!strict
-- Heal (E00 efekty-Cleric): a handful of light poured from the palm over the wounded, running down him like water.
-- Pieces: client/Vfx/SkillFx/heal.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "heal",
		sound = "",
		castFx = { "heal_scoop" },
		impact = { "heal_glow", "heal_pour", "heal_mantle", "heal_motes" },
		size = 0.8,
		sg = true,
	},
	pieces = {
		heal_scoop = spec("body", "cast", { 3, 0, 0, 0 }), -- a bowl of light in the left palm, leaves of light drawn to it, drops falling back
		heal_glow = spec("core", "impact", { 2, 0, 1, 0 }), -- the healed one lights up whole at the heal's own moment
		heal_pour = spec("body", "impact", { 2, 1, 0, 0 }), -- the stream from the palm over his head, drops along it
		heal_mantle = spec("body", "impact", { 1, 6, 0, 2 }), -- it winds down him in six ribbons and opens round his feet, a flower of light
		heal_motes = spec("trail", "impact", { 2, 0, 0, 0 }), -- leaves of light floating up round him
	},
}

return fx
