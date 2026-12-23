--!strict
-- Rend (E00 efekty-Warrior): the blade hooks in quietly under the armour, then rips a burning gash, taller than the enemy,
-- open up and to the right. Pieces: client/Vfx/SkillFx/rend.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#FF8E3C",
		sound = "",
		sg = true,
		castFx = { "rend_scrape" },
		impact = { "rend_bite", "rend_hook", "rend_rip", "rend_shreds", "rend_seam" },
		shake = 0.3,
		extras = { furyConsume = { "rend_fury" } }, -- the Fury spent: one ember per stack, along the blade
	},
	pieces = {
		rend_scrape = spec("body", "cast", { 2, 0, 0, 0 }), -- the tip scrapes sparks and dust off the ground on the right
		rend_bite = spec("core", "impact", { 2, 0, 1, 0 }), -- a dull glow and a rasp of steel, then the flash of the tearing
		rend_hook = spec("body", "impact", { 0, 2, 0, 0 }), -- the blade's course: a thin steel hook in, a wide ember arc out
		rend_rip = spec("body", "impact", { 1, 3, 0, 0 }), -- the gash: two burning lips gape and close, black between, fire
		rend_shreds = spec("body", "impact", { 3, 0, 0, 0 }), -- sparks, bits of plate and dust after the blade
		rend_seam = spec("trail", "impact", { 2, 0, 0, 1 }), -- cracks aglow, black smoke, embers cooling where it was
		rend_fury = spec("trail", "impact", { 1, 0, 0, 0 }), -- embers running from the shoulders along the blade
	},
}

return fx
