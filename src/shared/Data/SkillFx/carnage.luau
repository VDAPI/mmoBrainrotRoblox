--!strict
-- Carnage (E00 efekty-Warrior): the fist opens a furnace under the ground: a chimney of fire taller than the Warrior roars
-- up out of the place it struck. Pieces: client/Vfx/SkillFx/carnage.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#FF8E3C",
		sound = "",
		sg = true,
		castFx = { "carnage_breath" },
		impact = { "carnage_strike", "carnage_chimney", "carnage_hearth", "carnage_smoulder" },
		extras = { furyConsume = { "carnage_fury" } }, -- the Fury spent: one ember per stack, into the fist
	},
	pieces = {
		carnage_breath = spec("body", "cast", { 1, 3, 0, 0 }), -- three spirals of ember drawn into the fist by the head, then nothing
		carnage_strike = spec("core", "impact", { 1, 0, 1, 0 }), -- a flat white burst under the fist
		carnage_chimney = spec("body", "impact", { 4, 1, 0, 0 }), -- the chimney of fire, its black smoke, a lower gush as he heaves
		carnage_hearth = spec("body", "impact", { 2, 0, 0, 1 }), -- the ground round it cracked and glowing, fire and stones thrown out low
		carnage_smoulder = spec("trail", "impact", { 1, 0, 0, 0 }), -- embers off the shoulders and the weapon arm while it lasts
		carnage_fury = spec("trail", "impact", { 1, 0, 0, 0 }), -- embers running down from the shoulders into the fist
	},
}

return fx
