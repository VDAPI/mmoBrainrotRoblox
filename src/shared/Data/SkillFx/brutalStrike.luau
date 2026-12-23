--!strict
-- Brutal Strike (E00 efekty-Warrior): a smith hits glowing iron: a flat fan of molten sparks bursts from under the blade,
-- down to the right, and dies out on the ground. Pieces: client/Vfx/SkillFx/brutalStrike.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		sg = true,
		castFx = { "brutalStrike_heat" },
		impact = { "brutalStrike_anvil", "brutalStrike_blow", "brutalStrike_fan", "brutalStrike_slag" },
		shake = 0.28,
	},
	pieces = {
		brutalStrike_heat = spec("body", "cast", { 1, 1, 0, 0 }), -- the raised blade heats up from the grip to the tip
		brutalStrike_anvil = spec("core", "impact", { 1, 0, 1, 0 }), -- one frame of a star on the iron
		brutalStrike_blow = spec("body", "impact", { 0, 4, 0, 0 }), -- the blade's course: a narrow band of charcoal, an ember edge
		brutalStrike_fan = spec("body", "impact", { 3, 0, 0, 0 }), -- the fan of molten sparks, chips of stone
		brutalStrike_slag = spec("trail", "impact", { 2, 0, 0, 0 }), -- drops of slag glowing on the ground, a wisp of smoke
	},
}

return fx
