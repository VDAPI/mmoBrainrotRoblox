--!strict
-- Taunt (E00 efekty-Warrior): the whole field points at him: stone teeth break out from the edge of the circle inwards, every
-- one leaning at the Warrior, and each beat of his fist shakes them. Pieces: client/Vfx/SkillFx/taunt.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#FFB04A",
		sound = "",
		sg = true,
		castFx = { "taunt_coil" },
		impact = { "taunt_roar", "taunt_maw", "taunt_dust" },
		telegraph = "circle",
		shake = 0.25,
	},
	pieces = {
		taunt_coil = spec("trail", "cast", { 2, 0, 0, 0 }), -- dust drawn in under his feet, heat in the chest
		taunt_roar = spec("core", "impact", { 1, 0, 1, 2 }), -- the chest flares; two rings off the breastplate
		taunt_maw = spec("body", "impact", { 0, 7, 0, 0 }), -- blades of ember run in, stone teeth (parts) behind them
		taunt_dust = spec("trail", "impact", { 5, 0, 0, 1 }), -- the ground rolls to him and breaks at his feet
	},
}

return fx
