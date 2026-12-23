--!strict
-- Shatter (E00 efekty-Mage): the ice pick. It bites at the hit, a crystal stands up round the target with the weapon stuck
-- in it, cracks race through it, and at the wrench (0.13 s later) the slabs fly off up to the right, the way the weapon
-- goes. Breaking a real freeze bursts to every side. Pieces: client/Vfx/SkillFx/shatter.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "shatter_bite", "shatter_slabs", "shatter_litter" },
		shake = 0.3,
		castFx = { "shatter_pick" },
		sg = true,
		extras = { shatter = { "shatter_frozen" } }, -- the freeze (or the Deep Chill) breaks
	},
	pieces = {
		shatter_pick = spec("body", "cast", { 2, 2, 0, 0 }), -- a pick of ice on the head of the raised weapon
		shatter_bite = spec("core", "impact", { 2, 0, 2, 0 }), -- the white point of the bite, the flash of the wrench
		shatter_slabs = spec("body", "impact", { 2, 8, 0, 1 }), -- four two-faced slabs: they stand, crack, fly off turning; panes, chips
		shatter_litter = spec("trail", "impact", { 2, 0, 0, 1 }), -- cold dust, frost, pieces lying on the ground
		shatter_frozen = spec("body", "impact", { 3, 0, 0, 2 }), -- a real freeze broken: panes to every side, a wave of cold
	},
}

return fx
