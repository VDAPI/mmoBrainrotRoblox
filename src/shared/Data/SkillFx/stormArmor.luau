--!strict
-- Storm Armor (E00 efekty-Mage): a storm clenched on the breast bursts out through the fists and the feet: a star of lightning
-- in the shape of the body; what is left of it keeps leaping over him and into the ground, for as long as the armour
-- holds. Pieces: client/Vfx/SkillFx/stormArmor.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "stormArmor_burst", "stormArmor_star", "stormArmor_live" },
		shake = 0.15,
		castFx = { "stormArmor_knot" },
		sg = true,
	},
	pieces = {
		stormArmor_knot = spec("body", "cast", { 2, 4, 0, 0 }), -- sparks sucked into a crackling knot on the breast
		stormArmor_burst = spec("core", "impact", { 2, 0, 1, 0 }), -- the knot goes off: one frame of a violet star
		stormArmor_star = spec("body", "impact", { 2, 8, 0, 1 }), -- lightning from the breast out through both fists and both feet, twice; at the landing it runs away over the ground, then arcs keep leaping round the body and down to it
		stormArmor_live = spec("trail", "impact", { 2, 0, 0, 1 }), -- the fists glow, sparks come off him, the ground under him is veined with light
	},
}

return fx
