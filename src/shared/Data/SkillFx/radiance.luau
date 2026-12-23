--!strict
-- Radiance (E00 efekty-Cleric): the sun climbs the scepter, stands over the head and floods the ground with its light to
-- the edge, then sets. Pieces: client/Vfx/SkillFx/radiance.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "radiance_dawn" },
		impact = { "radiance_noon", "radiance_edge", "radiance_warmth" },
		telegraph = "circle",
		sg = true,
	},
	pieces = {
		radiance_dawn = spec("body", "cast", { 4, 0, 0, 1 }), -- the disc grows on the weapon's head, amber to pale gold
		radiance_noon = spec("core", "impact", { 2, 6, 1, 1 }), -- the sun over the head, its shafts walking out, then it sets
		radiance_edge = spec("body", "impact", { 2, 0, 0, 2 }), -- the border of the light running to the true edge, rays and dust with it
		radiance_warmth = spec("trail", "impact", { 1, 0, 0, 0 }), -- warm motes rising from the ground
	},
}

return fx
