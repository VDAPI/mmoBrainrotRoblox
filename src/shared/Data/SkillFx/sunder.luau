--!strict
-- Sunder (E00 efekty-Warrior): the blade bites the shoulder like a pickaxe and tears one great plate off the enemy; it
-- spins through the air to the right and clangs down. Pieces: client/Vfx/SkillFx/sunder.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		sg = true,
		castFx = { "sunder_heave" },
		impact = { "sunder_bite", "sunder_wrench", "sunder_plate", "sunder_scrap" },
		shake = 0.3,
	},
	pieces = {
		sunder_heave = spec("body", "cast", { 1, 1, 0, 0 }), -- a line of steel runs up the raised blade and past its tip
		sunder_bite = spec("core", "impact", { 1, 1, 1, 0 }), -- the spike of steel into the shoulder
		sunder_wrench = spec("body", "impact", { 1, 4, 0, 0 }), -- the blade torn to the right, a sheaf of sparks after it
		sunder_plate = spec("body", "impact", { 5, 0, 0, 0 }), -- the great plate spinning away, smaller ones and splinters
		sunder_scrap = spec("trail", "impact", { 2, 1, 0, 1 }), -- it clangs down and lies there; a hot seam where it was
	},
}

return fx
