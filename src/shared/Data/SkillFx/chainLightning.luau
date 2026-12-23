--!strict
-- Chain Lightning (E00 efekty-Mage): a whip of lightning. The lash hangs behind the weapon, cracks in one bent stroke at
-- the first target, coils round it and leaps on, bending left and right in turn. Pieces: client/Vfx/SkillFx/chainLightning
-- (the impact pieces play once per link, 0.06 s apart; the link's start is ctx.caster).

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "chainLightning_crack", "chainLightning_lash", "chainLightning_coil" },
		shake = 0.1,
		castFx = { "chainLightning_draw" },
		sg = true,
	},
	pieces = {
		chainLightning_draw = spec("body", "cast", { 1, 1, 0, 0 }), -- the lash trailing slack behind the weapon's head
		chainLightning_crack = spec("core", "impact", { 1, 0, 1, 0 }), -- the crack of the whip at its tip
		chainLightning_lash = spec("body", "impact", { 0, 4, 0, 0 }), -- the bent lash: a violet band and its broken bright core
		chainLightning_coil = spec("trail", "impact", { 1, 0, 0, 1 }), -- a loop drawn tight round the body, sparks shaken out of it
	},
}

return fx
