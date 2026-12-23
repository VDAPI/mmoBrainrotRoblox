--!strict
-- Immolate (E00 efekty-Mage): the mage tears a pillar of fire out of the ground under the enemy and slams it back down.
-- Pieces: client/Vfx/SkillFx/immolate.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "immolate_tear", "immolate_pillar", "immolate_slam", "immolate_chimney" },
		shake = 0.25,
		castFx = { "immolate_slit" },
		sg = true,
	},
	pieces = {
		immolate_slit = spec("body", "cast", { 3, 6, 0, 0 }), -- a glowing slit in the ground under the enemy, embers sucked into it
		immolate_tear = spec("core", "impact", { 2, 0, 1, 0 }), -- the slit white for a moment, earth thrown up
		immolate_pillar = spec("body", "impact", { 4, 4, 0, 0 }), -- the pillar with its ragged crown, the same fire on the weapon
		immolate_slam = spec("body", "impact", { 5, 0, 1, 1 }), -- it falls back in 0.06 s and spills along the ground
		immolate_chimney = spec("trail", "impact", { 3, 0, 0, 0 }), -- a small chimney of embers and smoke
	},
}

return fx
