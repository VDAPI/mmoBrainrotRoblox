--!strict
-- Battle Cry (E00 efekty-Warrior): the raised weapon tolls like a bell: three strokes, each lower and wider, burst from it
-- over the field, the last one rolls along the ground. Pieces: client/Vfx/SkillFx/battleCry.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#FF8E3C",
		sound = "",
		sg = true,
		castFx = { "battleCry_coil" },
		impact = { "battleCry_toll", "battleCry_bell", "battleCry_slope", "battleCry_ground" }, -- the rage loop lasts with the buff (StatusAuras)
		shake = 0.3,
	},
	pieces = {
		battleCry_coil = spec("trail", "cast", { 2, 0, 0, 0 }), -- dust drawn in, fire held on the weapon
		battleCry_toll = spec("core", "impact", { 3, 0, 1, 0 }), -- a star on the point, the cry goes up in streaks
		battleCry_bell = spec("body", "impact", { 3, 6, 0, 3 }), -- three rings in the air, each lower and wider, fire off them
		battleCry_slope = spec("body", "impact", { 1, 0, 0, 0 }), -- light raining down the slope from ring to ring
		battleCry_ground = spec("trail", "impact", { 3, 0, 0, 1 }), -- stamped dust, the last stroke over the ground, embers
	},
}

return fx
