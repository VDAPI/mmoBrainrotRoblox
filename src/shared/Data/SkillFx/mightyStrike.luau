--!strict
-- Mighty Strike (E00 efekty-Warrior): one clean slanting sickle of cold steel falls from the right shoulder to the left
-- hip; sparks fly only where it bit, and the cut glows on the enemy. Pieces: client/Vfx/SkillFx/mightyStrike.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		sg = true,
		castFx = { "mightyStrike_whet" },
		impact = { "mightyStrike_bite", "mightyStrike_sickle", "mightyStrike_cut" },
		shake = 0.18,
	},
	pieces = {
		mightyStrike_whet = spec("body", "cast", { 3, 0, 0, 0 }), -- light runs up the cocked blade, cold sparks after it, and winks at its tip
		mightyStrike_bite = spec("core", "impact", { 3, 0, 1, 0 }), -- sparks and splinters of steel torn off along the cut, dust under the enemy
		mightyStrike_sickle = spec("body", "impact", { 0, 4, 0, 1 }), -- the sickle: a broad band of steel, its hot edge, a painted crescent over the enemy
		mightyStrike_cut = spec("trail", "impact", { 0, 4, 0, 1 }), -- the slanting cut on the enemy, the furrow the blade left in the ground
	},
}

return fx
