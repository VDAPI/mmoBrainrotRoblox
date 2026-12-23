--!strict
-- Bloodlust (E00 efekty-Warrior): the Warrior grips a glowing chain that holds him to the ground, rips it out over the
-- left shoulder in one pull and it bursts into links behind him. Pieces: client/Vfx/SkillFx/bloodlust.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#FF6A24",
		sound = "",
		sg = true,
		castFx = { "bloodlust_grip" },
		impact = { "bloodlust_snap", "bloodlust_whip", "bloodlust_links", "bloodlust_arm" },
	},
	pieces = {
		bloodlust_grip = spec("body", "cast", { 1, 2, 0, 1 }), -- the chain rising from the hot ground into the fist, taut, trembling
		bloodlust_snap = spec("core", "impact", { 2, 0, 1, 1 }), -- the ground lets go: a flash and clods where the chain was held
		bloodlust_whip = spec("body", "impact", { 0, 4, 0, 0 }), -- the chain whipped up from the right knee over the left shoulder, the heat it drags along
		bloodlust_links = spec("body", "impact", { 2, 0, 0, 0 }), -- it bursts: links thrown back, falling and cooling
		bloodlust_arm = spec("trail", "impact", { 2, 0, 0, 0 }), -- the left forearm catches fire, then smoulders while the skill lasts
	},
}

return fx
