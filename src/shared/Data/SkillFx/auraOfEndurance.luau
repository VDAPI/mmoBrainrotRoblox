--!strict
-- Aura of Endurance (E00 efekty-Cleric): the oath, two beats of a heart roll out from the chest over the whole party.
-- Pieces: client/Vfx/SkillFx/auraOfEndurance.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "auraOfEndurance_raise" },
		impact = { "auraOfEndurance_stamp", "auraOfEndurance_beat", "auraOfEndurance_belt", "auraOfEndurance_embers" },
		allies = { "auraOfEndurance_gird" },
		sg = true,
	},
	pieces = {
		auraOfEndurance_raise = spec("body", "cast", { 4, 0, 0, 0 }), -- amber caught by the raised weapon slides to the chest
		auraOfEndurance_stamp = spec("core", "impact", { 4, 0, 1, 1 }), -- the stamp and the fist on the chest
		auraOfEndurance_beat = spec("body", "impact", { 3, 4, 1, 2 }), -- two waves at the height of the chest: a thick band with sparks, then a thin one
		auraOfEndurance_belt = spec("body", "impact", { 1, 2, 0, 1 }), -- a hoop of light settles on the body and stays, faint, as long as the aura
		auraOfEndurance_embers = spec("trail", "impact", { 2, 0, 0, 0 }), -- embers rise where the wave has gone
		auraOfEndurance_gird = spec("body", "impact", { 2, 2, 0, 1 }), -- the hoop on an ally, when the wave gets there
	},
}

return fx
