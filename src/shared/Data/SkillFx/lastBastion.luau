--!strict
-- Last Bastion (E00 efekty-Warrior): six giants' swords drop round the Warrior and lean together over him, a blow
-- breaks on them, he throws it back. Pieces: client/Vfx/SkillFx/lastBastion.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#E8C25A",
		sound = "",
		sg = true,
		castFx = { "lastBastion_call" },
		impact = {
			"lastBastion_flash",
			"lastBastion_swords",
			"lastBastion_blow",
			"lastBastion_embers",
			"lastBastion_hold",
		},
		allies = { "lastBastion_cover" }, -- S73 bastionCover: allies behind the back (al of the buff event)
	},
	pieces = {
		lastBastion_call = spec("trail", "cast", { 2, 0, 0, 0 }), -- light runs out to where they will stand
		lastBastion_flash = spec("core", "impact", { 1, 0, 2, 1 }), -- the hilts meet; the blow's ring on the steel
		lastBastion_swords = spec("body", "impact", { 2, 6, 0, 2 }), -- six giant swords (parts), light in them, their circle
		lastBastion_blow = spec("body", "impact", { 4, 0, 0, 0 }), -- sparks off the blades, then the shove over the ground
		lastBastion_embers = spec("trail", "impact", { 1, 0, 0, 0 }), -- the steel comes apart into gold leaf
		lastBastion_hold = spec("trail", "impact", { 0, 0, 0, 1 }), -- small swords (parts) on guard round him until it ends, their circle
		lastBastion_cover = spec("body", "impact", { 2, 0, 0, 0 }), -- one of the swords behind a covered ally
	},
}

return fx
