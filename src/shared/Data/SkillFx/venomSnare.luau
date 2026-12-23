--!strict
-- Venomous Snare (E00 efekty-Hunter): a puffball skipped over the ground like a stone; whoever treads on it bursts a dome of
-- spores. Pieces: client/Vfx/SkillFx/venomSnare.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "venomSnare_lie" },
		trigger = { "venomSnare_swell", "venomSnare_dome", "venomSnare_spores", "venomSnare_mist" },
		flash = 1.4,
		size = 0.5,
		castFx = { "venomSnare_skim" },
		sg = true,
	},
	pieces = {
		venomSnare_skim = spec("body", "cast", { 4, 3, 0, 3 }), -- venom drips off the hand, the puffball skips three times, a splash and a stain at each
		venomSnare_lie = spec("body", "impact", { 3, 0, 1, 1 }), -- it settles among its little ones, breathes out a spore now and then
		venomSnare_swell = spec("core", "impact", { 2, 0, 1, 0 }), -- it swells to bursting, one bright green frame
		venomSnare_dome = spec("body", "impact", { 2, 6, 0, 1 }), -- a low dome of spores grown over the true reach, its rim on the ground
		venomSnare_spores = spec("body", "impact", { 3, 0, 0, 0 }), -- drops and shreds of skin thrown high, spores flung over the edge
		venomSnare_mist = spec("trail", "impact", { 3, 0, 0, 1 }), -- the dome sinks to a thin mist, bubbles in the pool where it lay
	},
}

return fx
