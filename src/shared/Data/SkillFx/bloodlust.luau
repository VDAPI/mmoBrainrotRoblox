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
		bloodlust_grip = spec("body", "cast", { 2, 1, 0, 1 }), -- the iron chain rising from the burning ground into the fist, taut, trembling, heat drawn into him
		bloodlust_snap = spec("core", "impact", { 2, 0, 1, 1 }), -- the ground lets go: a flash and clods where the chain was held
		bloodlust_whip = spec("body", "impact", { 0, 2, 0, 0 }), -- the chain whipped up from the right knee over the left shoulder; its links burst apart, cool and drop
		bloodlust_links = spec("body", "impact", { 4, 1, 1, 0 }), -- it bursts: a pillar of ember, a wave of fire over the ground, sparks
		bloodlust_arm = spec("trail", "impact", { 2, 0, 0, 0 }), -- while it lasts: tongues of fire on both shoulders, links hanging from the left fist, embers rising
	},
}

return fx
