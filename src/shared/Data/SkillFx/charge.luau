--!strict
-- Charge (E00 efekty-Warrior): a ram punches a corridor through the air and the soil, and the air snaps shut behind him on
-- the enemy. Pieces: client/Vfx/SkillFx/charge.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		sg = true,
		castFx = { "charge_push" },
		impact = { "charge_ram", "charge_corridor", "charge_bow", "charge_scrape" },
		coreDelay = 0.15,
		shake = 0.35,
	},
	pieces = {
		charge_push = spec("body", "cast", { 2, 0, 0, 0 }), -- soil and stones kicked out behind the push off
		charge_ram = spec("core", "impact", { 2, 0, 1, 0 }), -- the shoulder's blow, sparks flying on past the enemy
		charge_corridor = spec("body", "impact", { 3, 4, 0, 0 }), -- four lines closing on the shoulder, wind, the wake
		charge_bow = spec("body", "impact", { 3, 0, 0, 2 }), -- two wings of soil like a bow wave, stones, a ring of dust, cracks
		charge_scrape = spec("trail", "impact", { 1, 4, 0, 0 }), -- the glowing furrow of the dragged weapon
	},
}

return fx
