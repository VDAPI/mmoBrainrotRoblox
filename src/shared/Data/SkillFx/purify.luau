--!strict
-- Purify (E00 efekty-Cleric): a dark shroud is pulled off the ally in one sweep and torn to shreds, the body under it is bright.
-- Pieces: client/Vfx/SkillFx/purify.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#F4F1E0",
		sound = "",
		castFx = { "purify_shroud" },
		impact = { "purify_pull", "purify_clean", "purify_shreds" },
		size = 0.5,
		sg = true,
	},
	pieces = {
		purify_shroud = spec("body", "cast", { 3, 6, 0, 0 }), -- the dark shroud tightens round the ally, its hem in the hands
		purify_pull = spec("body", "impact", { 3, 5, 0, 0 }), -- it goes off over the head and away, tearing
		purify_clean = spec("core", "impact", { 4, 0, 1, 1 }), -- the clean body shines
		purify_shreds = spec("trail", "impact", { 2, 0, 0, 0 }), -- shreds sink and are gone over the ground
	},
}

return fx
