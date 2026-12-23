--!strict
-- Wheel of Fortune (E00 efekty-Cleric): a great standing wheel of three colours is thrown round, slows, stops, gives them away.
-- Pieces: client/Vfx/SkillFx/wheelOfFortune.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#E8C25A",
		sound = "",
		castFx = { "wheelOfFortune_strain" },
		impact = { "wheelOfFortune_throw", "wheelOfFortune_spin", "wheelOfFortune_gift", "wheelOfFortune_doom" },
		allies = { "wheelOfFortune_share" },
		shake = 0.3,
		size = 2.2,
		sg = true,
	},
	pieces = {
		wheelOfFortune_strain = spec("body", "cast", { 5, 8, 0, 0 }), -- the wheel draws itself before him, creaks and gives
		wheelOfFortune_throw = spec("core", "impact", { 3, 0, 1, 0 }), -- it is thrown round: sparks along the rim, dust
		wheelOfFortune_spin = spec("body", "impact", { 7, 8, 0, 1 }), -- the wheel runs, clicks, slows, stops; its fields leave as three comets
		wheelOfFortune_gift = spec("body", "impact", { 4, 0, 1, 0 }), -- light where the three comets reach the caster
		wheelOfFortune_doom = spec("trail", "impact", { 2, 0, 0, 1 }), -- the grey wave of misfortune to its true edge
		wheelOfFortune_share = spec("body", "impact", { 3, 3, 0, 0 }), -- three comets of their own fly to an ally
	},
}

return fx
