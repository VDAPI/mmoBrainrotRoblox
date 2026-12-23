--!strict
-- Ice Barrier (E00 efekty-Mage): three great slabs of ice slam up before the mage one after another, tuk-tuk-TUK, and stand;
-- then they part and wheel slowly round him, for as long as the barrier holds. Pieces: client/Vfx/SkillFx/iceBarrier.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "iceBarrier_crack", "iceBarrier_slabs", "iceBarrier_rime" },
		shake = 0.2,
		castFx = { "iceBarrier_frost" },
		sg = true,
	},
	pieces = {
		iceBarrier_frost = spec("body", "cast", { 2, 0, 0, 0 }), -- frost creeping out before him, first splinters standing in it
		iceBarrier_crack = spec("core", "impact", { 3, 0, 1, 0 }), -- each slab strikes home: a glint, chips of ice thrown forward
		iceBarrier_slabs = spec("body", "impact", { 0, 4, 0, 3 }), -- the three slabs shooting up, lower icicles between them; then wheeling round him
		iceBarrier_rime = spec("trail", "impact", { 2, 0, 0, 1 }), -- a great snowflake of rime on the ground, cold mist at the feet, snow falling
	},
}

return fx
