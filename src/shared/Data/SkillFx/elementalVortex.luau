--!strict
-- Elemental Vortex (E00 efekty-Mage): the pirouette winds four ribbons of the weapon's element round the mage and lets them
-- dance on: one standing whirl for the whole time, from the feet to over the head, wide as the skill reaches, its rim lashing
-- out a quarter further with every wave; at the end the ribbons let go and fly off. Pieces: client/Vfx/SkillFx/elementalVortex.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "elementalVortex_ribbons", "elementalVortex_matter", "elementalVortex_lash" },
		everyWave = { "elementalVortex_lash" },
		castFx = { "elementalVortex_wind" },
		sg = true,
	},
	pieces = {
		elementalVortex_wind = spec("body", "cast", { 4, 4, 0, 0 }), -- four torn bands wound tight round the knees like a spring; it lets go as the blow lands, with a flash
		elementalVortex_ribbons = spec("body", "impact", { 0, 8, 0, 2 }), -- four torn ribbons, dark with a bright edge, from the feet to the rim over the head, a pool turning under them; at the end they fly off along the tangent and the pool runs out in a spiral
		elementalVortex_matter = spec("trail", "impact", { 6, 0, 0, 0 }), -- the element running along the main ribbon and round the rim, dust lifted, thrown off at the end
		elementalVortex_lash = spec("core", "impact", { 3, 0, 1, 0 }), -- every wave: the next quarter of the rim lashes out
	},
}

return fx
