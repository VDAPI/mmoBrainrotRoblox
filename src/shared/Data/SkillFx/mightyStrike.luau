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
		mightyStrike_whet = spec("body", "cast", { 2, 0, 0, 0 }), -- a glint runs up the cocked blade and winks at its tip
		mightyStrike_bite = spec("core", "impact", { 3, 0, 1, 0 }), -- one frame of a star, sparks torn off along the cut, a puff of steel dust
		mightyStrike_sickle = spec("body", "impact", { 0, 4, 0, 0 }), -- the sickle: a broad band of steel and its hot edge
		mightyStrike_cut = spec("trail", "impact", { 0, 1, 0, 0 }), -- the slanting cut on the enemy, cooling
	},
}

return fx
