--!strict
-- Falcon (E00 efekty-Hunter): great wings of light open over the raised palm and one beat of them takes the whole wind up
-- into the sky; from there the bird rakes the prey. Pieces: client/Vfx/SkillFx/falcon.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#C8A060",
		sound = "",
		impact = { "falcon", "falcon_loose", "falcon_wings", "falcon_molt" },
		sparks = "feather",
		flash = 1.2,
		size = 0.6,
		castFx = { "falcon_perch" },
		sg = true,
		extras = { falconStrike = { "falcon_claws" }, falconDive = { "falcon_stoop" } },
	},
	pieces = {
		falcon_perch = spec("body", "cast", { 3, 2, 1, 0 }), -- feathers and warm light gather in the low hand, a wake behind it as it scoops up
		falcon_loose = spec("core", "impact", { 5, 0, 1, 1 }), -- the palm opens: a flash, the beat of wind flattens the grass in a ring
		falcon_wings = spec("body", "impact", { 1, 8, 0, 0 }), -- two wings, four pinions each, one downstroke, then folded away upward
		falcon_molt = spec("trail", "impact", { 2, 0, 0, 1 }), -- feathers drift down, the bird's shadow slides off toward the prey
		falcon_claws = spec("body", "impact", { 4, 3, 0, 0 }), -- a strike: three claw rakes across the prey, feathers
		falcon_stoop = spec("body", "impact", { 4, 3, 1, 0 }), -- a dive: the streak out of the sky, dust to both sides
	},
}

return fx
