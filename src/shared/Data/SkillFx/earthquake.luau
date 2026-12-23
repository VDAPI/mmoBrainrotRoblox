--!strict
-- Earthquake (E00 efekty-Warrior): the sword bites the earth and it rears up: two circles of broken slabs rise in a wave out to the
-- true edge, heel over and sink. Pieces: client/Vfx/SkillFx/earthquake (the slabs are pooled Slate wedges).

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#C08A4A",
		sound = "",
		sg = true,
		castFx = { "earthquake_leap" },
		impact = { "earthquake_bite", "earthquake_slabs", "earthquake_wave", "earthquake_settle" },
		telegraph = "circle",
		shake = 0.6,
	},
	pieces = {
		earthquake_leap = spec("trail", "cast", { 2, 2, 0, 0 }), -- dust of the leap, grit that lifts and hangs, the blade's fall
		earthquake_bite = spec("core", "impact", { 2, 0, 1, 0 }), -- the sword in the earth, fire round it
		earthquake_slabs = spec("body", "impact", { 0, 0, 0, 0 }), -- two circles of slabs (parts)
		earthquake_wave = spec("body", "impact", { 3, 0, 0, 2 }), -- soil, stones and dust with the wave, cracked ground
		earthquake_settle = spec("trail", "impact", { 2, 0, 0, 0 }), -- puffs as the slabs go down, grains raining
	},
}

return fx
