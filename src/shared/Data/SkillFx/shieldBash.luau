--!strict
-- Shield Bash (E00 efekty-Warrior): the enemy takes a gong in the face: standing rings of sound, taller than he is, roll
-- out of the shield one behind another. Pieces: client/Vfx/SkillFx/shieldBash.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#F2C14E",
		sound = "",
		sg = true,
		castFx = { "shieldBash_cock" },
		impact = { "shieldBash_strike", "shieldBash_gong", "shieldBash_blast", "shieldBash_ring" },
		shake = 0.3,
	},
	pieces = {
		shieldBash_cock = spec("body", "cast", { 2, 0, 0, 0 }), -- gold drawn into the cocked shield, a gleam round its rim
		shieldBash_strike = spec("core", "impact", { 1, 0, 1, 0 }), -- one frame of a star on the shield
		shieldBash_gong = spec("body", "impact", { 2, 0, 0, 3 }), -- three standing rings, sparks and air across them
		shieldBash_blast = spec("body", "impact", { 3, 0, 0, 0 }), -- sparks, dust and stones blown out behind the enemy
		shieldBash_ring = spec("trail", "impact", { 1, 0, 0, 1 }), -- the second, duller stroke; gold dust settling
	},
}

return fx
