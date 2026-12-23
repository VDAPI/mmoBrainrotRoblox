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
		chainLightning_draw = spec("body", "cast", { 2, 2, 0, 0 }), -- the lash trailing slack behind the weapon, sparks drawn to its head
		chainLightning_crack = spec("core", "impact", { 2, 0, 1, 0 }), -- a burst in the body, larger with every leap
		chainLightning_lash = spec("body", "impact", { 0, 8, 0, 0 }), -- the link, hard kinks with two branches, struck anew from the weapon; after the last leap the whole chain burns
		chainLightning_coil = spec("trail", "impact", { 3, 0, 0, 2 }), -- forks bursting out of the body, sparks, smoke, burnt twigs on the ground, a late crackle
	},
}

return fx
