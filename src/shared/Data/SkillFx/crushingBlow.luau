--!strict
-- Crushing Blow (E00 efekty-Warrior): an iron lid as wide as a cart slams shut over the enemy and drives him into the
-- ground. Pieces: client/Vfx/SkillFx/crushingBlow.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		sg = true,
		castFx = { "crushingBlow_raise" },
		impact = {
			"crushingBlow_clang",
			"crushingBlow_lid",
			"crushingBlow_crater",
			"crushingBlow_settle",
		},
		shake = 0.5,
	},
	pieces = {
		crushingBlow_raise = spec("body", "cast", { 2, 0, 0, 1 }), -- the lid forms high over the enemy, grit and gold rise to it
		crushingBlow_clang = spec("core", "impact", { 1, 0, 1, 0 }), -- it meets the helmet, the light as it lands
		crushingBlow_lid = spec("body", "impact", { 1, 6, 0, 3 }), -- dark iron, the seal, an iron band, a gold rim with rivets (parts) fall to the ground
		crushingBlow_crater = spec("body", "impact", { 4, 0, 0, 1 }), -- cracks, dust and sparks squeezed out flat, stones up
		crushingBlow_settle = spec("trail", "impact", { 2, 0, 0, 0 }), -- dust and gold embers over the seal in the ground
	},
}

return fx
