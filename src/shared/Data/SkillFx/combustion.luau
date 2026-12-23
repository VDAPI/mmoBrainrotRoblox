--!strict
-- Combustion (E00 efekty-Mage): the fire on the enemy is crushed in a fist and comes back out through every crack: stiff
-- jets of flame out of the body. Pieces: client/Vfx/SkillFx/combustion.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "combustion_crush", "combustion_jets", "combustion_vent" },
		shake = 0.3,
		castFx = { "combustion_threads" },
		sg = true,
		extras = { detonate = { "combustion_stacks" } }, -- every burn on the target adds a jet to the same burst
	},
	pieces = {
		combustion_threads = spec("body", "cast", { 3, 3, 0, 0 }), -- three burning threads from the target to the left hand
		combustion_crush = spec("core", "impact", { 2, 0, 1, 0 }), -- the flames sucked into the body, a bright point in the fist
		combustion_jets = spec("body", "impact", { 8, 7, 1, 1 }), -- the fist opens: jets of fire out of the body, scorched ground
		combustion_vent = spec("trail", "impact", { 3, 0, 0, 0 }), -- smoke and small flames out of the cracks
		combustion_stacks = spec("body", "impact", { 7, 5, 1, 0 }), -- a longer jet per burn, a wave of flame to the true edge
	},
}

return fx
