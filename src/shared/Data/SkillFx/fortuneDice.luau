--!strict
-- Roll of the Dice (E00 efekty-Cleric): two big brass dice bounce over the ground, stop, and luck jumps to the party.
-- Pieces: client/Vfx/SkillFx/fortuneDice.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#E8C25A",
		sound = "",
		castFx = { "fortuneDice_rattle" },
		impact = { "fortuneDice_roll", "fortuneDice_result", "fortuneDice_luck" },
		allies = { "fortuneDice_leap" },
		size = 0.6,
		sg = true,
	},
	pieces = {
		fortuneDice_rattle = spec("body", "cast", { 4, 0, 0, 0 }), -- light through the fist, a flash at every rattle
		fortuneDice_roll = spec("body", "impact", { 6, 0, 0, 0 }), -- the two dice, three bounces with dust and sparks
		fortuneDice_result = spec("core", "impact", { 5, 0, 1, 2 }), -- they stop: a pause, then the burst of the result
		fortuneDice_luck = spec("trail", "impact", { 2, 3, 0, 0 }), -- the three lots leap back to the caster
		fortuneDice_leap = spec("body", "impact", { 2, 3, 0, 0 }), -- the same to an ally
	},
}

return fx
