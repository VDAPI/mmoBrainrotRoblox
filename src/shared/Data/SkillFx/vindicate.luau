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
		vindicate_pierce = spec("core", "impact", { 1, 0, 1, 1 }), -- one bright frame where the point goes in, a small ring round the hole
		vindicate_lance = spec("body", "impact", { 0, 3, 0, 0 }), -- the lance from the shield's rim through the target, narrowing to nothing
		vindicate_exit = spec("body", "impact", { 1, 0, 0, 1 }), -- behind the enemy's back: a cone of sparks and a burst standing across the lance
		vindicate_dust = spec("trail", "impact", { 2, 2, 0, 0 }), -- the ground parted under the lance, a line of gold on it; its light crumbling straight down
	},
}

return fx
