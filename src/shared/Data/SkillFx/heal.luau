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
		heal_scoop = spec("body", "cast", { 2, 0, 0, 0 }), -- a cup of light in the left palm, drops falling back from it
		heal_glow = spec("core", "impact", { 1, 0, 1, 0 }), -- the healed one lights up from inside at the heal's own moment
		heal_pour = spec("body", "impact", { 2, 2, 0, 0 }), -- the stream from the palm over his head, drops along it
		heal_mantle = spec("body", "impact", { 1, 4, 0, 1 }), -- it runs down him in four strands and splashes at his feet
		heal_motes = spec("trail", "impact", { 1, 0, 0, 0 }), -- a few motes rising
	},
}

return fx
