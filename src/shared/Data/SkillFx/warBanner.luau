--!strict
-- War Banner (E00 efekty-Warrior): out of the ground where the shaft is planted shoots a standard as tall as a house, its
-- pennon unrolls with a snap and flies over the troops, then only the real banner stays. Pieces: client/Vfx/SkillFx/warBanner.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#F2C14E", -- the lasting circle too: gold = ours (telegraphs of enemies are red)
		sound = "",
		sg = true,
		castFx = { "warBanner_swing" },
		impact = { "warBanner_plant", "warBanner_standard", "warBanner_wave" },
		object = "banner",
		shake = 0.35,
	},
	pieces = {
		warBanner_swing = spec("body", "cast", { 2, 0, 0, 0 }), -- the shaft's wide arc over his head, sparks off its end
		warBanner_plant = spec("core", "impact", { 2, 0, 1, 1 }), -- it goes into the earth: a flash, clods, cracks
		warBanner_standard = spec("body", "impact", { 2, 0, 0, 0 }), -- the giant standard (parts), light up its shaft, gold dust
		warBanner_wave = spec("trail", "impact", { 2, 0, 0, 1 }), -- the claim runs out to the true edge
	},
}

return fx
