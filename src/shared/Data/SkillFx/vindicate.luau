--!strict
-- Vindicate (E00 efekty-Warrior): the sentence. Gold climbs the blade raised in oath; the thrust drives a narrow lance of
-- gold clean through the enemy and out behind him. Pieces: client/Vfx/SkillFx/vindicate.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#E0962A",
		sound = "",
		sg = true,
		castFx = { "vindicate_oath" },
		impact = { "vindicate_pierce", "vindicate_lance", "vindicate_exit", "vindicate_dust" },
		shake = 0.35,
	},
	pieces = {
		vindicate_oath = spec("body", "cast", { 2, 1, 0, 0 }), -- gold running up the raised blade, a glint on its point
		vindicate_pierce = spec("core", "impact", { 2, 0, 1, 1 }), -- a bright frame where the point goes in, a ring round the hole, a mark on the blade per block taken
		vindicate_lance = spec("body", "impact", { 0, 2, 0, 0 }), -- the lance from the shield's rim through the target, narrowing to nothing
		vindicate_exit = spec("body", "impact", { 2, 4, 0, 1 }), -- behind the enemy the light breaks to both sides: two wings of blades, a second ring, sparks, splinters
		vindicate_dust = spec("trail", "impact", { 2, 1, 0, 1 }), -- the ground parted and cracked under the lance, a gash of gold on it; its light crumbling down
	},
}

return fx
