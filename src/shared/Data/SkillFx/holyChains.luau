--!strict
-- Chains of Light (E00 efekty-Cleric): a heavy chain harpooned from the left fist; two pulls draw it and a hoop tight on the
-- enemy, three short ones out of the ground hold it. Pieces: client/Vfx/SkillFx/holyChains.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "holyChains_link" },
		impact = { "holyChains_throw", "holyChains_seize", "holyChains_bite" },
		shake = 0.18,
		size = 0.6,
		sg = true,
	},
	pieces = {
		holyChains_link = spec("body", "cast", { 2, 0, 0, 1 }), -- one great link over the fist
		holyChains_throw = spec("body", "impact", { 3, 2, 0, 0 }), -- the chain flies, hangs, is yanked taut, breaks into links
		holyChains_seize = spec("trail", "impact", { 1, 6, 0, 2 }), -- the hoop and three short chains, as long as it is held
		holyChains_bite = spec("core", "impact", { 5, 0, 1, 0 }), -- stone and dust of the pegs, a flash with each pull
	},
}

return fx
