--!strict
-- Miracle (E00 efekty-Cleric): a thread hangs from the sky, a great drop of light swells on it and falls.
-- Pieces: client/Vfx/SkillFx/miracle.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "heal",
		sound = "",
		castFx = { "miracle_thread", "miracle_swell" },
		impact = { "miracle_fall", "miracle_crown", "miracle_pool", "miracle_rise" },
		size = 1.2,
		sg = true,
	},
	pieces = {
		miracle_thread = spec("body", "cast", { 4, 1, 0, 0 }), -- the thread in the free hand, brighter knots run down it
		miracle_swell = spec("body", "cast", { 4, 1, 0, 1 }), -- the drop swelling over the wounded one, its light on the ground
		miracle_fall = spec("core", "impact", { 5, 1, 1, 0 }), -- the thread snaps, the drop falls, the body lights up
		miracle_crown = spec("body", "impact", { 7, 7, 1, 0 }), -- it bursts into a crown of fourteen jets, a drop on each
		miracle_pool = spec("body", "impact", { 1, 0, 0, 2 }), -- the pool it leaves
		miracle_rise = spec("trail", "impact", { 3, 0, 0, 0 }), -- drops of gold and green rise out of it again
	},
}

return fx
