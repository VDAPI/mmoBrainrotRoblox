--!strict
-- Deep Freeze (E00 efekty-Mage): one cold breath shuts the enemy in a block of ice. A square block, taller than he is, shoots
-- up round him and stands dead still as long as the freeze lasts, cracks and bursts. Pieces: client/Vfx/SkillFx/deepFreeze.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "deepFreeze_breath", "deepFreeze_shut", "deepFreeze_block", "deepFreeze_rime" },
		shake = 0.2,
		castFx = { "deepFreeze_inhale" },
		sg = true,
	},
	pieces = {
		deepFreeze_inhale = spec("body", "cast", { 2, 0, 0, 0 }), -- frost in the cupped palm, the cold drawn to the lips
		deepFreeze_breath = spec("body", "impact", { 2, 0, 0, 0 }), -- a widening breath from the palm to the target
		deepFreeze_shut = spec("core", "impact", { 1, 0, 1, 0 }), -- the block shuts: one flash
		deepFreeze_block = spec("body", "impact", { 3, 7, 0, 1 }), -- two walls, a lid and bright edges; cracks, then it bursts
		deepFreeze_rime = spec("trail", "impact", { 4, 0, 0, 1 }), -- ice heaped at its foot, splinters, cold running down
	},
}

return fx
