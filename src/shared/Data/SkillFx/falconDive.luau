--!strict
-- Dive (E00 efekty-Hunter): the falcon and the Hunter stoop together, and where they strike the ground opens like two wings.
-- The cast's blow is the bird's own event (extras.falconDive, Skills/Companion.flyDive); `impact` is what the skills
-- window plays. Pieces: client/Vfx/SkillFx/falconDive.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#C8A060",
		sound = "",
		impact = { "falcon", "falconDive_strike", "falconDive_wings", "falconDive_scar" },
		sparks = "feather",
		flash = 1.2,
		size = 0.6,
		castFx = { "falconDive_spread", "falconDive_stoop" },
		sg = true,
		extras = { falconDive = { "falconDive_strike", "falconDive_wings", "falconDive_scar" } },
	},
	pieces = {
		falconDive_spread = spec("body", "cast", { 2, 4, 0, 0 }), -- wings of light open on the Hunter's arms and fold for the dive
		falconDive_stoop = spec("body", "cast", { 2, 2, 0, 1 }), -- the shadow under the prey, then the teardrop falling out of the sky
		falconDive_strike = spec("core", "impact", { 2, 0, 1, 0 }), -- the beak in the ground (a dive without a cast draws its fall here)
		falconDive_wings = spec("body", "impact", { 3, 6, 0, 0 }), -- two wings of wind and dust thrown open to both sides
		falconDive_scar = spec("trail", "impact", { 4, 1, 0, 0 }), -- a furrow, torn earth, feathers drifting down, the Hunter braking
	},
}

return fx
